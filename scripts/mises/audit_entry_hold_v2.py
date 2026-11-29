"""Full per-resource quarter source/packed menu audit; source-only is never a bound waiver."""
import argparse
import json
import math
import os
import sys
import traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.mises.entry_hold_data_v2 import *
from scripts.mises.taunt_scene_v1 import actions,assets
from scripts.mises.entry_hold_scene_v2 import EntryScene as MenuScene
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.mises.witness_cubic_interval import world
from scripts.mises.audit_packed_motion import matrix
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--slot',choices=tuple(STUDY),required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    SLOT=a.slot;spec=STUDY[SLOT];ACTION=spec['action'];DURATION=spec['duration'];LOOP=spec['loop']
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-source-only-entry-quarter-v1',pass_all=False,measurements_completed=False,
        rows=[],joins=[],final_hold_rows=[],violations=[],installed=False,native_gameplay_or_entry_binding=False)
    def save():(out/'source-packed-entry.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=verify_author(a.study_dir,a.source_sha256,a.author_sha256)
        bpy.ops.wm.open_mainfile(filepath=str(author['candidate']),load_ui=False)
        need(len(bpy.data.actions)==27 and assets()==author['preserved_assets']
            and all(actions()[n]==v for n,v in author['preserved25_actions'].items())
            and all(actions()[v['action']]==author['clips'][k]['new_action']for k,v in STUDY.items()),'Actual saved27 and unchanged25/assets required')
        scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];subject=MenuScene()
        need(scene.render.fps==60 and scene.render.fps_base==1.,'Saved60/1 clock required')
        need(subject.reexport17()==author['original17_native_SHA256'],'Saved source must reproduce all protected17 packets')
        binary,report,values,linear=subject.cubic_packet(ACTION);path=a.study_dir/'animations'/(SLOT+'.bin')
        need(binary==path.read_bytes()and sha(path)==author['clips'][SLOT]['packet_sha256']
            and report['duration_ticks']==DURATION and report['loop']==LOOP,'Exact saved declared loop/finite native-format menu required')
        idle=decode_tracks((TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
        subject.select('MISES_IDLE');_,idle_skin,idle_true=subject.sample(0,idle)
        idle_values=np.array([unpack_pose(idle[j].sample(0))for j in range(26)])
        idle_native=world(idle_values,subject.profile);idle_packed=subject.transform(subject.rounded,idle_native)
        idle_gap=hurtbox_distance(idle_skin[subject.body],idle_native,subject.boxes,subject.size)
        subject.select(ACTION);idle_basis={n:Matrix(m)for n,m in author['idle_basis'].items()}
        _,first_skin,_=subject.sample(0,linear)
        _,final_skin,_=subject.sample(DURATION,linear)
        first_packed=subject.transform(subject.rounded,world(values[0],subject.profile))
        final_packed=subject.transform(subject.rounded,world(values[-1],subject.profile))
        names={j['name']:j['index']for j in subject.profile['joints']}
        hand_ids=np.where(subject.owner_ids==names['hand.R'])[0]
        torso_ids=np.where(np.isin(subject.owner_ids,[names[n]for n in('pelvis','spine','neck')]))[0]
        maxima={k:0. for k in('source_packed','codec','rigid_skin','source_foot','packed_foot','body_gap','same_vertex_gap_increase',
            'absolute_sole','plant','root_carry','fixed_links','local_rotation','local_translation','unapproved_basis')}
        minimum_floor=math.inf
        for q in range(DURATION*4+1):
            tick=q/4;_,skin,true=subject.sample(tick,linear);pose=world(values[q],subject.profile)
            packed=subject.transform(subject.rounded,pose);floating=subject.transform(subject.points,true)
            source_gap=hurtbox_distance(skin[subject.body],pose,subject.boxes,subject.size)
            native_gap=hurtbox_distance(packed[subject.body],pose,subject.boxes,subject.size)
            observations=dict(source_packed=float(np.linalg.norm(skin-packed,axis=1).max()),
                codec=float(np.linalg.norm(floating-subject.transform(subject.points,pose),axis=1).max()),
                rigid_skin=float(np.linalg.norm(skin-floating,axis=1).max()),
                source_foot=float(np.linalg.norm(skin[subject.feet]-idle_skin[subject.feet],axis=1).max()),
                packed_foot=float(np.linalg.norm(packed[subject.feet]-idle_packed[subject.feet],axis=1).max()),
                body_gap=max(float(source_gap.max()),float(native_gap.max())),
                same_vertex_gap_increase=float((source_gap-idle_gap).max()),
                absolute_sole=max(abs(float(skin[subject.feet,1].min())),abs(float(packed[subject.feet,1].min()))),
                plant=max(float(np.linalg.norm(true[names['foot.'+s],:3,3]-idle_true[names['foot.'+s],:3,3]))*subject.size for s in'LR'),
                root_carry=max(float(np.abs(pose[i][:3,3]-idle_native[i][:3,3]).max())*subject.size for i in(0,1)),
                fixed_links=0.,local_rotation=0.,local_translation=0.,unapproved_basis=0.)
            for j in subject.profile['joints']:
                i,parent=j['index'],j['parent'];ls=true[i]if parent is None else np.linalg.inv(true[parent])@true[i];ln=matrix(values[q,i])
                observations['local_rotation']=max(observations['local_rotation'],math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1))))
                observations['local_translation']=max(observations['local_translation'],float(np.abs(ls[:3,3]-ln[:3,3]).max()))
                if i not in subject.profile['authoring']['translation_joints']:
                    observations['fixed_links']=max(observations['fixed_links'],float(np.abs(values[q,i,3:6]-j['bind_local']['translation']).max()))
                if j['name']not in ALLOWED:
                    observations['unapproved_basis']=max(observations['unapproved_basis'],max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c])for r in range(4)for c in range(4)))
            floor=min(float(skin[:,1].min()),float(packed[:,1].min()),float(skin[:,1].min()-idle_skin[:,1].min()),float(packed[:,1].min()-idle_packed[:,1].min()))
            reasons=[]
            if any(observations[k]>2 for k in('source_packed','codec','source_foot','packed_foot','body_gap','absolute_sole','plant'))or floor< -2:
                reasons.append('source/native/feet/floor/body unchanged2 bounds')
            if observations['rigid_skin']>.003:reasons.append('skin/rigid.003')
            if observations['fixed_links']>.1251 or observations['local_rotation']>.00401 or observations['local_translation']>.1252:
                reasons.append('local codec/fixed-link bounds')
            if observations['root_carry']>.25 or observations['unapproved_basis']>2e-5:reasons.append('fixed root/body/left book basis')
            hand_torso=float(np.linalg.norm(skin[hand_ids,None,:]-skin[None,torso_ids,:],axis=2).min())
            row=dict(tick=tick,**observations,floor=floor,right_hand_to_torso_vertex_distance=hand_torso,
                vertex_distance_not_closed_surface_collision_test=True)
            result['rows'].append(row)
            for k,v in observations.items():maxima[k]=max(maxima[k],v)
            minimum_floor=min(minimum_floor,floor)
            if tick in(0,DURATION):
                reference_skin=first_skin if LOOP else idle_skin if tick==0 else final_skin
                reference_packed=first_packed if LOOP else idle_packed if tick==0 else final_packed
                reference_channels=values[0]if LOOP else idle_values if tick==0 else values[-1]
                sj=float(np.linalg.norm(skin-reference_skin,axis=1).max());nj=float(np.linalg.norm(packed-reference_packed,axis=1).max())
                channel_exact=np.array_equal(values[q],reference_channels)
                result['joins'].append(dict(tick=tick,source_surface_error=sj,packed_surface_error=nj,
                    all26_native_channels_exact_reference=channel_exact,
                    policy='loop first/final'if LOOP else'initial Idle0 or finite held terminal, not an Idle transition'))
                if sj>.003 or nj>2 or not channel_exact:reasons.append('explicit source/packet resource seam')
            if not LOOP and tick>=DURATION-6:
                held_source=float(np.linalg.norm(skin-final_skin,axis=1).max())
                held_packed=float(np.linalg.norm(packed-final_packed,axis=1).max())
                held_channels=np.array_equal(values[q],values[-1])
                result['final_hold_rows'].append(dict(tick=tick,source=held_source,packed=held_packed,channels_exact=held_channels))
                if held_source>.003 or held_packed>2 or not held_channels:reasons.append('finite entry last6 source/native final hold')
            if reasons:result['violations'].append(dict(tick=tick,reasons=reasons,measurements=row))
        need(len(result['rows'])==DURATION*4+1 and len(result['joins'])==2 and len(result['final_hold_rows'])==(0 if LOOP else 25),'All resource quarters and both joins required')
        need(all(actions()[n]==v for n,v in author['preserved25_actions'].items())and all(actions()[v['action']]==author['clips'][k]['new_action']for k,v in STUDY.items())
            and assets()==author['preserved_assets'],'Audit changed original25/new Action or source assets')
        need(sha(author['candidate'])==a.source_sha256 and baseline()[0]==author['protected41_RAW'],'Source/canonical27/prospective41 changed')
        result.update(measurements_completed=True,pass_all=not result['violations'],source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,
            maximum=maxima,minimum_floor=minimum_floor,all25_Actions_and17_packets_preserved=True,
            source_fps=60,quarter_rows=DURATION*4+1,join_rows=2,actual_vertices=723,actual_native_faces=1249,owned_hurtboxes=11,
            helper_sha256=sha(__file__),native_format_sha256=sha(path),slot=SLOT,loop=LOOP,duration=DURATION,unbound_source_only=True,
            boundaries=['Exact source27/owned11 volumes/native format geometry only; source size applied once',
                'No collision/damage/input/entry binding/physics/GPU/manual or installed acceptance',
                'Same-vertex exposure is recorded separately; strict absolute2 hurt coverage remains mandatory'])
        save();need(result['pass_all'],'Actual source-only menu geometry failed; preserve all measured violations')
        print(json.dumps(dict(pass_all=True,quarter_rows=DURATION*4+1,join_rows=2,maximum=maxima)),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
