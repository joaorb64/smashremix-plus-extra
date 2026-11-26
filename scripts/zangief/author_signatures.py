"""Append original native-rig SPD/lariat Actions without changing acquired art."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz.create_actions import _pose_two_link
from scripts.zangief.signature_data import SLOTS,TIMINGS


def snapshot(rig):
    return ([dict(name=o.name,vertices=[tuple(v.co) for v in o.data.vertices],
            groups=[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices],
            faces=[(tuple(p.vertices),p.material_index) for p in o.data.polygons],
            uv=[tuple(v.uv) for v in o.data.uv_layers.active.data] if o.data.uv_layers.active else [],
            material_images=[(m.name,[hashlib.sha256(bytes(round(v*255) for v in n.image.pixels)).hexdigest()
                for n in m.node_tree.nodes if n.type=='TEX_IMAGE']) for m in o.data.materials])
            for o in bpy.context.scene.objects if o.type=='MESH'],
            [(b.name,tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones])


def sample(frame,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a);t=t*t*(3-2*t)
            return Vector(x).lerp(Vector(y),t)
    return Vector(knots[-1][1])


def scalar(frame,knots):return sample(frame,[(t,(v,0,0)) for t,v in knots]).x


def bake(rig,profile,slot):
    duration,markers=TIMINGS[slot];rest={b.name:b.head_local.copy() for b in rig.data.bones}
    action=bpy.data.actions.new('ZANGIEF_'+slot);action.use_fake_user=True
    action['authoring_note']='Original native-capture SPD / Double Lariat Smash adaptation; acquired art and rig preserved'
    rig.animation_data.action=None;poses=[];drift=0.;grip={}
    for frame in range(duration+1):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        envelope=math.sin(math.pi*frame/duration)**2;yaw=0.;wrist_roll=0.
        if slot=='SPD_HOLD':
            envelope=1.;yaw=scalar(frame,[(0,0),(6,0),(24,2*math.pi),(32,2*math.pi),(64,2*math.pi)])
            wrist_roll=scalar(frame,[(0,0),(8,math.pi),(32,math.pi),(64,math.pi)])
        if slot.startswith('LARIAT'):
            yaw=scalar(frame,[(0,0),(7,0),(32,4*math.pi),(40,4*math.pi),(44,4*math.pi)])
        if slot=='SPD_RECOVERY':envelope=(1-frame/duration)**2
        if slot=='LANDING_SPECIAL':envelope=(1-frame/duration)**2
        if slot=='FALL_SPECIAL':envelope=.9+.1*math.cos(2*math.pi*frame/duration)
        rotation=Matrix.Rotation(yaw,4,'Z')
        if envelope>1e-8 or abs(yaw)>1e-8:
            pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy()
            depth=(.11 if slot in ('SPD_RECOVERY','LANDING_SPECIAL') else .045)*envelope
            matrix.translation.z-=depth
            pelvis.matrix=Matrix.Translation(matrix.translation)@rotation@matrix.to_quaternion().to_matrix().to_4x4()
            bpy.context.view_layer.update()
            for side,sign in (('R',-1),('L',1)):
                start=rest['hand.'+side]
                if slot in ('SPD_START','SPD_AIR_WHIFF'):
                    target=sample(frame,[(0,start),(6,(sign*.17,-.40,1.35)),(10,(sign*.14,-.34,1.40)),(duration,start)])
                elif slot=='SPD_HOLD':
                    target=sample(frame,[(0,(sign*.14,-.32,1.39)),(6,(sign*.14,-.28,1.62)),
                        (14,(sign*.14,-.20,1.90)),(24,(sign*.14,-.22,1.86)),(32,(sign*.14,-.30,1.20)),(64,(sign*.14,-.30,1.20))])
                elif slot.startswith('LARIAT'):
                    spread=scalar(frame,[(0,0),(7,1),(32,1),(44,0)])
                    target=start.lerp(Vector((sign*.62,-.06,1.48)),spread)
                elif slot=='FALL_SPECIAL':target=start.lerp(Vector((sign*.30,-.14,1.28)),envelope)
                elif slot=='SPD_RECOVERY':target=start.lerp(Vector((sign*.14,-.30,1.20)),envelope)
                else:target=start+Vector((0,-.08,.04))*envelope
                target=rotation@target
                _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,rotation.to_3x3()@Vector((sign,.2,-.5)))
                foot=rest['foot.'+side].copy()
                airborne=(slot.endswith('AIR') or slot in ('FALL_SPECIAL','SPD_AIR_WHIFF') or slot.startswith('LARIAT') and frame>5 or slot=='SPD_HOLD' and frame>6)
                foot_lift=(envelope if slot=='FALL_SPECIAL' else scalar(frame,[(0,0),(6,0),(14,1),(24,1),(32,0),(64,0)])
                           if slot=='SPD_HOLD' else math.sin(math.pi*frame/duration)**2)
                if airborne:foot+=Vector((0,.06,.18))*foot_lift
                foot=rotation@foot
                _pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,foot,rotation.to_3x3()@Vector((sign*.2,-1,.1)))
            if slot=='SPD_HOLD':
                hand=rig.pose.bones['hand.R'];matrix=hand.matrix.copy()
                roll=rotation@Matrix.Rotation(wrist_roll,4,'Y')@rotation.inverted()
                hand.matrix=Matrix.Translation(matrix.translation)@roll@matrix.to_quaternion().to_matrix().to_4x4()
                hand.location=(0,0,0)
        if slot.startswith('LARIAT') and frame>=34:
            # Two full turns are matrix-equivalent to rest, but solving IK
            # at the final rest target can retain a different elbow/knee pole.
            # Blend the actual solved local pose back to the exact rest basis
            # through recovery; Euler key continuity retains both full spins.
            blend=(frame-34)/(duration-34);blend=blend*blend*(3-2*blend)
            for bone in rig.pose.bones:
                if frame==duration:bone.matrix_basis=Matrix.Identity(4)
                else:
                    location,quaternion,scale=bone.matrix_basis.decompose()
                    bone.matrix_basis=Matrix.LocRotScale(location*(1-blend),
                        quaternion.slerp(Matrix.Identity(4).to_quaternion(),blend),scale)
        bpy.context.view_layer.update()
        grounded=(slot in ('SPD_START','SPD_RECOVERY','LANDING_SPECIAL') or slot=='SPD_HOLD' and frame<=6 or slot=='LARIAT_GROUND' and frame<5)
        if grounded:drift=max(drift,*[(rig.pose.bones['foot.'+s].head-rest['foot.'+s]).length for s in ('L','R')])
        if frame in (6,14,24,32):grip[frame]={s:list(rig.pose.bones['hand.'+s].head) for s in ('L','R')}
        poses.append({bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones})
    endpoint=max(abs(poses[0][n][r][c]-poses[-1][n][r][c]) for n in poses[0] for r in range(4) for c in range(4))
    if slot in ('SPD_START','SPD_AIR_WHIFF','LARIAT_GROUND','LARIAT_AIR','FALL_SPECIAL') and endpoint>2e-5:
        worst=max(((abs(poses[0][n][r][c]-poses[-1][n][r][c]),n,r,c) for n in poses[0] for r in range(4) for c in range(4)))
        raise ValueError(f'{slot}: non-held endpoints differ: {endpoint}; worst={worst}')
    if drift>.03:raise ValueError('Zangief grounded foot planting drift exceeds native tolerance')
    rig.animation_data.action=action;previous={}
    for frame,pose in enumerate(poses):
        bpy.context.scene.frame_set(frame)
        for b in rig.pose.bones:b.matrix_basis=pose[b.name]
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
            bone.rotation_euler=(bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            previous[bone.name]=bone.rotation_euler.copy();bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=frame,group=bone.name)
    for name,frame in markers.items():action.pose_markers.new(name).frame=frame
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
    error=0.
    for frame,expected in enumerate(poses):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        error=max(error,max(abs(b.matrix_basis[r][c]-expected[b.name][r][c]) for b in rig.pose.bones for r in range(4) for c in range(4)))
    if error>2e-5:raise ValueError('Zangief keyed Action differs from solved poses')
    return dict(duration=duration,endpoint_matrix_error=endpoint,maximum_ground_foot_drift=drift,maximum_keyed_matrix_error=error,hand_origins=grip)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise FileExistsError('Write a fresh candidate')
    profile=load_profile(ROOT/'extra_characters/Zangief/profile.json');rig=bpy.data.objects['HumanoidRig']
    before=snapshot(rig);idle,_=export_action(profile,rig,bpy.data.actions['ZANGIEF_IDLE'],loop=True)
    if any(bpy.data.actions.get('ZANGIEF_'+s) for s in SLOTS):raise ValueError('Preserve existing owned signature Actions')
    clips={slot:bake(rig,profile,slot) for slot in SLOTS}
    after,_=export_action(profile,rig,bpy.data.actions['ZANGIEF_IDLE'],loop=True)
    if before!=snapshot(rig) or idle!=after:raise ValueError('Acquired model/textures/rest rig or existing idle changed')
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.render.fps=60;bpy.context.scene.frame_set(0)
    bpy.context.scene['zangief_signature_pass']='real native grounded SPD and rising Double Lariat Smash adaptation'
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),acquired_geometry_textures_rest_rig_idle_preserved=True,
        source_game_motion_imported=False,clips=clips),indent=2)+'\n')


if __name__=='__main__':main()
