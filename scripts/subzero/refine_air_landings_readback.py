"""Fresh V3 from three accepted private constructions, with no search rerun."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.author_air_motions import sample
from scripts.subzero.air_layout import native_clip
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.subzero.native_specials import local
from scripts.subzero.source_contract import snapshot, compare, retain_original_ids
from scripts.subzero.probe_air_landing_grid import landing_fold_keys, curve_contract

PACKAGE = ROOT / 'extra_characters/SubZero'
CHANGED = ('LANDING_LIGHT', 'LANDING_HEAVY', 'AIR_JUMP_B')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def invalidate(rig, action):
    action.update_tag()
    rig.update_tag(refresh={'OBJECT'})
    bpy.context.scene.frame_set(-3)
    bpy.context.view_layer.update()


def apply_heavy_key2(rig, action, values):
    before = curve_contract(action)
    for c in _curves(action):
        if c.data_path not in values:
            continue
        for key in c.keyframe_points:
            if key.co.x == 2:
                key.co.y = values[c.data_path][c.array_index]
        c.update()
        for key, old in zip(c.keyframe_points, before[c.data_path, c.array_index]):
            if key.co.x != 2:
                key.handle_left, key.handle_right = old[1], old[2]
    invalidate(rig, action)
    after = curve_contract(action)
    for identity, keys in before.items():
        for old, new in zip(keys, after[identity]):
            if identity[0] not in values or old[0][0] != 2:
                if old != new:
                    raise ValueError('Closed heavy-key application changed an undeclared source key/handle')


def apply_air_half_key(rig, action, values):
    before = curve_contract(action)
    path = 'pose.bones["forearm.L"].rotation_euler'
    for curve in _curves(action):
        if curve.data_path != path:
            continue
        key = curve.keyframe_points.insert(5.5, values[curve.array_index], options={'FAST'})
        key.interpolation = 'LINEAR'
        curve.update()
        old_keys = {r[0][0]: r for r in before[path, curve.array_index]}
        for key in curve.keyframe_points:
            if key.co.x in old_keys:
                old = old_keys[key.co.x]
                key.handle_left, key.handle_right = old[1], old[2]
    invalidate(rig, action)
    for identity, keys in before.items():
        actual = curve_contract(action)[identity]
        if identity[0] == path:
            if len(actual) != len(keys) + 1 or [r for r in actual if r[0][0] != 5.5] != keys:
                raise ValueError('AIR_B original integer keys/handles must remain exact')
        elif actual != keys:
            raise ValueError('AIR_B half-key application changed another curve')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    p = argparse.ArgumentParser()
    for name in ('study-dir', 'landing-trial', 'alignment', 'heavy-scalar', 'output-dir'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    folder = args.output_dir.resolve()
    if folder.exists():
        raise FileExistsError('Preserve every first-source and failed candidate')
    old = json.loads((args.study_dir / 'authoring.json').read_text(encoding='utf-8'))
    landing = json.loads(args.landing_trial.read_text(encoding='utf-8'))
    alignment = json.loads(args.alignment.read_text(encoding='utf-8'))
    scalar = json.loads(args.heavy_scalar.read_text(encoding='utf-8'))
    source = Path(old['candidate'])
    if sha(source) != old['candidate_sha256'] or not all(r['pass_all'] and r['source_sha256'] == old['candidate_sha256'] for r in (landing, alignment, scalar)):
        raise ValueError('Same preserved V2 and three completed approved trials required')
    light = next(r for r in landing['landing_candidates'] if r['slot'] == 'LANDING_LIGHT')
    air = next(r for r in alignment['candidates'] if r['slot'] == 'AIR_JUMP_B')
    heavy = scalar['candidates'][0]
    if not light['strict_candidate_pass'] or not air['strict_candidate_pass'] or not heavy['strict_candidate_pass'] or len(scalar['scalar_evaluations']) != 8 or heavy['slot'] != 'LANDING_HEAVY':
        raise ValueError('Only the three independently passing constructions are accepted')
    if any(sha(PACKAGE / n) != h for n, h in old['baseline72_files'].items()):
        raise ValueError('Keep qualified canonical72')
    reference_path = args.study_dir.parent / 'reference-v1/reference.json'
    phase_path = args.study_dir.parent / 'native-phase-v1.json'
    if sha(reference_path) != old['reference_sha256'] or sha(phase_path) != old['native_phase_sha256']:
        raise ValueError('Keep exact own reference/native hidden programs')
    reference = json.loads(reference_path.read_text(encoding='utf-8'))
    phase = json.loads(phase_path.read_text(encoding='utf-8'))
    profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    base = json.loads(scene['subzero_air_original_source_contract'])
    before = snapshot()
    if len(bpy.data.actions) != 53 or len(base['actions']) != 43 or compare(base, before):
        raise ValueError('All43 old Actions/art plus10 new Actions required')
    markers = {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}
    bindings = {s: r for s, r in json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8')).items() if isinstance(r, dict) and 'action' in r}
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))

    def old_export(slot):
        row = bindings[slot]
        data, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            d = manifest['dash_authoring']
            data = dash_clip(data, bytes.fromhex(d['original_root_script_hex']), d['native_reference'])
        return data

    for slot in bindings:
        if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('An old43 source/native clip differs before refinement: ' + slot)
    report = copy.deepcopy(old)
    guides = {(r['slot'], r['tick']): r for r in report['source_ground_guides']}
    folds = {}
    for slot in ('LANDING_LIGHT', 'LANDING_HEAVY'):
        action = bpy.data.actions[old['motion_tuning'][slot]['action_name']]
        folds[slot] = landing_fold_keys(rig, action, slot, guides)
    heavy_action = bpy.data.actions[old['motion_tuning']['LANDING_HEAVY']['action_name']]
    apply_heavy_key2(rig, heavy_action, heavy['source_key2_edits'])
    air_action = bpy.data.actions[old['motion_tuning']['AIR_JUMP_B']['action_name']]
    apply_air_half_key(rig, air_action, air['new_source_basis_euler'])

    def exact_key_guard():
        sample(rig, heavy_action, 2)
        for path, expected in heavy['source_key2_edits'].items():
            bone = rig.pose.bones[path.split('"')[1]]
            actual = bone.location if path.endswith('location') else bone.rotation_euler
            if max(abs(a - b) for a, b in zip(actual, expected)) > 2e-6:
                raise ValueError('Actual heavy source key does not match its closed accepted construction')
        sample(rig, air_action, 5.5)
        if max(abs(a - b) for a, b in zip(rig.pose.bones['forearm.L'].rotation_euler, air['new_source_basis_euler'])) > 2e-6:
            raise ValueError('Actual AIR_B midpoint key does not match its accepted source basis')

    exact_key_guard()
    allowed = {old['motion_tuning'][s]['action_name'] for s in CHANGED}
    if any(d.get('kind') != 'actions' or d.get('name') not in allowed for d in compare(before, snapshot())):
        raise ValueError('Three-Action refinement changed other source/art/rig')
    if markers != {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}:
        raise ValueError('Every source marker must stay exact')
    C = np.eye(4)
    C[:3, :3] = profile['authoring_to_runtime']
    Ci = np.linalg.inv(C)
    bind = [np.asarray(m) for m in runtime_world_matrices(profile)]
    inverse_rest = [np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local)) for j in profile['joints']]
    size = reference['actual_attribute_size']
    fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin', main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'], char_int_head=profile['donor']['character']['table_head'])
    detail = fighter.details['hi']
    geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
    if len(geometry.tris) != 741:
        raise ValueError('Actual selected741 source/native surface required')
    clouds = {}
    for tri in geometry.tris:
        for corner in tri.corners:
            clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
    clouds = {i: np.asarray(sorted(v), float) for i, v in clouds.items()}

    def source_world():
        return [C @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[j['name']].matrix) @ inverse_rest[j['index']] @ Ci @ bind[j['index']] for j in profile['joints']]

    payloads, bodies, protected, actions = {}, {}, {}, {}
    for slot, row in old['motion_tuning'].items():
        action = bpy.data.actions[row['action_name']]
        body, detail = export_action(profile, rig, action, loop=row['loop'])
        native = native_clip(slot, body, reference)
        if slot not in CHANGED:
            if snapshot()['actions'][action.name] != before['actions'][action.name] or body != (args.study_dir / 'body-animations' / (slot + '.bin')).read_bytes() or native != (args.study_dir / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('One of the seven other new source Actions/BINs changed: ' + slot)
            protected[slot] = dict(source_curves_exact=True, body_sha256=hashlib.sha256(body).hexdigest(), native_sha256=hashlib.sha256(native).hexdigest())
        if slot == 'LANDING_LIGHT' and hashlib.sha256(body).hexdigest() != light['native_body_sha256']:
            raise ValueError('Light source no longer reproduces accepted native construction')
        if slot == 'LANDING_HEAVY' and hashlib.sha256(body).hexdigest() != heavy['native_body_sha256']:
            raise ValueError('Heavy source no longer reproduces selected closed-solve native construction')
        if slot == 'AIR_JUMP_B' and (body != (args.study_dir / 'body-animations' / (slot + '.bin')).read_bytes() or native != (args.study_dir / 'animations' / (slot + '.bin')).read_bytes()):
            raise ValueError('All AIR_B body/native bytes and opaque root span must remain exact')
        actions[slot] = dict(action=action.name, report=detail, body_sha256=hashlib.sha256(body).hexdigest(), sha256=hashlib.sha256(native).hexdigest(), markers=old['actions'][slot]['markers'], native_flags=old['actions'][slot]['native_flags'])
        bodies[slot], payloads[slot] = body, native
    # Original foot targets remain authoritative; refresh only actual distances
    # and derived hip metadata for the changed landing constructions.
    for slot in ('LANDING_LIGHT', 'LANDING_HEAVY'):
        for tick in range(old['motion_tuning'][slot]['duration_ticks'] + 1):
            stored = guides[slot, tick]
            sample(rig, bpy.data.actions[old['motion_tuning'][slot]['action_name']], tick)
            errors = {side: (rig.pose.bones['foot.' + side].head - Vector(target)).length for side, target in stored['targets'].items()}
            if max(errors.values(), default=0) > 5e-5:
                raise ValueError('Saved V3 source changed an original explicit landing foot target')
            if tick in (1, 2):
                stored['acting']['source_pelvis_vertical_acting_m'] = heavy['selected_h'] if slot == 'LANDING_HEAVY' and tick == 2 else folds[slot][tick - 1]['new_common_hip_shift_m']
                for reach in stored['acting']['reach']:
                    if reach['kind'] != 'leg':
                        continue
                    side = reach['side']
                    distance = (rig.pose.bones['foot.' + side].head - rig.pose.bones['thigh.' + side].head).length
                    a, b = reach['upper_length_m'], reach['lower_length_m']
                    reach.update(requested_distance_m=distance, reach_reserve_m=min(distance - abs(a - b), a + b - distance), target_error_m=errors[side])
            world = source_world()
            stored.update(source_grounded_foot_error_m=errors, actual_source_ground_floor_native=min(float((v @ world[i][:3, :3].T + world[i][:3, 3])[:, 1].min()) * size for i, v in clouds.items()))
    roots = {(r['slot'], r['tick']): r for r in phase['root_rows'] if r['initial_facing'] == 1}

    def composed(slot, tick):
        sample(rig, bpy.data.actions[old['motion_tuning'][slot]['action_name']], tick)
        values = source_world()
        prefix = np.asarray(local(roots[slot, tick]['actual_root_trs'])) if (slot, tick) in roots and slot != 'RUN_TURN' else np.eye(4)
        return [prefix @ m for m in values]

    def visible_error(left, right):
        return max(float(np.linalg.norm((v @ left[i][:3, :3].T + left[i][:3, 3]) - (v @ right[i][:3, :3].T + right[i][:3, 3]), axis=1).max()) * size for i, v in clouds.items())

    sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0)
    neutral = source_world()
    sample(rig, bpy.data.actions[bindings['RUN']['action']], 0)
    run = source_world()
    joins = []

    def join(name, left, right):
        error = visible_error(left, right)
        joins.append(dict(name=name, actual_source_composed_vertex_native=error, limit_native=.003, calculated_rigid_FK_evaluated_skin_audit_still_pending=True))
        if error > .003:
            raise ValueError('Reevaluated complete741 source boundary differs: ' + name)

    join('RunTurn0_to_actual_owned_RUN0', composed('RUN_TURN', 0), run)
    end = old['motion_tuning']['RUN_TURN']['duration_ticks']
    for facing in (-1, 1):
        before_top = np.asarray(local((0, facing * np.pi / 2, 0, 0, 0, 0, 1, 1, 1)))
        after_top = np.asarray(local((0, -facing * np.pi / 2, 0, 0, 0, 0, 1, 1, 1)))
        join('RunTurn_terminal_opposed_TopN_to_RUN0_facing' + str(facing), [before_top @ m for m in composed('RUN_TURN', end)], [after_top @ m for m in run])
    for slot in ('JUMP_F', 'JUMP_B'):
        join(slot + '0_to_shared_squat3', composed(slot, 0), composed('JUMP_SQUAT', 3))
    for slot, row in old['motion_tuning'].items():
        if slot == 'RUN_TURN':
            continue
        if slot not in ('JUMP_F', 'JUMP_B'):
            join(slot + '0_to_shared_neutral', composed(slot, 0), neutral)
        if slot == 'AIR_JUMP_B':
            root = roots[slot, row['duration_ticks']]
            prefix = np.asarray(local(root['actual_root_trs']))
            compensation = np.eye(4)
            compensation[:3, 3] = root['prospective_pelvis_translation_native']
            join('AIR_JUMP_B_terminal_with_retained_root', composed(slot, row['duration_ticks']), [prefix @ compensation @ m for m in neutral])
            if visible_error([prefix @ compensation @ m for m in neutral], neutral) > 2:
                raise ValueError('Retained root versus ejection residual exceeds unchanged2 limit')
        else:
            join(slot + '_terminal_to_neutral', composed(slot, row['duration_ticks']), neutral)
    join('shared_squat_complete3_to4_hold', composed('JUMP_SQUAT', 3), composed('JUMP_SQUAT', 4))
    if len(joins) != 22:
        raise ValueError('All22 source joins are required')
    report.update(actions=actions, source_composed_full_body_joins=joins,
                  previous_V2_source_composed_full_body_joins=old['source_composed_full_body_joins'],
                  landing_midpoint_refinement=dict(previous_candidate=str(source), previous_sha256=sha(source), landing_trial_sha256=sha(args.landing_trial), alignment_sha256=sha(args.alignment), heavy_scalar_sha256=sha(args.heavy_scalar), changed_new_actions=list(CHANGED), light_fold_keys=folds['LANDING_LIGHT'], heavy_fold_keys=folds['LANDING_HEAVY'], heavy_closed_selected_h=heavy['selected_h'], heavy_source_key2_edits=heavy['source_key2_edits'], AIR_B_fractional_key=5.5, AIR_B_source_euler=air['new_source_basis_euler'], AIR_B_native_body_RAW_exact=True, protected_other_seven=protected, scalar_search_rerun=False, all_original_foot_targets_preserved=True),
                  strict_full_quarter_hurt_evaluated_native_world_and_visuals_pending=True)
    for slot in bindings:
        if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('An original43 native clip changed during refinement')
    folder.mkdir(parents=True)
    (folder / 'animations').mkdir()
    (folder / 'body-animations').mkdir()
    for slot in bodies:
        (folder / 'animations' / (slot + '.bin')).write_bytes(payloads[slot])
        (folder / 'body-animations' / (slot + '.bin')).write_bytes(bodies[slot])
    report['newly_retained_zero_user_ids'] = retain_original_ids()
    for key in ('candidate', 'candidate_sha256', 'saved_readback_passed', 'all43_original_actions_and43_original_clips_and72_files_exact'):
        report.pop(key, None)
    scene['subzero_air_authoring'] = json.dumps(report)
    candidate = folder / 'subzero-air-motions.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    heavy_action = bpy.data.actions[old['motion_tuning']['LANDING_HEAVY']['action_name']]
    air_action = bpy.data.actions[old['motion_tuning']['AIR_JUMP_B']['action_name']]
    exact_key_guard()
    reloaded = snapshot()
    if compare(base, reloaded) or any(d.get('kind') != 'actions' or d.get('name') not in allowed for d in compare(before, reloaded)) or len(bpy.data.actions) != 53:
        raise ValueError('Save/reload changed original source/art/rig/unused IDs or another Action')
    if markers != {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}:
        raise ValueError('Save/reload changed original markers')
    for slot in bindings:
        if old_export(slot) != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Reload changed an original43 native clip')
    for slot, row in old['motion_tuning'].items():
        body, unused = export_action(profile, rig, bpy.data.actions[row['action_name']], loop=row['loop'])
        if body != bodies[slot] or native_clip(slot, body, reference) != payloads[slot]:
            raise ValueError('Reload changed one of ten expected source/native clips')
    if sha(source) != old['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in old['baseline72_files'].items()):
        raise ValueError('V3 author changed preserved V2 or qualified72')
    report.update(candidate=str(candidate), candidate_sha256=sha(candidate), saved_readback_passed=True,
                  all43_original_actions_and43_original_clips_and72_files_exact=True)
    write(folder / 'authoring.json', report)
    print(json.dumps(dict(pass_all=True, candidate=str(candidate), candidate_sha256=sha(candidate), authoring_sha256=sha(folder / 'authoring.json'), source_actions=53, old_native_clips_preserved=43, other_seven_new_source_actions_preserved=True, AIR_B_native_body_exact=True, source_joins=len(joins))), flush=True)


if __name__ == '__main__':
    main()
