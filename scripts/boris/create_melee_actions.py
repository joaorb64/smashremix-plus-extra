"""One-time Slapper choreography, baked to the existing Boris FK skeleton.

Write a fresh candidate from the accepted source. Builds only read the saved
Actions; they never rerun this authoring script. No new bones or runtime scale.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile


def smooth(value):
    value = min(1., max(0., value))
    return value * value * (3. - 2. * value)


def sample(rig, action, frame):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(frame), subframe=frame-int(frame))
    bpy.context.view_layer.update()
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def pose_blend(a, b, t):
    result = {}
    for name in a:
        p, q, s = a[name].decompose()
        p1, q1, s1 = b[name].decompose()
        result[name] = Matrix.LocRotScale(p.lerp(p1,t), q.slerp(q1,t), s.lerp(s1,t))
    return result


def apply(rig, pose):
    for name, matrix in pose.items():
        rig.pose.bones[name].matrix_basis = matrix
    bpy.context.view_layer.update()


def solve_chain(rig, upper_name, lower_name, end_name, target, pole):
    """Analytic two-link solve, baked immediately into existing rotations."""
    upper, lower, end = [rig.pose.bones[n] for n in (upper_name,lower_name,end_name)]
    start = upper.head.copy()
    length0 = (lower.bone.head_local-upper.bone.head_local).length
    length1 = (end.bone.head_local-lower.bone.head_local).length
    delta = Vector(target)-start
    distance = min((length0+length1)*.985, max(abs(length0-length1)+.002, delta.length))
    direction = delta.normalized()
    target = start + direction*distance
    along = (length0**2-length1**2+distance**2)/(2*distance)
    height = math.sqrt(max(0.,length0**2-along**2))
    bend = Vector(pole)-direction*Vector(pole).dot(direction)
    if bend.length < .0001:
        bend = direction.cross(Vector((1,0,0)))
    elbow = start + direction*along + bend.normalized()*height
    for bone, tip in ((upper,elbow),(lower,target)):
        bpy.context.view_layer.update()
        rest = bone.bone.matrix_local.to_quaternion()
        reference = rest @ Vector((0,1,0))
        rotation = reference.rotation_difference((tip-bone.head).normalized()) @ rest
        bone.matrix = Matrix.LocRotScale(bone.head,rotation,(1,1,1))
        bone.location = (0,0,0)
        bone.scale = (1,1,1)
    bpy.context.view_layer.update()


def orient_hand(rig, side, fingers=(0,0,1), palm=(0,-1,0)):
    # Slapper native +X is fingertips and -Z is palm outward. The authored
    # long-bone basis changes native +X to Blender +Y, retaining Z.
    y = Vector(fingers).normalized()
    z = -Vector(palm)
    z = (z-y*z.dot(y)).normalized()
    x = y.cross(z).normalized()
    rotation = Matrix((x,y,z)).transposed().to_quaternion()
    hand = rig.pose.bones['hand.'+side]
    hand.matrix = Matrix.LocRotScale(hand.head,rotation,(1,1,1))
    hand.location = (0,0,0)
    hand.scale = (1,1,1)
    bpy.context.view_layer.update()


def strike_pose(rig, base, feet, slot, size, phase='guard', side='R', index=0):
    """Grounded stance or tucked aerial, plus a directional palm trajectory."""
    apply(rig,base)
    aerial = slot.startswith('AIR_') or slot in ('NAIR','FAIR','BAIR','UAIR','DAIR')
    down = 'DTILT' in slot or 'DSMASH' in slot or 'GETUP' in slot
    up = 'UTILT' in slot or 'USMASH' in slot or 'UAIR' in slot
    back = 'BAIR' in slot or (('DSMASH' in slot or 'NAIR' in slot or 'GETUP' in slot) and index%2)
    low_aerial = 'DAIR' in slot
    tilt = .10 if phase=='contact' else -.045 if phase=='windup' else .025
    rig.pose.bones['spine'].rotation_euler.x += tilt
    rig.pose.bones['spine'].rotation_euler.y += (.13 if side=='R' else -.13) * (1 if phase=='contact' else -.5)
    if not aerial:
        pelvis = rig.pose.bones['pelvis']
        # Local pelvis Y is world up. Bend the knees while preserving soles.
        pelvis.location.y -= .30 if down else .055
        bpy.context.view_layer.update()
        for limb in ('L','R'):
            foot = rig.pose.bones['foot.'+limb]
            rotation = foot.matrix.to_quaternion()
            target = feet[limb].copy()
            target.y += -.085 if limb=='L' else .085
            solve_chain(rig,'thigh.'+limb,'shin.'+limb,'foot.'+limb,target,(0,-1,.1))
            foot.matrix = Matrix.LocRotScale(foot.head,rotation,(1,1,1))
            foot.location=(0,0,0);foot.scale=(1,1,1)
    bpy.context.view_layer.update()
    # The nonstriking hand stays outboard, particularly for the 4x variant.
    guard_height = 1.28 if not down else .98
    targets = {'R':Vector((-.53,.10,guard_height)), 'L':Vector((.53,.10,guard_height))}
    # Broad palms face the gameplay camera; fingertips lead each slap. The
    # other giant hand hangs behind the body instead of covering the face.
    directions = {limb:((0,.15,-1),(-1 if limb=='R' else 1,0,0)) for limb in ('L','R')}
    sign = -1 if side=='R' else 1
    if phase == 'windup':
        targets[side] = Vector((sign*.55,.17,1.56 if not down else 1.03))
        if up:
            targets[side] = Vector((sign*.46,-.12,1.04))
        if low_aerial:
            targets[side] = Vector((sign*.4,-.22,1.73))
        directions[side]=((0,-.3,1),(sign,0,0))
    elif phase in ('contact','follow'):
        reach = .58 if size==2 else .50
        reach += .045 if phase=='follow' else 0
        height = 1.48
        if 'FTILT_HIGH' in slot or 'FSMASH_HIGH' in slot:
            height = 1.78
        elif 'FTILT_LOW' in slot or 'FSMASH_LOW' in slot:
            height = 1.13
        elif 'FTILT_MIDHIGH' in slot:
            height = 1.65
        elif 'FTILT_MIDLOW' in slot:
            height = 1.3
        if 'DASH' in slot:
            height=1.36
        if down:
            height=.72 if size==2 else .79
        targets[side] = Vector((sign*.28,reach if back else -reach,height))
        fingers=(0,.9 if back else -.9,.3);palm=(sign,0,0)
        if up:
            targets[side]=Vector((sign*.24,-.15,2.08 if size==2 else 1.99))
            fingers=(0,-.25,1)
        elif low_aerial:
            targets[side]=Vector((sign*.32,-.31,.98))
            fingers=(0,-.2,-1)
        elif 'FAIR' in slot:
            targets[side].z=1.35 if phase=='contact' else 1.16
            fingers=(0,-.75,-.35)
        elif down:
            fingers=(0,.7 if back else -.7,-.7)
        directions[side]=(fingers,palm)
    if 'RAPID' in slot:
        # Repeated short strokes avoid a full wrist roll across the loop seam.
        targets={'R':Vector((-.43,-.12,1.28)),'L':Vector((.43,-.12,1.28))}
        directions={limb:((0,-.9,.3),(-1 if limb=='R' else 1,0,0)) for limb in ('L','R')}
        if phase=='windup':targets[side]=Vector((sign*.45,.02,1.3))
        if phase in ('contact','follow'):targets[side]=Vector((sign*.32,-.48,1.35))
    for limb in ('L','R'):
        solve_chain(rig,'upper_arm.'+limb,'forearm.'+limb,'hand.'+limb,
                    targets[limb],(-1 if limb=='R' else 1,.05,-.45))
        orient_hand(rig,limb,*directions[limb])
    return {b.name:b.matrix_basis.copy() for b in rig.pose.bones}


def prone_pose(rig, idle, face_down):
    """Begin a get-up in a floor pose, using only the movable pelvis."""
    apply(rig,idle)
    bone=rig.pose.bones['pelvis']
    rest=bone.bone.matrix_local
    angle=math.pi/2 if face_down else -math.pi/2
    world=Matrix.Translation((0,0,.21)) @ Matrix.Rotation(angle,4,'X') @ rest.to_quaternion().to_matrix().to_4x4()
    bone.matrix=world
    bpy.context.view_layer.update()
    return {b.name:b.matrix_basis.copy() for b in rig.pose.bones}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    current=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==current:
        raise FileExistsError('Write a new candidate; do not overwrite authored source')
    config=json.loads((ROOT/'extra_characters/Boris/melee.json').read_text(encoding='utf-8'))
    if config['schema_version']!=1:
        raise ValueError('Unsupported melee authoring contract')
    before=snapshot(); source_hash=hashlib.sha256(current.read_bytes()).hexdigest()
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    profile=load_profile(); rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    saved_action=rig.animation_data.action;saved_slot=rig.animation_data.action_slot
    saved_frame=(scene.frame_current,scene.frame_subframe)
    saved_basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    idle=sample(rig,bpy.data.actions['USER_IDLE'],0)
    feet={side:rig.pose.bones['foot.'+side].head.copy() for side in ('L','R')}
    air=sample(rig,bpy.data.actions['BORIS_JUMP'],40)
    reports={}
    try:
        for move in config['moves']:
            slot=move['slot'];duration=move['duration'];markers=move['markers']
            if bpy.data.actions.get(move['action']):
                raise ValueError('Action already exists: '+move['action'])
            rig.animation_data.action=None
            aerial=slot in ('NAIR','FAIR','BAIR','UAIR','DAIR')
            base=air if aerial else idle
            guard=strike_pose(rig,base,feet,slot,move['size'])
            keys={0:base,duration:base}
            hits=move['hits']
            if move['loop']:
                keys={0:guard,duration:guard}
            elif not hits:
                keys={0:guard,duration:base}
            for i,hit in enumerate(hits):
                on,off=markers[hit['on']],markers[hit['off']]
                side='R' if hit['hand']=='right' else 'L'
                wind=max(1,on-(5 if move['size']==4 else 3))
                previous_off=markers[hits[i-1]['off']] if i else 0
                wind=max(wind,previous_off+1)
                keys[wind]=strike_pose(rig,base,feet,slot,move['size'],'windup',side,i)
                keys[on]=strike_pose(rig,base,feet,slot,move['size'],'contact',side,i)
                keys[min(off,duration-1)]=strike_pose(rig,base,feet,slot,move['size'],'follow',side,i)
                if not move['loop']:
                    keys[min(duration-1,off+max(3,(duration-off)//2))]=guard
            # Start rapid-jab sections in a coherent guard, with exact loop
            # endpoint closure and no visual return to an armed idle pose.
            if 'RAPID' in slot:
                keys[0]=guard
                if not slot.endswith('END'):
                    keys[duration]=guard
            if slot.startswith('GETUP'):
                keys[0]=prone_pose(rig,idle,slot.endswith('FRONT'))
                keys[max(1,markers[hits[0]['on']]-7)]=guard
            if slot.startswith('LEDGE'):
                # The native ledge physics supplies the displacement. Poses
                # meet exactly at the phase boundary, then the hand strikes.
                crouch=strike_pose(rig,idle,feet,'GETUP',2)
                if slot.endswith('1'):
                    reach={n:m.copy() for n,m in crouch.items()}
                    apply(rig,reach)
                    solve_chain(rig,'upper_arm.L','forearm.L','hand.L',(.3,-.18,2.1),(1,0,-.3))
                    orient_hand(rig,'L',(0,-1,0),(0,0,1))
                    keys={0:{b.name:b.matrix_basis.copy() for b in rig.pose.bones},duration:crouch}
                else:
                    keys[0]=crouch
            ordered=sorted(keys)
            action=bpy.data.actions.new(move['action']);action.use_fake_user=True
            action['boris_melee']=True
            action['boris_hand_size']=move['size']
            action['authoring_note']='GoldenEye Slapper: baked hand strikes, intact rig, 2x ordinary / 4x smash display. Edit Action and pose markers; builds never regenerate motion.'
            rig.animation_data.action=action
            previous={}
            trajectory=[]
            for frame in range(duration+1):
                scene.frame_set(frame)
                left=max(k for k in ordered if k<=frame);right=min(k for k in ordered if k>=frame)
                t=0 if left==right else smooth((frame-left)/(right-left))
                pose=pose_blend(keys[left],keys[right],t)
                apply(rig,pose)
                for joint in profile['joints']:
                    bone=rig.pose.bones[joint['name']]
                    if joint['index'] in profile['authoring']['immutable_joints']:
                        continue
                    angles=(bone.matrix_basis.to_euler('XYZ',previous[bone.name])
                            if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
                    bone.rotation_euler=angles;previous[bone.name]=angles.copy()
                    bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:
                        bone.keyframe_insert('location',frame=frame,group=bone.name)
                if frame in markers.values():
                    trajectory.append({'frame':frame,'wrists':{s:list(rig.pose.bones['hand.'+s].head) for s in ('L','R')}})
            for name,frame in markers.items():
                action.pose_markers.new(name).frame=frame
            for layer in action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            for key in curve.keyframe_points:key.interpolation='LINEAR'
            binary,report=export_action(profile,rig,action,loop=move['loop'])
            reports[slot]={'export':report,'trajectory':trajectory}
            (args.evidence_dir/(slot+'.bin')).write_bytes(binary)
    finally:
        rig.animation_data.action=saved_action
        if saved_action:rig.animation_data.action_slot=saved_slot
        scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name,matrix in saved_basis.items():rig.pose.bones[name].matrix_basis=matrix
        bpy.context.view_layer.update()
    compare(before,snapshot())
    if hashlib.sha256(current.read_bytes()).hexdigest()!=source_hash:
        raise RuntimeError('Source changed during authoring')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    (args.evidence_dir/'authoring-report.json').write_text(json.dumps({'source_sha256':source_hash,'actions':reports},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'actions':len(reports),'candidate':str(args.output)}))


if __name__=='__main__':main()
