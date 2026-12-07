"""Append five Hero-specific grab Actions to the actual saved48; never install.

The source body's original frames, rig and pixels are preserved. Own heavy28
translation is authored from actual right-glove geometry; its orientation stays
the source helper's rest orientation, avoiding wrist-roll victim inversion.
"""
import argparse,hashlib,json,math,os,sys,traceback,shutil
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.author import motion,A,AI
from scripts.bomberman.prepare import PACKAGE,REFERENCE
from scripts.bomberman.grab_author_pair_v1 import load_folder
from scripts.bomberman.grounding import plant
from scripts.bomberman.compatibility import linear_animation
from scripts.bomberman.grab_data import TAKES,FLAGS,JOINS,markers,HEAVY_SOURCE,HAND_SOURCE
from blend_gamespace import _GameSpace,sample_action
import jointanim as JA
import figatree as FT

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def plain(v):
    if hasattr(v,'to_dict'):return {k:plain(x)for k,x in v.to_dict().items()}
    if hasattr(v,'to_list'):return [plain(x)for x in v.to_list()]
    if isinstance(v,(tuple,list)):return [plain(x)for x in v]
    if isinstance(v,dict):return {k:plain(x)for k,x in v.items()}
    return v
def canonical(v):return json.dumps(plain(v),sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def curves(a):return list(a.fcurves)if a.is_action_legacy else[c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
def record(a):return dict(name=a.name,frame_range=list(a.frame_range),use_frame_range=a.use_frame_range,frame_start=a.frame_start,frame_end=a.frame_end,fake=a.use_fake_user,properties={k:a[k]for k in a.keys()},markers=[(m.name,m.frame)for m in a.pose_markers],curves=[[c.data_path,c.array_index,c.extrapolation,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type]for k in c.keyframe_points]]for c in curves(a)])
def assets(rig):
    return dict(objects=[dict(name=o.name,type=o.type,matrix=[list(x)for x in o.matrix_world],hide=(o.hide_render,o.hide_viewport,o.hide_get()),props={k:o[k]for k in o.keys()},mesh=dict(vertices=[list(v.co)for v in o.data.vertices],faces=[(list(f.vertices),f.material_index)for f in o.data.polygons],uv={l.name:[list(x.uv)for x in l.data]for l in o.data.uv_layers},weights=[[(o.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in o.data.vertices],materials=[m.name if m else None for m in o.data.materials],modifiers=[(m.name,m.type,getattr(m,'object',None).name if getattr(m,'object',None)else None)for m in o.modifiers])if o.type=='MESH'else None)for o in sorted(bpy.data.objects,key=lambda x:x.name)],bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,matrix=[list(x)for x in b.matrix_local],head=list(b.head_local),tail=list(b.tail_local))for b in rig.data.bones],constraints=[(b.name,c.name,c.type,c.mute)for b in rig.pose.bones for c in b.constraints],images=[dict(name=i.name,size=list(i.size),path=i.filepath,packed=hashlib.sha256(bytes(i.packed_file.data)).hexdigest()if i.packed_file else None,colorspace=i.colorspace_settings.name)for i in sorted(bpy.data.images,key=lambda x:x.name)],materials=[dict(name=m.name,color=list(m.diffuse_color),nodes=[(n.name,n.bl_idname,getattr(n,'image',None).name if getattr(n,'image',None)else None)for n in m.node_tree.nodes]if m.use_nodes else[])for m in sorted(bpy.data.materials,key=lambda x:x.name)])
def smooth(t):t=max(0.,min(1.,t));return t*t*(3-2*t)
def lerp(a,b,w):return {i:tuple((1-w)*x+w*y for x,y in zip(a.get(i,(0,0,0)),b.get(i,(0,0,0))))for i in a.keys()|b.keys()}
def rotations(slot,t):
    grab,_=motion('GRAB',8,28);idle,_=motion('IDLE',0,120)
    # World-axis deltas follow this source's measured axis/limb convention.
    held={4:(-.55,0,.15),5:(-.90,0,0),10:(-.72,0,-.16),11:(-.82,0,0),2:(.08,0,0)}
    r=TAKES[slot];d=r['duration']
    if slot=='GRAB_NATIVE_V1':
        original=t if t<=8 else 8 if t<=11 else 8+(t-11)*20/17
        return motion('GRAB',original,28)[0],smooth(t/8)if t<8 else 1-smooth((t-11)/17)
    if slot=='GRAB_PULL_NATIVE_V1':return lerp(grab,held,smooth(t/d)),1.
    if slot=='GRAB_WAIT_REFERENCE_V1':return held,1.
    release=r['release'];w=smooth(t/release)if t<=release else 1-smooth((t-release)/(d-release))
    if slot.startswith('THROW_F'):
        drive={4:(-1.18,0,.12),5:(-.14,0,0),10:(-1.25,0,-.12),11:(-.10,0,0),2:(.16,0,0)}
    else:
        # Segmented Hero torso turns on its own body joint; TopN/FP facing stays native.
        drive={4:(-.95,0,.12),5:(-.30,0,0),10:(-1.10,0,-.12),11:(-.20,0,0),2:(.07,math.radians(140),0)}
    return lerp(held,drive,w)if t<=release else lerp(idle,drive,w),1. if t<=release else w

