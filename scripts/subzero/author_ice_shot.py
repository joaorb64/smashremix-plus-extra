"""Add ice cast/recovery Actions to a fresh candidate of the saved source."""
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
from scripts.subzero.ice_move import DURATION,RELEASE,SLOTS


def snapshot(rig):
    meshes=[]
    for obj in bpy.data.objects:
        if obj.type!='MESH':continue
        meshes.append((obj.name,[tuple(v.co) for v in obj.data.vertices],
            [tuple((obj.vertex_groups[g.group].name,g.weight) for g in v.groups) for v in obj.data.vertices],
            [(tuple(p.vertices),p.material_index) for p in obj.data.polygons],
            [(m.name,tuple(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value)) for m in obj.data.materials]))
    return meshes,[(b.name,tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones]


def sample(frame,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a);t=t*t*(3-2*t)
            return Vector(x).lerp(Vector(y),t)
    return Vector(knots[-1][1])


def bake(rig,profile,slot):
    action=bpy.data.actions.new('SUBZERO_'+slot);action.use_fake_user=True
    action['authoring_note']='Original two-hand ice cast; release16, recovery44; nonlooping'
    # IK updates the depsgraph repeatedly. An active, partially keyed Action
    # would reapply prior frames during those solves and accumulate crouching.
    # Solve every frame with animation detached, then key the cached bases.
    rig.animation_data.action=None
    rest={b.name:b.head_local.copy() for b in rig.data.bones};poses=[];drift=0.;release_hands={}
    for frame in range(DURATION+1):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        gather=math.sin(math.pi*frame/DURATION)**2
        if frame not in (0,DURATION):
            pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy();matrix.translation.z-=.045*gather;pelvis.matrix=matrix
            bpy.context.view_layer.update()
            spine=rig.pose.bones['spine'];matrix=spine.matrix.copy()
            spine.matrix=Matrix.Translation(matrix.translation)@Matrix.Rotation(.09*gather,4,'X')@matrix.to_quaternion().to_matrix().to_4x4()
            spine.location=(0,0,0);bpy.context.view_layer.update()
            for suffix,sign in (('R',-1),('L',1)):
                start=rest['hand.'+suffix]
                target=sample(frame,[(0,start),(8,(sign*.13,-.24,1.34)),(12,(sign*.12,-.31,1.40)),
                    (16,(sign*.15,-.50,1.47)),(20,(sign*.15,-.44,1.46)),(28,(sign*.17,-.34,1.37)),(44,start)])
                _pose_two_link(rig,'upper_arm.'+suffix,'forearm.'+suffix,'hand.'+suffix,target,(sign,.15,-.45))
                foot=rest['foot.'+suffix].copy()
                if slot.endswith('AIR'):foot+=Vector((0,.02,.07))*gather
                _pose_two_link(rig,'thigh.'+suffix,'shin.'+suffix,'foot.'+suffix,foot,(sign*.2,-1,.1))
        bpy.context.view_layer.update()
        if slot.endswith('GROUND'):
            drift=max(drift,*[(rig.pose.bones['foot.'+suffix].head-rest['foot.'+suffix]).length for suffix in ('L','R')])
        if frame==RELEASE:release_hands={suffix:list(rig.pose.bones['hand.'+suffix].head) for suffix in ('L','R')}
        poses.append({bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones})
    endpoint=max(abs(poses[0][name][r][c]-poses[-1][name][r][c]) for name in poses[0] for r in range(4) for c in range(4))
    if endpoint>1e-6 or drift>.025:raise ValueError('Ice cast endpoints or grounded foot planting failed')
    if any(not 1.35<point[2]<1.6 or not -.56<point[1]<-.40 for point in release_hands.values()):
        raise ValueError('Ice release hands missed the forward chest-height cast pose')
    rig.animation_data.action=action;previous={}
    for frame,pose in enumerate(poses):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=pose[bone.name]
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']]
            bone.rotation_euler=(bone.matrix_basis.to_euler('XYZ',previous[bone.name])
                if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            previous[bone.name]=bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location',frame=frame,group=bone.name)
    for name,frame in (('CAST_READY',8),('ICE_RELEASE',RELEASE),('RECOVERY',28)):
        action.pose_markers.new(name).frame=frame
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
    keyed_error=0.;keyed_drift=0.
    for frame,expected in enumerate(poses):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        keyed_error=max(keyed_error,max(abs(bone.matrix_basis[r][c]-expected[bone.name][r][c])
            for bone in rig.pose.bones for r in range(4) for c in range(4)))
        if slot.endswith('GROUND'):
            keyed_drift=max(keyed_drift,*[(rig.pose.bones['foot.'+suffix].head-rest['foot.'+suffix]).length for suffix in ('L','R')])
    if keyed_error>2e-5 or keyed_drift>.025:raise ValueError('Evaluated keyed Action diverges from solved poses or grounded planting')
    return dict(endpoint_matrix_error=endpoint,maximum_ground_foot_drift=drift,release_hands=release_hands,
                maximum_keyed_pose_matrix_error=keyed_error,maximum_evaluated_ground_foot_drift=keyed_drift)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    parser.add_argument('--replace-existing',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise FileExistsError('Write a fresh candidate, preserving source')
    profile=load_profile(ROOT/'extra_characters/SubZero/profile.json');rig=bpy.data.objects['HumanoidRig']
    saved=rig.animation_data.action;frame=bpy.context.scene.frame_current;before=snapshot(rig)
    idle,_=export_action(profile,rig,bpy.data.actions['SUBZERO_IDLE'],loop=True)
    rig.animation_data.action=None
    for slot in SLOTS:
        existing=bpy.data.actions.get('SUBZERO_'+slot)
        if existing:
            if not args.replace_existing or not existing.get('authoring_note','').startswith('Original two-hand ice cast'):
                raise ValueError('Preserve existing cast; explicit owned-Action replacement required')
            bpy.data.actions.remove(existing)
    clips={slot:bake(rig,profile,slot) for slot in SLOTS}
    after_idle,_=export_action(profile,rig,bpy.data.actions['SUBZERO_IDLE'],loop=True)
    if before!=snapshot(rig) or idle!=after_idle:raise ValueError('Ice authoring changed geometry, rest rig or existing idle')
    rig.animation_data.action=saved;bpy.context.scene.frame_set(frame)
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.render.fps=60;bpy.context.scene['subzero_ice_shot']='ground/air44f, release16f, recovery44'
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(original_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        geometry_rest_rig_and_idle_preserved=True,actions=['SUBZERO_'+slot for slot in SLOTS],duration_frames=DURATION,release_frame=RELEASE,clips=clips)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
