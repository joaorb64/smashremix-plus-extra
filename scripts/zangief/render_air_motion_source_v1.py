"""Actual source32 nine-motion front/side full previews after strict861 PASS.

Selected acquired mesh/four skins, fixed family camera. Actor-only model-local
preview: no native input, terrain, world physics or gameplay acceptance.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief import air_motion_data_v1 as D
from scripts.render_action_preview import use_native_unlit_surfaces

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--view',choices=('front','side','three-quarter'),required=True);p.add_argument('--sequence',choices=('contacts','all'),default='contacts');p.add_argument('--step',type=int,default=1);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists()or a.step<1:raise ValueError('Fresh preview directory/positive frame step required')
    SOURCE=a.source_sha256;AUTHOR=a.author_sha256
    if len(SOURCE)!=64 or len(AUTHOR)!=64:raise ValueError('Explicit actual saved source/author identities required')
    out.mkdir(parents=True);result=dict(pass_all=False,records=[],source_saved=False)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=D.require_study(folder,AUTHOR);audit=json.loads(a.audit.read_text(encoding='utf-8'));source=Path(author['candidate'])
        if sha(folder/'authoring.json')!=AUTHOR or sha(source)!=SOURCE or not author['pass_all']or not audit['pass_all']or audit['source_sha256']!=SOURCE or audit['authoring_sha256']!=AUTHOR or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(861,9471,18):raise ValueError('Exact saved32-Action source and passed full strict861 proof required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.),'Actual saved source60/1 required; preview never retimes it')
        if len(bpy.data.actions)!=32 or inspect.digest(inspect.assets(rig))!=author['source_asset_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in{**author['preserved23_actions'],**author['new9_actions']}.items()):raise ValueError('Actual saved selected art/old+new Action fingerprints changed')
        meshes=[o for o in scene.objects if o.type=='MESH']
        def assign(slot,tick):
            tick=D.animation_tick(D.MOTIONS[slot],tick)
            action=bpy.data.actions[D.MOTIONS[slot]['action']];inspect.sample(rig,action,tick);rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
        for obj in list(scene.objects):
            if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        use_native_unlit_surfaces(meshes);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2
        scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
        def contacts(row):return D.contacts(row)
        points=[]
        for slot,row in D.MOTIONS.items():
            for tick in sorted(set(range(row['duration']+1))|set(contacts(row))):
                assign(slot,tick);graph=bpy.context.evaluated_depsgraph_get()
                for obj in meshes:
                    evaluated=obj.evaluated_get(graph);points.extend(evaluated.matrix_world@Vector(q)for q in evaluated.bound_box)
        low=Vector(tuple(min(p[i]for p in points)for i in range(3)));high=Vector(tuple(max(p[i]for p in points)for i in range(3)));center=(low+high)/2;direction=Vector({'front':(0,-6,.1),'side':(6,0,.1),'three-quarter':(3,-6,.4)}[a.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[(p-center).dot(right)for p in points];ys=[(p-center).dot(up)for p in points];scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.25
        bpy.ops.object.camera_add(location=center+direction*max(6,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
        result.update(mode='source',source_sha256=SOURCE,authoring_sha256=AUTHOR,audit_sha256=sha(a.audit),helper_sha256=sha(__file__),view=a.view,sequence=a.sequence,step=a.step,source_fps=scene.render.fps/scene.render.fps_base,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale),actual_native_body_faces=4093,side_heading_note='Source camera looks from+authorX; native packed side may use the opposite horizontal heading',boundaries=['Actual selected source skin and owned model-local acting only; no opponent/contact damage/terrain/native physics; nominal clocks and support phases are source guides, not world-physics proof','Actor-local original ordinary air motion; nominal half-rate heavy presentation; actual native entry/end and world physics unproved; no rejected inherited root/spine translation imported','Native parsed playback and full packed/source visual comparison remain separate; no scene save'])
        for slot,row in D.MOTIONS.items():
            ticks=contacts(row)if a.sequence=='contacts'else sorted(set(range(0,row['duration']+1,a.step))|{row['duration']})
            for tick in ticks:
                assign(slot,tick);path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],animation_tick=D.animation_tick(row,tick),native_animation_duration=row['native_duration'],nominal_presentation_rate=row['rate'],native_updates_not_observed=True,loop=row['loop'],image=path.name,image_sha256=sha(path)))
        if sha(source)!=SOURCE or any(sha(inspect.PACKAGE/n)!=h for n,h in author['canonical43_RAW'].items()):raise ValueError('Read-only preview changed saved source/canonical43')
        result.update(pass_all=True,frame_count=len(result['records']));save();print(json.dumps(dict(pass_all=True,frames=len(result['records']),view=a.view)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
