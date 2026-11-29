"""Read-only actual classic unbound arrival study; physical PNGs, no voice/gameplay claim."""
import argparse,hashlib,json,math,os,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file());sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces
from scripts.drmundo.source_contract import snapshot
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.entrance_study_data_v1 import MENU, MARKERS
PACKAGE=ROOT/'extra_characters/DrMundo'
CONTACTS=(0,1,6,12,25,34,45,54,60)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing single outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--sequence',choices=('contacts','all'),required=True);p.add_argument('--view',choices=('front','side'),required=True);p.add_argument('--slot',choices=tuple(MENU),required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every source preview')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));source=Path(author['candidate']);baseline=author['baseline265_RAW'];spec=MENU[a.slot];ACTION=spec['action'];DURATION=spec['duration_ticks'];CONTACTS=sorted(set(MARKERS[a.slot].values())|{1,DURATION-1})
    binary=folder/'animations'/(a.slot+'.bin')
    if not audit['pass_all'] or audit['quarter_count']!=482 or audit['actual_faces']!=5295 or audit['source_sha256']!=author['candidate_sha256'] or sha(source)!=author['candidate_sha256'] or audit['authoring_sha256']!=sha(folder/'authoring.json') or sha(binary)!=author['new_animation_reports'][a.slot]['report']['sha256'] or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Exact full5295 entrance audit/source/canonical265 required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];contract=snapshot();actual=fingerprints(contract)
    if scene.render.fps!=60 or scene.render.fps_base!=1:raise ValueError('Verify saved60/1 source; never mutate source FPS for preview')
    from scripts.drmundo.source_contract import compare
    original=json.loads(scene['drmundo_entrance_original_source_contract'])
    if compare(original,contract) or fingerprints(original)!=author['preserved59_fingerprints'] or len(bpy.data.actions)!=61:raise ValueError('Complete original59/61 saved source identity required')
    for kind,names in author['saved59_fingerprints'].items():
        if any(actual[kind].get(n)!=h for n,h in names.items()):raise ValueError('Saved old source record changed: '+kind)
    if author['old59_markers']!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in author['old59_markers']}:raise ValueError('Old59 markers differ')
    meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    if [o.name for o in meshes]!=['DrMundo_Riot_import']:raise ValueError('Actual selected classic body must be the only rendered mesh')
    def pose(tick):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();act=bpy.data.actions[ACTION];rig.animation_data.action=act;rig.animation_data.action_slot=act.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
            try:points.extend(evaluated.matrix_world@v.co for v in mesh.vertices)
            finally:evaluated.to_mesh_clear()
        if not points:raise ValueError('Actual evaluated source cloud is empty')
        return points
    def digest(points):return hashlib.sha256(json.dumps([list(p)for p in points],separators=(',',':')).encode('utf-8')).hexdigest()
    all_cloud=[];fingerprints_by_tick={}
    for tick in range(DURATION+1):pose(tick);points=cloud();all_cloud.extend(points);fingerprints_by_tick[tick]=digest(points)
    timeline=list(CONTACTS)if a.sequence=='contacts'else list(range(DURATION+1))
    for tick in[*reversed(timeline),*timeline]:
        pose(tick)
        if digest(cloud())!=fingerprints_by_tick[tick]:raise ValueError('Repeated source evaluation changed a pose')
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=1;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    low=Vector(tuple(min(p[i]for p in all_cloud)for i in range(3)));high=Vector(tuple(max(p[i]for p in all_cloud)for i in range(3)));center=(low+high)/2;direction=Vector({'front':(0,-6,.15),'side':(6,0,.15)}[a.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[p.dot(right)for p in all_cloud];ys=[p.dot(up)for p in all_cloud];center+=right*((min(xs)+max(xs))/2-center.dot(right))+up*((min(ys)+max(ys))/2-center.dot(up))
    bpy.ops.object.camera_add(location=center+direction*max(6,(high-low).length*2));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.20;camera.rotation_euler=rotation.to_euler();scene.camera=camera;bpy.context.view_layer.update()
    def projection():
        points=[world_to_camera_view(scene,camera,p)for p in cloud()];bounds=[min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points)];return dict(bounds=bounds,margin_pixels=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480,all_in_front=all(p.z>0 for p in points))
    out.mkdir(parents=True);records=[];report=dict(pass_all=False,mode='source',source=str(source),source_sha256=sha(source),authoring_sha256=sha(folder/'authoring.json'),source_audit_sha256=sha(a.audit),native_animation_sha256=sha(binary),source_fps=60,sequence=a.sequence,view=a.view,duration_ticks=DURATION,loop=spec['loop'],slot=a.slot,records=records,camera_fitted_over_all_integer_poses=True,original_Smash_acting=True,unbound_source_study_only=True,actual_right104face_cleaver_and_left_free_hand=True,world_gameplay_audio_and_native_VI_not_shown=True,source_saved=False)
    def save():(out/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    save()
    for index,tick in enumerate(timeline):
        pose(tick)
        if digest(cloud())!=fingerprints_by_tick[tick]:raise ValueError('Render-time source cloud differs')
        before=projection();path=out/f'frame-{index:03}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);after=projection();records.append(dict(frame=index,slot=a.slot,source_frame=tick,image=str(path),sha256=sha(path),projection_before=before,projection_after=after));save()
        if any(not q['all_in_front']or q['margin_pixels']<20 for q in(before,after))or max(abs(x-y)for x,y in zip(before['bounds'],after['bounds']))>1e-5:raise ValueError('Actual source render framing/depsgraph changed')
    if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only source preview changed saved/canonical inputs')
    report.update(pass_all=True,minimum_margin_pixels=min(r['projection_after']['margin_pixels']for r in records),source_repeated_order_exact=True,all_inputs_unchanged=True);save();print(json.dumps(dict(images=len(records),source_sha256=sha(source),margin=report['minimum_margin_pixels'])))


if __name__=='__main__':main()
