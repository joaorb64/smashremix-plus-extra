"""UNLAUNCHED V2 chest-forward54-Action study; exact qualified84/53 preservation.

Run from the repository root through the coordinator's existing Blender lease.
No canonical output, voice recording, event ASM or gameplay change is created.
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

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd().resolve()
if not (ROOT / 'scripts/subzero_pipeline.py').is_file():
    raise RuntimeError('Run this ignored prospective helper from the repository root')
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from subzero_taunt_data import ACTION, DURATION, RETURN, CHANGED, MARKERS, SOURCE, MANIFEST, NATIVE_REFERENCE, NATIVE_HELPER
from subzero_taunt_pose import pose, guide, restore
from scripts.subzero.source_contract import snapshot, compare, retain_original_ids
from scripts.subzero.air_stage import outer_guard, record_json
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import load_profile

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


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


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator sole existing resource lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qualified-capture', type=Path, required=True)
    parser.add_argument('--native-reference', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    folder = args.output_dir.resolve()
    allowed = (ROOT / 'artifacts/subzero/presentation-next-20261127').resolve()
    if not folder.is_relative_to(allowed) or folder.exists():
        raise ValueError('Use one fresh ignored source folder, preserving every prior attempt')
    proof, previous72 = outer_guard(PACKAGE)
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
    if sha(PACKAGE / 'export-manifest.json') != MANIFEST or sha(PACKAGE / 'subzero.blend') != SOURCE or len(manifest['animations']) != 53:
        raise ValueError('Exact accepted installed84/53 source required')
    baseline = {n: sha(PACKAGE / n) for n in {*manifest['files'], 'export-manifest.json'}}
    build = json.loads((args.qualified_capture / 'build.json').read_text(encoding='utf-8-sig'))
    if (build.get('unique_checks'), build.get('data_checks'), build.get('native_checks')) != (104, 35, 69) or not build.get('own_air_motions') or build.get('native_air_motions_compiled_checks') != 'passed':
        raise ValueError('The first taunt author waits for actual fresh104 qualification')
    if any(sha(args.qualified_capture / 'source-inputs' / n) != h for n, h in baseline.items()) or sha(Path(build['captured_rom'])) != build['rom_sha256'] or sha(Path(build['symbols'])) != build['symbols_sha256']:
        raise ValueError('Actual current84 qualified captured raw inputs/ROM/symbols differ')
    native = json.loads(args.native_reference.read_text(encoding='utf-8'))
    if sha(args.native_reference) != NATIVE_REFERENCE or not native['pass_all'] or native['helper_sha256'] != NATIVE_HELPER or native['natural_end_update'] != 60 or len(native['clock_rows']) != 61 or len(native['input_rows']) != 186 or native['source_saved'] or native['production_changed']:
        raise ValueError('Exact own72 measured finite60/cancel/event reference required')
    source = PACKAGE / 'subzero.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    original_scene_properties = {k: scene[k] for k in scene.keys()}
    before = snapshot()
    old_markers = {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}
    if len(before['actions']) != 53 or ACTION in bpy.data.actions:
        raise ValueError('Exactly53 existing Actions; never overwrite an owned Action')
    retained = retain_original_ids()
    profile = load_profile(PACKAGE / 'profile.json')
    bindings = {s: r for s, r in json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8')).items() if isinstance(r, dict) and 'action' in r}
    if len(bindings) != 53:
        raise ValueError('All53 original native bindings required')
    reference = record_json(proof, 'reference')

    def old_export(slot):
        row = bindings[slot]
        body, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            d = manifest['dash_authoring']
            return dash_clip(body, bytes.fromhex(d['original_root_script_hex']), d['native_reference'])
        return air_clip(slot, body, reference) if slot in AIR else body

    old_native = {}
    for slot in bindings:
        data = old_export(slot)
        if data != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('An original53 saved-source/native reexport differs: ' + slot)
        old_native[slot] = hashlib.sha256(data).hexdigest()
    idle = sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0)
    construction = guide(rig, idle, profile)
    feet = {s: rig.pose.bones['foot.' + s].matrix.copy() for s in 'LR'}
    poses, guards = [], []
    for tick in range(DURATION + 1):
        row = pose(rig, idle, tick, construction)
        current = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        if any(max(abs(current[n][r][c] - idle[n][r][c]) for r in range(4) for c in range(4)) > 2e-5 for n in idle if n not in CHANGED):
            raise ValueError('Unrelated closed-hand/lower-body source basis changed')
        foot_error = max(abs(feet[s][r][c] - rig.pose.bones['foot.' + s].matrix[r][c]) for s in 'LR' for r in range(4) for c in range(4))
        if foot_error > 2e-5:
            raise ValueError('Actual planted source feet changed')
        poses.append(current)
        guards.append(dict(tick=tick, maximum_planted_foot_matrix_error=foot_error, **row))
    action = bpy.data.actions.new(ACTION)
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
            bone.rotation_euler = angles
            previous[bone.name] = angles.copy()
            bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location', frame=tick, group=bone.name)
    for curve in _curves(action):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    for name, tick in MARKERS.items():
        action.pose_markers.new(name).frame = tick
    binary, entry = export_action(profile, rig, action, loop=False)
    anchor, decoded = decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), decode_tracks(binary, 26)
    joins = []
    for q in [0, *range(RETURN * 4, DURATION * 4 + 1)]:
        bases = sample(rig, action, q / 4)
        error = max(abs(bases[n][r][c] - idle[n][r][c]) for n in idle for r in range(4) for c in range(4))
        if error > 2e-5 or any(decoded[i].sample(q / 4) != anchor[i].sample(0) for i in range(26)):
            raise ValueError('Exact source/packed Idle0 and54..60 join differs')
        joins.append(dict(frame=q / 4, maximum_source_basis_error=error, packed_Idle_exact=True))
    if compare(before, snapshot()):
        raise ValueError('Original53 source curves/art/rig/pixels/shaders/unused IDs differ')
    for slot in bindings:
        if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Authoring changed an original53 native reexport')
    folder.mkdir(parents=True)
    (folder / 'animations').mkdir()
    (folder / 'animations/TAUNT.bin').write_bytes(binary)
    report = dict(baseline_source_sha256=SOURCE, baseline84_files=baseline,
        native_reference_path=str(args.native_reference.resolve()), native_reference_sha256=NATIVE_REFERENCE,
        qualified_capture=str(args.qualified_capture.resolve()), qualified_rom_sha256=build['rom_sha256'],
        original_source_contract_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
        original53_pose_markers=old_markers, original53_native_clips=old_native,
        retained_zero_user_ids=retained, actions={'TAUNT': dict(action=ACTION, report=entry, markers=MARKERS)},
        acting_changes=sorted(CHANGED), source_pose_guards=guards, source_and_packed_neutral_joins=joins,
        acting_study_version=2, measured_profile_forward_construction=construction,
        previous_local_V1_source_sha256="5cf5fc7cc87b9065be8f59f86622fd0eb5711af6fabe5f2e4ce09fe54ccfed77",
        V1_contact_visuals_accepted=False,
        natural_duration=60, neutral_by=54, native_flag=60, quiet_no_new_audio=True,
        hand_local_basis_and_all_lower_body_exact=True, original_scene_provenance_preserved=True,
        planned_owned_events_omit_donor_voice_and_hand_swaps=True, gameplay_event_ASM_still_pending=True,
        source_game_animation_and_finger_articulation_claimed=False,
        strict_quarter_evaluated_mesh_hurt_floor_geometry_visuals_and_native_binding_pending=True)
    if any(scene[k] != value for k, value in original_scene_properties.items()):
        raise ValueError('Original scene provenance properties changed')
    scene['subzero_taunt_original_source_contract'] = json.dumps(before)
    scene['subzero_taunt_authoring'] = json.dumps(report)
    restore(rig, idle)
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    candidate = folder / 'subzero-taunt.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    if compare(before, snapshot()) or len(bpy.data.actions) != 54 or old_markers != {n: [[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] for n in old_markers}:
        raise ValueError('Saved/readback original53/unused source IDs or old markers changed')
    if any(scene[k] != value for k, value in original_scene_properties.items()):
        raise ValueError('Save/reload changed original scene provenance')
    for slot in bindings:
        if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Reload changed an original53 native clip')
    reloaded, unused = export_action(profile, rig, bpy.data.actions[ACTION], loop=False)
    if reloaded != binary or sha(source) != SOURCE or any(sha(PACKAGE / n) != h for n, h in baseline.items()):
        raise ValueError('Save/reload changed new TAUNT bytes or canonical84')
    report.update(candidate=str(candidate), candidate_sha256=sha(candidate), saved_readback_passed=True,
                  all53_original_source_actions_and_native_clips_and84_files_exact=True)
    write(folder / 'authoring.json', report)
    print(json.dumps(dict(pass_all=True, candidate=str(candidate), sha256=sha(candidate),
                          original53_actions_and_native_clips_exact=True, canonical84_exact=True, new_actions=1)))


if __name__ == '__main__':
    main()
