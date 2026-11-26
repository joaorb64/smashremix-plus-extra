"""Add owned charge/brace/recoil FK Actions without changing acquired art/rig."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz.create_actions import _pose_two_link
from scripts.achilles.signature_data import TIMINGS,BASELINE_SCENE_SHA256


def snapshot(rig):
    rows=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        rows.append(dict(name=obj.name,vertices=[tuple(v.co) for v in obj.data.vertices],faces=[(tuple(p.vertices),p.material_index) for p in obj.data.polygons],
            weights=[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in obj.data.vertices],
            uv={layer.name:[tuple(v.uv) for v in layer.data] for layer in obj.data.uv_layers},
            materials=[m.name for m in obj.data.materials]))
    return dict(meshes=rows,bones=[(b.name,b.parent.name if b.parent else None,tuple(v for row in b.matrix_local for v in row)) for b in rig.data.bones],
        textures=[(i.name,hashlib.sha256(i.packed_file.data).hexdigest()) for i in bpy.data.images if i.packed_file])


def action_snapshot(action):
    return [(c.data_path,c.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation) for k in c.keyframe_points]) for c in _curves(action)]


def scalar(frame,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=frame<=b:
            w=(frame-a)/(b-a);w=w*w*(3-2*w);return x+(y-x)*w
    return knots[0][1] if frame<knots[0][0] else knots[-1][1]


def plant_foot(rig,side,target,pole):
    """Reach the real foot joint through the fixed native ankle helper.

    The generic expressive-arm solver clamps at98.5%extension, lifting a
    nearly straight resting leg by15mm. Planted legs use99.98% with the actual
    thigh->shin->foot reference vectors, no changed lengths/scales/translations.
    """
    upper,lower,end=(rig.pose.bones[n+'.'+side] for n in ('thigh','shin','foot'))
    start=upper.head.copy();length0=(lower.bone.head_local-upper.bone.head_local).length
    length1=(end.bone.head_local-lower.bone.head_local).length;delta=Vector(target)-start;direction=delta.normalized()
    distance=min((length0+length1)*.9998,max(abs(length0-length1)+.0002,delta.length))
    target=start+direction*distance;along=(length0**2-length1**2+distance**2)/(2*distance)
    height=math.sqrt(max(0,length0**2-along**2));bend=Vector(pole)-direction*Vector(pole).dot(direction)
    if bend.length<1e-6:raise ValueError('Planted foot pole is singular')
    knee=start+direction*along+bend.normalized()*height
    for bone,tip,reference in ((upper,knee,lower.bone.head_local-upper.bone.head_local),(lower,target,end.bone.head_local-lower.bone.head_local)):
        bpy.context.view_layer.update();rest=bone.bone.matrix_local.to_quaternion()
        rotation=reference.normalized().rotation_difference((tip-bone.head).normalized())@rest
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update();end.matrix=Matrix.LocRotScale(end.head,end.bone.matrix_local.to_quaternion(),(1,1,1))
    end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()


def solve(rig,kind,weight,*,air=False,thrust=0.,recoil=0.):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    # Blender's evaluated heads/world matrices otherwise retain the preceding
    # held/air pose after assigning local identities, including at weight0.
    bpy.context.view_layer.update()
    if weight<1e-10:return
    rest={b.name:b.head_local.copy() for b in rig.data.bones};pelvis=rig.pose.bones['pelvis']
    offset=(Vector((0,-.06*thrust,-.04*thrust)) if kind=='spear' else Vector((0,0,-.025*weight)))
    pelvis.matrix=Matrix.Translation(offset)@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];rot=(Matrix.Rotation(.22*thrust,4,'X')@Matrix.Rotation(-.22*weight*(1-thrust),4,'Z') if kind=='spear' else Matrix.Rotation(-.08*weight-.14*recoil,4,'X'))
    spine.matrix=Matrix.Translation(spine.head)@rot@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0)
    bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        hand=rig.pose.bones['hand.'+side]
        if kind=='spear':
            target=(Vector((-.30,.10,1.38)).lerp(Vector((-.18,-.63,1.34)),thrust) if side=='R' else Vector((.29,-.12,1.37)))
            rotation=(Matrix.Identity(4).to_quaternion().slerp((Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')).to_quaternion(),weight)@hand.bone.matrix_local.to_quaternion()
                if side=='R' else hand.bone.matrix_local.to_quaternion())
        else:
            target=Vector((.20,-.40+.05*recoil,1.36)) if side=='L' else Vector((-.34,.03,1.15))
            rotation=Matrix.Rotation(.07*recoil if side=='L' else 0,4,'X').to_quaternion()@hand.bone.matrix_local.to_quaternion()
        _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,rest[hand.name].lerp(target,weight),(sign,.25,-.4),rotation)
    for side,sign in (('L',1),('R',-1)):
        foot=rig.pose.bones['foot.'+side];target=rest[foot.name]+(Vector((0,.04,.16))*weight if air else Vector())
        if air:_pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1),foot.bone.matrix_local.to_quaternion())
        elif offset.length>1e-10:plant_foot(rig,side,target,(sign*.2,-1,.1))
    bpy.context.view_layer.update()


def pose_for(rig,slot,frame):
    duration=TIMINGS[slot][0];air=slot.endswith('_AIR')
    if 'WIND' in slot:weight=scalar(frame,[(0,0),(duration,1)]);thrust=recoil=0.;kind='spear'
    elif 'HOLD' in slot:weight=1.;thrust=recoil=0.;kind='spear'
    elif 'RELEASE' in slot:
        weight=scalar(frame,[(0,1),(10,1),(duration,0)]);thrust=scalar(frame,[(0,0),(6,1),(10,1),(duration,0)]);recoil=0.;kind='spear'
    elif 'REACT' in slot:
        weight=scalar(frame,[(0,1),(6,1),(duration,0)]);recoil=scalar(frame,[(0,0),(3,1),(8,0),(duration,0)]);thrust=0.;kind='shield'
    else:weight=scalar(frame,[(0,0),(6,1),(26,1),(duration,0)]);thrust=recoil=0.;kind='shield'
    solve(rig,kind,weight,air=air,thrust=thrust,recoil=recoil)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);sha=hashlib.sha256(source.read_bytes()).hexdigest()
    if sha!=BASELINE_SCENE_SHA256 or args.output.exists():raise ValueError('Preserved original baseline input and fresh ignored output required')
    args.evidence_dir.mkdir(parents=True,exist_ok=True);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(ROOT/'extra_characters/Achilles/profile.json')
    before=snapshot(rig);old_actions={a.name:action_snapshot(a) for a in bpy.data.actions}
    for action in bpy.data.actions:action.use_fake_user=True
    rig.animation_data.action=None;scene.render.fps=60;rest={b.name:b.head_local.copy() for b in rig.data.bones}
    expected={};reports={};foot_guide=[];shield_front=[]
    for air in (False,True):
        suffix='AIR' if air else 'GROUND'
        solve(rig,'spear',1.,air=air);expected['spear_'+suffix]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        solve(rig,'shield',1.,air=air);expected['shield_'+suffix]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    for slot,(duration,markers) in TIMINGS.items():
        rig.animation_data.action=None;poses=[]
        for frame in range(duration+1):
            scene.frame_set(frame);pose_for(rig,slot,frame);poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
            if slot.endswith('GROUND'):
                drift=max((rig.pose.bones['foot.'+side].head-rest['foot.'+side]).length for side in ('L','R'))
                foot_guide.append(dict(slot=slot,frame=frame,maximum_foot_joint_drift_authoring=drift))
                if drift>.015:raise ValueError('Actual grounded source boot guide drift exceeds15mm: '+str(dict(slot=slot,frame=frame,drift=drift,
                    actual={side:list(rig.pose.bones['foot.'+side].head) for side in ('L','R')},rest={side:list(rest['foot.'+side]) for side in ('L','R')})))
            if slot.startswith('SHIELD') and (0<=frame<8 if 'REACT' in slot else 6<=frame<26):
                obj=bpy.data.objects['Achilles_original_left_round_shield'];graph=bpy.context.evaluated_depsgraph_get();evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                polygon=mesh.polygons[0];a,b,c=[mesh.vertices[i].co for i in polygon.vertices];normal=(b-a).cross(c-a).normalized()
                forward=normal.dot(Vector((0,-1,0)));shield_front.append(dict(slot=slot,frame=frame,actual_front_normal_dot_forward=forward))
                evaluated.to_mesh_clear()
                if forward<.8:raise ValueError('Actual active shield surface turns away from incoming front')
        suffix='AIR' if slot.endswith('AIR') else 'GROUND';identity={n:Matrix.Identity(4) for n in poses[0]}
        start=(expected['spear_'+suffix] if 'HOLD' in slot or 'RELEASE' in slot else expected['shield_'+suffix] if 'REACT' in slot else identity)
        end=expected['spear_'+suffix] if 'WIND' in slot or 'HOLD' in slot else identity
        for actual,wanted in ((poses[0],start),(poses[-1],end)):
            error=max(abs(actual[n][r][c]-wanted[n][r][c]) for n in wanted for r in range(4) for c in range(4))
            if error>2e-5:raise ValueError(slot+' exact phase transition matrix differs: '+str(error))
        action=bpy.data.actions.new('ACHILLES_'+slot);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for frame,pose in enumerate(poses):
            scene.frame_set(frame)
            for bone in rig.pose.bones:bone.matrix_basis=pose[bone.name]
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
                bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                previous[bone.name]=bone.rotation_euler.copy();bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=frame,group=bone.name)
        for name,tick in markers.items():action.pose_markers.new(name).frame=tick
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        binary,report=export_action(profile,rig,action,loop='HOLD' in slot);reports[slot]=report
    if before!=snapshot(rig):raise ValueError('Author changed actual body/props/material texture bytes/native rest rig')
    if any(old_actions[name]!=action_snapshot(bpy.data.actions[name]) for name in old_actions):raise ValueError('Original source diagnostic changed')
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=bpy.data.actions['ACHILLES_SPEAR_WIND_GROUND'];scene.frame_set(0)
    report=dict(source=str(source.resolve()),source_sha256=sha,source_saved=False,body_props_texture_rest_rig_exact=True,
        original_source_actions_exact=list(old_actions),inherited_idle_unchanged=True,source_game_motion_supplied=False,
        actions=reports,grounded_foot_guides=foot_guide,active_actual_shield_front=shield_front)
    scene['achilles_signature_authoring']=json.dumps(report);bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=sha:raise ValueError('Author changed canonical baseline source')
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest();(args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(output=str(args.output),actions=len(reports),body_props_textures_rig_exact=True)))


if __name__=='__main__':main()