def transport_images(candidate,study,witness):
    """Preserve unchanged image paths by mirroring their actual byte dependencies."""
    expected={r['name']:r for r in json.loads(witness.read_bytes())['rows'][0]['images']}
    rows=[];seen={}
    for image in bpy.data.images:
        if image.packed_file or image.source!='FILE':continue
        old=expected[image.name]
        if image.filepath!=old['filepath']:raise ValueError('Original image path changed '+image.name)
        source=Path(bpy.path.abspath(image.filepath)).resolve()
        if not source.is_file()or sha(source)!=old['external_file_sha256']:raise ValueError('Actual source image bytes changed '+image.name)
        record=dict(name=image.name,filepath=image.filepath,source=str(source),sha256=sha(source),bytes=source.stat().st_size)
        if image.filepath.startswith('//'):
            target=(candidate.parent/image.filepath[2:]).resolve()
            if not target.is_relative_to(study.resolve()):raise ValueError('Image transport escaped fresh study '+str(target))
            if target in seen and seen[target]!=record['sha256']:raise ValueError('Conflicting relative image dependencies')
            seen[target]=record['sha256'];target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                if sha(target)!=record['sha256']:raise ValueError('Preserve different existing transport image')
            else:shutil.copyfile(source,target)
            if sha(target)!=record['sha256']:raise ValueError('Image transport bytes differ')
            record['destination']=str(target)
        elif not Path(image.filepath).is_absolute():raise ValueError('Unsupported non-Blender relative image path')
        rows.append(record)
    return rows

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing root sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve()
    ready=json.loads(a.readiness.read_bytes())
    for name,want in {**ready['helper_sha256'],**ready['baseline_RAW']}.items():
        if sha(ROOT/name)!=want:raise ValueError('Frozen Bomberman input changed '+name)
    if out.exists()or not out.is_relative_to(ROOT/'artifacts/bomberman'):raise ValueError('Fresh own artifact output required')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False,source_saved=False,unbound=True)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        before={x.relative_to(PACKAGE).as_posix():sha(x)for x in PACKAGE.rglob('*')if x.is_file()};source=PACKAGE/'bomberman.blend';source_hash=sha(source)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['fighter'];old={x.name:digest(record(x))for x in bpy.data.actions};old_assets=digest(assets(rig));modes={b.name:b.rotation_mode for b in rig.pose.bones}
        if len(old)!=48 or len(rig.data.bones)!=len(rig.pose.bones)or not all('BOMBERMAN_'+s in old for s in ('GRAB','THROW_F','THROW_B','IDLE')):raise ValueError('Actual saved48 Hero Actions/rig required')
        own=json.loads((PACKAGE/'animation_sources.json').read_bytes())['owned'];f=load_folder(PACKAGE);gs=_GameSpace.make(REFERENCE)
        if gs is None or gs.arm!=rig or FT.joint_order(f,1)!=list(range(4,28))or FT.joint_order(f,FLAGS)!=list(range(4,29)):raise ValueError('Actual ordinary24/grab25 traversal required')
        if int.from_bytes(f.main[f.attr+0x334:f.attr+0x338],'big')!=28:raise ValueError('Actual heavy attachment game28 required')
        (out/'protected48').mkdir();(out/'animations').mkdir();old_exports={}
        def exported(action,flags,loop):
            restore=gs.keep()
            try:frames,values,keys=sample_action(gs,action);return linear_animation(f,flags,values,loop),dict(frames=frames,values=values,keys=keys)
            finally:restore()
        def preserved(phase):
            gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
            gs.sample(0)
            bpy.context.view_layer.update()
            if digest(assets(rig))!=old_assets or {b.name:b.rotation_mode for b in rig.pose.bones}!=modes or any(digest(record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('Old48 source actor/props/rig/material/Action changed')
            for s,m in own.items():
                raw,data=exported(bpy.data.actions[m['action']],m['flags'],m['loop']);again,_=exported(bpy.data.actions[m['action']],m['flags'],m['loop'])
                if raw!=again or raw!=(PACKAGE/'animations'/(s+'.bin')).read_bytes():raise ValueError('Old48 exact twice source reexport failed '+s)
                old_exports[s]=m['sha256'];(out/'protected48'/(s+'.bin')).write_bytes(raw)
        preserved('before')
        candidates=[o for o in bpy.data.objects if o.type=='MESH'and o.get('bomberman_sprite')and any(g.name=='joint_12'for g in o.vertex_groups)]
        result['right_glove_source_candidates']=[dict(name=o.name,collections=[c.name for c in o.users_collection],selected_source_object=o.get('bomberman_source_object'),vertices=len(o.data.vertices))for o in candidates];save()
        # The authored scene also contains low-detail/electric copies. Measure
        # the actual original high-detail Costume0 source, as the model export does.
        glove=[o for o in candidates if o.name in bpy.data.collections['Costume 0'].objects]
        if len(glove)!=1:raise ValueError('Exactly one original right-glove source quad required')
        glove=glove[0];gs.use(bpy.data.actions['BOMBERMAN_IDLE']);locals_=gs.sample(0);worlds_={}
        idle_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        for j in json.loads((PACKAGE/'profile.json').read_bytes())['joints']:
            i=j['index'];parent=j['parent'];m=Matrix(locals_['joint_'+str(i).zfill(2)]);worlds_[i]=m if parent is None else worlds_[parent]@m
        inverse=worlds_[HAND_SOURCE].inverted();local_glove=[inverse@AI@glove.matrix_world@v.co for v in glove.data.vertices];lo=Vector(tuple(min(v[i]for v in local_glove)for i in range(3)));hi=Vector(tuple(max(v[i]for v in local_glove)for i in range(3)));center=(lo+hi)/2;integer=[round(x)for x in center];radius=math.ceil(max((v-Vector(integer)).length for v in local_glove))+1
        geometry=dict(right_glove_local=dict(source_joint=HAND_SOURCE,game_joint=HAND_SOURCE+4,source_vertices=len(local_glove),center=integer,radius=radius,actual_source_local_points=[list(v)for v in local_glove],camera_facing_quad_not_solid_mesh=True))
        rows=[];new={};reports={}
        for slot,spec in TAKES.items():
            if spec['action']in bpy.data.actions:raise ValueError('Append-only new grab Actions')
            act=bpy.data.actions.new(spec['action']);act.use_fake_user=True
            for k,v in dict(bomberman_native_slot=slot,bomberman_loop=spec['loop'],bomberman_ticks=spec['duration'],n64_flags='10000001',n64_loop=spec['loop'],bomberman_unbound_grab_study=True).items():act[k]=v
            poses=[]
            for t in range(spec['duration']+1):
                result['active_source_pose']=dict(slot=slot,tick=t);rig.animation_data.action=None;rot,anchor_weight=rotations(slot,t);root=plant(rot,[0,0,0])
                for b in rig.pose.bones:
                    b.matrix_basis=Matrix.Identity(4)
                    if not b.name.startswith('joint_'):continue
                    j=int(b.name[-2:]);B=b.bone.matrix_local.to_3x3().normalized()
                    if j in rot:
                        rx,ry,rz=rot[j];delta=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X');b.rotation_quaternion=(B.inverted()@A.to_3x3()@delta@AI.to_3x3()@B).to_quaternion()
                    if j==0:b.location=B.inverted()@A.to_3x3()@Vector(root)
                bpy.context.view_layer.update()
                exact_Idle_endpoint=(slot=='GRAB_NATIVE_V1'and t==0)or(slot in ('THROW_F_NATIVE_V1','THROW_B_NATIVE_V1')and t==spec['duration'])
                if exact_Idle_endpoint:
                    if anchor_weight!=0.:raise ValueError('Owned Idle endpoint cannot retain a victim anchor')
                    # The retained scene has authored forearm refinements absent
                    # from the legacy procedural motion defaults. Reuse its real
                    # Idle0 source basis at the three declared neutral joins.
                    for b in rig.pose.bones:b.matrix_basis=idle_basis[b.name]
                    bpy.context.view_layer.update()
                heavy=rig.pose.bones['joint_24'];m=heavy.matrix.copy();neutral=m.translation.copy();evaluated=glove.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
                try:center=sum((evaluated.matrix_world@v.co for v in mesh.vertices),Vector())/len(mesh.vertices)
                finally:evaluated.to_mesh_clear()
                m.translation=neutral.lerp(center,anchor_weight);heavy.matrix=m;bpy.context.view_layer.update()
                # Only helper translation changes. Its neutral orientation and all scales remain native.
                poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones});rows.append(dict(slot=slot,tick=t,root_model_vertical=root[1],root_horizontal=[root[0],root[2]],glove_source_center=list(center),heavy_source_world=list(heavy.head),anchor_weight=anchor_weight,exact_owned_Idle_endpoint=exact_Idle_endpoint))
            rig.animation_data.action=act
            for t,pose in enumerate(poses):
                bpy.context.scene.frame_set(t)
                for b in rig.pose.bones:
                    b.matrix_basis=pose[b.name]
                    for prop in ('location','rotation_quaternion','scale'):b.keyframe_insert(prop,frame=t,group=b.name)
            for c in curves(act):
                for key in c.keyframe_points:key.interpolation='LINEAR'
            for name,t in markers(slot).items():act.pose_markers.new(name).frame=t
            raw,data=exported(act,FLAGS,spec['loop']);(out/'animations'/(slot+'.bin')).write_bytes(raw);reports[slot]=dict(action=act.name,flags=FLAGS,loop=spec['loop'],duration=spec['duration'],sha256=sha(out/'animations'/(slot+'.bin')),bytes=len(raw),source=data);new[act.name]=digest(record(act))
        if len(bpy.data.actions)!=53:raise ValueError('Actual old48 plus five new Actions required')
        _,idle_data=exported(bpy.data.actions['BOMBERMAN_IDLE'],1,True)
        from scripts.bomberman.verify import worlds
        source_joins=[]
        for left,right in JOINS:
            def packet(key):
                s,t=key;return worlds(f,(idle_data if s=='IDLE'else reports[s]['source'])['values'],t)
            aa,bb=packet(left),packet(right);error=max(abs(float(aa[i][r,c]-bb[i][r,c]))for i in range(25)for r in range(4)for c in range(4));source_joins.append(dict(left=left,right=right,maximum_source_matrix_error=error))
            if error>2e-5:raise ValueError('New source catch/hold/throw boundary exceeds2e-5: '+str(source_joins[-1]))
        preserved('before_save');rig.animation_data.action=bpy.data.actions['BOMBERMAN_IDLE'];bpy.context.scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=out/'extra_characters/Bomberman/bomberman-grabs-source53.blend';candidate.parent.mkdir(parents=True,exist_ok=True);result['image_transport']=transport_images(candidate,out,ROOT/'artifacts/bomberman/grab-image-transport-witness-v1/image-transport.json');save();bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);candidate_sha=sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['fighter'];gs=_GameSpace.make(REFERENCE);preserved('after_reload')
        for slot,spec in TAKES.items():
            raw,data=exported(bpy.data.actions[spec['action']],FLAGS,spec['loop']);again,_=exported(bpy.data.actions[spec['action']],FLAGS,spec['loop'])
            if raw!=again or raw!=(out/'animations'/(slot+'.bin')).read_bytes()or digest(record(bpy.data.actions[spec['action']]))!=new[spec['action']]:raise ValueError('New saved-source deterministic export differs')
        if before!={x.relative_to(PACKAGE).as_posix():sha(x)for x in PACKAGE.rglob('*')if x.is_file()}or sha(source)!=source_hash:raise ValueError('Current selected Hero package/source changed')
        result.update(pass_all=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_sha,source_Actions=53,base_source_sha256=source_hash,baseline_package_RAW=before,all48_reference_Actions=old,new5_Actions=new,old48_native_exports_exact=old_exports,assets_sha256=old_assets,source_rotation_modes=modes,animations=reports,source_construction=rows,source_integer_pose_count=len(rows),source_joins=source_joins,geometry=geometry,native_flags=FLAGS,heavy_game_joint=28,ordinary24_and_capture25_orders_verified=True,GRAB_WAIT_reference_only_no_native_descriptor=True,quarter_geometry_joins_contact_victim_native_and_full_visual_pending=True,live_verified=False)
        save();print(json.dumps(dict(pass_all=True,source_Actions=53,old48_preserved=True,new5=True,candidate_sha256=candidate_sha)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
if __name__=='__main__':main()
