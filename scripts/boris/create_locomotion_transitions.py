"""Author Boris's native-timed ground transitions from his accepted poses.

Run once with the canonical source open. Write a fresh candidate, validate it,
then install separately after checking that the canonical source stayed intact.
Ordinary builds never execute this authoring operation.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile


DURATIONS = {'DASH': 29, 'RUN_BRAKE': 30, 'TURN': 12, 'TURN_RUN': 28}
MARKERS = {'DASH': {'RUN_JOIN': 16}, 'RUN_BRAKE': {},
           'TURN': {'FACING_FLIP': 4}, 'TURN_RUN': {'FACING_FLIP': 19}}


def smooth(amount):
    amount = max(0., min(1., amount))
    return amount * amount * (3. - 2. * amount)


def sample_pose(rig, scene, action, frame):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    whole = math.floor(frame)
    scene.frame_set(whole, subframe=frame - whole)
    bpy.context.view_layer.update()
    return {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}


def blend(left, right, amount):
    result = {}
    for name in left:
        p0, q0, s0 = left[name].decompose()
        p1, q1, s1 = right[name].decompose()
        result[name] = Matrix.LocRotScale(p0.lerp(p1, amount), q0.slerp(q1, amount), s0.lerp(s1, amount))
    return result


def yaw_pose(pose, rig, radians):
    """Rotate the body about the world-up axis, never the engine-owned root."""
    result = {name: value.copy() for name, value in pose.items()}
    rest = rig.data.bones['pelvis'].matrix_local
    result['pelvis'] = rest.inverted() @ Matrix.Rotation(radians, 4, 'Z') @ rest @ pose['pelvis']
    return result


def author_pose(slot, frame, idle, runs, rig):
    run0 = runs[0]
    if slot == 'DASH':
        if frame <= 16:
            # Lead into the exact cycle contact with matching run motion on
            # the final approach. A held dash enters Run on native tick16.
            phase = (frame - 16) % 46
            return blend(idle, runs[phase], smooth(frame / 12.))
        # Released dashes keep their native animation-end idle route.
        return blend(runs[frame - 16], idle, smooth((frame - 16) / 13.))
    if slot == 'RUN_BRAKE':
        # A short decelerating step settles the hips, hands and feet together.
        phase = min(12, round(frame * .65))
        return blend(runs[phase], idle, smooth(frame / 30.))
    if slot == 'TURN':
        # Gameplay facing can interrupt at4: finish yaw then hold the exact
        # reversed idle until the native twelve-tick recovery completes.
        return yaw_pose(idle, rig, math.pi * smooth(frame / 4.))
    if slot == 'TURN_RUN':
        # Keep the armed upper body intact while planting and reversing. At
        # native flip19 onward every allowed exit joins reversed Run frame0.
        plant = blend(run0, idle, .35 * math.sin(math.pi * min(frame, 19) / 19.))
        return yaw_pose(plant, rig, math.pi * smooth(frame / 19.))
    raise ValueError(slot)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    current = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == current:
        raise FileExistsError('Write a fresh candidate without replacing the current source')
    if any(bpy.data.actions.get('BORIS_' + slot) for slot in DURATIONS):
        raise ValueError('Ground transition Actions already exist')
    source_hash = hashlib.sha256(current.read_bytes()).hexdigest()
    before = snapshot()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    profile = load_profile()
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    if scene.render.fps / scene.render.fps_base != 60:
        raise ValueError('Ground transitions require the accepted 60 FPS timeline')
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    idle = sample_pose(rig, scene, bpy.data.actions['USER_IDLE'], 0)
    runs = {frame: sample_pose(rig, scene, bpy.data.actions['BORIS_RUN'], frame) for frame in range(46)}
    exports = {}
    try:
        for slot, duration in DURATIONS.items():
            rig.animation_data.action = None
            action = bpy.data.actions.new('BORIS_' + slot)
            action.use_fake_user = True
            action['boris_native_duration'] = duration
            action['boris_derived_from'] = 'USER_IDLE frame0 and BORIS_RUN; native facing stays engine-owned'
            action['boris_transition'] = slot
            rig.animation_data.action = action
            previous = {}
            for frame in range(duration + 1):
                scene.frame_set(frame)
                pose = author_pose(slot, frame, idle, runs, rig)
                for joint in profile['joints']:
                    bone = rig.pose.bones[joint['name']]
                    bone.matrix_basis = pose[bone.name]
                    if joint['index'] in profile['authoring']['immutable_joints']:
                        continue
                    rotation = (bone.matrix_basis.to_euler('XYZ', previous[bone.name])
                                if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
                    bone.rotation_euler = rotation
                    previous[bone.name] = rotation.copy()
                    bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:
                        bone.keyframe_insert('location', frame=frame, group=bone.name)
            for name, frame in MARKERS[slot].items():
                action.pose_markers.new(name).frame = frame
            for layer in action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            for key in curve.keyframe_points:
                                key.interpolation = 'LINEAR'
            binary, report = export_action(profile, rig, action)
            exports[slot] = report
            (args.evidence_dir / (slot + '.bin')).write_bytes(binary)
    finally:
        rig.animation_data.action = saved_action
        if saved_action is not None:
            rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame[0], subframe=saved_frame[1])
        for name, matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    compare(before, snapshot())
    if hashlib.sha256(current.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Canonical source changed while authoring the candidate')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    result = {'source_before_sha256': source_hash,
              'candidate_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
              'preserved_blocks': {kind: len(blocks) for kind, blocks in before.items()},
              'animations': exports, 'native_facing_markers': MARKERS}
    (args.evidence_dir / 'authoring-report.json').write_text(json.dumps(result, indent=2) + '\n')
    (args.evidence_dir / 'source-after.json').write_text(json.dumps(snapshot(), indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
