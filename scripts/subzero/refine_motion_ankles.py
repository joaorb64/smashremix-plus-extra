"""Saved-copy leaf-ankle refinement; all other40 accepted-study clips stay exact."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.dash_data import native_clip
from scripts.subzero import probe_motion_ankles as pitch

PACKAGE = ROOT / 'extra_characters/SubZero'
FAMILY = ('DASH', 'RUN', 'RUN_BRAKE')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing lease')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--pitch-proof', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    old = json.loads((args.study_dir / 'authoring.json').read_text(encoding='utf-8'))
    proof = json.loads(args.pitch_proof.read_text(encoding='utf-8'))
    source = Path(bpy.data.filepath).resolve()
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve earlier saved candidates')
    if sha(source) != old['candidate_sha256'] or proof['source_sha256'] != old['candidate_sha256'] or not proof['pass_all']:
        raise ValueError('Use the exact saved43-clip study and executed pitch evidence')
    if sha(Path(pitch.__file__)) != proof['helper_sha256']:
        raise ValueError('The executed pitch formula changed')
    if any(sha(PACKAGE / n) != h for n, h in old['baseline64_files'].items()):
        raise ValueError('Keep all64 canonical files untouched')
    selected = proof['selected']
    if any(selected[s] is None for s in 'LR'):
        raise ValueError('The read-only bounded pitch scan found no complete candidate')
    angles = {s: math.radians(selected[s]['amplitude_degrees']) for s in 'LR'}
    if max(abs(a) for a in angles.values()) > math.radians(10) + 1e-10 or not any(abs(a) > 1e-12 for a in angles.values()):
        raise ValueError('Require an actual bounded source-ankle correction')
    profile = load_profile(PACKAGE / 'profile.json')
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
    bindings = {s: r for s, r in json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8')).items() if isinstance(r, dict) and 'action' in r}
    bindings.update({s: dict(action=r['action_name'], loop=r['loop']) for s, r in old['motion_tuning'].items()})
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    before = snapshot()
    if len(before['actions']) != 43 or len(bindings) != 43:
        raise ValueError('Preserve all43 existing study Actions/clips')
    old_markers = {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}
    def exported(slot):
        row = bindings[slot]
        binary, report = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = manifest['dash_authoring']
            binary = native_clip(binary, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        return binary, report
    old_native = {}
    for slot in bindings:
        binary, unused = exported(slot)
        reference = args.study_dir / 'animations' / (slot + '.bin') if slot in old['motion_tuning'] else PACKAGE / 'animations' / (slot + '.bin')
        if binary != reference.read_bytes():
            raise ValueError('Saved source/native input mismatch: ' + slot)
        old_native[slot] = hashlib.sha256(binary).hexdigest()
    guides = {(g['slot'], g['frame']): g for g in old['source_support_guides']}
    cached = {}
    for slot in FAMILY:
        action = bpy.data.actions[bindings[slot]['action']]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        for tick in range(old['motion_tuning'][slot]['duration_ticks'] + 1):
            scene.frame_set(tick)
            bpy.context.view_layer.update()
            for side in 'LR':
                bone = rig.pose.bones['foot.' + side]
                cached[slot, tick, side] = (bone.matrix.copy(), bone.rotation_euler.copy())
    operations = []
    for slot in FAMILY:
        action = bpy.data.actions[bindings[slot]['action']]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        for tick in range(old['motion_tuning'][slot]['duration_ticks'] + 1):
            scene.frame_set(tick)
            bpy.context.view_layer.update()
            for side in 'LR':
                angle = angles[side] * pitch.pitch_weight(guides[slot, tick], side)
                if abs(angle) < 1e-12:
                    continue  # Preserve original planted/join Euler keys verbatim.
                bone = rig.pose.bones['foot.' + side]
                matrix, old_euler = cached[slot, tick, side]
                origin = matrix.translation.copy()
                desired = Matrix.Translation(origin) @ Matrix.Rotation(angle, 4, 'X') @ Matrix.Translation(-origin) @ matrix
                bone.matrix = desired
                bone.location, bone.scale = (0, 0, 0), (1, 1, 1)
                bone.rotation_mode = 'XYZ'
                bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', old_euler)
                bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                bpy.context.view_layer.update()
                head_error = (bone.head - origin).length
                matrix_error = max(abs(bone.matrix[r][c] - desired[r][c]) for r in range(4) for c in range(4))
                if head_error > 5e-6 or matrix_error > 1e-5:
                    raise ValueError('Leaf ankle rotation moved a pinned head or missed its desired pose')
                operations.append(dict(slot=slot, frame=tick, side=side, added_pitch_radians=angle,
                                       actual_ankle_head_error_m=head_error, actual_desired_matrix_error=matrix_error))
    after = snapshot()
    allowed_names = {bindings[s]['action'] for s in FAMILY}
    preserved = copy.deepcopy(before)
    preserved['actions'] = {n: r for n, r in preserved['actions'].items() if n not in allowed_names}
    if compare(preserved, after):
        raise ValueError('Ankle refinement changed one of the other40 Actions or original source assets')
    allowed_paths = {'pose.bones["foot.' + s + '"].rotation_euler' for s in 'LR' if abs(angles[s]) > 1e-12}
    for name in allowed_names:
        if [r for r in before['actions'][name] if r['path'] not in allowed_paths] != [r for r in after['actions'][name] if r['path'] not in allowed_paths]:
            raise ValueError('Refinement changed a non-ankle Action channel')
    report = copy.deepcopy(old)
    binaries = {}
    for slot in bindings:
        binary, detail = exported(slot)
        if slot not in FAMILY and hashlib.sha256(binary).hexdigest() != old_native[slot]:
            raise ValueError('Refinement changed one of the other40 native clips: ' + slot)
        if slot in old['motion_tuning']:
            binaries[slot] = binary
        if slot in FAMILY:
            previous = decode_tracks((args.study_dir / 'animations' / (slot + '.bin')).read_bytes(), 26)
            fresh = decode_tracks(binary, 26)
            permitted = {19 if s == 'L' else 24 for s in 'LR' if abs(angles[s]) > 1e-12}
            for tick in range(old['motion_tuning'][slot]['duration_ticks'] + 1):
                for i in range(26):
                    a, b = previous[i].sample(tick), fresh[i].sample(tick)
                    indices = range(3, 9) if i in permitted else range(9)
                    if any(a[k] != b[k] for k in indices):
                        raise ValueError('Ankle refinement changed an untouched native joint/channel')
            report['actions'][slot] = dict(report=detail, sha256=hashlib.sha256(binary).hexdigest(), markers=old_markers[bindings[slot]['action']])
    if any([[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] != markers for n, markers in old_markers.items()):
        raise ValueError('A source marker changed')
    report['ankle_refinement'] = dict(original_candidate_sha256=old['candidate_sha256'],
        proof_sha256=sha(args.pitch_proof), proof_helper_sha256=proof['helper_sha256'],
        selected_amplitude_radians=angles, operations=operations, original43_native_sha256=old_native,
        other40_actions_curves_markers_and_native_exact=True, only_leaf_rotation_channels_changed=True,
        untouched_packed_joint_channels_and_all_ankle_translations_scales_exact=True,
        source_ankle_head_invariance='All ancestors and leaf location/scale curves/rest remain exact; leaf rotation cannot move its own head at any fractional clock',
        native_physics_body_profile_pixels_and_descriptors_unchanged=True,
        full_saved_source_native_quarter_floor_sole_hurt_and_join_audit_pending=True)
    embedded = {k: v for k, v in report.items() if k not in ('candidate', 'candidate_sha256')}
    scene['subzero_motion_authoring'] = json.dumps(embedded)
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    for slot, binary in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(binary)
    target_path = output / 'subzero-ground-motions.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target_path))
    bpy.ops.wm.open_mainfile(filepath=str(target_path), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if compare(preserved, snapshot()):
        raise ValueError('Saved other40 source Actions/assets changed')
    if any([[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] != markers for n, markers in old_markers.items()):
        raise ValueError('Saved source marker readback changed')
    for slot in bindings:
        binary, unused = exported(slot)
        expected = binaries[slot] if slot in binaries else (PACKAGE / 'animations' / (slot + '.bin')).read_bytes()
        if binary != expected:
            raise ValueError('Saved source/native readback differs: ' + slot)
    if any(sha(PACKAGE / n) != h for n, h in old['baseline64_files'].items()):
        raise ValueError('Canonical64 inputs changed')
    report.update(candidate=str(target_path), candidate_sha256=sha(target_path), saved_reload_full_source_guard_passed=True)
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(candidate=str(target_path), source_sha256=report['candidate_sha256'],
                         preserved_other40=True, operations=len(operations))))


if __name__ == '__main__':
    main()
