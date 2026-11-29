"""Unexecuted quiet90+30 source study; preserves qualified95/all59 Actions and BINs."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.subzero.entrance_data_v1 import ENTRY as MENU, SOURCE, MANIFEST, CAPTURE, QUALIFICATION, OLD_V8_SHA, baseline_guard
from scripts.subzero.entrance_pose_v1 import CHANGED, guide, pose, restore
from scripts.subzero.source_contract import snapshot, compare, retain_original_ids
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import load_profile

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def sample(rig, action, tick):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    whole = math.floor(tick)
    bpy.context.scene.frame_set(whole, subframe=tick - whole)
    bpy.context.view_layer.update()
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def matrix_error(a, b):
    return max(abs(a[name][r][c] - b[name][r][c])
        for name in a for r in range(4) for c in range(4))


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole resource lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    capture, output = CAPTURE, args.output_dir.resolve()
    allowed = (ROOT / 'artifacts/subzero/presentation-next-20261127').resolve()
    if output.parent != allowed or not output.name.startswith('entrance-source-') or output.exists():
        raise ValueError('One fresh ignored entrance-source-* folder; preserve prior attempts')
    baseline = baseline_guard()
    manifest = read(PACKAGE / 'export-manifest.json')
    qualification_path = capture / 'menu95-qualification.json'
    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE / 'subzero.blend'), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    original_scene = {key: scene[key] for key in scene.keys()}
    original = snapshot()
    markers = {action.name: [[m.name, m.frame] for m in action.pose_markers] for action in bpy.data.actions}
    if len(original['actions']) != 59 or any('SUBZERO_' + slot in bpy.data.actions for slot in MENU):
        raise ValueError('All59 old Actions exact; no name collision or overwrites')
    retained = retain_original_ids()
    profile = load_profile(PACKAGE / 'profile.json')
    bindings = {slot: row for slot, row in read(PACKAGE / 'animation_sources.json').items()
        if isinstance(row, dict) and 'action' in row}
    if len(bindings) != 59:
        raise ValueError('All59 qualified native bindings required')
    air_reference = air_record(read(PACKAGE / 'air-source.json'), 'reference')

    def old_export(slot):
        row = bindings[slot]
        body, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = manifest['dash_authoring']
            return dash_clip(body, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        return air_clip(slot, body, air_reference) if slot in AIR else body

    def protect_old():
        if compare(original, snapshot()) or any([[m.name, m.frame] for m in bpy.data.actions[name].pose_markers] != rows for name, rows in markers.items()):
            raise ValueError('Original59 curves/markers/art/rig/pixels/unused IDs changed')
        for slot in bindings:
            if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Actual preserved native reexport differs: ' + slot)
        if any(scene[key] != value for key, value in original_scene.items()):
            raise ValueError('Original scene provenance changed')
        if any(sha(PACKAGE / name) != value for name, value in baseline.items()):
            raise ValueError('Canonical95 changed')

    protect_old()
    old_native = {slot: sha(PACKAGE / 'animations' / (slot + '.bin')) for slot in bindings}
    idle = sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0)
    construction = guide(rig, idle, profile)
    feet = {side: rig.pose.bones['foot.' + side].matrix.copy() for side in 'LR'}
    binaries, actions, guards, joins = {}, {}, [], []
    for slot, spec in MENU.items():
        poses = []
        for tick in range(spec['duration'] + 1):
            row = pose(rig, idle, slot, tick, construction)
            basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
            foot_error = max(abs(feet[side][r][c] - rig.pose.bones['foot.' + side].matrix[r][c])
                for side in 'LR' for r in range(4) for c in range(4))
            if foot_error > 2e-5:
                raise ValueError('Original planted feet changed: ' + str((slot, tick, foot_error)))
            poses.append(basis)
            guards.append(dict(maximum_planted_foot_matrix_error=foot_error, **row))
        action = bpy.data.actions.new('SUBZERO_' + slot)
        action.use_fake_user = True
        rig.animation_data.action = action
        previous = {}
        for tick, bases in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:
                bone.matrix_basis = bases[bone.name]
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone = rig.pose.bones[joint['name']]
                bone.rotation_mode = 'XYZ'
                angles = bone.matrix_basis.to_euler('XYZ', previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                bone.rotation_euler, previous[bone.name] = angles, angles.copy()
                bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=tick, group=bone.name)
        for curve in _curves(action):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        action.pose_markers.new('START').frame = 0
        action.pose_markers.new('NATIVE_LOOP' if spec['loop'] else 'SOURCE_FINITE_TERMINAL').frame = spec['duration']
        binary, detail = export_action(profile, rig, action, loop=spec['loop'])
        tracks = decode_tracks(binary, 26)
        expected = sample(rig, action, 0 if spec['loop'] else spec['duration'])
        probes = [spec['duration']] if spec['loop'] else [spec['duration'] - q / 4 for q in range(25)]
        for tick in probes:
            error = matrix_error(sample(rig, action, tick), expected)
            if error > 2e-5 or any(tracks[i].sample(tick) != tracks[i].sample(0 if spec['loop'] else spec['duration']) for i in range(26)):
                raise ValueError('Exact loop or last6-tick held terminal differs: ' + str((slot, tick, error)))
            joins.append(dict(slot=slot, source_tick=tick, maximum_basis_error=error, packed_same_pose_exact=True))
        binaries[slot] = binary
        actions[slot] = dict(action=action.name, report=detail, sha256=hashlib.sha256(binary).hexdigest(),
            markers=[[m.name, m.frame] for m in action.pose_markers], proposed_entry_role=spec)
    for left, lt, right, rt, kind in (
        (bindings['IDLE']['action'], 0, actions['ENTRY_START']['action'], 0, 'Idle0_to_Start0'),
        (actions['ENTRY_START']['action'], 90, actions['ENTRY_END']['action'], 0, 'Start90_to_End0'),
        (actions['ENTRY_END']['action'], 30, bindings['IDLE']['action'], 0, 'End30_to_Idle0')):
        error = matrix_error(sample(rig, bpy.data.actions[left], lt), sample(rig, bpy.data.actions[right], rt))
        if error > 2e-5:
            raise ValueError('Own source lifecycle seam differs: ' + str((kind, error)))
        joins.append(dict(kind=kind, maximum_basis_error=error, native_constructor_clock_not_claimed=True))
    protect_old()
    if len(bpy.data.actions) != 61 or len(guards) != 122:
        raise ValueError('Exactly two new source Actions and122 integer samples required')
    output.mkdir()
    (output / 'animations').mkdir()
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    report = dict(baseline_source_sha256=SOURCE, baseline95_files=baseline,
        original59_source_contract_sha256=hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest(),
        original59_pose_markers=markers, original59_native_clips=old_native,
        retained_zero_user_ids=retained, actions=actions, source_pose_guards=guards,
        exact_source_and_packed_loop_or_terminal_joins=joins, source_construction=construction,
        qualified_capture=str(capture), qualification_sha256=sha(qualification_path),
        qualified129_sha256=QUALIFICATION, inherited_V8_negative_sha256=OLD_V8_SHA, acting_changes=sorted(CHANGED),
        entry_resource_count=2, source_integer_poses=122, source_Actions=61,
        hand_lower_feet_and_root_channels_unchanged=True, source_entry_start_end_joins_required=True,
        no_new_voice_ice_or_gameplay_mechanics=True, canonical_menu_parameters_and_events_unchanged=True,
        native_owned_entry_body_clocks_and_callbacks_pending=True,
        strict_quarter_evaluated_mesh_hurt_floor_source_packed_visual_review_pending=True)
    scene['subzero_entrance_original_source_contract'] = json.dumps(original)
    scene['subzero_entrance_authoring'] = json.dumps(report)
    restore(rig, idle)
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    candidate = output / 'subzero-entrance.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    for left, lt, right, rt, kind in (
        (bindings['IDLE']['action'], 0, actions['ENTRY_START']['action'], 0, 'Idle0_to_Start0'),
        (actions['ENTRY_START']['action'], 90, actions['ENTRY_END']['action'], 0, 'Start90_to_End0'),
        (actions['ENTRY_END']['action'], 30, bindings['IDLE']['action'], 0, 'End30_to_Idle0')):
        error = matrix_error(sample(rig, bpy.data.actions[left], lt), sample(rig, bpy.data.actions[right], rt))
        if error > 2e-5:
            raise ValueError('Own source lifecycle seam differs: ' + str((kind, error)))
        # Readback verification only; preserve the already serialized join list.
    protect_old()
    if len(bpy.data.actions) != 61:
        raise ValueError('Save/readback changed complete61 source Action inventory')
    for slot, spec in MENU.items():
        actual, unused = export_action(profile, rig, bpy.data.actions[actions[slot]['action']], loop=spec['loop'])
        if actual != binaries[slot] or [[m.name, m.frame] for m in bpy.data.actions[actions[slot]['action']].pose_markers] != actions[slot]['markers']:
            raise ValueError('Save/readback changed a new entry resource: ' + slot)
    report.update(candidate=str(candidate), candidate_sha256=sha(candidate), saved_readback_passed=True,
        all59_old_source_Actions_native_reexports_and95_RAW_exact=True)
    write(output / 'authoring.json', report)
    print(json.dumps(dict(pass_all=True, source_sha256=sha(candidate), source_Actions=61,
        new_entry_resources=2, integer_source_poses=122, canonical95_RAW_exact=True)), flush=True)


if __name__ == '__main__':
    main()
