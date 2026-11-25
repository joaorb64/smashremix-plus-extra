"""One-time knife handle refit and dedicated 34-tick throwing Actions.

Existing rig/rest transforms, other meshes/materials and seven old Actions are
preserved. Ordinary builds export the saved source; they never run this script.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.import_rcp90 import aim_arm
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.export_model import export_model
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices

EVENTS={'KNIFE_RELEASE':12,'KNIFE_REARM':28}
KEYS=[ # frame, wrist XYZ, wrist pitch, spine forward lean, spine twist
    (0,None,0,0,0),
    (2,(-.43,-.08,1.29),-15,-.01,-.04),
    (5,(-.47,.12,1.77),-70,-.07,-.18),
    (8,(-.47,.24,1.89),-100,-.06,-.22),
    (10,(-.40,-.05,1.83),-60,0,-.10),
    (11,(-.33,-.31,1.73),-15,.04,.05),
    (12,(-.28,-.55,1.60),25,.09,.18),
    (14,(-.21,-.54,1.25),45,.12,.18),
    (18,(-.18,-.40,1.14),40,.08,.10),
    (23,(-.37,-.16,1.05),15,.02,.04),
    (28,None,0,0,0),
    (34,None,0,0,0),
]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--evidence-dir',type=Path,required=True)
    p.add_argument('--native-dir',type=Path,required=True)
    p.add_argument('--replace-source',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing source requires --replace-source')
    if any(bpy.data.actions.get(n) for n in ('BORIS_KNIFE_GROUND','BORIS_KNIFE_AIR')):
        raise ValueError('Knife Actions already exist; edit authored source instead')
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    before=snapshot()
    preserved=json.loads(json.dumps(before))
    preserved['meshes'].pop('BorisThrowingKnife')
    source_hash=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    profile=load_profile(); rig=bpy.data.objects['HumanoidRig']; scene=bpy.context.scene
    old_action,old_slot=rig.animation_data.action,rig.animation_data.action_slot
    old_frame,old_subframe=scene.frame_current,scene.frame_subframe
    old_basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    native=runtime_world_matrices(profile)[12]
    to_native=native.inverted()@conversion
    units=(conversion@Vector((1,0,0))).length
    knife=bpy.data.objects['BorisThrowingKnife']
    # Recover original canonical blade/handle coordinates in its accepted
    # firing pose. hand.R origin is wrist; actual fist center is 23 units below.
    a=bpy.data.actions['BORIS_NSP_GROUND']
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
    scene.frame_set(12);bpy.context.view_layer.update()
    hand=rig.pose.bones['hand.R'].matrix.copy()
    deform=hand@rig.data.bones['hand.R'].matrix_local.inverted()
    angle=math.radians(40);s,c=math.sin(angle),math.cos(angle)
    grip=hand.translation+Vector((0,0,-23))/units
    canonical=[]
    for vertex in knife.data.vertices:
        d=(deform@vertex.co-grip)*units
        forward,up=-d.y,d.z
        canonical.append(Vector((forward*c+up*s,d.x,-forward*s+up*c)))
    groups={i:set() for i in range(len(knife.data.vertices))}
    for polygon in knife.data.polygons:
        for i in polygon.vertices:groups[i].add(polygon.material_index)
    def fitted(point):
        f,side,up=point
        f,up=f*c-up*s,f*s+up*c
        return deform.inverted()@(grip+Vector((side,-f,up))/units)
    for index,point in enumerate(canonical):
        if groups[index]&{4,5}:
            point.z=-58+(point.z+38)*(91/99)
        elif groups[index]&{2,3}:
            point.z-=20
        else:
            point.z*=30/42 if point.z>=0 else 50/30
        knife.data.vertices[index].co=fitted(point)
    knife.data.update()
    knife['boris_muzzle_local']=list(to_native@deform.inverted()@grip)
    knife['boris_held_cant_degrees']=40
    knife['authoring_note']='Reverse grip: brown handle visibly extends beyond fingers before gold guard; 179 units total. Dedicated shoulder/elbow throw releases at 12, empty hand until 28, ends at 34.'
    # Native hand-space intervals are rigid across every pose: prove brown
    # handle through fist and a clear exposed brown section before the guard.
    native_grip=Vector(knife['boris_muzzle_local'])
    axis=(to_native@fitted((0,0,-1))-native_grip).normalized()
    hand_vertices=[]
    for obj in scene.objects:
        if obj.type!='MESH' or obj.get('boris_role'):continue
        hand_vertices.extend(to_native@v.co for v in obj.data.vertices
            if any(obj.vertex_groups[g.group].name=='hand.R' for g in v.groups))
    parts={'hand':hand_vertices}
    for name,material_ids in [('handle',{0,1}),('guard',{2,3}),('blade',{4,5})]:
        indices={i for poly in knife.data.polygons if poly.material_index in material_ids for i in poly.vertices}
        parts[name]=[to_native@knife.data.vertices[i].co for i in indices]
    intervals={name:[min((v-native_grip).dot(axis) for v in vertices),
                     max((v-native_grip).dot(axis) for v in vertices)] for name,vertices in parts.items()}
    assert intervals['handle'][0]<intervals['hand'][0] and intervals['handle'][1]>intervals['hand'][1]
    assert intervals['guard'][0]-intervals['hand'][1]>18
    assert intervals['blade'][0]-intervals['hand'][1]>28
    # Bake FK rotations at every game tick. No constraints, drivers, new joints
    # or translations of limb bones remain in the authored Actions.
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    rest_wrist=rig.pose.bones['hand.R'].head.copy()
    hand_rest_rotation=rig.data.bones['hand.R'].matrix_local.to_quaternion()
    left_rest=rig.pose.bones['hand.L'].head.copy()
    visible={j['name'] for j in profile['joints'] if j['index'] not in profile['authoring']['immutable_joints']}
    trajectory=[]; exports={}
    def solve(side,target):
        upper=rig.pose.bones['upper_arm.'+side]
        fore=rig.pose.bones['forearm.'+side];h=rig.pose.bones['hand.'+side]
        maximum=((fore.bone.head_local-upper.bone.head_local).length+(h.bone.head_local-fore.bone.head_local).length)*.985
        delta=target-upper.head
        if delta.length>maximum:target=upper.head+delta.normalized()*maximum
        aim_arm(rig,side,target)
    for action_name in ('BORIS_KNIFE_GROUND','BORIS_KNIFE_AIR'):
        action=bpy.data.actions.new(action_name);action.use_fake_user=True
        action['authoring_note']='Dedicated overhand throw: wind-up 8, forward release 12, follow-through 14–23, rearm 28, finish 34. Same authored upper-body motion on ground/air.'
        action['boris_knife_throw']=True
        rig.animation_data.action=action
        previous={}
        for frame in range(35):
            scene.frame_set(frame)
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            before_key=max(k for k in KEYS if k[0]<=frame)
            after_key=min(k for k in KEYS if k[0]>=frame)
            t=0 if before_key[0]==after_key[0] else (frame-before_key[0])/(after_key[0]-before_key[0])
            # Mild easing during wind-up/recovery; the release sweep stays fast.
            weight=t if 8<=frame<=14 else t*t*(3-2*t)
            pa=Vector(before_key[1]) if before_key[1] else rest_wrist
            pb=Vector(after_key[1]) if after_key[1] else rest_wrist
            wrist=pa.lerp(pb,weight)
            pitch,lean,twist=[before_key[i]+(after_key[i]-before_key[i])*weight for i in (2,3,4)]
            rig.pose.bones['spine'].rotation_euler=(lean,twist,0)
            rig.pose.bones['neck'].rotation_euler=(0,-twist*.35,0)
            bpy.context.view_layer.update()
            if frame not in (0,28,29,30,31,32,33,34):
                solve('R',wrist)
                right=rig.pose.bones['hand.R']
                right.matrix=Matrix.LocRotScale(right.head,
                    (Matrix.Rotation(math.radians(pitch),4,'X')@hand_rest_rotation.to_matrix().to_4x4()).to_quaternion(),(1,1,1))
                right.location=(0,0,0);right.scale=(1,1,1)
                amplitude=min(1,frame/5,(28-frame)/5)
                left_target=left_rest.lerp(Vector((.36,-.20,1.26)),max(0,amplitude))
                solve('L',left_target)
            for bone in rig.pose.bones:
                if bone.name in visible:
                    rotation=(bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous
                              else bone.matrix_basis.to_euler('XYZ'))
                    bone.rotation_euler=rotation
                    previous[bone.name]=rotation.copy()
                    bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            rig.pose.bones['pelvis'].keyframe_insert('location',frame=frame,group='pelvis')
            bpy.context.view_layer.update()
            if action_name=='BORIS_KNIFE_GROUND':
                dh=rig.pose.bones['hand.R'].matrix@rig.data.bones['hand.R'].matrix_local.inverted()
                release=dh@to_native.inverted()@native_grip
                trajectory.append(dict(frame=frame,wrist=list(rig.pose.bones['hand.R'].head),release_world=list(release),
                    held_visible=not(12<=frame<28)))
        for name,frame in EVENTS.items():action.pose_markers.new(name).frame=frame
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:key.interpolation='LINEAR'
        binary,report=export_action(profile,rig,action,loop=False)
        assert report['duration_ticks']==34
        exports[action_name]=report
        (args.evidence_dir/(action_name+'.bin')).write_bytes(binary)
    rig.animation_data.action=old_action;rig.animation_data.action_slot=old_slot
    scene.frame_set(old_frame,subframe=old_subframe)
    for name,basis in old_basis.items():rig.pose.bones[name].matrix_basis=basis
    bpy.context.view_layer.update()
    compare(preserved,snapshot())
    native_main=(args.native_dir/'main.bin').read_bytes();native_model=(args.native_dir/'character.bin').read_bytes()
    main_binary,model_binary,model=export_model(profile,rig,native_main,native_model)
    assert len(model_binary)<=256000
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report=dict(source_before_sha256=source_hash,source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        preserved_original_blocks={k:len(v) for k,v in preserved.items()},changed_mesh='BorisThrowingKnife',
        native_hand_axis=list(axis),native_grip=list(native_grip),native_part_intervals=intervals,
        visible_handle_after_fist=intervals['handle'][1]-intervals['hand'][1],
        blade_clearance_after_fist=intervals['blade'][0]-intervals['hand'][1],
        actions=exports,markers=EVENTS,duration_ticks=34,trajectory=trajectory,model_bytes=len(model_binary))
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.evidence_dir/'source-before.json').write_text(json.dumps(preserved,indent=2)+'\n')
    (args.evidence_dir/'model-report.json').write_text(json.dumps(model,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='trajectory'}))


if __name__=='__main__':main()
