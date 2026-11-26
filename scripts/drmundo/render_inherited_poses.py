"""Read-only actual inherited packed walk/run/jump/fall pose review."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--blend',type=Path,required=True);p.add_argument('--poses',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--contacts-only',action='store_true',help='Audit all32 packed poses, render four decisive contacts only')
    p.add_argument('--profile',type=Path,default=ROOT/'extra_characters/DrMundo/profile.json')
    p.add_argument('--only-slots',help='Comma-separated subset of prepared actual packed clips')
    p.add_argument('--ground-guide',action='store_true',help='Draw a non-occluding authorZ0 grid to review native boot contact')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=args.blend.resolve();source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
    profile_path=args.profile;profile=load_profile(profile_path);poses=json.loads(args.poses.read_text())
    if args.only_slots:
        wanted=args.only_slots.split(',')
        if any(slot not in poses['clips'] for slot in wanted):raise ValueError('Requested packed review clip missing')
        poses['clips']={slot:poses['clips'][slot] for slot in wanted}
    if hashlib.sha256(profile_path.read_bytes()).hexdigest()!=poses['profile_sha256']:raise ValueError('Inherited poses use different native rig profile')
    rig.animation_data.action=None
    for track in rig.animation_data.nla_tracks:track.mute=True
    bind=runtime_world_matrices(profile);conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted()
    def apply(sample):
        worlds=[]
        for joint,trs in zip(profile['joints'],sample['local_trs']):
            rx,ry,rz,tx,ty,tz,sx,sy,sz=trs
            local=Matrix.Translation((tx,ty,tz))@Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(ry,4,'Y')@Matrix.Rotation(rx,4,'X')@Matrix.Diagonal((sx,sy,sz,1))
            parent=joint['parent'];world=local if parent is None else worlds[parent]@local;worlds.append(world)
            bone=rig.pose.bones[joint['name']];bone.matrix=inverse@world@bind[joint['index']].inverted()@conversion@bone.bone.matrix_local
            bpy.context.view_layer.update()
        bpy.context.view_layer.update()
        error=0
        for joint,expected in zip(profile['joints'],worlds):
            bone=rig.pose.bones[joint['name']];actual=conversion@bone.matrix@bone.bone.matrix_local.inverted()@inverse@bind[joint['index']]
            error=max(error,max(abs(actual[r][c]-expected[r][c]) for r in range(4) for c in range(4)))
        if error>.002:raise ValueError('Packed native pose diverges in Blender: '+str(error))
        return error
    meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render];use_native_unlit_surfaces(meshes)
    seams=[];edge_owners=defaultdict(set)
    for obj in meshes:
        groups=defaultdict(list)
        for v in obj.data.vertices:
            owner=obj.vertex_groups[v.groups[0].group].name
            groups[tuple(round(x,6) for x in v.co)].append((owner,v.co.copy()))
        for poly in obj.data.polygons:
            owner=obj.vertex_groups[obj.data.vertices[poly.vertices[0]].groups[0].group].name
            corners=[tuple(round(x,6) for x in obj.data.vertices[i].co) for i in poly.vertices]
            for a,b in zip(corners,corners[1:]+corners[:1]):edge_owners[tuple(sorted((a,b)))].add(owner)
        seams.extend(values for values in groups.values() if len({name for name,point in values})>1)
    cross_edges=defaultdict(list)
    for edge,owners in edge_owners.items():
        if len(owners)==2:cross_edges[' / '.join(sorted(owners))].append(edge)
    boundary_topology={}
    for name,edges in cross_edges.items():
        adjacency=defaultdict(set)
        for a,b in edges:adjacency[a].add(b);adjacency[b].add(a)
        remaining=set(adjacency);components=[]
        while remaining:
            todo=[remaining.pop()];found=set(todo)
            while todo:
                for other in adjacency[todo.pop()]&remaining:remaining.remove(other);found.add(other);todo.append(other)
            components.append(dict(vertices=len(found),closed_simple_ring=all(len(adjacency[v])==2 for v in found),
                degree_histogram=dict(Counter(len(adjacency[v]) for v in found))))
        boundary_topology[name]=dict(exact_shared_source_edges=len(edges),components=components)
    def seam_gap():
        worst=(0,None);by_pair={}
        for values in seams:
            moved=[(name,rig.pose.bones[name].matrix@rig.data.bones[name].matrix_local.inverted()@point) for name,point in values]
            for name,a in moved:
                for other,b in moved:
                    distance=(a-b).length
                    if distance>worst[0]:worst=(distance,[name,other])
                    if name!=other:
                        pair=' / '.join(sorted((name,other)))
                        by_pair[pair]=max(distance,by_pair.get(pair,0))
        return dict(max_shared_rest_position_gap_m=worst[0],owners=worst[1],pair_max_gap_m=by_pair)
    all_samples=[(slot,sample) for slot,clip in poses['clips'].items() for sample in clip['samples']]
    points=[];errors=[]
    for slot,sample in all_samples:
        errors.append(apply(sample));graph=bpy.context.evaluated_depsgraph_get()
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);points.extend(evaluated.matrix_world@Vector(v) for v in evaluated.bound_box)
    low=Vector(tuple(min(p[i] for p in points) for i in range(3)));high=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(low+high)/2
    direction=Vector((3,-6,1)).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
    span_x=max((p-center).dot(right) for p in points)-min((p-center).dot(right) for p in points)
    span_y=max((p-center).dot(up) for p in points)-min((p-center).dot(up) for p in points);scale=max(span_x,span_y)*1.15
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.05,1)
    if args.ground_guide:
        material=bpy.data.materials.new('Offline_native_ground_guide');material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear()
        emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(.12,.20,.26,1)
        material.node_tree.links.new(emission.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
        lines=[];span=4
        for step in range(-8,9):
            amount=step*.5;lines.extend((((-span,amount,0),(span,amount,0)),((amount,-span,0),(amount,span,0))))
        curve=bpy.data.curves.new('Offline_ground_Z0','CURVE');curve.dimensions='3D';curve.bevel_depth=.002
        for a,b in lines:
            spline=curve.splines.new('POLY');spline.points.add(1);spline.points[0].co=(*a,1);spline.points[1].co=(*b,1)
        guide=bpy.data.objects.new('Offline_ground_Z0',curve);scene.collection.objects.link(guide);curve.materials.append(material)
    bpy.ops.object.camera_add(location=center+direction*max(8,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
    args.output_dir=args.output_dir.resolve();args.output_dir.mkdir(parents=True,exist_ok=True);records=[];audits=[]
    for slot,sample in all_samples:
        error=apply(sample);gap=seam_gap();path=args.output_dir/f'{slot.lower()}-{sample["frame"]:03}.png'
        audits.append(dict(slot=slot,frame=sample['frame'],native_matrix_error=error,**gap))
        if args.contacts_only and sample['frame']!={'WALK':18,'RUN':9,'JUMP_F':15,'FALL':5}[slot]:continue
        scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        records.append(dict(slot=slot,frame=sample['frame'],path=str(path),native_matrix_error=error,**gap))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_hash:raise ValueError('Inherited preview changed source')
    (args.output_dir/'inherited-preview.json').write_text(json.dumps(dict(blend_sha256=source_hash,
        poses_sha256=hashlib.sha256(args.poses.read_bytes()).hexdigest(),source='candidate retarget of actual inherited clips' if poses.get('retargeted') else 'actual inherited packed native clips; no authored replacement',
        shared_rest_seam_points=len(seams),maximum_native_matrix_error=max(errors),records=records,
        pose_audits=audits,maximum_shared_rest_position_gap_m=max(row['max_shared_rest_position_gap_m'] for row in audits),
        exact_cross_owner_edge_topology=boundary_topology,
        topology_note='Exact saved surface edges before native integer packing; UV-tile T junctions can split a ring into open chains. Motion separation remains measured independently.',
        gameplay_root_motion_not_rendered=True,source_preserved=True,live_gameplay_verified=False),indent=2)+'\n')


if __name__=='__main__':main()
