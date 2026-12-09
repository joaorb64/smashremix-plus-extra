"""Complete saved41 source acting views paired with an explicitly failed LIN trial.

Selected acquired mesh/four skins, fixed family camera. Actor-only model-local
preview: no native input, terrain, world physics or gameplay acceptance.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief import drive41_lin_diagnostic_context_v1 as D
from scripts.render_action_preview import use_native_unlit_surfaces

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--view',choices=('front','side','three-quarter'),required=True);p.add_argument('--sequence',choices=('contacts','all'),default='contacts');p.add_argument('--step',type=int,default=1);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    expected=ROOT/'artifacts/zangief/drive41-failed-LIN-movies-20261209-v1'/('source-'+a.view)
    if out.exists()or out!=expected or a.step!=1 or a.sequence!='all' or a.view not in('front','side'):raise ValueError('Exact fresh82-frame source diagnostic view required')
    SOURCE=a.source_sha256;AUTHOR=a.author_sha256
    if len(SOURCE)!=64 or len(AUTHOR)!=64:raise ValueError('Explicit actual saved source/author identities required')
    out.mkdir(parents=True);result=dict(schema='zangief-source41-failed-LIN-source-preview-v1',pass_all=False,records=[],source_saved=False)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author,audit=D.require_diagnostic(folder,AUTHOR,a.audit);source=Path(author['candidate'])
        if sha(source)!=SOURCE:raise ValueError('Exact saved41 subject required for failed-LIN diagnostic')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.),'Actual saved source60/1 required; preview never retimes it')
        if len(bpy.data.actions)!=41 or inspect.digest(inspect.assets(rig))!=author['source_asset_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in author['all41_actions'].items()):raise ValueError('Actual saved41 selected art/immutable38+new3 Action fingerprints changed')
        baseline=D.inventory(D.PACKAGE)
        meshes=[o for o in scene.objects if o.type=='MESH']
        def assign(slot,tick):
            action=bpy.data.actions[D.MOTIONS[slot]['action']];inspect.sample(rig,action,tick);rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
        for obj in list(scene.objects):
            if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        use_native_unlit_surfaces(meshes);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2
        scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
        def contacts(row):return D.PARENT.contacts(row)
        points=[]
        for slot,row in D.MOTIONS.items():
            for tick in sorted(set(range(row['duration']+1))|set(contacts(row))):
                assign(slot,tick);graph=bpy.context.evaluated_depsgraph_get()
                for obj in meshes:
                    evaluated=obj.evaluated_get(graph);points.extend(evaluated.matrix_world@Vector(q)for q in evaluated.bound_box)
        low=Vector(tuple(min(p[i]for p in points)for i in range(3)));high=Vector(tuple(max(p[i]for p in points)for i in range(3)));center=(low+high)/2;direction=Vector({'front':(0,-6,0),'side':(6,0,0),'three-quarter':(3,-6,.4)}[a.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[(p-center).dot(right)for p in points];ys=[(p-center).dot(up)for p in points];scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.25
        bpy.ops.object.camera_add(location=center+direction*max(6,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
        result.update(mode='source',source_sha256=SOURCE,authoring_sha256=AUTHOR,audit_sha256=sha(a.audit),helper_sha256=sha(__file__),view=a.view,sequence=a.sequence,step=a.step,source_fps=scene.render.fps/scene.render.fps_base,camera=dict(center=list(center),direction=list(direction),right=list(right),up=list(up),orthographic_scale=scale),actual_native_body_faces=4093,side_heading_note='Source side camera+authorX; paired decoded adapter must preserve this heading',diagnostic_failed_LIN=True,adoption_or_native_acceptance=False,boundaries=['Actual LIN decoded319 audit FAILED; source acting and codec defects are diagnostic only','Actual selected source skin and owned model-local acting only; no opponent/contact damage/terrain/native physics; stance/swing phases are source guides, not world-physics proof','Actor-local original ground motion; phase support shown; world foot synchronization unproved; no rejected inherited root/spine translation imported','Native parsed playback and full packed/source visual comparison remain separate; no scene save'])
        for slot,row in D.MOTIONS.items():
            ticks=contacts(row)if a.sequence=='contacts'else sorted(set(range(0,row['duration']+1,a.step))|{row['duration']})
            for tick in ticks:
                assign(slot,tick);path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],loop=row['loop'],image=path.name,image_sha256=sha(path)))
        if sha(source)!=SOURCE or any(sha(inspect.PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only preview changed saved source/canonical43')
        result.update(pass_all=True,frame_count=len(result['records']));save();print(json.dumps(dict(pass_all=True,frames=len(result['records']),view=a.view)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
