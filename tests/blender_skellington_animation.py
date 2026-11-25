"""Read-only checks of the saved Skellington choreography and event poses.

Run in Blender with the candidate or canonical scene open. The checks validate
actual evaluated motion, native export, loop closure and useful contact poses.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

import bpy
from mathutils import Matrix, Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
from scripts.skellington_humanoid.rig import runtime_world_matrices


def sample(rig, action, frame):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(math.floor(frame), subframe=frame-math.floor(frame))
    bpy.context.view_layer.update()
    return {bone.name: bone.matrix.copy() for bone in rig.pose.bones}


def native_world(decoded, profile, frame):
    world = []
    for joint in profile['joints']:
        values = unpack_pose(decoded[joint['index']].sample(frame))
        local = Matrix.LocRotScale(Vector(values[3:6]), Euler(values[:3], 'XYZ').to_quaternion(), Vector(values[6:9]))
        world.append(local if joint['parent'] is None else world[joint['parent']] @ local)
    return world


def full_throw_turn(rig, action, binary, profile):
    decoded = decode_tracks(binary, len(profile['joints']))
    index = next(j['index'] for j in profile['joints'] if j['name'] == 'pelvis')
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse = conversion.inverted()
    inverse_rest = rig.data.bones['pelvis'].matrix_local.inverted()
    bind = runtime_world_matrices(profile)[index]
    start, end = map(int, action.frame_range)
    source, native = [], []
    for frame in range(start, end+1):
        pose = sample(rig, action, frame)['pelvis']
        source.append(conversion @ pose @ inverse_rest @ inverse @ bind)
        native.append(native_world(decoded, profile, frame-start)[index])
    axis = max(range(3), key=lambda a: min(math.hypot(m[0][a], m[2][a]) for m in source))

    def winding(matrices):
        angles = [math.atan2(m[0][axis], m[2][axis]) for m in matrices]
        steps = [(b-a+math.pi) % (2*math.pi)-math.pi for a,b in zip(angles,angles[1:])]
        return sum(steps)/(2*math.pi), max(map(abs,steps))

    authored, _ = winding(source)
    exported, step = winding(native)
    assert abs(abs(authored)-1) < .01, 'Throw must complete its full authored pirouette'
    assert abs(authored-exported) < .002, 'Native throw lost source winding'
    assert step < math.pi/2, 'Throw has a discontinuous single-frame turn'
    return dict(source_turns=authored, native_turns=exported, max_native_step_degrees=math.degrees(step))


def planted_walk(rig, action, binary, profile, markers):
    """Check mid-stance travel, excluding toe-first landing and heel-off phases."""
    first, end = map(int, action.frame_range)
    period = end-first
    left, right = markers['STEP_LEFT'], markers['STEP_RIGHT']
    assert first <= left < right < end
    decoded = decode_tracks(binary, len(profile['joints']))
    to_authoring = Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    indices = {j['name']:j['index'] for j in profile['joints']}
    result = {}
    for side, contact, following in (('L',left,right),('R',right,left+period)):
        # Both middle half-step windows are safely within this cycle's stance.
        a = math.ceil(contact+(following-contact)*.25)
        b = math.floor(contact+(following-contact)*.75)
        points, native_points = [], []
        bone = 'foot.'+side
        for frame in range(a,b+1):
            points.append(sample(rig, action, frame)[bone].translation)
            native_points.append((to_authoring @ native_world(decoded,profile,frame-first)[indices[bone]]).translation)
        slopes = [b.y-a.y for a,b in zip(points,points[1:])]
        native_slopes = [b.y-a.y for a,b in zip(native_points,native_points[1:])]
        mean = sum(slopes)/len(slopes)
        native_mean = sum(native_slopes)/len(native_slopes)
        z_span = max(p.z for p in points)-min(p.z for p in points)
        # Authoring forward is -Y, so a planted foot must move backward in +Y.
        assert all(s > 0 for s in slopes), (side, slopes)
        assert math.isclose(mean,.0175,rel_tol=.02,abs_tol=.0001), (side,mean)
        assert math.isclose(native_mean,mean,rel_tol=.04,abs_tol=.0005), (side,mean,native_mean)
        assert z_span < .01, (side,z_span)
        result[side] = dict(frames=[a,b], source_backward_metres_per_frame=mean,
                            native_backward_metres_per_frame=native_mean, stance_z_span=z_span)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile(ROOT / 'extra_characters/Skellington/profile.json')
    assert len(rig.data.bones) == 26
    assert bpy.context.scene.render.fps / bpy.context.scene.render.fps_base == 60
    bindings = load_bindings(ROOT / 'extra_characters/Skellington/animation_sources.json')
    from scripts.skellington_humanoid.bindings import SLOTS
    assert set(bindings) == set(SLOTS)
    actions = {slot:bpy.data.actions[binding['action']] for slot,binding in bindings.items()}
    markers = {slot:{marker.name:marker.frame for marker in action.pose_markers} for slot,action in actions.items()}
    binaries, exports = {}, {}
    hashes = set()
    for slot, binding in bindings.items():
        action = actions[slot]
        start, end = action.frame_range
        assert action.use_fake_user and end > start, slot
        assert len(markers[slot]) == len(action.pose_markers), slot
        assert all(start <= frame <= end for frame in markers[slot].values()), slot
        binary, report = export_action(profile, rig, action, loop=binding['loop'])
        assert report['duration_ticks'] == round(end-start) and report['pointer_count'] == 26
        binaries[slot], exports[slot] = binary, report
        hashes.add(report['sha256'])
        if binding['loop']:
            first, last = sample(rig, action, start), sample(rig, action, end)
            assert max(abs(first[n][r][c] - last[n][r][c])
                       for n in first for r in range(4) for c in range(4)) < 2e-5, slot
    # Derived variants deliberately share some movement, but this is a suite
    # of authored motions rather than every slot copying a static diagnostic.
    assert len(hashes) >= 38, len(hashes)
    take = sample(rig, actions['NSP_GROUND'], markers['NSP_GROUND']['HEAD_TAKE'])
    release = sample(rig, actions['NSP_GROUND'], markers['NSP_GROUND']['HEAD_RELEASE'])
    assert (take['hand.R'].translation - take['head'].translation).length < .31
    assert release['hand.R'].translation.y < take['hand.R'].translation.y - .3
    for slot, bone in [('JAB1', 'hand.R'), ('JAB2', 'hand.L'), ('FTILT', 'foot.R'),
                       ('FSMASH', 'foot.R'), ('FAIR', 'foot.R'), ('BAIR', 'foot.L')]:
        start = sample(rig, actions[slot], actions[slot].frame_range[0])
        contact = sample(rig, actions[slot], markers[slot]['HIT_1_ON'])
        assert (contact[bone].translation - start[bone].translation).length > .30, slot
    upward = sample(rig, actions['UAIR'], markers['UAIR']['HIT_1_ON'])
    downward = sample(rig, actions['DAIR'], markers['DAIR']['HIT_1_ON'])
    assert upward['foot.R'].translation.z > upward['pelvis'].translation.z + .25
    assert downward['foot.R'].translation.z < downward['pelvis'].translation.z - .45
    run0 = sample(rig, actions['RUN'], markers['RUN']['RUN_STEP_LEFT'])
    run_half = sample(rig, actions['RUN'], markers['RUN']['RUN_STEP_RIGHT'])
    assert (run0['foot.R'].translation - run_half['foot.R'].translation).length > .45
    # The user's waltz eases its turn, so no fixed quarter-turn frame is assumed.
    throw = full_throw_turn(rig, actions['THROW_F'], binaries['THROW_F'], profile)
    walk = planted_walk(rig, actions['WALK'], binaries['WALK'], profile, markers['WALK'])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    result = dict(actions=len(actions),distinct_exports=len(hashes),source_sha256=source_hash,
                  throw=throw,walk=walk,source_unchanged=True)
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2)+'\n')
    print('Skellington animation checks passed: '+json.dumps(result))


if __name__ == '__main__':
    main()
