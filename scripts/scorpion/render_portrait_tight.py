"""One tighter three-quarter crop from the actual saved MK4 source, no save.

Only run after the menu candidate has a qualified captured checkpoint. This
renders the existing hood/face/mask with original textures in an unlit source
approximation; it does not claim a native CSS/GPU image or invent facial art.
"""
import argparse,json,os,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.motion_contract import json_record
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--capture',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=args.output_dir.resolve();capture=args.capture.resolve()
    if out.exists():raise FileExistsError('Preserve all portrait composition attempts')
    if not out.is_relative_to(ROOT/'artifacts/scorpion'):raise ValueError('Portrait studies remain in ignored Scorpion artifacts')
    manifest=verify(PACKAGE);build=json.loads((capture/'build.json').read_text(encoding='utf-8'));inputs=json.loads((capture/'source-inputs.json').read_text(encoding='utf-8'))
    if not manifest.get('own_menu_presentation')or len(manifest['animations'])!=56 or len(inputs)!=171 or build.get('compiled_callback_checks')!='passed' or not build.get('custom_menu_presentation_implemented'):raise ValueError('Use an actually qualified171-file menu capture first')
    if sha(capture/'ssb64asm_extra.z64')!=build['rom_sha256']or any(sha(PACKAGE/n)!=h for n,h in inputs.items()):raise ValueError('Qualified captured/current source inputs differ')
    source=PACKAGE/'scorpion.blend';source_sha=sha(source);proof=json.loads((PACKAGE/'menu-source.json').read_text(encoding='utf-8'));author=json_record(proof,'authoring');profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'))
    if source_sha!=manifest['blend_sha256']or source_sha!=author['candidate_sha256']or manifest['triangles']!=741:raise ValueError('Use the actual selected MK4 menu scene/body')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(author['preserved_assets']);actions={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(actions)!=59:raise ValueError('All59 saved editable Actions required')
    head=next(j for j in profile['joints']if j['name']=='head')
    if(head['index'],head['engine_id'])!=(8,12):raise ValueError('Inspect actual own head contract rather than copy another character')
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];action=bpy.data.actions[bindings['IDLE']['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(0);bpy.context.view_layer.update()
    meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render];graph=bpy.context.evaluated_depsgraph_get();points=[]
    for obj in meshes:
        group=obj.vertex_groups.get('head')
        if group is None:continue
        indices=[v.index for v in obj.data.vertices if any(g.group==group.index and g.weight==1 for g in v.groups)]
        evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(evaluated.matrix_world@mesh.vertices[i].co for i in indices);evaluated.to_mesh_clear()
    if len(points)<12:raise ValueError('Actual fitted head-owner cloud missing')
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.film_transparent=True;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.;out.mkdir(parents=True);rows=[]
    for view,vector in(('three-quarter-tight',(2,-6,.30)),):
        direction=Vector(vector).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[v.dot(right)for v in points];ys=[v.dot(up)for v in points];width=max(xs)-min(xs);height=max(ys)-min(ys)
        center=sum(points,Vector())/len(points);center+=right*((min(xs)+max(xs))/2-center.dot(right));center+=up*((min(ys)+max(ys))/2-center.dot(up))
        bpy.ops.object.camera_add(location=center+direction*6);camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(1.20*height,1.18*width);camera.rotation_euler=rotation.to_euler();scene.camera=camera;bpy.context.view_layer.update();projected=[world_to_camera_view(scene,camera,v)for v in points]
        bounds=[min(v.x for v in projected),min(v.y for v in projected),max(v.x for v in projected),max(v.y for v in projected)];native_margin=32*min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])
        if native_margin<1.8 or any(v.z<=0 for v in projected):raise ValueError('Actual head/hood bounds do not fit planned native portrait')
        path=out/f'portrait-{view}-source512.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        rows.append(dict(view=view,path=str(path),sha256=sha(path),source_pixels=[512,512],planned_native_pixels=[32,32],actual_head_owner_vertices=len(points),normalized_head_bounds=bounds,minimum_head_margin_in_planned32_pixels=native_margin,camera_matrix_world=[list(r)for r in camera.matrix_world],ortho_scale=camera.data.ortho_scale,intentional_shoulder_crop=True,whole_fighter_framing_claimed=False))
        bpy.data.objects.remove(camera,do_unlink=True)
    if sha(source)!=source_sha or any(sha(PACKAGE/n)!=h for n,h in inputs.items())or actions!={a.name:action_fingerprint(a)for a in bpy.data.actions}:raise ValueError('Portrait preview modified saved source/Actions/canonical171')
    result=dict(source_sha256=source_sha,source_capture_rom_sha256=build['rom_sha256'],profile_sha256=sha(PACKAGE/'profile.json'),native_body_sha256=sha(PACKAGE/'character.bin'),canonical171_unchanged=True,all59_source_actions_unchanged=True,actual_source_head=[8,12],source_idle_frame=0,records=rows,original_hood_face_mask_textures_used=True,render_only_unlit_approximation=True,source_saved=False,portrait32_derivation_and_native_css_proof_pending=True,live_UI_verified=False,
        tighter_framing=dict(reference_renderer_sha256='6b96ce63e19910fb833964aefca96eb8700f7ab7e05e44ae343e8a49f8eb92fe',reference_source_view_sha256='892d280880866cb39dff235c6e7cd285724a0c0ef3535a7a57fb15213cf545b7',head_height_multiplier=1.20,head_width_multiplier=1.18,downward_head_height_shift=0.,original_two_view_study_preserved=True,source_pose_or_geometry_changed=False))
    (out/'source-portraits.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
