"""Actual saved four-Action source/weapon previews after full strict524 PASS."""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.hurley_data import STUDY,HURLEY_MESH,HURLEY_SHOW,HURLEY_HIDE,INSPECTION_SHA256
from scripts.cu_chulainn.author_hurley_source_v3 import old_assets_only,RETENTION_HOLDER
from scripts.render_action_preview import use_native_unlit_surfaces

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--inspection',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--view',choices=('front','side'),required=True);p.add_argument('--sequence',choices=('contacts','all'),default='contacts');p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every actual-source preview attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,records=[],source_saved=False,native_gameplay_acceptance_claimed=False)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=read(study/'authoring.json');audit=read(a.audit);source=Path(author['candidate']);measured=read(a.inspection)
        if len(a.source_sha256)!=64 or len(a.author_sha256)!=64 or sha(source)!=a.source_sha256 or sha(study/'authoring.json')!=a.author_sha256 or sha(a.inspection)!=INSPECTION_SHA256 or not author['pass_all']or not audit['pass_all']or audit['source_sha256']!=a.source_sha256 or audit['authoring_sha256']!=a.author_sha256 or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(524,5764,8)or audit['maximum_actual_source_native']>2 or audit['maximum_motion_codec']>2:raise ValueError('Actual saved27-Action source and full strict524/BOTH2 proof required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;actions={**author['old23_actions'],**author['new4_actions']}
        if len(bpy.data.actions)!=27 or inspect.digest(old_assets_only(inspect.assets()))!=author['old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Actual all27 source Actions/old assets and material-retention subject required')
        meshes=[bpy.data.objects[n]for n in(*inspect.ACTOR_MESHES,HURLEY_MESH)];idle={n:Matrix(m)for n,m in measured['source_Idle_samples']['0']['basis'].items()}
        for obj in list(scene.objects):
            if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
            elif obj.type=='MESH':obj.hide_render=obj not in meshes
        if not bpy.data.objects[RETENTION_HOLDER].hide_render or len(bpy.data.objects[RETENTION_HOLDER].data.vertices):raise ValueError('Declared material holder must stay hidden and have no geometry')
        def assign(slot,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=idle[b.name]
            action=bpy.data.actions[STUDY[slot]['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);hurley=slot.startswith('HURLEY')and HURLEY_SHOW<=tick<HURLEY_HIDE;bpy.data.objects[HURLEY_MESH].hide_render=not hurley;bpy.data.objects['CuChulainnVisualSpear'].hide_render=hurley;bpy.context.view_layer.update()
            return[o for o in meshes if not o.hide_render]
        points=[]
        for slot,row in STUDY.items():
            for tick in range(row['duration']+1):
                visible=assign(slot,tick);graph=bpy.context.evaluated_depsgraph_get()
                for obj in visible:
                    e=obj.evaluated_get(graph);points.extend(e.matrix_world@Vector(q)for q in e.bound_box)
        use_native_unlit_surfaces(meshes);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
        low=Vector(tuple(min(p[i]for p in points)for i in range(3)));high=Vector(tuple(max(p[i]for p in points)for i in range(3)));center=(low+high)/2;direction=Vector((0,-6,.1)if a.view=='front'else(6,0,.1)).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[(p-center).dot(right)for p in points];ys=[(p-center).dot(up)for p in points];scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.25
        bpy.ops.object.camera_add(location=center+direction*max(6,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
        for slot,row in STUDY.items():
            ticks=([0,5,9,12,14,24,30]if slot.startswith('HURLEY')else[0,7,12,18,28,36,40])if a.sequence=='contacts'else list(range(row['duration']+1))
            for tick in ticks:
                visible=assign(slot,tick);path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],loop=False,visible_source_meshes=[o.name for o in visible],image=path.name,image_sha256=sha(path)));save()
        if sha(source)!=a.source_sha256 or any(sha(inspect.PACKAGE/n)!=h for n,h in author['baseline35_RAW'].items())or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in actions.items()):raise ValueError('Read-only preview changed actual saved Actions/source/current35')
        expected=28 if a.sequence=='contacts'else 134
        if len(result['records'])!=expected:raise ValueError('All actual four-Action contact/full poses required')
        result.update(pass_all=True,frame_count=expected,source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,audit_sha256=sha(a.audit),source_fps=60,helper_sha256=sha(__file__),view=a.view,sequence=a.sequence,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale),side_heading_note='Source camera looks from+authorX; native side projection may use opposite horizontal heading',boundaries=['Actual selected Cú evaluated source skin/retained colors, old shield plus phase-selected old spear or original bronze hurley','New hidden zero-geometry holder preserves original materials and is never drawn or exported as actor geometry','Prop switch3/27 is a proposed source convention, not a compiled display/reflector/contact acceptance claim','Actor-model local only; no native input, terrain/physics, opponents, GPU/VI or scene save']);save();print(json.dumps(dict(pass_all=True,frames=expected,view=a.view,sequence=a.sequence)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
