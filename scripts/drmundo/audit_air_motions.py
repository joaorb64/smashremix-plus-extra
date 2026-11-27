"""Actual5295-face/104-cleaver air body quarters and unchanged11 hurtcaps.

Body-space checks are equivalent under the shared invertible hidden prefix;
native whole-clock root composition is recorded separately. Air terrain/world
clearance remains pending a real nominal-world witness, not a fabricated floor.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.native_recovery import local
from scripts.drmundo.air_data import SLOTS
from scripts.drmundo.air_layout import native_clip,split_body,hidden_record

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def transform(q,m):return q@m[:3,:3].T+m[:3,3]
def worlds(tracks,t,profile):
    result=[]
    for j in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(t))));result.append(m if j['parent']is None else result[j['parent']]@m)
    return result


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Keep all prior audits')
    output.mkdir(parents=True);result=dict(pass_all=False,quarter_samples=[],hurtbox_coverage=[],integer_root_compositions=[],violations=[])
    def save(): (output/'source-native-air-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));phase=json.loads(a.native_phase.read_text(encoding='utf-8'))
        if sha(source)!=author['candidate_sha256']or sha(a.native_phase)!=author['native_phase_sha256']or sha(a.reference_dir/'reference.json')!=author['reference_sha256']or not phase['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Exact reviewed own source/native/baseline239 identities required')
        profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];integration=json.loads((PACKAGE/'classic-integration.json').read_text(encoding='utf-8'))
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=5295:raise ValueError('Actual classic5295 faces required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];contract=json.loads(scene['drmundo_air_original_source_contract'])
        if len(contract['actions'])!=44 or compare(contract,snapshot())or len(bpy.data.actions)!=54:raise ValueError('All44 old plus10 new Actions/art/rig required')
        if author['original44_pose_markers']!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in author['original44_pose_markers']}:raise ValueError('Old source markers changed')
        mesh=bpy.data.objects['DrMundo_Riot_import'].data;attribute=mesh.attributes['ClassicSourceWeapon'];to_hand=runtime_world_matrices(profile)[12].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4();held=[[tuple(round(v)for v in to_hand@mesh.vertices[i].co)for i in face.vertices]for face in mesh.polygons if attribute.data[face.index].value]
        if len(held)!=104:raise ValueError('Actual held104 source faces required')
        remaining=Counter(tuple(sorted(face))for face in held);clouds={};body={}
        for tri in geometry.tris:
            i=tri.corners[0][0];q=[tuple(c[1])for c in tri.corners];clouds.setdefault(i,set()).update(q);key=tuple(sorted(q))
            if i==12 and remaining[key]:remaining[key]-=1
            else:body.setdefault(i,set()).update(q)
        if any(remaining.values()):raise ValueError('Source-held104 attribution differs from actual native model')
        clouds={i:np.asarray(sorted(q),float)for i,q in clouds.items()};body={i:np.asarray(sorted(q),float)for i,q in body.items()};boxes=[]
        for i,declared in enumerate(integration['body_hurtboxes']):
            joint,placement,grabbable,*v=struct.unpack_from('>3i6f',main,profile['engine']['attribute_offset']+0x104+i*36)
            if joint!=declared['engine_joint']or len(v)!=6:raise ValueError('Actual calibrated hurtbox identity differs')
            boxes.append((joint,np.asarray(v[:3]),np.asarray(v[3:])/2,declared['source_body_joints']))
        if len(boxes)!=11:raise ValueError('All eleven calibrated hurtboxes required')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];bind_matrices=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind_matrices]
        obj=bpy.data.objects['DrMundo_Riot_import'];modifiers=[m for m in obj.modifiers if m.type=='ARMATURE']
        if len(modifiers)!=1 or modifiers[0].object!=rig or not modifiers[0].show_viewport or not modifiers[0].show_render or obj.hide_render:raise ValueError('Actual visible selected mesh must evaluate its preserved armature modifier')
        used=sorted({i for face in mesh.polygons for i in face.vertices});positions={i:n for n,i in enumerate(used)};names={j['name']:j['index']for j in profile['joints']};vertex_owner={};local_float={};local_integer={};native_points={i:set(map(tuple,q))for i,q in clouds.items()};to_bone={j:bind_matrices[j].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()@obj.matrix_world for j in range(26)}
        for index in used:
            vertex=mesh.vertices[index];influences=[g for g in vertex.groups if g.weight>1e-6]
            if len(influences)!=1 or abs(influences[0].weight-1)>1e-6:raise ValueError('Actual source skin is not the preserved rigid one-bone contract: '+str(index))
            group=obj.vertex_groups[influences[0].group].name
            if group not in names:raise ValueError('Source skin owner is outside native profile: '+group)
            owner=names[group];point=tuple(to_bone[owner]@vertex.co);rounded=tuple(round(v)for v in point)
            if rounded not in native_points.get(owner,set()):raise ValueError('Evaluated source vertex has no actual native point/owner: '+str((index,owner,point,rounded)))
            vertex_owner[index]=owner;local_float[index]=point;local_integer[index]=rounded
        actual_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geometry.tris);source_faces=Counter()
        for face in mesh.polygons:
            if len(face.vertices)!=3 or len({vertex_owner[i]for i in face.vertices})!=1:raise ValueError('Actual selected source face is not a native rigid triangle')
            owner=vertex_owner[face.vertices[0]];source_faces[owner,tuple(sorted(local_integer[i]for i in face.vertices))]+=1
        if source_faces!=actual_faces:raise ValueError('Full5295 source/native face-and-owner correspondence differs')
        owner_groups={j:np.asarray([positions[i]for i in used if vertex_owner[i]==j],int)for j in set(vertex_owner.values())};float_groups={j:np.asarray([local_float[i]for i in used if vertex_owner[i]==j],float)for j in owner_groups};integer_groups={j:np.asarray([local_integer[i]for i in used if vertex_owner[i]==j],float)for j in owner_groups}
        def rigid_points(matrices,rounded):
            points=np.empty((len(used),3));groups=integer_groups if rounded else float_groups
            for j,indices in owner_groups.items():points[indices]=transform(groups[j],matrices[j])
            return points
        def evaluated_points():
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
            try:
                if len(data.vertices)!=len(mesh.vertices)or len(data.polygons)!=len(mesh.polygons):raise ValueError('Evaluated source topology changed')
                world=conversion@np.asarray(evaluated.matrix_world);return np.asarray([(world@np.asarray((*data.vertices[i].co,1.)))[:3]for i in used])
            finally:evaluated.to_mesh_clear()
        def source_pose(name,t):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(t);scene.frame_set(whole,subframe=t-whole);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
        baseline=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile);basefloor=min(float(transform(q,baseline[i])[:,1].min())*size for i,q in clouds.items());soles={i:float(transform(clouds[i],baseline[i])[:,1].min())*size for i in(19,24)};root_rows={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1}
        source_pose('DRMUNDO_IDLE',0);idle_skin=evaluated_points();idle_native=rigid_points(baseline,True);source_basefloor=float(idle_skin[:,1].min())*size;source_soles={j:float(idle_skin[owner_groups[j],1].min())*size for j in(19,24)};source_pose('DRMUNDO_RUN',0);run_skin=evaluated_points();run_native=rigid_points(worlds(decode_tracks((PACKAGE/'animations/RUN.bin').read_bytes(),26),0,profile),True);mesh_cache={}
        result.update(source_sha256=sha(source),model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),actual_native_faces=5295,actual_held_cleaver_faces=104,original44_source_and239_inputs_exact=True,original43_native_clip_hashes=author['original_native_clips'],maximum_source_native_vertex_default_native=0.,maximum_fixed_link_error_native=0.,maximum_hurtbox_outside_native=-math.inf,maximum_source_hurtbox_outside_native=-math.inf,minimum_ground_body_floor_delta_native=math.inf,minimum_ground_boot_floor_delta_native=math.inf,maximum_ground_support_sole_delta_native=0.,maximum_model_root_horizontal_carry_native=0.,maximum_quarter_leg_angle_radians=0.,native_whole_clock_root_rows_sha256=sha(a.native_phase),body_quarter_prefix_equivalence='inverse(H*bone)*(H*child)=inverse(bone)*child; shared invertible prefix cancels exactly',air_nominal_world_clearance_pending=True)
        rounding_bound=math.sqrt(3)/2*size
        result.update(actual_evaluated_source_vertices=len(used),actual_source_native_face_and_owner_counter_exact=True,actual_armature_modifier_evaluated=True,maximum_actual_source_skin_to_rigid_FK_native=0.,maximum_actual_evaluated_source_to_native_vertex_default_native=0.,maximum_measured_source_model_rounding_native=0.,theoretical_vertex_rounding_bound_native=rounding_bound,actual_evaluated_total_bound_policy='unchanged2native motion codec +sqrt(3)/2*actualSize integer vertex grid +independently measured skin term; fixed1e-5 numeric epsilon',maximum_actual_evaluated_source_ground_support_sole_native=0.,actual_evaluated_RUN0_to_Idle0_vertex_native=float(np.linalg.norm(run_skin-idle_skin,axis=1).max())*size,actual_skin_and_composed_mesh_joins=[])
        for slot in SLOTS:
            row=author['motion_tuning'][slot];duration=row['duration_ticks'];binary=(folder/'animations'/f'{slot}.bin').read_bytes();body_binary=(folder/'body-animations'/f'{slot}.bin').read_bytes();tracks=split_body(slot,binary,body_binary,reference);root=hidden_record(slot,reference);action=bpy.data.actions[row['action_name']];again,unused=export_action(profile,rig,action,loop=row['loop'])
            if again!=body_binary or native_clip(slot,again,reference)!=binary or sha(folder/'animations'/f'{slot}.bin')!=author['actions'][slot]['sha256']:raise ValueError('Actual saved source/mixed native bytes differ: '+slot)
            previous=None;ground=slot in('RUN_TURN','JUMP_SQUAT','LANDING_LIGHT','LANDING_HEAVY')
            for step in range(duration*4+1):
                tick=step/4;native=worlds(tracks,tick,profile);src=source_pose(row['action_name'],tick);skin=evaluated_points();source_float=rigid_points(src,False);source_rounded=rigid_points(src,True);native_corresponding=rigid_points(native,True);skin_error=np.linalg.norm(skin-source_float,axis=1)*size;model_rounding=np.linalg.norm(source_float-source_rounded,axis=1)*size;motion_error=np.linalg.norm(source_rounded-native_corresponding,axis=1)*size;evaluated_error=np.linalg.norm(skin-native_corresponding,axis=1)*size;error=0.;worst=None
                result['maximum_actual_source_skin_to_rigid_FK_native']=max(result['maximum_actual_source_skin_to_rigid_FK_native'],float(skin_error.max()));result['maximum_actual_evaluated_source_to_native_vertex_default_native']=max(result['maximum_actual_evaluated_source_to_native_vertex_default_native'],float(evaluated_error.max()));result['maximum_measured_source_model_rounding_native']=max(result['maximum_measured_source_model_rounding_native'],float(model_rounding.max()))
                if float(skin_error.max())>.003:result['violations'].append(dict(kind='actual_source_skin_deformation',slot=slot,tick=tick,error=float(skin_error.max()),vertex=used[int(skin_error.argmax())]))
                if float(model_rounding.max())>rounding_bound+1e-5:result['violations'].append(dict(kind='theoretical_integer_vertex_rounding_bound',slot=slot,tick=tick,error=float(model_rounding.max()),fixed_bound=rounding_bound))
                if np.any(evaluated_error>2+rounding_bound+skin_error+1e-5):result['violations'].append(dict(kind='actual_evaluated_total_fixed_quantization_bound',slot=slot,tick=tick,error=float(evaluated_error.max()),fixed_motion_bound=2.,fixed_model_grid_bound=rounding_bound,measured_skin_term=float(skin_error.max())))
                if np.any(evaluated_error>skin_error+model_rounding+motion_error+1e-5):raise ValueError('Actual evaluated source/native correspondence exceeds independently derived skin/model/motion bound')
                for i,q in clouds.items():
                    errors=np.linalg.norm(transform(q,native[i])-transform(q,src[i]),axis=1)*size;position=int(errors.argmax())
                    if float(errors[position])>error:error=float(errors[position]);worst=dict(joint=i,point=q[position].tolist())
                result['maximum_source_native_vertex_default_native']=max(result['maximum_source_native_vertex_default_native'],error)
                if error>2:result['violations'].append(dict(kind='source_native_vertex',slot=slot,tick=tick,error=error,worst=worst))
                fixed=0.
                for j in profile['joints']:
                    values=unpack_pose(tracks[j['index']].sample(tick))
                    if any(abs(v-1)>1e-6 for v in values[6:]):raise ValueError('Air motion scales a limb')
                    if j['index']not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.max(np.abs(np.asarray(values[3:6])-j['bind_local']['translation']))))
                result['maximum_fixed_link_error_native']=max(result['maximum_fixed_link_error_native'],fixed);carry=float(np.max(np.abs(native[0][[0,2],3]-baseline[0][[0,2],3])));result['maximum_model_root_horizontal_carry_native']=max(result['maximum_model_root_horizontal_carry_native'],carry)
                angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@src[i][:3,:3])-1)/2,-1,1)))for i in(16,17,18,19,21,22,23,24));previous=src;result['maximum_quarter_leg_angle_radians']=max(result['maximum_quarter_leg_angle_radians'],angle)
                if fixed>.1251 or carry>.25 or angle>=.5:result['violations'].append(dict(kind='fixed_link_root_or_continuity',slot=slot,tick=tick,fixed_link=fixed,rootcarry=carry,leg_angle=angle))
                record=dict(slot=slot,tick=tick,maximum_actual_source_native_vertex_native=error,worst=worst,maximum_fixed_link_error_native=fixed,model_root_horizontal_carry_native=carry,quarter_leg_angle_radians=angle,actual_evaluated_skin_to_rigid_FK_native=float(skin_error.max()),actual_evaluated_source_to_native_native=float(evaluated_error.max()),independent_model_rounding_term_native=float(model_rounding.max()),actual_deformation_correspondence_checked=True)
                if ground:
                    bodyfloor=min(float(transform(q,native[i])[:,1].min())*size for i,q in clouds.items())-basefloor;feet={i:float(transform(clouds[i],native[i])[:,1].min())*size-soles[i]for i in(19,24)};support=max(map(abs,feet.values()))if slot!='RUN_TURN'else 0.;result['minimum_ground_body_floor_delta_native']=min(result['minimum_ground_body_floor_delta_native'],bodyfloor);result['minimum_ground_boot_floor_delta_native']=min(result['minimum_ground_boot_floor_delta_native'],*feet.values());result['maximum_ground_support_sole_delta_native']=max(result['maximum_ground_support_sole_delta_native'],support);record.update(body_floor_delta_native=bodyfloor,boot_sole_delta_native=feet,support_error_native=support)
                    if bodyfloor< -2 or min(feet.values())< -2 or support>2:result['violations'].append(dict(kind='ground_floor_support',slot=slot,tick=tick,bodyfloor=bodyfloor,feet=feet,support=support))
                    source_floor=float(skin[:,1].min())*size-source_basefloor;source_feet={j:float(skin[owner_groups[j],1].min())*size-source_soles[j]for j in(19,24)};source_support=max(map(abs,source_feet.values()))if slot!='RUN_TURN'else 0.;result['maximum_actual_evaluated_source_ground_support_sole_native']=max(result['maximum_actual_evaluated_source_ground_support_sole_native'],source_support);record.update(actual_evaluated_source_floor_delta_native=source_floor,actual_evaluated_source_sole_delta_native=source_feet,actual_evaluated_source_support_sole_native=source_support)
                    if source_floor< -2 or min(source_feet.values())< -2 or source_support>2:result['violations'].append(dict(kind='actual_evaluated_source_floor_support',slot=slot,tick=tick,bodyfloor=source_floor,feet=source_feet,support=source_support))
                for joint,center,half,children in boxes:
                    ni=np.linalg.inv(native[joint-4]);si=np.linalg.inv(src[joint-4]);outside=src_outside=-math.inf
                    for child in children:
                        if child-4 not in body:continue
                        q=body[child-4];nr=transform(q,ni@native[child-4]);sr=transform(q,si@src[child-4]);outside=max(outside,float((np.abs(nr-center)-half).max()));src_outside=max(src_outside,float((np.abs(sr-center)-half).max()))
                    result['maximum_hurtbox_outside_native']=max(result['maximum_hurtbox_outside_native'],outside);result['maximum_source_hurtbox_outside_native']=max(result['maximum_source_hurtbox_outside_native'],src_outside);result['hurtbox_coverage'].append(dict(slot=slot,tick=tick,engine_joint=joint,native_outside=outside,source_outside=src_outside))
                    if outside>0 or src_outside>0:result['violations'].append(dict(kind='hurtbox',slot=slot,tick=tick,joint=joint,native_outside=outside,source_outside=src_outside))
                result['quarter_samples'].append(record)
                if step%4==0 and int(tick)in{0,3,4,duration}:
                    prefix=np.eye(4)if root is None or slot=='RUN_TURN'else np.asarray(local(root_rows[slot,int(tick)]['actual_root_trs']));mesh_cache[slot,int(tick)]=(transform(skin,prefix),transform(native_corresponding,prefix))
                if step%4==0 and root is not None:
                    actual=root_rows[slot,int(tick)];prefix=np.eye(4)if slot=='RUN_TURN'else np.asarray(local(actual['actual_root_trs']));composed=[prefix@m for m in native];result['integer_root_compositions'].append(dict(slot=slot,tick=tick,actual_hidden_root_trs=actual['actual_root_trs'],root_detached=slot=='RUN_TURN',root_only_floor_native=min(float(transform(q,composed[i])[:,1].min())*size for i,q in clouds.items()),nominal_world_translation_not_applied=True))
        def mesh_join(label,left,right,source_limit=.003):
            se=float(np.linalg.norm(left[0]-right[0],axis=1).max())*size;ne=float(np.linalg.norm(left[1]-right[1],axis=1).max())*size;result['actual_skin_and_composed_mesh_joins'].append(dict(name=label,actual_evaluated_source_vertex_delta_native=se,actual_packed_visible_vertex_delta_native=ne,source_limit_native=source_limit,unchanged_native_visible_seam_bound=2.))
            if se>source_limit or ne>2:result['violations'].append(dict(kind='actual_composed_mesh_join',name=label,source_error=se,native_error=ne))
        idle_pair=(idle_skin,idle_native);run_pair=(run_skin,run_native);mesh_join('RunTurn0_actual_owned_RUN0',mesh_cache['RUN_TURN',0],run_pair)
        for facing in(-1,1):
            before=np.asarray(local((0,facing*math.pi/2,0,0,0,0,1,1,1)));after=np.asarray(local((0,-facing*math.pi/2,0,0,0,0,1,1,1)));mesh_join('RunTurn28_pre_callback_TopN_vs_loaded_RUN0_facing'+str(facing),tuple(transform(q,before)for q in mesh_cache['RUN_TURN',28]),tuple(transform(q,after)for q in run_pair))
        mesh_join('shared_squat_complete3_to4_hold',mesh_cache['JUMP_SQUAT',3],mesh_cache['JUMP_SQUAT',4])
        for slot,row in author['motion_tuning'].items():
            if slot=='RUN_TURN':continue
            start=mesh_cache['JUMP_SQUAT',3]if slot in('JUMP_F','JUMP_B')else idle_pair;mesh_join(slot+'0_full_actual_mesh_bridge',mesh_cache[slot,0],start)
            if slot=='AIR_JUMP_B':
                retained=root_rows[slot,row['duration_ticks']];h=np.asarray(local(retained['actual_root_trs']));translation=np.eye(4);translation[:3,3]=retained['prospective_pelvis_translation_native'];residual=h@translation;expected=tuple(transform(q,residual)for q in idle_pair);mesh_join('AIR_JUMP_B_terminal_actual_skin_neutral_with_retained_root',mesh_cache[slot,row['duration_ticks']],expected);source_residual=float(np.linalg.norm(expected[0]-idle_skin,axis=1).max())*size;native_residual=float(np.linalg.norm(expected[1]-idle_native,axis=1).max())*size;result['retained_native_root_terminal_residual']=dict(actual_source_skin_vertex_native=source_residual,actual_packed_vertex_native=native_residual,root_rotation_not_cancelled=True)
                if max(source_residual,native_residual)>2:result['violations'].append(dict(kind='retained_root_terminal_residual',source=source_residual,native=native_residual))
            else:mesh_join(slot+'_terminal_actual_mesh_neutral',mesh_cache[slot,row['duration_ticks']],idle_pair)
        after=snapshot()
        if compare(contract,after)or sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Read-only air audit changed source/canonical')
        result.update(pass_all=not result['violations'],quarter_pose_count=len(result['quarter_samples']),hurtbox_rows=len(result['hurtbox_coverage']),new_saved_action_curves={n:after['actions'][n]for n in(row['action_name']for row in author['motion_tuning'].values())},source_saved=False,body_codec_and_hurtbox_bounds_unchanged=True,native_root_quarter_playback_not_claimed=True);save()
        if not result['pass_all']:raise ValueError('Actual air body/floor/11hurtbox audit failed; see complete violations')
        print(json.dumps(dict(pass_all=True,quarters=result['quarter_pose_count'],hurtbox_rows=result['hurtbox_rows'],source_native=result['maximum_source_native_vertex_default_native'])))
    except BaseException as exc:
        import traceback
        result.update(error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()));save();raise


if __name__=='__main__':main()
