"""Eight actual-source depth/pole comparisons, no saved source candidate."""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import crouch_pose as P,inspect_tilt_source as inspect
from scripts.render_action_preview import use_native_unlit_surfaces
SOURCE='78a27238f24844febd7907a0e0984de60729fb3f8c478e0e5457a50c66e1ff0f'
GRID='dcc681f8ec2ffd7c5c43a3f35c50687419240145722e499a512b60ac6c41901e'
CHOICES=(('Idle',0.,.25),('REJECTED .08/.25',.08,.25),('candidate .04/.7',.04,.7),('candidate .03/.5',.03,.5))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--grid',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();folder=a.study_dir.resolve()
    if out.exists():raise FileExistsError('Fresh actual-source comparison required')
    out.mkdir(parents=True);result=dict(pass_all=False,source_saved=False,saved_V2_or_native715_acceptance=False,records=[]);original_depth=P.PELVIS_DIP_M
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=read(folder/'authoring.json');grid=read(a.grid);source=Path(author['candidate']);package=inspect.PACKAGE;baseline=author['canonical33_RAW']
        if sha(source)!=SOURCE or sha(a.grid)!=GRID or not grid['measurement_completed']or len(grid['candidates'])!=20 or len(grid['zero_control_integer_rows'])!=181 or grid['pass_all']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Actual measured source/grid/current33 required; not source acceptance')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;actions={**author['preserved_actions'],**author['new_actions']}
        if len(bpy.data.actions)!=12 or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Preserve all12 saved Actions/source4093 assets')
        measured=read(folder.parent/'source-inspection-v2/source-inspection.json');idle={n:Matrix(m)for n,m in measured['source_Idle_samples']['0']['basis'].items()};guide=P.guide_from_idle(rig,idle);meshes=[o for o in scene.objects if o.type=='MESH']
        def assign(depth,ratio):
            P.PELVIS_DIP_M=depth;g={s:{k:(v.copy()if hasattr(v,'copy')else v)for k,v in row.items()}for s,row in guide.items()}
            for side,sign in(('L',1),('R',-1)):g[side]['goal_pole']=Vector((sign*ratio,-1,0))
            return P.pose(rig,idle,g,'CROUCH_WAIT',0)if depth else(P.apply(rig,idle)or dict(exact_Idle=True,weight=0.,legs=[]))
        points=[]
        for label,depth,ratio in CHOICES:
            assign(depth,ratio);graph=bpy.context.evaluated_depsgraph_get()
            for obj in meshes:
                e=obj.evaluated_get(graph);points.extend(e.matrix_world@Vector(c)for c in e.bound_box)
        low=Vector(tuple(min(p[i]for p in points)for i in range(3)));high=Vector(tuple(max(p[i]for p in points)for i in range(3)));center=(low+high)/2
        for o in list(scene.objects):
            if o.type in('CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
        use_native_unlit_surfaces(meshes);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
        # View annotation only: orthogonal ground lines at sourceZ0, which is
        # native modelY0. No stage/terrain or body geometry is created/changed.
        line_data=bpy.data.curves.new('PreviewGround0','CURVE');line_data.dimensions='3D';line_data.bevel_depth=.002;material=bpy.data.materials.new('PreviewGroundMarker');material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear();emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(.22,.35,.46,1);output=nodes.new('ShaderNodeOutputMaterial');material.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
        for coords in(((-2,0,0),(2,0,0)),((0,-2,0),(0,2,0))):
            spline=line_data.splines.new('POLY');spline.points.add(1)
            for v,q in zip(spline.points,coords):v.co=(*q,1)
        ground=bpy.data.objects.new('VIEW_ANNOTATION_ground_model_Y0',line_data);scene.collection.objects.link(ground);line_data.materials.append(material)
        for view,direction in(('front',Vector((0,-6,.1))),('side',Vector((6,0,.1)))):
            direction.normalize();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[(p-center).dot(right)for p in points];ys=[(p-center).dot(up)for p in points];scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.25;bpy.ops.object.camera_add(location=center+direction*max(6,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
            for index,(label,depth,ratio)in enumerate(CHOICES):
                assign(depth,ratio);path=out/(view+'-'+str(index)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);c=next((c for c in grid['candidates']if c['depth_m']==depth and c['outward_ratio']==ratio),None);metrics=None if c is None else {k:c[k]for k in('complete75','source_floor_strict_pass','separate_one_native_margin_target_met','minimum_source_body_absolute','minimum_source_body_relative','maximum_whole_boot_absolute_or_relative','maximum_foot_head_plant_error')};result['records'].append(dict(view=view,choice=label,depth_m=depth,outward_ratio=ratio,pose='actual SOURCE full crouch'if depth else'actual owned Idle0',image=path.name,image_sha256=sha(path),full75_construction_metrics=metrics,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale)));save()
        if sha(source)!=SOURCE or any(sha(package/n)!=h for n,h in baseline.items())or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Read-only comparison changed source/current33/Actions')
        result.update(pass_all=True,frame_count=8,source_sha256=SOURCE,grid_sha256=GRID,helper_sha256=sha(__file__),ground_marker='View annotation only: sourceZ0/native modelY0, no terrain',boundaries=['Actual evaluated selected4093 source skin, fixed family framing and real planted source construction only','Two candidate SOURCE poses remain unsaved/unaccepted; no native715/body codec/geometry/visual acceptance is implied','Rejected.08/.25 remains rejected;−2 strict and−1 optional construction metrics stay explicit','Ground lines/cameras/material adaptation are preview-only and never saved']);save();print(json.dumps(dict(pass_all=True,frames=8)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
    finally:P.PELVIS_DIP_M=original_depth
if __name__=='__main__':main()
