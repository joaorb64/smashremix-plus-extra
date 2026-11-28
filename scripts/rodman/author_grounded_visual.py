"""Measured leg-only grounding takes, retaining all thirteen original Actions.

The V6 shoe/model/rig and upper acting remain fixed. Four new editable takes
replace only six leg rotation channels; original references are never edited.
This is source authoring, not strict geometry, compiled or gameplay acceptance.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman.author_visual_study import sha, inventory
from scripts.rodman.author_kit import action_record, assets, digest, curves
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.zangief.pose_coverage import worlds, transform
from scripts.rodman.signature_data import DUNK_LAUNCH

SLOTS = ('IDLE', 'PASS_GROUND', 'DUNK_GROUND', 'LANDING_SPECIAL')
LEGS = {n+'.'+s for n in ('thigh', 'shin', 'foot') for s in ('L', 'R')}
LEG_WORLD = LEGS | {'ankle.L', 'ankle.R'}


def sample(rig, action, tick):
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action; rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick), subframe=tick%1)
    bpy.context.view_layer.update()
    result = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data.action = None
    return result


def apply(rig, pose):
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.matrix_basis = pose[b.name]
    bpy.context.view_layer.update()


def guide(rig, idle):
    apply(rig, idle); result = {}
    for side in ('L', 'R'):
        upper, lower, foot = [rig.pose.bones[n+'.'+side] for n in ('thigh', 'shin', 'foot')]
        a, b, c = [x.head.copy() for x in (upper, lower, foot)]
        axis = (c-a).normalized(); pole = b-a-axis*(b-a).dot(axis)
        degenerate = pole.length < 1e-5
        if degenerate:
            # Explicit measured source-basis guide only when its rest leg is
            # straight. No foreign fighter anatomical target or reach clamp.
            pole = upper.matrix.to_3x3()@Vector((0, 0, 1)); pole -= axis*pole.dot(axis)
        if pole.length < 1e-6:
            raise ValueError('Actual Rodman leg/basis cannot determine a knee plane')
        result[side] = dict(a=(b-a).length, b=(c-b).length, axis=axis,
            pole=pole.normalized(), actual_straight_leg_basis_guide=degenerate,
            target=c, foot_q=foot.matrix.to_quaternion(),
            upper_direction=(b-a).normalized(), lower_direction=(c-b).normalized(),
            upper_q=upper.matrix.to_quaternion(), lower_q=lower.matrix.to_quaternion())
    return result


def solve(rig, side, g, source_Z=0.):
    upper, lower, foot = [rig.pose.bones[n+'.'+side] for n in ('thigh', 'shin', 'foot')]
    start = upper.head.copy(); target = g['target']+Vector((0, 0, source_Z))
    delta = target-start; distance = delta.length; a, b = g['a'], g['b']
    if not abs(a-b)+1e-6 < distance <= a+b+5e-6:
        raise ValueError('Actual grounded leg target exceeds measured fixed-link reach: '+str((side, distance, a+b)))
    distance = min(distance, a+b); axis = delta.normalized()
    along = (a*a-b*b+distance*distance)/(2*distance)
    height = math.sqrt(max(0., a*a-along*along))
    pole = g['axis'].rotation_difference(axis)@g['pole']; pole -= axis*pole.dot(axis)
    if pole.length < 1e-6:
        raise ValueError('Transported actual Rodman knee plane is degenerate')
    knee = start+axis*along+pole.normalized()*height
    for bone, tip, key in ((upper, knee, 'upper'), (lower, target, 'lower')):
        rotation = g[key+'_direction'].rotation_difference((tip-bone.head).normalized())@g[key+'_q']
        bone.matrix = Matrix.LocRotScale(bone.head, rotation, (1, 1, 1))
        bone.location = (0, 0, 0); bone.scale = (1, 1, 1); bpy.context.view_layer.update()
    foot.matrix = Matrix.LocRotScale(foot.head, g['foot_q'], (1, 1, 1))
    foot.location = (0, 0, 0); foot.scale = (1, 1, 1); bpy.context.view_layer.update()
    error = (foot.head-target).length
    links = [abs((lower.head-upper.head).length-a), abs((foot.head-lower.head).length-b)]
    if error > 5e-5 or max(links) > 2e-5:
        raise ValueError('Actual Rodman fixed-link grounding missed target: '+str((side, error, links)))
    return dict(side=side, foot_head_residual_m=error, fixed_link_errors_m=links,
        source_Z_target_adjustment=source_Z, actual_straight_leg_basis_guide=g['actual_straight_leg_basis_guide'])


def bag_for(action):
    if action.is_action_legacy:
        return action.fcurves
    bags = [bag for layer in action.layers for strip in layer.strips for bag in strip.channelbags]
    if len(bags) != 1:
        raise ValueError('Single actual armature channelbag required')
    return bags[0].fcurves


def leg_curve(curve):
    return any(curve.data_path.startswith('pose.bones["'+name+'"]') for name in LEGS)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(); p.add_argument('--prior', type=Path, required=True)
    p.add_argument('--envelope', type=Path, required=True); p.add_argument('--export', dest='export_dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    prior, envelope, export_dir, output = [v.resolve() for v in (a.prior, a.envelope, a.export_dir, a.output)]
    if output.exists():
        raise FileExistsError('Preserve every declared grounding attempt')
    output.mkdir(parents=True); result = dict(pass_all=False, installed=False, live_gameplay_verified=False)
    def save():
        (output/'grounding-author.json').write_text(json.dumps(result, indent=2)+'\n')
    try:
        author = json.loads((prior/'visual-study.json').read_bytes()); measured = json.loads(envelope.read_bytes())
        exported = json.loads((export_dir/'model-report.json').read_bytes())
        if not author['pass_all'] or not measured['measurement_completed'] or measured['source_sha256'] != author['candidate_sha256'] or measured['continuous_source_offset_feasible'] or measured['feasible_grid_candidates']:
            raise ValueError('Complete actual infeasible constant-shoe grounding measurement required')
        if not exported['pass_all'] or measured['export_sha256'] != sha(export_dir/'model-report.json'):
            raise ValueError('Exact measured V6 native model/export required')
        before = inventory()
        if before != author['canonical62_RAW'] or sha(author['candidate']) != author['candidate_sha256']:
            raise ValueError('Exact unchanged original62 and V6 visual source required')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        rig = bpy.data.objects['HumanoidRig']; profile = load_profile(ROOT/'extra_characters/Rodman/profile.json')
        old_actions = {x.name: digest(action_record(x)) for x in bpy.data.actions}; old_assets = assets(rig)
        if old_actions != author['all13_Actions']:
            raise ValueError('All thirteen original editable reference Actions required')
        bindings = json.loads((ROOT/'extra_characters/Rodman/animation_sources.json').read_bytes())['bindings']
        source_idle = sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0.)
        own_guide = guide(rig, source_idle)
        summaries = {}; new_actions = {}; solved_rows = []
        for slot in SLOTS:
            old = bpy.data.actions[bindings[slot]['action']]
            active = old.copy(); active.name = old.name+'_GROUNDED_V1'; active.use_fake_user = True
            # Launch7 remains unchanged. The first air-leg pose is a declared
            # toe-off blend; every original Dunk8+ key remains untouched.
            collection = bag_for(active)
            for curve in list(curves(active)):
                if not leg_curve(curve):
                    continue
                if slot == 'DUNK_GROUND':
                    for key in list(curve.keyframe_points):
                        if key.co.x < DUNK_LAUNCH+1:
                            curve.keyframe_points.remove(key)
                else:
                    collection.remove(curve)
            duration = round(old.frame_range[1]-old.frame_range[0]); previous = {}
            limit = DUNK_LAUNCH*4+1 if slot == 'DUNK_GROUND' else duration*4+1
            for quarter in range(limit):
                tick = quarter/4; reference = sample(rig, old, tick); apply(rig, reference)
                details = [solve(rig, side, own_guide[side]) for side in ('L', 'R')]
                values = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
                if max(abs(values[n][r][c]-reference[n][r][c]) for n in values if n not in LEGS for r in range(4) for c in range(4)) > 2e-5:
                    raise ValueError('Leg-only correction changed original upper/hand/ball/root channels')
                rig.animation_data.action = active; rig.animation_data.action_slot = active.slots[0]
                for name in sorted(LEGS):
                    bone = rig.pose.bones[name]; bone.matrix_basis = values[name]
                    bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous[name]) if name in previous else bone.matrix_basis.to_euler('XYZ')
                    previous[name] = bone.rotation_euler.copy(); bone.keyframe_insert('rotation_euler', frame=tick, group=name)
                solved_rows.append(dict(slot=slot, tick=tick, legs=details))
            for curve in curves(active):
                if leg_curve(curve):
                    for key in curve.keyframe_points:
                        if slot != 'DUNK_GROUND' or key.co.x < DUNK_LAUNCH+1:
                            key.interpolation = 'LINEAR'
            active.update_tag(); new_actions[slot] = active.name
            binary, detail = export_action(profile, rig, active, loop=bindings[slot]['loop'])
            target = output/'animations'/(slot+'.bin'); target.parent.mkdir(exist_ok=True); target.write_bytes(binary)
            summaries[slot] = dict(action=active.name, sha256=sha(target), report=detail)
        result.update(source_before_sha256=author['candidate_sha256'], original13_Actions=old_actions,
            original_assets_sha256=digest(old_assets), active_takes=new_actions, solved_source_quarter_rows=solved_rows,
            exported4=summaries, envelope_sha256=sha(envelope), helper_sha256=sha(__file__))
        # Verify unchanged world channels and all post-launch source air poses,
        # without claiming that a native interpolation boundary has passed.
        upper_error = 0.; upper_world_error = 0.; air_error = 0.; toe_off_deviation = 0.
        for slot, name in new_actions.items():
            old = bpy.data.actions[bindings[slot]['action']]; active = bpy.data.actions[name]
            duration = round(old.frame_range[1]-old.frame_range[0])
            for quarter in range(duration*4+1):
                tick = quarter/4; reference = sample(rig, old, tick)
                original_world = {b.name: b.matrix.copy() for b in rig.pose.bones}
                actual = sample(rig, active, tick)
                upper_error = max(upper_error, max(abs(actual[n][r][c]-reference[n][r][c]) for n in actual if n not in LEGS for r in range(4) for c in range(4)))
                upper_world_error = max(upper_world_error, max(abs(b.matrix[r][c]-original_world[b.name][r][c]) for b in rig.pose.bones if b.name not in LEG_WORLD for r in range(4) for c in range(4)))
                if slot == 'DUNK_GROUND' and DUNK_LAUNCH <= tick < DUNK_LAUNCH+1:
                    toe_off_deviation = max(toe_off_deviation, max(abs(actual[n][r][c]-reference[n][r][c]) for n in LEGS for r in range(4) for c in range(4)))
                if slot == 'DUNK_GROUND' and tick >= DUNK_LAUNCH+1:
                    air_error = max(air_error, max(abs(actual[n][r][c]-reference[n][r][c]) for n in actual for r in range(4) for c in range(4)))
        if max(upper_error, upper_world_error) > 2e-5 or air_error > 2e-5:
            raise ValueError('Grounded source correction changed upper motion or retained Dunk air phase')
        # Native whole-shoe phase is measured from the actual V6 packed model.
        # A failure is retained honestly; no phase/threshold adjustment occurs.
        native_rows = []; maximum = 0.; minimum = math.inf
        size = measured['default_size_applied_once']
        shoe_points = {joint: {tuple(p) for tr in exported['model_report']['packed_triangles'] if tr['joint'] == joint for p in tr['vertices']} for joint in (19, 24)}
        for slot in SLOTS:
            tracks = decode_tracks((output/'animations'/(slot+'.bin')).read_bytes(), 26)
            duration = summaries[slot]['report']['duration_ticks']
            for quarter in range(duration*4+1):
                tick = quarter/4
                if slot == 'DUNK_GROUND' and tick >= DUNK_LAUNCH:
                    continue
                posed = worlds(profile, tracks, tick)
                soles = {side: min(transform(posed[joint], p)[1]*size for p in shoe_points[joint]) for side, joint in (('L', 19), ('R', 24))}
                minimum = min(minimum, *soles.values()); maximum = max(maximum, *(abs(v) for v in soles.values()))
                native_rows.append(dict(slot=slot, tick=tick, native_shoe_soles=soles))
        result.update(maximum_nonleg_source_basis_error=upper_error, maximum_nonleg_source_world_error=upper_world_error,
            maximum_preserved_Dunk8plus_air_source_basis_error=air_error,
            declared_Dunk_air_leg_blend_domain=[DUNK_LAUNCH, DUNK_LAUNCH+1],
            maximum_declared_toe_off_leg_basis_deviation=toe_off_deviation,
            leg_world_descendants_with_unchanged_basis=['ankle.L', 'ankle.R'],
            native_grounded_shoe_rows=native_rows, maximum_native_grounded_absolute_shoe=maximum,
            minimum_native_grounded_shoe=minimum)
        if assets(rig) != old_assets or any(digest(action_record(bpy.data.actions[n])) != h for n, h in old_actions.items()) or len(bpy.data.actions) != 17:
            raise ValueError('Source author changed original assets or reference Actions')
        for slot, binding in bindings.items():
            if slot in SLOTS:
                continue
            data, _ = export_action(profile, rig, bpy.data.actions[binding['action']], loop=binding['loop'])
            if data != (export_dir/'animations'/(slot+'.bin')).read_bytes():
                raise ValueError('Grounded leg takes changed one of eight retained native clips: '+slot)
        candidate = output/'rodman-photo-grounded-study.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False); bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        if assets(rig) != old_assets or any(digest(action_record(bpy.data.actions[n])) != h for n, h in old_actions.items()):
            raise ValueError('Saved grounding source lost original assets/reference Actions')
        active_bindings = copy.deepcopy(bindings)
        for slot, name in new_actions.items():
            active_bindings[slot]['action'] = name
        source_proof = copy.deepcopy(author)
        source_proof.update(candidate=str(candidate), candidate_sha256=sha(candidate), active_bindings=active_bindings,
            all_source_Actions={x.name: digest(action_record(x)) for x in bpy.data.actions},
            grounded_leg_refinement=dict(original13_Actions=old_actions, changed_native_slots=list(SLOTS),
                preserved8_native_slots=sorted(set(bindings)-set(SLOTS)),
                prior_source_sha256=author['candidate_sha256'], measurement_sha256=sha(envelope),
                upper_and_hand_world_channels_exact=True, old_Dunk8plus_air_source_poses_exact=True,
                declared_Dunk_air_leg_blend_domain=[DUNK_LAUNCH, DUNK_LAUNCH+1],
                original_Dunk7_leg_pose_preserved=False,
                new_strict_geometry_and_visual_acceptance_pending=True))
        (output/'visual-study.json').write_text(json.dumps(source_proof, indent=2)+'\n')
        if inventory() != before:
            raise ValueError('Source-only grounding changed canonical62')
        result.update(pass_all=maximum <= 2 and minimum >= -2, candidate=str(candidate), candidate_sha256=sha(candidate),
            original13_Actions_and_assets_exact=True, new_source_Action_count=17,
            four_new_takes_saved=True, full_source_native_geometry_acceptance_pending=True)
        save()
        if not result['pass_all']:
            raise ValueError('Declared new takes saved, but actual native grounded shoe2 boundary still fails; inspect grounding-author.json')
        print(json.dumps(dict(pass_all=True, source_Actions=17, changed_native_slots=list(SLOTS), installed=False)))
    except BaseException:
        result['exception'] = traceback.format_exc(); save(); (output/'exception.txt').write_text(result['exception']); raise


if __name__ == '__main__':
    main()
