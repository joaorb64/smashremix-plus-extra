"""Saved blue741 evaluated skin, air quarters, unchanged inherited exposure and joins.

The actual hidden prefix cancels from body-local comparisons. Whole-clock root
composition is reported separately; nominal launch/world clearance is a later
native service proof, never an artificial airborne floor clamp.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.native_specials import local
from scripts.subzero.air_data import SLOTS
from scripts.subzero.air_layout import native_clip,split_body,hidden_record
from scripts.subzero.motion_source_vertices import correspondence,actual_parity
from scripts.subzero.motion_hurtboxes import descriptors,exposure,REGIONS,CHANNELS

PACKAGE=ROOT/'extra_characters/SubZero'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def transform(points,m):return points@m[:3,:3].T+m[:3,3]


def worlds(tracks,tick,profile):
    result=[]
    for j in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))))
        result.append(m if j['parent']is None else result[j['parent']]@m)
    return result


def inherited_air_envelope(profile,fighter,reference_dir,reference,clouds,boxes):
    """Actual old AIR resources/lock bits, distinct from the ground envelope."""
    maxima={b['engine_joint']:-math.inf for b in boxes};rows=[]
    for slot,row in reference['routes'].items():
        data=(reference_dir/(slot+'.bin')).read_bytes()
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Original inherited air resource changed: '+slot)
        decoded=FT.load(fighter,data,row['resource_table_head'],row['flags'])
        if decoded['note']or decoded['frames']!=row['duration_ticks']+1:raise ValueError('Actual inherited air layout/clock differs')
        for tick in range(decoded['frames']):
            matrices=[]
            for j in profile['joints']:
                i=j['index'];bind=j['bind_local'];rest=(*bind['rotation_radians'],*bind['translation'],*bind['scale'])
                locked=bool(profile['engine']['animation_lock_words'][i//32]>>(31-i%32)&1)and not row['flags']&1
                values=decoded['values'].get(f'joint_{i:02d}',{})
                trs=rest if locked else tuple(values[k][tick]if k in values else v for k,v in zip(CHANNELS,rest))
                m=np.asarray(local(trs));matrices.append(m if j['parent']is None else matrices[j['parent']]@m)
            values={b['engine_joint']:exposure(b,matrices,clouds)for b in boxes}
            maxima={j:max(v,values[j])for j,v in maxima.items()}
            rows.append(dict(slot=slot,tick=tick,signed_joint_local_exposure_native=values))
    return dict(actual_inherited_integer_poses=len(rows),original_animation_lock_words=profile['engine']['animation_lock_words'],
                rows=rows,maximum_signed_joint_local_exposure_native=maxima,
                metric='Actual inherited11-route regional local exposure; original uncovered skin retained, not full skin coverage')


def region_comparison(box,source,native,clouds,old_maximum):
    joint=box['engine_joint']-4;si=np.linalg.inv(source[joint]);ni=np.linalg.inv(native[joint])
    bound=actual=0.
    for engine in REGIONS[box['engine_joint']]:
        i=engine-4
        if i not in clouds:continue
        a=si@source[i];b=ni@native[i];points=clouds[i]
        bound=max(bound,float(np.linalg.norm(a[:3,:3]-b[:3,:3],2))*float(np.linalg.norm(points,axis=1).max())+float(np.linalg.norm(a[:3,3]-b[:3,3])))
        actual=max(actual,float(np.linalg.norm(transform(points,a)-transform(points,b),axis=1).max()))
    if actual>bound+1e-6:raise ValueError('Actual relative point error exceeds composed operator bound')
    source_exposure=exposure(box,source,clouds);native_exposure=exposure(box,native,clouds)
    return dict(engine_joint=box['engine_joint'],inherited_maximum_outside_native=old_maximum,
        new_source_outside_native=source_exposure,new_packed_outside_native=native_exposure,
        actual_source_packed_local_point_delta_native=actual,derived_source_packed_local_operator_bound_native=bound,
        within_unchanged_inherited_envelope=source_exposure<=old_maximum+1e-6 and native_exposure<=old_maximum+bound+1e-6)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing shared lease only')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Preserve all previous audits')
    output.mkdir(parents=True);result=dict(pass_all=False,quarter_samples=[],hurtbox_coverage=[],reach_rows=[],integer_root_compositions=[],actual_skin_and_composed_mesh_joins=[],violations=[])
    def save():(output/'source-native-air-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));phase=json.loads(a.native_phase.read_text(encoding='utf-8'))
        if sha(source)!=author['candidate_sha256']or sha(a.reference_dir/'reference.json')!=author['reference_sha256']or sha(a.native_phase)!=author['native_phase_sha256']or not phase['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Exact own reviewed source/native72 identities required')
        profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=741:raise ValueError('Exact selected blue741-face body required')
        clouds={}
        for triangle in geometry.tris:
            for corner in triangle.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        clouds={i:np.asarray(sorted(points),float)for i,points in clouds.items()}
        if set(clouds)-{e-4 for group in REGIONS.values()for e in group}:raise ValueError('Every rendered native region must enter inherited exposure proof')
        hurt_raw,boxes=descriptors(main,profile);old_envelope=inherited_air_envelope(profile,fighter,a.reference_dir,reference,clouds,boxes)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];contract=json.loads(scene['subzero_air_original_source_contract'])
        if len(contract['actions'])!=43 or compare(contract,snapshot())or len(bpy.data.actions)!=53:raise ValueError('Keep all43 old plus10 new Actions, art, pixels, shaders, rig and unused IDs')
        if author['original43_pose_markers']!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in author['original43_pose_markers']}:raise ValueError('Old43 markers differ')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion)
        rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
        records=correspondence(scene,rig,profile,conversion,bind,geometry)
        for name in records:
            obj=bpy.data.objects[name];mods=[m for m in obj.modifiers if m.type=='ARMATURE']
            if len(mods)!=1 or mods[0].object!=rig or not mods[0].show_viewport or not mods[0].show_render:raise ValueError('Actual saved visible source must evaluate its selected armature')
        def source_pose(name,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
            whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
        def evaluated():
            graph=bpy.context.evaluated_depsgraph_get();points={}
            for name in records:
                obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                try:
                    if len(mesh.vertices)!=len(records[name]['owners']):raise ValueError('Evaluated source topology differs')
                    matrix=conversion@np.asarray(obj.matrix_world);points[name]=np.asarray([(matrix@np.asarray((*v.co,1.)))[:3]for v in mesh.vertices])
                finally:obj.to_mesh_clear()
            return points
        def packed_points(matrices):
            output={}
            for name,record in records.items():
                points=np.empty((len(record['owners']),3))
                for i in sorted(set(record['owners'])):
                    mask=record['owners']==i;points[mask]=transform(record['packed_local'][mask],matrices[i])
                output[name]=points
            return output
        def pair_prefix(pair,matrix):return tuple({name:transform(points,matrix)for name,points in group.items()}for group in pair)
        def point_error(left,right):
            if set(left)!=set(right)or any(left[k].shape!=right[k].shape for k in left):raise ValueError('Full evaluated mesh inventory differs at join')
            return max(float(np.linalg.norm(left[k]-right[k],axis=1).max())*size for k in left)
        def source_soles(meshes):
            return{i:min(float(meshes[name][row['owners']==i,1].min())*size for name,row in records.items()if np.any(row['owners']==i))for i in(19,24)}
        def min_floor(meshes):return min(float(v[:,1].min())*size for v in meshes.values())
        bindings={s:r for s,r in json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8')).items()if isinstance(r,dict)and'action'in r}
        baseline=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile)
        basefloor=min(float(transform(points,baseline[i])[:,1].min())*size for i,points in clouds.items());base_soles={i:float(transform(clouds[i],baseline[i])[:,1].min())*size for i in(19,24)}
        source_pose(bindings['IDLE']['action'],0);idle_pair=(evaluated(),packed_points(baseline));source_basefloor=min_floor(idle_pair[0]);source_base_soles=source_soles(idle_pair[0])
        source_pose(bindings['RUN']['action'],0);run_pair=(evaluated(),packed_points(worlds(decode_tracks((PACKAGE/'animations/RUN.bin').read_bytes(),26),0,profile)))
        root_rows={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1};mesh_cache={}
        source_guides={(r['slot'],r['tick']):r for r in author['source_ground_guides']}
        result.update(source_sha256=sha(source),model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),actual_native_faces=741,all43_old_actions_and72_inputs_exact=True,
            maximum_source_native_vertex_default_native=0.,maximum_actual_evaluated_source_to_native_vertex_default_native=0.,maximum_actual_source_skin_to_rigid_FK_native=0.,maximum_measured_source_model_rounding_native=0.,
            theoretical_vertex_rounding_bound_native=math.sqrt(3)/2*size,maximum_fixed_link_error_native=0.,maximum_model_root_horizontal_carry_native=0.,maximum_quarter_leg_angle_radians=0.,
            minimum_ground_body_floor_delta_native=math.inf,minimum_ground_boot_floor_delta_native=math.inf,maximum_ground_support_sole_delta_native=0.,maximum_actual_evaluated_source_ground_support_sole_native=0.,maximum_actual_source_target_error_m=0.,maximum_actual_source_link_length_error_m=0.,
            inherited_hurtbox_envelope=old_envelope,hurt_descriptor_sha256=hashlib.sha256(hurt_raw).hexdigest(),actual_source_native_face_owner_counter_exact=True,actual_armature_modifier_evaluated=True,
            maximum_actual_evaluated_RUN0_to_Idle0_vertex_native=point_error(run_pair[0],idle_pair[0]),native_whole_clock_root_rows_sha256=sha(a.native_phase),
            body_quarter_prefix_equivalence='Shared invertible hidden prefix cancels in local hurt/FK comparisons; Euclidean errors unchanged by its actual unit rotation',
            actual_evaluated_total_bound_policy='Existing strict2-native source/native and evaluated-mesh guards retained; independently check sqrt(3)/2*Size integer grid plus measured skin term',
            air_nominal_world_clearance_pending=True)
        for slot in SLOTS:
            row=author['motion_tuning'][slot];end=row['duration_ticks'];body=(folder/'body-animations'/f'{slot}.bin').read_bytes();binary=(folder/'animations'/f'{slot}.bin').read_bytes();tracks=split_body(slot,binary,body,reference);root=hidden_record(slot,reference)
            again,detail=export_action(profile,rig,bpy.data.actions[row['action_name']],loop=row['loop'])
            if again!=body or native_clip(slot,again,reference)!=binary or sha(folder/'animations'/f'{slot}.bin')!=author['actions'][slot]['sha256']:raise ValueError('Saved source/body/hidden bytes differ: '+slot)
            decoded=FT.load(fighter,binary,FT.first_pointer_head(binary),row['native_flags'])
            expected_order=[f'joint_{i:02d}'for i in range(25)]
            if root:expected_order=[{1:'TransN',2:'XRotN'}[root['engine_joint']],*expected_order]
            if decoded['frames']!=end+1 or decoded['loop']!=row['loop']or decoded['entries']!=26 or decoded['names']!=expected_order:raise ValueError('Actual new native resource clock/tree differs: '+slot)
            # Ordinary owned source keeps the existing26th unused pointer;
            # actual native model traversal is25 bodies. Mixed is hidden+25.
            expected_note=None if root else '26 entries, the flags 00000001 give 25 joints'
            if decoded['note']!=expected_note:raise ValueError('Actual ordinary/mixed pointer traversal differs: '+slot)
            previous=None;ground=slot in('RUN_TURN','JUMP_SQUAT','LANDING_LIGHT','LANDING_HEAVY')
            for step in range(end*4+1):
                tick=step/4;native=worlds(tracks,tick,profile);src=source_pose(row['action_name'],tick);skin=evaluated();cloud=actual_parity(records,skin,src,native,size)
                rounding=0.;actual_skin=cloud['actual_evaluated_source_rigid_error_native']*size
                for name,record in records.items():
                    for i in sorted(set(record['owners'])):
                        mask=record['owners']==i
                        rounding=max(rounding,float(np.linalg.norm(transform(record['source_local'][mask],src[i])-transform(record['packed_local'][mask],src[i]),axis=1).max())*size)
                error=0.;worst=None
                for i,points in clouds.items():
                    errors=np.linalg.norm(transform(points,src[i])-transform(points,native[i]),axis=1)*size;at=int(errors.argmax())
                    if float(errors[at])>error:error=float(errors[at]);worst=dict(joint=i,point=points[at].tolist())
                result['maximum_source_native_vertex_default_native']=max(result['maximum_source_native_vertex_default_native'],error)
                result['maximum_actual_evaluated_source_to_native_vertex_default_native']=max(result['maximum_actual_evaluated_source_to_native_vertex_default_native'],cloud['actual_evaluated_source_packed_vertex_default'])
                result['maximum_actual_source_skin_to_rigid_FK_native']=max(result['maximum_actual_source_skin_to_rigid_FK_native'],cloud['actual_evaluated_source_rigid_error_native'])
                result['maximum_measured_source_model_rounding_native']=max(result['maximum_measured_source_model_rounding_native'],rounding)
                if rounding>result['theoretical_vertex_rounding_bound_native']+1e-5:result['violations'].append(dict(kind='theoretical_integer_grid_bound',slot=slot,tick=tick,error=rounding))
                if cloud['actual_evaluated_source_packed_vertex_default']>2+result['theoretical_vertex_rounding_bound_native']+actual_skin+1e-5:raise ValueError('Evaluated source/packed exceeds independent fixed motion/grid/skin bound')
                if error>2 or cloud['actual_evaluated_source_packed_vertex_default']>2:result['violations'].append(dict(kind='strict_source_native_vertex',slot=slot,tick=tick,motion_error=error,evaluated_mesh_error=cloud['actual_evaluated_source_packed_vertex_default'],worst=worst))
                fixed=0.
                for j in profile['joints']:
                    values=unpack_pose(tracks[j['index']].sample(tick))
                    if any(abs(v-1)>1e-6 for v in values[6:]):raise ValueError('New air motion scales a native limb')
                    if j['index']not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(values[3:6])-j['bind_local']['translation']).max()))
                carry=float(np.abs(native[0][[0,2],3]-baseline[0][[0,2],3]).max())
                angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@src[i][:3,:3])-1)/2,-1,1)))for i in(16,17,18,19,21,22,23,24));previous=src
                result['maximum_fixed_link_error_native']=max(result['maximum_fixed_link_error_native'],fixed);result['maximum_model_root_horizontal_carry_native']=max(result['maximum_model_root_horizontal_carry_native'],carry);result['maximum_quarter_leg_angle_radians']=max(result['maximum_quarter_leg_angle_radians'],angle)
                if fixed>.1251 or carry>.25 or angle>=.5:result['violations'].append(dict(kind='fixed_link_root_or_continuity',slot=slot,tick=tick,fixed=fixed,rootcarry=carry,legangle=angle))
                record=dict(slot=slot,tick=tick,maximum_actual_source_native_vertex_native=error,worst=worst,maximum_fixed_link_error_native=fixed,model_root_horizontal_carry_native=carry,quarter_leg_angle_radians=angle,**cloud,independent_model_rounding_term_native=rounding)
                for kind,names in(('arm',('upper_arm','forearm','hand')),('leg',('thigh','shin','foot'))):
                    for side in('L','R'):
                        bones=[rig.pose.bones[n+'.'+side]for n in names]
                        a_length=(bones[1].bone.head_local-bones[0].bone.head_local).length;b_length=(bones[2].bone.head_local-bones[1].bone.head_local).length
                        actual_a=(bones[1].head-bones[0].head).length;actual_b=(bones[2].head-bones[1].head).length;distance=(bones[2].head-bones[0].head).length
                        length_error=max(abs(actual_a-a_length),abs(actual_b-b_length));result['maximum_actual_source_link_length_error_m']=max(result['maximum_actual_source_link_length_error_m'],length_error)
                        reach=dict(slot=slot,tick=tick,side=side,limb_kind=kind,upper_m=a_length,lower_m=b_length,actual_upper_m=actual_a,actual_lower_m=actual_b,actual_end_distance_m=distance,actual_link_error_m=length_error)
                        if length_error>5e-5 or distance<abs(a_length-b_length)-1e-6 or distance>a_length+b_length+1e-6:result['violations'].append(dict(kind='actual_source_fixed_link_reach',**reach))
                        result['reach_rows'].append(reach)
                if step%4==0:
                    guide=source_guides[slot,int(tick)];compensation=np.asarray(guide['acting'].get('source_root_translation_compensation_m',(0,0,0)))
                    for side,target in guide['targets'].items():
                        target_error=float(np.linalg.norm(np.asarray(rig.pose.bones['foot.'+side].head)-np.asarray(target)-compensation));result['maximum_actual_source_target_error_m']=max(result['maximum_actual_source_target_error_m'],target_error)
                        if target_error>5e-5:result['violations'].append(dict(kind='saved_source_target',slot=slot,tick=tick,side=side,error_m=target_error))
                    for authored in guide['acting'].get('reach',[]):
                        names=('upper_arm','forearm','hand')if authored['kind']=='arm'else('thigh','shin','foot');side=authored['side'];distance=(rig.pose.bones[names[2]+'.'+side].head-rig.pose.bones[names[0]+'.'+side].head).length
                        if abs(distance-authored['requested_distance_m'])>5e-5:result['violations'].append(dict(kind='saved_source_authored_reach',slot=slot,tick=tick,side=side,limb_kind=authored['kind'],actual_distance_m=distance,authored_distance_m=authored['requested_distance_m']))
                if ground:
                    floor=min(float(transform(points,native[i])[:,1].min())*size for i,points in clouds.items())-basefloor;feet={i:float(transform(clouds[i],native[i])[:,1].min())*size-base_soles[i]for i in(19,24)};support=max(map(abs,feet.values()))if slot!='RUN_TURN'else 0.
                    result['minimum_ground_body_floor_delta_native']=min(result['minimum_ground_body_floor_delta_native'],floor);result['minimum_ground_boot_floor_delta_native']=min(result['minimum_ground_boot_floor_delta_native'],*feet.values());result['maximum_ground_support_sole_delta_native']=max(result['maximum_ground_support_sole_delta_native'],support)
                    source_floor=min_floor(skin)-source_basefloor;source_feet={i:v-source_base_soles[i]for i,v in source_soles(skin).items()};source_support=max(map(abs,source_feet.values()))if slot!='RUN_TURN'else 0.
                    result['maximum_actual_evaluated_source_ground_support_sole_native']=max(result['maximum_actual_evaluated_source_ground_support_sole_native'],source_support)
                    record.update(body_floor_delta_native=floor,boot_sole_delta_native=feet,support_error_native=support,actual_evaluated_source_floor_delta_native=source_floor,actual_evaluated_source_sole_delta_native=source_feet,actual_evaluated_source_support_sole_native=source_support)
                    if floor< -2 or min(feet.values())< -2 or support>2 or source_floor< -2 or min(source_feet.values())< -2 or source_support>2:result['violations'].append(dict(kind='ground_floor_support',**record))
                for box in boxes:
                    comparison=region_comparison(box,src,native,clouds,old_envelope['maximum_signed_joint_local_exposure_native'][box['engine_joint']]);result['hurtbox_coverage'].append(dict(slot=slot,tick=tick,**comparison))
                    if not comparison['within_unchanged_inherited_envelope']:result['violations'].append(dict(kind='inherited_hurt_region',slot=slot,tick=tick,**comparison))
                result['quarter_samples'].append(record)
                if step%4==0:
                    prefix=np.eye(4)if root is None or slot=='RUN_TURN'else np.asarray(local(root_rows[slot,int(tick)]['actual_root_trs']))
                    if int(tick)in{0,3,4,end}:mesh_cache[slot,int(tick)]=pair_prefix((skin,packed_points(native)),prefix)
                    if root:
                        composed=[prefix@m for m in native];result['integer_root_compositions'].append(dict(slot=slot,tick=tick,actual_hidden_root_trs=root_rows[slot,int(tick)]['actual_root_trs'],root_detached=slot=='RUN_TURN',root_only_floor_native=min(float(transform(points,composed[i])[:,1].min())*size for i,points in clouds.items()),nominal_world_translation_not_applied=True))
        def mesh_join(label,left,right):
            source_error=point_error(left[0],right[0]);native_error=point_error(left[1],right[1]);result['actual_skin_and_composed_mesh_joins'].append(dict(name=label,actual_evaluated_source_vertex_delta_native=source_error,actual_packed_visible_vertex_delta_native=native_error,source_limit_native=.003,unchanged_native_visible_seam_bound=2.))
            if source_error>.003 or native_error>2:result['violations'].append(dict(kind='actual_composed_mesh_join',name=label,source_error=source_error,native_error=native_error))
        mesh_join('RunTurn0_actual_owned_RUN0',mesh_cache['RUN_TURN',0],run_pair)
        turn_end=author['motion_tuning']['RUN_TURN']['duration_ticks']
        for facing in(-1,1):
            before=np.asarray(local((0,facing*math.pi/2,0,0,0,0,1,1,1)));after=np.asarray(local((0,-facing*math.pi/2,0,0,0,0,1,1,1)))
            mesh_join('RunTurn_terminal_pre_callback_TopN_vs_loaded_RUN0_facing'+str(facing),pair_prefix(mesh_cache['RUN_TURN',turn_end],before),pair_prefix(run_pair,after))
        mesh_join('shared_squat_complete3_to4_hold',mesh_cache['JUMP_SQUAT',3],mesh_cache['JUMP_SQUAT',4])
        for slot,row in author['motion_tuning'].items():
            if slot=='RUN_TURN':continue
            mesh_join(slot+'0_full_actual_mesh_bridge',mesh_cache[slot,0],mesh_cache['JUMP_SQUAT',3]if slot in('JUMP_F','JUMP_B')else idle_pair)
            if slot=='AIR_JUMP_B':
                retained=root_rows[slot,row['duration_ticks']];root=np.asarray(local(retained['actual_root_trs']));translation=np.eye(4);translation[:3,3]=retained['prospective_pelvis_translation_native'];expected=pair_prefix(idle_pair,root@translation)
                mesh_join('AIR_JUMP_B_terminal_actual_skin_with_retained_root',mesh_cache[slot,row['duration_ticks']],expected)
                residual=dict(actual_source_skin_vertex_native=point_error(expected[0],idle_pair[0]),actual_packed_vertex_native=point_error(expected[1],idle_pair[1]),root_rotation_not_cancelled=True,boundary='Retained root versus real Root2 ejection, separate from same-retained-root zero join')
                result['retained_native_root_terminal_residual']=residual
                if max(residual['actual_source_skin_vertex_native'],residual['actual_packed_vertex_native'])>2:result['violations'].append(dict(kind='retained_root_terminal_residual',**residual))
            else:mesh_join(slot+'_terminal_actual_mesh_neutral',mesh_cache[slot,row['duration_ticks']],idle_pair)
        if compare(contract,snapshot())or sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Audit changed preserved source or canonical72 inputs')
        expected=sum(4*r['duration_ticks']+1 for r in author['motion_tuning'].values())
        if len(result['quarter_samples'])!=expected or len(result['hurtbox_coverage'])!=expected*11:raise ValueError('Full per-slot quarter/eleven-region coverage required')
        result.update(pass_all=not result['violations'],quarter_pose_count=expected,hurtbox_rows=len(result['hurtbox_coverage']),inherited_exposure_not_full_skin_coverage=True,source_saved=False,native_root_quarter_playback_not_claimed=True,body_codec_and_hurtbox_bounds_unchanged=True,live_gameplay_verified=False)
        save()
        if not result['pass_all']:raise ValueError('Actual saved air source/native/exposure audit failed; complete violations retained')
        print(json.dumps(dict(pass_all=True,quarters=expected,hurtbox_rows=len(result['hurtbox_coverage']),source_native=result['maximum_source_native_vertex_default_native'])),flush=True)
    except BaseException as error:
        result['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise


if __name__=='__main__':main()
