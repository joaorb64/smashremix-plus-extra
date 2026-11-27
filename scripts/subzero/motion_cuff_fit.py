"""Bounded axial calf fit using vectorized actual-cloud envelopes, not IK search."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix, Quaternion
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.profile import chain, target
from scripts.subzero.native_specials import triangles, local
from scripts.subzero.motion_data import markers

CHANGED = ('WALK_MEDIUM', 'WALK_FAST', 'DASH', 'RUN', 'RUN_BRAKE')
ANGLE_BOUND = math.radians(15)
PREDICTED_FLOOR_TARGET = -1.5  # .5 native construction reserve; final gate remains -2.


def key_action(rig, profile, name, poses, row):
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data.action = action
    previous = {}
    for tick, matrices in enumerate(poses):
        bpy.context.scene.frame_set(tick)
        for bone in rig.pose.bones:
            bone.matrix_basis = matrices[bone.name]
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:
                continue
            bone = rig.pose.bones[joint['name']]
            bone.rotation_mode = 'XYZ'
            bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
            previous[bone.name] = bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location', frame=tick, group=bone.name)
    for curve in _curves(action):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    for name, tick in markers(row['slot'], row).items():
        action.pose_markers.new(name).frame = tick
    return action


def fit(rig, profile, package, specs, poses, payloads, reports, guides, baseline_floor, evidence):
    model = (package / 'character.bin').read_bytes()
    fields = set(chain(model, profile['donor']['character']['table_head']))
    clouds = {}
    for side, index in (('L', 17), ('R', 22)):
        field = profile['descriptor']['high_offset'] + index * profile['descriptor']['stride_bytes'] + 4
        if field not in fields:
            raise ValueError('Actual fitted calf source display is missing')
        rows = triangles(model, target(model, field), profile['donor']['character']['table_head'])
        clouds[side] = np.asarray(sorted({p for tri in rows for p, color in tri}), float)
    size = specs['RUN']['default_actor_size']
    guide_map = {(g['slot'], g['frame']): g for g in guides}
    samples, rows_by_side = [], {s: [] for s in 'LR'}
    # Decode the real provisional new-height bank once. Each angle candidate
    # below is a vectorized cloud formula; no Blender posing inside its search.
    for slot in CHANGED:
        tracks = decode_tracks(payloads[slot], 26)
        end = specs[slot]['duration_ticks']
        for step in range(end * 4 + 1):
            tick = step / 4
            world = []
            for j in profile['joints']:
                m = np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))))
                world.append(m if j['parent'] is None else world[j['parent']] @ m)
            lo, hi = int(tick), min(int(tick) + 1, end)
            fraction = tick - lo
            weight = guide_map[slot, lo]['source_weight'] * (1 - fraction) + guide_map[slot, hi]['source_weight'] * fraction
            samples.append(dict(slot=slot, frame=tick, weight=weight))
            for side, shin, foot in (('L', 17, 19), ('R', 22, 24)):
                origin = world[shin][:3, 3]
                axis = world[foot][:3, 3] - origin
                axis /= np.linalg.norm(axis)
                points = clouds[side] @ world[shin][:3, :3].T
                parallel = (points @ axis)[:, None] * axis
                radial = points - parallel
                cross = np.cross(axis, radial)
                rows_by_side[side].append((origin[1] + parallel[:, 1], radial[:, 1], cross[:, 1]))
    weights = np.asarray([r['weight'] for r in samples])[:, None]
    selected, search_rows = {}, {}
    for side in 'LR':
        values = np.asarray(rows_by_side[side])
        constant, cosine, sine = values[:, 0], values[:, 1], values[:, 2]
        candidates = sorted({0., *[sign * math.radians(k / 4) for k in range(1, 61) for sign in (-1, 1)]}, key=lambda a: (abs(a), a))
        trials = []
        for angle in candidates:
            y = constant + cosine * np.cos(angle * weights) + sine * np.sin(angle * weights)
            where = np.unravel_index(np.argmin(y), y.shape)
            minimum = (float(y[where]) - baseline_floor) * size
            trials.append(dict(angle_radians=angle, minimum_calf_floor_delta_native=minimum,
                               worst_pose=samples[where[0]], actual_calf_vertex=clouds[side][where[1]].tolist()))
        accepted = [r for r in trials if r['minimum_calf_floor_delta_native'] >= PREDICTED_FLOOR_TARGET]
        search_rows[side] = trials
        evidence.write_text(json.dumps(dict(pass_all=False, selected=selected, all_angle_candidates=search_rows,
            angle_bound_radians=ANGLE_BOUND, actual_provisional_quarter_poses=len(samples),
            predicted_calf_floor_target_native=PREDICTED_FLOOR_TARGET,
            provisional_native_sha256={s:hashlib.sha256(p).hexdigest() for s,p in payloads.items()}),indent=2)+'\n',encoding='utf-8')
        if accepted:
            choice = dict(accepted[0], requested_construction_reserve_met=True,
                          selection_policy='Smallest bounded angle meeting requested .5native construction reserve')
        else:
            best = max(trials, key=lambda r: r['minimum_calf_floor_delta_native'])
            if best['minimum_calf_floor_delta_native'] < -2:
                raise ValueError('No strict cuff axial fit within15degrees: ' + str(dict(side=side, best=best)))
            # A failed self-imposed reserve is not silently relabeled success.
            # This explicit fallback only constructs a tentative source that
            # clears the unchanged strict -2 proxy. The full actual saved and
            # re-packed quarter/sole/skin audit independently decides acceptance.
            choice = dict(best, requested_construction_reserve_met=False,
                          selection_policy='Largest predicted strict margin; requested .5native reserve explicitly UNMET')
        choice['predicted_strict_floor_margin_native'] = 2 + choice['minimum_calf_floor_delta_native']
        selected[side] = choice
    applications = []
    for slot in CHANGED:
        for tick, matrices in enumerate(poses[slot]):
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.matrix_basis = matrices[bone.name]
            bpy.context.view_layer.update()
            weight = guide_map[slot, tick]['source_weight']
            for side in 'LR':
                angle = selected[side]['angle_radians'] * weight
                if abs(angle) > ANGLE_BOUND + 1e-10:
                    raise ValueError('Axial calf angle exceeds its anatomical bound')
                shin, foot = rig.pose.bones['shin.' + side], rig.pose.bones['foot.' + side]
                before = foot.matrix.copy()
                axis = (foot.head - shin.head).normalized()
                rotation = Quaternion(axis, angle).to_matrix().to_4x4()
                shin.matrix = Matrix.Translation(shin.head) @ rotation @ Matrix.Translation(-shin.head) @ shin.matrix
                shin.location, shin.scale = (0, 0, 0), (1, 1, 1)
                bpy.context.view_layer.update()
                foot.matrix = before
                foot.location, foot.scale = (0, 0, 0), (1, 1, 1)
                bpy.context.view_layer.update()
                error = max(abs(foot.matrix[r][c] - before[r][c]) for r in range(4) for c in range(4))
                if error > 5e-6:
                    raise ValueError('Axial calf orientation moved its pinned flat foot: ' + str((slot, tick, side, error)))
                applications.append(dict(slot=slot, frame=tick, side=side, angle_radians=angle,
                                         actual_flat_foot_matrix_error=error, source_axis=list(axis)))
            poses[slot][tick] = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        row = dict(specs[slot], slot=slot)
        action = key_action(rig, profile, row['action_name'], poses[slot], row)
        data, detail = export_action(profile, rig, action, loop=row['loop'])
        payloads[slot] = data
        reports[slot] = dict(report=detail, sha256=hashlib.sha256(data).hexdigest(),
                             markers=list(markers(slot, row).items()))
    result=dict(selected=selected, all_angle_candidates=search_rows, applications=applications,
                angle_bound_radians=ANGLE_BOUND, predicted_calf_floor_target_native=PREDICTED_FLOOR_TARGET,
                unchanged_predicted_strict_floor_guard_native=-2.,
                requested_construction_reserve_met=all(r['requested_construction_reserve_met'] for r in selected.values()),
                actual_provisional_quarter_poses=len(samples), only_changed_five_clips=list(CHANGED),
                source_foot_height_reserve_added_m=.002, no_per_angle_blender_updates=True,
                final_source_and_packed_geometry_audit_still_required=True)
    evidence.write_text(json.dumps(dict(pass_all=True,**result),indent=2)+'\n',encoding='utf-8')
    return result
