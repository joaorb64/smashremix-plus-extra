"""Append a finite DTilt take that joins the actual owned CrouchWait.

Runs only after the separate planted879 and source-derived11-box study pass.
All24 prior Actions remain references. The old active12..17 source segment is
copied without leg solving or Euler reconstruction; binding stays withheld
until the new145-quarter source/native/physical and visual gates pass.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.source_contract import PACKAGE, sha, scene_fingerprint, action_fingerprint, curves
from scripts.mises.pose import copy_pose, apply_pose, blend
from scripts.mises.crouch_pose import CrouchPosing
from scripts.mises.attack_data import ATTACKS
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks

ORIGINAL17 = 'cab5be59a18f7df678cddbb1787a1029b02a69f9e621b0ac041c79a2906302c2'


def smooth(t):
    return t * t * (3 - 2 * t)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-study', type=Path, required=True)
    parser.add_argument('--source-sha256', required=True)
    parser.add_argument('--cubic-study', type=Path, required=True)
    parser.add_argument('--cubic-report-sha256', required=True)
    parser.add_argument('--body-study', type=Path, required=True)
    parser.add_argument('--body-report-sha256', required=True)
    parser.add_argument('--crouch-study', type=Path, required=True)
    parser.add_argument('--original-attack-study', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    a = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='mises-appended25-owned-CrouchWait-DTilt-source-v1',
                  saved_readback_passed=False, installed=False, DTilt_binding_withheld=True)

    def save():
        (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    try:
        author = json.loads((a.source_study / 'authoring.json').read_text())
        source = Path(author['candidate'])
        if (sha(source) != a.source_sha256 or author['candidate_sha256'] != a.source_sha256 or
                author['schema'] != 'mises-appended7-measured-planted-source-study-v1' or
                not author['saved_readback_passed'] or author['total_editable_Actions'] != 24 or
                author['original17_source_sha256'] != ORIGINAL17):
            raise ValueError('Exact actual saved planted24 source required')
        proof_path = a.cubic_study / 'source-packed-quarter.json'
        proof = json.loads(proof_path.read_text())
        if (sha(proof_path) != a.cubic_report_sha256 or proof['candidate_sha256'] != a.source_sha256 or
                not proof['fitting_completed'] or not proof['pass_codec_geometry'] or
                len(proof['quarter_poses']) != 879 or proof['maximum']['foot_drift'] > 2 or
                proof['minimum']['body_floor_delta'] < -2 or proof['minimum']['active_book_sphere_margin'] < 0):
            raise ValueError('Actual planted879 codec/support/book pass required')
        body_path = a.body_study / 'body-hurtboxes.json'
        body = json.loads(body_path.read_text())
        if (sha(body_path) != a.body_report_sha256 or not body['pass_all'] or
                body['candidate_source_sha256'] != a.source_sha256 or
                body['full879_report_sha256'] != a.cubic_report_sha256 or
                body['actual_pose_rows'] != 1267 or len(body['new_boxes']) != 11 or
                sha(a.body_study / 'main.bin') != body['candidate_main_sha256']):
            raise ValueError('Actual same-source1267 regional11-box pass required')
        crouch = json.loads((a.crouch_study / 'authoring.json').read_text())
        if (crouch['candidate_sha256'] != ORIGINAL17 or not crouch['saved_readback_passed'] or
                sha(a.crouch_study / 'mises-crouch.blend') != ORIGINAL17):
            raise ValueError('Actual owned17 CrouchWait reference required')
        before = author['complete_package_RAW_before']
        if len(before) != 27 or any(sha(PACKAGE / n) != h for n, h in before.items()):
            raise ValueError('Protected physical27 changed')
        if body['canonical27_RAW'] != before:
            raise ValueError('Body and source studies must share the same actual physical27')
        profile = load_profile(PACKAGE / 'profile.json')
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
        assets = scene_fingerprint()
        prior = {x.name: action_fingerprint(x) for x in bpy.data.actions}
        if len(prior) != 24 or assets != author['preserved_assets']:
            raise ValueError('Actual complete unchanged24/body/book/rig required')
        references = {}
        for slot, binding in json.loads((PACKAGE / 'animation_sources.json').read_text()).items():
            references[binding['action']] = (PACKAGE / 'animations' / (slot + '.bin'), binding['loop'])
        references.update({'MISES_' + slot: (a.original_attack_study / 'animations' / (slot + '.bin'), False)
                           for slot in ATTACKS})
        references.update({'MISES_' + slot: (a.crouch_study / 'animations' / (slot + '.bin'), row['loop'])
                           for slot, row in crouch['animation_reports'].items()})
        references.update({row['action']: (a.source_study / 'animations-linear-reference' / (slot + '.bin'), False)
                           for slot, row in author['animation_reports'].items()})
        if set(references) != set(prior):
            raise ValueError('All24 old Actions require their actual source/native references')

        def reference_exact():
            for name, (path, loop) in references.items():
                data, _ = export_action(profile, rig, bpy.data.actions[name], loop=loop)
                if data != path.read_bytes():
                    raise ValueError('Old24 Action/native reference changed: ' + name)

        def select(action, frame):
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.matrix_basis = Matrix.Identity(4)
            rig.animation_data.action = action
            rig.animation_data.action_slot = action.slots[0]
            scene.frame_set(math.floor(frame), subframe=frame % 1)

        def vertices():
            graph = bpy.context.evaluated_depsgraph_get()
            points = []
            for obj in sorted((o for o in scene.objects if o.type == 'MESH'), key=lambda x: x.name):
                evaluated = obj.evaluated_get(graph)
                mesh = evaluated.to_mesh()
                try:
                    points.extend(tuple(evaluated.matrix_world @ v.co) for v in mesh.vertices)
                finally:
                    evaluated.to_mesh_clear()
            if len(points) != 723:
                raise ValueError('Actual complete723 source vertices required')
            return points

        reference_exact()
        wait = bpy.data.actions[crouch['animation_reports']['CROUCH_WAIT']['action']]
        old = bpy.data.actions[author['animation_reports']['DTILT']['action']]
        select(wait, 0)
        held = copy_pose(rig)
        held_euler = {b.name: b.rotation_euler.copy() for b in rig.pose.bones}
        held_location = {b.name: b.location.copy() for b in rig.pose.bones}
        posing = CrouchPosing(rig, held)
        spec = ATTACKS['DTILT']
        if (spec['duration'], spec['on'], spec['off'], spec['recover']) != (36, 12, 17, 32):
            raise ValueError('Preserve actual original finite36/active12..17/recovery32 timing')
        name = 'MISES_DTILT_CROUCH'
        if name in bpy.data.actions:
            raise ValueError('Never overwrite an earlier source take')
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action['original_reference_action'] = old.name
        action['endpoint_action'] = wait.name
        for marker in old.pose_markers:
            action.pose_markers.new(marker.name).frame = marker.frame
        previous, changed = {}, []
        maximum_foot = 0.
        for frame in range(37):
            select(old, frame)
            original_pose = copy_pose(rig)
            old_euler = {b.name: b.rotation_euler.copy() for b in rig.pose.bones}
            old_location = {b.name: b.location.copy() for b in rig.pose.bones}
            rig.animation_data.action = None
            if frame <= 8:
                pose = blend(held, original_pose, smooth(frame / 8))
            elif frame <= 17:
                pose = original_pose
            elif frame < 32:
                pose = blend(original_pose, held, smooth((frame - 17) / 15))
            else:
                pose = held
            apply_pose(rig, pose)
            if frame not in (0, 8, *range(9, 18), 32, 33, 34, 35, 36):
                posing.plant_feet()
            for side in 'LR':
                error = (rig.pose.bones['foot.' + side].head - posing.feet[side]).length
                maximum_foot = max(maximum_foot, error)
                if error > .00002:
                    raise ValueError('Own CrouchWait foot target exceeds unchanged source bound')
            rig.animation_data.action = action
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone = rig.pose.bones[joint['name']]
                bone.rotation_mode = 'XYZ'
                if 8 <= frame <= 17:
                    bone.rotation_euler = old_euler[bone.name]
                    bone.location = old_location[bone.name]
                elif frame == 0 or frame >= 32:
                    bone.rotation_euler = held_euler[bone.name]
                    bone.location = held_location[bone.name]
                else:
                    bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous[bone.name]) \
                        if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                previous[bone.name] = bone.rotation_euler.copy()
                bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=frame, group=bone.name)
            if frame < 8 or frame > 17:
                changed.append(frame)
        for curve in curves(action):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'

        def new_take_exact():
            maximum_active = 0.
            for q in range(48, 69):
                frame = q / 4
                select(old, frame)
                reference = vertices()
                select(action, frame)
                actual = vertices()
                error = max(math.dist(x, y) for x, y in zip(reference, actual))
                maximum_active = max(maximum_active, error)
                if error > .00002:
                    raise ValueError('Original active12..17 source surface changed')
            data, encoded = export_action(profile, rig, action, loop=False)
            tracks = decode_tracks(data, 26)
            held_tracks = decode_tracks((a.crouch_study / 'animations/CROUCH_WAIT.bin').read_bytes(), 26)
            for frame in (0, 32, 36):
                for index in range(26):
                    if tracks[index].sample(frame) != held_tracks[index].sample(0):
                        raise ValueError('Actual all26 packed CrouchWait endpoint channels differ')
            if encoded['duration_ticks'] != 36 or encoded['loop']:
                raise ValueError('DTilt must retain finite36/ordinary EOF')
            return data, encoded, maximum_active

        data, encoded, active_error = new_take_exact()
        (output / 'animations-linear-reference').mkdir()
        (output / 'animations-linear-reference/DTILT_CROUCH.bin').write_bytes(data)
        if assets != scene_fingerprint() or any(action_fingerprint(bpy.data.actions[n]) != h for n, h in prior.items()):
            raise ValueError('Original24 Actions/body/book/rig changed')
        reference_exact()
        select(wait, 0)
        candidate = output / 'mises-dtilt-crouch.blend'
        bpy.context.preferences.filepaths.save_version = 0
        old_name, wait_name, action_name = old.name, wait.name, action.name
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
        old, wait, action = (bpy.data.actions[n] for n in (old_name, wait_name, action_name))
        if len(bpy.data.actions) != 25 or assets != scene_fingerprint() or any(action_fingerprint(bpy.data.actions[n]) != h for n, h in prior.items()):
            raise ValueError('Saved25/old24/source assets differ')
        reference_exact()
        repeat, _, repeat_error = new_take_exact()
        if repeat != data:
            raise ValueError('Saved new DTilt does not reproduce')
        if sha(source) != a.source_sha256 or any(sha(PACKAGE / n) != h for n, h in before.items()):
            raise ValueError('Read-only append changed source24 or physical27')
        # Preserve the separately measured candidate without changing installed Main.
        (output / 'body-main-reference.bin').write_bytes((a.body_study / 'main.bin').read_bytes())
        report.update(saved_readback_passed=True, candidate=str(candidate), candidate_sha256=sha(candidate),
            original24_source_sha256=a.source_sha256, preserved_assets=assets, preserved_actions=prior,
            total_editable_Actions=25, complete_package_RAW_before=before,
            original24_native_reference_sha256={n: sha(path) for n, (path, loop) in references.items()},
            prior879_report_sha256=a.cubic_report_sha256, prior_body_report_sha256=a.body_report_sha256,
            body_main_reference_sha256=body['candidate_main_sha256'], actual_book=author['actual_book'],
            animation_report=dict(encoded, markers={m.name: m.frame for m in action.pose_markers}),
            original_active_source_segment=[12, 17], maximum_active723_surface_change_source=max(active_error, repeat_error),
            maximum_integer_foot_error_source=maximum_foot, changed_preparation_recovery_frames=changed,
            all26_start_recovery_final_channels_match_actual_CrouchWait=True,
            native_linear_packet_is_reference_only=True, helper_sha256=sha(__file__),
            next='Fit/audit all145 actual quarters, verify native ordinary playback and new source-derived boxes/support/book, then full source/packed views before binding')
        save()
        print(json.dumps(dict(saved_readback_passed=True, old_actions=24, total_actions=25,
                              maximum_active_source_error=active_error, maximum_foot_error=maximum_foot,
                              DTilt_binding_withheld=True)))
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
