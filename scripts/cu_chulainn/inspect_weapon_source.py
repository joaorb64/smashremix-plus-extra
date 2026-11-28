"""Read-only own actor/prop Action, anatomy/material and crouch compatibility.

Measures the current refined source, never substitutes inherited translations
for editable rig links. A failed crouch fit is evidence, not source acceptance.
No source save, mesh creation, dependency installation or canonical write.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from SSB import N64,SSBtbl
from tests.blitz_mips import CompiledRom,symbols
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.cu_chulainn.native_audit import local
PACKAGE=ROOT/'extra_characters/CuChulainn'
INVENTORY='7f4430a9f1e07d13b976fd694d7c5dac299194c5521df981e0408c53bdf36546'
SOURCE='a218122e4730e38770f965576856f2ac0dac820b49c33cf6ec6b075662e397d3'
ACTOR_MESHES=('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def plain(v):
    if v is None or isinstance(v,(str,bool,int,float)):return v
    if isinstance(v,bpy.types.ID):return dict(ID_type=v.bl_rna.identifier,name=v.name)
    if hasattr(v,'items'):return{k:plain(x)for k,x in v.items()}
    return[plain(x)for x in v]
def digest(v):return hashlib.sha256((json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode('utf-8')).hexdigest()
def action_record(a):return dict(name=a.name,fake_user=a.use_fake_user,frame_range=list(a.frame_range),markers=[[m.name,m.frame]for m in a.pose_markers],properties={k:plain(a[k])for k in a.keys()},curves=[[c.data_path,c.array_index,c.extrapolation,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type]for k in c.keyframe_points]]for c in _curves(a)])
def assets():
    result=dict(objects=[],meshes=[],armatures=[],materials=[],images=[])
    for o in sorted(bpy.data.objects,key=lambda x:x.name):
        result['objects'].append(dict(name=o.name,type=o.type,parent=o.parent.name if o.parent else None,matrix=[list(r)for r in o.matrix_world],hide_render=o.hide_render,properties={k:plain(o[k])for k in o.keys()},active_Action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None,modifiers=[dict(name=m.name,type=m.type,armature=getattr(m,'object',None).name if getattr(m,'object',None)else None)for m in o.modifiers]))
        if o.type=='MESH':
            m=o.data;result['meshes'].append(dict(name=o.name,data=m.name,vertices=[list(v.co)for v in m.vertices],faces=[(list(p.vertices),p.material_index)for p in m.polygons],weights=[[(o.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in m.vertices],UVs={u.name:[list(v.uv)for v in u.data]for u in m.uv_layers},corner_colors={c.name:dict(domain=c.domain,type=c.data_type,values=[list(v.color)for v in c.data])for c in m.color_attributes},materials=[m.name if m else None for m in m.materials]))
        if o.type=='ARMATURE':result['armatures'].append(dict(name=o.name,bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,matrix=[list(r)for r in b.matrix_local],head=list(b.head_local),tail=list(b.tail_local))for b in o.data.bones]))
    for m in sorted(bpy.data.materials,key=lambda x:x.name):result['materials'].append(dict(name=m.name,nodes=[dict(name=n.name,type=n.bl_idname,mute=n.mute,image=getattr(n,'image',None).name if getattr(n,'image',None)else None,layer_name=getattr(n,'layer_name',None),inputs={i.name:plain(i.default_value)for i in n.inputs if hasattr(i,'default_value')})for n in m.node_tree.nodes]if m.use_nodes else [],links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name)for l in m.node_tree.links]if m.use_nodes else [],diffuse=list(m.diffuse_color)))
    for i in sorted(bpy.data.images,key=lambda x:x.name):
        p=np.empty(len(i.pixels),np.float32);i.pixels.foreach_get(p);result['images'].append(dict(name=i.name,filepath=i.filepath,size=list(i.size),pixels_sha256=hashlib.sha256(p.astype('<f4',copy=False).tobytes()).hexdigest(),packed_sha256=hashlib.sha256(bytes(i.packed_file.data)).hexdigest()if i.packed_file else None))
    return result
def world(profile,values):
    out=[]
    for j in profile['joints']:
        m=np.asarray(local(values[j['index']]),float);out.append(m if j['parent']is None else out[j['parent']]@m)
    return out
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh read-only source inspection required')
    out.mkdir(parents=True);result=dict(measurement_completed=False,source_saved=False,canonical_changed=False,new_Actions_created=False)
    def save():(out/'source-inspection.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if sha(a.inventory)!=INVENTORY:raise ValueError('Exact current35 own inventory required')
        inventory=read(a.inventory);baseline=inventory['physical_RAW']
        if sha(PACKAGE/'cu_chulainn.blend')!=SOURCE or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Selected current35/source identity changed')
        profile=load_profile(PACKAGE/'profile.json');binding=read(PACKAGE/'animation_sources.json');manifest=read(PACKAGE/'source-manifest.json');bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'cu_chulainn.blend'),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;original_frame=(scene.frame_current,scene.frame_subframe);original_action=rig.animation_data.action;original_slot=rig.animation_data.action_slot;original_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones};before=assets();asset_sha=digest(before);actions={a.name:digest(action_record(a))for a in bpy.data.actions};clips={}
        for slot,row in binding.items():
            data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if data!=(PACKAGE/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Actual source/native owned clip differs: '+slot)
            clips[slot]=dict(action=row['action'],report=report,sha256=hashlib.sha256(data).hexdigest())
        idle_action=bpy.data.actions[binding['IDLE']['action']]
        def sample(tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
            rig.animation_data.action=idle_action;rig.animation_data.action_slot=idle_action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update();return{b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        idle_samples={}
        for tick in(0,clips['IDLE']['report']['duration_ticks']/2,clips['IDLE']['report']['duration_ticks']):
            basis=sample(tick);arms={};legs={}
            for side in('L','R'):
                for parts,target in((('upper_arm','forearm','hand'),arms),(('thigh','shin','foot'),legs)):
                    u,l,h=[rig.pose.bones[n+'.'+side]for n in parts];x,y,z=u.head.copy(),l.head.copy(),h.head.copy();axis=(z-x).normalized();pole=y-x-axis*(y-x).dot(axis);target[side]=dict(upper_length_m=(y-x).length,lower_length_m=(z-y).length,pole_magnitude_m=pole.length,pole=list(pole),source_basis={b.name:[list(r)for r in b.matrix]for b in(u,l,h)},actual_heads={b.name:list(b.head)for b in(u,l,h)},fallback_used=False)
            idle_samples[str(tick)]=dict(basis={n:[list(r)for r in m]for n,m in basis.items()},arm_guides=arms,leg_guides=legs)
        idle=sample(0);C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();bind=runtime_world_matrices(profile);rest_inverse=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']];names={j['name']:j['index']for j in profile['joints']};groups={};objects=[];metadata=[];cursor=0;source_faces=Counter()
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris)
        for name in ACTOR_MESHES:
            obj=bpy.data.objects[name];used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={};qdict={};owners={}
            for i in used:
                v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual rigid actor/held-prop ownership differs')
                j=names[obj.vertex_groups[weights[0].group].name];q=tuple(round(x)for x in bind[j].inverted()@C@obj.matrix_world@v.co);groups.setdefault(j,[]).append((cursor,q));positions[i]=cursor;metadata.append(dict(object=name,source_vertex=i,joint=j,local_native_q=q));owners[i]=j;qdict[i]=q;cursor+=1
            for f in obj.data.polygons:
                if len(f.vertices)!=3 or len({owners[i]for i in f.vertices})!=1:raise ValueError('Actual same-owner source triangles required')
                source_faces[owners[f.vertices[0]],tuple(sorted(qdict[i]for i in f.vertices))]+=1
            objects.append((obj,used,positions))
        if source_faces!=native_faces or len(model.tris)!=manifest['actor_base_triangles']:raise ValueError('Actual source/default-native4174 actor/held-prop pairing differs')
        def skin():
            points=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual evaluated topology changed')
                    m=np.asarray(C@evaluated.matrix_world)
                    for i in used:points[positions[i]]=(m@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return points
        def rigid(matrices):
            points=np.empty((cursor,3))
            for j,rows in groups.items():
                ids=[i for i,q in rows];q=np.asarray([q for i,q in rows],float);m=matrices[j];points[ids]=q@m[:3,:3].T+m[:3,3]
            return points
        idle_skin=skin();idle_tracks=decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26);idle_native=world(profile,[unpack_pose(idle_tracks[i].sample(0))for i in range(26)]);idle_packed=rigid(idle_native);cap=Path(inventory['own_capture']);build=read(cap/'build.json');rom=CompiledRom(cap/'CuChulainn-signatures.z64');labels=symbols(cap/'symbols.log');table=SSBtbl.fromROM(N64(rom.data));base=labels['Character.CUCHULAINN_character_struct'];row=struct.unpack('>5I',rom.block(0x80128DD8+0x1D*20,20));file,events,flags=struct.unpack('>3I',rom.block(rom.word(base+0x64)+(row[0]>>22)*12,12));data=bytes(table[file].extract('data'));decoded=FT.load(fighter,data,0,flags)
        if hashlib.sha256(rom.data).hexdigest()!=build['rom_sha256']or flags!=0 or not decoded['loop']or decoded['frames']!=161 or FT.joint_order(fighter,flags)!=list(range(4,29)):raise ValueError('Exact measured own inherited CrouchWait160/ordinary25 required')
        values=[]
        for j in profile['joints']:
            d=decoded['values'].get(SP.joint_name(j['index']+4));values.append([d[k][0]for k in('rx','ry','rz','tx','ty','tz','sx','sy','sz')]if d is not None else[*j['bind_local']['rotation_radians'],*j['bind_local']['translation'],*j['bind_local']['scale']])
        native=world(profile,values);native_points=rigid(native);rig.animation_data.action=None;projection={}
        for j in profile['joints']:
            b=rig.pose.bones[j['name']]
            if j['index']in profile['authoring']['immutable_joints']:b.matrix_basis=idle[b.name]
            else:
                b.matrix=rig.matrix_world.inverted()@Ci@Matrix(native[j['index']])@bind[j['index']].inverted()@C@b.bone.matrix_local;b.scale=(1,1,1)
                if j['index']not in profile['authoring']['translation_joints']:projection[b.name]=list(b.location);b.location=(0,0,0)
            bpy.context.view_layer.update()
        fitted=skin();size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];errors=np.linalg.norm(fitted-native_points,axis=1)*size;worst=int(errors.argmax());sf=(float(fitted[:,1].min())-float(idle_skin[:,1].min()))*size;nf=(float(native_points[:,1].min())-float(idle_packed[:,1].min()))*size;feet={}
        for side in('L','R'):
            ids=[i for i,q in groups[names['foot.'+side]]];feet[side]=dict(source_delta=(float(fitted[ids,1].min())-float(idle_skin[ids,1].min()))*size,native_delta=(float(native_points[ids,1].min())-float(idle_packed[ids,1].min()))*size,source_absolute=float(fitted[ids,1].min())*size,native_absolute=float(native_points[ids,1].min())*size)
        immutable=max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle[j['name']][r][c])for j in profile['joints']if j['index']in profile['authoring']['immutable_joints']for r in range(4)for c in range(4));fixed=max(max(map(abs,rig.pose.bones[j['name']].location))for j in profile['joints']if j['index']not in profile['authoring']['translation_joints']);all_feet=[v[k]for v in feet.values()for k in v];source_floor=float(fitted[:,1].min())*size;native_floor=float(native_points[:,1].min())*size
        compatible=float(errors[worst])<=2 and min(sf,nf,source_floor,native_floor,*all_feet)>=-2 and max(map(abs,all_feet))<=2 and immutable<=2e-5 and fixed<=2e-5
        crouch=dict(compatible=compatible,measurement_only=True,actual_Source_fit_to_native_default_vertex=float(errors[worst]),worst_point=metadata[worst],source_body_floor_delta=sf,native_body_floor_delta=nf,source_absolute_body_floor=source_floor,native_absolute_body_floor=native_floor,worst_source_floor_point=metadata[int(fitted[:,1].argmin())],worst_native_floor_point=metadata[int(native_points[:,1].argmin())],whole_boots=feet,immutable_basis_error=immutable,fixed_source_location_error_m=fixed,projected_fixed_source_locations=projection,native_tick0_local_TRS=values,fitted_source_basis={b.name:[list(r)for r in b.matrix_basis]for b in rig.pose.bones},native_File=file,flags=flags,commands=events,callbacks=list(row[1:]),source_endpoint_acceptance_claimed=False)
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=original_basis[b.name]
        rig.animation_data.action=original_action
        if original_action is not None:rig.animation_data.action_slot=original_slot
        scene.frame_set(original_frame[0],subframe=original_frame[1]);bpy.context.view_layer.update()
        if digest(assets())!=asset_sha or {x.name:digest(action_record(x))for x in bpy.data.actions}!=actions or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only inspection changed persistent source/Actions/props/colors/canonical35')
        result.update(measurement_completed=True,source_inventory_passed=True,source_sha256=SOURCE,inventory_sha256=INVENTORY,helper_sha256=sha(__file__),all35_RAW=baseline,all_source_assets_sha256=asset_sha,actual_source_Action_count=len(actions),all_actual_Actions=actions,actor12_native_reexports=clips,source_Idle_samples=idle_samples,source_scene_properties={k:plain(scene[k])for k in scene.keys()},actual_mesh_material_bindings=[dict(name=o['name'],materials=o['materials'],faces=len(o['faces']))for o in before['meshes']],all_armature_rigs=before['armatures'],actual_default_actor_native_faces=len(model.tris),all_actual_actor_source_native_faces_exact=True,default_Size_once=size,inherited_CrouchWait0_measurement=crouch,all_persistent_source_assets_Actions_and35_RAW_unchanged=True,boundaries=['Current refined original actor and original/sourced props remain preserved; no new hurley or motion authored','All actual saved Actions measured including source horse/prop Actions;12 native bindings separately reexported','Inherited crouch compatibility is measured and may fail; no failed fitted pose becomes an author seed','No runtime, full quarter source/native, damage/reflector, visual, heap/boot or gameplay acceptance']);save();print(json.dumps(dict(measurement_completed=True,actual_source_Actions=len(actions),old_native=12,CrouchWait0_compatible=compatible,CrouchWait0_vertex=float(errors[worst]))))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
if __name__=='__main__':main()
