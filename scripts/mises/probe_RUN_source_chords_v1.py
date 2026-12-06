"""In-memory Run stance-chord hypothesis; no source or packet file is saved."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.mises import study_RUN_rate_pairs_v1 as S
from scripts.mises.ground_study_data_v1 import STUDY,verify_author,baseline,need,sha,read,ALLOWED,PACKAGE,TEMPLATE
from scripts.mises.ground_study_scene_v1 import GroundScene,actions,assets,curves
from scripts.mises.ground_study_pose_v1 import trajectory
from scripts.mises.crouch_pose import solve_actual_leg
from scripts.mises.pose import copy_pose,apply_pose
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.mises.witness_cubic_interval import world
from scripts.mises.audit_packed_motion import matrix
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

ACTION='MISES_RUN_RIGHT_STANCE_CHORD_PROBE'
INTERVALS=(0,9)
CHANGED_QUARTERS=(1,2,3,37,38,39)
QUARTERS=tuple(sorted(set(range(0,6))|set(range(35,46))|set(range(75,81))))
RIGHT_BONES=('thigh.R','shin.R','foot.R')


class ProbeScene(GroundScene):
    probe_action=None
    def select(self,name):
        # Select a genuinely separate Action through the existing source binder.
        # The original writer's Run duration/loop rules remain unchanged.
        if self.probe_action is not None and name==STUDY['RUN']['action']:
            name=self.probe_action.name
        return super().select(name)


def verify_frozen(ready):
    for name,h in ready['helper_sha256'].items():
        archive=ready['helper_archives'][name]
        need(sha(ROOT/name)==h==archive['sha256']and sha(ROOT/archive['path'])==h,'Current/archive source helper changed: '+name)
    for name,h in ready['actual_input_RAW_sha256'].items():
        need(sha(ROOT/name)==h,'Frozen actual source/proof changed: '+name)


def key_values(action):
    return{(c.data_path,c.array_index):[(float(k.co.x),float(k.co.y),k.interpolation)for k in c.keyframe_points]for c in curves(action)}


def goals(guide,tick,integer_feet):
    result=trajectory(guide,'RUN',tick)
    if tick*4 in CHANGED_QUARTERS:
        interval=math.floor(tick);u=tick-interval
        need(interval in INTERVALS and result['support']['R'],'Only these measured right stance intervals may change')
        result['feet']['R']=integer_feet[interval].lerp(integer_feet[interval+1],u)
    return result


def measure(ready,result):
    verify_frozen(ready);subject=ready['actual_RUN_subjects'];study=ROOT/subject['study_dir']
    coupled=read(ROOT/ready['actual_coupled_report']['path'])
    need(sha(ROOT/ready['actual_coupled_report']['path'])==ready['actual_coupled_report']['sha256']and
        coupled['measurements_completed']and coupled['exact_coupled_candidates']==0 and
        all(c['bounded_family_complete']and not c['measured_feasible_pairs']for c in coupled['cases']),
        'Actual completed bounded coupled negative required, never global infeasibility')
    pairs=read(ROOT/ready['actual_rate_pair_report']['path'])
    need(sha(ROOT/ready['actual_rate_pair_report']['path'])==ready['actual_rate_pair_report']['sha256'],'Exact actual left-rate controls')
    author=verify_author(study,subject['source_sha256'],subject['author_sha256'])
    bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
    scene=ProbeScene();rig=scene.rig;old=actions();before=assets()
    need(len(old)==32 and before==author['preserved_assets']and
        all(old[n]==v for n,v in author['preserved25_actions'].items())and
        scene.reexport17()==author['original17_native_SHA256'],'All old source32/25 and17 native packets exact')
    original,_,old_values,linear=scene.ground_packet(STUDY['RUN']['action'])
    need(original==(study/'animations/RUN.bin').read_bytes()and sha(study/'animations/RUN.bin')==subject['packet_sha256'],
        'Reproduce original Run bytes through the unchanged source writer before a new hypothesis')
    old_action=scene.select(STUDY['RUN']['action']);snapshots={};integer_feet={}
    for q in QUARTERS:
        scene.scene.frame_set(q//4,subframe=q%4/4);bpy.context.view_layer.update()
        snapshots[q]=dict(basis=copy_pose(rig),eulers={n:rig.pose.bones[n].rotation_euler.copy()for n in RIGHT_BONES})
        if q in(0,4,36,40):integer_feet[q//4]=rig.pose.bones['foot.R'].head.copy()
    control=[]
    scene.select(old_action.name)
    previous=read(ROOT/subject['audit']['path'])
    for q in(2,38,42,78):
        _,_,true=scene.sample(q/4,linear);maximum=0.
        for joint in scene.profile['joints']:
            i,p=joint['index'],joint['parent'];local=true[i]if p is None else np.linalg.inv(true[p])@true[i]
            maximum=max(maximum,math.acos(float(np.clip((np.trace(local[:3,:3].T@matrix(old_values[q,i])[:3,:3])-1)/2,-1,1))))
        expected=next(row['local_rotation']for row in previous['rows']if row['tick']==q/4)
        need(maximum==expected,'Original raw local failure must reproduce exactly')
        control.append(dict(tick=q/4,actual_raw_local_rotation=maximum,old_audit_value=expected))
    probe=old_action.copy();probe.name=ACTION;probe.use_fake_user=True
    need(probe.name==ACTION,'Fresh disposable Action name required')
    initial_frame=(scene.scene.frame_current,scene.scene.frame_subframe)
    changed=[]
    try:
        for q in CHANGED_QUARTERS:
            tick=q/4;target=goals(author['guide'],tick,integer_feet)
            rig.animation_data.action=None;apply_pose(rig,snapshots[q]['basis'])
            solve_actual_leg(rig,'R',target['feet']['R'])
            foot=rig.pose.bones['foot.R'];foot.matrix=Matrix.LocRotScale(foot.head,Quaternion(author['guide']['foot_rotations']['R']),(1,1,1))
            foot.location=(0,0,0);bpy.context.view_layer.update()
            solved=copy_pose(rig)
            scene.probe_action=probe;scene.select(STUDY['RUN']['action'])
            scene.scene.frame_set(q//4,subframe=q%4/4)
            for name in RIGHT_BONES:
                bone=rig.pose.bones[name];_,rotation,_=solved[name].decompose()
                old_rotation=bone.rotation_euler.copy()
                bone.rotation_euler=rotation.to_euler('XYZ',snapshots[q]['eulers'][name])
                bone.keyframe_insert('rotation_euler',frame=tick,group=name)
                changed.append(dict(tick=tick,bone=name,old_euler=list(old_rotation),candidate_euler=list(bone.rotation_euler)))
        original_keys,candidate_keys=key_values(old_action),key_values(probe)
        need(set(original_keys)==set(candidate_keys),'No new source channel may be introduced')
        for channel,keys in original_keys.items():
            candidate_keys_for_channel=candidate_keys[channel]
            need(len(keys)==len(candidate_keys_for_channel),'No key-time insertion/deletion')
            for old_key,new_key in zip(keys,candidate_keys_for_channel):
                allowed=any(channel[0]=='pose.bones["'+n+'"].rotation_euler'for n in RIGHT_BONES)and old_key[0]*4 in CHANGED_QUARTERS
                need(old_key[0]==new_key[0]and old_key[2]==new_key[2]=='LINEAR'and(allowed or old_key==new_key),
                    'Only six existing right-leg rotation keys may change; all integer/source channels stay exact')
        packet,report,_,_=scene.ground_packet(STUDY['RUN']['action'])
        need(report['sha256']==author['clips']['RUN']['report']['sha256'],
            'The original integer-reference export must remain byte-identical')
        scripts,_=S.FT.pointer_array(packet,0);old_scripts,_=S.FT.pointer_array(original,0)
        need(S.rebuild(original,old_scripts,{})==original,'Exact structured reconstruction of the original packet')
        overrides={}
        for body,interval in((17,10),(17,19)):
            row=next(c for c in pairs['cases']if(c['body'],c['interval'])==(body,interval))
            chosen=row['chosen_by_maximum_raw_rotation_then_lexicographic_rate_words']
            need(chosen['maximum_raw_rotation']<=.00401,'Actual left-shin rate control must pass its own local measurement')
            overrides[body,interval]=chosen['rate_words']
        # Existing structured serializer, not a raw BIN or RAM patch.
        candidate=S.rebuild(packet,scripts,overrides);candidate_scripts,_=S.FT.pointer_array(candidate,0)
        values=S.parsed_values(candidate,candidate_scripts);field_changes=[];allowed_byte_deltas=set()
        need(len(candidate)==len(original)==31928 and candidate[:104]==original[:104],
            'The original26-word pointer header and complete packet length remain exact')
        for body,pointer in enumerate(candidate_scripts):
            info={};twice,end=S.sample16(candidate,pointer,161,info=info,step=.25)
            twice=np.asarray([[row[bit]for bit in S.BITS]for row in twice])
            integer,integer_end=S.FT.simulate16(candidate,pointer,21)
            integer=np.asarray([[row[bit]for bit in S.BITS]for row in integer])
            need(end==80 and integer_end==20 and info.get('looped')and
                np.array_equal(twice[:81],twice[80:])and np.array_equal(integer,values[::4,body]),
                'Actual reconstructed candidate must retain20tick and full second-cycle/integer parser parity')
        right={j['index']for j in scene.profile['joints']if j['name']in RIGHT_BONES}
        for body in range(26):
            for interval in range(20):
                a=S.D.native_interval(original,old_scripts[body],interval)
                b=S.D.native_interval(candidate,candidate_scripts[body],interval)
                need(a['start_value_words']==b['start_value_words']and a['end_value_words']==b['end_value_words'],
                    'Every original integer endpoint word must remain exact')
                for endpoint in('start','end'):
                    for channel,(x,y)in enumerate(zip(a[endpoint+'_rate_words'],b[endpoint+'_rate_words'])):
                        if x!=y:
                            need((body in right and interval in INTERVALS and channel<3)or
                                (body,interval)in overrides and channel==2,'Unexpected rate field changed')
                            field_changes.append(dict(body=body,interval=interval,endpoint=endpoint,channel=channel,old=x,candidate=y))
                            offset=b['RATE_offset']+2+2*channel if endpoint=='start'else b['CUB_BLOCK_offset']+4+4*channel+2
                            allowed_byte_deltas.update((offset,offset+1))
        actual_byte_deltas={i for i,(a,b)in enumerate(zip(original,candidate))if a!=b}
        need(actual_byte_deltas<=allowed_byte_deltas,'An emitted byte outside the explicit changed-rate ledger differs')
        need(len(candidate)<=262140 and np.array_equal(values[0],values[-1]),'Original File cap and20tick loop endpoint')
        scene.select('MISES_IDLE');_,idle_skin,idle_true=scene.sample(0,linear)
        idle_values=old_values[0];idle_native=world(idle_values,scene.profile)
        idle_packed=scene.transform(scene.rounded,idle_native)
        idle_gap=hurtbox_distance(idle_skin[scene.body],idle_native,scene.boxes,scene.size)
        names={j['name']:j['index']for j in scene.profile['joints']};feet={s:np.where(scene.owner_ids==names['foot.'+s])[0]for s in'LR'}
        idle_basis={n:Matrix(v)for n,v in author['idle_basis'].items()}
        scene.select(STUDY['RUN']['action']);rows=[];violations=[];joins=[]
        for q in QUARTERS:
            tick=q/4;_,skin,true=scene.sample(tick,linear);native=world(values[q],scene.profile)
            packed=scene.transform(scene.rounded,native);floating=scene.transform(scene.points,true)
            target=goals(author['guide'],tick,integer_feet)
            sg=hurtbox_distance(skin[scene.body],native,scene.boxes,scene.size)
            ng=hurtbox_distance(packed[scene.body],native,scene.boxes,scene.size)
            obs=dict(source_packed=float(np.linalg.norm(skin-packed,axis=1).max()),codec=float(np.linalg.norm(floating-scene.transform(scene.points,native),axis=1).max()),
                rigid_skin=float(np.linalg.norm(skin-floating,axis=1).max()),body_gap=max(float(sg.max()),float(ng.max())),
                same_vertex_gap_increase=float((sg-idle_gap).max()),root_carry=float(np.abs(native[0][:3,3]-idle_native[0][:3,3]).max())*scene.size,
                fixed_links=0.,local_rotation=0.,local_translation=0.,unapproved_basis=0.,source_goal_error=0.,source_foot_rotation_error=0.,native_goal_error=0.,stance_absolute_sole=0.)
            for side in'LR':
                foot=rig.pose.bones['foot.'+side];goal=target['feet'][side];i=names['foot.'+side]
                goal_rt=idle_true[i,:3,3]+np.asarray(scene.a.to_3x3()@(goal-Vector(author['guide']['feet'][side])))
                obs['source_goal_error']=max(obs['source_goal_error'],(foot.head-goal).length)
                rot=Quaternion(author['guide']['foot_rotations'][side]).to_matrix()
                obs['source_foot_rotation_error']=max(obs['source_foot_rotation_error'],max(abs(foot.matrix.to_3x3()[r][c]-rot[r][c])for r in range(3)for c in range(3)))
                obs['native_goal_error']=max(obs['native_goal_error'],float(np.linalg.norm(native[i][:3,3]-goal_rt))*scene.size)
                if target['support'][side]:obs['stance_absolute_sole']=max(obs['stance_absolute_sole'],abs(float(skin[feet[side],1].min())),abs(float(packed[feet[side],1].min())))
            for joint in scene.profile['joints']:
                i,p=joint['index'],joint['parent'];ls=true[i]if p is None else np.linalg.inv(true[p])@true[i];ln=matrix(values[q,i])
                obs['local_rotation']=max(obs['local_rotation'],math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1))))
                obs['local_translation']=max(obs['local_translation'],float(np.abs(ls[:3,3]-ln[:3,3]).max()))
                if i not in scene.profile['authoring']['translation_joints']:obs['fixed_links']=max(obs['fixed_links'],float(np.abs(values[q,i,3:6]-joint['bind_local']['translation']).max()))
                if joint['name']not in ALLOWED:obs['unapproved_basis']=max(obs['unapproved_basis'],max(abs(rig.pose.bones[joint['name']].matrix_basis[r][c]-idle_basis[joint['name']][r][c])for r in range(4)for c in range(4)))
            floor=min(float(skin[:,1].min()),float(packed[:,1].min()),float(skin[:,1].min()-idle_skin[:,1].min()),float(packed[:,1].min()-idle_packed[:,1].min()))
            reasons=[]
            if any(obs[k]>2 for k in('source_packed','codec','body_gap','native_goal_error','stance_absolute_sole'))or floor< -2:reasons.append('unchanged geometry/support/sole/floor2')
            if obs['rigid_skin']>.003:reasons.append('unchanged skin.003')
            if obs['source_goal_error']>2e-5 or obs['source_foot_rotation_error']>2e-5:reasons.append('own declared source target/orientation2e-5')
            if obs['fixed_links']>.1251 or obs['local_rotation']>.00401 or obs['local_translation']>.1252:reasons.append('unchanged local codec/fixed-link guards')
            if obs['root_carry']>.25 or obs['unapproved_basis']>2e-5:reasons.append('fixed root/compat/left book chain')
            if q in(0,80):
                sj=float(np.linalg.norm(skin-idle_skin,axis=1).max());nj=float(np.linalg.norm(packed-idle_packed,axis=1).max());exact=np.array_equal(values[q],idle_values)
                joins.append(dict(tick=tick,source_surface=sj,native_surface=nj,all26_channels_exact_Idle0=exact))
                if sj>.003 or nj>2 or not exact:reasons.append('unchanged Idle0 endpoint')
            row=dict(tick=tick,**obs,floor=floor,right_goal_change_from_original=float((target['feet']['R']-trajectory(author['guide'],'RUN',tick)['feet']['R']).length))
            rows.append(row)
            if reasons:violations.append(dict(tick=tick,reasons=reasons,measurements=row))
        result.update(measurements_completed=True,prefix_passes=not violations,original_four_raw_failures_reproduced=control,
            changed_source_rotation_keys=changed,emitted_rate_field_changes=field_changes,rows=rows,violations=violations,joins=joins,
            prefix_rows=len(rows),posed_vertices_per_row=723,owned_hurtboxes_per_row=11,
            memory_only_packet_sha256=hashlib.sha256(candidate).hexdigest(),memory_only_packet_bytes=len(candidate),
            actual_changed_byte_offsets=sorted(actual_byte_deltas),
            actual_writer_report=report,all520_integer_interval_endpoints_exact=True,clock20_and_two_cycle_parser_checks=True,
            old_foot_reference_subject_intentionally_changed_only_six_right_stance_quarters=True,
            actual_full81_or_saved_source_or_native_positive=None)
    finally:
        scene.probe_action=None;rig.animation_data.action=None
        bpy.data.actions.remove(probe)
        scene.select(old_action.name);scene.scene.frame_set(initial_frame[0],subframe=initial_frame[1])
    need(actions()==old and assets()==before and sha(author['candidate'])==subject['source_sha256']and
        baseline()[0]==author['protected41_RAW'],'Probe changed historical source32/Actions/assets/staged41/current27')
    verify_frozen(ready)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole resource lease required')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--readiness-sha256',required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);need(sha(args.readiness)==args.readiness_sha256,'Exact prefix source/proof context required')
    ready=read(args.readiness)
    need(ready['schema']=='mises-RUN-source-chord-prefix-ready-v1'and ready['actual_prefix']is None,
        'Named unexecuted source-curve hypothesis only')
    out=args.output_dir.resolve();need(not out.exists()and ROOT/'artifacts'in out.parents,'Fresh report-only output required')
    for protected in(PACKAGE,TEMPLATE,ROOT/ready['actual_RUN_subjects']['study_dir']):
        need(out!=protected and protected not in out.parents,'Report must be a sibling of every protected source/package')
    out.mkdir(parents=True)
    result=dict(schema='mises-RUN-right-stance-source-chord-prefix-v1',measurements_completed=False,prefix_passes=False,
        source_or_packet_or_model_or_profile_written=False,installed=False,native_executed=False)
    started=time.monotonic()
    try:
        measure(ready,result)
        need(result['prefix_rows']==23,'All23 affected/neighbor quarter checks required')
        need(result['prefix_passes'],'Finite source/codec hypothesis negative; retain every measured failure')
    except BaseException:result['exception']=traceback.format_exc();raise
    finally:
        result.update(elapsed_seconds=time.monotonic()-started,helper_sha256=sha(__file__))
        (out/'RUN-source-chord-prefix.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':main()
