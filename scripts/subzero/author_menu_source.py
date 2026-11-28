"""UNEXECUTED five-resource menu study; waits for actual quiet-taunt113.

Creates one new ignored editable scene, never menu parameters or canonical
files. Native menu ownership, strict geometry and visual acceptance stay pending.
"""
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
from scripts.subzero.menu_data import MENU, REFERENCE_SHA256, reference_guard
from scripts.subzero.menu_pose import CHANGED, guide, pose, restore
from scripts.subzero.source_contract import snapshot, compare, retain_original_ids
from scripts.subzero.taunt_stage import outer_guard
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import load_profile

SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
MANIFEST = '8538f4f89376f588170879cd26d474fcba315e37abbf5a60495f0b67fd4b4c8d'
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
    parser.add_argument('--qualified-capture', type=Path, required=True)
    parser.add_argument('--native-reference', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    capture, output = args.qualified_capture.resolve(), args.output_dir.resolve()
    allowed = (ROOT / 'artifacts/subzero/presentation-next-20261127').resolve()
    if output.parent != allowed or not output.name.startswith('menu-source-') or output.exists():
        raise ValueError('One fresh ignored menu-source-* folder; preserve prior attempts')
    outer_guard(PACKAGE)
    manifest, build = read(PACKAGE / 'export-manifest.json'), read(capture / 'build.json')
    qualification_path = capture / 'taunt-qualification.json'
    qualification = read(qualification_path)
    if not qualification['pass_all'] or not build['taunt_qualified_offline'] or (qualification['unique_checks'], qualification['data_checks'], qualification['native_checks']) != (113, 40, 73) or sha(qualification_path) != build['taunt_qualification_sha256'] or qualification['source_sha256'] != SOURCE or sha(Path(build['captured_rom'])) != qualification['rom_sha256'] or sha(Path(build['symbols'])) != qualification['symbols_sha256']:
        raise ValueError('Actual completed113 qualification/ROM/symbols required')
    if sha(PACKAGE / 'export-manifest.json') != MANIFEST or sha(PACKAGE / 'subzero.blend') != SOURCE or len(manifest['animations']) != 54:
        raise ValueError('Exact accepted87/54 baseline; never silently rebase a study')
    baseline = {name: sha(PACKAGE / name) for name in {*manifest['files'], 'export-manifest.json'}}
    if len(baseline) != 87 or any(sha(capture / 'source-inputs' / name) != value for name, value in baseline.items()):
        raise ValueError('Every current/captured87 RAW file must match')
    if sha(args.native_reference) != REFERENCE_SHA256:
        raise ValueError('Pin the completed own966f menu reference exactly')
    reference_guard(read(args.native_reference))
    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE / 'subzero.blend'), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    original_scene = {key: scene[key] for key in scene.keys()}
    original = snapshot()
    markers = {action.name: [[m.name, m.frame] for m in action.pose_markers] for action in bpy.data.actions}
    if len(original['actions']) != 54 or any('SUBZERO_' + slot in bpy.data.actions for slot in MENU):
        raise ValueError('All54 old Actions exact; no name collision or overwrites')
    retained = retain_original_ids()
    profile = load_profile(PACKAGE / 'profile.json')
    bindings = {slot: row for slot, row in read(PACKAGE / 'animation_sources.json').items()
        if isinstance(row, dict) and 'action' in row}
    if len(bindings) != 54:
        raise ValueError('All54 qualified native bindings required')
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
            raise ValueError('Original54 curves/markers/art/rig/pixels/unused IDs changed')
        for slot in bindings:
            if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Actual preserved native reexport differs: ' + slot)
        if any(scene[key] != value for key, value in original_scene.items()):
            raise ValueError('Original scene provenance changed')
        if any(sha(PACKAGE / name) != value for name, value in baseline.items()):
            raise ValueError('Canonical87 changed')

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
        action.pose_markers.new('NATIVE_LOOP' if spec['loop'] else 'NATIVE_HELD_TERMINAL').frame = spec['duration']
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
            markers=[[m.name, m.frame] for m in action.pose_markers], measured_native_role=spec)
    protect_old()
    if len(bpy.data.actions) != 59 or len(guards) != 676:
        raise ValueError('Exactly five new source Actions and676 integer samples required')
    output.mkdir()
    (output / 'animations').mkdir()
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    report = dict(baseline_source_sha256=SOURCE, baseline87_files=baseline,
        original54_source_contract_sha256=hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest(),
        original54_pose_markers=markers, original54_native_clips=old_native,
        retained_zero_user_ids=retained, actions=actions, source_pose_guards=guards,
        exact_source_and_packed_loop_or_terminal_joins=joins, source_construction=construction,
        qualified_capture=str(capture), qualification_sha256=sha(qualification_path),
        native_menu_reference_sha256=REFERENCE_SHA256, acting_changes=sorted(CHANGED),
        menu_resource_count=5, source_integer_poses=676, source_Actions=59,
        hand_lower_feet_and_root_channels_unchanged=True, original15_table_and_NULL_lifecycle_planned=True,
        no_new_voice_ice_or_gameplay_mechanics=True, canonical_menu_parameters_and_events_unchanged=True,
        native_owned_menu_body_clocks_and_callbacks_pending=True,
        strict_quarter_evaluated_mesh_hurt_floor_source_packed_visual_review_pending=True)
    scene['subzero_menu_original_source_contract'] = json.dumps(original)
    scene['subzero_menu_authoring'] = json.dumps(report)
    restore(rig, idle)
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    candidate = output / 'subzero-menu.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    protect_old()
    if len(bpy.data.actions) != 59:
        raise ValueError('Save/readback changed complete59 source Action inventory')
    for slot, spec in MENU.items():
        actual, unused = export_action(profile, rig, bpy.data.actions[actions[slot]['action']], loop=spec['loop'])
        if actual != binaries[slot]:
            raise ValueError('Save/readback changed a new menu resource: ' + slot)
    report.update(candidate=str(candidate), candidate_sha256=sha(candidate), saved_readback_passed=True,
        all54_old_source_Actions_native_reexports_and87_RAW_exact=True)
    write(output / 'authoring.json', report)
    print(json.dumps(dict(pass_all=True, source_sha256=sha(candidate), source_Actions=59,
        new_menu_resources=5, integer_source_poses=676, canonical87_RAW_exact=True)), flush=True)


if __name__ == '__main__':
    main()
