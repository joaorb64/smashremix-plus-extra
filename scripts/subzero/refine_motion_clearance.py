"""Matched RUN/Brake two-key model-pelvis lift; gameplay/root motion stays exact."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.dash_data import native_clip

PACKAGE = ROOT / 'extra_characters/SubZero'
KEYS = (4, 5)
FAMILY = ('RUN', 'RUN_BRAKE')
LIFT_NATIVE = .25


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bump(tick):
    """Linear source-key interpolation, zero outside the existing keys3..6."""
    return max(0., min(1., tick - 3., 6. - tick))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--floor-scan', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    old = json.loads((args.study_dir / 'authoring.json').read_text(encoding='utf-8'))
    floor = json.loads(args.floor_scan.read_text(encoding='utf-8'))
    source, output = Path(bpy.data.filepath).resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve prior candidate/evidence')
    if sha(source) != old['candidate_sha256'] or floor['source_sha256'] != old['candidate_sha256']:
        raise ValueError('Use the exact saved V6 source and completed quarter scan')
    if not floor['pass_all'] or floor['actual_quarter_poses'] != 1347:
        raise ValueError('A complete native quarter measurement is required')
    violations = [(r['slot'], r['frame']) for r in floor['poses']
                  if r['body_floor_delta_native'] < -2 or min(r['sole_delta_native'].values()) < -2
                  or r['maximum_planted_sole_delta_native'] > 2]
    if violations != [('RUN', 4.5), ('RUN_BRAKE', 4.5)]:
        raise ValueError('Address exactly the two measured Run/Brake4.5 all-boot violations')
    if any(sha(PACKAGE / n) != h for n, h in old['baseline64_files'].items()):
        raise ValueError('Qualified64 canonical inputs changed')
    profile = load_profile(PACKAGE / 'profile.json')
    tie = profile['joints'][20]
    if tie['name'] != 'hip.R' or tie['bind_local']['translation'][1] != -76.125:
        raise ValueError('The measured hip.R TY half-cell contract changed')
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    delta_source = conversion.inverted().to_3x3() @ Vector((0, LIFT_NATIVE, 0))
    if max(abs(delta_source[i] - (0, 0, .00075)[i]) for i in range(3)) > 1e-9:
        raise ValueError('Reassess the measured native-up/source conversion')
    size = old['motion_tuning']['RUN']['default_actor_size']
    predicted = []
    for record in floor['poses']:
        lift = LIFT_NATIVE * size * bump(record['frame']) if record['slot'] in FAMILY else 0.
        feet = {k: v + lift for k, v in record['sole_delta_native'].items()}
        support = max((abs(feet[str(i)]) for i, side in ((19, 'L'), (24, 'R'))
                       if side in record['support']), default=0.)
        if record['body_floor_delta_native'] + lift < -2 or min(feet.values()) < -2 or support > 2:
            raise ValueError('The exact native translation-grid proposal lacks quarter floor/sole headroom')
        if lift:
            predicted.append(dict(slot=record['slot'], frame=record['frame'], default_native_lift=lift,
                                  sole_delta_native=feet, maximum_support_error_native=support,
                                  body_floor_delta_native=record['body_floor_delta_native'] + lift))
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
    bindings = {s: r for s, r in json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8')).items()
                if isinstance(r, dict) and 'action' in r}
    bindings.update({s: dict(action=r['action_name'], loop=r['loop']) for s, r in old['motion_tuning'].items()})
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    before = snapshot()
    if len(before['actions']) != 43 or len(bindings) != 43:
        raise ValueError('Preserve the actual43 Action/native inventory')
    allowed_names = {bindings[slot]['action'] for slot in FAMILY}
    markers = {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}

    def exported(slot):
        row = bindings[slot]
        data, report = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = manifest['dash_authoring']
            data = native_clip(data, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        return data, report

    original_native = {}
    for slot in bindings:
        data, unused = exported(slot)
        path = args.study_dir / 'animations' / (slot + '.bin') if slot in old['motion_tuning'] else PACKAGE / 'animations' / (slot + '.bin')
        if data != path.read_bytes():
            raise ValueError('Saved source/native input mismatch: ' + slot)
        original_native[slot] = sha(path)
    location_path = 'pose.bones["pelvis"].location'
    for name in allowed_names:
        action = bpy.data.actions[name]
        location_curves = [c for c in _curves(action) if c.data_path == location_path]
        if sorted(c.array_index for c in location_curves) != [0, 1, 2]:
            raise ValueError('Refine only the three existing model-pelvis translation curves')
        for curve in location_curves:
            for tick in KEYS:
                points = [k for k in curve.keyframe_points if k.co.x == tick]
                if len(points) != 1 or points[0].interpolation != 'LINEAR':
                    raise ValueError('Require existing linear keys; no added sample or timing change')

    # Actual evaluated source feet establish the keyed source ceiling too.
    foot_indices = {}
    for obj in scene.objects:
        if obj.type == 'MESH' and not obj.hide_render:
            groups = {g.index: g.name for g in obj.vertex_groups}
            foot_indices[obj.name] = {side: [v.index for v in obj.data.vertices
                if any(groups[g.group] == 'foot.' + side and abs(g.weight - 1) < 1e-6 for g in v.groups)] for side in 'LR'}

    def source_foot_minima(current_action, tick):
        rig.animation_data.action = current_action
        rig.animation_data.action_slot = current_action.slots[0]
        whole = math.floor(tick)
        scene.frame_set(whole, subframe=tick - whole)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        result = {side: math.inf for side in 'LR'}
        for name, indices in foot_indices.items():
            obj = scene.objects[name].evaluated_get(graph)
            mesh = obj.to_mesh()
            matrix = conversion @ obj.matrix_world
            for side in 'LR':
                for i in indices[side]:
                    result[side] = min(result[side], (matrix @ mesh.vertices[i].co).y * size)
            obj.to_mesh_clear()
        if any(not math.isfinite(v) for v in result.values()):
            raise ValueError('Actual source foot clouds must be present')
        return result

    baseline = source_foot_minima(bpy.data.actions[bindings['IDLE']['action']], 0)
    before_source = {(slot, tick): source_foot_minima(bpy.data.actions[bindings[slot]['action']], tick)
                     for slot in FAMILY for tick in KEYS}
    operations = []
    for slot, tick in ((s, t) for s in FAMILY for t in KEYS):
        action = bpy.data.actions[bindings[slot]['action']]
        location_curves = [c for c in _curves(action) if c.data_path == location_path]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(tick)
        bpy.context.view_layer.update()
        bone = rig.pose.bones['pelvis']
        matrix = bone.matrix.copy()
        desired = Matrix.Translation(delta_source) @ matrix
        parent = bone.parent
        basis = ((parent.matrix @ parent.bone.matrix_local.inverted()) if parent else Matrix.Identity(4)) @ bone.bone.matrix_local
        local_delta = basis.to_3x3().inverted() @ delta_source
        # Drop mathematical-zero roundoff, preserving those source curves RAW.
        local_delta = [0. if abs(v) < 1e-10 else v for v in local_delta]
        # Edit existing locations only, keeping all rotations/handles elsewhere exact.
        for curve in location_curves:
            difference = local_delta[curve.array_index]
            if not difference:
                continue
            key = next(k for k in curve.keyframe_points if k.co.x == tick)
            key.co.y += difference
            key.handle_left.y += difference
            key.handle_right.y += difference
        # Existing keys remain sorted and LINEAR. FCurve.update would recompute
        # automatic handles on adjacent UNCHANGED keys despite those handles
        # having no role in linear evaluation. Tag the edited ID instead.
        action.update_tag()
        scene.frame_set(tick)
        bpy.context.view_layer.update()
        error = max(abs(bone.matrix[r][c] - desired[r][c]) for r in range(4) for c in range(4))
        if error > 2e-6:
            raise ValueError('Model-pelvis key missed its measured source-up translation')
        operations.append(dict(slot=slot, frame=tick, native_up_increment=LIFT_NATIVE,
                               source_world_translation=list(delta_source), source_matrix_error=error))
    after = snapshot()
    preserved = copy.deepcopy(before)
    for name in allowed_names:
        del preserved['actions'][name]
    if compare(preserved, after):
        raise ValueError('One of the other41 Actions or original source assets changed')
    for name in allowed_names:
        old_curves = before['actions'][name]
        fresh_curves = after['actions'][name]
        if [c for c in old_curves if c['path'] != location_path] != [c for c in fresh_curves if c['path'] != location_path]:
            raise ValueError('Run/Brake changed a non-pelvis-location curve')
        for previous, fresh in zip(old_curves, fresh_curves):
            if previous['path'] == location_path:
                if len(previous['keys']) != len(fresh['keys']):
                    raise ValueError('Run/Brake translation key count changed')
                for left, right in zip(previous['keys'], fresh['keys']):
                    if left[0][0] not in KEYS and left != right:
                        raise ValueError('Run/Brake translation changed outside keys4/5: ' + json.dumps(dict(action=name,index=previous['index'],before=left,after=right)))
    actual_source_keys = []
    for slot, tick in ((s, t) for s in FAMILY for t in KEYS):
        action = bpy.data.actions[bindings[slot]['action']]
        minima = source_foot_minima(action, tick)
        guide = next(g for g in old['source_support_guides'] if g['slot'] == slot and g['frame'] == tick)
        deltas = {side: minima[side] - baseline[side] for side in 'LR'}
        flat = [side for side, path in guide['source_path'].items() if path['planted'] and guide['source_weight'] == 1]
        if min(deltas.values()) < -2 or any(abs(deltas[side]) > 2 for side in set(guide['support']) | set(flat)):
            raise ValueError('Actual keyed source sole exceeds unchanged2-unit support limit')
        if any(abs(minima[s] - before_source[slot, tick][s] - LIFT_NATIVE * size) > .0003 for s in 'LR'):
            raise ValueError('Actual source foot movement differs from common ancestor lift')
        actual_source_keys.append(dict(slot=slot, frame=tick, actual_evaluated_source_sole_deltas_default_native=deltas,
                                       source_support=guide['support']))
    report = copy.deepcopy(old)
    binaries = {}
    packed_differences = []
    tie_rows = []
    for slot in bindings:
        data, detail = exported(slot)
        if slot not in FAMILY and hashlib.sha256(data).hexdigest() != original_native[slot]:
            raise ValueError('One of the other41 native clips changed: ' + slot)
        if slot in old['motion_tuning']:
            binaries[slot] = data
        if slot in FAMILY:
            previous = decode_tracks((args.study_dir / 'animations' / (slot + '.bin')).read_bytes(), 26)
            fresh = decode_tracks(data, 26)
            # Measured V9: the unchanged source hip.R local TY lies exactly on
            # a .25-native half-cell. Only key5 changes rounding endpoint;
            # keys4/6 are fixed, so every fractional alias has this exact fade.
            for tick, left, right in ((4, -305., -305.), (5, -304., -305.), (6, -304., -304.)):
                if (previous[20].sample(tick)[4], fresh[20].sample(tick)[4]) != (left, right):
                    raise ValueError('The observed fixed-channel half-cell endpoints differ')
            for step in range(old['motion_tuning'][slot]['duration_ticks'] * 4 + 1):
                tick = step / 4
                for i in range(26):
                    left, right = previous[i].sample(tick), fresh[i].sample(tick)
                    for c in range(9):
                        expected = bump(tick) if i == 1 and c == 4 else 0.  # Packed TY grid is .25native.
                        if i == 20 and c == 4:
                            expected = -max(0., 1. - abs(tick - 5.))
                            if expected:
                                if max(abs(v / 4 - tie['bind_local']['translation'][1]) for v in (left[c], right[c])) > .125:
                                    raise ValueError('Measured half-cell alias exceeds the original fixed-link codec bound')
                                tie_rows.append(dict(slot=slot,frame=tick,joint=i,bone='hip.R',channel='ty',
                                    old_packed=left[c],new_packed=right[c],exact_expected_packed_delta=expected,
                                    old_and_new_within_original_fixed_link_bound_native=.125))
                        if abs(right[c] - left[c] - expected) > 1e-8:
                            factor = (512.,512.,512.,4.,4.,4.,4096.,4096.,4096.)[c]
                            packed_differences.append(dict(slot=slot,frame=tick,joint=i,bone=profile['joints'][i]['name'],
                                channel=('rx','ry','rz','tx','ty','tz','sx','sy','sz')[c],channel_index=c,
                                old_packed=left[c],new_packed=right[c],expected_packed_delta=expected,
                                actual_packed_delta=right[c]-left[c],old_unscaled=left[c]/factor,
                                new_unscaled=right[c]/factor,expected_unscaled_delta=expected/factor))
            report['actions'][slot] = dict(report=detail, sha256=hashlib.sha256(data).hexdigest(), markers=markers[bindings[slot]['action']])
    if packed_differences:
        raise ValueError('Exact packed TY-only guard failed: '+json.dumps(dict(total_differences=len(packed_differences),rows=packed_differences)))
    if len(tie_rows) != 14:
        raise ValueError('Require exactly the fourteen observed fractional hip.R TY aliases')
    for guide in report['source_support_guides']:
        if guide['slot'] in FAMILY and guide['frame'] in KEYS:
            for target in guide['source_foot_targets'].values():
                target[2] += delta_source.z
            guide['source_pelvis_dip_m'] -= delta_source.z
            guide['source_model_pelvis_grid_lift_m'] = delta_source.z
            guide['source_foot_targets_after_common_ancestor_translation'] = True
    if any([[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] != v for n, v in markers.items()):
        raise ValueError('Any source marker changed')
    report['pelvis_grid_refinement'] = dict(original_candidate_sha256=old['candidate_sha256'], floor_scan_sha256=sha(args.floor_scan),
        original43_native_sha256=original_native, model_native_up_increment=LIFT_NATIVE,
        keys=list(KEYS), operations=operations, pure_common_translation_prediction_all1347_native_quarters_pass=True,
        common_translation_prediction_before_measured_right_hip_alias=predicted, actual_keyed_source_foot_clearance=actual_source_keys,
        other41_actions_curves_markers_and_native_exact=True, all_source_rotations_scales_and_other_locations_exact=True,
        native_packed_pelvis_ty_one_grid_at_keys4_5=True,
        measured_representation_exception=dict(joint=20,bone='hip.R',channel='ty',source_bind_value_native=-76.125,
            source_hip_curves_unchanged=True,only_integer_rounding_switch_key=5,source_hip_placement_unchanged=True,
            quarter_rows=tie_rows,all_other_packed_fields_exact=True,original_fixed_link_codec_bound_native=.125,
            native_bytes_are_unpatched_shared_exporter_output=True,full_unchanged_actual_geometry_audit_pending=True),
        existing_linear_keys_only_no_sort_or_neighbor_handle_recalculation=True,
        source_ankle_heads_moved='All descendants share +.00075 source-world Z at keys4/5, linearly faded to zero at3/6; updated guide targets and dip record this model-local acting correction',
        root_topn_ecb_physics_backstroke_descriptors_and_relative_geometry_unchanged=True,
        full_saved_source_native_quarter_floor_sole_hurt_and_join_audit_pending=True)
    scene['subzero_motion_authoring'] = json.dumps({k: v for k, v in report.items() if k not in ('candidate', 'candidate_sha256')})
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    target = output / 'subzero-ground-motions.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if compare(preserved, snapshot()):
        raise ValueError('Saved source other41 Actions/assets changed')
    if any([[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] != v for n, v in markers.items()):
        raise ValueError('Saved source marker changed')
    if compare(after, snapshot()):
        raise ValueError('Full modified source Action/curve/key/asset snapshot changed after save/reload')
    for slot in bindings:
        data, unused = exported(slot)
        expected = binaries[slot] if slot in binaries else (PACKAGE / 'animations' / (slot + '.bin')).read_bytes()
        if data != expected:
            raise ValueError('Saved source/native readback differs: ' + slot)
    if any(sha(PACKAGE / n) != h for n, h in old['baseline64_files'].items()):
        raise ValueError('Canonical64 inputs changed')
    report.update(candidate=str(target), candidate_sha256=sha(target), saved_reload_full_source_guard_passed=True)
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(source_sha256=report['candidate_sha256'], operations=len(operations), other41_preserved=True)))


if __name__ == '__main__':
    main()
