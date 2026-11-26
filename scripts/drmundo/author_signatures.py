"""Add editable bonesaw throw and medicine/flex Actions to a fresh candidate."""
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
from scripts.drmundo.signature_data import SLOTS,THROW_DURATION,RELEASE,DOSAGE_DURATION,HEAL_TICKS


def snapshot(rig):
    return ([dict(name=o.name,vertices=[tuple(v.co) for v in o.data.vertices],
             groups=[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],
             faces=[(tuple(p.vertices),p.material_index) for p in o.data.polygons],
             uv=[tuple(v.uv) for v in o.data.uv_layers.active.data])
             for o in bpy.context.scene.objects if o.type=='MESH'],
            [(b.name,tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones])


def sample(frame,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a);t=t*t*(3-2*t)
            return Vector(x).lerp(Vector(y),t)
    return Vector(knots[-1][1])


def bake(rig,profile,slot):
    duration=96 if slot=='IDLE' else THROW_DURATION if slot.startswith('BONESAW') else DOSAGE_DURATION
    action=bpy.data.actions.new('DRMUNDO_'+slot);action.use_fake_user=True
    action['authoring_note']='Original Dr. Mundo signature pass; actual source mesh and native rest rig preserved'
    if slot.startswith('BONESAW'):
        action['authoring_note']='One-arm overhand cleaver throw: shoulder windup, elbow lead, wrist release and follow-through'
    rig.animation_data.action=None;rest={b.name:b.head_local.copy() for b in rig.data.bones}
    poses=[];ground_drift=0
    for frame in range(duration+1):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        envelope=math.sin(math.pi*frame/duration)**2
        if slot=='IDLE':envelope*=.12
        if frame not in (0,duration):
            pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy();matrix.translation.z-=.025*envelope
            pelvis.matrix=matrix;bpy.context.view_layer.update()
            spine=rig.pose.bones['spine'];matrix=spine.matrix.copy()
            angle=(.08 if slot.startswith('BONESAW') else -.055)*envelope
            twist=0
            if slot.startswith('BONESAW'):
                # Coil away from the throw, then drive the right shoulder forward.
                angle=sample(frame,[(0,(0,0,0)),(9,(-.055,0,0)),
                    (RELEASE,(.09,0,0)),(20,(.12,0,0)),(duration,(0,0,0))]).x
                twist=sample(frame,[(0,(0,0,0)),(9,(-.12,0,0)),
                    (RELEASE,(.10,0,0)),(20,(.13,0,0)),(duration,(0,0,0))]).x
            spine.matrix=Matrix.Translation(matrix.translation)@Matrix.Rotation(twist,4,'Z')@Matrix.Rotation(angle,4,'X')@matrix.to_quaternion().to_matrix().to_4x4()
            spine.location=(0,0,0);bpy.context.view_layer.update()
            for side,sign in (('R',-1),('L',1)):
                start=rest['hand.'+side]
                pole=Vector((sign,.2,-.5));hand_rotation=None
                if slot.startswith('BONESAW'):
                    if side=='R':
                        target=sample(frame,[(0,start),(6,(-.49,.18,1.46)),
                            (10,(-.44,.25,1.85)),(12,(-.43,-.12,1.94)),
                            (RELEASE,(-.38,-.54,1.69)),(19,(-.24,-.55,1.30)),
                            (28,(-.32,-.20,1.10)),(duration,start)])
                        pole=sample(frame,[(0,(-1,.2,-.5)),(9,(-1,.15,-.1)),
                            (12,(-1,0,.65)),(19,(-1,-.2,.15)),(duration,(-1,.2,-.5))])
                        wrist=sample(frame,[(0,(0,0,0)),(10,(-.8,0,0)),
                            (12,(-.55,0,0)),(RELEASE,(.1,0,0)),(19,(.55,0,0)),(duration,(0,0,0))]).x
                        hand_rotation=(Matrix.Rotation(wrist,4,'X').to_quaternion()
                            @rig.data.bones['hand.R'].matrix_local.to_quaternion())
                    else:
                        # The free hand stays low; it balances rather than miming a cast.
                        target=start+sample(frame,[(0,(0,0,0)),(10,(.025,.035,.025)),
                            (19,(.02,-.025,.035)),(duration,(0,0,0))])
                elif slot.startswith('DOSAGE'):
                    pulse=math.sin(2*math.pi*frame/30)*.015*envelope
                    target=start.lerp(Vector((sign*(.32+pulse),-.17,1.35+pulse)),envelope)
                else:target=start+Vector((0,-.04,.03))*envelope
                _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,pole,hand_rotation)
                foot=rest['foot.'+side].copy()
                if slot.endswith('AIR'):foot+=Vector((0,.03,.09))*envelope
                _pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,foot,(sign*.2,-1,.1))
        bpy.context.view_layer.update()
        if not slot.endswith('AIR'):
            ground_drift=max(ground_drift,*[(rig.pose.bones['foot.'+s].head-rest['foot.'+s]).length for s in ('L','R')])
        poses.append({bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones})
    endpoint=max(abs(poses[0][n][r][c]-poses[-1][n][r][c]) for n in poses[0] for r in range(4) for c in range(4))
    if endpoint>1e-6 or ground_drift>.025:raise ValueError('Signature endpoints/foot planting failed')
    rig.animation_data.action=action;previous={}
    for frame,pose in enumerate(poses):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=pose[bone.name]
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
            bone.rotation_euler=(bone.matrix_basis.to_euler('XYZ',previous[bone.name])
                if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            previous[bone.name]=bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location',frame=frame,group=bone.name)
    markers={'BONESAW_RELEASE':RELEASE} if slot.startswith('BONESAW') else {
        'DOSAGE_HEAL_'+str(i+1):f for i,f in enumerate(HEAL_TICKS)} if slot.startswith('DOSAGE') else {}
    for name,frame in markers.items():action.pose_markers.new(name).frame=frame
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
    error=0
    for frame,expected in enumerate(poses):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        error=max(error,max(abs(bone.matrix_basis[r][c]-expected[bone.name][r][c])
            for bone in rig.pose.bones for r in range(4) for c in range(4)))
    if error>2e-5:raise ValueError('Keyed signature diverged from solved poses')
    return dict(duration=duration,endpoint_matrix_error=endpoint,ground_foot_drift=ground_drift,keyed_matrix_error=error)


def projectile_source(rig,profile):
    scene=bpy.data.scenes.new('DrMundoBonesawSource')
    original=bpy.data.objects['DrMundo_Riot_import'];vertices=[];faces=[];colors=[]
    hand=rig.data.bones['hand.R'].head_local
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    for poly in original.data.polygons:
        material=original.data.materials[poly.material_index]
        if not material.name.startswith('Mundo_weapon_'):continue
        if any(not any(original.vertex_groups[g.group].name=='hand.R' and g.weight>.99
                       for g in original.data.vertices[i].groups) for i in poly.vertices):continue
        node=next(n for n in material.node_tree.nodes if n.type=='TEX_IMAGE');image=node.image
        pixels=list(image.pixels);w,h=image.size;face=[]
        for vertex_index,loop in zip(poly.vertices,poly.loop_indices):
            # Preserve fitted fighter-model coordinates at the actual hand grip.
            # Export explicitly rotates model +Z forward into weapon-world +X.
            point=conversion.to_3x3()@(original.data.vertices[vertex_index].co-hand)
            face.append(len(vertices));vertices.append(tuple(point/333.333333333))
            uv=original.data.uv_layers.active.data[loop].uv
            x=min(w-1,max(0,int(uv.x*w)));y=min(h-1,max(0,int(uv.y*h)))
            colors.append(tuple(round(v*255) for v in pixels[(y*w+x)*4:(y*w+x+1)*4]))
        faces.append(face)
    if not faces:raise ValueError('Actual source weapon faces not found')
    mesh=bpy.data.meshes.new('DrMundo_actual_source_bonesaw');mesh.from_pydata(vertices,[],faces);mesh.update()
    attribute=mesh.color_attributes.new(name='SourceDiffuse',type='BYTE_COLOR',domain='POINT')
    for item,color in zip(attribute.data,colors):item.color_srgb=tuple(v/255 for v in color)
    obj=bpy.data.objects.new('DrMundoBonesawSource',mesh);scene.collection.objects.link(obj)
    obj['source_note']='Selected actual fitted Riot Weapon faces; source diffuse sampled to native vertex colors'
    scene['runtime_units_per_metre']=333.333333333
    return len(faces)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise FileExistsError('Write a fresh candidate')
    profile=load_profile(ROOT/'extra_characters/DrMundo/profile.json');rig=bpy.data.objects['HumanoidRig']
    before=snapshot(rig);diagnostic,_=export_action(profile,rig,bpy.data.actions['MUNDO_ARTICULATION_CHECK'])
    if any(bpy.data.actions.get('DRMUNDO_'+s) for s in ('IDLE',*SLOTS)):raise ValueError('Preserve existing owned Actions')
    clips={slot:bake(rig,profile,slot) for slot in ('IDLE',*SLOTS)}
    after,_=export_action(profile,rig,bpy.data.actions['MUNDO_ARTICULATION_CHECK'])
    if snapshot(rig)!=before or diagnostic!=after:raise ValueError('Geometry, native rig or prior diagnostic changed')
    faces=projectile_source(rig,profile);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.render.fps=60;bpy.context.scene.frame_set(0)
    bpy.context.scene['mundo_signature_pass']='source bonesaw throw and vulnerable five-tick regeneration channel'
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(original_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                source_geometry_rest_rig_and_diagnostic_preserved=True,clips=clips,actual_source_bonesaw_faces=faces)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
