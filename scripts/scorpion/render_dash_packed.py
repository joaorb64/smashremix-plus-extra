"""Read-only actual mixed-tree dash display; external native world carrier omitted."""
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
from scripts.scorpion.source_contract import PACKAGE
from scripts.scorpion.native_pose import PackedPose,NativeGeometry
from scripts.scorpion.dash_decode import split_body
from scripts.blitz_humanoid.animation import decode_tracks


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--view',choices=('front','side','three-quarter'),default='side');ap.add_argument('--contacts',action='store_true');ap.add_argument('--step',type=int,default=2);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    report=json.loads((args.study_dir/'authoring.json').read_text());source=Path(report['candidate']);before=hashlib.sha256(source.read_bytes()).hexdigest()
    if before!=report['candidate_sha256']:raise ValueError('Source candidate changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    profile=json.loads((PACKAGE/'profile.json').read_text());body=(args.study_dir/'body-animation.bin').read_bytes();native=(args.study_dir/'animations/DASH_ATTACK.bin').read_bytes()
    tracks,root=split_body(native,body)
    solver=PackedPose(rig,profile);geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
    if geometry.triangles!=741:raise ValueError('All actual native741 faces required')
    input_sha={str(path):hashlib.sha256(path.read_bytes()).hexdigest()for path in (PACKAGE/'profile.json',PACKAGE/'character.bin',args.study_dir/'body-animation.bin',args.study_dir/'animations/DASH_ATTACK.bin')}
    def pose(tick):
        solver.set(tracks,tick);geometry.check(solver.world,('DASH_ATTACK',tick));bpy.context.view_layer.update()
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
        return points
    ticks=[0,5,8,13,20,40]if args.contacts else sorted(set(range(0,41,args.step))|{40});points=[]
    for tick in range(41):pose(tick);points.extend(cloud())
    for tick in [*reversed(ticks),*ticks]:pose(tick);points.extend(cloud())
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    direction=Vector(dict(front=(0,-6,.15),side=(6,0,.15),**{'three-quarter':(3,-6,1.1)})[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[p.dot(right)for p in points];ys=[p.dot(up)for p in points];center=Vector(tuple((min(p[i]for p in points)+max(p[i]for p in points))/2 for i in range(3)));center+=right*((min(xs)+max(xs))/2-center.dot(right))+up*((min(ys)+max(ys))/2-center.dot(up))
    bpy.ops.object.camera_add(location=center+direction*6);camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.2;camera.rotation_euler=rotation.to_euler();scene.camera=camera;args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    for order,tick in enumerate(ticks):
        pose(tick);projection=[world_to_camera_view(scene,camera,p)for p in cloud()];bounds=[min(p.x for p in projection),min(p.y for p in projection),max(p.x for p in projection),max(p.y for p in projection)];margin=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480
        if margin<20 or any(p.z<=0 for p in projection):raise ValueError('Actual packed dash framing failed')
        path=(args.output_dir/f'frame-{order:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);records.append(dict(frame=tick,sequence_tick=tick,action='DASH_ATTACK',slot='DASH_ATTACK',source_frame=tick,image=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),margin_pixels=margin))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before or any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h for p,h in input_sha.items()):raise ValueError('Packed preview changed its source/native input')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(dict(source=str(source),source_sha256=before,source_fps=60,view=args.view,records=records,minimum_vertex_margin_pixels=min(r['margin_pixels']for r in records),source_saved=False,mode='actual packed mixed-tree body',input_sha256=input_sha,native_geometry=dict(faces=geometry.triangles,maximum_bone_matrix_error=solver.maximum_bone_error,maximum_native_vertex_error=geometry.maximum_vertex_error,repeat_error=geometry.repeat_error),
        meaning='Actual741face/26-role decoded native actor-only40tick forearm/palm. Native slot0 is TransN; slots1..25 are descriptor4..28; unused29 is only a nonrendering body placeholder. Actual inherited TransN0..1136.75native is preserved separately and OMITTED here; native world carry/terrain/gameplay not simulated.'),indent=2)+'\n')


if __name__=='__main__':main()
