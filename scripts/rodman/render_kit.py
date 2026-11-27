"""Read-only saved-source Rodman kit contact/timed previews, no world physics.

Actual shared source actor/ball; preview phase is BALL_SHOW<=t<BALL_HIDE.
No flying projectile, collision, opponent, gameplay or native-runtime claim.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.kit_data import KIT
from scripts.rodman.author_kit import assets,digest,action_record,sample
from scripts.render_action_preview import use_native_unlit_surfaces


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--view',choices=('front','side','three-quarter'),required=True);p.add_argument('--sequence',choices=('contacts','all'),default='contacts');p.add_argument('--step',type=int,default=1);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists() or a.step<1:raise ValueError('Fresh preview directory and positive frame step required')
    out.mkdir(parents=True);result=dict(pass_all=False,mode='source_actor_and_phase_bounded_held_ball',records=[],source_saved=False)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));source=Path(author['candidate'])
        if not author['pass_all'] or not audit['pass_all'] or sha(source)!=author['candidate_sha256'] or audit['source_sha256']!=sha(source) or audit['authoring_sha256']!=sha(folder/'authoring.json'):raise ValueError('Actual saved source and full passed strict audit required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        if digest(assets(rig))!=author['all_old_source_assets_sha256'] or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in author['preserved_actions'].items()):raise ValueError('Saved old Rodman source assets/Actions differ')
        ball=bpy.data.objects['Rodman_basketball'];meshes=[o for o in scene.objects if o.type=='MESH']
        def assign(slot,tick):
            sample(rig,bpy.data.actions[KIT[slot]['action']],tick)
            # sample() clears only the active binding after evaluating; restore
            # this same binding for evaluated mesh/render dependency updates.
            rig.animation_data.action=bpy.data.actions[KIT[slot]['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
            scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            mark=KIT[slot]['markers'];visible=mark.get('BALL_SHOW',math.inf)<=tick<mark.get('BALL_HIDE',-math.inf);ball.hide_render=not visible;return visible
        for o in list(scene.objects):
            if o.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
        use_native_unlit_surfaces(meshes);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2
        scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
        points=[]
        for slot,row in KIT.items():
            for tick in range(row['duration']+1):
                assign(slot,tick);graph=bpy.context.evaluated_depsgraph_get()
                for o in meshes:
                    if not o.hide_render:
                        obj=o.evaluated_get(graph);points.extend(obj.matrix_world@Vector(corner) for corner in obj.bound_box)
        low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)));center=(low+high)/2
        direction=Vector({'front':(0,-6,.1),'side':(6,0,.1),'three-quarter':(3,-6,.4)}[a.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));x=[(v-center).dot(right) for v in points];y=[(v-center).dot(up) for v in points];scale=max(max(x)-min(x),max(y)-min(y))*1.22
        bpy.ops.object.camera_add(location=center+direction*max(6,scale*3));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
        result.update(source_sha256=sha(source),authoring_sha256=sha(folder/'authoring.json'),audit_sha256=sha(a.audit),helper_sha256=sha(__file__),view=a.view,sequence=a.sequence,step=a.step,source_fps=scene.render.fps/scene.render.fps_base,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale),actor_body_faces=1744,held_ball_faces=224,side_heading_note='Source camera looks from +authorX; packed projection may use the opposite horizontal heading',boundaries=['Actor/held prop only; native world velocity/physics/effects/opponent/contact absent','Exact source art and lower-body/rig preserved; no scene save','BALL_HIDE is visibility only; no actual projectile release is shown'])
        for slot,row in KIT.items():
            markers=row['markers'];ticks=sorted({0,row['duration'],markers['HIT_ON'],(markers['HIT_ON']+markers['HIT_OFF'])/2,markers['HIT_OFF']}) if a.sequence=='contacts' else sorted(set(range(0,row['duration']+1,a.step))|{row['duration']})
            for tick in ticks:
                visible=assign(slot,tick);path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],image=path.name,image_sha256=sha(path),held_ball_visible=visible))
        if sha(source)!=author['candidate_sha256']:raise ValueError('Source render changed saved scene')
        result.update(pass_all=True,frame_count=len(result['records']));save();print(json.dumps(dict(pass_all=True,frames=len(result['records']),view=a.view,output=str(out/'preview.json'))))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
