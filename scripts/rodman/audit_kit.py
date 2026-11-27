"""Saved source/actual native body+held-ball proof for the original kit study.

Quarter-frame motion/default-Size geometry, local packing, fixed links/feet,
Idle seams and actual physical contact clouds. Eleven inherited hurt descriptors
retain their RAW bytes; regional exposure is compared with the seven qualified
owned clips, not mislabeled as universal skin coverage.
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
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action
from scripts.rodman.author_kit import assets,digest,action_record,sample
from scripts.rodman.kit_data import KIT,CHANGED_BONES
PACKAGE=ROOT/'extra_characters/Rodman'
REGIONS={5:(5,),6:(6,),12:(11,12),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def transform(q,m):return q@m[:3,:3].T+m[:3,3]


def local(v):
    x,y,z,tx,ty,tz,sx,sy,sz=v;cx,cy,cz=math.cos(x),math.cos(y),math.cos(z);ix,iy,iz=math.sin(x),math.sin(y),math.sin(z)
    return np.asarray([[cz*cy*sx,(cz*iy*ix-iz*cx)*sy,(cz*iy*cx+iz*ix)*sz,tx],[iz*cy*sx,(iz*iy*ix+cz*cx)*sy,(iz*iy*cx-cz*ix)*sz,ty],[-iy*sx,cy*ix*sy,cy*cx*sz,tz],[0.,0.,0.,1.]])


def worlds(tracks,tick,profile):
    out=[]
    for j in profile['joints']:
        m=local(unpack_pose(tracks[j['index']].sample(tick)));out.append(m if j['parent'] is None else out[j['parent']]@m)
    return out


def outside(box,matrices,clouds):
    engine,center,half=box;inverse=np.linalg.inv(matrices[engine-4]);value=-math.inf
    for child in REGIONS[engine]:
        if child-4 in clouds:value=max(value,float((np.abs(transform(clouds[child-4],inverse@matrices[child-4])-center)-half).max()))
    return value


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every audit attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,quarters=[],hurt_rows=[],joins=[],contacts={})
    def save():(out/'source-native-kit-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);baseline=author['canonical54_RAW']
        if not author['pass_all'] or sha(source)!=author['candidate_sha256'] or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Exact saved source/canonical54 required')
        profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];held=manifest['basketball']['held_display']
        body,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl) for j in hi['joints']]);full,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,held if j.index==12 else j.dl) for j in hi['joints']])
        if len(body.tris)!=1744 or len(full.tris)!=1968:raise ValueError('Actual1744 body /1968 held variant topology required')
        native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1]) for c in t.corners))) for t in full.tris);body_clouds={};all_clouds={}
        for collection,clouds in ((body,body_clouds),(full,all_clouds)):
            for t in collection.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1]) for c in t.corners)
        body_clouds={j:np.asarray(sorted(q),float) for j,q in body_clouds.items()};all_clouds={j:np.asarray(sorted(q),float) for j,q in all_clouds.items()}
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        if digest(assets(rig))!=author['all_old_source_assets_sha256'] or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in author['preserved_actions'].items()):raise ValueError('Actual saved original assets/Actions changed')
        conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);bind=[np.asarray(m) for m in runtime_world_matrices(profile)];rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local)) for j in profile['joints']];names={j['name']:j['index'] for j in profile['joints']};objects=[];groups={};float_groups={};int_groups={};source_faces=Counter();cursor=0
        for obj in sorted((x for x in scene.objects if x.type=='MESH'),key=lambda x:x.name):
            mesh=obj.data;used=sorted({i for face in mesh.polygons for i in face.vertices});owners={};rounded={};positions={};mod=[m for m in obj.modifiers if m.type=='ARMATURE']
            if len(mod)!=1 or mod[0].object!=rig:raise ValueError('Actual selected rigid source armature modifier required: '+obj.name)
            to_local={j:np.linalg.inv(bind[j])@conversion@np.asarray(obj.matrix_world) for j in range(26)}
            for i in used:
                v=mesh.vertices[i];influences=[g for g in v.groups if g.weight>1e-6]
                if len(influences)!=1 or abs(influences[0].weight-1)>1e-6:raise ValueError('Original single-owner rigid source skin required')
                j=names[obj.vertex_groups[influences[0].group].name];q=(to_local[j]@np.asarray((*v.co,1.)))[:3];integer=tuple(round(float(x)) for x in q)
                if integer not in set(map(tuple,all_clouds.get(j,[]))):raise ValueError('Actual source vertex has no owned native rounded counterpart: '+str((obj.name,i,j,integer)))
                owners[i]=j;rounded[i]=integer;positions[i]=cursor;groups.setdefault(j,[]).append(cursor);float_groups.setdefault(j,[]).append(q);int_groups.setdefault(j,[]).append(integer);cursor+=1
            for face in mesh.polygons:
                if len(face.vertices)!=3 or len({owners[i] for i in face.vertices})!=1:raise ValueError('Triangulated same-owner source faces required')
                source_faces[owners[face.vertices[0]],tuple(sorted(rounded[i] for i in face.vertices))]+=1
            objects.append((obj,used,positions))
        if source_faces!=native_faces:raise ValueError('All1968 source/native faces and owners must match')
        groups={j:np.asarray(v,int) for j,v in groups.items()};float_groups={j:np.asarray(v,float) for j,v in float_groups.items()};int_groups={j:np.asarray(v,float) for j,v in int_groups.items()}
        def rigid(matrices,rounded):
            result=np.empty((cursor,3));clouds=int_groups if rounded else float_groups
            for j,ids in groups.items():result[ids]=transform(clouds[j],matrices[j])
            return result
        def source_pose(name,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            return [conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@inverse@bind[j['index']] for j in profile['joints']]
        def actual_skin():
            result=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual evaluated topology changed')
                    matrix=conversion@np.asarray(evaluated.matrix_world)
                    for i in used:result[positions[i]]=(matrix@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return result
        idle_source=source_pose('RODMAN_IDLE',0);idle_basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};idle_tracks=decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26);idle_native=worlds(idle_tracks,0,profile);idle_points=rigid(idle_native,True);idle_skin=actual_skin();floor=float(idle_points[:,1].min());skin_floor=float(idle_skin[:,1].min());sole={j:float(transform(q,idle_native[j])[:,1].min()) for j,q in body_clouds.items() if j in (19,24)};source_sole={j:float(idle_skin[groups[j],1].min()) for j in (19,24)}
        hurt_raw=main[profile['engine']['attribute_offset']+0x104:profile['engine']['attribute_offset']+0x104+11*36];boxes=[]
        for off in range(0,len(hurt_raw),36):
            engine,placement,grab,*v=struct.unpack_from('>3i6f',hurt_raw,off)
            if engine not in REGIONS:raise ValueError('Actual native hurt ownership must be measured before comparison')
            boxes.append((engine,np.asarray(v[:3]),np.asarray(v[3:])/2))
        inherited={box[0]:-math.inf for box in boxes};old_pose_count=0
        for slot,row in manifest['animations'].items():
            tracks=decode_tracks((PACKAGE/'animations'/(slot+'.bin')).read_bytes(),26)
            for tick in range(row['report']['duration_ticks']+1):
                m=worlds(tracks,tick,profile);old_pose_count+=1
                for box in boxes:inherited[box[0]]=max(inherited[box[0]],outside(box,m,body_clouds))
        result.update(source_sha256=sha(source),authoring_sha256=sha(folder/'authoring.json'),helper_sha256=sha(__file__),actual_body_faces=1744,actual_visible_held_variant_faces=1968,actual_ball_faces=224,all1968_source_native_faces_exact=True,default_size_applied_once=size,hurt_descriptor_RAW_sha256=hashlib.sha256(hurt_raw).hexdigest(),qualified7_clip_hurt_baseline_integer_rows=old_pose_count,inherited_regional_exposure_native=inherited,
            maximum_actual_source_native_default=0.,maximum_motion_codec_default=0.,maximum_skin_rigid_default=0.,minimum_floor_delta_default=math.inf,maximum_all_boot_delta_default=0.,maximum_fixed_link_native=0.)
        for slot,tuning in KIT.items():
            data=(folder/'animations'/(slot+'.bin')).read_bytes();again,report=export_action(profile,rig,bpy.data.actions[tuning['action']],loop=False);decoded=FT.load(fighter,data,0,1);tracks=decode_tracks(data,26)
            if data!=again or decoded['frames']!=tuning['duration']+1 or decoded['loop'] or FT.joint_order(fighter,1)!=list(range(4,29)) or decoded['entries']!=26 or decoded['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual ordinary25 body +knownunused29 finite format differs')
            previous=None
            for step in range(tuning['duration']*4+1):
                tick=step/4;s=source_pose(tuning['action'],tick);n=worlds(tracks,tick,profile);src_float=rigid(s,False);src_rounded=rigid(s,True);skin=actual_skin();packed=rigid(n,True);motion=float(np.linalg.norm(src_rounded-packed,axis=1).max())*size;total=float(np.linalg.norm(skin-packed,axis=1).max())*size;rigid_error=float(np.linalg.norm(skin-src_float,axis=1).max())*size
                if motion>2 or total>2 or rigid_error>.003:raise ValueError('Actual source/native geometry exceeds strict default2: '+str((slot,tick,motion,total,rigid_error)))
                fixed=0.;local_rotation=0.;local_translation=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];a_local=s[i] if parent is None else np.linalg.inv(s[parent])@s[i];b_local=local(v);local_rotation=max(local_rotation,math.acos(float(np.clip((np.trace(a_local[:3,:3].T@b_local[:3,:3])-1)/2,-1,1))));local_translation=max(local_translation,float(np.abs(a_local[:3,3]-b_local[:3,3]).max()))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    if any(abs(x-1)>1e-6 for x in v[6:]):raise ValueError('A new native body scale changed')
                    if j['name'] not in CHANGED_BONES and max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c]) for r in range(4) for c in range(4))>2e-5:raise ValueError('A supposedly fixed original source channel moved')
                if fixed>.1251 or local_rotation>.01201 or local_translation>.1252:raise ValueError('Native local packing/fixed-link bound failed: '+str((slot,tick,fixed,local_rotation,local_translation)))
                floor_delta=(float(packed[:,1].min())-floor)*size;source_floor=(float(skin[:,1].min())-skin_floor)*size;feet={j:(float(transform(body_clouds[j],n[j])[:,1].min())-sole[j])*size for j in (19,24)};source_feet={j:(float(skin[groups[j],1].min())-source_sole[j])*size for j in (19,24)};carry=max(float(np.abs(n[i][[0,2],3]-idle_native[i][[0,2],3]).max()) for i in (0,1))
                angle=0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3,:3].T@s[i][:3,:3])-1)/2,-1,1))) for i in range(26));previous=s
                if min(floor_delta,source_floor,*feet.values(),*source_feet.values())< -2 or max(map(abs,feet.values()))>2 or max(map(abs,source_feet.values()))>2 or carry>.25 or angle>=.5:raise ValueError('Fixed boot/floor/root/quarter continuity failed: '+str((slot,tick,floor_delta,source_floor,feet,source_feet,carry,angle)))
                for box in boxes:
                    sv,nv=outside(box,s,body_clouds),outside(box,n,body_clouds);engine=box[0];si,ni=np.linalg.inv(s[engine-4]),np.linalg.inv(n[engine-4]);bound=0.
                    for child in REGIONS[engine]:
                        if child-4 not in body_clouds:continue
                        cloud=body_clouds[child-4];a_op=si@s[child-4];b_op=ni@n[child-4];bound=max(bound,float(np.linalg.norm(a_op[:3,:3]-b_op[:3,:3],2))*float(np.linalg.norm(cloud,axis=1).max())+float(np.linalg.norm(a_op[:3,3]-b_op[:3,3])))
                    if sv>inherited[engine]+1e-5 or nv>inherited[engine]+bound+1e-5:raise ValueError('New regional exposure exceeds owned7-clip baseline +actual codec operator bound: '+str((slot,tick,engine,sv,nv,inherited[engine],bound)))
                    result['hurt_rows'].append(dict(slot=slot,tick=tick,engine_joint=engine,source_outside=sv,packed_outside=nv,old_owned_maximum=inherited[engine],derived_codec_bound=bound))
                result['quarters'].append(dict(slot=slot,tick=tick,motion_codec=motion,actual_source_native=total,fixed_links=fixed,local_rotation=local_rotation,local_translation=local_translation,floor_delta=floor_delta,feet=feet,source_feet=source_feet,carrier=carry,quarter_angle=angle))
                result['maximum_actual_source_native_default']=max(result['maximum_actual_source_native_default'],total);result['maximum_motion_codec_default']=max(result['maximum_motion_codec_default'],motion);result['maximum_skin_rigid_default']=max(result['maximum_skin_rigid_default'],rigid_error);result['minimum_floor_delta_default']=min(result['minimum_floor_delta_default'],floor_delta);result['maximum_all_boot_delta_default']=max(result['maximum_all_boot_delta_default'],*map(abs,feet.values()));result['maximum_fixed_link_native']=max(result['maximum_fixed_link_native'],fixed)
                if tick in (0,tuning['duration']):
                    seam=float(np.linalg.norm(packed-idle_points,axis=1).max())*size;source_seam=float(np.linalg.norm(skin-idle_skin,axis=1).max())*size
                    if seam>2 or source_seam>.003:raise ValueError('Actual source/packed Idle seam failed: '+str((slot,tick,seam,source_seam)))
                    result['joins'].append(dict(slot=slot,tick=tick,source_vertex_seam=source_seam,packed_vertex_seam=seam))
            contact_joints=(5,6) if slot.startswith('BOXOUT') else (6,) if slot=='JAB_1' else (12,) if slot=='JAB_2' else (6,12);contact=[]
            for j in contact_joints:
                q=np.concatenate((body_clouds[j],float_groups[j]));center=(q.min(axis=0)+q.max(axis=0))/2;radius=math.ceil(float(np.linalg.norm(q-center,axis=1).max()))+4;contact.append(dict(engine_joint=j+4,center_native=list(map(float,center)),radius_native=radius,physical_source_cloud_points=len(q),source_and_packed_radial_margin=radius-float(np.linalg.norm(q-center,axis=1).max()),samegroup=0))
            result['contacts'][slot]=contact;save()
        if any(sha(PACKAGE/n)!=h for n,h in baseline.items()) or sha(source)!=author['candidate_sha256']:raise ValueError('Read-only audit changed source or canonical54')
        result.update(pass_all=True,quarter_rows=len(result['quarters']),hurt_rows_count=len(result['hurt_rows']),join_rows=len(result['joins']),native_binary_sha256={s:sha(folder/'animations'/(s+'.bin')) for s in KIT},live_gameplay_verified=False,
            boundaries=['All1744 actor/224 held-ball source faces and actual ordinary native body geometry','Strict total actual source/native2 at actual defaultSize; local codec/fixedlinks unchanged','Eleven RAW native hurtboxes compared with actual prior seven-owned-clip regional exposure; no full-skin coverage claim','Actor model-local proof only; native world physics/contact events/input/interruption/compiledFile/heap/boot remain separate','Source contact sphere fits are original reversible tuning, not an extracted game move'])
        save();print(json.dumps({k:v for k,v in result.items() if k in ('pass_all','quarter_rows','hurt_rows_count','join_rows','maximum_actual_source_native_default','minimum_floor_delta_default','maximum_all_boot_delta_default')}))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
