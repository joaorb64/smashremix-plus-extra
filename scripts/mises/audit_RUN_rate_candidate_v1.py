"""Held independent new-byte RUN rate-only full81 audit; old source32 unchanged."""
import argparse,json,math,os,sys,traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises.ground_study_data_v1 import *
from scripts.mises.ground_study_scene_v1 import GroundScene,actions,assets
from scripts.mises.ground_study_pose_v1 import trajectory
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.mises.witness_cubic_interval import world
from scripts.mises.audit_packed_motion import matrix
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def actual_rate_candidate(ready,old):
    import figatree as FT
    from scripts.godzilla.motion_samples import sample16
    from scripts.mises.cubic_interval import BITS
    from scripts.mises.diagnose_run_local_rotation_v1 import native_interval
    for group in('helper_sha256','actual_input_RAW_sha256'):
        for p,h in ready[group].items():need(sha(ROOT/p)==h,'Frozen new-byte RUN input changed: '+p)
    records={}
    for label in('rate_study','root_review'):
        item=ready['actual_RUN_full81_subjects'][label]
        need(isinstance(item,dict)and isinstance(item.get('path'),str)and isinstance(item.get('sha256'),str),
             'Actual feasible rate-study/root literal held: '+label)
        need(sha(ROOT/item['path'])==item['sha256'],'Actual rate-study subject changed: '+label)
        records[label]=read(ROOT/item['path'])
    proof,review=records['rate_study'],records['root_review']
    need(proof['schema']=='mises-RUN-four-rz-rate-pair-study-v1'and proof['measurements_completed']and
         proof['all4_local_cases_feasible']and proof['all_integer_endpoint_words_exact']and
         proof['all_other_channel_event_pointer_clock_and_padding_bytes_exact']and
         proof['old_packet_sha256']==__import__('hashlib').sha256(old).hexdigest(),
         'Actual four-case feasible rate proof required, never a full81 positive')
    need(review['actual_RUN_rate_pair_study_sha256']==ready['actual_RUN_full81_subjects']['rate_study']['sha256']and
         review['accepted_for_independent_RUN_source32_full81_only'],'Actual root permits only full81 source/new-byte audit')
    path=Path(proof['candidate_path']);data=path.read_bytes();need(sha(path)==proof['candidate_sha256']and len(data)==len(old)<=262140,
         'Actual uninstalled new RUN File identity/cap')
    arrays,links=FT.pointer_array(old,0);new_arrays,new_links=FT.pointer_array(data,0)
    need(len(arrays)==26 and arrays==new_arrays and links==new_links,'Complete original26 header/relocations exact')
    allowed=set()
    for body,interval in((22,0),(22,9),(17,10),(17,19)):
        event=native_interval(old,arrays[body],interval)
        for offset in(event['RATE_offset']+6,event['CUB_BLOCK_offset']+14):allowed.update((offset,offset+1))
    differences={i for i,(a,b)in enumerate(zip(old,data))if a!=b};need(bool(differences)and differences<=allowed,
         'Only the four rz start/end rate fields may differ')
    values=np.empty((161,26,9));old_values=np.empty_like(values)
    for body,start in enumerate(arrays):
        for binary,result in((old,old_values),(data,values)):
            info={};rows,end=sample16(binary,start,161,info=info,step=.25)
            need(end==80 and info.get('looped'),'Actual20tick LOOP under independent quarter reader')
            result[:,body]=[[row[bit]for bit in BITS]for row in rows]
    need(np.array_equal(values[:81],values[80:])and np.array_equal(values[::4],old_values[::4]),
         'Every original integer endpoint and full second-cycle parity remain exact')
    return data,values[:81],path


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease only')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--slot',choices=tuple(STUDY),required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--readiness',type=Path,required=True);p.add_argument('--readiness-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);need(a.slot=='RUN'and sha(a.readiness)==a.readiness_sha256,'Exact RUN-only candidate readiness')
    spec=STUDY[a.slot];duration=spec['duration'];loop=spec['loop']
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    r=dict(schema='mises-RUN-rate-only-source32-new-byte-full81-v1',pass_all=False,measurements_completed=False,rows=[],joins=[],final_hold_rows=[],violations=[])
    def save():(out/'source-packed-ground.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        author=verify_author(a.study_dir,a.source_sha256,a.author_sha256)
        bpy.ops.wm.open_mainfile(filepath=str(author['candidate']),load_ui=False);subject=GroundScene();rig=subject.rig
        need(len(bpy.data.actions)==32 and assets()==author['preserved_assets']and
             all(actions()[n]==v for n,v in author['preserved25_actions'].items())and subject.reexport17()==author['original17_native_SHA256'],
             'Actual source32/old25/native17/assets unchanged')
        packet,report,values,linear=subject.ground_packet(spec['action']);path=a.study_dir/'animations'/(a.slot+'.bin')
        need(packet==path.read_bytes()and report['actual_loop_or_finite_hold_verified'],'Exact native-format byte/two-cycle/finite hold proof')
        packet,values,path=actual_rate_candidate(read(a.readiness),packet)
        idle=decode_tracks((TEMPLATE/'animations/IDLE.bin').read_bytes(),26);subject.select('MISES_IDLE')
        _,idle_skin,idle_true=subject.sample(0,idle);idle_values=np.asarray([unpack_pose(idle[j].sample(0))for j in range(26)])
        idle_native=world(idle_values,subject.profile);idle_packed=subject.transform(subject.rounded,idle_native)
        idle_gap=hurtbox_distance(idle_skin[subject.body],idle_native,subject.boxes,subject.size)
        idle_basis={n:Matrix(v)for n,v in author['idle_basis'].items()};guide=author['guide']
        names={j['name']:j['index']for j in subject.profile['joints']};feet={s:np.where(subject.owner_ids==names['foot.'+s])[0]for s in'LR'}
        need(all(len(v)>0 for v in feet.values()),'Actual original foot surfaces, not bone markers alone')
        subject.select(spec['action']);maxima={};minimum_floor=math.inf
        for q in range(duration*4+1):
            tick=q/4;_,skin,true=subject.sample(tick,linear);native=world(values[q],subject.profile)
            packed=subject.transform(subject.rounded,native);floating=subject.transform(subject.points,true);targets=trajectory(guide,a.slot,tick)
            sg=hurtbox_distance(skin[subject.body],native,subject.boxes,subject.size)
            ng=hurtbox_distance(packed[subject.body],native,subject.boxes,subject.size)
            obs=dict(source_packed=float(np.linalg.norm(skin-packed,axis=1).max()),codec=float(np.linalg.norm(floating-subject.transform(subject.points,native),axis=1).max()),
                rigid_skin=float(np.linalg.norm(skin-floating,axis=1).max()),body_gap=max(float(sg.max()),float(ng.max())),
                same_vertex_gap_increase=float((sg-idle_gap).max()),root_carry=float(np.abs(native[0][:3,3]-idle_native[0][:3,3]).max())*subject.size,
                fixed_links=0.,local_rotation=0.,local_translation=0.,unapproved_basis=0.,source_goal_error=0.,source_foot_rotation_error=0.,
                native_goal_error=0.,stance_absolute_sole=0.)
            phase={}
            for side in'LR':
                f=rig.pose.bones['foot.'+side];goal=targets['feet'][side];i=names['foot.'+side]
                goal_rt=idle_true[i,:3,3]+np.asarray(subject.a.to_3x3()@(goal-Vector(guide['feet'][side])))
                obs['source_goal_error']=max(obs['source_goal_error'],(f.head-goal).length)
                rot=Quaternion(guide['foot_rotations'][side]).to_matrix()
                obs['source_foot_rotation_error']=max(obs['source_foot_rotation_error'],max(abs(f.matrix.to_3x3()[i][j]-rot[i][j])for i in range(3)for j in range(3)))
                obs['native_goal_error']=max(obs['native_goal_error'],float(np.linalg.norm(native[i][:3,3]-goal_rt))*subject.size)
                source_sole=float(skin[feet[side],1].min());native_sole=float(packed[feet[side],1].min())
                if targets['support'][side]:obs['stance_absolute_sole']=max(obs['stance_absolute_sole'],abs(source_sole),abs(native_sole))
                phase[side]=dict(stance=targets['support'][side],source_goal=list(goal),actual_source_sole=source_sole,actual_packed_sole=native_sole)
            for joint in subject.profile['joints']:
                i,parent=joint['index'],joint['parent'];ls=true[i]if parent is None else np.linalg.inv(true[parent])@true[i];ln=matrix(values[q,i])
                obs['local_rotation']=max(obs['local_rotation'],math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1))))
                obs['local_translation']=max(obs['local_translation'],float(np.abs(ls[:3,3]-ln[:3,3]).max()))
                if i not in subject.profile['authoring']['translation_joints']:
                    obs['fixed_links']=max(obs['fixed_links'],float(np.abs(values[q,i,3:6]-joint['bind_local']['translation']).max()))
                if joint['name']not in ALLOWED:
                    obs['unapproved_basis']=max(obs['unapproved_basis'],max(abs(rig.pose.bones[joint['name']].matrix_basis[i][j]-idle_basis[joint['name']][i][j])for i in range(4)for j in range(4)))
            floor=min(float(skin[:,1].min()),float(packed[:,1].min()),float(skin[:,1].min()-idle_skin[:,1].min()),float(packed[:,1].min()-idle_packed[:,1].min()))
            reasons=[]
            if any(obs[k]>2 for k in('source_packed','codec','body_gap','native_goal_error','stance_absolute_sole'))or floor< -2:reasons.append('unchanged geometry/support/sole/floor2')
            if obs['rigid_skin']>.003:reasons.append('unchanged skin.003')
            if obs['source_goal_error']>2e-5 or obs['source_foot_rotation_error']>2e-5:reasons.append('actual own source target/orientation2e-5')
            if obs['fixed_links']>.1251 or obs['local_rotation']>.00401 or obs['local_translation']>.1252:reasons.append('unchanged local codec/fixed-link guards')
            if obs['root_carry']>.25 or obs['unapproved_basis']>2e-5:reasons.append('fixed root/compat/left book chain')
            row=dict(tick=tick,**obs,floor=floor,phase=phase,source_body_pelvis_motion_is_not_native_TransN=True)
            r['rows'].append(row)
            for k,v in obs.items():maxima[k]=max(maxima.get(k,0.),v)
            minimum_floor=min(minimum_floor,floor)
            if q in(0,duration*4):
                sj=float(np.linalg.norm(skin-idle_skin,axis=1).max());nj=float(np.linalg.norm(packed-idle_packed,axis=1).max());exact=np.array_equal(values[q],idle_values)
                r['joins'].append(dict(tick=tick,source_surface=sj,native_surface=nj,all26_channels_exact_Idle0=exact))
                if sj>.003 or nj>2 or not exact:reasons.append('Idle0 loop or finite endpoint')
            if not loop and tick>=spec['move_end']:
                exact=np.array_equal(values[q],idle_values);source=float(np.linalg.norm(skin-idle_skin,axis=1).max())
                r['final_hold_rows'].append(dict(tick=tick,source_surface=source,all26_channels_exact_Idle0=exact))
                if source>.003 or not exact:reasons.append('actual finite held Idle0')
            if reasons:r['violations'].append(dict(tick=tick,reasons=reasons,measurements=row))
        need(len(r['rows'])==duration*4+1 and len(r['joins'])==2,'Every full source quarter/both joins')
        need(assets()==author['preserved_assets']and all(actions()[n]==v for n,v in author['preserved25_actions'].items())and
             sha(author['candidate'])==a.source_sha256 and baseline()[0]==author['protected41_RAW'],'Audit changed source32/old25/staged41/current27')
        r.update(measurements_completed=True,pass_all=not r['violations'],source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,
            slot=a.slot,loop=loop,quarter_rows=len(r['rows']),join_rows=2,maximum=maxima,minimum_floor=minimum_floor,
            actual_vertices=723,actual_native_faces=1249,owned_hurtboxes=11,source_fps=60,native_format_sha256=sha(path),
            unbound_source_only=True,helper_sha256=sha(__file__),native_velocity_synchronization_or_compiled_binding_or_GPU=False)
        save();need(r['pass_all'],'Actual ground7 source/native geometry failed; preserve complete measurements')
    except BaseException:
        r['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(r['exception'],encoding='utf-8');raise

if __name__=='__main__':main()
