"""Strict actual saved four-Action actor/visible-weapon geometry study.

Both default TOTAL2 and motion2 are fixed. Canonical float32 math pairs source
identities only; independent float64 skin/rounded-motion clouds remain separate.
This is not native reflector, damage contact, physics or display acceptance.
"""
import argparse,hashlib,json,math,os,sys,traceback,struct
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Euler
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.author_hurley_source_v3 import old_assets_only,only_new_prop,validate_retention_holder,MATERIAL_DIAGNOSIS
from scripts.cu_chulainn.hurley_data import STUDY,HURLEY_MESH,HURLEY_SHOW,HURLEY_HIDE,ALLOWED_POSE_BONES,INSPECTION_SHA256
from scripts.cu_chulainn.hurley_hurt import descriptors,derive_regions,outside,compare
from scripts.cu_chulainn.native_audit import local,display_triangles
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.export_model import collect_triangles
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def worlds(profile,tracks,tick):
    result=[]
    for j in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))),float);result.append(m if j['parent']is None else result[j['parent']]@m)
    return result

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--inspection',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every source/native geometry attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,measurement_completed=False,acceptance_claimed=False,quarters=[],hurt_rows=[],joins=[],weapon_geometry_rows=[],all_local_rotation_failures=[],other_original_guard_violations=[],per_joint_rotation_maxima={},new_native_runtime_acceptance=False)
    def save():(out/'hurley-codec-measurement.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=read(study/'authoring.json');source=Path(author['candidate']);measured=read(a.inspection);package=inspect.PACKAGE;baseline=author['baseline35_RAW']
        if len(a.source_sha256)!=64 or len(a.author_sha256)!=64 or sha(study/'authoring.json')!=a.author_sha256 or sha(source)!=a.source_sha256 or author['candidate_sha256']!=a.source_sha256 or sha(a.inspection)!=INSPECTION_SHA256 or not author['pass_all']or not author['save_reload_source_and_reexports_passed']or author['actual_old_Action_count']!=23 or author['actual_total_source_Action_count']!=27 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Actual reviewed saved old23+four source proof/current35 required')
        profile=read(package/'profile.json');main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];candidate_model=(study/'character-with-hurley.bin').read_bytes()
        if hashlib.sha256(candidate_model).hexdigest()!=author['native_prop_model']['sha256']:raise ValueError('Exact source-authored new prop model required')
        fighter=MF.load(package/'main.bin',study/'character-with-hurley.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris)
        if len(model.tris)!=measured['actual_default_actor_native_faces']or len(model.tris)!=4174:raise ValueError('All actual old4174 default actor/spear/shield faces required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;actions={**author['old23_actions'],**author['new4_actions']};original_action=rig.animation_data.action;original_slot=rig.animation_data.action_slot;original_frame=(scene.frame_current,scene.frame_subframe);original_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        if len(bpy.data.actions)!=27 or inspect.digest(old_assets_only(inspect.assets()))!=author['old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Actual saved27 Actions/old actor/props/rig/materials/colors required')
        material_diagnosis=study.parent/'hurley-material-name-diagnosis-v1/material-name-diagnosis.json';material_proof=read(material_diagnosis)
        if sha(material_diagnosis)!=MATERIAL_DIAGNOSIS or author['material_name_diagnosis_sha256']!=MATERIAL_DIAGNOSIS:raise ValueError('Exact by-name original-material preservation subject required')
        flags={n:{k:row[k]for k in('use_fake_user','use_nodes')}for n,row in material_proof['original_material_usage'].items()}
        validate_retention_holder(author['material_retention_holder'],material_proof['original_material_records'],flags)
        with only_new_prop():flat=collect_triangles(profile,rig)
        source_prop=Counter(tuple(sorted((tuple(round(v)for v in q),tuple(t['color']))for q in t['vertices']))for t in flat)
        decoded_prop=display_triangles(candidate_model,author['native_prop_model']['display'],head=profile['donor']['character']['table_head']);actual_prop=Counter(tuple(sorted(t))for t in decoded_prop)
        if source_prop!=actual_prop or len(decoded_prop)!=author['actual_prop']['triangles']:raise ValueError('Every actual new hurley position/color/triangle must independently decode exactly')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];canonical_conversion=Matrix(profile['authoring_to_runtime']).to_4x4();canonical_inverse=[m.inverted()for m in bind32];names={j['name']:j['index']for j in profile['joints']};objects=[];groups={};floats={};rounded={};source_round={};meta=[];source_faces=Counter();body_clouds={};cursor=0
        for name in(*inspect.ACTOR_MESHES,HURLEY_MESH):
            obj=bpy.data.objects[name];mesh=obj.data;used=sorted({i for f in mesh.polygons for i in f.vertices});owners={};quantized={};positions={};modifiers=[m for m in obj.modifiers if m.type=='ARMATURE']
            if len(modifiers)!=1 or modifiers[0].object!=rig or max(abs(obj.matrix_world[r][c]-Matrix.Identity(4)[r][c])for r in range(4)for c in range(4))>1e-6:raise ValueError('Actual rigid source mesh transform/armature ownership differs')
            local_matrices={j:np.linalg.inv(bind[j])@conversion@np.asarray(obj.matrix_world)for j in range(26)}
            for i in used:
                v=mesh.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual actor/weapon needs one full-weight native owner')
                j=names[obj.vertex_groups[weights[0].group].name];q=(local_matrices[j]@np.asarray((*v.co,1.)))[:3];integer=tuple(round(x)for x in canonical_inverse[j]@canonical_conversion@v.co);independent=tuple(round(float(x))for x in q);owners[i]=j;quantized[i]=integer;positions[i]=cursor;groups.setdefault(j,[]).append(cursor);floats.setdefault(j,[]).append(q);rounded.setdefault(j,[]).append(integer);source_round.setdefault(j,[]).append(independent);meta.append(dict(object=name,source_vertex=i,owner=j,bone=profile['joints'][j]['name'],native_q=integer,independent_float64_rounded=independent))
                if name=='CuChulainnOriginalWarrior':body_clouds.setdefault(j,set()).add(integer)
                cursor+=1
            for f in mesh.polygons:
                if len(f.vertices)!=3 or len({owners[i]for i in f.vertices})!=1:raise ValueError('Every actual source triangle must have one native owner')
                if name!=HURLEY_MESH:source_faces[owners[f.vertices[0]],tuple(sorted(quantized[i]for i in f.vertices))]+=1
            objects.append((obj,used,positions))
        if source_faces!=native_faces:raise ValueError('All4174 old actor/held-spear/shield source/native face identities required')
        groups={j:np.asarray(v,int)for j,v in groups.items()};floats={j:np.asarray(v,float)for j,v in floats.items()};rounded={j:np.asarray(v,float)for j,v in rounded.items()};source_round={j:np.asarray(v,float)for j,v in source_round.items()};body_clouds={j:np.asarray(sorted(v),float)for j,v in body_clouds.items()};idle_basis={n:Matrix(m)for n,m in measured['source_Idle_samples']['0']['basis'].items()}
        def source_pose(action,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=idle_basis[b.name]
            act=bpy.data.actions[action];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
        def rigid(matrices,kind='native'):
            points=np.empty((cursor,3));cloud=rounded if kind=='native'else source_round if kind=='motion'else floats
            for j,ids in groups.items():points[ids]=cloud[j]@matrices[j][:3,:3].T+matrices[j][:3,3]
            return points
        def skin():
            points=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                e=obj.evaluated_get(graph);mesh=e.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual evaluated actor/weapon topology changed')
                    m=conversion@np.asarray(e.matrix_world)
                    for i in used:points[positions[i]]=(m@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:e.to_mesh_clear()
            return points
        ids_by_object={obj.name:np.asarray(list(positions.values()),int)for obj,used,positions in objects};body_ids=np.concatenate([ids_by_object[n]for n in inspect.ACTOR_MESHES]);all_ids=np.arange(cursor)
        def visible(slot,tick):return all_ids[~np.isin(all_ids,ids_by_object['CuChulainnVisualSpear'])]if slot.startswith('HURLEY')and HURLEY_SHOW<=tick<HURLEY_HIDE else body_ids
        idle_name=measured['actor12_native_reexports']['IDLE']['action'];idle_source=source_pose(idle_name,0);idle_skin=skin();idle_tracks=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26);idle_native=worlds(profile,idle_tracks,0);idle_packed=rigid(idle_native);raw,boxes=descriptors(main,profile);regions,region_proof=derive_regions(profile,boxes,body_clouds,idle_native);envelope={b['engine_joint']:-math.inf for b in boxes};old_poses=0
        for slot,row in measured['actor12_native_reexports'].items():
            binary=(package/'animations'/(slot+'.bin')).read_bytes();again,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['report']['loop'])
            if hashlib.sha256(binary).hexdigest()!=author['old12_native_SHA256'][slot]or again!=binary:raise ValueError('Protected actual old12 source/native clip changed')
            tracks=decode_tracks(binary,26)
            for tick in range(row['report']['duration_ticks']+1):
                matrices=worlds(profile,tracks,tick);old_poses+=1
                for box in boxes:envelope[box['engine_joint']]=max(envelope[box['engine_joint']],outside(box,matrices,body_clouds,regions))
        result.update(source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,source_inspection_sha256=INSPECTION_SHA256,helper_sha256=sha(__file__),actual_old_actor_native_faces=4174,all_old4174_source_native_faces_exact=True,actual_new_prop_triangles=len(decoded_prop),all_new_prop_native_positions_colors_faces_exact=True,default_Size_applied_once=size,canonical_pairing_arithmetic='serializer float32 identity only',independent_float64_source_motion_skin_math_preserved=True,actual11_hurt_RAW_sha256=hashlib.sha256(raw).hexdigest(),actual_body_only_owners=region_proof,actual_body_only_regions=regions,inherited12_integer_body_exposure=envelope,old12_integer_baseline_poses=old_poses,maximum_actual_source_native=0.,maximum_motion_codec=0.,maximum_skin_rigid=0.,minimum_visible_body_weapon_floor=math.inf,maximum_whole_boot_absolute_or_relative=0.,maximum_fixed_link_native=0.)
        for slot,row in STUDY.items():
            binary=(study/'animations'/(slot+'.bin')).read_bytes();again,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=False);tracks=decode_tracks(binary,26);independent=FT.load(fighter,binary,0,1)
            if again!=binary or hashlib.sha256(binary).hexdigest()!=author['new_animation_reports'][slot]['sha256']or report['duration_ticks']!=row['duration']or report['loop']or independent['entries']!=26 or independent['frames']!=row['duration']+1 or independent['loop']or FT.joint_order(fighter,1)!=list(range(4,29))or independent['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual source30/40 ordinary25/unused29 finite body contract changed')
            ft_error=0.
            for tick in range(row['duration']+1):
                for j in range(25):
                    native=independent['values'][SP.joint_name(j+4)];owned=unpack_pose(tracks[j].sample(tick));ft_error=max(ft_error,max(abs(native[k][tick]-v)for k,v in zip(CHANNELS,owned)))
            if ft_error>1e-9:raise ValueError('Actual independent25-body FigaTree decode differs')
            result.setdefault('independent_integer_decode',{})[slot]=dict(integer_poses=row['duration']+1,actual_body_joints=25,maximum_channel_error=ft_error);previous=None;source_curves={(c.data_path,c.array_index):c for c in _curves(bpy.data.actions[row['action']])}
            for step in range(row['duration']*4+1):
                tick=step/4
                if tracks[25].sample(tick)!=idle_tracks[25].sample(0):raise ValueError('Unused compatibility29 quarter differs from protected Idle0')
                s=source_pose(row['action'],tick);n=worlds(profile,tracks,tick);actual=skin();src=rigid(s,'motion');packed=rigid(n);floating=rigid(s,'float');ids=visible(slot,tick);errors=np.linalg.norm(actual[ids]-packed[ids],axis=1)*size;worst=int(ids[int(errors.argmax())]);total=float(errors.max());motion=float(np.linalg.norm(src[ids]-packed[ids],axis=1).max())*size;skin_error=float(np.linalg.norm(actual-floating,axis=1).max())*size;fixed=local_rotation=local_translation=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];ls=s[i]if parent is None else np.linalg.inv(s[parent])@s[i];ln=np.asarray(local(v));local_rotation=max(local_rotation,math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1))));local_translation=max(local_translation,float(np.abs(ls[:3,3]-ln[:3,3]).max()))
                    raw_angle=math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1)));sq=Matrix(ls.tolist()).to_quaternion();sq.normalize();nq=Euler(v[:3],'XYZ').to_quaternion();nq.normalize();quat_angle=sq.rotation_difference(nq).angle;quat_angle=min(quat_angle,abs(2*math.pi-quat_angle));U,singular,Vh=np.linalg.svd(ls[:3,:3]);Rs=U@Vh
                    if np.linalg.det(Rs)<0:U[:,-1]*=-1;Rs=U@Vh
                    normalized_angle=math.acos(float(np.clip((np.trace(Rs.T@ln[:3,:3])-1)/2,-1,1)));orth=float(np.linalg.norm(ls[:3,:3].T@ls[:3,:3]-np.eye(3),2));joint_key=j['name'];old=result['per_joint_rotation_maxima'].get(joint_key,dict(raw_trace=0.,normalized_quaternion=0.,closest_SO3=0.));result['per_joint_rotation_maxima'][joint_key]=dict(raw_trace=max(old['raw_trace'],raw_angle),normalized_quaternion=max(old['normalized_quaternion'],quat_angle),closest_SO3=max(old['closest_SO3'],normalized_angle))
                    if raw_angle>.00401 or quat_angle>.00401 or normalized_angle>.00401:
                        bone=rig.pose.bones[j['name']];base=math.floor(tick);ceiling=math.ceil(tick);source_euler=list(bone.rotation_euler);channels={}
                        for name in('rotation_euler','location','scale'):
                            path=bone.path_from_id(name);channels[name]=dict(current=list(getattr(bone,name)),floor=[source_curves[path,k].evaluate(base)if(path,k)in source_curves else float(getattr(bone,name)[k])for k in range(3)],ceiling=[source_curves[path,k].evaluate(ceiling)if(path,k)in source_curves else float(getattr(bone,name)[k])for k in range(3)])
                        source_local_euler=list(Matrix(ls.tolist()).to_euler('XYZ'));result['all_local_rotation_failures'].append(dict(slot=slot,tick=tick,joint=i,bone=j['name'],engine_joint=j['engine_id'],original_raw_trace_angle=raw_angle,normalized_quaternion_angle=quat_angle,closest_SO3_angle=normalized_angle,source_local_orthogonality_error=orth,source_local_singular_values=singular.tolist(),source_local_determinant=float(np.linalg.det(ls[:3,:3])),source_local_matrix=ls.tolist(),native_local_matrix=ln.tolist(),source_local_XYZ_euler=source_local_euler,native_local_TRS=v,wrapped_XYZ_component_delta=[(a-b+math.pi)%(2*math.pi)-math.pi for a,b in zip(source_local_euler,v[:3])],source_bone_basis_matrix=[list(r)for r in bone.matrix_basis],source_bone_current_and_neighbor_FCurves=channels,native_floor_TRS=unpack_pose(tracks[i].sample(base)),native_ceiling_TRS=unpack_pose(tracks[i].sample(ceiling)),unchanged_rotation_bound=.00401))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    if max(abs(x-1)for x in v[6:])>1e-6:raise ValueError('Native weapon/body scale changed')
                    if j['name']not in ALLOWED_POSE_BONES and max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('An original left/lower/root/compatibility source basis changed')
                source_floor=float(actual[ids,1].min())*size;native_floor=float(packed[ids,1].min())*size;source_relative=(float(actual[ids,1].min())-float(idle_skin[body_ids,1].min()))*size;native_relative=(float(packed[ids,1].min())-float(idle_packed[body_ids,1].min()))*size;soles={};plant=0.
                for side in('L','R'):
                    i=names['foot.'+side];foot=groups[i];soles[side]=dict(source_absolute=float(actual[foot,1].min())*size,native_absolute=float(packed[foot,1].min())*size,source_relative=(float(actual[foot,1].min())-float(idle_skin[foot,1].min()))*size,native_relative=(float(packed[foot,1].min())-float(idle_packed[foot,1].min()))*size);plant=max(plant,float(np.linalg.norm(s[i][:3,3]-idle_source[i][:3,3]))*size,float(np.linalg.norm(n[i][:3,3]-idle_native[i][:3,3]))*size)
                boots=[x for foot in soles.values()for x in foot.values()];carry=max(float(np.abs(n[i][[0,2],3]-idle_native[i][[0,2],3]).max())for i in(0,1));angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@s[i][:3,:3])-1)/2,-1,1)))for i in range(26));previous=s;current=dict(slot=slot,tick=tick,visible_source_objects=[name for name,point_ids in ids_by_object.items()if np.intersect1d(ids,point_ids).size],actual_source_native=total,motion_codec=motion,source_skin_rigid=skin_error,worst_actual_point=meta[worst],source_floor=source_floor,native_floor=native_floor,source_floor_relative=source_relative,native_floor_relative=native_relative,whole_boots=soles,foot_head_plant=plant,root_carrier=carry,quarter_angle=angle,fixed_links=fixed,local_rotation=local_rotation,local_translation=local_translation);result['active_row']=current
                if total>2 or motion>2 or skin_error>.003:result['other_original_guard_violations'].append(dict(kind='strictTOTAL2_motion2_skin',row=current))
                if fixed>.1251 or local_translation>.1252:result['other_original_guard_violations'].append(dict(kind='fixed_links_or_local_translation',row=current))
                if min(source_floor,native_floor,source_relative,native_relative,*boots)< -2 or max(map(abs,boots))>2 or plant>2 or carry>.25 or angle>=.5:result['other_original_guard_violations'].append(dict(kind='floor_soles_plant_root_quarter',row=current))
                for box in boxes:
                    try:row_hurt=dict(slot=slot,tick=tick,original_guard_passed=True,**compare(box,s,n,body_clouds,regions,envelope[box['engine_joint']]))
                    except ValueError as exc:
                        row_hurt=dict(slot=slot,tick=tick,engine_joint=box['engine_joint'],original_guard_passed=False,original_assertion_exception=str(exc));result['other_original_guard_violations'].append(dict(kind='inherited_regional_exposure',row=row_hurt))
                    result['hurt_rows'].append(row_hurt)
                result['quarters'].append(current);result['maximum_actual_source_native']=max(result['maximum_actual_source_native'],total);result['maximum_motion_codec']=max(result['maximum_motion_codec'],motion);result['maximum_skin_rigid']=max(result['maximum_skin_rigid'],skin_error);result['minimum_visible_body_weapon_floor']=min(result['minimum_visible_body_weapon_floor'],source_floor,native_floor,source_relative,native_relative);result['maximum_whole_boot_absolute_or_relative']=max(result['maximum_whole_boot_absolute_or_relative'],*map(abs,boots));result['maximum_fixed_link_native']=max(result['maximum_fixed_link_native'],fixed)
                if tick in(0,row['duration']):
                    sv=float(np.linalg.norm(actual[body_ids]-idle_skin[body_ids],axis=1).max())*size;nv=float(np.linalg.norm(packed[body_ids]-idle_packed[body_ids],axis=1).max())*size
                    if sv>.003 or nv>2:result['other_original_guard_violations'].append(dict(kind='source_native_status_join',slot=slot,tick=tick,source=sv,native=nv))
                    result['joins'].append(dict(slot=slot,tick=tick,reference='OWNED_IDLE0_WITH_OLD_SPEAR_SHIELD',source_vertex_error=sv,native_vertex_error=nv))
                if tick.is_integer()and row['markers']['HIT_ON']<=tick<=row['markers']['HIT_OFF']:
                    weapon=HURLEY_MESH if slot.startswith('HURLEY')else'CuChulainnVisualSpear';w=ids_by_object[weapon];result['weapon_geometry_rows'].append(dict(slot=slot,tick=tick,actual_visible_weapon=weapon,native_unscaled_model_bounds=dict(min=packed[w].min(axis=0).tolist(),max=packed[w].max(axis=0).tolist()),body_overlap_or_new_damage_contact_not_claimed=True))
            save()
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=original_basis[b.name]
        rig.animation_data.action=original_action
        if original_action is not None:rig.animation_data.action_slot=original_slot
        scene.frame_set(original_frame[0],subframe=original_frame[1]);bpy.context.view_layer.update();expected=sum(row['duration']*4+1 for row in STUDY.values())
        if len(result['quarters'])!=expected or len(result['hurt_rows'])!=expected*len(boxes)or len(result['joins'])!=8 or inspect.digest(old_assets_only(inspect.assets()))!=author['old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items())or sha(source)!=a.source_sha256 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Complete524 quarters/5764 inherited body-region rows/eight joins/current35/27 Actions required')
        original_failure=study/'audit-v1/source-native-hurley-audit.json';first=read(original_failure)['active_row']
        if sha(original_failure)!='d71f0776c220c92411a98ca1759ac4abb9c3a68228aa39ec9a1ddcff6f5a20fb':raise ValueError('Exact original first-failure receipt required')
        repeated=[r for r in result['all_local_rotation_failures']if r['slot']==first['slot']and r['tick']==first['tick']]
        if not repeated or abs(max(r['original_raw_trace_angle']for r in repeated)-first['local_rotation'])>1e-9:raise ValueError('Read-only full measurement must independently reproduce exact original1.5 local-rotation counterexample')
        result.update(original_first_failure_reproduced=True,original_first_failure_sha256=sha(original_failure),pass_all=False,measurement_completed=True,quarter_rows=len(result['quarters']),integer_pose_rows=sum(row['duration']+1 for row in STUDY.values()),hurt_rows_count=len(result['hurt_rows']),join_rows=len(result['joins']),all_old23_Actions_and12_native_preserved=True,all35_RAW_unchanged=True,all_native_animation_SHA256={slot:sha(study/'animations'/(slot+'.bin'))for slot in STUDY},boundaries=['Actual source/evaluated skin/native actor plus visible old spear/shield or new original hurley; strict default TOTAL2 and motion2 independently enforced; declared hidden zero-geometry material holder independently validated and has no actor/native geometry','Float32 arithmetic only identifies serialized source/native vertices; independent float64 rounded motion and skin/floor math is retained','All11 actual native descriptors unchanged; regional body-only exposure compares preserved12 native integer envelopes, not full coverage or weapon hurtboxes','Visible-phase switch3/27 is a reversible proposed prop convention requiring fitted/timed source+packed review, not a compiled display claim','MEASUREMENT ONLY, pass_all stays false. Original strict rotation/TOTAL2/motion2/floor/sole/hurt/join observations classified separately; no acceptance or threshold/source change']);save();print(json.dumps({k:result[k]for k in('pass_all','quarter_rows','hurt_rows_count','join_rows','maximum_actual_source_native','minimum_visible_body_weapon_floor')}))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
