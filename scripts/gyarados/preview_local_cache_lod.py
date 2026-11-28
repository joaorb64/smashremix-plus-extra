"""Read-only original/soft-LOD/rigid-LOD views after an actual local study.

All48 views use original normal/shiny pixels and identical family cameras.
These source deformation views do not establish an emitted native cache,
tile/filter seam, resource budget, continuous motion or GPU acceptance.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
RECOVERY='8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
SOURCE='92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
LOD_HELPER='aa0bac5908186c41bd387e8c684906f8dce17282565a0e487af5df7977b65fd6'
ATTEMPT_OUTPUT=None
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--recovery',type=Path,required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--study-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);ATTEMPT_OUTPUT=out
    import bpy
    from mathutils import Matrix,Vector
    from scripts.gyarados.recover_source_rig import mesh_record,bone_record
    recovered=read(a.recovery/'source-recovery.json');proof_path=a.study/'local-cache-lod.json';proof=read(proof_path);source=Path(recovered['candidate']);candidate=Path(proof['candidate'])
    if re.fullmatch('[0-9a-f]{64}',a.study_sha256)is None or sha(proof_path)!=a.study_sha256 or not proof['pass_all']or proof['helper_sha256']!=LOD_HELPER or not proof['source_study_only']or proof['accepted_native_fit']or not proof['full_original62_40_5598_UVs_weights_pixels_untouched']or sha(candidate)!=proof['candidate_sha256']or sha(a.recovery/'source-recovery.json')!=RECOVERY or sha(source)!=SOURCE:raise ValueError('Actual passed reversible local LOD proof plus untouched recovered original required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);original_mesh=mesh_record(bpy.data.objects['GyaradosM']);original_bones=bone_record(bpy.data.objects['Armature'])
    plan_path=ROOT/'artifacts/gyarados/native-plan-20261128/v1/contract.json'
    if sha(plan_path)!=recovered['plan_sha256']:raise ValueError('Actual source-derived33 mapping changed')
    plan=read(plan_path);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);reference=bpy.data.objects['GyaradosM'];source_rig=bpy.data.objects['Armature'];runtime_rig=bpy.data.objects['Gyarados_Runtime33Study'];soft=bpy.data.objects[proof['derived_soft_mesh']];rigid=bpy.data.objects[proof['derived_rigid_mesh']]
    if mesh_record(reference)!=original_mesh or bone_record(source_rig)!=original_bones or len(runtime_rig.data.bones)!=33 or len(bpy.data.actions)or len(reference.data.polygons)!=5598 or any(len(o.data.polygons)!=proof['derived_faces']for o in(soft,rigid)):raise ValueError('Actual source original62/40/5598 or declared local surfaces changed')
    for name,h in{**recovered['packed_original_PNGs'],**recovered['packed_shiny_PNGs']}.items():
        image=bpy.data.images[name]
        if image.packed_file is None or hashlib.sha256(bytes(image.packed_file.data)).hexdigest()!=h:raise ValueError('Original packed costume pixels changed')
    region={'Map #28':'BodyA1','Map #26':'BodyB1','Map #27':'Eye1','Map #29':'Iris1','Map #29.002':'Iris1'};links=[];seen=set()
    for obj in(reference,soft,rigid):
        obj.hide_set(False)
        for material in obj.data.materials:
            for node in material.node_tree.nodes if material and material.use_nodes else []:
                if node.type=='TEX_IMAGE'and node.image and node.as_pointer()not in seen:
                    if node.image.name not in region:raise ValueError('Unattributed original source shader')
                    links.append((node,node.image,region[node.image.name]));seen.add(node.as_pointer())
    basis={b.name:b.matrix_basis.copy()for b in source_rig.pose.bones}
    def pose(label):
        for b in source_rig.pose.bones:b.matrix_basis=basis[b.name]
        for b in runtime_rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        def rotate(name,axis,angle):
            b=source_rig.pose.bones[name];axis=source_rig.matrix_world.to_3x3().inverted()@Vector(axis);axis.normalize();pivot=b.matrix.translation.copy();b.matrix=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-pivot)@b.matrix;bpy.context.view_layer.update()
        if label=='body_sway':
            for i in range(1,10):rotate('Tail'+str(i),(0,0,1),.06*math.sin(i*.7))
            for i in range(1,6):rotate('Spine'+str(i),(0,0,1),-.035*math.sin(i*.6))
        elif label=='open_jaw':
            for n,v in(('LowerBeak',.35),('Tongue1',.08),('Tongue2',.06)):rotate(n,(1,0,0),v)
        elif label=='whisker_sway':
            for side,sign in(('L',1),('R',-1)):
                for i in range(1,7):rotate(side+'FeelerA'+str(i),(0,0,1),sign*.055*math.sin(i*.8))
        if label!='rest':
            for row in plan['proposed_joints']:runtime_rig.pose.bones['joint_'+str(row['index']).zfill(2)].matrix=source_rig.pose.bones[row['name']].matrix.copy();bpy.context.view_layer.update()
    subjects={'original-soft62-40':reference,'derived-soft-localLOD':soft,'derived-rigid33-localLOD':rigid};labels=('rest','body_sway','open_jaw','whisker_sway');points=[]
    for label in labels:
        pose(label)
        for obj in subjects.values():
            e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh()
            try:
                if len(mesh.polygons)!=len(obj.data.polygons):raise ValueError('Evaluated study topology changed')
                points.extend(e.matrix_world@v.co for v in mesh.vertices)
            finally:e.to_mesh_clear()
    scene=bpy.context.scene
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        elif obj.type=='MESH':obj.hide_render=True
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.035,.045,.065,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
    low=Vector(tuple(min(p[i]for p in points)for i in range(3)));high=Vector(tuple(max(p[i]for p in points)for i in range(3)));center=(low+high)/2;extent=max(high-low);ld=bpy.data.lights.new('GyaradosLocalLODLight','AREA');light=bpy.data.objects.new(ld.name,ld);scene.collection.objects.link(light);light.location=center+Vector((2,-3,4))*extent;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler();ld.energy,ld.shape,ld.size=1500*extent**2,'DISK',extent*4;records=[]
    for view,direction in(('front',Vector((0,-1,0))),('side',Vector((1,0,0)))):
        rotation=(-direction).to_track_quat('-Z','Y');right,up=rotation@Vector((1,0,0)),rotation@Vector((0,1,0));xs=[(p-center).dot(right)for p in points];ys=[(p-center).dot(up)for p in points];scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.18;cd=bpy.data.cameras.new('GyaradosLocalLODCamera_'+view);camera=bpy.data.objects.new(cd.name,cd);scene.collection.objects.link(camera);camera.location=center+direction*extent*4;camera.rotation_euler=rotation.to_euler();cd.type,cd.ortho_scale,cd.clip_end='ORTHO',scale,extent*40;scene.camera=camera
        for label in labels:
            pose(label)
            for costume in('normal','shiny'):
                for node,image,name in links:node.image=image if costume=='normal'else bpy.data.images['Gyarados_ShinySource_pm0130_00_'+name+'.png']
                for subject,obj in subjects.items():
                    for other in subjects.values():other.hide_render=other!=obj
                    path=out/(subject+'-'+costume+'-'+label+'-'+view+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);records.append(dict(subject=subject,costume=costume,pose=label,view=view,image=path.name,image_sha256=sha(path),actual_rendered_faces=len(obj.data.polygons),camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale)))
    if sha(source)!=SOURCE or sha(candidate)!=proof['candidate_sha256']or len(records)!=48:raise ValueError('Read-only complete48 original/soft/rigid/costume comparisons required')
    result=dict(pass_all=True,helper_sha256=sha(__file__),source_sha256=SOURCE,local_LOD_source_sha256=proof['candidate_sha256'],local_LOD_receipt_sha256=a.study_sha256,records=records,frame_count=48,original62_40_5598_UVs_weights_pixels_serialized_unchanged=True,original_and_derived_all_four_pose_full_surfaces_rendered=True,actual_native_cache_or_tile_filter_seams_verified=False,visual_reduction_accepted=False,continuous_motion_native_scale_resources_GPU_gameplay_pending=True,source_saved=False)
    (out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,actual_source_surface_frames=48,native_fit_accepted=False)))


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
