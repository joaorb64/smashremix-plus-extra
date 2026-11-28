"""Preserve full source40 skin and prepare a separate editable33-joint study.

No native model/motion export or compatibility claim. The provisional rigid
owners come from aggregated actual FBX weights; known cache limits remain a
gate. Original normal/shiny pixels, source geometry, UVs and full rig survive.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
ATTEMPT_OUTPUT = None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mesh_record(obj):
    mesh = obj.data
    return dict(vertices=[list(v.co) for v in mesh.vertices],
        faces=[(list(p.vertices),p.material_index) for p in mesh.polygons],
        UVs={u.name:[list(v.uv) for v in u.data] for u in mesh.uv_layers},
        weights=[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in mesh.vertices],
        material_names=[m.name for m in mesh.materials], object_world=[list(r) for r in obj.matrix_world])


def bone_record(rig):
    return {b.name:dict(parent=b.parent.name if b.parent else None,matrix=[list(r) for r in b.matrix_local],
                       head=list(b.head_local),tail=list(b.tail_local),deform=b.use_deform) for b in rig.data.bones}


def world_vertices(obj):
    graph = bpy.context.evaluated_depsgraph_get(); evaluated = obj.evaluated_get(graph); mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world@v.co for v in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def main():
    global ATTEMPT_OUTPUT, bpy, Matrix, Vector
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(); p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True); p.add_argument('--render-rest',action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:]); plan_path, output = a.plan.resolve(), a.output.resolve()
    if output.exists(): raise FileExistsError('Fresh source-rig study required')
    output.mkdir(parents=True); ATTEMPT_OUTPUT=output
    # Keep Blender imports inside the owned attempt so
    # Windows child stdout loss cannot erase an early import exception.
    (output/'attempt.json').write_text(json.dumps(dict(helper_sha256=sha(__file__),phase='before Blender/mathutils imports',source_recovery_passed=False),indent=2)+'\n',encoding='utf-8',newline='\n')
    import bpy
    from mathutils import Matrix, Vector
    plan=json.loads(plan_path.read_bytes())
    base=ROOT/'artifacts/giants/supplied-20261127/Gyarados'; source=base/'source-views-v1/source-inspection.blend'
    if sha(source)!=plan['source_scene_sha256'] or plan['proposed_body_joints']!=33: raise ValueError('Exact full-source scene/33 proposal required')
    original_sha=sha(source); bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    source_rig=bpy.data.objects['Armature']; original=bpy.data.objects['GyaradosM']
    if len(source_rig.data.bones)!=62 or len(original.data.vertices)!=2940 or len(original.data.polygons)!=5598 or len(bpy.data.actions): raise ValueError('Actual62-bone/40-skin/5598face original source required')
    original_mesh=mesh_record(original); original_bones=bone_record(source_rig)
    original_basis={b.name:b.matrix_basis.copy() for b in source_rig.pose.bones}
    original_materials=[m.name for m in bpy.data.materials]
    packed_original={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
    rows=plan['proposed_joints']; wanted={r['name'] for r in rows}
    actual_bone_names=set(source_rig.data.bones.keys())
    (output/'source-bone-names.json').write_text(json.dumps(dict(actual62_names=sorted(actual_bone_names),selected33_names=sorted(wanted),missing_selected_names=sorted(wanted-actual_bone_names)),indent=2)+'\n',encoding='utf-8',newline='\n')
    if not wanted<=actual_bone_names: raise ValueError('Selected actual source bone names are absent: '+str(sorted(wanted-actual_bone_names)))
    armature=bpy.data.armatures.new('Gyarados_Runtime33Study_Armature')
    rig=bpy.data.objects.new('Gyarados_Runtime33Study',armature);bpy.context.scene.collection.objects.link(rig)
    rig.matrix_world=source_rig.matrix_world.copy();bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for row in rows:
        bone=armature.edit_bones.new('joint_'+str(row['index']).zfill(2))
        old=source_rig.data.bones[row['name']];bone.head=old.head_local;bone.tail=old.tail_local
        bone.matrix=old.matrix_local.copy();bone.length=old.length
    for row in rows:
        bone=armature.edit_bones['joint_'+str(row['index']).zfill(2)]
        if row['parent'] is not None:bone.parent=armature.edit_bones['joint_'+str(row['parent']).zfill(2)]
        bone.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT')
    for row in rows:
        bone=rig.data.bones['joint_'+str(row['index']).zfill(2)]
        bone['gyarados_source_bone']=row['name'];bone['proposed_engine_joint']=row['engine_joint']
    actor=original.copy();actor.data=original.data.copy();actor.name='Gyarados_Rigid33Study'
    bpy.context.scene.collection.objects.link(actor);actor.parent=rig;actor.matrix_world=original.matrix_world.copy()
    for modifier in actor.modifiers:
        if modifier.type=='ARMATURE':modifier.object=rig;modifier.use_deform_preserve_volume=False
    actor.vertex_groups.clear();groups={r['index']:actor.vertex_groups.new(name='joint_'+str(r['index']).zfill(2)) for r in rows}
    native={r['name']:r['index'] for r in rows};fold=plan['proposed_secondary_bone_folds'];owners=[];aggregated=[]
    for i,weights in enumerate(original_mesh['weights']):
        mapped=defaultdict(float)
        for name,weight in weights:
            if weight>1e-6:mapped[native[fold.get(name,name)]]+=weight
        if abs(sum(mapped.values())-1)>.001:raise ValueError('Actual original source skin row is not unit weighted')
        owner=max(mapped,key=lambda j:(mapped[j],-j));groups[owner].add([i],1.,'REPLACE');owners.append(owner);aggregated.append(dict(mapped))
    bpy.context.view_layer.update()
    original_rest=world_vertices(original);rigid_rest=world_vertices(actor)
    rest_error=max((a-b).length for a,b in zip(original_rest,rigid_rest))
    if rest_error>.0002:raise ValueError('Separate runtime33 rest study changed actual source surface: '+str(rest_error))
    if original_mesh['vertices']!=[list(v.co) for v in actor.data.vertices] or original_mesh['faces']!=[(list(p.vertices),p.material_index) for p in actor.data.polygons] or original_mesh['UVs']!={u.name:[list(v.uv) for v in u.data] for u in actor.data.uv_layers}:raise ValueError('Runtime study changed original positions/5598faces/UVs')
    comparison=[]
    def reset():
        for bone in source_rig.pose.bones:bone.matrix_basis=original_basis[bone.name]
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
    def world_rotate(name,axis,angle):
        bone=source_rig.pose.bones[name];axis=source_rig.matrix_world.to_3x3().inverted()@Vector(axis);axis.normalize();pivot=bone.matrix.translation.copy()
        bone.matrix=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-pivot)@bone.matrix
        bpy.context.view_layer.update()
    for label in ('body_sway','open_jaw','whisker_sway'):
        reset()
        if label=='body_sway':
            for i in range(1,10):world_rotate('Tail'+str(i),(0,0,1),.06*math.sin(i*.7))
            for i in range(1,6):world_rotate('Spine'+str(i),(0,0,1),-.035*math.sin(i*.6))
        elif label=='open_jaw':
            world_rotate('LowerBeak',(1,0,0),.35);world_rotate('Tongue1',(1,0,0),.08);world_rotate('Tongue2',(1,0,0),.06)
        else:
            for side,sign in [('L',1),('R',-1)]:
                for i in range(1,7):world_rotate(side+'FeelerA'+str(i),(0,0,1),sign*.055*math.sin(i*.8))
        # Selected world matrices come from the ACTUAL original source rig.
        # Native-study parenting never substitutes another character's motion.
        for row in rows:
            rig.pose.bones['joint_'+str(row['index']).zfill(2)].matrix=source_rig.pose.bones[row['name']].matrix.copy()
            bpy.context.view_layer.update()
        soft=world_vertices(original);rigid=world_vertices(actor);errors=[(a-b).length for a,b in zip(soft,rigid)]
        comparison.append(dict(study_pose=label,vertices=len(errors),maximum_world_source_unit_error=max(errors),
            RMS_world_source_unit_error=math.sqrt(sum(e*e for e in errors)/len(errors)),
            worst_source_vertex=errors.index(max(errors)),native_scale_not_applied=True,
            pose_is_original_design_study_not_supplied_animation=True))
    reset()
    # Preserve the supplied shiny counterparts as original packed source PNGs;
    # no reduced, recolored, or palette-quantized export textures are made here.
    shiny={}
    for name in ('pm0130_00_BodyA1.png','pm0130_00_BodyB1.png','pm0130_00_Eye1.png','pm0130_00_Iris1.png'):
        path=base/'original/Pokemon XY/Gyarados/images_shiny'/name
        image=bpy.data.images.load(str(path),check_existing=False);image.name='Gyarados_ShinySource_'+name;image.pack();image.use_fake_user=True
        if hashlib.sha256(bytes(image.packed_file.data)).hexdigest()!=sha(path):raise ValueError('Original shiny PNG bytes changed during packing')
        shiny[image.name]=sha(path)
    if mesh_record(original)!=original_mesh or bone_record(source_rig)!=original_bones or any(hashlib.sha256(bytes(bpy.data.images[n].packed_file.data)).hexdigest()!=h for n,h in packed_original.items()):raise ValueError('Full original source skin/rig/pixels changed')
    original.hide_render=True;original.hide_set(True);source_rig.hide_set(True)
    candidate=output/'gyarados-source-native33-study.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
    if mesh_record(bpy.data.objects['GyaradosM'])!=original_mesh or bone_record(bpy.data.objects['Armature'])!=original_bones:raise ValueError('Saved source reference did not retain original skin/rig/surface')
    if len(bpy.data.objects['Gyarados_Runtime33Study'].data.bones)!=33 or len(bpy.data.objects['Gyarados_Rigid33Study'].data.polygons)!=5598 or len(bpy.data.actions):raise ValueError('Saved provisional33 study lost source topology or invented Actions')
    result=dict(pass_all=True,source_recovery_only=True,native_compatibility_accepted=False,
        source_scene_sha256=original_sha,plan_sha256=sha(plan_path),helper_sha256=sha(__file__),
        candidate=str(candidate),candidate_sha256=sha(candidate),original_FBX_bones=62,original_weighted_joints=40,
        source_vertices=2940,source_faces=5598,original_skin_weights_UVs_positions_normal_pixels_exact=True,
        separate_provisional_runtime_joints=33,proposed_folded_secondary_bones=fold,
        actual_runtime_owner_histogram=dict(Counter(owners)),actual_source_aggregated_weights=aggregated,
        rest_source_surface_maximum_error=rest_error,representative_soft_vs_rigid_studies=comparison,
        original_materials=original_materials,packed_original_PNGs=packed_original,packed_shiny_PNGs=shiny,
        original_source_not_saved=True,native_cache_pressure_and_posed_visual_acceptance_pending=True,
        native_model_exported=False,native_animation_exported=False,installed=False,gameplay_acceptance=False)
    if a.render_rest:
        from scripts.giants.render_supplied_source import render_views
        result['rest_views']=render_views(output,[bpy.data.objects['Gyarados_Rigid33Study']])
    if sha(source)!=original_sha:raise ValueError('Source recovery changed existing inspection scene')
    (output/'source-recovery.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(pass_all=True,source_recovery_only=True,original_source_joints=40,provisional_runtime_joints=33,
                         rest_error=rest_error,posed_studies=comparison,native_compatibility_accepted=False)))


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:
            (ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
