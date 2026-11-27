"""Read-only seven original guarded ninja motions; native world movement is explicitly omitted."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces
from scripts.subzero.motion_data import SLOTS
from scripts.subzero.source_contract import snapshot,compare
SPECIALS=SLOTS


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--sequence',choices=('contacts','all',*SPECIALS),required=True)
    ap.add_argument('--view',choices=('front','side','three-quarter'),default='side');ap.add_argument('--step',type=int,default=2);ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--slots',nargs='+',choices=SPECIALS,help='Explicit subset for contacts/all; camera still fits the complete seven-motion family')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir=args.output_dir.resolve()
    if args.output_dir.exists():raise FileExistsError('Keep prior preview evidence')
    source=args.blend.resolve();before=hashlib.sha256(source.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];report=json.loads((source.parent/'authoring.json').read_text(encoding='utf-8'));contract=json.loads(scene['subzero_motion_original_source_contract'])
    if before!=report['candidate_sha256']or compare(contract,snapshot()):raise ValueError('Saved original art/rig/Actions changed')
    if any(hashlib.sha256((ROOT/'extra_characters/SubZero'/n).read_bytes()).hexdigest()!=h for n,h in report['baseline64_files'].items()):raise ValueError('Canonical source package changed')
    meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    specs=report['motion_tuning']
    selected=[slot for slot in SPECIALS if slot in(args.slots or SPECIALS)]
    if args.slots and(args.sequence not in('contacts','all')or len(args.slots)!=len(set(args.slots))):raise ValueError('Unique --slots may filter contacts/all only')
    def contacts(slot):
        row=specs[slot];end=row['duration_ticks']
        if slot=='RUN':return [0,2,4,9,14,19,end]
        if slot=='DASH':return [0,4,8,10,14,16,end]
        if slot=='RUN_BRAKE':return [0,4,6,10,15,20,end]
        if slot=='TURN':return [0,2,3,4,5,8,end]
        period=row['period'];return sorted({round(v)for v in (0,period/4,period/2,3*period/4,period,1.5*period,end)})
    if args.sequence=='all':
        if args.step!=1:raise ValueError('The full family manifest preserves every native tick')
        timeline=[(slot,t)for slot in selected for t in range(specs[slot]['duration_ticks']+1)]
    else:timeline=[(slot,t)for slot in selected for t in contacts(slot)]if args.sequence=='contacts'else[(args.sequence,t)for t in range(specs[args.sequence]['duration_ticks']+1)]
    indices=list(range(0,len(timeline),1 if args.sequence=='contacts'else args.step))
    if indices[-1]!=len(timeline)-1:indices.append(len(timeline)-1)
    def pose_pair(slot,tick):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        action=bpy.data.actions['SUBZERO_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        scene.frame_set(tick);bpy.context.view_layer.update();return slot,tick
    def pose(index):return pose_pair(*timeline[index])
    def cloud_at_pose():
        bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
        if not points:raise ValueError('Source evaluated mesh cloud is empty')
        return points
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=1
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    # One camera per view, fitted to the complete seven-clip saved source set. Include
    # the exact requested/repeated pose order to catch stale depsgraph sampling.
    cloud=[]
    for slot,row in specs.items():
        for tick in range(row['duration_ticks']+1):pose_pair(slot,tick);cloud.extend(cloud_at_pose())
    for unused in range(2):
        for index in indices:pose(index);cloud.extend(cloud_at_pose())
    low=Vector(tuple(min(p[i]for p in cloud)for i in range(3)));high=Vector(tuple(max(p[i]for p in cloud)for i in range(3)));center=(low+high)/2
    direction=Vector({'front':(0,-6,.15),'side':(6,0,.15),'three-quarter':(3,-6,1.1)}[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
    xs=[p.dot(right)for p in cloud];ys=[p.dot(up)for p in cloud];center+=right*((min(xs)+max(xs))/2-center.dot(right))+up*((min(ys)+max(ys))/2-center.dot(up))
    bpy.ops.object.camera_add(location=center+direction*max(6,(high-low).length*2));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.20;camera.rotation_euler=rotation.to_euler();scene.camera=camera;bpy.context.view_layer.update()
    def projection():
        points=[world_to_camera_view(scene,camera,p)for p in cloud_at_pose()]
        bounds=[min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points)]
        return dict(bounds=bounds,margin_pixels=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480,all_in_front=all(p.z>0 for p in points))
    args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    for order,index in enumerate(indices):
        slot,tick=pose(index);before_projection=projection();path=(args.output_dir/f'frame-{order:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);after_projection=projection()
        entry=dict(frame=index,sequence_tick=index,action=slot if args.sequence in('contacts','all')else args.sequence,slot=slot,source_frame=tick,image=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),projection_before=before_projection,projection_after=after_projection)
        records.append(entry)
        # Retain the actual offending frame and diagnostics before failing.
        (args.output_dir/'projection-audit.json').write_text(json.dumps(dict(source_sha256=before,camera_scale=camera.data.ortho_scale,records=records),indent=2)+'\n',encoding='utf-8')
        if any(not p['all_in_front']or p['margin_pixels']<20 for p in (before_projection,after_projection)):raise ValueError('Actual evaluated source vertices violate20px camera margin: '+str(entry))
        if max(abs(a-b)for a,b in zip(before_projection['bounds'],after_projection['bounds']))>1e-5:raise ValueError('Render changed evaluated source pose bounds')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Source preview changed saved scene')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(dict(source=str(source),source_sha256=before,source_fps=60,view=args.view,sequence=args.sequence,records=records,
        selected_slots=selected if args.sequence in('contacts','all')else[args.sequence],source_saved=False,native_world_motion_omitted=True,source_game_motion_supplied=False,fixed_camera_over_complete_source_sequence=True,minimum_evaluated_vertex_margin_pixels=min(r['projection_after']['margin_pixels']for r in records),
        meaning='Original guarded MK4 Sub-Zero ground acting: source actor only. Native world physics and retained movement events are external and omitted; two walk beat-pairs, one Run pair with unchanged footsteps4/14. No imported game animation, extra ice/freeze, physics tuning or gameplay acceptance claim.'),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(images=len(records),source_sha256=before)))


if __name__=='__main__':main()
