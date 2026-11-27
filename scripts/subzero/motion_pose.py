"""Fixed-rig guarded ninja stride; external native TopN supplies all travel."""
import math
import bpy
from mathutils import Matrix, Vector
from scripts.subzero.author_attacks import solve
from scripts.subzero.author_specials import scalar
from scripts.subzero.motion_stride import foot_path


def pose(rig, slot, tick, row):
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    rest = {bone.name: bone.head_local.copy() for bone in rig.data.bones}
    end, phase_tick, weight = row['duration_ticks'], tick, 1.
    if slot == 'DASH':
        boundary = row['run_transition_tick']
        phase_tick = tick - boundary if tick < boundary else max(0., tick - boundary - 1.)
        weight = scalar(tick, [(0, 0), (4, 1), (boundary + 1, 1), (end, 0)])
    elif slot == 'RUN_BRAKE':
        weight = scalar(tick, [(0, 1), (10, 1), (end, 0)])
    elif slot == 'TURN':
        weight = math.sin(math.pi * tick / end)**2
    if weight < 1e-10:
        return dict(targets={}, support=[], path={}, weight=0., pelvis_dip_m=0.)
    paths = {}
    if slot != 'TURN':
        phase = math.tau * (phase_tick - row['plant_phase']) / row['period']
        sprint = 'source_sprint_path_version' in row
        if sprint:
            from scripts.subzero.motion_sprint import configuration
            paths, desired_compression, desired_lean = configuration(slot, tick, phase_tick, row)
        else:
            for side, offset in (('L', row['plant_phase']), ('R', row['plant_phase'] + row['period'] / 2)):
                paths[side] = foot_path(phase_tick, period=row['period'], stance=row['stance'],
                                       backstroke_per_tick=row['backstroke_per_tick'], offset=offset,
                                       lift=row['lift'], tangent_ticks=row['source_tangent_ticks'])
        if row.get('actual_target_reach_coordination'):
            # Derive only the drop needed by the two CURRENT weighted targets.
            # Applying a full-stride crouch under a centered plant unnecessarily
            # leans the original cuff below its flat foot, especially in Dash.
            required = -math.inf if sprint else 0.
            for side in 'LR':
                upper, lower, foot = (rig.data.bones[n + '.' + side] for n in ('thigh', 'shin', 'foot'))
                length = (lower.head_local - upper.head_local).length + (foot.head_local - lower.head_local).length
                target = foot.head_local.copy()
                target.y += paths[side]['backstroke'] * weight
                target.z += (paths[side]['lift'] + row['source_heel_clearance_m']) * weight
                horizontal = (target.x - upper.head_local.x)**2 + (target.y - upper.head_local.y)**2
                if horizontal >= (length * .9998)**2:
                    raise ValueError('The current weighted ankle target exceeds actual native reach')
                required = max(required, upper.head_local.z - target.z - math.sqrt((length * .9998)**2 - horizontal))
            dip = max(desired_compression * weight, required + .006 * weight) if sprint else max(.035 * weight, required + .006 * weight) + .005 * weight * math.sin(phase)**2
        else:
            # First-study Slow/Turn source intent remains exact and recoverable.
            amplitude = row['backstroke_per_tick'] * (row['stance'] + row['source_tangent_ticks']) / 2
            required = 0.
            for side in 'LR':
                upper, lower, foot = (rig.data.bones[n + '.' + side] for n in ('thigh', 'shin', 'foot'))
                length = (lower.head_local - upper.head_local).length + (foot.head_local - lower.head_local).length
                horizontal = (foot.head_local.x - upper.head_local.x)**2 + (abs(foot.head_local.y - upper.head_local.y) + amplitude)**2
                if horizontal >= (length - .002)**2:
                    raise ValueError('The actual ninja stride exceeds fixed native reach')
                required = max(required, upper.head_local.z - foot.head_local.z - math.sqrt((length - .002)**2 - horizontal))
            dip = (max(.025, required + .008) + .008 * math.sin(phase)**2) * weight
        if dip > row['source_maximum_dip_m'] or dip < -.025:
            raise ValueError('The measured stride needs more than the declared acting crouch')
        yaw = .04 * math.sin(phase) * weight
        roll = .018 * math.sin(phase) * weight
        lean = (desired_lean if sprint else row['forward_lean_radians']) * weight
    else:
        phase = math.tau * tick / end
        dip, yaw, roll, lean = .035 * weight, .13 * math.sin(phase), 0., .025 * weight
    pelvis = rig.pose.bones['pelvis']
    pelvis.matrix = Matrix.Translation((0, 0, -dip)) @ pelvis.matrix
    bpy.context.view_layer.update()
    spine = rig.pose.bones['spine']
    rotation = Matrix.Rotation(lean, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(yaw, 4, 'Z')
    spine.matrix = Matrix.Translation(spine.head) @ rotation @ spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4()
    spine.location = (0, 0, 0)
    bpy.context.view_layer.update()
    head = rig.pose.bones['head']
    head.rotation_euler = (-.035 * weight if slot != 'TURN' else 0., 0., -.65 * yaw)
    bpy.context.view_layer.update()
    for side, sign in (('L', 1), ('R', -1)):
        # A compact unarmed guard: free hands and reciprocal elbow balance,
        # with no cleaver carry, frozen effects or source-game motion claim.
        guard = Vector((sign * .245, -.24 if side == 'L' else -.18, 1.34 if side == 'L' else 1.43))
        balance = row.get('source_balance_m', .025) * math.sin(phase) * sign * weight
        guard.z += .016 * math.cos(phase) * sign * weight - dip
        guard_weight = weight
        if slot.startswith('WALK'):
            # Current IDLE has relaxed arms. Begin each walk at that arm
            # lane, then add a small rhythmic bend instead of popping both
            # fists into an unrelated high guard on the first status tick.
            guard_weight *= .25 * math.sin(phase)**2
        elif slot == 'TURN':
            guard_weight *= .08
        target = rest['hand.' + side].lerp(guard, guard_weight)
        target.y += balance
        solve(rig, side, target, 'arm')
    targets, support = {}, []
    for side in 'LR':
        target = rest['foot.' + side].copy()
        if paths:
            path = paths[side]
            target.y += path['backstroke'] * weight
            target.z += path['lift'] * weight
            if path['planted'] and weight > 1 - 1e-8 and (slot.startswith('WALK') or slot == 'RUN'):
                support.append(side)
        else:
            support.append(side)
        target.z += row['source_heel_clearance_m'] * weight
        solve(rig, side, target, 'leg')
        targets[side] = target
    bpy.context.view_layer.update()
    return dict(targets=targets, support=support, path=paths, weight=weight, pelvis_dip_m=dip)
