"""Read-only saved classic taunt: actual5295 faces,241 quarters,11 raw boxes.

The original54 source records are compared to the author's saved fingerprints;
source/packed skin, fixed feet and both Idle seams are independent gates.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.source_contract import snapshot
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.taunt_data import ACTION,DURATION,CHANGED
from scripts.drmundo.taunt_pose import channels
from scripts.drmundo.native_recovery import local
PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def transform(q,m):return q@m[:3,:3].T+m[:3,3]
def worlds(tracks,t,profile):
    result=[]
    for j in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(t))));result.append(m if j['parent']is None else result[j['parent']]@m)
    return result


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing single outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every strict source audit')
    out.mkdir(parents=True);result=dict(pass_all=False,quarters=[],hurtbox_coverage=[],joins=[],violations=[])
    def save():(out/'source-native-taunt-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);binary=folder/'animations/TAUNT.bin';baseline=author['baseline250_RAW']
        if not author['saved_reload_passed']or not author['preserved54_old_Actions_and53_clips']or sha(source)!=author['candidate_sha256']or sha(binary)!=author['native_animation_sha256']or len(baseline)!=250 or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Actual saved source/250 physical inputs differ')
        profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=5295:raise ValueError('Actual selected classic5295 native faces required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=snapshot();measured=fingerprints(before)
        def original_contract(contract):
            actual=fingerprints(contract)
            for kind,names in author['saved_original54_fingerprints'].items():
                for name,h in names.items():
                    if actual[kind].get(name)!=h:raise ValueError('Saved old source record changed: '+str((kind,name)))
            if len(bpy.data.actions)!=55 or author['old54_markers']!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in author['old54_markers']}:raise ValueError('All54 old source Actions/markers plusone new required')
            if contract['actions'][ACTION]!=author['new_action_curves']:raise ValueError('Exact new Action curves differ from saved author')
        original_contract(before);action=bpy.data.actions[ACTION];again,report=export_action(profile,rig,action,loop=False);data=binary.read_bytes();tracks=decode_tracks(data,26);decoded=FT.load(fighter,data,0,1)
        expected_note='26 entries, the flags 00000001 give 25 joints'
        if again!=data or report['duration_ticks']!=DURATION or report['loop']or decoded['frames']!=61 or decoded['loop']or decoded['entries']!=26 or decoded['names']!=[f'joint_{i:02d}'for i in range(25)]or decoded['note']!=expected_note or FT.joint_order(fighter,1)!=list(range(4,29)):raise ValueError('Actual finite60 ordinary25-body plusunused29 source layout differs')
        if profile['joints'][25]['engine_id']!=29 or profile['joints'][25]['setup']:raise ValueError('Exact unused compatibility29 descriptor required')
        idle_unused=decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26)[25].sample(0)
        for tick in range(DURATION+1):
            for i in range(25):
                actual=tuple(decoded['values'][f'joint_{i:02d}'][k][tick]for k in('rx','ry','rz','tx','ty','tz','sx','sy','sz'));expected=unpack_pose(tracks[i].sample(tick))
                if max(abs(x-y)for x,y in zip(actual,expected))>1e-5:raise ValueError('Independent actual25-body integer decoder differs: '+str((tick,i)))
        result['native_layout']=dict(source_pointer_entries=26,actual_native_animated_body=25,actual_engine_order=list(range(4,29)),exact_known_note=expected_note,unused_compatibility_engine29_matches_ownedIdle=True,independent_25body_integer_decoder_rows=61*25)
        obj=bpy.data.objects['DrMundo_Riot_import'];mesh=obj.data;attribute=mesh.attributes['ClassicSourceWeapon'];bind_matrices=runtime_world_matrices(profile);to_hand=bind_matrices[12].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4();held=[[tuple(round(v)for v in to_hand@mesh.vertices[i].co)for i in face.vertices]for face in mesh.polygons if attribute.data[face.index].value]
        if len(held)!=104:raise ValueError('Source actual104 held cleaver faces required')
        remaining=Counter(tuple(sorted(face))for face in held);clouds={};body={}
        for tri in geometry.tris:
            i=tri.corners[0][0];q=[tuple(c[1])for c in tri.corners];clouds.setdefault(i,set()).update(q);key=tuple(sorted(q))
            if i==12 and remaining[key]:remaining[key]-=1
            else:body.setdefault(i,set()).update(q)
        if any(remaining.values()):raise ValueError('Actual packed held104-face cleaver attribution differs')
        clouds={i:np.asarray(sorted(q),float)for i,q in clouds.items()};body={i:np.asarray(sorted(q),float)for i,q in body.items()};mods=[m for m in obj.modifiers if m.type=='ARMATURE']
        if len(mods)!=1 or mods[0].object!=rig or not mods[0].show_viewport or not mods[0].show_render or obj.hide_render:raise ValueError('Actual selected source armature evaluation required')
        used=sorted({i for face in mesh.polygons for i in face.vertices});positions={i:n for n,i in enumerate(used)};names={j['name']:j['index']for j in profile['joints']};owners={};floats={};integers={};native_points={i:set(map(tuple,q))for i,q in clouds.items()};to_bone={j:bind_matrices[j].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()@obj.matrix_world for j in range(26)}
        for i in used:
            vertex=mesh.vertices[i];influences=[g for g in vertex.groups if g.weight>1e-6]
            if len(influences)!=1 or abs(influences[0].weight-1)>1e-6:raise ValueError('Preserved rigid single-bone source skin required')
            name=obj.vertex_groups[influences[0].group].name
            if name not in names:raise ValueError('Actual selected source owner outside measured rig')
            owner=names[name];q=tuple(to_bone[owner]@vertex.co);rounded=tuple(round(v)for v in q)
            if rounded not in native_points.get(owner,set()):raise ValueError('Source vertex has no actual native rounded counterpart: '+str((i,owner)))
            owners[i]=owner;floats[i]=q;integers[i]=rounded
        actual_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geometry.tris);source_faces=Counter()
        for face in mesh.polygons:
            if len(face.vertices)!=3 or len({owners[i]for i in face.vertices})!=1:raise ValueError('Actual selected source topology/owner differs')
            source_faces[owners[face.vertices[0]],tuple(sorted(integers[i]for i in face.vertices))]+=1
        if source_faces!=actual_faces:raise ValueError('All5295 actual source/native face counters must match')
        groups={j:np.asarray([positions[i]for i in used if owners[i]==j],int)for j in set(owners.values())};float_groups={j:np.asarray([floats[i]for i in used if owners[i]==j],float)for j in groups};integer_groups={j:np.asarray([integers[i]for i in used if owners[i]==j],float)for j in groups};conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];bind=[np.asarray(m)for m in bind_matrices]
        def rigid(matrices,rounded):
            points=np.empty((len(used),3));mapping=integer_groups if rounded else float_groups
            for j,indices in groups.items():points[indices]=transform(mapping[j],matrices[j])
            return points
        def skin():
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
            try:
                if len(data.vertices)!=len(mesh.vertices)or len(data.polygons)!=len(mesh.polygons):raise ValueError('Evaluated source topology differs')
                world=conversion@np.asarray(evaluated.matrix_world);return np.asarray([(world@np.asarray((*data.vertices[i].co,1.)))[:3]for i in used])
            finally:evaluated.to_mesh_clear()
        def sample(name,t):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();act=bpy.data.actions[name];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0];whole=math.floor(t);scene.frame_set(whole,subframe=t-whole);bpy.context.view_layer.update()
            return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
        bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];idle_name=bindings['IDLE']['action'];idle=sample(idle_name,0);idle_channels=channels(rig);idle_skin=skin();idle_native=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile);idle_skin_floor=float(idle_skin[:,1].min())*size;idle_floor=min(float(transform(q,idle_native[i])[:,1].min())*size for i,q in clouds.items());sole={i:float(transform(clouds[i],idle_native[i])[:,1].min())*size for i in(19,24)};source_sole={i:float(idle_skin[groups[i],1].min())*size for i in(19,24)}
        integration=json.loads((PACKAGE/'classic-integration.json').read_text(encoding='utf-8'));boxes=[];hurt_raw=main[profile['engine']['attribute_offset']+0x104:profile['engine']['attribute_offset']+0x104+11*36]
        for i,declared in enumerate(integration['body_hurtboxes']):
            joint,placement,grabbable,*v=struct.unpack_from('>3i6f',hurt_raw,i*36)
            if joint!=declared['engine_joint']:raise ValueError('Actual calibrated hurtbox attribution differs')
            boxes.append((joint,np.asarray(v[:3]),np.asarray(v[3:])/2,declared['source_body_joints']))
        if len(boxes)!=11:raise ValueError('All eleven original raw hurtboxes required')
        result.update(source_sha256=sha(source),authoring_sha256=sha(folder/'authoring.json'),native_animation_sha256=sha(binary),model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),actual_native_faces=5295,actual_held_cleaver_faces=104,all5295_source_native_faces_and_owners_exact=True,default_size_applied_once=size,hurtbox_RAW_sha256=hashlib.sha256(hurt_raw).hexdigest(),maximum_source_native_vertex_default_native=0.,maximum_skin_to_rigid_FK_native=0.,maximum_actual_skin_to_native_native=0.,maximum_fixed_link_native=0.,maximum_hurtbox_outside_native=-math.inf,maximum_source_hurtbox_outside_native=-math.inf,minimum_body_floor_delta_native=math.inf,minimum_boot_floor_delta_native=math.inf,maximum_support_sole_delta_native=0.,maximum_source_support_sole_delta_native=0.,maximum_lower_source_world_matrix_error=0.,maximum_model_carrier_native=0.,maximum_quarter_source_joint_angle=0.)
        rounding_bound=math.sqrt(3)/2*size;previous=None;endpoints={}
        for step in range(DURATION*4+1):
            tick=step/4;native=worlds(tracks,tick,profile);src=sample(ACTION,tick);source_skin=skin();source_float=rigid(src,False);source_rounded=rigid(src,True);packed=rigid(native,True);skin_error=np.linalg.norm(source_skin-source_float,axis=1)*size;model_error=np.linalg.norm(source_float-source_rounded,axis=1)*size;motion_error=np.linalg.norm(source_rounded-packed,axis=1)*size;evaluated_error=np.linalg.norm(source_skin-packed,axis=1)*size;maximum=float(motion_error.max());actual_channels=channels(rig)
            if tracks[25].sample(tick)!=idle_unused:raise ValueError('Unused29 source track changed from exact ownedIdle')
            for name,row in idle_channels.items():
                if name not in CHANGED and actual_channels[name]!=row:raise ValueError('Unchanged lower/relative-hand channel moved: '+str((tick,name)))
                if actual_channels[name]['location']!=row['location']or actual_channels[name]['scale']!=row['scale']:raise ValueError('Source local link/scale moved: '+str((tick,name)))
            lower=max(float(np.max(np.abs(src[j['index']]-idle[j['index']])))for j in profile['joints']if j['name']in('pelvis','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'))
            if lower>2e-6:raise ValueError('Actual lower source world matrices differ from Idle')
            if float(skin_error.max())>.003 or float(model_error.max())>rounding_bound+1e-5 or maximum>2 or np.any(evaluated_error>2+rounding_bound+skin_error+1e-5)or np.any(evaluated_error>skin_error+model_error+motion_error+1e-5):result['violations'].append(dict(kind='full_selected_source_native_quantization',tick=tick,motion=maximum,skin=float(skin_error.max()),evaluated=float(evaluated_error.max()),worst_native_point=used[int(motion_error.argmax())]))
            fixed=0.;local_angle=0.;local_dt=0.
            for j in profile['joints']:
                i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];s=src[i]if parent is None else np.linalg.inv(src[parent])@src[i];n=np.asarray(local(v));local_angle=max(local_angle,math.acos(float(np.clip((np.trace(s[:3,:3].T@n[:3,:3])-1)/2,-1,1))));local_dt=max(local_dt,float(np.abs(s[:3,3]-n[:3,3]).max()))
                if any(abs(x-1)>1e-6 for x in v[6:]):raise ValueError('Taunt scales a native body joint')
                if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
            if fixed>.1251 or local_angle>.01201 or local_dt>.1252:result['violations'].append(dict(kind='unchanged_local_packing',tick=tick,fixed_link=fixed,local_rotation=local_angle,local_translation=local_dt))
            body_floor=float(packed[:,1].min())*size-idle_floor;feet={i:float(transform(clouds[i],native[i])[:,1].min())*size-sole[i]for i in(19,24)};source_floor=float(source_skin[:,1].min())*size-idle_skin_floor;source_feet={i:float(source_skin[groups[i],1].min())*size-source_sole[i]for i in(19,24)};carry=max(float(np.abs(native[i][[0,2],3]-idle_native[i][[0,2],3]).max())for i in(0,1));angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@src[i][:3,:3])-1)/2,-1,1)))for i in range(26));previous=src
            if min(body_floor,source_floor,*feet.values(),*source_feet.values())< -2 or max(map(abs,feet.values()))>2 or max(map(abs,source_feet.values()))>2 or carry>.25 or angle>=.5:result['violations'].append(dict(kind='ground_fixed_plant_carrier_or_continuity',tick=tick,bodyfloor=body_floor,sourcefloor=source_floor,feet=feet,source_feet=source_feet,carry=carry,quarter_angle=angle))
            for joint,center,half,children in boxes:
                ni=np.linalg.inv(native[joint-4]);si=np.linalg.inv(src[joint-4]);outside=source_outside=-math.inf
                for child in children:
                    if child-4 not in body:continue
                    q=body[child-4];outside=max(outside,float((np.abs(transform(q,ni@native[child-4])-center)-half).max()));source_outside=max(source_outside,float((np.abs(transform(q,si@src[child-4])-center)-half).max()))
                result['hurtbox_coverage'].append(dict(tick=tick,engine_joint=joint,actual_native_body_outside=outside,actual_source_body_outside=source_outside));result['maximum_hurtbox_outside_native']=max(result['maximum_hurtbox_outside_native'],outside);result['maximum_source_hurtbox_outside_native']=max(result['maximum_source_hurtbox_outside_native'],source_outside)
                if max(outside,source_outside)>0:result['violations'].append(dict(kind='unchanged_body_hurtbox',tick=tick,engine_joint=joint,native_outside=outside,source_outside=source_outside))
            for key,value in [('maximum_source_native_vertex_default_native',maximum),('maximum_skin_to_rigid_FK_native',float(skin_error.max())),('maximum_actual_skin_to_native_native',float(evaluated_error.max())),('maximum_fixed_link_native',fixed),('maximum_support_sole_delta_native',max(map(abs,feet.values()))),('maximum_source_support_sole_delta_native',max(map(abs,source_feet.values()))),('maximum_lower_source_world_matrix_error',lower),('maximum_model_carrier_native',carry),('maximum_quarter_source_joint_angle',angle)]:result[key]=max(result[key],value)
            result['minimum_body_floor_delta_native']=min(result['minimum_body_floor_delta_native'],body_floor,source_floor);result['minimum_boot_floor_delta_native']=min(result['minimum_boot_floor_delta_native'],*feet.values(),*source_feet.values());result['quarters'].append(dict(tick=tick,source_native_vertex_default_native=maximum,actual_skin_to_native_default_native=float(evaluated_error.max()),skin_to_rigid_default_native=float(skin_error.max()),local_rotation_error=local_angle,local_translation_error=local_dt,fixed_link=fixed,body_floor_delta_native=body_floor,source_body_floor_delta_native=source_floor,boot_delta_native=feet,source_boot_delta_native=source_feet,model_carry_native=carry,lower_source_world_matrix_error=lower,quarter_source_angle=angle))
            if step in(0,DURATION*4):endpoints[tick]=(source_skin.copy(),packed.copy(),actual_channels)
        for tick,(source_skin,packed,values)in endpoints.items():
            se=float(np.linalg.norm(source_skin-idle_skin,axis=1).max())*size;ne=float(np.linalg.norm(packed-rigid(idle_native,True),axis=1).max())*size;result['joins'].append(dict(tick=tick,source_actual_mesh_to_Idle_native=se,packed_actual_mesh_to_Idle_native=ne,source_all_channels_exact=values==idle_channels))
            if values!=idle_channels or se>.003 or ne>2:result['violations'].append(dict(kind='actual_full_mesh_Idle_seam',tick=tick,source=se,packed=ne))
        original_contract(snapshot())
        if sha(source)!=author['candidate_sha256']or sha(binary)!=author['native_animation_sha256']or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only source audit changed physical source/package')
        result.update(pass_all=not result['violations'],quarter_count=len(result['quarters']),hurtbox_rows=len(result['hurtbox_coverage']),all54_original_source_records_exact=True,all250_canonical_RAW_exact=True,actual_relative_wrist_channels_and104held_faces_preserved=True,source_saved=False,native_callbacks_parser_ownership_and_release_still_pending=True,original_Smash_acting_not_source_game_animation=True);save()
        if not result['pass_all']:raise ValueError('Strict classic taunt source/native/ground/11hurtbox audit failed; see complete violations')
        print(json.dumps(dict(pass_all=True,quarters=len(result['quarters']),hurtbox_rows=len(result['hurtbox_coverage']),source_native=result['maximum_source_native_vertex_default_native'])))
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
