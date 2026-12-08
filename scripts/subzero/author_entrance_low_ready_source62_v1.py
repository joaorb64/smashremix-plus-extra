"""Artifact-only source62 low-ready take;preserve actual current60/97 and prior61."""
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
from scripts.subzero import entrance_low_ready_contract_v1 as D
from scripts.subzero.entrance_low_ready_contract_v1 import ENTRY as MENU, SOURCE, SOURCE_PATH, baseline_guard
from scripts.subzero import run_articulated_public_contract_v1 as P
from scripts.subzero.author_run_articulated_study_v2 import context_record
C = P.C
from scripts.subzero.entrance_low_ready_pose_v1 import CHANGED, guide, pose, restore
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
    parser.add_argument('--package',type=Path,default=ROOT/'extra_characters/SubZero')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    package=args.package.resolve();output=D.output_guard(args.output_dir,package)
    view=baseline_guard(package);baseline=view['RAW'];manifest=view['manifest']
    bpy.ops.wm.open_mainfile(filepath=str(package/SOURCE_PATH),load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    initial_bindings=read(package/'animation_sources.json')
    sample(rig,bpy.data.actions[initial_bindings['IDLE']['action']],0)
    original_scene = {key: scene[key] for key in scene.keys()}
    original = snapshot()
    original_context=context_record()
    markers = {action.name: [[m.name, m.frame] for m in action.pose_markers] for action in bpy.data.actions}
    if len(original['actions']) != 60 or any(spec['action'] in bpy.data.actions for spec in MENU.values()):
        raise ValueError('All60 old Actions exact; no name collision or overwrites')
    retained = retain_original_ids()
    profile = load_profile(package / 'profile.json')
    bindings = {slot: row for slot, row in read(package / 'animation_sources.json').items()
        if isinstance(row, dict) and 'action' in row}
    if len(bindings) != 59:
        raise ValueError('All59 qualified native bindings required')
    air_reference = air_record(read(package / 'air-source.json'), 'reference')

    def old_export(slot):
        row = bindings[slot]
        body, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = manifest['dash_authoring']
            return dash_clip(body, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        return air_clip(slot, body, air_reference) if slot in AIR else body

    def protect_old():
        sample(rig,bpy.data.actions[bindings['IDLE']['action']],0)
        current_context=context_record()
        for spec in MENU.values():current_context['actions'].pop(spec['action'],None)
        if C.encode(current_context)!=C.encode(original_context):
            raise ValueError('Original60 RNA/NLA/modes/constraints/context changed')
        if compare(original, snapshot()) or any([[m.name, m.frame] for m in bpy.data.actions[name].pose_markers] != rows for name, rows in markers.items()):
            raise ValueError('Original60 curves/markers/art/rig/pixels/unused IDs changed')
        for slot in bindings:
            if old_export(slot) != (package / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Actual preserved native reexport differs: ' + slot)
        historical_action=C.read(package/'run_source/profile.json')['historical_bindings_RAW']
        historical_action=json.loads(historical_action)['RUN']['action']
        raw,_=export_action(profile,rig,bpy.data.actions[historical_action],loop=True)
        if raw!=bytes.fromhex(view['profile']['historical_RUN_hex']):
            raise ValueError('Preserved unbound historicalRUN reexport differs')
        sample(rig,bpy.data.actions[bindings['IDLE']['action']],0)
        if any(scene[key] != value for key, value in original_scene.items()):
            raise ValueError('Original scene provenance changed')
        if any(sha(package / name) != value for name, value in baseline.items()):
            raise ValueError('Canonical97 changed')

    protect_old()
    old_native = {slot: sha(package / 'animations' / (slot + '.bin')) for slot in bindings}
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
        action = bpy.data.actions.new(spec['action'])
        action.use_fake_user = True
        previous = {}
        if slot=='ENTRY_END':
            sample(rig,bpy.data.actions[actions['ENTRY_START']['action']],90)
            previous={b.name:b.rotation_euler.copy() for b in rig.pose.bones}
        rig.animation_data.action = action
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
    closed_tracks={slot:decode_tracks(binary,26) for slot,binary in binaries.items()}
    idle_tracks=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26)
    for left,lt,right,rt,label in ((idle_tracks,0,closed_tracks['ENTRY_START'],0,'Idle0/Start0'),
            (closed_tracks['ENTRY_START'],90,closed_tracks['ENTRY_END'],0,'Start90/End0'),
            (closed_tracks['ENTRY_END'],30,idle_tracks,0,'End30/Idle0')):
        if any(left[i].sample(lt)!=right[i].sample(rt) for i in range(26)):
            raise ValueError('Exact emitted-word lifecycle join differs: '+label)
    protect_old()
    if len(bpy.data.actions) != 62 or len(guards) != 122:
        raise ValueError('Exactly two new source Actions and122 integer samples required')
    output.mkdir()
    (output / 'animations').mkdir()
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    report = dict(schema='subzero-current97-low-ready-source62-author-v1',
        baseline_source_sha256=SOURCE,baseline97_files=baseline,
        original60_source_contract_sha256=hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest(),
        original60_context_sha256=C.digest(C.encode(original_context)),
        original60_pose_markers=markers,protected_current59_native_clips=old_native,
        historical_unbound_RUN_native_sha256=C.OLD_RUN,
        retained_zero_user_ids=retained,actions=actions,source_pose_guards=guards,
        exact_source_and_packed_loop_or_terminal_joins=joins,source_construction=construction,
        prior_source61_negative_reference_RAW=D.OLD_PINS,complete_visual_HOLD_sha256=D.FULL_REVIEW_SHA,
        current_public97_manifest_sha256=baseline['export-manifest.json'],acting_changes=sorted(CHANGED),
        author_helper_sha256=sha(Path(__file__)),pose_helper_sha256=sha(Path(pose.__code__.co_filename)),
        contract_helper_sha256=sha(Path(D.__file__)),public_contract_sha256=sha(Path(P.__file__)),
        entry_resource_count=2,source_integer_poses=122,source_Actions=62,
        hand_lower_feet_and_root_channels_unchanged=True,source_entry_start_end_joins_required=True,
        no_new_voice_ice_or_gameplay_mechanics=True,canonical_menu_parameters_and_events_unchanged=True,
        native_owned_entry_body_clocks_and_callbacks_pending=True,
        strict_quarter_evaluated_mesh_hurt_floor_source_packed_visual_review_pending=True)
    scene[D.CONTRACT_KEY] = json.dumps(original)
    scene[D.AUTHOR_KEY] = json.dumps(report)
    restore(rig, idle)
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    candidate = output / D.CANDIDATE_NAME
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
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
    if len(bpy.data.actions) != 62:
        raise ValueError('Save/readback changed complete62 source Action inventory')
    for slot, spec in MENU.items():
        actual, unused = export_action(profile, rig, bpy.data.actions[actions[slot]['action']], loop=spec['loop'])
        if actual != binaries[slot] or [[m.name, m.frame] for m in bpy.data.actions[actions[slot]['action']].pose_markers] != actions[slot]['markers']:
            raise ValueError('Save/readback changed a new entry resource: ' + slot)
    report.update(candidate=str(candidate), candidate_sha256=sha(candidate), saved_readback_passed=True,
        all60_old_source_Actions_current59_native_reexports_and97_RAW_exact=True)
    write(output / 'authoring.json', report)
    print(json.dumps(dict(pass_all=True, source_sha256=sha(candidate), source_Actions=62,
        new_entry_resources=2, integer_source_poses=122, canonical97_RAW_exact=True)), flush=True)


if __name__ == '__main__':
    main()
