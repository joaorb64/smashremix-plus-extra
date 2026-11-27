"""One private squat arm/fold candidate; no saved source/pose/codec change."""
import argparse
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero import air_pose
from scripts.subzero.author_air_motions import sample
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.audit_air_motions import worlds,transform,region_comparison
from scripts.subzero.motion_source_vertices import correspondence,actual_parity
from scripts.subzero.motion_hurtboxes import descriptors
PACKAGE=ROOT/'extra_characters/SubZero'
ARM_BONES=('upper_arm.L','forearm.L','upper_arm.R','forearm.R')
PRESETS=(.25,)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def redistribute_fold_keys(rig,action,row,guides):
    """Only keys1/2: measured neutral-to-squat3 fold, original foot targets."""
    sample(rig,action,0);neutral_hips={s:rig.pose.bones['thigh.'+s].head.copy()for s in'LR'}
    def fold(side):
        upper,middle,end=(rig.pose.bones[n+'.'+side].head.copy()for n in('thigh','shin','foot'))
        a=middle-upper;b=end-middle
        return math.acos(max(-1.,min(1.,a.dot(b)/(a.length*b.length))))
    start={s:fold(s)for s in'LR'};sample(rig,action,3);finish={s:fold(s)for s in'LR'}
    edits={};rows=[];allowed={'pose.bones["pelvis"].location'}|{'pose.bones["'+n+'.'+side+'"].rotation_euler'for n in('thigh','shin','foot')for side in'LR'}
    before={ (c.data_path,c.array_index):[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation)for k in c.keyframe_points]for c in _curves(action)}
    for tick in(1,2):
        sample(rig,action,tick);bases={b.name:b.matrix_basis.copy()for b in rig.pose.bones};old_euler={b.name:b.rotation_euler.copy()for b in rig.pose.bones}
        foot_rotations={side:rig.pose.bones['foot.'+side].matrix.to_3x3().copy()for side in'LR'}
        guide=guides['JUMP_SQUAT',tick];targets={side:Vector(q)for side,q in guide['targets'].items()};sides=[]
        for side in'LR':
            upper,middle,end=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'));a=(middle.bone.head_local-upper.bone.head_local).length;b=(end.bone.head_local-middle.bone.head_local).length
            target_fold=start[side]+(finish[side]-start[side])*tick/3
            distance2=a*a+b*b+2*a*b*math.cos(target_fold);target=targets[side];hip=neutral_hips[side];horizontal=(target.x-hip.x)**2+(target.y-hip.y)**2
            if distance2<=horizontal:raise ValueError('Actual target does not admit the measured leg-fold construction')
            shift=target.z+math.sqrt(distance2-horizontal)-hip.z
            sides.append(dict(side=side,upper_m=a,lower_m=b,neutral_fold_radians=start[side],squat3_fold_radians=finish[side],target_fold_radians=target_fold,derived_hip_shift_m=shift,unchanged_original_foot_target=list(target)))
        shift=max(r['derived_hip_shift_m']for r in sides);original=guide['acting']['source_pelvis_vertical_acting_m'];rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=bases[bone.name]
        bpy.context.view_layer.update();pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,shift-original))@pelvis.matrix;bpy.context.view_layer.update()
        for side in'LR':
            air_pose.checked_solve(rig,side,targets[side],'leg','JUMP_SQUAT',tick,guide['acting']['gather'])
            actual=rig.pose.bones['foot.'+side];rotation_error=max(abs(actual.matrix.to_3x3()[r][c]-foot_rotations[side][r][c])for r in range(3)for c in range(3))
            if rotation_error>2e-5:raise ValueError('Target-preserving redistribution changed original foot world orientation')
        edits['pose.bones["pelvis"].location',tick]=list(pelvis.location)
        for side in'LR':
            for name in('thigh','shin','foot'):
                bone=rig.pose.bones[name+'.'+side];edits['pose.bones["'+bone.name+'"].rotation_euler',tick]=list(bone.matrix_basis.to_euler('XYZ',old_euler[bone.name]))
        rows.append(dict(tick=tick,original_hip_shift_m=original,new_common_hip_shift_m=shift,common_selection='Maximum derived shift: no side folds more than its measured linear-angle target',per_side=sides,actual_new_fold_radians={side:fold(side)for side in'LR'}))
    for curve in _curves(action):
        if curve.data_path not in allowed:continue
        saved=before[curve.data_path,curve.array_index]
        for key in curve.keyframe_points:
            tick=round(key.co.x)
            if tick in(1,2):key.co.y=edits[curve.data_path,tick][curve.array_index]
        curve.update()
        for key,old in zip(curve.keyframe_points,saved):
            if key.co.x not in(1,2):key.handle_left=old[1];key.handle_right=old[2]
    action.update_tag();rig.update_tag(refresh={'OBJECT'});bpy.context.scene.frame_set(-3);bpy.context.view_layer.update()
    for row_check in rows:
        tick=row_check['tick'];sample(rig,action,tick)
        for path,values in [(path,v)for(path,t),v in edits.items()if t==tick]:
            name=path.split('"')[1];bone=rig.pose.bones[name];actual=bone.location if path.endswith('location')else bone.rotation_euler
            if max(abs(a-b)for a,b in zip(actual,values))>2e-6:raise ValueError('Actual edited key evaluation does not match intended source value')
        for side,target in guides['JUMP_SQUAT',tick]['targets'].items():
            if (rig.pose.bones['foot.'+side].head-Vector(target)).length>5e-5:raise ValueError('Re-evaluated private source foot target drifted')
    for curve in _curves(action):
        old=before[curve.data_path,curve.array_index]
        for key,previous in zip(curve.keyframe_points,old):
            if curve.data_path not in allowed or key.co.x not in(1,2):
                if (list(key.co),list(key.handle_left),list(key.handle_right),key.interpolation)!=tuple(previous):raise ValueError('Redistribution changed an undeclared source key/handle')
    return rows


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease only')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve all previous amplitude probes')
    result=dict(pass_all=False,presets=list(PRESETS),candidates=[],source_saved=False,canonical_or_original_action_edited=False)
    current=None
    try:
        author=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);failed=json.loads((args.study_dir/'audit-v1/source-native-air-audit.json').read_text(encoding='utf-8'))
        if sha(source)!=author['candidate_sha256']or failed['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Exact failed first source and unchanged72 required')
        profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));reference=json.loads((args.study_dir.parent/'reference-v1/reference.json').read_text(encoding='utf-8'));size=reference['actual_attribute_size']
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=snapshot();row=author['motion_tuning']['JUMP_SQUAT'];original=bpy.data.actions[row['action_name']];guides={(r['slot'],r['tick']):r for r in author['source_ground_guides']};approved=json.loads((args.study_dir.parent/'arm-sweep-v1.json').read_text(encoding='utf-8'));approved25=next(c for c in approved['candidates']if c['amplitude']==.25)
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=741:raise ValueError('Actual selected741-face body required')
        clouds={}
        for triangle in geometry.tris:
            for corner in triangle.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        clouds={i:np.asarray(sorted(points),float)for i,points in clouds.items()};C=np.eye(4);C[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(C);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
        records=correspondence(scene,rig,profile,C,bind,geometry);hurt_raw,boxes=descriptors((PACKAGE/'main.bin').read_bytes(),profile);envelope={int(k):v for k,v in failed['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native'].items()}
        def source_pose(action,tick):
            sample(rig,action,tick)
            return[C@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@Ci@bind[j['index']]for j in profile['joints']]
        def evaluated():
            graph=bpy.context.evaluated_depsgraph_get();output={}
            for name in records:
                obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                try:
                    if len(mesh.vertices)!=len(records[name]['owners']):raise ValueError('Actual source topology differs')
                    m=C@np.asarray(obj.matrix_world);points=np.asarray([v.co for v in mesh.vertices],float);output[name]=transform(points,m)
                finally:obj.to_mesh_clear()
            return output
        def soles(points):return{i:min(float(points[n][r['owners']==i,1].min())*size for n,r in records.items()if np.any(r['owners']==i))for i in(19,24)}
        def floor(points):return min(float(v[:,1].min())*size for v in points.values())
        def mesh_error(left,right):return max(float(np.linalg.norm(left[n]-right[n],axis=1).max())*size for n in left)
        def curve_contract(action,nonarm=False):
            rows=[]
            for curve in _curves(action):
                is_arm=any(curve.data_path=='pose.bones["'+n+'"].rotation_euler'for n in ARM_BONES)
                if nonarm and is_arm:continue
                rows.append(dict(path=curve.data_path,index=curve.array_index,keys=[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation)for k in curve.keyframe_points]))
            return rows
        original_nonarm=curve_contract(original,True);bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'));neutral=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);neutral_world=source_pose(bpy.data.actions[bindings['IDLE']['action']],0);neutral_mesh=evaluated();base_source_soles=soles(neutral_mesh);base_source_floor=floor(neutral_mesh)
        baseline=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile);base_native_soles={i:float(transform(clouds[i],baseline[i])[:,1].min())*size for i in(19,24)};base_native_floor=min(float(transform(points,baseline[i])[:,1].min())*size for i,points in clouds.items())
        old_jumps={}
        for slot in('JUMP_F','JUMP_B'):
            source_pose(bpy.data.actions[author['motion_tuning'][slot]['action_name']],0);old_jumps[slot]=evaluated()
        template=inspect.getsource(air_pose.pose)
        replacements={'(.09*acting+.008*lag)':'(.09*acting*ARM_AMPLITUDE+.008*lag)','-.10*acting-.006*lag':'-.10*acting*ARM_AMPLITUDE-.006*lag','.18*acting+.006*lag':'.18*acting*ARM_AMPLITUDE+.006*lag'}
        for old,new in replacements.items():
            if template.count(old)!=1:raise ValueError('Original frozen pose target expression differs')
            template=template.replace(old,new)
        result.update(source_sha256=sha(source),original_body_sha256=sha(args.study_dir/'body-animations/JUMP_SQUAT.bin'),actual_native_faces=741,only_source_rotation_bones=ARM_BONES,unchanged_nonarm_curve_sha256=hashlib.sha256(json.dumps(original_nonarm,sort_keys=True).encode()).hexdigest(),hurt_descriptor_sha256=hashlib.sha256(hurt_raw).hexdigest(),near_collinear_rest_elbow_plane_not_used=True)
        for amplitude in PRESETS:
            current=original.copy();current.name='__SUBZERO_TAKEOFF_FIT_'+str(amplitude)
            record=dict(amplitude=amplitude,quarter_samples=[],hurtbox_rows=[],violations=[],temporary_action_only=True)
            if amplitude!=1.:
                namespace=dict(air_pose.__dict__);namespace['ARM_AMPLITUDE']=amplitude;exec(compile(template,'<private SubZero arm preset>','exec'),namespace);private_pose=namespace['pose'];angles={};previous={}
                for tick in range(row['duration_ticks']+1):
                    private_pose(rig,'JUMP_SQUAT',tick,row,neutral,neutral,None,Matrix(profile['authoring_to_runtime']).inverted());angles[tick]={}
                    for name in ARM_BONES:
                        matrix=rig.pose.bones[name].matrix_basis;angle=matrix.to_euler('XYZ',previous[name])if name in previous else matrix.to_euler('XYZ');previous[name]=angle.copy();angles[tick][name]=list(angle)
                for curve in _curves(current):
                    names=[n for n in ARM_BONES if curve.data_path=='pose.bones["'+n+'"].rotation_euler']
                    if not names:continue
                    for key in curve.keyframe_points:
                        tick=round(key.co.x)
                        if abs(tick-key.co.x)>1e-8:raise ValueError('First candidate unexpectedly has fractional source keys')
                        key.co.y=angles[tick][names[0]][curve.array_index]
                    curve.update()
                current.update_tag();rig.update_tag(refresh={'OBJECT'});scene.frame_set(-3);bpy.context.view_layer.update()
            if curve_contract(current,True)!=original_nonarm:raise ValueError('Private preset changed legs/torso or any nonarm curve')
            preliminary,unused=export_action(profile,rig,current,loop=False)
            if hashlib.sha256(preliminary).hexdigest()!=approved25['native_body_sha256']:raise ValueError('The frozen .25 source/export control must remain exact before leg redistribution')
            preserved_times=(0,3,4,5,6,7,8,9,10,11);preserved_meshes={}
            for t in preserved_times:source_pose(current,t);preserved_meshes[t]=evaluated()
            fold_rows=redistribute_fold_keys(rig,current,row,guides)
            for t in preserved_times:
                source_pose(current,t)
                if mesh_error(evaluated(),preserved_meshes[t])>.003:raise ValueError('Fold redistribution changed an undeclared integer pose')
            binary,report=export_action(profile,rig,current,loop=False);tracks=decode_tracks(binary,26)
            control_tracks=decode_tracks(preliminary,26)
            representation=[]
            for t in preserved_times:
                for i in range(26):
                    if tracks[i].sample(t)!=control_tracks[i].sample(t):representation.append(dict(tick=t,joint=i,old_words=list(control_tracks[i].sample(t)),new_words=list(tracks[i].sample(t))))
                old_world=worlds(control_tracks,t,profile);new_world=worlds(tracks,t,profile)
                seam=max(float(np.linalg.norm(transform(points,old_world[i])-transform(points,new_world[i]),axis=1).max())*size for i,points in clouds.items())
                if seam>2:raise ValueError('Encoded representation at an unchanged source key escapes existing2-native visible seam bound')
            record.update(target_preserving_fold_keys=fold_rows,only_floor_keys=[1,2],other_integer_source_poses_preserved=True,preserved_source_key_native_word_differences=representation,original_foot_targets_preserved=True,pre_fold_control_native_sha256=hashlib.sha256(preliminary).hexdigest())
            record.update(native_body_sha256=hashlib.sha256(binary).hexdigest(),native_body_hex=binary.hex(),pre_fold_nonarm_curves_raw_exact=True,export_report=report)
            if amplitude!=.25:raise ValueError('Only the approved single candidate is allowed')
            maximum_motion=maximum_total=maximum_source_support=maximum_native_support=0.;samples={}
            for step in range(row['duration_ticks']*4+1):
                tick=step/4;src=source_pose(current,tick);skin=evaluated();native=worlds(tracks,tick,profile);parity=actual_parity(records,skin,src,native,size);maximum_total=max(maximum_total,parity['actual_evaluated_source_packed_vertex_default']);motion=0.;worst=None
                for i,points in clouds.items():
                    errors=np.linalg.norm(transform(points,src[i])-transform(points,native[i]),axis=1)*size;at=int(errors.argmax())
                    if float(errors[at])>motion:motion=float(errors[at]);worst=dict(joint=i,point=points[at].tolist())
                maximum_motion=max(maximum_motion,motion);source_feet={i:v-base_source_soles[i]for i,v in soles(skin).items()};native_feet={i:float(transform(clouds[i],native[i])[:,1].min())*size-base_native_soles[i]for i in(19,24)};source_support=max(map(abs,source_feet.values()));native_support=max(map(abs,native_feet.values()));maximum_source_support=max(maximum_source_support,source_support);maximum_native_support=max(maximum_native_support,native_support)
                source_floor=floor(skin)-base_source_floor;native_floor=min(float(transform(points,native[i])[:,1].min())*size for i,points in clouds.items())-base_native_floor
                lowest_value,lowest_joint,lowest_point=min((float(transform(points,native[i])[:,1].min()),i,points[int(np.argmin(transform(points,native[i])[:,1]))].tolist())for i,points in clouds.items());source_name,source_index=min(((name,int(points[:,1].argmin()))for name,points in skin.items()),key=lambda pair:skin[pair[0]][pair[1],1])
                quarter=dict(source_signed_soles_native=source_feet,native_signed_soles_native=native_feet,native_lowest_joint=lowest_joint,native_lowest_bone=profile['joints'][lowest_joint]['name'],native_lowest_local_vertex=lowest_point,actual_source_lowest_object=source_name,actual_source_lowest_vertex=source_index,actual_source_lowest_owner=int(records[source_name]['owners'][source_index]),actual_source_lowest_world_point=skin[source_name][source_index].tolist(),tick=tick,motion_vertex_error_native=motion,evaluated_vertex_error_native=parity['actual_evaluated_source_packed_vertex_default'],worst=worst,source_support_native=source_support,native_support_native=native_support,source_floor_delta_native=source_floor,native_floor_delta_native=native_floor,**parity);record['quarter_samples'].append(quarter)
                if motion>2 or parity['actual_evaluated_source_packed_vertex_default']>2:record['violations'].append(dict(kind='strict2_source_native_mesh',**quarter))
                if min(source_feet.values())< -2 or min(native_feet.values())< -2 or source_floor< -2 or native_floor< -2 or source_support>2 or native_support>2:record['violations'].append(dict(kind='unchanged_ground_support_floor',**quarter))
                for box in boxes:
                    comparison=region_comparison(box,src,native,clouds,envelope[box['engine_joint']]);record['hurtbox_rows'].append(dict(tick=tick,**comparison))
                    if not comparison['within_unchanged_inherited_envelope']:record['violations'].append(dict(kind='unchanged_inherited_region',tick=tick,**comparison))
                if tick in(0.,3.,4.,11.):samples[tick]=skin
            hold_error=mesh_error(samples[3.],samples[4.]);end_error=mesh_error(samples[11.],neutral_mesh);handoffs={s:mesh_error(samples[3.],q)for s,q in old_jumps.items()}
            if hold_error>.003 or end_error>.003:raise ValueError('Private preset changed shared hold/neutral boundary equality')
            prospective={}
            for jump_slot in('JUMP_F','JUMP_B'):
                private_pose(rig,jump_slot,0,author['motion_tuning'][jump_slot],neutral,neutral,None,Matrix(profile['authoring_to_runtime']).inverted());prospective[jump_slot]=mesh_error(evaluated(),samples[3.])
            if max(prospective.values())>.003:raise ValueError('Coherent private .25 jump starts do not match the unchanged shared squat3 pose')
            record.update(prospective_coherent_source_jump0_joins_native=prospective,prospective_jump_starts_are_source_only_not_exported=True)
            record.update(strict_preset_pass=not record['violations'],maximum_motion_vertex_native=maximum_motion,maximum_evaluated_vertex_native=maximum_total,maximum_source_support_native=maximum_source_support,maximum_native_support_native=maximum_native_support,shared3_4_actual_mesh_error_native=hold_error,terminal_Idle_actual_mesh_error_native=end_error,old_unchanged_ground_jump_handoff_deltas_native=handoffs,changed_jump_handoff_requires_coherent_future_source_group=any(v>.003 for v in handoffs.values()))
            rig.animation_data.action=None;bpy.data.actions.remove(current,do_unlink=True);current=None
            if compare(before,snapshot()):raise ValueError('Private copied-source sweep changed original saved53 Actions/art')
            result['candidates'].append(record)
        if len(result['candidates'])!=1 or any(len(c['quarter_samples'])!=45 or len(c['hurtbox_rows'])!=495 for c in result['candidates']):raise ValueError('Exactly one preset/full45quarters/eleven regions required')
        passing=[c for c in result['candidates']if c['strict_preset_pass']]
        if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Read-only sweep changed source/canonical72')
        result.update(pass_all=True,helper_sha256=sha(__file__),strict_passing_amplitudes=[c['amplitude']for c in passing],largest_strict_passing_amplitude=passing[0]['amplitude']if passing else None,canonical72_unchanged=True,all_original53_action_curves_preserved=True,no_saved_derivative=True,visual_acceptance_not_claimed=True,one_target_preserving_candidate_only=True)
    except BaseException as error:result['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());raise
    finally:
        if current is not None:rig.animation_data.action=None;bpy.data.actions.remove(current,do_unlink=True)
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pass_all=True,presets=1,passing=result['strict_passing_amplitudes'],output=str(args.output))),flush=True)


if __name__=='__main__':main()
