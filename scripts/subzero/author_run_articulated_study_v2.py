"""Append one private RUN acting Action; never replace the installed 59/95 set.

Run only through the coordinator's existing heavy-resource lease. This is source
authoring and a saved-source/packed prefix, not native/RSP/GPU acceptance.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.source_contract import snapshot, compare, properties, value, retain_original_ids
from scripts.subzero.motion_source_vertices import correspondence, actual_parity
from scripts.subzero.motion_hurtboxes import descriptors, compare_new
from scripts.subzero.audit_motions import worlds, transform

PACKAGE = ROOT / 'extra_characters/SubZero'
ACTION = 'SUBZERO_RUN_ARTICULATED_V2'
EDITED = ('spine', 'head', 'upper_arm.L', 'forearm.L', 'upper_arm.R', 'forearm.R')
EXPECTED = dict(source='07b89a5285c080117075699eab6b1afdbc4a2b8fe631dffa78d27318b2fc668e',
    profile='7694217a865aec564706d706de8b01bd9b87c3ef52c59ae7ee03d803b23a8eb5',
    model='1d65f72cfbb5a0528544bc51eb2f12956f865e7c9d786e75d9bbd4f584dac303',
    manifest='21f8a50db7173729f8dcf30566e7f83b8a6bf362e4bc70d9227e7594b9d16b2b',
    run='76ee435ddd9a2206e4c1491cfe4fd5df8aa1e074d404c2b80a4d963749a47ed8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def write_json(path, value):
    Path(path).write_bytes(encoded(value))


def context_record():
    """Complement source_contract: no mode/constraint/driver/NLA normalization."""
    result = dict(objects={}, actions={})
    for obj in bpy.data.objects:
        ad = obj.animation_data
        if ad and ad.drivers:
            # A driver could make the four edited basis channels non-authoritative.
            raise ValueError('Private RUN study does not support source drivers: ' + obj.name)
        tracks = []
        if ad:
            for track in ad.nla_tracks:
                tracks.append(dict(properties=properties(track), strips=[dict(
                    properties=properties(strip), modifiers=[properties(m) for m in strip.modifiers])
                    for strip in track.strips]))
        result['objects'][obj.name] = dict(rotation_mode=obj.rotation_mode,
            constraints=[properties(c) for c in obj.constraints],
            modifiers=[dict(type=m.type, properties=properties(m)) for m in obj.modifiers],
            nla=tracks,
            bones={b.name: dict(rotation_mode=b.rotation_mode,
                constraints=[properties(c) for c in b.constraints]) for b in obj.pose.bones}
                if obj.type == 'ARMATURE' else None)
    for action in bpy.data.actions:
        result['actions'][action.name] = dict(properties=properties(action),
            custom={k: value(action[k]) for k in action.keys()},
            markers=[[m.name, m.frame] for m in action.pose_markers],
            curves=[dict(path=c.data_path, index=c.array_index, mute=c.mute,
                modifiers=[properties(m) for m in c.modifiers]) for c in _curves(action)])
    return json.loads(json.dumps(result))


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing sole heavy lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    plan = json.loads(args.plan.read_text(encoding='utf-8'))
    source = Path(bpy.data.filepath).resolve()
    output = args.output_dir.resolve()
    if output.exists() or not output.is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('Use one fresh ignored Sub-Zero output directory')
    if source != (PACKAGE / 'subzero.blend').resolve() or sha(source) != EXPECTED['source']:
        raise ValueError('Use the exact current installed59 source, not the historical43 scene')
    inventory = {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}
    if len(inventory) != 95 or inventory != plan['canonical95_RAW']:
        raise ValueError('The exact preflight95 subject changed')
    for name, expected in plan['helpers_RAW'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Planned author/serializer/source guard changed: ' + name)
    for key, name in [('profile', 'profile.json'), ('model', 'character.bin'),
                      ('manifest', 'export-manifest.json'), ('run', 'animations/RUN.bin')]:
        if inventory[name] != EXPECTED[key]:
            raise ValueError('Current matched input drift: ' + name)
    bindings = json.loads((PACKAGE / 'animation_sources.json').read_text())
    bindings = {k: v for k, v in bindings.items() if isinstance(v, dict) and 'action' in v}
    if len(bindings) != 59 or bindings['RUN'] != dict(action='SUBZERO_RUN', loop=True):
        raise ValueError('Exact active59/RUN binding required')
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text())
    profile = load_profile(PACKAGE / 'profile.json')
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    if len(bpy.data.actions) != 59 or ACTION in bpy.data.actions:
        raise ValueError('Append to the original59 exactly once')
    if scene.render.fps / scene.render.fps_base != 60:
        raise ValueError('Preserve the actual60Hz source clock')
    original = bpy.data.actions[bindings['RUN']['action']]
    if tuple(original.frame_range) != (0., 20.):
        raise ValueError('Preserve the exact20-tick RUN interval')
    to_runtime = np.eye(4)
    to_runtime[:3, :3] = profile['authoring_to_runtime']
    inverse = np.linalg.inv(to_runtime)
    bind = [np.asarray(m) for m in runtime_world_matrices(profile)]
    rest_inverse = [np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))
                    for j in profile['joints']]
    right = (Matrix(profile['authoring_to_runtime']).inverted() @ Vector((1, 0, 0))).normalized()
    forward = (Matrix(profile['authoring_to_runtime']).inverted() @ Vector((0, 0, 1))).normalized()
    if (right - Vector((1, 0, 0))).length > 1e-7 or (forward - Vector((0, -1, 0))).length > 1e-7:
        raise ValueError('Revisit the actual authoring/runtime sagittal-axis contract')

    def pose(action, tick):
        rig.animation_data_create()
        rig.animation_data.action = None
        for b in rig.pose.bones:
            b.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        whole = math.floor(tick)
        scene.frame_set(whole, subframe=tick - whole)
        bpy.context.view_layer.update()
        return [to_runtime @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[j['name']].matrix)
                @ rest_inverse[j['index']] @ inverse @ bind[j['index']] for j in profile['joints']]

    def meshes():
        graph, result = bpy.context.evaluated_depsgraph_get(), {}
        for obj in scene.objects:
            if obj.type != 'MESH' or obj.hide_render:
                continue
            evaluated = obj.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            matrix = to_runtime @ np.asarray(evaluated.matrix_world)
            result[obj.name] = np.asarray([(matrix @ np.asarray((*v.co, 1.)))[:3] for v in mesh.vertices])
            evaluated.to_mesh_clear()
        if not result:
            raise ValueError('Actual source mesh cloud is required')
        return result

    idle = bpy.data.actions[bindings['IDLE']['action']]
    pose(idle, 0)
    before, original_context = snapshot(), context_record()
    retained_ids = retain_original_ids()
    raw, original_report = export_action(profile, rig, original, loop=True)
    if raw != (PACKAGE / 'animations/RUN.bin').read_bytes():
        raise ValueError('Current saved source must reproduce the installed RUN RAW before editing')
    original_tracks = decode_tracks(raw, 26)
    source_quarters = {step: pose(original, step / 4) for step in range(81)}
    # Exactly the existing public source function, preserving its float order.
    pose(idle, 0)
    main_raw = (PACKAGE / 'main.bin').read_bytes()
    fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
        main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    detail = fighter.details['hi']
    geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'],
        [(j.index, j.dl) for j in detail['joints']])
    records = correspondence(scene, rig, profile, to_runtime, bind, geometry)
    clouds = {}
    for tri in geometry.tris:
        for c in tri.corners:
            clouds.setdefault(c[0], set()).add(tuple(c[1]))
    clouds = {i: np.asarray(sorted(v), float) for i, v in clouds.items()}
    size = struct.unpack_from('>f', main_raw, profile['engine']['attribute_offset'])[0]
    baseline = worlds(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0, profile)
    soles = {i: float(transform(clouds[i], baseline[i])[:, 1].min() * size) for i in (19, 24)}
    floor0 = min(float(transform(v, baseline[i])[:, 1].min() * size) for i, v in clouds.items())
    hurt_raw, boxes = descriptors(main_raw, profile)
    inherited = manifest['motion_geometry']['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native']
    if hashlib.sha256(hurt_raw).hexdigest() != manifest['motion_geometry']['hurt_descriptor_sha256']:
        raise ValueError('Preserve original hurt descriptors')
    output.mkdir(parents=True)
    write_json(output / 'preflight.json', dict(schema='subzero-run-articulated-study-preflight-v2',
        source_sha256=sha(source), plan_sha256=sha(args.plan), canonical95_RAW=inventory,
        original59_source_sha256=hashlib.sha256(encoded(before)).hexdigest(),
        original_context_sha256=hashlib.sha256(encoded(original_context)).hexdigest(),
        actual_RUN_roundtrip=original_report, retained_zero_user_ids=retained_ids,
        native_RSP_GPU_or_install_accepted=False))

    # The only new subject: a copied Action; all original channels stay in place.
    candidate = original.copy()
    candidate.name = ACTION
    candidate.use_fake_user = True
    candidate_curves = {(c.data_path, c.array_index): c for c in _curves(candidate)}
    for name in EDITED:
        bone = rig.pose.bones[name]
        if bone.rotation_mode != 'XYZ' or bone.constraints:
            raise ValueError('Require authoritative unconstrained XYZ basis: ' + name)
        for channel in range(3):
            curve = candidate_curves[(f'pose.bones["{name}"].rotation_euler', channel)]
            if curve.mute or curve.modifiers or [k.co.x for k in curve.keyframe_points] != list(range(21)):
                raise ValueError('Retain existing dense integer keys without drivers/modifiers: ' + name)
            if any(k.interpolation != 'LINEAR' for k in curve.keyframe_points):
                raise ValueError('The study preserves existing LINEAR source interpolation')
    if max(abs(rig.matrix_world[i][j] - float(i == j)) for i in range(4) for j in range(4)) > 1e-8:
        raise ValueError('Authoring sagittal axes require the current identity rig object transform')
    pose(original, 5)
    leg_phase = (rig.pose.bones['shin.L'].head - rig.pose.bones['thigh.L'].head).dot(forward)
    if abs(leg_phase) < .01:
        raise ValueError('Leg phase is ambiguous; do not guess reciprocal arm direction')
    pump_sign = 1. if leg_phase > 0 else -1.
    # Source-native scale only. The external actor Size is reported separately.
    native_per_source = (Matrix(profile['authoring_to_runtime']) @ forward).length
    if not math.isfinite(native_per_source) or native_per_source <= 0:
        raise ValueError('Invalid source/native sagittal conversion')
    amplitude_source = 30. / native_per_source
    pose(original, 0)
    guides = {}
    for side in ('L', 'R'):
        upper, lower, hand = (rig.pose.bones[n + '.' + side] for n in ('upper_arm', 'forearm', 'hand'))
        start, elbow, wrist = upper.head.copy(), lower.head.copy(), hand.head.copy()
        lateral = (start - rig.pose.bones['spine'].head).dot(right)
        if abs(lateral) < 1e-6:
            raise ValueError('Source side axis is ambiguous')
        guides[side] = dict(a=(elbow-start).length, b=(wrist-elbow).length,
            q0=(wrist-start).dot(forward), outward=right * (1. if lateral > 0 else -1.))
    previous = {name: None for name in EDITED}
    edits, ik_rows = [], []

    def key_euler(name, tick, euler):
        for channel in range(3):
            curve = candidate_curves[(f'pose.bones["{name}"].rotation_euler', channel)]
            key = curve.keyframe_points[tick]
            delta = euler[channel] - key.co.y
            key.co.y = euler[channel]
            key.handle_left.y += delta
            key.handle_right.y += delta
            curve.update()
        previous[name] = euler.copy()

    def local_euler(bone, desired, parent_pose):
        chain = ((parent_pose @ bone.parent.bone.matrix_local.inverted())
                 if bone.parent else Matrix.Identity(4)) @ bone.bone.matrix_local
        basis = chain.inverted() @ desired
        trans, quat, scale = basis.decompose()
        if trans.length > 5e-6 or max(abs(v-1) for v in scale) > 2e-5:
            raise ValueError('IK would introduce a source translation or scale: ' + bone.name)
        prior = previous[bone.name] if previous[bone.name] is not None else bone.rotation_euler
        return quat.to_euler('XYZ', prior)

    for tick in range(1, 20):
        pose(original, tick)
        old_spine_q = rig.pose.bones['spine'].matrix.to_quaternion()
        wave = math.sin(math.tau * tick / 20)
        for name, amount in (('spine', .06 * wave * wave), ('head', -.03 * wave * wave)):
            bone = rig.pose.bones[name]
            parent = bone.parent
            parent_rest = ((parent.matrix @ parent.bone.matrix_local.inverted())
                           if parent else Matrix.Identity(4)) @ bone.bone.matrix_local
            axis = (parent_rest.to_3x3().inverted() @ right).normalized()
            q = Quaternion(axis, amount) @ bone.rotation_euler.to_quaternion()
            prior = previous[name] if previous[name] is not None else bone.rotation_euler
            key_euler(name, tick, q.to_euler('XYZ', prior))
            edits.append(dict(tick=tick, bone=name, angle=amount, original_basis_axis=list(axis)))
        pose(candidate, tick)
        carry = rig.pose.bones['spine'].matrix.to_quaternion() @ old_spine_q.inverted()
        carried_forward = carry @ forward
        goals = {}
        for side in ('L', 'R'):
            upper, lower, hand = (rig.pose.bones[n + '.' + side] for n in ('upper_arm', 'forearm', 'hand'))
            start, elbow, wrist = upper.head.copy(), lower.head.copy(), hand.head.copy()
            upper_matrix, lower_matrix = upper.matrix.copy(), lower.matrix.copy()
            guide = guides[side]
            a, b = guide['a'], guide['b']
            if max(abs((elbow-start).length-a), abs((wrist-elbow).length-b)) > 2e-6:
                raise ValueError('Source arm lengths changed')
            sign = -pump_sign if side == 'L' else pump_sign
            target_q = guide['q0'] + sign * amplitude_source * wave
            target = wrist + carried_forward * (target_q - (wrist-start).dot(carried_forward))
            delta = target-start
            distance = delta.length
            if not abs(a-b) + 1e-6 < distance < a+b-1e-7:
                raise ValueError('Declared hand goal is unreachable; no target clamp: ' + str((side,tick,distance,a,b)))
            direction = delta.normalized()
            along = (a*a-b*b+distance*distance)/(2*distance)
            height = math.sqrt(max(0., a*a-along*along))
            center = start + direction*along
            outward = carry @ guide['outward']
            # One declared elbow-plane change: halve outward offset at stride
            # peaks, keeping the measured reference anchor's other components.
            anchor = elbow - outward * (.5 * wave*wave * (elbow-start).dot(outward))
            projection = anchor-center
            projection -= direction * projection.dot(direction)
            ratio = projection.length / max(a,b)
            if not math.isfinite(ratio) or ratio <= 1e-4 or height <= 1e-7:
                raise ValueError('Singular closest-feasible elbow plane; no fallback')
            middle = center + projection.normalized()*height
            uq = (elbow-start).normalized().rotation_difference((middle-start).normalized()) @ upper_matrix.to_quaternion()
            lq = (wrist-elbow).normalized().rotation_difference((target-middle).normalized()) @ lower_matrix.to_quaternion()
            desired_upper = Matrix.LocRotScale(start, uq, (1,1,1))
            desired_lower = Matrix.LocRotScale(middle, lq, (1,1,1))
            key_euler(upper.name, tick, local_euler(upper, desired_upper, upper.parent.matrix.copy()))
            key_euler(lower.name, tick, local_euler(lower, desired_lower, desired_upper))
            goals[side] = (middle.copy(), target.copy())
            ik_rows.append(dict(tick=tick, side=side, a=a, b=b,
                native_fore_aft_goal=target_q*native_per_source,
                shoulder=list(start), elbow_anchor=list(anchor), actual_feasible_elbow=list(middle),
                hand_goal=list(target), plane_ratio=ratio,
                reach_margin=a+b-distance, source_axis=list(carried_forward),
                target_changed_without_clamp=True))
        pose(candidate, tick)
        for side, (middle, target) in goals.items():
            elbow_error = (rig.pose.bones['forearm.'+side].head-middle).length
            hand_error = (rig.pose.bones['hand.'+side].head-target).length
            if max(elbow_error, hand_error) > 5e-5:
                raise ValueError('Actual source fixed-link IK missed declared goal')
            row = next(r for r in reversed(ik_rows) if r['tick']==tick and r['side']==side)
            row.update(actual_elbow_error=elbow_error, actual_hand_error=hand_error)

    edited_paths = {f'pose.bones["{name}"].rotation_euler' for name in EDITED}
    def preserved():
        pose(idle, 0)
        after = snapshot()
        errors = compare(before, after)
        if errors or set(after['actions']) != set(before['actions']) | {ACTION}:
            raise ValueError('Original59 Actions or selected source assets changed: ' + json.dumps(errors))
        fresh_context = context_record()
        del fresh_context['actions'][ACTION]
        if encoded(fresh_context) != encoded(original_context):
            raise ValueError('Original source mode/constraint/modifier/NLA/Action context changed')
        left = [c for c in before['actions'][original.name] if c['path'] not in edited_paths]
        right_curves = [c for c in after['actions'][ACTION] if c['path'] not in edited_paths]
        if encoded(left) != encoded(right_curves):
            raise ValueError('Candidate changed a non-owned curve, including pelvis/hands/legs')
        left_end = [c for c in before['actions'][original.name] if c['path'] in edited_paths]
        right_end = [c for c in after['actions'][ACTION] if c['path'] in edited_paths]
        if [(c['path'], c['index'], c['keys'][0], c['keys'][-1]) for c in left_end] != [
                (c['path'], c['index'], c['keys'][0], c['keys'][-1]) for c in right_end]:
            raise ValueError('Candidate changed exact0/20 keys/handles')
        if [[m.name, m.frame] for m in candidate.pose_markers] != original_context['actions'][original.name]['markers']:
            raise ValueError('Candidate markers changed')

    preserved()
    binary, report = export_action(profile, rig, candidate, loop=True)
    tracks = decode_tracks(binary, 26)
    protected = [j['index'] for j in profile['joints'] if j['index'] in (0, 1, 14, 25) or j['index'] >= 15]
    rows, hurt_rows, candidate_source_quarters = [], [], {}
    wrist_velocity = None
    try:
        for step in range(81):
            tick = step / 4
            source_world = pose(candidate, tick)
            candidate_source_quarters[step] = source_world
            native = worlds(tracks, tick, profile)
            old_world = worlds(original_tracks, tick, profile)
            source_error = max(float(np.abs(source_world[i] - source_quarters[step][i]).max()) for i in protected)
            native_error = max(abs(a - b) for i in protected for a, b in zip(tracks[i].sample(tick), original_tracks[i].sample(tick)))
            if source_error != 0 or native_error != 0:
                raise ValueError('Candidate changed protected root/pelvis/lowerbody at quarter tick ' + str(tick))
            if step in (0, 80):
                if any(not np.array_equal(a, b) for a, b in zip(source_world, source_quarters[step])) or any(
                        any(a != b for a, b in zip(tracks[i].sample(tick), original_tracks[i].sample(tick))) for i in range(26)):
                    raise ValueError('Exact complete source/packed0/20 endpoint changed')
            feet = {i: float(transform(clouds[i], native[i])[:, 1].min() * size) - soles[i] for i in (19, 24)}
            floor = min(float(transform(v, native[i])[:, 1].min() * size) for i, v in clouds.items()) - floor0
            if min(feet.values()) < -2 or floor < -2:
                raise ValueError('Original2-unit floor/sole bound failed')
            row = dict(tick=tick, protected_source_matrix_error=source_error,
                protected_packed_error=native_error, boot_sole_delta_native=feet,
                body_floor_delta_native=floor)
            if step % 4 == 0:
                direct = max(float(np.linalg.norm(transform(v, source_world[i]) - transform(v, native[i]), axis=1).max()) * size
                             for i, v in clouds.items())
                parity = actual_parity(records, meshes(), source_world, native, size)
                guide = next(g for g in manifest['motion_authoring']['source_support_guides'] if g['slot'] == 'RUN' and g['frame'] == tick)
                support = max((abs(feet[i]) for i, side in ((19, 'L'), (24, 'R')) if side in guide['support']), default=0.)
                row.update(source_packed_vertex_native=direct, support_sole_native=support, **parity)
                if direct > 2 or parity['actual_evaluated_source_packed_vertex_default'] > 2 or support > 2:
                    raise ValueError('Original integer2-unit source/packed/sole predicate failed')
                for box in boxes:
                    hurt_rows.append(dict(tick=tick, **compare_new(box, source_world, native, clouds,
                        inherited[str(box['engine_joint'])])))
            rows.append(row)
        wrist_velocity = []
        for side, shoulder, hand in (('L', 4, 6), ('R', 10, 12)):
            for interval_steps in (1, 4):
                dt = interval_steps / 4
                for subject in ('original_source', 'candidate_source', 'original_packed_FK', 'candidate_packed_FK'):
                    def at(step):
                        if subject == 'original_source':
                            return source_quarters[step]
                        if subject == 'candidate_source':
                            return candidate_source_quarters[step]
                        return worlds(original_tracks if subject == 'original_packed_FK' else tracks, step/4, profile)
                    for relative in (False, True):
                        def point(step):
                            matrices = at(step)
                            value = matrices[hand][:3, 3]
                            return value - matrices[shoulder][:3, 3] if relative else value
                        first = (point(interval_steps)-point(0))*size/dt
                        last = (point(80)-point(80-interval_steps))*size/dt
                        wrist_velocity.append(dict(side=side, subject=subject, interval_ticks=dt,
                            shoulder_relative=relative, first_native_units_per_tick=first.tolist(),
                            last_native_units_per_tick=last.tolist(),
                            seam_velocity_delta_native=(first-last).tolist(),
                            diagnostic_only_no_C1_bound=True, external_TopN_world_motion_omitted=True))
        preserved()
    finally:
        write_json(output / 'prefix.json', dict(schema='subzero-run-articulated-source-packed-prefix-v2',
            rows=rows, hurt_rows=hurt_rows, complete81=len(rows) == 81,
            wrist_endpoint_velocity_diagnostic=wrist_velocity,
            native_CPU_RSP_GPU_install_accepted=False))

    # Preserve external image filepath strings; mirror only actual dependencies.
    target = output / 'extra_characters/SubZero/subzero-run-articulated-v2.blend'
    target.parent.mkdir(parents=True)
    dependencies = []
    for image in bpy.data.images:
        if image.source != 'FILE' or image.packed_file or not image.filepath:
            continue
        old_path = Path(bpy.path.abspath(image.filepath, start=str(source.parent))).resolve()
        if not old_path.is_file():
            raise ValueError('Missing original external source image: ' + image.filepath)
        new_path = Path(bpy.path.abspath(image.filepath, start=str(target.parent))).resolve()
        if new_path != old_path:
            if not new_path.is_relative_to(output):
                raise ValueError('Unchanged relative dependency escapes private study: ' + image.filepath)
            new_path.parent.mkdir(parents=True, exist_ok=True)
            if new_path.exists() and sha(new_path) != sha(old_path):
                raise ValueError('Conflicting source image destination')
            if not new_path.exists():
                shutil.copyfile(old_path, new_path)
        dependencies.append(dict(image=image.name, filepath=image.filepath, source=str(old_path),
            private_resolution=str(new_path), sha256=sha(old_path)))
    preserved()
    candidate_record = snapshot()['actions'][ACTION]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    original, candidate = bpy.data.actions[bindings['RUN']['action']], bpy.data.actions[ACTION]
    idle = bpy.data.actions[bindings['IDLE']['action']]
    preserved()
    if encoded(snapshot()['actions'][ACTION]) != encoded(candidate_record):
        raise ValueError('Saved candidate full curve/handle/interpolation fingerprint changed')
    for step in range(81):
        if any(not np.array_equal(a, b) for a, b in zip(pose(candidate, step / 4), candidate_source_quarters[step])):
            raise ValueError('Saved candidate evaluated quarter matrices changed: ' + str(step / 4))
    reread, rereport = export_action(profile, rig, candidate, loop=True)
    if reread != binary or rereport != report:
        raise ValueError('Saved candidate source/native readback changed')
    old_again, unused = export_action(profile, rig, original, loop=True)
    if old_again != raw:
        raise ValueError('Saved original RUN changed')
    if inventory != {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}:
        raise ValueError('Read-only study changed canonical95')
    (output / 'animations').mkdir()
    (output / 'animations/RUN_ARTICULATED_V2.bin').write_bytes(binary)
    write_json(output / 'authoring.json', dict(schema='subzero-run-articulated-source60-study-v2',
        passed=True, source=str(source), source_sha256=EXPECTED['source'], candidate=str(target),
        candidate_sha256=sha(target), original59_Actions_preserved=True, candidate_Action=ACTION,
        candidate_action_count=60, current_canonical95_RAW=inventory, helpers_RAW=plan['helpers_RAW'],
        protected_quarters=81, original_integer_geometry_hurt_and_quarter_floor_bounds_retained=True,
        candidate_native=report, edits=edits, arm_IK_rows=ik_rows,
        arm_recipe=dict(target_fore_aft_range_model_native=60., default_actor_world_range=60.*size,
            native_per_source=native_per_source, half_amplitude_source=amplitude_source,
            elbow_anchor='baseline elbow minus half outward offset times sinphase squared; closest feasible circle'),
        pump_sign_from_actual_left_thigh=pump_sign,
        source_external_image_transport=dependencies, all0_20_source_and_packed_endpoints_exact=True,
        DASH16_RUN0_Brake0_existing_join_pose_preserved=True,
        prefix_sha256=sha(output / 'prefix.json'), source59_unchanged=True,
        wrist_endpoint_velocity_diagnostic=wrist_velocity,
        public_binding_install_native_CPU_RSP_GPU_or_visual_acceptance=False))
    print(json.dumps(dict(passed=True, source_actions=60, preserved59=True, prefix_quarters=81,
        candidate=str(target), binary_bytes=len(binary), candidate_sha256=sha(target))))


if __name__ == '__main__':
    main()
