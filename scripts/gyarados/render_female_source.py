"""Female own source/rigid or later neutral-fit front/side normal/shiny views.

All source pixels and UVs are female DAE bindings. Source and fitted stages
require separate actual receipts; this CPU preview never accepts native/GPU.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.female_source_data import sha,digest,need


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);p.add_argument('--stage',choices=('source','fit'),required=True);p.add_argument('--proof-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,stage=a.stage,source_saved=False,records=[],native_GPU_or_gameplay_accepted=False)
    def save():(out/'female-preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        import bpy
        from mathutils import Vector
        from scripts.gyarados.recover_female_source import mesh_record,bone_record
        from scripts.render_action_preview import use_native_unlit_surfaces
        path=a.study/('female-source-recovery.json'if a.stage=='source'else'female-native-fit-study.json');proof=json.loads(path.read_bytes());need(re.fullmatch('[0-9a-f]{64}',a.proof_sha256 or '')is not None and sha(path)==a.proof_sha256,'Actual completed stage receipt SHA required')
        if a.stage=='source':
            need(proof['pass_all']and proof['source_recovery_only']and not proof['native_compatibility_accepted'],'Actual female source recovery required');subjects={'source':'GyaradosF','rigid-study':'GyaradosF_RigidStudy'};recovery=proof
        else:
            need(proof['pass_neutral_study']and not proof['native_cache_or_File_pass']and not proof['functional_fighter'],'Actual separately measured female neutral fit required');subjects={'fit-study':'GyaradosF_GiantFitStudy'};recovery_path=Path(proof['actual_recovery_path']);need(sha(recovery_path)==proof['actual_recovery_sha256'],'Original female source receipt changed');recovery=json.loads(recovery_path.read_bytes())
        candidate=Path(proof['candidate']);need(sha(candidate)==proof['candidate_sha256'],'Actual female source/candidate bytes changed');bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        need(digest(mesh_record(bpy.data.objects['GyaradosF']))==recovery['original_full_mesh_digest']and digest(bone_record(bpy.data.objects['GyaradosF_SourceRig']))==recovery['original_full_bones_digest'],'Preserved original female source records changed')
        for name,h in recovery['source_original_normal_shiny_PNGs'].items():need(bpy.data.images[name].packed_file and __import__('hashlib').sha256(bytes(bpy.data.images[name].packed_file.data)).hexdigest()==h,'Original female packed source pixel bytes changed')
        meshes=[bpy.data.objects[n]for n in subjects.values()];scene=bpy.context.scene
        for o in list(scene.objects):
            if o.type in('CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
        for o in scene.objects:
            if o.type in('MESH','ARMATURE'):o.hide_render=True;o.hide_set(False)
        # All8 original shader materials receive the same unlit preview path.
        # Swap source-bound palette only in memory; never save the scene.
        all_materials=[bpy.data.materials[n]for row in recovery['source_scene_materials'].values()for n in row.values()]
        holder=bpy.data.meshes.new('Preview_only_material_holder');holder_obj=bpy.data.objects.new('Preview_only_material_holder',holder);scene.collection.objects.link(holder_obj)
        for m in all_materials:holder.materials.append(m)
        use_native_unlit_surfaces([holder_obj]);scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=2;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=640;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
        if scene.world is None:scene.world=bpy.data.worlds.new('FemalePreviewWorld')
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
        points=[o.matrix_world@Vector(c)for o in meshes for c in o.bound_box];low=Vector(tuple(min(p[i]for p in points)for i in range(3)));high=Vector(tuple(max(p[i]for p in points)for i in range(3)));center=(low+high)/2
        bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.clip_end=max(high-low)*50;scene.camera=camera
        symbols=list(recovery['source_scene_materials'])
        for view,direction in(('front',Vector((0,-1,0))),('side',Vector((1,0,0)))):
            rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[(p-center).dot(right)for p in points];ys=[(p-center).dot(up)for p in points];camera.data.ortho_scale=max(max(xs)-min(xs),(max(ys)-min(ys))*640/512)*1.15;camera.location=center+direction*max(high-low)*6;camera.rotation_euler=rotation.to_euler()
            for subject,name in subjects.items():
                actor=bpy.data.objects[name]
                for o in meshes:o.hide_render=o!=actor
                for costume in('normal','shiny'):
                    for i,symbol in enumerate(symbols):actor.data.materials[i]=bpy.data.materials[recovery['source_scene_materials'][symbol][costume]]
                    target=out/(subject+'-'+costume+'-'+view+'.png');scene.render.filepath=str(target);bpy.ops.render.render(write_still=True);result['records'].append(dict(subject=subject,costume=costume,view=view,image=target.name,sha256=sha(target),female_original_UVP_and_source_PNG=True));save()
        need(len(result['records'])==(8 if a.stage=='source'else 4)and sha(candidate)==proof['candidate_sha256'],'Complete female original normal/shiny front+side views/read-only source required')
        result.update(pass_all=True,candidate_sha256=sha(candidate),stage_proof_sha256=a.proof_sha256,helper_sha256=sha(__file__),female_source_counts={k:recovery[k]for k in('source_vertices','source_faces','source_visual_bones','source_positive_weighted_bones')},original_PNGs=recovery['source_original_normal_shiny_PNGs'],boundaries=['Actual female source/rigid or separately gated neutral-fit geometry, CPU unlit source-filter preview only','Original female normal/shiny diffuse pixels and own UVs; no male runtime palette/tile/ST binding','No native2 moving-surface/cache/File/constructor/ROM/GPU or female gameplay acceptance']);save()
    except BaseException:result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
