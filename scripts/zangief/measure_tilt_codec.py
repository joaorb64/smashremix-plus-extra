"""Strict saved five-tilt source/actual4093-face native geometry audit.

Default TOTAL2/motion2, whole-body/whole-boot floor, fixed native links,
actual selected-source skin, derived own hurt regions and actual status joins.
No inherited failed CrouchWait pose or another fighter's hurt region defaults.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Euler
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.crouch_data import CROUCH
from scripts.zangief.tilt_data import TILTS
from scripts.zangief.tilt_pose import CHANGED as CHANGED_BONES
from scripts.zangief.crouch_hurt import descriptors,derive_regions,outside,compare
from scripts.zangief.pose_coverage import local

PAIRING='bc3af998b1455bd1f8520d63beba5c6f63110fec713ae1db84174659a69e540b'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def transform(q,m):return q@m[:3,:3].T+m[:3,3]
def worlds(profile,tracks,tick):
    out=[]
    for j in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))),float);out.append(m if j['parent']is None else out[j['parent']]@m)
    return out

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--crouch-study',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh strict source/native audit output required')
    SOURCE=a.source_sha256;AUTHOR=a.author_sha256
    if len(SOURCE)!=64 or len(AUTHOR)!=64:raise ValueError('Explicit actual saved source/author identities required')
    out.mkdir(parents=True);result=dict(pass_all=False,measurement_completed=False,acceptance_claimed=False,schema='zangief-full649-codec-measurement-v1',quarters=[],hurt_rows=[],joins=[],contacts={},all_local_rotation_failures=[],other_original_guard_violations=[],per_joint_rotation_maxima={})
    def save():(out/'tilt-codec-measurement.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);package=inspect.PACKAGE;baseline=author['canonical33_RAW']
        if sha(folder/'authoring.json')!=AUTHOR or sha(source)!=SOURCE or not author['pass_all']or not author['save_reload_all_old12_and_new5_reexports_passed']or(author['actual_old_Action_count'],author['actual_new_Action_count'])!=(12,17)or len(author['preserved12_native'])!=12:raise ValueError('Actual saved/reloaded old12+new5 source proof required')
        prior=Path(a.crouch_study);prior_author=json.loads((prior/'authoring.json').read_text(encoding='utf-8'));prior_audit=json.loads((prior/'audit-v1/source-native-crouch-audit.json').read_text(encoding='utf-8'))
        if sha(prior/'authoring.json')!='9eff4389f445a65888e975f91e2ea50f8155f3b7b2ee3e674fa9d9941f1a030e'or sha(prior/'zangief-crouch.blend')!='3aac51be7171af036a0f77e1a82da84a7e1d0d0ed7842c10c59a17fb1a577af7'or sha(prior/'audit-v1/source-native-crouch-audit.json')!='f2895ea51b969becabfa091fadbf57bb9d16aaa43b2431133216060585cdbcbf'or not prior_audit['pass_all']or author['preserved12_actions']!={**prior_author['preserved_actions'],**prior_author['new_actions']}or author['full_crouch_source_packed_visual_review_sha256']!='d44b42494fc1674ba4a7150de849c8e86938e1c711590c93b4bd0d8fd9448074':raise ValueError('Accepted owned crouch/source12 lineage required; no failed inherited projection')
        if any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Preserve all33 actual selected baseline inputs')
        profile=json.loads((package/'profile.json').read_text(encoding='utf-8'));main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        if len(model.tris)!=4093:raise ValueError('Actual selected refined4093-face wrestler required')
        native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris);clouds={}
        for t in model.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1])for c in t.corners)
        clouds={j:np.asarray(sorted(q),float)for j,q in clouds.items()}
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        if len(bpy.data.actions)!=author['actual_new_Action_count']or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in{**author['preserved12_actions'],**author['new5_actions']}.items()):raise ValueError('Actual saved old/new Actions and selected persistent assets changed')
        pairing_path=folder.parent/'crouch-model-pairing-v1/model-pairing.json';pairing=json.loads(pairing_path.read_text(encoding='utf-8'))
        if sha(pairing_path)!=PAIRING or not pairing['measurement_completed']or not pairing['float32_counter_exact_native']or pairing['float32_vertices_missing_native_owner']or pairing['rounding_difference_count']!=6:raise ValueError('Exact completed canonical float32 pairing diagnosis required')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32];canonical_conversion=Matrix(profile['authoring_to_runtime']).to_4x4();canonical_inverse=[m.inverted()for m in bind32];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];names={j['name']:j['index']for j in profile['joints']};objects=[];groups={};float_groups={};int_groups={};source_rounded_groups={};source_faces=Counter();point_meta=[];pairing_rows=[];cursor=0
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
            mesh=obj.data;used=sorted({i for face in mesh.polygons for i in face.vertices});owner={};rounded={};positions={};mods=[m for m in obj.modifiers if m.type=='ARMATURE']
            if len(mods)!=1 or mods[0].object!=rig:raise ValueError('Actual selected source armature modifier differs')
            if max(abs(obj.matrix_world[r][c]-Matrix.Identity(4)[r][c])for r in range(4)for c in range(4))>1e-6:raise ValueError('Actual canonical exporter identity mesh transform required')
            to_local={j:np.linalg.inv(bind[j])@conversion@np.asarray(obj.matrix_world)for j in range(len(profile['joints']))}
            for i in used:
                v=mesh.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual selected source single-owner skin differs')
                j=names[obj.vertex_groups[weights[0].group].name];q=(to_local[j]@np.asarray((*v.co,1.)))[:3];independent=tuple(round(float(x))for x in q)
                # Canonical serializer identity ONLY: preserve its exact
                # float32 inverse/multiply order at the measured six ties.
                # Independent q64/rounded motion/skin math is unchanged.
                integer=tuple(round(x)for x in canonical_inverse[j]@canonical_conversion@v.co)
                if integer not in set(map(tuple,clouds.get(j,[]))):raise ValueError('Selected source vertex has no exact native rounded owner counterpart')
                if independent!=integer:pairing_rows.append(dict(object=obj.name,source_vertex=i,owner=j,canonical_rounded=integer,independent_float64_rounded=independent))
                owner[i]=j;rounded[i]=integer;positions[i]=cursor;groups.setdefault(j,[]).append(cursor);float_groups.setdefault(j,[]).append(q);int_groups.setdefault(j,[]).append(integer);source_rounded_groups.setdefault(j,[]).append(independent);point_meta.append(dict(object=obj.name,source_vertex=i,owner=j,bone=profile['joints'][j]['name'],native_vertex=integer,independent_float64_rounded=independent));cursor+=1
            for face in mesh.polygons:
                if len(face.vertices)!=3 or len({owner[i]for i in face.vertices})!=1:raise ValueError('Actual same-owner source triangles required')
                source_faces[owner[face.vertices[0]],tuple(sorted(rounded[i]for i in face.vertices))]+=1
            objects.append((obj,used,positions))
        if source_faces!=native_faces:raise ValueError('All4093 actual source/native faces and owners must match')
        if len(pairing_rows)!=6 or{(r['object'],r['source_vertex'])for r in pairing_rows}!={(r['object'],r['source_vertex'])for r in pairing['rounding_difference_rows']}:raise ValueError('Only exact measured six source half-cell identities may differ')
        groups={j:np.asarray(v,int)for j,v in groups.items()};float_groups={j:np.asarray(v,float)for j,v in float_groups.items()};int_groups={j:np.asarray(v,float)for j,v in int_groups.items()};source_rounded_groups={j:np.asarray(v,float)for j,v in source_rounded_groups.items()}
        inspection=folder.parent/'source-inspection-v2/source-inspection.json'
        if sha(inspection)!='566f084c1b7aa870bbd69437e1a15c4542e3375ab514d0dddb10d48e8f607ff8':raise ValueError('Exact actual passed source Idle/rig inspection required')
        idle_basis={n:Matrix(m)for n,m in json.loads(inspection.read_text(encoding='utf-8'))['source_Idle_samples']['0']['basis'].items()}
        def source_pose(action,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=idle_basis[b.name]
            act=bpy.data.actions[action];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
        def rigid(matrices,rounded=True,independent_source_motion=False):
            points=np.empty((cursor,3));q=source_rounded_groups if independent_source_motion else int_groups if rounded else float_groups
            for j,ids in groups.items():points[ids]=transform(q[j],matrices[j])
            return points
        def actual_skin():
            points=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual evaluated source topology changed')
                    matrix=conversion@np.asarray(evaluated.matrix_world)
                    for i in used:points[positions[i]]=(matrix@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return points
        measured=json.loads((folder.parent/'source-inspection-v2/source-inspection.json').read_text(encoding='utf-8'));idle_name=measured['all9_source_reexports']['IDLE']['action'];idle_source=source_pose(idle_name,0);idle_skin=actual_skin();idle_tracks=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26);idle_native=worlds(profile,idle_tracks,0);idle_points=rigid(idle_native)
        raw,boxes=descriptors(main,profile);regions,region_proof=derive_regions(profile,boxes,clouds,idle_native);envelope={b['engine_joint']:-math.inf for b in boxes};old_poses=0
        for slot,row in measured['all9_source_reexports'].items():
            expected=author['preserved12_native'][slot]['sha256']
            binary=(package/'animations'/(slot+'.bin')).read_bytes()
            if hashlib.sha256(binary).hexdigest()!=expected:raise ValueError('A qualified original native clip changed')
            tracks=decode_tracks(binary,26);duration=measured['all9_source_reexports'][slot]['report']['duration_ticks']
            for tick in range(duration+1):
                matrices=worlds(profile,tracks,tick);old_poses+=1
                for box in boxes:envelope[box['engine_joint']]=max(envelope[box['engine_joint']],outside(box,matrices,clouds,regions))
        for slot,row in CROUCH.items():
            entry=author['preserved12_native'][slot];path=Path(entry['path']);again,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if again!=path.read_bytes()or sha(path)!=prior_author['new_animation_reports'][slot]['sha256']or sha(path)!=entry['sha256']:raise ValueError('Preserve accepted owned crouch three-clip source/native bytes')
        result.update(reused_715_crouch_audit_sha256=sha(prior/'audit-v1/source-native-crouch-audit.json'),preserved_owned_crouch3_Action_and_BIN_identities_exact=True,source_sha256=SOURCE,authoring_sha256=AUTHOR,helper_sha256=sha(__file__),actual_native_faces=4093,all4093_source_native_faces_exact=True,canonical_float32_pairing_proof_sha256=PAIRING,canonical_pairing_six_half_cell_rows=pairing_rows,independent_float64_source_q_motion_skin_math_preserved=True,default_size_applied_once=size,all_old_source_assets_sha256=author['all_old_source_assets_sha256'],hurt_descriptor_RAW_sha256=hashlib.sha256(raw).hexdigest(),actual_hurt_descriptors=[dict(engine_joint=b['engine_joint'],placement=b['placement'],grabbable=b['grabbable'],offset=b['offset'].tolist(),native_half_size=b['half_size'].tolist())for b in boxes],own_tree_derived_hurt_regions={str(k):v for k,v in regions.items()},hurt_region_assignment_proof=region_proof,qualified9_clip_integer_baseline_poses=old_poses,inherited_regional_exposure_native=envelope,maximum_actual_source_native_default=0.,maximum_motion_codec_default=0.,maximum_skin_rigid_default=0.,minimum_floor_delta_default=math.inf,minimum_absolute_body_floor_default=math.inf,maximum_all_boot_delta_default=0.,maximum_fixed_link_native=0.,maximum_source_native_foot_head_plant_error_default=0.)
        wait_slot='CROUCH_WAIT';wait_source=source_pose(CROUCH[wait_slot]['action'],0);wait_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones};wait_skin=actual_skin();wait_native=worlds(profile,decode_tracks((prior/'animations/CROUCH_WAIT.bin').read_bytes(),26),0);wait_points=rigid(wait_native)
        for slot,row in TILTS.items():
            data=(folder/'animations'/(slot+'.bin')).read_bytes();again,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=False);decoded=FT.load(fighter,data,0,1);tracks=decode_tracks(data,26)
            if data!=again or sha(folder/'animations'/(slot+'.bin'))!=author['new_animation_reports'][slot]['sha256']or report['duration_ticks']!=row['duration']or report['loop']or decoded['frames']!=row['duration']+1 or decoded['loop']or decoded['entries']!=26 or FT.joint_order(fighter,1)!=list(range(4,29))or decoded['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual own ordinary25/unused29 source clip clock/tree differs')
            independent_error=0.
            for tick in range(row['duration']+1):
                for i in range(25):
                    actual=decoded['values'][SP.joint_name(i+4)];owned=unpack_pose(tracks[i].sample(tick));independent_error=max(independent_error,max(abs(actual[k][tick]-v)for k,v in zip(CHANNELS,owned)))
            if independent_error>1e-9:raise ValueError('Independent actual25-body integer FigaTree playback differs from owned decoder')
            result.setdefault('independent_integer_decode',{})[slot]=dict(actual_body_joints=25,integer_rows=row['duration']+1,maximum_channel_error=independent_error,unused_compatibility_joint=29)
            previous=None;source_curves={(c.data_path,c.array_index):c for c in _curves(bpy.data.actions[row['action']])}
            for step in range(row['duration']*4+1):
                tick=step/4
                if tracks[25].sample(tick)!=idle_tracks[25].sample(0):raise ValueError('Unused compatibility29 quarter must equal the qualified owned Idle channel exactly')
                s=source_pose(row['action'],tick);n=worlds(profile,tracks,tick);skin=actual_skin();src=rigid(s,independent_source_motion=True);packed=rigid(n);src_float=rigid(s,False);errors=np.linalg.norm(skin-packed,axis=1)*size;worst=int(errors.argmax());motion=float(np.linalg.norm(src-packed,axis=1).max())*size;total=float(errors[worst]);rigid_error=float(np.linalg.norm(skin-src_float,axis=1).max())*size
                fixed=local_r=local_t=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];a_local=s[i]if parent is None else np.linalg.inv(s[parent])@s[i];b_local=np.asarray(local(v));local_r=max(local_r,math.acos(float(np.clip((np.trace(a_local[:3,:3].T@b_local[:3,:3])-1)/2,-1,1))));local_t=max(local_t,float(np.abs(a_local[:3,3]-b_local[:3,3]).max()))
                    raw_angle=math.acos(float(np.clip((np.trace(a_local[:3,:3].T@b_local[:3,:3])-1)/2,-1,1)));sq=Matrix(a_local.tolist()).to_quaternion();sq.normalize();nq=Euler(v[:3],'XYZ').to_quaternion();nq.normalize();quat_angle=sq.rotation_difference(nq).angle;quat_angle=min(quat_angle,abs(2*math.pi-quat_angle));U,singular,Vh=np.linalg.svd(a_local[:3,:3]);Rs=U@Vh
                    if np.linalg.det(Rs)<0:U[:,-1]*=-1;Rs=U@Vh
                    normalized_angle=math.acos(float(np.clip((np.trace(Rs.T@b_local[:3,:3])-1)/2,-1,1)));orth=float(np.linalg.norm(a_local[:3,:3].T@a_local[:3,:3]-np.eye(3),2));joint_key=j['name'];old=result['per_joint_rotation_maxima'].get(joint_key,dict(raw_trace=0.,normalized_quaternion=0.,closest_SO3=0.));result['per_joint_rotation_maxima'][joint_key]=dict(raw_trace=max(old['raw_trace'],raw_angle),normalized_quaternion=max(old['normalized_quaternion'],quat_angle),closest_SO3=max(old['closest_SO3'],normalized_angle))
                    if raw_angle>.00401 or quat_angle>.00401 or normalized_angle>.00401:
                        bone=rig.pose.bones[j['name']];base=math.floor(tick);ceiling=math.ceil(tick);source_euler=list(bone.rotation_euler);channels={}
                        for name in('rotation_euler','location','scale'):
                            path=bone.path_from_id(name);channels[name]=dict(current=list(getattr(bone,name)),floor=[source_curves[path,k].evaluate(base)if(path,k)in source_curves else float(getattr(bone,name)[k])for k in range(3)],ceiling=[source_curves[path,k].evaluate(ceiling)if(path,k)in source_curves else float(getattr(bone,name)[k])for k in range(3)])
                        source_local_euler=list(Matrix(a_local.tolist()).to_euler('XYZ'));result['all_local_rotation_failures'].append(dict(slot=slot,tick=tick,joint=i,bone=j['name'],engine_joint=j['engine_id'],original_raw_trace_angle=raw_angle,normalized_quaternion_angle=quat_angle,closest_SO3_angle=normalized_angle,source_local_orthogonality_error=orth,source_local_singular_values=singular.tolist(),source_local_determinant=float(np.linalg.det(a_local[:3,:3])),source_local_matrix=a_local.tolist(),native_local_matrix=b_local.tolist(),source_local_XYZ_euler=source_local_euler,native_local_TRS=v,wrapped_XYZ_component_delta=[(a-b+math.pi)%(2*math.pi)-math.pi for a,b in zip(source_local_euler,v[:3])],source_bone_basis_matrix=[list(r)for r in bone.matrix_basis],source_bone_current_and_neighbor_FCurves=channels,native_floor_TRS=unpack_pose(tracks[i].sample(base)),native_ceiling_TRS=unpack_pose(tracks[i].sample(ceiling)),unchanged_rotation_bound=.00401))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    if any(abs(x-1)>1e-6 for x in v[6:]):raise ValueError('A native body scale changed')
                    if j['name']not in(CHANGED_BONES if slot=='TILT_U'else CHANGED_BONES-{'upper_arm.L','forearm.L'})and max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-(idle_basis if row['reference']=='IDLE0'else wait_basis)[j['name']][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('An unchanged root/arm/compatibility source basis moved')
                source_floor=float(skin[:,1].min())*size;native_floor=float(packed[:,1].min())*size;sf_delta=(float(skin[:,1].min())-float(idle_skin[:,1].min()))*size;nf_delta=(float(packed[:,1].min())-float(idle_points[:,1].min()))*size;soles={};plant=0.
                for side in('L','R'):
                    j=names['foot.'+side];ids=groups[j];soles[side]=dict(source_absolute=float(skin[ids,1].min())*size,native_absolute=float(packed[ids,1].min())*size,source_delta=(float(skin[ids,1].min())-float(idle_skin[ids,1].min()))*size,native_delta=(float(packed[ids,1].min())-float(idle_points[ids,1].min()))*size);plant=max(plant,float(np.linalg.norm(s[j][:3,3]-idle_source[j][:3,3]))*size,float(np.linalg.norm(n[j][:3,3]-idle_native[j][:3,3]))*size)
                carrier=max(float(np.abs(n[i][[0,2],3]-idle_native[i][[0,2],3]).max())for i in(0,1));angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@s[i][:3,:3])-1)/2,-1,1)))for i in range(26));previous=s
                body_low=int(packed[:,1].argmin());source_low=int(skin[:,1].argmin());current=dict(slot=slot,tick=tick,actual_source_native=total,motion_codec=motion,rigid_source_error=rigid_error,worst_source_native_point=point_meta[worst],native_body_floor=native_floor,source_body_floor=source_floor,native_body_floor_delta=nf_delta,source_body_floor_delta=sf_delta,worst_native_floor_point=point_meta[body_low],worst_source_floor_point=point_meta[source_low],whole_boots=soles,fixed_links=fixed,local_rotation=local_r,local_translation=local_t,root_carrier=carrier,quarter_angle=angle,source_native_foot_head_plant_error=plant);result['active_row']=current
                if total>2 or motion>2 or rigid_error>.003:result['other_original_guard_violations'].append(dict(kind='strictTOTAL2_motion2_skin',row=current))
                if fixed>.1251 or local_t>.1252:result['other_original_guard_violations'].append(dict(kind='fixed_links_or_local_translation',row=current))
                all_soles=[v[k]for v in soles.values()for k in('source_absolute','native_absolute','source_delta','native_delta')]
                if min(source_floor,native_floor,sf_delta,nf_delta,*all_soles)< -2 or max(map(abs,all_soles))>2 or plant>2 or carrier>.25 or angle>=.5:result['other_original_guard_violations'].append(dict(kind='floor_soles_plant_root_quarter',row=current))
                for box in boxes:
                    try:hurt=dict(slot=slot,tick=tick,original_guard_passed=True,**compare(box,s,n,clouds,regions,envelope[box['engine_joint']]))
                    except ValueError as exc:
                        hurt=dict(slot=slot,tick=tick,engine_joint=box['engine_joint'],original_guard_passed=False,original_assertion_exception=str(exc));result['other_original_guard_violations'].append(dict(kind='inherited9_regional_exposure',row=hurt))
                    result['hurt_rows'].append(hurt)
                if row['markers']['HIT_ON']<=tick<row['markers']['HIT_OFF']:
                    for side in(('L','R')if slot=='TILT_U'else('R',)):
                        hand=names['hand.'+side];ids=groups[hand];local_cloud=int_groups[hand];center=(local_cloud.min(axis=0)+local_cloud.max(axis=0))/2;radius=float(np.linalg.norm(local_cloud-center,axis=1).max());result.setdefault('active_hand_surface_rows',[]).append(dict(slot=slot,tick=tick,side=side,source_owner_name='hand.'+side,actual_engine_joint=profile['joints'][hand]['engine_id'],actual_source_vertices=len(ids),actual_native_local_bounds=dict(min=local_cloud.min(axis=0).tolist(),max=local_cloud.max(axis=0).tolist()),actual_native_world_model_bounds=dict(min=packed[ids].min(axis=0).tolist(),max=packed[ids].max(axis=0).tolist()),provisional_native_local_surface_sphere_center=center.tolist(),actual_native_local_surface_radius=radius,default_Size_applied_to_geometry_metrics_once=size,fitted_hitbox_parser_or_damage_acceptance_claimed=False))
                result['quarters'].append(current);result['maximum_actual_source_native_default']=max(result['maximum_actual_source_native_default'],total);result['maximum_motion_codec_default']=max(result['maximum_motion_codec_default'],motion);result['maximum_skin_rigid_default']=max(result['maximum_skin_rigid_default'],rigid_error);result['minimum_floor_delta_default']=min(result['minimum_floor_delta_default'],sf_delta,nf_delta);result['minimum_absolute_body_floor_default']=min(result['minimum_absolute_body_floor_default'],source_floor,native_floor);result['maximum_all_boot_delta_default']=max(result['maximum_all_boot_delta_default'],*map(abs,all_soles));result['maximum_fixed_link_native']=max(result['maximum_fixed_link_native'],fixed);result['maximum_source_native_foot_head_plant_error_default']=max(result['maximum_source_native_foot_head_plant_error_default'],plant)
                if tick in(0,row['duration']):
                    use_idle=row['reference']=='IDLE0';reference_source=idle_skin if use_idle else wait_skin;reference_native=idle_points if use_idle else wait_points;sv=float(np.linalg.norm(skin-reference_source,axis=1).max())*size;nv=float(np.linalg.norm(packed-reference_native,axis=1).max())*size
                    if sv>.003 or nv>2:result['other_original_guard_violations'].append(dict(kind='source_native_status_join',slot=slot,tick=tick,source=sv,native=nv))
                    result['joins'].append(dict(slot=slot,tick=tick,reference='OWNED_IDLE0'if use_idle else'OWNED_CROUCH_WAIT0',source_vertex_error=sv,native_vertex_error=nv))
            result['contacts'][slot]=dict(attack_volumes_created=False,contact_kind='actual whole-foot support and authored hand surface trajectories; fitted/native damage volumes still pending',all_source_and_native_boot_samples_checked=True);save()
        if any(sha(package/n)!=h for n,h in baseline.items())or sha(source)!=SOURCE or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in{**author['preserved12_actions'],**author['new5_actions']}.items()):raise ValueError('Read-only strict audit changed source/assets/all17 Actions/canonical33')
        expected=sum(row['duration']*4+1 for row in TILTS.values())
        if len(result['quarters'])!=expected or len(result['hurt_rows'])!=expected*len(boxes)or len(result['joins'])!=10:raise ValueError('Actual complete649-quarter/11-region/ten-join bank required')
        original_failure=folder/'audit-v1/source-native-tilt-audit.json';first=json.loads(original_failure.read_text(encoding='utf-8'))['active_row']
        if sha(original_failure)!='9a6f88c64dd65a2655c239810c39fb7765aa1c1af837c7156a6807f69c143233':raise ValueError('Exact own original first-failure receipt required')
        repeated=[r for r in result['all_local_rotation_failures']if r['slot']==first['slot']and r['tick']==first['tick']]
        if not repeated or abs(max(r['original_raw_trace_angle']for r in repeated)-first['local_rotation'])>1e-9:raise ValueError('Own Zangief full measurement must reproduce exact original4.25 local-rotation counterexample')
        result.update(original_first_failure_reproduced=True,original_first_failure_sha256=sha(original_failure),pass_all=False,measurement_completed=True,quarter_rows=len(result['quarters']),integer_pose_rows=sum(row['duration']+1 for row in TILTS.values()),hurt_rows_count=len(result['hurt_rows']),join_rows=len(result['joins']),native_binary_sha256={slot:sha(folder/'animations'/(slot+'.bin'))for slot in TILTS},all_actual17_Actions_preserved=True,all33_RAW_unchanged=True,live_gameplay_verified=False,boundaries=['Actual selected4093 source/native faces, evaluated source skin and strict default TOTAL2/motion2; no Mundo2+grid policy','All649 actor-model quarter poses/actual11 regional hurt descriptors; exposure remains signed uncovered native-model skin, not full coverage or damage simulation','Regions derive from actual own skeleton and descriptor/Idle geometry ties; no other fighter region map','Actual source/native whole-foot/body floor and owned Idle/crouch joins; native contact volumes/damage/repeat composition remain separate; inherited rejected crouch is not used','MEASUREMENT ONLY, pass_all stays false; original rotation/TOTAL2/motion2/floor/sole/hurt/join observations classified separately; no new acceptance, source or threshold change'])
        save();print(json.dumps({k:result[k]for k in('pass_all','quarter_rows','hurt_rows_count','join_rows','maximum_actual_source_native_default','minimum_absolute_body_floor_default','maximum_all_boot_delta_default')}))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
