"""Uninstalled curled-hill entrance study on the exact saved Skellington rig.

Only fresh ignored outputs are written. The hill is an original authored prop,
not a film asset. Blender author/render runs require the existing heavy lease.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
PACKAGE=ROOT/'extra_characters/Skellington'
ARTIFACTS=ROOT/'artifacts/skellington/curled-hill-study-20261126'
SOURCE=PACKAGE/'skellington.blend'
DURATION=60
ARRIVAL=46
HIDE=54
PROP_CLEAR_MODE=0xD9FDFFFF  # historical v2: lighting only; refinement clears culling too
CONTROL=((0,0),(.20,.03),(.40,.10),(.60,.22),(.80,.38),(1,.60),(1.12,.85),
         (1.10,1.07),(.95,1.25),(.70,1.33),(.47,1.24),(.37,1.05),(.43,.89),
         (.60,.84),(.72,.92),(.70,1.05),(.60,1.10))
LENGTHS=[math.dist(a,b) for a,b in zip(CONTROL,CONTROL[1:])]
ANGLES=[math.atan2(b[1]-a[1],b[0]-a[0]) for a,b in zip(CONTROL,CONTROL[1:])]
# Keep the curl's continuous angle, rather than unwinding through a false jump.
for i in range(1,len(ANGLES)):
    while ANGLES[i]<ANGLES[i-1]-math.pi:ANGLES[i]+=math.tau
    while ANGLES[i]>ANGLES[i-1]+math.pi:ANGLES[i]-=math.tau


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def smooth(value):
    value=max(0,min(1,value));return value*value*(3-2*value)


def protected():
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(PACKAGE.rglob('*'))
            if p.is_file() and p.name!='ENTRANCE_STUDY.md' and p.suffix not in ('.blend1','.blend2')}


def verify(manifest):
    if protected()!=manifest['protected_source_hashes']:raise ValueError('Canonical Skellington source/export changed')


def curve(frame):
    unroll=smooth(frame/30);points=[(0.,0.)]
    for length,angle in zip(LENGTHS,ANGLES):
        angle*=1-unroll;y,z=points[-1];points.append((y+length*math.cos(angle),z+length*math.sin(angle)))
    # Lift the unfurled top by up to two native units, avoiding a coplanar
    # surface over the stage while meeting spawn at the exact anchor edge.
    return [(y,z+unroll*.006*math.sin(math.pi*i/(len(points)-1))) for i,(y,z) in enumerate(points)]


def at_arc(frame,distance):
    points=curve(frame)
    if distance<0:return distance,0.,0.
    for i,length in enumerate(LENGTHS):
        if distance<=length:
            t=distance/length;a,b=points[i:i+2]
            return a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,math.atan2(b[1]-a[1],b[0]-a[0])
        distance-=length
    return *points[-1],0.


def body_arc(frame):return sum(LENGTHS[:6])*(1-smooth(frame/ARRIVAL))


def hill_vertices(frame):
    retraction=1-smooth((frame-48)/6);points=curve(frame);out=[]
    for i,(y,z) in enumerate(points):
        ratio=i/(len(points)-1);width=.60*(1-ratio)+.08*ratio;thickness=.15*(1-ratio)+.025*ratio
        # The top meets the native anchored spawn exactly. Ground is not an
        # engine collision surface and no ECB/TopN is moved by this prop.
        out.extend((x*retraction,y*retraction,h*retraction) for x,h in
                   ((-width/2,z),(width/2,z),(width/2,z-thickness),(-width/2,z-thickness)))
    return out


def hill_faces():
    faces=[]
    for i in range(len(CONTROL)-1):
        for side in range(4):
            a=i*4+side;b=i*4+(side+1)%4;c=b+4;d=a+4;color=0 if side==0 else 1 if side==2 else 2
            faces.extend(((a,b,c,color),(a,c,d,color)))
    faces.extend(((0,2,1,1),(0,3,2,1)));end=(len(CONTROL)-1)*4
    faces.extend(((end,end+1,end+2,1),(end,end+2,end+3,1)))
    return faces


def runtime_xyz(v):return round(v[0]*1000/3),round(v[2]*1000/3),round(-v[1]*1000/3)


def native_prop(folder, *, vertices=None, faces=None, colors=None,clear_mode=None):
    """Actual F3DEX2/Vtx + per-tick coordinates; no fighter resource is bound."""
    colors=colors or ((63,54,72,255),(26,22,31,255),(43,34,49,255));get_vertices=vertices or hill_vertices;source_faces=faces if faces is not None else hill_faces()
    batches=[];cache={};triangles=[]
    for a,b,c,color in source_faces:
        keys=[(i,color) for i in (a,b,c)]
        if len(set(keys)-cache.keys())+len(cache)>30:
            batches.append((list(cache),triangles));cache={};triangles=[]
        for key in keys:
            if key not in cache:cache[key]=len(cache)
        triangles.append(tuple(cache[k] for k in keys))
    batches.append((list(cache),triangles));data=bytearray(64);vertex_keys=[];batch_addresses=[]
    points=get_vertices(0)
    for keys,triangles in batches:
        batch_addresses.append(len(data))
        for vertex,color in keys:
            xyz=runtime_xyz(points[vertex]);data.extend(struct.pack('>hhhHhhBBBB',*xyz,0,0,0,*colors[color]));vertex_keys.append(vertex)
    vertex_bytes=len(data)-64;display=len(data);fields={8:display}
    def command(a,b=0):data.extend(struct.pack('>II',a,b))
    command(0xE7000000);command(0xD7000000);command(PROP_CLEAR_MODE if clear_mode is None else clear_mode,5);command(0xFCFFFFFF,0xFFFE793C)
    for (keys,triangles),address in zip(batches,batch_addresses):
        count=len(keys);fields[len(data)+4]=address;command(0x01000000|count<<12|count<<1,address//4)
        for a,b,c in triangles:command(0x05000000|a*2<<16|b*2<<8|c*2)
    command(0xD9FFFFFF,0x20000);command(0xDF000000)
    display_bytes=len(data)-display;motion=len(data);fields[12]=motion
    maximum_error=0.
    for frame in range(DURATION+1):
        points=get_vertices(frame)
        for vertex in vertex_keys:
            xyz=runtime_xyz(points[vertex]);source=(points[vertex][0]*1000/3,points[vertex][2]*1000/3,-points[vertex][1]*1000/3)
            maximum_error=max(maximum_error,max(abs(a-b) for a,b in zip(xyz,source)))
            if any(not -32768<=v<=32767 for v in xyz):raise ValueError('Prop exceeds native signed16 coordinates')
            data.extend(struct.pack('>hhh',*xyz))
    data.extend(bytes(-len(data)%4));struct.pack_into('>2I',data,0,0x48494C4C,1)
    struct.pack_into('>6I',data,16,DURATION,DURATION+1,len(vertex_keys),len(vertex_keys)*6,HIDE,len(data))
    ordered=sorted(fields)
    for i,field in enumerate(ordered):
        next_field=ordered[i+1] if i+1<len(ordered) else 0x3fffc
        struct.pack_into('>I',data,field,(next_field//4)<<16|fields[field]//4)
    if len(data)>=0x3fffc:raise ValueError('Hill resource exceeds strict native relocation range')
    seen=[];field=ordered[0]
    while field!=0x3fffc:
        if field in seen:raise ValueError('Prop relocation loop')
        seen.append(field);word=struct.unpack_from('>I',data,field)[0]
        if (word&65535)*4!=fields[field]:raise ValueError('Prop relocation target differs')
        field=(word>>16)*4
    if set(seen)!=set(fields):raise ValueError('Missing prop relocation')
    path=folder/'hill-native-feasibility.bin';path.write_bytes(data)
    report=dict(schema='skellington-hill-native-probe-v1',bytes=len(data),sha256=sha(path),triangle_count=len(source_faces),
        editable_vertices=68,packed_cache_vertices=len(vertex_keys),vertex_buffer_bytes=vertex_bytes,display_bytes=display_bytes,
        motion_table_bytes=(DURATION+1)*len(vertex_keys)*6,frames=DURATION+1,table_head=ordered[0],resource_head=0x3fffc,
        relocations=fields,maximum_coordinate_error_native=maximum_error,
        private_buffers_per_actor_bytes=vertex_bytes+display_bytes,
        cpu_position_halfword_writes_per_visible_frame=len(vertex_keys)*3,first_hidden_frame=HIDE,
        installed=False,custom_display_vertex_update_required=True,shared_body_exporter_accepts_prop=False)
    (folder/'hill-native-feasibility.json').write_text(json.dumps(report,indent=2)+'\n');return report


def prepare(a):
    folder=a.output_dir.resolve()
    if folder.exists() or not folder.is_relative_to(ARTIFACTS.resolve()):raise ValueError('Use fresh ignored study directory')
    folder.mkdir(parents=True);report=native_prop(folder)
    manifest=dict(schema='skellington-curled-hill-study-v1',source=str(SOURCE),source_sha256=sha(SOURCE),protected_source_hashes=protected(),
        duration_ticks=DURATION,arrival_tick=ARRIVAL,first_hidden_prop_tick=HIDE,
        existing_entry_duration=60,body_action='SKELLINGTON_STUDY_CURLED_ENTRY_60',hill_action='STUDY_HILL_UNFURL_60',
        original_prop_not_film_asset=True,canonical_installed=False,physics_collision_unchanged=True,native_prop=report)
    (folder/'study.json').write_text(json.dumps(manifest,indent=2)+'\n');verify(manifest)
    print(json.dumps(dict(output=str(folder),native_prop_bytes=report['bytes'],source_unchanged=True,duration=DURATION)))


def author(a, *, support_solver=None,walk_frame=None):
    import bpy
    from mathutils import Matrix,Vector
    from scripts.skellington.import_animation_return import action_fingerprint,asset_fingerprints
    from scripts.skellington.create_scare_head import fingerprint_materials
    from scripts.skellington.create_actions import Choreography,apply_pose,blend_pose,copy_pose
    from scripts.skellington_humanoid.profile import load_profile
    from scripts.skellington_humanoid.export_animation import export_action,_curves
    folder=a.output_dir.resolve();manifest=json.loads((folder/'study.json').read_text());verify(manifest)
    output=folder/'skellington-curled-hill-study.blend'
    if output.exists():raise ValueError('Preserve previous candidate')
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile()
    before={v.name:action_fingerprint(v) for v in bpy.data.actions};assets=asset_fingerprints();materials=fingerprint_materials()
    def sample_pose(slot,frame):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        selected=bpy.data.actions['SKELLINGTON_'+slot];rig.animation_data.action=selected;rig.animation_data.action_slot=selected.slots[0]
        whole=math.floor(frame);scene.frame_set(whole,subframe=frame-whole);bpy.context.view_layer.update();return copy_pose(rig)
    body=Choreography(rig);idle=sample_pose('IDLE',0);final=sample_pose('ENTRY',60)
    foot_clouds={side:[] for side in 'LR'}
    for obj in scene.objects:
        if obj.type!='MESH' or obj.get('skellington_role'):continue
        groups={g.index:g.name for g in obj.vertex_groups}
        for vertex in obj.data.vertices:
            for group in vertex.groups:
                name=groups[group.group]
                if group.weight>.99 and name in ('foot.L','foot.R'):
                    foot_clouds[name[-1]].append(rig.data.bones[name].matrix_local.inverted()@obj.matrix_world@vertex.co)
    if any(not points for points in foot_clouds.values()):raise ValueError('No actual source boot vertices')
    action=bpy.data.actions.new(manifest['body_action']);action.use_fake_user=True;action['study_only']=True;action['native_topn_unchanged']=True
    for name,frame in manifest.get('study_markers',(('WALK_ON_HILL',0),('UNFURLED',30),('ARRIVE_NATIVE_SPAWN',ARRIVAL),('PROP_CLEANUP',HIDE))):
        action.pose_markers.new(name).frame=frame
    samples=[];previous={};savedposes=[]
    for frame in range(DURATION+1):
        walk=sample_pose('WALK',walk_frame(frame) if walk_frame else (frame*44/ARRIVAL)%44)
        initial=blend_pose(idle,walk,smooth(frame/6));entry=sample_pose('ENTRY',frame)
        pose=blend_pose(initial,entry,smooth((frame-42)/12));rig.animation_data.action=None;apply_pose(rig,pose)
        # Original pelvis/body movement is retained inside the new copied pose;
        # only this permitted body translation receives the scenic path.
        y,z,slope=at_arc(frame,body_arc(frame));root=rig.pose.bones['pelvis'];root.matrix=Matrix.Translation((0,y,z))@root.matrix;bpy.context.view_layer.update()
        feet={}
        for side in (() if support_solver else 'LR'):
            foot=rig.pose.bones['foot.'+side];oldhead=foot.head.copy();world=[foot.matrix@v for v in foot_clouds[side]]
            lift=max(0,min(v.z for v in world)-z);distance=body_arc(frame)+oldhead.y-y
            fy,fz,angle=at_arc(frame,distance);normal=Vector((0,-math.sin(angle),math.cos(angle)))
            orientation=Matrix.Rotation(angle,4,'X').to_quaternion()@body.foot_rot[side]
            rotated=[orientation@v for v in foot_clouds[side]];support=-min(v.dot(normal) for v in rotated)
            target=Vector((oldhead.x,fy,fz))+normal*(support+lift)
            # Keep the original endpoint exact; no support correction is baked
            # after the final native-spawn join.
            if frame<54:
                body.leg(side,target);foot.matrix=Matrix.LocRotScale(foot.head,orientation,(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
            bpy.context.view_layer.update();actual=[foot.matrix@v for v in foot_clouds[side]]
            feet[side]=dict(head=tuple(foot.head),sole_z=min(v.z for v in actual),surface_z=fz,source_swing_lift=lift,
                tangent_plane_minimum=min((v-Vector((0,fy,fz))).dot(normal) for v in actual),target_error=(foot.head-target).length)
        if support_solver is not None:
            feet=support_solver(rig,body,frame,foot_clouds,y,z)
        if frame==DURATION:apply_pose(rig,final)
        bpy.context.view_layer.update();savedposes.append(copy_pose(rig));samples.append(dict(frame=frame,body_arc=body_arc(frame),path=(y,z),feet=feet))
    for frame,pose in enumerate(savedposes):
        rig.animation_data.action=None;scene.frame_set(frame);apply_pose(rig,pose);rig.animation_data.action=action
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
            angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
            bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=frame,group=bone.name)
    for c in _curves(action):
        for k in c.keyframe_points:k.interpolation='LINEAR'
    binary,export=export_action(profile,rig,action,loop=False);(folder/'ENTRY_STUDY.bin').write_bytes(binary)
    if asset_fingerprints()!=assets or fingerprint_materials()!=materials or any(action_fingerprint(bpy.data.actions[n])!=v for n,v in before.items()):
        raise ValueError('Study changed an original asset or Action')
    collection=bpy.data.collections.new('Curled Hill Study ONLY');scene.collection.children.link(collection)
    mesh=bpy.data.meshes.new('OriginalCurledHillMesh');mesh.from_pydata(hill_vertices(0),[],[v[:3] for v in hill_faces()]);mesh.update()
    hill=bpy.data.objects.new('OriginalCurledHillStudy',mesh);collection.objects.link(hill);hill['study_original_prop']=True
    for name,color in (('Hill top',(.247,.212,.282,1)),('Hill underside',(.102,.086,.122,1)),('Hill edge',(.169,.133,.192,1))):
        material=bpy.data.materials.new('STUDY '+name);material.use_nodes=True;material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=color;mesh.materials.append(material)
    for p,face in zip(mesh.polygons,hill_faces()):p.material_index=face[3]
    hill.shape_key_add(name='Basis')
    for frame in range(DURATION+1):
        key=hill.shape_key_add(name=f'Unfurl_{frame:02}')
        for v,xyz in zip(key.data,hill_vertices(frame)):v.co=xyz
        for tick,value in ((max(0,frame-1),0),(frame,1),(min(DURATION,frame+1),0)):
            if tick==frame and value==0:continue
            key.value=value;key.keyframe_insert('value',frame=tick)
    shape_action=hill.data.shape_keys.animation_data.action;shape_action.name=manifest['hill_action'];shape_action.use_fake_user=True
    for c in _curves(shape_action):
        for k in c.keyframe_points:k.interpolation='LINEAR'
    for frame,hidden in ((0,False),(HIDE,True),(DURATION,True)):
        hill.hide_render=hidden;hill.keyframe_insert('hide_render',frame=frame)
        hill.hide_viewport=hidden;hill.keyframe_insert('hide_viewport',frame=frame)
    for c in _curves(hill.animation_data.action):
        for k in c.keyframe_points:k.interpolation='CONSTANT'
    native=(folder/'hill-native-feasibility.bin').read_bytes();native_report=manifest['native_prop']
    lookup={runtime_xyz(v):i for i,v in enumerate(hill_vertices(0))}
    if len(lookup)!=68:raise ValueError('Initial hill vertices become ambiguous after packing')
    mapping=[lookup[struct.unpack_from('>hhh',native,address)] for address in range(64,64+native_report['vertex_buffer_bytes'],16)]
    motion=(struct.unpack_from('>I',native,12)[0]&65535)*4;prop_error=0.
    for frame in range(DURATION+1):
        scene.frame_set(frame);hill.hide_viewport=False;bpy.context.view_layer.update();evaluated=hill.evaluated_get(bpy.context.evaluated_depsgraph_get())
        evaluated_mesh=evaluated.to_mesh();cloud=[evaluated.matrix_world@v.co for v in evaluated_mesh.vertices]
        for i,source_index in enumerate(mapping):
            xyz=struct.unpack_from('>hhh',native,motion+(frame*len(mapping)+i)*6);point=cloud[source_index]
            source=(point.x*1000/3,point.z*1000/3,-point.y*1000/3)
            prop_error=max(prop_error,max(abs(a-b) for a,b in zip(xyz,source)))
        evaluated.to_mesh_clear()
    if prop_error>.5002:raise ValueError('Editable prop differs from actual native coordinate table')
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_start=0;scene.frame_end=DURATION;scene.render.fps=60;scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(output));verify(manifest)
    result=dict(candidate=str(output),candidate_sha256=sha(output),original_source_sha256=sha(SOURCE),original_action_fingerprints=before,
        original_action_count=len(before),original_assets=assets,original_materials=materials,original_assets_actions_preserved=True,
        exported_body=export,foot_support_samples=samples,all_original_rig_ids_hierarchy_rest_profile_preserved=True,
        maximum_editable_prop_native_vertex_error=prop_error,
        no_native_binding_or_physics_change=True,installed=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('original_action_fingerprints','original_assets','original_materials','foot_support_samples')}))


def audit_saved_study(folder,manifest,report,rig,hill):
    """Read-only reload proof; original author jobs can precede this helper."""
    import bpy
    from scripts.skellington.import_animation_return import action_fingerprint,asset_fingerprints
    from scripts.skellington.create_scare_head import fingerprint_materials
    from scripts.skellington_humanoid.profile import load_profile
    from scripts.skellington_humanoid.export_animation import export_action
    for name,fingerprint in report['original_action_fingerprints'].items():
        if action_fingerprint(bpy.data.actions[name])!=fingerprint:raise ValueError('Saved original Action changed: '+name)
    assets=json.loads(json.dumps(asset_fingerprints()));before=report['original_assets'];materials=fingerprint_materials()
    for name,fingerprint in before['meshes'].items():
        if assets['meshes'][name]!=fingerprint:raise ValueError('Saved original mesh changed: '+name)
    for field in ('bones','rig_transform','packed_images'):
        if assets[field]!=before[field]:raise ValueError('Saved original asset changed: '+field)
    collections=dict(assets['collections'])
    if any(collections[name]!=members for name,members in before['collections']):raise ValueError('Saved source collection changed')
    if any(materials[name]!=fingerprint for name,fingerprint in report['original_materials'].items()):raise ValueError('Saved original material changed')
    native=(folder/'hill-native-feasibility.bin').read_bytes();native_report=manifest['native_prop']
    lookup={runtime_xyz(v):i for i,v in enumerate(hill_vertices(0))}
    mapping=[lookup[struct.unpack_from('>hhh',native,address)] for address in range(64,64+native_report['vertex_buffer_bytes'],16)]
    motion=(struct.unpack_from('>I',native,12)[0]&65535)*4;prop_error=0.
    for frame in range(DURATION+1):
        bpy.context.scene.frame_set(frame);hill.hide_viewport=False;bpy.context.view_layer.update()
        evaluated=hill.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh();cloud=[evaluated.matrix_world@v.co for v in mesh.vertices]
        for i,source_index in enumerate(mapping):
            xyz=struct.unpack_from('>hhh',native,motion+(frame*len(mapping)+i)*6);point=cloud[source_index]
            source=(point.x*1000/3,point.z*1000/3,-point.y*1000/3)
            prop_error=max(prop_error,max(abs(a-b) for a,b in zip(xyz,source)))
        evaluated.to_mesh_clear()
    if prop_error>.5002:raise ValueError('Saved editable prop differs from actual packed coordinate table')
    binary,export=export_action(load_profile(),rig,bpy.data.actions[manifest['body_action']],loop=False)
    if binary!=(folder/'ENTRY_STUDY.bin').read_bytes():raise ValueError('Saved body Action differs from packed study')
    result=dict(original_actions_unchanged=len(report['original_action_fingerprints']),original_assets_materials_unchanged=True,
        actual_saved_body_native_bytes_exact=True,maximum_saved_prop_coordinate_error_native=prop_error,
        frames=DURATION+1,actual_packed_vertex_samples=(DURATION+1)*len(mapping),installed=False)
    (folder/'saved-source-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result


def render(a, *, packed_prepare=None):
    import bpy
    from mathutils import Vector
    from scripts.skellington.render_preview import split_preview_heads,prepare_materials
    folder=a.output_dir.resolve();manifest=json.loads((folder/'study.json').read_text());report=json.loads((folder/'authoring.json').read_text());verify(manifest)
    candidate=Path(report['candidate'])
    if sha(candidate)!=report['candidate_sha256']:raise ValueError('Candidate differs')
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];hill=bpy.data.objects['OriginalCurledHillStudy']
    audit_saved_study(folder,manifest,report,rig,hill)
    packed_pose=packed_prepare(rig,folder,manifest) if packed_prepare else None
    split_preview_heads();prepare_materials()
    for o in scene.objects:
        if o.get('skellington_role'):o.hide_render=True
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=1;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=480;scene.render.resolution_y=420;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.055,.07,.10,1)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    camera=bpy.data.objects.new('StudyCamera',bpy.data.cameras.new('StudyCamera'));scene.collection.objects.link(camera);camera.data.type='ORTHO';scene.camera=camera
    # A temporary floor makes planted boots/arrival visible. It is not saved,
    # is not a proposed stage mesh, and never participates in engine collision.
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.006));floor=bpy.context.object;floor.name='Preview floor ONLY'
    material=bpy.data.materials.new('Preview floor ONLY');material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear()
    em=nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(.055,.065,.08,1);material.node_tree.links.new(em.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs['Surface']);floor.data.materials.append(material)
    guide_mesh=bpy.data.meshes.new('Spawn guide ONLY');guide_mesh.from_pydata(
        [(-.24,-.008,.002),(.24,-.008,.002),(.24,.008,.002),(-.24,.008,.002),
         (-.008,-.24,.002),(.008,-.24,.002),(.008,.24,.002),(-.008,.24,.002)],[],[(0,1,2,3),(4,5,6,7)])
    guide=bpy.data.objects.new('Native spawn cross PREVIEW ONLY',guide_mesh);scene.collection.objects.link(guide)
    guide_material=material.copy();guide_material.name='Spawn guide ONLY';guide_material.node_tree.nodes.get('Emission').inputs['Color'].default_value=(.34,.24,.10,1)
    guide_mesh.materials.append(guide_material);guide.hide_render=True
    prop_collection=hill.users_collection[0]
    output=folder/getattr(a,'review_name','review');output.mkdir(exist_ok=True);records=[]
    def corners():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in scene.objects:
            if obj.type!='MESH' or obj is floor or obj.hide_render:continue
            evaluated=obj.evaluated_get(graph);points.extend(evaluated.matrix_world@Vector(v) for v in evaluated.bound_box)
        return points
    def framing(points,view):
        direction=Vector((6,-.2,1.5) if view=='side' else (3,-5.5,2.1) if view=='three-quarter' else (0,-6,1.5)).normalized()
        right=direction.cross(Vector((0,0,1))).normalized();up=right.cross(direction).normalized()
        lowh,highh=min(p.dot(right) for p in points),max(p.dot(right) for p in points)
        lowv,highv=min(p.dot(up) for p in points),max(p.dot(up) for p in points)
        target=right*((lowh+highh)/2)+up*((lowv+highv)/2)+direction*(sum(p.dot(direction) for p in points)/len(points))
        return direction,target,max(highh-lowh,(highv-lowv)*480/420)*1.12
    def save(label,frame,view,frame_spec):
        scene.frame_set(frame);hill.hide_render=label=='source' or frame>=HIDE
        if label!='source' and packed_pose:packed_pose.set(frame)
        # Collection visibility is not animated, so Blender cannot override
        # source-only isolation when it evaluates the object's visibility Action.
        prop_collection.hide_render=label=='source';guide.hide_render=label=='source'
        direction,target,scale=frame_spec
        camera.location=target+direction*8;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        projected=[world_to_camera_view(scene,camera,p) for p in corners()]
        margin=min(min(p.x*480,(1-p.x)*480,p.y*420,(1-p.y)*420) for p in projected)
        if margin<2:raise ValueError(f'Actual study framing clips geometry at {label}/{view}/{frame}: {margin}px')
        path=output/f'{label}-{view}-{frame:03}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        records.append(dict(clip=label,frame=frame,view=view,path=str(path),sha256=sha(path),minimum_framing_margin_px=margin))
    # Source baselines are already reviewed separately. A reconstructed packed
    # rig must not silently label its last study pose as the original Idle.
    if not packed_pose:
        rig.animation_data.action=bpy.data.actions['SKELLINGTON_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
        scene.frame_set(0);hill.hide_render=True;source_points=corners()
        for view in ('front','side'):
            save('source',0,view,framing(source_points,view))
    rig.animation_data.action=bpy.data.actions[manifest['body_action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
    guide.hide_render=False
    points=[]
    for frame in range(0,DURATION+1,2):
        scene.frame_set(frame)
        if packed_pose:packed_pose.set(frame)
        hill.hide_render=frame>=HIDE;points.extend(corners())
    for view in ('front','side','three-quarter'):
        frames=getattr(a,'contact_frames',(0,30,60)) if a.contacts_only or (view=='front' and not getattr(a,'full_front',False)) else range(0,DURATION+1,a.step)
        for frame in frames:
            save('hill-study',frame,view,framing(points,view))
    verify(manifest)
    if sha(candidate)!=report['candidate_sha256']:raise ValueError('Render saved over source')
    (output/'preview.json').write_text(json.dumps(dict(records=records,candidate_sha256=sha(candidate),source_unchanged=True,
        fixed_camera_across_timeline=True,source_fps=60,step=a.step,contacts_only=a.contacts_only,
        shading='source-palette approximation, not game/film footage',temporary_floor_not_engine_collision=True,
        spawn_cross_preview_guide_only=True,mode='decoded native body and prop' if packed_pose else 'saved source',
        native_pose_proof=packed_pose.report() if packed_pose else None),indent=2)+'\n')


def assemble(a):
    from PIL import Image,ImageDraw,ImageFont
    folder=a.output_dir.resolve();preview=json.loads((folder/getattr(a,'review_name','review')/'preview.json').read_text())
    if preview['contacts_only']:raise ValueError('Full motion required')
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18);results={}
    for view in getattr(a,'gif_views',('side','three-quarter')):
        rows=[r for r in preview['records'] if r['clip']=='hill-study' and r['view']==view];frames=[]
        for row in rows:
            if row.get('sha256') and sha(row['path'])!=row['sha256']:raise ValueError('Preview image changed after native/source review')
            source=Image.open(row['path']).convert('RGB');image=Image.new('RGB',(480,515),(17,23,36));image.paste(source,(0,32));draw=ImageDraw.Draw(image)
            draw.text((10,6),getattr(a,'caption','Skellington | curled-hill entrance study'),font=font,fill='white')
            small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
            draw.text((10,457),'UNINSTALLED | original prop | spawn cross = guide',font=small,fill=(180,198,220))
            footer='Decoded native body+prop | NOT game footage' if preview.get('native_pose_proof') else 'Preview floor/anchor guides | NOT game footage'
            draw.text((10,485),footer,font=small,fill=(180,198,220));frames.append(image)
        palette=Image.new('RGB',(480*6,515))
        for i in range(6):palette.paste(frames[round(i*(len(frames)-1)/5)],(i*480,0))
        palette=palette.quantize(colors=224);frames=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
        times=[round(r['frame']*100/60)*10 for r in rows];durations=[b-a for a,b in zip(times,times[1:])]+[600]
        suffix=getattr(a,'gif_suffix','')
        path=folder/f'curled-hill-{view}{suffix}.gif';frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)
        sheet=Image.new('RGB',(480*4,515*2),(17,23,36))
        for i in range(8):sheet.paste(frames[round(i*(len(frames)-1)/7)].convert('RGB'),(i%4*480,i//4*515))
        sheet.save(path.with_suffix('.sheet.png'));results[view]=dict(path=str(path),sha256=sha(path),frames=len(frames),source_fps=60,rest_pause_ms=600,
            mode=preview.get('mode','saved source'),manifest_sha256=sha(folder/getattr(a,'review_name','review')/'preview.json'),
            source_images=[dict(path=r['path'],sha256=sha(r['path']),native_tick=r['frame'],duration_ms=d) for r,d in zip(rows,durations)])
    (folder/('gifs'+getattr(a,'gif_suffix','')+'.json')).write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('prepare','author','render','assemble'));p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--contacts-only',action='store_true');p.add_argument('--step',type=int,default=2)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if a.mode in ('author','render') and os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy_resource.py lease')
    globals()[a.mode](a)
