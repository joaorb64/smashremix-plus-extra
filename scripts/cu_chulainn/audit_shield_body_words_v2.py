"""Strict new2 source-rounding-policy shield study; canonical27/16/42 unchanged.

Both default TOTAL2 and motion2 are fixed. Canonical float32 math pairs source
identities only; independent float64 skin/rounded-motion clouds remain separate.
This is not native reflector, damage contact, physics or display acceptance.
"""
import argparse,hashlib,json,math,os,sys,traceback,struct
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.shield_body_data_v1 import STUDY,ALLOWED_POSE_BONES,REPEAT_SHA256,verify_author,reference_inventory,require_mapping,BODY_CHOICE,ADDITIONAL_BODY_CHANNELS
from scripts.cu_chulainn.hurley_hurt import descriptors,derive_regions,outside,compare
from scripts.cu_chulainn.native_audit import local,display_triangles
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import collect_triangles
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
from scripts.cu_chulainn.shield_body_word_codec_v1 import verify_candidate, export_adjusted

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def worlds(profile,tracks,tick):
    result=[]
    for j in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))),float);result.append(m if j['parent']is None else result[j['parent']]@m)
    return result

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--codec-dir',type=Path,required=True);p.add_argument('--codec-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every source/native geometry attempt')
    out.mkdir(parents=True);result=dict(schema='cu-source-only-supported-shield-body-word-policy-geometry-v1',pass_all=False,quarters=[],hurt_rows=[],joins=[],weapon_geometry_rows=[],new_native_runtime_acceptance=False)
    def save():(out/'source-native-shield-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=verify_author(study,a.source_sha256,a.author_sha256);source=Path(author['candidate']);package=inspect.PACKAGE;baseline=author['baseline42_RAW'];codec=verify_candidate(a.codec_dir,a.codec_sha256)
        profile=read(package/'profile.json');require_mapping(profile);main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];candidate_model=(package/'character.bin').read_bytes();bindings=read(package/'animation_sources.json')
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris)
        if len(model.tris)!=4174:raise ValueError('All actual old4174 default actor/spear/shield faces required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;actions={**author['old27_actions'],**author['new2_actions']};original_action=rig.animation_data.action;original_slot=rig.animation_data.action_slot;original_frame=(scene.frame_current,scene.frame_subframe);original_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        if len(bpy.data.actions)!=29 or scene.render.fps!=60 or scene.render.fps_base!=1. or inspect.digest(inspect.assets())!=author['source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Actual source29/original27/assets/60Hz required')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];canonical_conversion=Matrix(profile['authoring_to_runtime']).to_4x4();canonical_inverse=[m.inverted()for m in bind32];names={j['name']:j['index']for j in profile['joints']};objects=[];groups={};floats={};rounded={};source_round={};meta=[];source_faces=Counter();body_clouds={};cursor=0
        for name in inspect.ACTOR_MESHES:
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
                source_faces[owners[f.vertices[0]],tuple(sorted(quantized[i]for i in f.vertices))]+=1
            objects.append((obj,used,positions))
        if source_faces!=native_faces:raise ValueError('All4174 old actor/held-spear/shield source/native face identities required')
        groups={j:np.asarray(v,int)for j,v in groups.items()};floats={j:np.asarray(v,float)for j,v in floats.items()};rounded={j:np.asarray(v,float)for j,v in rounded.items()};source_round={j:np.asarray(v,float)for j,v in source_round.items()};body_clouds={j:np.asarray(sorted(v),float)for j,v in body_clouds.items()};idle_basis={n:Matrix(m)for n,m in author['idle_basis'].items()}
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
        def visible(slot,tick):return body_ids
        idle_name=bindings['IDLE']['action'];idle_source=source_pose(idle_name,0);idle_skin=skin();idle_tracks=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26);idle_native=worlds(profile,idle_tracks,0);idle_packed=rigid(idle_native);raw,boxes=descriptors(main,profile);regions,region_proof=derive_regions(profile,boxes,body_clouds,idle_native);envelope={b['engine_joint']:-math.inf for b in boxes};old_poses=0
        for slot,row in bindings.items():
            binary=(package/'animations'/(slot+'.bin')).read_bytes();again,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if hashlib.sha256(binary).hexdigest()!=author['original16_native_SHA256'][slot]or again!=binary:raise ValueError('Protected actual original16 source/native clip changed')
            tracks=decode_tracks(binary,26)
            if slot in ('HURLEY_HIGH','HURLEY_MID','HURLEY_LOW','SPEAR_UP_TILT'):continue
            for tick in range(row['duration_ticks']+1):
                matrices=worlds(profile,tracks,tick);old_poses+=1
                for box in boxes:envelope[box['engine_joint']]=max(envelope[box['engine_joint']],outside(box,matrices,body_clouds,regions))
        result.update(derived_export_metadata_sha256=a.codec_sha256,actual_point_witness_sha256=codec['actual_point_witness_sha256'],actual_point_root_review_sha256=codec['actual_point_root_review_sha256'],explicit_new2_source_rounding_policy=codec['source_rounding_policy'],source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,baseline_canonical_repeat_sha256=REPEAT_SHA256,helper_sha256=sha(__file__),actual_old_actor_native_faces=4174,all_old4174_source_native_faces_exact=True,default_Size_applied_once=size,canonical_pairing_arithmetic='serializer float32 identity only',independent_float64_source_motion_skin_math_preserved=True,actual11_hurt_RAW_sha256=hashlib.sha256(raw).hexdigest(),actual_body_only_owners=region_proof,actual_body_only_regions=regions,inherited12_integer_body_exposure=envelope,old12_integer_baseline_poses=old_poses,maximum_actual_source_native=0.,maximum_motion_codec=0.,maximum_skin_rigid=0.,minimum_visible_body_weapon_floor=math.inf,maximum_whole_boot_absolute_or_relative=0.,maximum_fixed_link_native=0.)
        for slot,row in STUDY.items():
            binary=(a.codec_dir/'animations'/(slot+'.bin')).read_bytes();again,report=export_adjusted(profile,rig,bpy.data.actions[row['action']],loop=False);tracks=decode_tracks(binary,26);independent=FT.load(fighter,binary,0,1)
            if again!=binary or hashlib.sha256(binary).hexdigest()!=codec['clips'][slot]['sha256']or report['duration_ticks']!=row['duration']or report['loop']or independent['entries']!=26 or independent['frames']!=row['duration']+1 or independent['loop']or FT.joint_order(fighter,1)!=list(range(4,29))or independent['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual source30/40 ordinary25/unused29 finite body contract changed')
            ft_error=0.
            for tick in range(row['duration']+1):
                for j in range(25):
                    native=independent['values'][SP.joint_name(j+4)];owned=unpack_pose(tracks[j].sample(tick));ft_error=max(ft_error,max(abs(native[k][tick]-v)for k,v in zip(CHANNELS,owned)))
            if ft_error>1e-9:raise ValueError('Actual independent25-body FigaTree decode differs')
            result.setdefault('independent_integer_decode',{})[slot]=dict(integer_poses=row['duration']+1,actual_body_joints=25,maximum_channel_error=ft_error);previous=None
            for step in range(row['duration']*4+1):
                tick=step/4
                if any(tracks[j].sample(tick)!=idle_tracks[j].sample(0)for j in profile['authoring']['immutable_joints']):raise ValueError('Immutable root4/compatibility/unused29 channels must remain exact protected Idle0')
                s=source_pose(row['action'],tick);n=worlds(profile,tracks,tick);actual=skin();src=rigid(s,'motion');packed=rigid(n);floating=rigid(s,'float');ids=visible(slot,tick);errors=np.linalg.norm(actual[ids]-packed[ids],axis=1)*size;worst=int(ids[int(errors.argmax())]);total=float(errors.max());motion=float(np.linalg.norm(src[ids]-packed[ids],axis=1).max())*size;skin_error=float(np.linalg.norm(actual-floating,axis=1).max())*size;fixed=local_rotation=local_translation=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];ls=s[i]if parent is None else np.linalg.inv(s[parent])@s[i];ln=np.asarray(local(v));local_rotation=max(local_rotation,math.acos(float(np.clip((np.trace(ls[:3,:3].T@ln[:3,:3])-1)/2,-1,1))));local_translation=max(local_translation,float(np.abs(ls[:3,3]-ln[:3,3]).max()))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    if max(abs(x-1)for x in v[6:])>1e-6:raise ValueError('Native weapon/body scale changed')
                    if j['name']not in ALLOWED_POSE_BONES and max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('An unapproved lower/right/root/compatibility source basis changed')
                source_floor=float(actual[ids,1].min())*size;native_floor=float(packed[ids,1].min())*size;source_relative=(float(actual[ids,1].min())-float(idle_skin[body_ids,1].min()))*size;native_relative=(float(packed[ids,1].min())-float(idle_packed[body_ids,1].min()))*size;soles={};plant=0.
                for side in('L','R'):
                    i=names['foot.'+side];foot=groups[i];soles[side]=dict(source_absolute=float(actual[foot,1].min())*size,native_absolute=float(packed[foot,1].min())*size,source_relative=(float(actual[foot,1].min())-float(idle_skin[foot,1].min()))*size,native_relative=(float(packed[foot,1].min())-float(idle_packed[foot,1].min()))*size);plant=max(plant,float(np.linalg.norm(s[i][:3,3]-idle_source[i][:3,3]))*size,float(np.linalg.norm(n[i][:3,3]-idle_native[i][:3,3]))*size)
                boots=[x for foot in soles.values()for x in foot.values()];carry=max(float(np.abs(n[i][[0,2],3]-idle_native[i][[0,2],3]).max())for i in(0,1));angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@s[i][:3,:3])-1)/2,-1,1)))for i in range(26));previous=s;current=dict(slot=slot,tick=tick,visible_source_objects=[name for name,point_ids in ids_by_object.items()if np.intersect1d(ids,point_ids).size],actual_source_native=total,motion_codec=motion,source_skin_rigid=skin_error,worst_actual_point=meta[worst],source_floor=source_floor,native_floor=native_floor,source_floor_relative=source_relative,native_floor_relative=native_relative,whole_boots=soles,foot_head_plant=plant,root_carrier=carry,quarter_angle=angle,fixed_links=fixed,local_rotation=local_rotation,local_translation=local_translation);result['active_row']=current
                if total>2 or motion>2 or skin_error>.003:raise ValueError('Strict default TOTAL2/motion2/actual-skin bound failed: '+str(current))
                if fixed>.1251 or local_rotation>.00401 or local_translation>.1252:raise ValueError('Unchanged local codec/fixed-link limit failed: '+str(current))
                if min(source_floor,native_floor,source_relative,native_relative,*boots)< -2 or max(map(abs,boots))>2 or plant>2 or carry>.25 or angle>=.5:raise ValueError('Actual visible body/weapon/boot floor, plant, root or quarter gate failed: '+str(current))
                for box in boxes:result['hurt_rows'].append(dict(slot=slot,tick=tick,**compare(box,s,n,body_clouds,regions,envelope[box['engine_joint']])))
                result['quarters'].append(current);result['maximum_actual_source_native']=max(result['maximum_actual_source_native'],total);result['maximum_motion_codec']=max(result['maximum_motion_codec'],motion);result['maximum_skin_rigid']=max(result['maximum_skin_rigid'],skin_error);result['minimum_visible_body_weapon_floor']=min(result['minimum_visible_body_weapon_floor'],source_floor,native_floor,source_relative,native_relative);result['maximum_whole_boot_absolute_or_relative']=max(result['maximum_whole_boot_absolute_or_relative'],*map(abs,boots));result['maximum_fixed_link_native']=max(result['maximum_fixed_link_native'],fixed)
                if tick in(0,row['duration']):
                    sv=float(np.linalg.norm(actual[body_ids]-idle_skin[body_ids],axis=1).max())*size;nv=float(np.linalg.norm(packed[body_ids]-idle_packed[body_ids],axis=1).max())*size
                    if sv>.003 or nv>2:raise ValueError('Actual source/native Idle0 actor+old spear/shield status join failed')
                    result['joins'].append(dict(slot=slot,tick=tick,reference='OWNED_IDLE0_WITH_OLD_SPEAR_SHIELD',source_vertex_error=sv,native_vertex_error=nv))
                if tick.is_integer():
                    weapon='CuChulainnVisualShield';w=ids_by_object[weapon];result['weapon_geometry_rows'].append(dict(slot=slot,tick=tick,actual_visible_weapon=weapon,native_unscaled_model_bounds=dict(min=packed[w].min(axis=0).tolist(),max=packed[w].max(axis=0).tolist()),body_overlap_or_new_damage_contact_not_claimed=True))
            save()
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=original_basis[b.name]
        rig.animation_data.action=original_action
        if original_action is not None:rig.animation_data.action_slot=original_slot
        scene.frame_set(original_frame[0],subframe=original_frame[1]);bpy.context.view_layer.update();expected=sum(row['duration']*4+1 for row in STUDY.values())
        if len(result['quarters'])!=expected or len(result['hurt_rows'])!=expected*len(boxes)or len(result['joins'])!=4 or inspect.digest(inspect.assets())!=author['source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items())or sha(source)!=a.source_sha256 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Complete642 quarters/7062 inherited body-region rows/four joins/current42/29 Actions required')
        if reference_inventory()!=author['rejected_reference_RAW']:raise ValueError('Rejected29/31 source/packets/audits/movies changed during audit')
        result.update(declared_body_pose_choice=BODY_CHOICE,additional_body_pose_channels=ADDITIONAL_BODY_CHANNELS,actual_source_Actions=29,pass_all=True,quarter_rows=len(result['quarters']),integer_pose_rows=sum(row['duration']+1 for row in STUDY.values()),hurt_rows_count=len(result['hurt_rows']),join_rows=len(result['joins']),all_old27_Actions_and16_native_preserved=True,all42_RAW_unchanged=True,all_native_animation_SHA256={slot:sha(a.codec_dir/'animations'/(slot+'.bin'))for slot in STUDY},boundaries=['Actual unchanged actor/spear/shield source and native geometry; strict TOTAL2/motion2/skin.003/sole2/plant2/root.25/quarter.5 gates unchanged','Float32 arithmetic only identifies serialized source/native vertices; independent float64 rounded motion and skin/floor math is retained','All11 actual native descriptors unchanged; regional body-only exposure compares preserved12 native integer envelopes, not full coverage or weapon hurtboxes','Two unbound shield-source timing/arc variants; no visibility switch, native input/status/event/element/reflector/physics choice','Geometry only: no actual reflector/contact damage/nonstacking/native callbacks/physics/Size/GPU/live gameplay or matched installation acceptance']);save();print(json.dumps({k:result[k]for k in('pass_all','quarter_rows','hurt_rows_count','join_rows','maximum_actual_source_native','minimum_visible_body_weapon_floor')}))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
