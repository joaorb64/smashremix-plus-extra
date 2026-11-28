"""Actual full-mesh front/side views of the recovered source and rigid33 study.

Same cameras, original packed materials and source-derived poses. No source
save, reduced mesh, native model, carrier or compatibility claim is made.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
RECOVERY = '8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
SOURCE = '92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
ATTEMPT_OUTPUT = None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def world_vertices(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    try:
        if len(mesh.vertices) != 2940 or len(mesh.polygons) != 5598:
            raise ValueError('Actual evaluated full2940/5598 source surface required')
        return [evaluated.matrix_world @ v.co for v in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def main():
    global ATTEMPT_OUTPUT, bpy, Matrix, Vector
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recovery', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pose', choices=('all', 'rest', 'body_sway', 'open_jaw', 'whisker_sway'), default='all')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recovered, output = args.recovery.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    ATTEMPT_OUTPUT = output
    import bpy
    from mathutils import Matrix, Vector
    proof_path = recovered / 'source-recovery.json'
    proof = read(proof_path)
    source = Path(proof['candidate'])
    if (sha(proof_path) != RECOVERY or sha(source) != SOURCE or not proof['pass_all']
            or not proof['source_recovery_only'] or proof['native_compatibility_accepted']
            or (proof['original_FBX_bones'], proof['original_weighted_joints'], proof['separate_provisional_runtime_joints'], proof['source_faces']) != (62,40,33,5598)):
        raise ValueError('Exact actual recovered original62/40/full5598 + separate rigid33 study required')
    plan_path = ROOT / 'artifacts/gyarados/native-plan-20261128/v1/contract.json'
    if sha(plan_path) != proof['plan_sha256']:
        raise ValueError('Actual selected source33 mapping required')
    plan = read(plan_path)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    source_rig, runtime_rig = bpy.data.objects['Armature'], bpy.data.objects['Gyarados_Runtime33Study']
    reference, runtime = bpy.data.objects['GyaradosM'], bpy.data.objects['Gyarados_Rigid33Study']
    if len(source_rig.data.bones) != 62 or len(runtime_rig.data.bones) != 33 or len(bpy.data.actions):
        raise ValueError('Actual original62/separate33 rigs and no supplied Actions required')
    for name, identity in {**proof['packed_original_PNGs'], **proof['packed_shiny_PNGs']}.items():
        image = bpy.data.images.get(name)
        if image is None or image.packed_file is None or hashlib.sha256(bytes(image.packed_file.data)).hexdigest() != identity:
            raise ValueError('Original packed normal/shiny PNG changed: ' + name)
    for obj in (reference, runtime, source_rig, runtime_rig):
        obj.hide_set(False)
    source_basis = {b.name: b.matrix_basis.copy() for b in source_rig.pose.bones}

    def assign(label):
        for bone in source_rig.pose.bones:
            bone.matrix_basis = source_basis[bone.name]
        for bone in runtime_rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()

        def rotate(name, axis, angle):
            bone = source_rig.pose.bones[name]
            direction = source_rig.matrix_world.to_3x3().inverted() @ Vector(axis)
            direction.normalize()
            pivot = bone.matrix.translation.copy()
            bone.matrix = Matrix.Translation(pivot) @ Matrix.Rotation(angle,4,direction) @ Matrix.Translation(-pivot) @ bone.matrix
            bpy.context.view_layer.update()

        if label == 'body_sway':
            for i in range(1,10):
                rotate('Tail'+str(i),(0,0,1),.06*math.sin(i*.7))
            for i in range(1,6):
                rotate('Spine'+str(i),(0,0,1),-.035*math.sin(i*.6))
        elif label == 'open_jaw':
            for name, angle in (('LowerBeak',.35), ('Tongue1',.08), ('Tongue2',.06)):
                rotate(name,(1,0,0),angle)
        elif label == 'whisker_sway':
            for side,sign in (('L',1),('R',-1)):
                for i in range(1,7):
                    rotate(side+'FeelerA'+str(i),(0,0,1),sign*.055*math.sin(i*.8))
        if label != 'rest':
            for row in plan['proposed_joints']:
                runtime_rig.pose.bones['joint_'+str(row['index']).zfill(2)].matrix = source_rig.pose.bones[row['name']].matrix.copy()
                bpy.context.view_layer.update()

    labels = ['rest','body_sway','open_jaw','whisker_sway'] if args.pose == 'all' else [args.pose]
    points, comparisons = [], []
    expected = {r['study_pose']:r for r in proof['representative_soft_vs_rigid_studies']}
    for label in labels:
        assign(label)
        soft, rigid = world_vertices(reference), world_vertices(runtime)
        errors = [(a-b).length for a,b in zip(soft,rigid)]
        maximum, rms = max(errors), math.sqrt(sum(e*e for e in errors)/len(errors))
        target = proof['rest_source_surface_maximum_error'] if label == 'rest' else expected[label]['maximum_world_source_unit_error']
        if abs(maximum-target) > 3e-5:
            raise ValueError('Actual posed source/rigid comparison differs from recovery: ' + label)
        comparisons.append(dict(pose=label, actual_evaluated_vertices=2940, maximum_world_source_unit_error=maximum, RMS_world_source_unit_error=rms))
        points.extend(soft)
        points.extend(rigid)
    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.type == 'MESH':
            obj.hide_render = True
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples = 'CPU', 4
    scene.cycles.use_denoising = scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 2
    scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.035,.045,.065,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center, extent = (low+high)/2, max(high-low)
    light_data = bpy.data.lights.new('GyaradosComparisonLight','AREA')
    light = bpy.data.objects.new('GyaradosComparisonLight',light_data)
    scene.collection.objects.link(light)
    light.location = center + Vector((2,-3,4))*extent
    light.rotation_euler = (center-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy, light.data.shape, light.data.size = 1500*extent**2, 'DISK', extent*4
    records = []
    for view, direction in (('front',Vector((0,-1,0))),('side',Vector((1,0,0)))):
        rotation = (-direction).to_track_quat('-Z','Y')
        right, up = rotation@Vector((1,0,0)), rotation@Vector((0,1,0))
        xs, ys = [(p-center).dot(right) for p in points], [(p-center).dot(up) for p in points]
        scale = max(max(xs)-min(xs),max(ys)-min(ys))*1.18
        camera_data = bpy.data.cameras.new('GyaradosComparisonCamera_'+view)
        camera = bpy.data.objects.new('GyaradosComparisonCamera_'+view,camera_data)
        scene.collection.objects.link(camera)
        camera.location, camera.rotation_euler = center+direction*extent*4, rotation.to_euler()
        camera.data.type, camera.data.ortho_scale, camera.data.clip_end = 'ORTHO', scale, extent*40
        scene.camera = camera
        for label in labels:
            assign(label)
            for subject,obj,other in (('original-soft62-40',reference,runtime),('derived-rigid33',runtime,reference)):
                obj.hide_render, other.hide_render = False, True
                path = output/(subject+'-'+label+'-'+view+'.png')
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                records.append(dict(subject=subject,pose=label,view=view,image=path.name,image_sha256=sha(path),rendered_mesh=obj.name,rendered_faces=5598,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale)))
    if sha(source) != SOURCE or len(bpy.data.actions):
        raise ValueError('Read-only source comparison changed saved source or invented Actions')
    result = dict(pass_all=True,source_sha256=SOURCE,recovery_sha256=RECOVERY,helper_sha256=sha(__file__),records=records,
        frame_count=len(records),actual_original62_40_and_derived33_full_meshes_rendered=True,
        representative_source_vs_rigid=comparisons,source_saved=False,native_model_exported=False,native_compatibility_accepted=False,
        boundaries=['Original packed source surfaces and all5598 faces rendered under identical cameras/light; no bounds-only proxy.',
            'Actual posed error remains in source-world units; native giant scale/carrier/cache/resource fit is not established.',
            'Original reference62/40 skin and PNGs stay serialized unchanged; provisional rigid33 still has known32/MIN9/cache and texture-memory gates.',
            'No source-game animations, reduced mesh, native/GPU/VI/gameplay or installed fighter acceptance.'])
    (output/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(pass_all=True,actual_full_mesh_frames=len(records),source_saved=False,native_compatible=False)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:
            (ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
