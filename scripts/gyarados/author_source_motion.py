"""Fresh original Idle/slither source62 takes and separate rigid33 comparison.

Preserves all supplied source, UVs, weights, colors and the unanimated recovered
reference. No native clip, borrowed body, package edit or adoption is produced.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gyarados import source_motion as S


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recovery', type=Path, required=True)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recovery_dir, plan_path, output = a.recovery.resolve(), a.plan.resolve(), a.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='gyarados-original-Idle-slither-full-source-motion-study-v1',
        pass_source_author=False, native_animation_exported=False, native_scale_bound_accepted=False,
        native_compatibility_accepted=False, installed=False)
    def save():
        (output / 'authoring.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        import bpy
        from mathutils import Matrix, Vector
        from scripts.gyarados.recover_source_rig import mesh_record, bone_record
        recovery_path = recovery_dir / 'source-recovery.json'
        recovery, plan = S.read(recovery_path), S.read(plan_path)
        S.need(S.sha(recovery_path) == S.RECOVERY and S.sha(recovery['candidate']) == S.SOURCE and
               S.sha(plan_path) == S.PLAN, 'Actual recovered source62/40/full5598/selected33 required')
        # Preserve every acquired ordinary male/female source and source PNG.
        supplied = ROOT / 'artifacts/giants/supplied-20261127/Gyarados'
        S.need(S.sha(supplied / 'inventory.json') == S.INVENTORY, 'Exact acquired ordinary source inventory required')
        inventory = S.read(supplied / 'inventory.json')
        supplied_files = {str(supplied / 'original' / row['path']): row['sha256'] for row in inventory['files']}
        S.need(all(S.sha(n) == h for n, h in supplied_files.items()), 'Actual supplied source inventory changed')
        bpy.ops.wm.open_mainfile(filepath=str(Path(recovery['candidate']).resolve()), load_ui=False)
        S.verify_source(bpy, recovery, plan)
        S.need(not bpy.data.actions, 'Recovered source unexpectedly contains Actions; do not overwrite')
        original = S.original_records(bpy)
        pixels = S.image_records(bpy)
        pairs = {'soft62': ('Armature', 'GyaradosM'), 'rigid33': ('Gyarados_Runtime33Study', 'Gyarados_Rigid33Study')}
        for subject, (rig_name, mesh_name) in pairs.items():
            base_rig, base_mesh = bpy.data.objects[rig_name], bpy.data.objects[mesh_name]
            S.need(not base_rig.constraints and not any(b.constraints for b in base_rig.pose.bones),
                   'Actual source contains constraints needing an explicit own-source policy')
            rig = base_rig.copy()
            rig.data = base_rig.data.copy()
            rig.name = S.SUBJECTS[subject]['rig']
            bpy.context.scene.collection.objects.link(rig)
            rig.animation_data_clear()
            rig.matrix_world = base_rig.matrix_world.copy()
            actor = base_mesh.copy()
            actor.data = base_mesh.data.copy()
            actor.name = S.SUBJECTS[subject]['mesh']
            bpy.context.scene.collection.objects.link(actor)
            actor.parent = rig
            actor.matrix_world = base_mesh.matrix_world.copy()
            for modifier in actor.modifiers:
                if modifier.type == 'ARMATURE':
                    S.need(modifier.object == base_rig, 'Foreign original skin modifier')
                    modifier.object = rig
            rig.hide_set(False)
            actor.hide_set(False)
            bpy.context.view_layer.update()
            S.need(mesh_record(actor) == mesh_record(base_mesh) and bone_record(rig) == bone_record(base_rig),
                   'New motion copy changed source ancestry/weights/UVs/positions')
            S.need(max((Vector(x) - Vector(y)).length for x, y in
                zip(S.vertices(bpy, actor), S.vertices(bpy, base_mesh))) <= .0002,
                'Actual new motion copy differs from recovered rest surface')
        soft = bpy.data.objects[S.SUBJECTS['soft62']['rig']]
        rigid = bpy.data.objects[S.SUBJECTS['rigid33']['rig']]
        source_order = sorted(soft.pose.bones, key=lambda b: len(b.parent_recursive))
        rest = {b.name: b.matrix.copy() for b in source_order}
        local = {b.name: rest[b.name] if b.parent is None else rest[b.parent.name].inverted() @ rest[b.name]
            for b in source_order}
        axis = soft.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))
        axis.normalize()
        bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = 60, 1.
        for slot, clip in S.CLIPS.items():
            for subject, rig in [('soft62', soft), ('rigid33', rigid)]:
                action = bpy.data.actions.new(S.action_name(subject, slot))
                action.use_fake_user = True
                action['provenance'] = 'Original source-pivot Gyarados yaw-wave study; no supplied/donor animation'
                action['duration_ticks'] = clip['duration']
                action['source_rig_bones'] = 62 if subject == 'soft62' else 33
                action['native_exported'] = False
                rig.animation_data_create()
                rig.animation_data.action = action
            previous = {'soft62': {}, 'rigid33': {}}
            for tick in range(clip['duration'] + 1):
                targets = {}
                angles = S.angles(slot, tick)
                for bone in source_order:
                    target = local[bone.name].copy() if bone.parent is None else targets[bone.parent.name] @ local[bone.name]
                    if bone.name in angles:
                        pivot = target.translation.copy()
                        target = Matrix.Translation(pivot) @ Matrix.Rotation(angles[bone.name], 4, axis) @ Matrix.Translation(-pivot) @ target
                    targets[bone.name] = target
                for bone in source_order:
                    kwargs = {} if bone.parent is None else dict(parent_matrix=targets[bone.parent.name],
                        parent_matrix_local=bone.parent.bone.matrix_local)
                    bone.rotation_mode = 'QUATERNION'
                    bone.matrix_basis = bone.bone.convert_local_to_pose(targets[bone.name], bone.bone.matrix_local, invert=True, **kwargs)
                    if bone.name in previous['soft62'] and bone.rotation_quaternion.dot(previous['soft62'][bone.name]) < 0:
                        bone.rotation_quaternion.negate()
                    previous['soft62'][bone.name] = bone.rotation_quaternion.copy()
                    for field in ('location', 'rotation_quaternion', 'scale'):
                        bone.keyframe_insert(field, frame=tick, group=bone.name)
                bpy.context.view_layer.update()
                # Bake the ACTUAL evaluated selected source frame; original62
                # parents, including folds, determine this separate rigid fit.
                desired = {row['index']: rigid.matrix_world.inverted() @ soft.matrix_world @ soft.pose.bones[row['name']].matrix
                    for row in plan['proposed_joints']}
                for row in plan['proposed_joints']:
                    bone = rigid.pose.bones['joint_' + str(row['index']).zfill(2)]
                    parent = row['parent']
                    kwargs = {} if parent is None else dict(parent_matrix=desired[parent],
                        parent_matrix_local=bone.parent.bone.matrix_local)
                    bone.rotation_mode = 'QUATERNION'
                    bone.matrix_basis = bone.bone.convert_local_to_pose(desired[row['index']], bone.bone.matrix_local, invert=True, **kwargs)
                    if bone.name in previous['rigid33'] and bone.rotation_quaternion.dot(previous['rigid33'][bone.name]) < 0:
                        bone.rotation_quaternion.negate()
                    previous['rigid33'][bone.name] = bone.rotation_quaternion.copy()
                    for field in ('location', 'rotation_quaternion', 'scale'):
                        bone.keyframe_insert(field, frame=tick, group=bone.name)
                bpy.context.view_layer.update()
            for subject in S.SUBJECTS:
                action = bpy.data.actions[S.action_name(subject, slot)]
                for curve in S.curves(action):
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
                action.pose_markers.new('LOOP').frame = clip['duration']
        for subject in S.SUBJECTS:
            S.assign(bpy, subject, 'IDLE')
            bpy.data.objects[S.SUBJECTS[subject]['mesh']].hide_render = True
            bpy.data.objects[S.SUBJECTS[subject]['mesh']].hide_set(True)
            bpy.data.objects[S.SUBJECTS[subject]['rig']].hide_set(True)
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()
        S.need(S.original_records(bpy) == original and S.image_records(bpy) == pixels,
               'Author changed recovered62/40/33 references or source normal/shiny pixels')
        actions = S.actions_record(bpy)
        candidate = output / 'gyarados-original-Idle-slither-source-CANDIDATE.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        S.need(S.original_records(bpy) == original and S.image_records(bpy) == pixels and
               S.actions_record(bpy) == actions and len(actions) == 4,
               'Saved/read-back source study changed original assets or four new takes')
        S.need(S.sha(recovery['candidate']) == S.SOURCE and all(S.sha(n) == h for n, h in supplied_files.items()),
               'Source author changed supplied/recovered inputs')
        result.update(pass_source_author=True, candidate=str(candidate), candidate_sha256=S.sha(candidate),
            helper_sha256=S.sha(__file__), support_helper_sha256=S.sha(S.__file__), recovery_sha256=S.RECOVERY,
            original_scene_sha256=S.SOURCE, plan_sha256=S.PLAN, original_records_sha256=S.digest(original),
            all_original_packed_images=pixels, all_Actions=actions, subjects=S.SUBJECTS, clips=S.CLIPS,
            supplied_files_RAW=supplied_files, male_source_selected=True,
            female_source_files_untouched_and_own_UV_recovery_pending=True,
            normal_and_shiny_original_pixels_exact=True, source_faces=5598, source_vertices=2940,
            source62_40_and_provisional33_distinct=True, original_owner_assignment_unchanged=True,
            defaults=dict(original_Idle96=True, original_in_place_ground_slither64=True,
                source_vertical_yaw_only=True, source_belly_contact_intended_sliding=True,
                root_translation_and_game_speed_unspecified=True, supplied_open_mouth_geometry_retained=True),
            source_quarter_ancestry_ground_loop_and_scaled_full_surface_checks_pending=True)
        save()
        print(json.dumps(dict(pass_source_author=True, new_source_Actions=4, native_exported=False, installed=False)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc()
        (output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()
