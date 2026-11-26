"""Reversible, uninstalled single/alternating Gengar punch motion proposals.

Prepare packed poses with Python; author/render a fresh copy with Blender under
the shared heavy lease. No canonical scene, bank, binding or move is written.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.gengar_runtime_layout import (PACKAGE,CHARACTER,BIND_LOCAL,PARENTS,SUPPORTED_ROTATION_RANGES,DESCRIPTOR_OFFSET,
    EXPECTED_CUT_CENTROIDS)
from scripts.gengar_figatree_runtime import simulate,serialize_tracks,descriptor_pose
from scripts.gengar_transform_contract import pack_rotation,pack_translation,pack_scale,matrix4,multiply4

ARM_JOINTS=(3,4,5,11,12,13)
BASELINES=('JAB_1','FTILT')
KEYS={
    'SINGLE_RIGHT':dict(duration=24,contacts=[8],candidate_slots=['Jab1 with revised timing','Forward tilt with shorter recovery'],
        keys=[(0,(0,0,-1),(8,-8,6),(-10,11,-5),24),
              (4,(-4,12,-3),(14,18,23),(-12,27,-16),23),
              (8,(0,-40,2),(55,-35,-15),(-12,28,-17),27),
              (12,(2,-27,1),(43,-24,-9),(-13,22,-12),29),
              (18,(-3,-5,-2),(17,-18,14),(-11,16,-7),26),
              (24,(0,0,-1),(8,-8,6),(-10,11,-5),24)]),
    'ALTERNATING_RL':dict(duration=36,contacts=[10,22],candidate_slots=['Two-beat forward tilt','Jab follow-up with two visual beats'],
        keys=[(0,(0,0,-1),(8,-8,6),(-10,11,-5),24),
              (6,(-4,12,-3),(14,18,23),(-12,28,-18),23),
              (10,(0,-40,2),(55,-35,-15),(-13,30,-18),27),
              (14,(2,-23,1),(33,-18,-4),(-15,28,-18),29),
              (18,(-4,-12,3),(14,-25,16),(-17,30,-24),24),
              (22,(0,40,-2),(12,-28,17),(-55,-20,-15),28),
              (26,(2,27,-1),(11,-22,12),(-43,-10,-9),29),
              (31,(-2,6,1),(9,-13,8),(-19,19,-14),26),
              (36,(0,0,-1),(8,-8,6),(-10,11,-5),24)])}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protected_files():
    names=('main.bin','character.bin','presentation.bin','main.asm','config.yaml','model-abi-v1.json',
           'ghost-pose-book.json','animation-actions.json','main_reqlist.txt','character_reqlist.txt','presentation_reqlist.txt')
    metadata=json.loads((PACKAGE/'animation-actions.json').read_text())
    files=[PACKAGE/name for name in (*names,metadata['source_scene'],metadata['derivative_scene'])]
    files.extend(p for folder in ('animations','moveset','assets/runtime_textures') for p in (PACKAGE/folder).rglob('*') if p.is_file())
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(set(files))}


def verify_source(manifest):
    actual=protected_files()
    if actual!=manifest['protected_source_hashes']:raise ValueError('Canonical Gengar source/export changed during proposal work')


def audit(a):
    from scripts.gengar_model_geometry import local_matrix,inverse_affine,quantized_xyz
    folder=a.output_dir.resolve();manifest=json.loads((folder/'proposals.json').read_text());verify_source(manifest)
    bind=[]
    for joint,local in enumerate(BIND_LOCAL):
        matrix=local_matrix(local);bind.append(matrix if PARENTS[joint] is None else multiply4(bind[PARENTS[joint]],matrix))
    pairs={}
    for pair,center in EXPECTED_CUT_CENTROIDS.items():
        if not set(pair)<={1,*ARM_JOINTS}:continue
        pairs[pair]={j:quantized_xyz((j,*center,0,0,1,0,0),inverse_affine(bind[j])) for j in pair}
        for j in pair:
            if pairs[pair][j] not in native_cloud(j):raise ValueError('Measured cap center is not in actual native geometry')
    results={}
    for name,entry in {**manifest['comparisons'],**manifest['clips']}.items():
        data=(folder/'animations'/f'{name}.bin').read_bytes() if name in manifest['clips'] else (PACKAGE/'animations'/f'{name}.bin').read_bytes()
        maxima={f'{x}-{y}':0 for x,y in pairs}
        for frame in range(entry['duration']+1):
            pose=simulate(data,CHARACTER.read_bytes(),frame,entry['flags'])
            for pair,centers in pairs.items():
                x,y=pair;p=point(pose['world'][x],centers[x]);q=point(pose['world'][y],centers[y]);distance=math.dist(p,q)
                maxima[f'{x}-{y}']=max(maxima[f'{x}-{y}'],distance)
        if max(maxima.values())>2:raise ValueError('A proposal pulls original packed arm-cap centers apart beyond packing tolerance')
        results[name]=dict(maximum_cap_center_distance_native=maxima,qualified_rotation_ranges=True,
            local_limb_translations_and_arm_scales_constant=entry['metrics']['limb_local_translation_change']==0 and entry['metrics']['visible_arm_scale_error']==0)
    result=dict(schema='gengar-punch-motion-audit-v1',clips=results,
        geometry_source='Actual native cap centers verified in installed wrapper/display vertex streams',
        bound_native=2,cap_center_measure_is_pivot_contact_not_welded_rim_claim=True,source_unchanged=True,installed=False)
    (folder/'motion-audit.json').write_text(json.dumps(result,indent=2)+'\n');verify_source(manifest);print(json.dumps(result))


def target(data,field):return (struct.unpack_from('>I',data,field)[0]&65535)*4


def native_cloud(joint):
    """Read actual native wrapper/display vertices, including both TRI2 halves."""
    data=CHARACTER.read_bytes();wrapper=target(data,DESCRIPTOR_OFFSET+joint*44+4);display=target(data,wrapper+4)
    cache=[];points=set()
    for address in range(display,len(data)-7,8):
        first,second=struct.unpack_from('>II',data,address);op=first>>24
        if op==1:
            count=first>>12&255;start=target(data,address+4);cache=[struct.unpack_from('>hhh',data,start+i*16) for i in range(count)]
        elif op in (5,6):
            points.update(cache[(word>>shift&255)//2] for word in ((first,second) if op==6 else (first,)) for shift in (16,8,0))
        elif op==0xdf:break
    if not points:raise ValueError('Installed native hand display has no visible vertices')
    return sorted(points)


def hand_cloud(joint):return native_cloud(joint)


def interpolate(keys,frame):
    for a,b in zip(keys,keys[1:]):
        if a[0]<=frame<=b[0]:
            t=(frame-a[0])/(b[0]-a[0]);t=t*t*(3-2*t)
            return [tuple(x+(y-x)*t for x,y in zip(a[i],b[i])) if i<4 else a[i]+(b[i]-a[i])*t for i in range(1,5)]
    raise ValueError('Proposal frame outside declared key range')


def proposal_values(definition,frame,baseline):
    values=[list(v) for v in baseline];body,right,left,height=interpolate(definition['keys'],frame)
    for axis,value in enumerate(body):values[1][axis+3]=BIND_LOCAL[1][axis+3]+math.radians(value)
    values[1][1]=baseline[1][1]+height-24
    for ids,angles in (((3,4,5),right),((11,12,13),left)):
        for joint,angle in zip(ids,angles):values[joint][5]=BIND_LOCAL[joint][5]+math.radians(angle)
    # Source-like limb shapes, translations and scales remain fixed. Only the
    # floating torso's small Y bob and qualified rotations are animated.
    return values


def packed(values):return tuple(pack_rotation(v) for v in values[3:6])+tuple(pack_translation(v) for v in values[:3])+tuple(pack_scale(v) for v in values[6:9])


def assert_ranges(name,samples):
    # Keep authoring independent of the bank generator's YAML/venv imports.
    # The actual checked-in ABI remains the source of every qualified bound.
    for joint in (1,*ARM_JOINTS,15,19,20,21,25,26,27):
        for row in samples[joint]:
            for axis,key in enumerate(('x','y','z')):
                angle=math.degrees(row[axis]/512-BIND_LOCAL[joint][axis+3]);low,high=SUPPORTED_ROTATION_RANGES[joint][key]
                if not low-.12<=angle<=high+.12:raise ValueError(f'{name} joint{joint} axis{key} outside qualified range')


def encode_channels(rows,indices):
    """Leave unchanged bind floats unkeyed, preserving exact limb lengths."""
    bits=(0,1,2,4,5,6,7,8,9);flags=sum(1<<bits[i] for i in indices)
    data=bytearray(struct.pack('>H',(10<<11)|(flags<<1)))
    data.extend(struct.pack('>'+'h'*len(indices),*(rows[0][i] for i in indices)))
    if all(row==rows[0] for row in rows):data.extend(struct.pack('>HH',(1<<11)|1,len(rows)-1))
    else:
        for row in rows[1:]:data.extend(struct.pack('>HH'+'h'*len(indices),(2<<11)|(flags<<1)|1,1,*(row[i] for i in indices)))
    data.extend(bytes(2));data.extend(bytes(-len(data)%4));return bytes(data)


def point(matrix,p):return [sum(matrix[i][j]*p[j] for j in range(3))+matrix[i][3] for i in range(3)]


def metrics(data,duration,flags):
    clouds={j:hand_cloud(j) for j in (5,13)};body_cloud=native_cloud(1);records=[];translation_error=scale_error=0;max_rotation_tick=0;previous=None
    for frame in range(duration+1):
        pose=simulate(data,CHARACTER.read_bytes(),frame,flags);hands={}
        body_forward=max(point(pose['world'][1],v)[2] for v in body_cloud)
        for joint,cloud in clouds.items():
            points=[point(pose['world'][joint],v) for v in cloud];center=[sum(p[i] for p in points)/len(points) for i in range(3)]
            hands[str(joint)]=dict(center=center,forward_extent=max(p[2] for p in points),
                forward_center_relative_body=center[2]-pose['world'][1][2][3],
                tip_clearance_past_whole_body=max(p[2] for p in points)-body_forward,
                center_clearance_past_whole_body=center[2]-body_forward)
        if previous:
            max_rotation_tick=max(max_rotation_tick,max(abs(pose['values'][j][k]-previous['values'][j][k]) for j in (1,*ARM_JOINTS) for k in (3,4,5)))
        for joint in range(32):
            if joint==1:continue
            translation_error=max(translation_error,max(abs(pose['values'][joint][i]-previous['values'][joint][i]) if previous else 0 for i in range(3)))
            scale_error=max(scale_error,max(abs(pose['values'][joint][i]-1) for i in range(6,9)) if joint in (1,*ARM_JOINTS) else 0)
        records.append(dict(frame=frame,body_center=[pose['world'][1][i][3] for i in range(3)],body_forward_extent=body_forward,hands=hands));previous=pose
    return dict(records=records,limb_local_translation_change=translation_error,visible_arm_scale_error=scale_error,
        max_animated_rotation_step_degrees=math.degrees(max_rotation_tick))


def prepare(a):
    folder=a.output_dir.resolve()
    if folder.exists() or not folder.is_relative_to((ROOT/'artifacts/gengar-punch-proposals-20261126').resolve()):raise ValueError('Use a fresh ignored proposal directory')
    folder.mkdir(parents=True);(folder/'animations').mkdir()
    metadata=json.loads((PACKAGE/'animation-actions.json').read_text());book=json.loads((PACKAGE/'ghost-pose-book.json').read_text())
    source=PACKAGE/metadata['derivative_scene']
    if sha(source)!=metadata['blender_library_sha256'] or len(book['clips'])!=161:raise ValueError('Use the exact matched installed161-clip editable library')
    protected=protected_files();baseline=simulate((PACKAGE/'animations/HOVER_IDLE.bin').read_bytes(),CHARACTER.read_bytes(),0,1)['values'];clips={}
    for name,definition in KEYS.items():
        samples={j:[] for j in range(32)};unpacked={j:[] for j in range(32)}
        for frame in range(definition['duration']+1):
            for joint,values in enumerate(proposal_values(definition,frame,baseline)):
                samples[joint].append(packed(values));unpacked[joint].append((*values[3:6],*values[:3],*values[6:9]))
        assert_ranges(name,samples)
        descriptors,_=descriptor_pose(CHARACTER.read_bytes());tracks={}
        for joint,rows in samples.items():
            v=descriptors[joint];rest=(*v[3:6],*v[:3],*v[6:9])
            indices=[i for i in range(9) if any(abs(row[i]-rest[i])>1e-10 for row in unpacked[joint])]
            if indices or joint==0:tracks[joint]=encode_channels(rows,indices)
        data=serialize_tracks(tracks,motion_flags=1)
        start=simulate(data,CHARACTER.read_bytes(),0,1);end=simulate(data,CHARACTER.read_bytes(),definition['duration'],1)
        endpoint_error=max(abs(start['values'][j][k]-baseline[j][k]) for j in range(32) for k in range(9))
        join=max(abs(start['world'][j][r][c]-end['world'][j][r][c]) for j in range(32) for r in range(4) for c in range(4))
        if max(endpoint_error,join)>1e-6:raise ValueError('Proposal does not join installed hover pose exactly')
        path=folder/'animations'/f'{name}.bin';path.write_bytes(data)
        motion_metrics=metrics(data,definition['duration'],1);clearance=[]
        for contact,joint in zip(definition['contacts'],(5,13)):
            hand=motion_metrics['records'][contact]['hands'][str(joint)]
            if hand['tip_clearance_past_whole_body']<50 or hand['center_clearance_past_whole_body']<0:
                raise ValueError(f'{name}:{contact} fist does not clear actual native body silhouette')
            clearance.append(dict(frame=contact,joint=joint,tip_native=hand['tip_clearance_past_whole_body'],center_native=hand['center_clearance_past_whole_body']))
        clips[name]=dict(**definition,action='GENGAR_PROPOSED_'+name,flags=1,native_sha256=sha(path),
            metrics=motion_metrics,contact_silhouette_clearance=clearance,hover_endpoint_value_error=endpoint_error,start_end_world_matrix_error=join,
            proposed_only=True,hitbox_or_element_changes_installed=False)
    comparisons={}
    for stem in BASELINES:
        entry=book['clips'][stem];data=(PACKAGE/'animations'/f'{stem}.bin').read_bytes()
        comparisons[stem]=dict(duration=entry['duration'],contacts=entry['attack_events'],flags=entry['flags'],
            sha256=hashlib.sha256(data).hexdigest(),metrics=metrics(data,entry['duration'],entry['flags']),
            source='Exact installed ghost animation, with inherited Mewtwo move command timing')
    from scripts.build_gengar_presentation import write_costume_textures
    write_costume_textures(folder/'textures',0,0)
    manifest=dict(schema='gengar-punch-proposals-v1',source_library=str(source.resolve()),source_library_sha256=sha(source),
        original_source_scene=metadata['source_scene'],source_action_map=metadata['blender_actions'],protected_source_hashes=protected,
        clips=clips,comparisons=comparisons,source_geometry_and_native32_contract_preserved=True,
        physics_bindings_moves_hits_element_unchanged=True,blue_ice_inspiration_is_user_memory_not_acquired_anime_asset=True,
        revision='v3: elbow extension and measured real-body-outline clearance; v2 rejected visually',
        installed=False,live_gameplay_verified=False)
    (folder/'proposals.json').write_text(json.dumps(manifest,indent=2)+'\n');verify_source(manifest)
    print(json.dumps(dict(output=str(folder),proposals=list(clips),installed=False,original_library_actions=161)))


def curves(action):
    if action.is_action_legacy:return list(action.fcurves)
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def action_hash(action):
    fields=[(c.data_path,c.array_index,c.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,
        k.handle_left_type,k.handle_right_type) for k in c.keyframe_points]) for c in curves(action)]
    return hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()


def scene_hash(rig,model):
    body=dict(vertices=[tuple(v.co) for v in model.data.vertices],faces=[(tuple(p.vertices),p.material_index) for p in model.data.polygons],
        groups=[[(g.group,g.weight) for g in v.groups] for v in model.data.vertices],uv=[tuple(v.uv) for v in model.data.uv_layers.active.data],
        rig=[(b.name,b.parent.name if b.parent else None,[tuple(row) for row in b.matrix_local]) for b in rig.data.bones])
    return hashlib.sha256(json.dumps(body,separators=(',',':')).encode()).hexdigest()


def author(a):
    import bpy
    from scripts.preview_gengar_ghost_animations import set_pose
    folder=a.output_dir.resolve();manifest=json.loads((folder/'proposals.json').read_text());verify_source(manifest)
    source=Path(manifest['source_library']);bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    rig=bpy.data.objects['GengarRuntimeRig'];model=bpy.data.objects['GengarArticulated'];old={act.name:action_hash(act) for act in bpy.data.actions};geometry=scene_hash(rig,model)
    if any(name not in old for name in manifest['source_action_map'].values()):raise ValueError('Installed161 editable Actions are incomplete')
    scene=bpy.context.scene
    for name,entry in manifest['clips'].items():
        action=bpy.data.actions.new(entry['action']);action.use_fake_user=True
        action['proposal_only']=True;action['installed']=False;action['native_sha256']=entry['native_sha256'];action['candidate_slots']=' / '.join(entry['candidate_slots'])
        for contact in entry['contacts']:action.pose_markers.new('PROPOSED_CONTACT_'+str(contact)).frame=contact
        data=(folder/'animations'/f'{name}.bin').read_bytes()
        for frame in range(entry['duration']+1):
            rig.animation_data.action=None;scene.frame_set(frame);pose=simulate(data,CHARACTER.read_bytes(),frame,1)
            bones=set_pose(rig,pose['world'],f'{name}:{frame}',pose['local'],pose['values']);rig.animation_data.action=action
            for bone in bones.values():
                for channel in ('location','rotation_quaternion','scale'):bone.keyframe_insert(channel,frame=frame,group=bone.name)
            rig.animation_data.action=None
        for curve in curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
    if geometry!=scene_hash(rig,model) or any(action_hash(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Proposal authoring changed source geometry/rig or an existing Action')
    scene.render.fps=60;scene.frame_start=0;scene.frame_end=36;rig.animation_data.action=bpy.data.actions[manifest['clips']['SINGLE_RIGHT']['action']];scene.frame_set(0)
    output=folder/'gengar-punch-proposals.blend'
    if output.exists():raise ValueError('Preserve earlier candidate; use a fresh proposal directory')
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    verify_source(manifest)
    report=dict(candidate=str(output),candidate_sha256=sha(output),source_sha256=sha(source),all_existing_actions=old,
        existing_action_count=len(old),existing161_library_actions_preserved=True,geometry_rig_sha256=geometry,
        added_actions={name:action_hash(bpy.data.actions[entry['action']]) for name,entry in manifest['clips'].items()},
        canonical_source_unchanged=True,installed=False,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('all_existing_actions','added_actions')}))


def inspect(a):
    import bpy
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    from mathutils.bvhtree import BVHTree
    folder=a.output_dir.resolve();manifest=json.loads((folder/'proposals.json').read_text());source=folder/'gengar-punch-proposals.blend'
    before=sha(source);bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['GengarRuntimeRig'];model=bpy.data.objects['GengarArticulated']
    inventory=[dict(name=o.name,vertices=len(o.data.vertices),faces=len(o.data.polygons),hide_render=o.hide_render,hide_viewport=o.hide_viewport,
        hidden=o.hide_get(),collections=[dict(name=c.name,hide_render=c.hide_render) for c in o.users_collection],
        modifiers=[dict(name=m.name,type=m.type,show_render=m.show_render,show_viewport=m.show_viewport,
            target=m.object.name if m.type=='ARMATURE' and m.object else None) for m in o.modifiers]) for o in bpy.data.objects if o.type=='MESH']
    owners={v.index:int(model.vertex_groups[v.groups[0].group].name[1:3]) for v in model.data.vertices};records=[]
    for name,frame in (('SINGLE_RIGHT',0),('SINGLE_RIGHT',8),('ALTERNATING_RL',10),('ALTERNATING_RL',22)):
        entry=manifest['clips'][name];rig.animation_data.action=bpy.data.actions[entry['action']];bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        expected=simulate((folder/'animations'/f'{name}.bin').read_bytes(),CHARACTER.read_bytes(),frame,1)
        evaluated=model.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh();points=[evaluated.matrix_world@v.co for v in mesh.vertices]
        body_faces=[tuple(p.vertices) for p in model.data.polygons if all(owners[i]==1 for i in p.vertices)];tree=BVHTree.FromPolygons(points,body_faces,all_triangles=True)
        bodies=[p for i,p in enumerate(points) if owners[i]==1];hands={}
        for joint in (5,13):
            native=[Vector(point(expected['world'][joint],v)) for v in native_cloud(joint)];kd=KDTree(len(native))
            for i,v in enumerate(native):kd.insert(v,i)
            kd.balance();actual=[p for i,p in enumerate(points) if owners[i]==joint];error=max(kd.find(p)[2] for p in actual)
            if error>.003:raise ValueError('Evaluated hand mesh does not match actual packed native hand cloud')
            views={}
            for label,direction in (('side',(2.3,.18,.1)),('three-quarter',(1.68,.25,2.0))):
                direction=Vector(direction).normalized();blocked=sum(tree.ray_cast(p+direction*.02,direction,10000)[0] is not None for p in actual)
                views[label]=dict(hand_vertices_occluded_by_body=blocked,total_hand_vertices=len(actual),fraction=blocked/len(actual))
            hands[str(joint)]=dict(max_evaluated_native_vertex_error=error,body_occlusion=views,
                max_forward_z=max(p.z for p in actual),max_body_forward_z=max(p.z for p in bodies),
                whole_body_forward_clearance=max(p.z for p in actual)-max(p.z for p in bodies))
        records.append(dict(clip=name,frame=frame,hands=hands));evaluated.to_mesh_clear()
    result=dict(mesh_inventory=inventory,rig_pose_position=rig.data.pose_position,rig_world=[tuple(r) for r in rig.matrix_world],records=records,
        source_sha256=before,source_unchanged=sha(source)==before,geometry_edit_performed=False)
    if not result['source_unchanged']:raise ValueError('Mesh inspection changed candidate source')
    verify_source(manifest);(folder/'evaluated-mesh-inspection.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


def render(a):
    import bpy
    from mathutils import Vector
    from scripts.preview_gengar_ghost_animations import set_pose,hide_mouth_cavity,hide_tongue,setup,look_at_y_up
    folder=a.output_dir.resolve();manifest=json.loads((folder/'proposals.json').read_text());report=json.loads((folder/'authoring.json').read_text());verify_source(manifest)
    source=folder/'gengar-punch-proposals.blend'
    if sha(source)!=report['candidate_sha256']:raise ValueError('Saved candidate differs from reviewed authored copy')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['GengarRuntimeRig'];model=bpy.data.objects['GengarArticulated'];scene=bpy.context.scene
    model.data=model.data.copy();hide_mouth_cavity(model);hide_tongue(model)
    for c in bpy.data.collections:c.hide_render=False
    for obj in (rig,model):obj.hide_render=False;obj.hide_set(False)
    if a.model_only:
        for obj in bpy.data.objects:
            if obj.type=='MESH' and obj is not model:obj.hide_render=True
    camera,light=setup(scene,model,320,folder/'textures',not a.lit);scene.cycles.samples=4;scene.render.film_transparent=False
    if a.owner_diagnostic:
        colors={1:(.25,.30,.35,1),3:(.05,.45,.7,1),4:(.05,.65,.8,1),5:(0,1,1,1),11:(.55,.12,.55,1),12:(.8,.1,.7,1),13:(1,.1,.85,1)}
        model.data.materials.clear();materials={}
        for joint in (1,3,4,5,11,12,13,19,20,21,25,26,27):
            material=bpy.data.materials.new('DIAGNOSTIC_OWNER_'+str(joint));material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear()
            emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=colors.get(joint,(.4,.4,.4,1));material.node_tree.links.new(emission.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
            materials[joint]=len(model.data.materials);model.data.materials.append(material)
        for polygon in model.data.polygons:
            joint=int(model.vertex_groups[model.data.vertices[polygon.vertices[0]].groups[0].group].name[1:3]);polygon.material_index=materials[joint]
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    if a.lit:
        # Camera backdrop stays dark without turning the entire ambient light
        # dark blue. This is a labeled studio approximation, not game footage.
        nodes=scene.world.node_tree.nodes;nodes.clear();links=scene.world.node_tree.links
        ambient=nodes.new('ShaderNodeBackground');ambient.inputs['Color'].default_value=(.8,.82,1.,1.);ambient.inputs['Strength'].default_value=.8
        backdrop=nodes.new('ShaderNodeBackground');backdrop.inputs['Color'].default_value=(.025,.035,.055,1);backdrop.inputs['Strength'].default_value=1
        mix=nodes.new('ShaderNodeMixShader');light_path=nodes.new('ShaderNodeLightPath')
        links.new(light_path.outputs['Is Camera Ray'],mix.inputs[0]);links.new(ambient.outputs[0],mix.inputs[1]);links.new(backdrop.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],nodes.new('ShaderNodeOutputWorld').inputs['Surface'])
    clips={**manifest['comparisons'],**manifest['clips']};selected=a.clips.split(',') if a.clips else list(clips);points=[]
    def apply(name,entry,frame):
        if name in manifest['clips']:
            rig.animation_data.action=bpy.data.actions[entry['action']];scene.frame_set(frame);bpy.context.view_layer.update()
            pose=simulate((folder/'animations'/f'{name}.bin').read_bytes(),CHARACTER.read_bytes(),frame,1)
            error=max(abs(rig.pose.bones[next(n for n in rig.pose.bones.keys() if n.startswith(f'j{j:02}_'))].matrix[r][c]-pose['world'][j][r][c]) for j in range(32) for r in range(4) for c in range(4))
            if error>.003:raise ValueError('Saved editable proposal differs from its exact packed pose')
            return error
        rig.animation_data.action=None;scene.frame_set(frame);pose=simulate((PACKAGE/'animations'/f'{name}.bin').read_bytes(),CHARACTER.read_bytes(),frame,entry['flags'])
        set_pose(rig,pose['world'],name,pose['local'],pose['values']);return 0
    for name in selected:
        entry=clips[name]
        for frame in range(0,entry['duration']+1):
            apply(name,entry,frame);evaluated=model.evaluated_get(bpy.context.evaluated_depsgraph_get());points.extend(evaluated.matrix_world@Vector(v) for v in evaluated.bound_box)
    low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)));center=(low+high)/2;span=max(high-low)*1.22
    direction=Vector((2.3,.18,.1) if a.view=='side' else (1.68,.25,2.0)).normalized();camera.location=center+direction*span*2;camera.data.ortho_scale=span;look_at_y_up(camera,center)
    light.location=center+Vector((-span*.5,span*1.5,span*2));look_at_y_up(light,center)
    records=[];suffix='-owners' if a.owner_diagnostic else '-lit' if a.lit else ''
    output=folder/('review-'+a.view+suffix);output.mkdir(exist_ok=True)
    for name in selected:
        entry=clips[name];frames=sorted({0,entry['duration'],*entry['contacts'],*(k[0] for k in entry.get('keys',[]))}) if a.contacts_only else list(range(0,entry['duration']+1,a.step))
        if entry['duration'] not in frames:frames.append(entry['duration'])
        for frame in frames:
            error=apply(name,entry,frame);path=output/f'{name.lower()}-{frame:03}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            records.append(dict(stem=name,clip=name,frame=frame,path=str(path),saved_action_native_matrix_error=error,proposal=name in manifest['clips']))
    if sha(source)!=report['candidate_sha256']:raise ValueError('Preview changed editable candidate')
    verify_source(manifest);(output/'preview.json').write_text(json.dumps(dict(records=records,source_sha256=sha(source),camera_fixed_across_clips=True,
        shading='articulated owner diagnostic' if a.owner_diagnostic else 'lit material diagnostic' if a.lit else 'flat source-palette reference',
        contacts_only=a.contacts_only,sampling_step=a.step,source_fps=60,camera_direction=tuple(direction),white_ambient_camera_backdrop_separated=a.lit,
        view=a.view,source_unchanged=True,element_effect_rendered=False,live_gameplay_verified=False),indent=2)+'\n')


def assemble(a):
    from PIL import Image,ImageDraw,ImageFont
    folder=a.output_dir.resolve();suffix='-owners' if a.owner_diagnostic else '-lit' if a.lit else '';tag=a.view+suffix
    manifest_path=folder/('review-'+tag)/'preview.json';manifest=json.loads(manifest_path.read_text())
    if manifest.get('contacts_only'):raise ValueError('Render full sampled motion before assembling an animation GIF')
    font_path=Path('C:/Windows/Fonts/segoeui.ttf');font=ImageFont.truetype(str(font_path),18) if font_path.exists() else ImageFont.load_default()
    small=ImageFont.truetype(str(font_path),16) if font_path.exists() else ImageFont.load_default()
    shading='Lit approximation | NOT game footage' if a.lit else 'Owner diagnostic | NOT game footage' if a.owner_diagnostic else 'Source palette study | NOT game footage'
    outputs={}
    for name in sorted({r['clip'] for r in manifest['records']}):
        rows=sorted((r for r in manifest['records'] if r['clip']==name),key=lambda r:r['frame']);frames=[];sources=[]
        for row in rows:
            path=Path(row['path']);image=Image.open(path).convert('RGBA');canvas=Image.new('RGB',(420,420),(17,23,36));canvas.paste(image,((420-image.width)//2,47),image)
            draw=ImageDraw.Draw(canvas);draw.text((12,9),'Gengar '+name.replace('_',' ').lower(),font=font,fill=(240,244,252))
            draw.text((12,374),'PROPOSAL ONLY | no assigned move/effect' if row['proposal'] else 'Installed motion | inherited move timing',font=small,fill=(170,196,219))
            draw.text((12,397),shading,font=small,fill=(170,196,219))
            frames.append(canvas);sources.append(dict(frame=row['frame'],path=str(path),sha256=sha(path)))
        palette_image=Image.new('RGB',(420*min(6,len(frames)),420))
        for i in range(min(6,len(frames))):palette_image.paste(frames[round(i*(len(frames)-1)/max(1,min(6,len(frames))-1))],(i*420,0))
        palette=palette_image.quantize(colors=224);indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
        times=[round(row['frame']*100/60)*10 for row in rows];durations=[max(10,b-a) for a,b in zip(times,times[1:])]+[450]
        output=folder/(name.lower()+'-'+tag+'.gif');indexed[0].save(output,save_all=True,append_images=indexed[1:],duration=durations,loop=0,optimize=False,disposal=2)
        sheet=Image.new('RGB',(210*min(6,len(frames)),210),(17,23,36))
        for i in range(min(6,len(frames))):sheet.paste(frames[round(i*(len(frames)-1)/max(1,min(6,len(frames))-1))].resize((210,210)),(i*210,0))
        sheet.save(output.with_suffix('.sheet.png'));outputs[name]=dict(path=str(output),sha256=sha(output),sources=sources,source_fps=60,pause_at_rest_ms=450)
    (folder/('gifs-'+tag+'.json')).write_text(json.dumps(dict(outputs=outputs,render_manifest_sha256=sha(manifest_path),shading=shading,installed=False,live_gameplay_verified=False),indent=2)+'\n')
    proposal_data=json.loads((folder/'proposals.json').read_text());entries={**proposal_data['comparisons'],**proposal_data['clips']}
    contacts=[(name,frame) for name,entry in entries.items() for frame in entry['contacts']]
    sheet=Image.new('RGB',(320*len(contacts),435),(17,23,36));draw=ImageDraw.Draw(sheet)
    for i,(name,frame) in enumerate(contacts):
        row=next(r for r in manifest['records'] if r['clip']==name and r['frame']==frame)
        image=Image.open(row['path']).convert('RGB');sheet.paste(image,(i*320,52))
        draw.text((i*320+8,6),name.replace('_',' ')+' / frame'+str(frame),font=font,fill=(240,244,252))
        metric=next(r for r in entries[name]['metrics']['records'] if r['frame']==frame)
        text='Tip past body: R %.0f / L %.0f native'%(metric['hands']['5']['tip_clearance_past_whole_body'],metric['hands']['13']['tip_clearance_past_whole_body'])
        draw.text((i*320+8,383),text,font=small,fill=(170,196,219))
        draw.text((i*320+8,409),shading,font=small,fill=(170,196,219))
    sheet.save(folder/('contact-comparison-'+tag+'.png'))
    print(json.dumps({k:v['path'] for k,v in outputs.items()}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('prepare','audit','author','inspect','render','assemble'));p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--view',choices=('side','three-quarter'),default='side');p.add_argument('--clips');p.add_argument('--contacts-only',action='store_true');p.add_argument('--step',type=int,default=1)
    p.add_argument('--lit',action='store_true');p.add_argument('--owner-diagnostic',action='store_true');p.add_argument('--model-only',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if args.mode in ('author','inspect','render') and os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Author/render under existing heavy_resource.py lease')
    {'prepare':prepare,'audit':audit,'author':author,'inspect':inspect,'render':render,'assemble':assemble}[args.mode](args)
