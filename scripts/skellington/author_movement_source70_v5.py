"""Append five reviewed movement takes, audit, save/reopen and export privately.

The original65 scene remains a real owned role for the unchanged hill proof.
No canonical install, build, engine edit, physics-height change or render.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys
import traceback

import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington import movement_jump_pose_v4 as POSE
from scripts.skellington import movement_native_export_v1 as NATIVE
from scripts.skellington.movement_rotation_cubic_v1 import decode_mixed
from scripts.skellington import polish_airborne as AIR
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials
from scripts.skellington_humanoid.profile import load_profile, set_walk_animation_length
from scripts.skellington_humanoid.rig import runtime_world_matrices
from scripts.skellington_humanoid.bindings import OUTPUTS, build_model_data
from scripts.skellington_humanoid.export_model import export_model, collect_triangles
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
from scripts.skellington.moves import build_move_data
from scripts.skellington.native_motion import carry_native_tracks
from scripts.skellington.shield_pose import build_shield_pose

PARENT = ROOT / 'artifacts/skellington/movement-recovery-private-20261209-v1/package'
STAGE = PARENT.parent / 'movement-recovery-stage.json'
STAGE_SHA = '4be2469954bf90df5e7c530bb225cb38b599e19a78a1718a873a0a34eaa51ded'
REVIEW = ROOT / 'artifacts/skellington/movement-source-review-20261209-v1/worker-baseline-critical-review-v1.json'
REVIEW_SHA = 'ebc83491da1500d65ed757f4c56ca398e0dc70381540f2fc387c31ea64e719c1'


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def frozen(ready):
    for name, digest in ready['consumed_RAW'].items():
        need(sha(ROOT / name) == digest, 'Frozen computational input changed: ' + name)


def worlds(profile, tracks, clock):
    """Same native16 Float32 matrix construction as the existing Blender test."""
    result = []
    for joint in profile['joints']:
        values = unpack_pose(tracks[joint['index']].sample(clock))
        local = Matrix.LocRotScale(Vector(values[3:6]),
            Euler(values[:3], 'XYZ').to_quaternion(), Vector(values[6:9]))
        result.append(local if joint['parent'] is None else result[joint['parent']] @ local)
    return [np.asarray(frame, float) for frame in result]


def export_all(profile, rig, bindings, donor):
    main, model, model_report = export_model(profile, rig,
        (donor / 'main.bin').read_bytes(), (donor / 'character.bin').read_bytes())
    files, reports = {'main.bin': main, 'character.bin': model}, {}
    for slot, binding in bindings.items():
        timing = {k: binding[k] for k in ('start', 'end', 'duration_ticks') if k in binding}
        action = bpy.data.actions[binding['action']]
        data, report = export_action(profile, rig, action, loop=binding['loop'], **timing)
        data, report = carry_native_tracks(data, report, slot, donor)
        report['markers'] = {m.name: m.frame for m in action.pose_markers}
        files['animations/' + slot + '.bin'], reports[slot] = data, report
    files['main.bin'] = set_walk_animation_length(files['main.bin'], profile, reports['WALK']['duration_ticks'])
    files['main.bin'], files['shield_pose.bin'], shield = build_shield_pose(
        profile, donor, files['animations/SHIELD.bin'], files['main.bin'])
    model_report['main_sha256'] = hashlib.sha256(files['main.bin']).hexdigest()
    files['model_data.asm'] = build_model_data(profile, model_report)
    files['moves_data.asm'] = build_move_data(reports, model_report)
    need(set(files) == set(OUTPUTS), 'Complete actual ordinary68 output domain required')
    return files, reports, model_report, shield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing single lease required')
    ready = json.loads(args.readiness.read_bytes())
    frozen(ready)
    need(sha(STAGE) == STAGE_SHA and sha(REVIEW) == REVIEW_SHA, 'Actual stage and personally reviewed baseline required')
    stage = json.loads(STAGE.read_bytes())
    need(stage['pass_all'] and inventory(PARENT) == stage['private105_RAW'], 'Exact private105 parent required')
    out = args.output.absolute()
    need(out == ROOT / 'artifacts/skellington/movement-source70-20261209-v5' and not os.path.lexists(out),
         'Fresh fixed owned source study required')
    for p in (*reversed(out.parents), out):
        if os.path.lexists(p):
            need(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 0x400, 'Reparse output refused')
    need(args.donor_dir.resolve() == (PARENT.parent / 'fresh-regeneration/donor').resolve(), 'Actual matched fresh donor required')
    out.mkdir(parents=True)
    result = dict(schema='skellington-movement-source70-private107-v5', pass_all=False,
        source_saved=False, native_CPU_GPU_or_install_accepted=False, geometry_rows=[], joins=[])
    def save():
        (out / 'authoring.json').write_bytes(encoded(result))
    try:
        before = inventory(PARENT)
        profile = load_profile(PARENT / 'profile.json')
        bindings = json.loads((PARENT / 'animation_sources.json').read_bytes())
        entry = json.loads((PARENT / 'entry_sources.json').read_bytes())
        need(sha(PARENT / 'skellington.blend') == entry['original_source_sha256'], 'Preserved original65 entry authority required')
        bpy.ops.wm.open_mainfile(filepath=str(PARENT / 'skellington.blend'), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        old65 = {a.name: action_fingerprint(a) for a in bpy.data.actions}
        need(len(old65) == 65 and old65 == entry['original_action_fingerprints'], 'Actual original65 Action fingerprints required')
        assets, materials = asset_fingerprints(), fingerprint_materials()
        need((bpy.context.scene.render.fps, bpy.context.scene.render.fps_base) == (60, 1.), 'Original60Hz source timing required')
        result['pose_progress'] = []
        def pose_progress(record):
            result['pose_progress'].append(record)
            save()
        pose_report = POSE.append_study(rig, profile, bindings, observe=pose_progress)
        result['pose_construction'] = pose_report
        save()
        active = json.loads(json.dumps(bindings))
        for slot, name in POSE.NAMES.items():
            active[slot]['action'] = name
        files, reports, model_report, shield, linear_RAW = NATIVE.export_all(profile, rig, active, args.donor_dir, enable_movement_codec=True)
        need(linear_RAW == ready['V4_linear68_RAW'], 'Fresh scene must preserve all68 V4 integer-source LIN reference bytes')
        result['all68_V4_linear_references_exact'] = True
        result['native_six_rotation_codec'] = {slot: row['movement_rotation_codec'] for slot, row in reports.items() if 'movement_rotation_codec' in row}
        changed_files = {'animations/' + slot + '.bin' for slot in POSE.NAMES}
        need({name for name, data in files.items() if data != (PARENT / name).read_bytes()} == changed_files,
             'Only the five declared ordinary motion payloads may change')
        generated = out / 'generated'
        for name, data in files.items():
            path = generated / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        all_triangles = collect_triangles(profile, rig)
        # These five actions have no head-take/scare presentation events.
        # Their actual visible display is the ordinary body/head, while every
        # inactive variant is still protected by full model RAW equality.
        need(all(not any(m.name.startswith(('HEAD_', 'SCARE_')) for m in bpy.data.actions[name].pose_markers)
                 for name in POSE.NAMES.values()), 'Ordinary-head presentation required for the selected movement takes')
        triangles = [t for t in all_triangles if t.get('role') is None]
        result['geometry_scope'] = dict(all_exported_faces=len(all_triangles),
            active_ordinary_faces=len(triangles), ordinary_head_only=True,
            all_inactive_head_variant_model_bytes_protected=True,
            source_eval='Exact full-weight rigid source bones, not live game/RSP execution')
        points = np.asarray([p for t in triangles for p in t['vertices']], float)
        rounded = np.asarray([[round(float(x)) for x in p] for p in points], float)
        owners = np.asarray([t['joint'] for t in triangles for _ in range(3)], int)
        groups = {int(i): np.where(owners == i)[0] for i in set(owners.tolist())}
        conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
        inverse = conversion.inverted()
        bind = runtime_world_matrices(profile)
        rest_inverse = [rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
        names = {j['name']: j['index'] for j in profile['joints']}
        boot = {side: np.where(np.isin(owners, [names[n + '.' + side] for n in ('shin', 'ankle', 'foot')]))[0] for side in 'LR'}
        size = struct.unpack_from('>f', files['main.bin'], profile['engine']['attribute_offset'])[0]
        def source_matrices(action, tick):
            AIR._sample(rig, action, tick)
            basis = np.asarray([[list(row) for row in rig.pose.bones[j['name']].matrix_basis] for j in profile['joints']], float)
            matrices = [np.asarray(conversion @ rig.matrix_world @ rig.pose.bones[j['name']].matrix @
                rest_inverse[j['index']] @ inverse @ bind[j['index']], float) for j in profile['joints']]
            return basis, matrices
        def cloud(frames, coordinates):
            result_ = np.empty_like(points)
            for owner, ids in groups.items():
                result_[ids] = coordinates[ids] @ frames[owner][:3, :3].T + frames[owner][:3, 3]
            return result_ * size
        idle_action = bpy.data.actions[bindings['IDLE']['action']]
        idle_basis, idle_frames = source_matrices(idle_action, 0)
        idle_cloud = cloud(idle_frames, points)
        idle_floor = {s: float(idle_cloud[ids, 1].min()) for s, ids in boot.items()}
        reference_basis = np.load(ROOT / ready['V4_source797_basis_archive'], allow_pickle=False)
        maximum_source_V4_error = 0.
        arrays = {}
        cached_source_frames, cached_native_frames = [], []
        for slot, name in POSE.NAMES.items():
            tracks = decode_mixed(slot, files['animations/' + slot + '.bin'])
            for q in range(4 * POSE.DURATIONS[slot] + 1):
                tick = q / 4
                basis, source = source_matrices(bpy.data.actions[name], tick)
                maximum_source_V4_error = max(maximum_source_V4_error, float(np.abs(basis-reference_basis[f'{slot}_{q}']).max()))
                native = worlds(profile, tracks, tick)
                a, b = cloud(source, points), cloud(native, rounded)
                maximum = float(np.linalg.norm(a - b, axis=1).max())
                immutable = float(max(abs(basis[i] - idle_basis[i]).max() for i in profile['authoring']['immutable_joints']))
                row = dict(slot=slot, tick=tick, source_native_world_maximum=maximum,
                    immutable_basis_error=immutable, lower_leg_support_relative_Idle_world={})
                result['geometry_rows'].append(row)
                for side, ids in boot.items():
                    row['lower_leg_support_relative_Idle_world'][side] = dict(
                        source=float(a[ids, 1].min() - idle_floor[side]),
                        native=float(b[ids, 1].min() - idle_floor[side]))
                arrays[f'{slot}_{q}'] = basis
                cached_source_frames.append(source)
                cached_native_frames.append(native)
                if q % 16 == 0:
                    save()
                row['geometry_pass'] = bool(math.isfinite(maximum) and maximum <= 2.)
                row['immutable_pass'] = bool(immutable <= 2e-5)
                row['support_pass'] = bool(slot != 'USP_GROUND' or all(math.isfinite(v[k]) and abs(v[k]) <= 2.
                    for v in row['lower_leg_support_relative_Idle_world'].values() for k in ('source', 'native')))
                row['violations'] = [name for name in ('geometry', 'immutable', 'support') if not row[name+'_pass']]
            for tick in (0, POSE.DURATIONS[slot]):
                actual_basis, _ = source_matrices(bpy.data.actions[name], tick)
                reference = idle_basis if slot == 'USP_GROUND' else source_matrices(bpy.data.actions[bindings[slot]['action']], tick)[0]
                error = float(np.abs(actual_basis - reference).max())
                result['joins'].append(dict(slot=slot, tick=tick, reference='IDLE0' if slot == 'USP_GROUND' else 'unchanged original jump endpoint', basis_error=error))
                result['joins'][-1]['pass_bound'] = bool(error <= 2e-5)
        need(len(result['geometry_rows']) == 797 and len(result['joins']) == 10, 'Complete five-motion797 quarters and ten endpoint joins required')
        result['source797_observations_complete'] = True
        result['maximum_V4_source797_basis_error'] = maximum_source_V4_error
        need(maximum_source_V4_error == 0., 'Approved V4 source poses must remain EXACT across all797 samples')
        result['complete_refusal_rows'] = [dict(slot=row['slot'], tick=row['tick'], violations=row['violations'],
            source_native_world_maximum=row['source_native_world_maximum']) for row in result['geometry_rows'] if row['violations']]
        result['per_slot'] = {slot: dict(rows=sum(row['slot']==slot for row in result['geometry_rows']),
            geometry_failures=sum(row['slot']==slot and not row['geometry_pass'] for row in result['geometry_rows']),
            support_failures=sum(row['slot']==slot and not row['support_pass'] for row in result['geometry_rows']),
            maximum_geometry=max(row['source_native_world_maximum'] for row in result['geometry_rows'] if row['slot']==slot)) for slot in POSE.NAMES}
        np.savez_compressed(out / 'source797-basis.npz', **arrays)
        np.savez_compressed(out / 'observed797.npz', source_worlds=np.asarray(cached_source_frames),
            native_worlds=np.asarray(cached_native_frames), source_points=points, native_vertices=rounded,
            corner_owners=owners, identities=np.asarray([[i, q/4] for i, slot in enumerate(POSE.NAMES)
                for q in range(4*POSE.DURATIONS[slot]+1)]))
        result['observed797_archive_sha256'] = sha(out / 'observed797.npz')
        result['observed_archive_scope'] = 'Actual new family matrices/corners already evaluated; unsaved scratch observations until all source/save gates pass'
        native_steps = {}
        for slot in POSE.NAMES:
            tracks = decode_mixed(slot, files['animations/'+slot+'.bin'])
            rows = []
            for joint in profile['joints']:
                index = joint['index']
                values = [unpack_pose(tracks[index].sample(t)) for t in range(POSE.DURATIONS[slot]+1)]
                steps = []
                for tick, (a_, b_) in enumerate(zip(values, values[1:])):
                    angle = Euler(a_[:3], 'XYZ').to_quaternion().rotation_difference(Euler(b_[:3], 'XYZ').to_quaternion()).angle
                    steps.append((float(min(angle, abs(2*math.pi-angle))), tick))
                peak = max(steps)
                rows.append(dict(joint=index, name=joint['name'], maximum_native_orientation_step_radians=peak[0], start_tick=peak[1]))
            native_steps[slot] = sorted(rows, key=lambda row: row['maximum_native_orientation_step_radians'], reverse=True)
        result['native_integer_orientation_step_diagnostic_not_aesthetic_acceptance'] = native_steps
        save()
        need(not result['complete_refusal_rows'] and all(row['pass_bound'] for row in result['joins']),
             'Complete797/153/10 feasibility refused; every original2/2e-5 bound retained: ' + str(result['per_slot']))
        need(asset_fingerprints() == assets and fingerprint_materials() == materials and
             all(action_fingerprint(bpy.data.actions[n]) == h for n, h in old65.items()), 'Original65/assets/materials changed')
        package = out / 'package'
        package.mkdir()
        for name, digest in before.items():
            path = package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PARENT / name, path)
            need(sha(path) == digest, 'Preserved parent copy changed')
        for name, data in files.items():
            (package / name).write_bytes(data)
        (package / 'animation_sources.json').write_bytes(encoded(active))
        scene = package / 'movement_feedback.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(scene), check_existing=False)
        result.update(source_saved=True, candidate_source_sha256=sha(scene))
        bpy.ops.wm.open_mainfile(filepath=str(scene), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        need(len(bpy.data.actions) == 70 and asset_fingerprints() == assets and fingerprint_materials() == materials and
             all(action_fingerprint(bpy.data.actions[n]) == h for n, h in old65.items()), 'Saved/reopened source70 lost original65/rig/assets')
        maximum_readback = 0.
        for slot, name in POSE.NAMES.items():
            for q in range(4 * POSE.DURATIONS[slot] + 1):
                basis, _ = source_matrices(bpy.data.actions[name], q / 4)
                maximum_readback = max(maximum_readback, float(np.abs(basis - arrays[f'{slot}_{q}']).max()))
        repeated, _, _, _, repeated_linear = NATIVE.export_all(profile, rig, active, args.donor_dir, enable_movement_codec=True)
        need(repeated_linear == ready['V4_linear68_RAW'] and set(repeated) == set(files) and
             all(repeated[name] == data for name, data in files.items()), 'Saved source fresh full68 mixed export must repeat RAW exactly')
        need(maximum_readback <= 2e-5, 'Complete saved-source797 basis readback changed')
        metadata = dict(schema='skellington-private-movement-source70-v5', source='movement_feedback.blend',
            source_sha256=sha(scene), original65_source='skellington.blend', original65_source_sha256=sha(package / 'skellington.blend'),
            original65_Actions=old65, active_new5=pose_report['new5'], source_assets=assets,
            profile_sha256=sha(package / 'profile.json'), baseline_private_stage_sha256=STAGE_SHA,
            original_hill_entry_sources_RAW=sha(package / 'entry_sources.json'),
            active63_packets={slot: hashlib.sha256(files['animations/' + slot + '.bin']).hexdigest() for slot in active},
            source797_world_geometry_bound=2., source797_readback_basis_error=maximum_readback,
            native_CPU_GPU_or_install_accepted=False,
            source_recipe=pose_report['source_recipe'],
            ground_flame_pose_provenance=pose_report['ground_flame_pose_provenance'],
            movement_rotation_codec_profile=result['native_six_rotation_codec'])
        (package / 'movement_feedback.json').write_bytes(encoded(metadata))
        changed = {name for name in before if sha(package / name) != before[name]}
        need(changed == changed_files | {'animation_sources.json'} and len(inventory(package)) == 107,
             'Private107 must replace only five packets/bindings and add owned source+metadata')
        need(inventory(PARENT) == before, 'Parent private105 changed')
        frozen(ready)
        result.update(pass_all=True, parent105_RAW=before, private107_RAW=inventory(package),
            pose_construction=pose_report, new_source_Actions=70, original65_preserved=True,
            five_changed_packets=sorted(changed_files), protected58_clips_exact=True,
            all_other63_export_outputs_exact=True, separate_hill_and_original65_source_RAW_exact=True,
            source797_quarters=797, endpoint_joins=10, saved_readback797_maximum=maximum_readback,
            model=model_report, animations=reports, shield=shield,
            source_basis_archive_sha256=sha(out / 'source797-basis.npz'),
            helper_sha256=sha(__file__), pose_helper_sha256=sha(POSE.__file__),
            baseline_critical_review_sha256=REVIEW_SHA, gameplay_jump_height_gravity_or_parent_runtime_changed=False)
        # Packed triangle internals are not an authoring receipt field.
        result['model'] = {k: v for k, v in model_report.items() if k != 'packed_triangles'}
        save()
        print(json.dumps(dict(private_source70_pass=True, report_sha256=sha(out / 'authoring.json'),
                              source_sha256=sha(scene), package=str(package))))
    except BaseException:
        result['exception'] = traceback.format_exc()
        result['parent_private105_unchanged'] = inventory(PARENT) == stage['private105_RAW']
        save()
        raise


if __name__ == '__main__':
    main()
