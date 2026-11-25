"""One-time waist, low Slapper and crouched firing revision.

Run on the accepted source and write a fresh candidate. Routine builds only
export the saved blend. Preserve the rig, textures, weapons, event schedules,
all other Actions, and any independent work already present in the source.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.create_melee_actions import (
    apply, pose_blend, sample, smooth, solve_chain, strike_pose,
)
from scripts.boris.revise_melee_chop import chop_pose
from scripts.boris.melee import load_melee
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.profile import load_profile

REVISION = 'low-coverage-waist-2026-11-22'
HEIGHTS = {'JAB1': .80, 'JAB2': .80, 'JAB3': .80,
           'FTILT': .82, 'FTILT_MIDLOW': .77, 'FTILT_LOW': .72}


def bake(rig, profile, name, poses):
    old = bpy.data.actions[name]
    if old.get('boris_polish_revision'):
        raise ValueError('Polish was already applied: ' + name)
    properties = {k: old[k] for k in old.keys()}
    markers = [(m.name, m.frame) for m in old.pose_markers]
    rig.animation_data.action = None
    bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    for k, v in properties.items():
        action[k] = v
    action['boris_polish_revision'] = REVISION
    rig.animation_data.action = action
    previous = {}
    for frame, pose in enumerate(poses):
        bpy.context.scene.frame_set(frame)
        apply(rig, pose)
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:
                continue
            bone = rig.pose.bones[joint['name']]
            bone.rotation_euler = (bone.matrix_basis.to_euler('XYZ', previous[bone.name])
                                   if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            previous[bone.name] = bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location', frame=frame, group=bone.name)
    for name, frame in markers:
        action.pose_markers.new(name).frame = frame
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
    return action


def interpolate(keys, duration):
    ordered = sorted(keys)
    result = []
    for frame in range(duration + 1):
        left = max(k for k in ordered if k <= frame)
        right = min(k for k in ordered if k >= frame)
        t = 0 if left == right else smooth((frame-left)/(right-left))
        result.append(pose_blend(keys[left], keys[right], t))
    return result


def planted_legs(rig, feet):
    for side in ('L', 'R'):
        foot = rig.pose.bones['foot.'+side]
        rotation = foot.matrix.to_quaternion()
        solve_chain(rig, 'thigh.'+side, 'shin.'+side, 'foot.'+side, feet[side], (0,-1,.1))
        foot.matrix = Matrix.LocRotScale(foot.head, rotation, (1,1,1))
        foot.location = (0,0,0)
        foot.scale = (1,1,1)
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == source:
        raise FileExistsError('Write a fresh candidate')
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    before = snapshot()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    (args.evidence_dir/'source-before.json').write_text(json.dumps(before,indent=2)+'\n')
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile()
    saved_action = rig.animation_data.action.name if rig.animation_data.action else None
    saved_frame = (bpy.context.scene.frame_current,bpy.context.scene.frame_subframe)
    saved_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    changed_actions = []
    idle = sample(rig,bpy.data.actions['USER_IDLE'],0)
    feet = {s:rig.pose.bones['foot.'+s].head.copy() for s in ('L','R')}
    moves = {m['slot']:m for m in load_melee(ROOT/'extra_characters/Boris/melee.json')['moves']}
    try:
        for slot, height in HEIGHTS.items():
            move = moves[slot]
            old = bpy.data.actions[move['action']]
            markers = {m.name:m.frame for m in old.pose_markers}
            duration = int(old.frame_range[1])
            # Keep the accepted startup/recovery, changing the contact and
            # follow-through poses only, with the original marker schedule.
            hit = move['hits'][0]
            on, off = markers[hit['on']],markers[hit['off']]
            wind = max(1,on-3)
            recover = min(duration-1,off+max(3,(duration-off)//2))
            keys = {0:sample(rig,old,0), duration:sample(rig,old,duration),
                    wind:sample(rig,old,wind),recover:sample(rig,old,recover)}
            side = 'R' if hit['hand'] == 'right' else 'L'
            for frame, phase in ((on,'contact'),(off,'follow')):
                keys[frame] = chop_pose(rig,idle,feet,slot,move['size'],phase,side,0,height)
            bake(rig,profile,old.name,interpolate(keys,duration))
            changed_actions.append(move['action'])

        # A shared lower guard keeps all three rapid-jab joins exact.
        guard = strike_pose(rig,idle,feet,'RAPID_LOOP',2)
        rig.pose.bones['pelvis'].location.y -= .12
        bpy.context.view_layer.update()
        planted_legs(rig,feet)
        for side in ('L','R'):
            hand = rig.pose.bones['hand.'+side]
            rotation = hand.matrix.to_quaternion()
            target = hand.head.copy();target.z = 1.02
            solve_chain(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,
                        target,(-1 if side=='R' else 1,.05,-.45))
            hand.matrix = Matrix.LocRotScale(hand.head,rotation,(1,1,1))
            hand.location=(0,0,0);hand.scale=(1,1,1)
        guard = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        for slot in ('RAPID_START','RAPID_LOOP','RAPID_END'):
            move = moves[slot];old = bpy.data.actions[move['action']]
            markers = {m.name:m.frame for m in old.pose_markers}
            duration = int(old.frame_range[1])
            keys = {0:guard,duration:idle if slot == 'RAPID_END' else guard}
            for hit in move['hits']:
                on,off = markers[hit['on']],markers[hit['off']]
                side = 'R' if hit['hand']=='right' else 'L'
                keys[max(1,on-2)] = guard
                keys[on] = chop_pose(rig,idle,feet,slot,2,'contact',side,0,.82)
                keys[off] = chop_pose(rig,idle,feet,slot,2,'follow',side,0,.82)
                keys[min(duration-1,off+2)] = guard
            bake(rig,profile,old.name,interpolate(keys,duration))
            changed_actions.append(move['action'])

        # Same adjustment on both Actions avoids a pose pop on ground/air
        # transitions. Real hand-local muzzle offsets and recoil stay intact.
        for name in ('BORIS_NSP_GROUND','BORIS_NSP_AIR'):
            old = bpy.data.actions[name]
            markers = {m.name:m.frame for m in old.pose_markers}
            duration = int(old.frame_range[1])
            original = [sample(rig,old,f) for f in range(duration+1)]
            poses = []
            for frame, pose in enumerate(original):
                apply(rig,pose)
                weight = (smooth(frame/markers['SHOT_1']) if frame < markers['SHOT_1']
                          else 1. if frame <= markers['SHOT_3']
                          else 1.-smooth((frame-markers['SHOT_3'])/(duration-markers['SHOT_3'])))
                if weight > 0:
                    targets = {s:rig.pose.bones['foot.'+s].head.copy() for s in ('L','R')}
                    hand = rig.pose.bones['hand.R']
                    rotation = hand.matrix.to_quaternion()
                    target = hand.head.copy()+Vector((0,-.03*weight,-.675*weight))
                    left = rig.pose.bones['hand.L']
                    left_rotation = left.matrix.to_quaternion()
                    left_target = left.head.lerp(Vector((.35,-.08,.96)),weight)
                    rig.pose.bones['pelvis'].location.y -= .32*weight
                    rig.pose.bones['spine'].rotation_euler.x += .34*weight
                    bpy.context.view_layer.update()
                    pelvis = rig.pose.bones['pelvis']
                    matrix = pelvis.matrix.copy()
                    matrix.translation.y += .04*weight
                    pelvis.matrix = matrix
                    bpy.context.view_layer.update()
                    planted_legs(rig,targets)
                    solve_chain(rig,'upper_arm.R','forearm.R','hand.R',target,(-1,.05,-.45))
                    if (hand.head-target).length > .015 and frame in (
                            markers['SHOT_1'],markers['SHOT_2'],markers['SHOT_3']):
                        raise ValueError(f'Unreachable firing hand at {name} frame {frame}: '
                                         f'{list(hand.head)} vs {list(target)}, weight={weight}')
                    hand.matrix = Matrix.LocRotScale(hand.head,rotation,(1,1,1))
                    hand.location=(0,0,0);hand.scale=(1,1,1)
                    solve_chain(rig,'upper_arm.L','forearm.L','hand.L',left_target,(1,.05,-.45))
                    left.matrix = Matrix.LocRotScale(left.head,left_rotation,(1,1,1))
                    left.location=(0,0,0);left.scale=(1,1,1)
                adjusted = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
                # A nearly straight source elbow is just outside the solver's
                # extension limit. Fade that small correction at the joins.
                poses.append(pose_blend(pose,adjusted,min(1.,weight*4)))
            bake(rig,profile,name,poses)
            changed_actions.append(name)

        body = bpy.data.objects['HumanoidMesh']
        points = [v.co.copy() for v in body.data.vertices]
        torso = {tuple(v.co) for v in body.data.vertices
                 if body.vertex_groups[v.groups[0].group].name in ('pelvis','spine')}
        changes = []
        for vertex, point in zip(body.data.vertices, points):
            if tuple(point) not in torso:
                continue
            # Fade out at the neck/shoulders and shirt/shorts seam. A shared
            # position is deformed once regardless of its rigid joint owner.
            amount = smooth((point.z-1.02)/.14)*(1.-smooth((point.z-1.36)/.29))
            vertex.co.x = .018+(point.x-.018)*(1.-.10*amount)
            vertex.co.y = .04+(point.y-.04)*(1.-.18*amount)
            if (vertex.co-point).length > 1e-7:
                changes.append(dict(vertex=vertex.index,before=list(point),after=list(vertex.co)))
        body.data.update()
    finally:
        rig.animation_data.action = bpy.data.actions.get(saved_action) if saved_action else None
        if rig.animation_data.action:
            rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name, matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    after = snapshot()
    preserved = json.loads(json.dumps(before))
    for name in changed_actions:
        preserved['actions'].pop(name)
    preserved['meshes'].pop('HumanoidMesh')
    compare(preserved,after)
    assert all(after[k].keys() == before[k].keys() for k in before)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(revision=REVISION,source=str(source),source_sha256=source_hash,
                  candidate=str(args.output.resolve()),actions=changed_actions,
                  mesh_changes=changes,preserved=preserved)
    (args.evidence_dir/'revision.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(actions=changed_actions,changed_vertices=len(changes),candidate=str(args.output))))


if __name__ == '__main__':
    main()
