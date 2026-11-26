"""Append original pass/dunk Actions and basketball to a preserved candidate."""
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
from scripts.rodman.signature_data import TIMINGS,SLOTS,DUNK_LAUNCH


def snapshot(rig):
    records=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or obj.get('rodman_role')=='basketball':continue
        records.append(dict(name=obj.name,vertices=[tuple(v.co) for v in obj.data.vertices],
            groups=[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in obj.data.vertices],
            faces=[(tuple(p.vertices),p.material_index) for p in obj.data.polygons],
            uv=[tuple(v.uv) for v in obj.data.uv_layers.active.data] if obj.data.uv_layers.active else [],
            materials=[dict(name=m.name,images=[hashlib.sha256(bytes(round(v*255) for v in n.image.pixels)).hexdigest()
                for n in m.node_tree.nodes if n.type=='TEX_IMAGE']) for m in obj.data.materials]))
    return records,[(b.name,tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones]


def sample(frame,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a);t=t*t*(3-2*t)
            return Vector(x).lerp(Vector(y),t)
    return Vector(knots[-1][1])


def bake(rig,profile,slot):
    duration,markers=TIMINGS[slot];rest={b.name:b.head_local.copy() for b in rig.data.bones}
    action=bpy.data.actions.new('RODMAN_'+slot);action.use_fake_user=True
    action['authoring_note']='Original Hangtime-inspired chest pass/rising dunk; archived sprite staging reference only'
    rig.animation_data.action=None;poses=[];drift=0.;hands={}
    for frame in range(duration+1):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        envelope=math.sin(math.pi*frame/duration)**2
        if slot=='IDLE':envelope*=.10
        if slot=='LANDING_SPECIAL':envelope=(1-frame/duration)**2
        if slot=='FALL_SPECIAL':envelope=.90+.10*math.cos(2*math.pi*frame/duration)
        if envelope>1e-8:
            depth=(.10 if slot=='LANDING_SPECIAL' else .035)*envelope
            pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy();matrix.translation.z-=depth
            pelvis.matrix=matrix;bpy.context.view_layer.update()
            spine=rig.pose.bones['spine'];matrix=spine.matrix.copy()
            spine.matrix=Matrix.Translation(matrix.translation)@Matrix.Rotation(.07*envelope,4,'X')@matrix.to_quaternion().to_matrix().to_4x4()
            spine.location=(0,0,0);bpy.context.view_layer.update()
            for side,sign in (('R',-1),('L',1)):
                start=rest['hand.'+side]
                if slot.startswith('PASS'):
                    target=sample(frame,[(0,start),(5,(sign*.11,-.28,1.35)),(12,(sign*.10,-.53,1.39)),
                                         (18,(sign*.17,-.44,1.35)),(duration,start)])
                elif slot.startswith('DUNK'):
                    if side=='R':
                        target=sample(frame,[(0,start),(5,(-.12,-.28,1.36)),(10,(-.08,-.14,1.93)),
                            (15,(-.08,-.16,2.14)),(20,(-.08,-.42,1.65)),(26,(-.10,-.49,1.30)),(duration,start)])
                    else:
                        target=sample(frame,[(0,start),(5,(.13,-.26,1.35)),(12,(.36,-.1,1.62)),
                            (20,(.34,-.20,1.51)),(30,(.30,-.15,1.30)),(duration,start)])
                elif slot=='FALL_SPECIAL':target=start.lerp(Vector((sign*.28,-.19,1.30)),envelope)
                else:target=start+Vector((0,-.06,.03))*envelope
                _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.2,-.5))
                foot=rest['foot.'+side].copy()
                airborne=slot.endswith('AIR') or slot=='FALL_SPECIAL' or slot.startswith('DUNK') and frame>DUNK_LAUNCH
                if airborne:foot+=Vector((0,.08,.24))*envelope
                _pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,foot,(sign*.2,-1,.1))
        bpy.context.view_layer.update()
        grounded=slot in ('IDLE','PASS_GROUND','LANDING_SPECIAL') or slot=='DUNK_GROUND' and frame<DUNK_LAUNCH
        if grounded:drift=max(drift,*[(rig.pose.bones['foot.'+s].head-rest['foot.'+s]).length for s in ('L','R')])
        if frame in (7,12,15,20):hands[frame]={s:list(rig.pose.bones['hand.'+s].head) for s in ('L','R')}
        poses.append({bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones})
    endpoint=max(abs(poses[0][n][r][c]-poses[-1][n][r][c]) for n in poses[0] for r in range(4) for c in range(4))
    if slot!='LANDING_SPECIAL' and endpoint>1e-6 or drift>.025:raise ValueError('Rodman endpoint/grounded foot contract failed')
    rig.animation_data.action=action;previous={}
    for frame,pose in enumerate(poses):
        bpy.context.scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=pose[bone.name]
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
    if error>2e-5:raise ValueError('Rodman keyed Action differs from solved poses')
    return dict(duration=duration,endpoint_error=endpoint,ground_foot_drift=drift,keyed_matrix_error=error,hands=hands)


def basketball(rig,profile):
    center=rig.data.bones['hand.R'].head_local+Vector((0,-.11,.015))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.115,location=center)
    obj=bpy.context.object;obj.name='Rodman_basketball';bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    tri=obj.modifiers.new('Basketball native triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
    obj.vertex_groups.new(name='hand.R').add(list(range(len(obj.data.vertices))),1.,'REPLACE')
    modifier=obj.modifiers.new('Rodman native rigid basketball','ARMATURE');modifier.object=rig
    # The existing serializer calls its generic combined hand-prop variant
    # "football". Only this API tag is reused; geometry/art/tuning are owned.
    obj['blitz_role']='football';obj['rodman_role']='basketball'
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R')
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    obj['native_hand_grip']=list(runtime_world_matrices(profile)[hand].inverted()@conversion@center)
    image=bpy.data.images.new('Rodman_original_basketball_seams',width=32,height=32,alpha=True,float_buffer=False)
    image.colorspace_settings.name='sRGB';image.alpha_mode='STRAIGHT';pixels=[]
    for y in range(32):
        for x in range(32):
            seam=x%8==0 or y in (15,16)
            color=(.035,.022,.012,1) if seam else (.84+.025*math.sin(x*9+y*7),.27,.035,1)
            pixels.extend(color)
    image.pixels[:]=pixels;image.pack()
    material=bpy.data.materials.new('Rodman_original_basketball');material.use_nodes=True
    tex=material.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest';tex.extension='EXTEND'
    material.node_tree.links.new(tex.outputs['Color'],material.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    obj.data.materials.append(material)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise FileExistsError('Write a fresh candidate')
    profile=load_profile(ROOT/'extra_characters/Rodman/profile.json');rig=bpy.data.objects['HumanoidRig']
    before=snapshot(rig);diagnostic,_=export_action(profile,rig,bpy.data.actions['RODMAN_ARTICULATION_CHECK'])
    if any(bpy.data.actions.get('RODMAN_'+s) for s in ('IDLE',*SLOTS)):raise ValueError('Preserve existing owned Rodman Actions')
    clips={slot:bake(rig,profile,slot) for slot in ('IDLE',*SLOTS)}
    after,_=export_action(profile,rig,bpy.data.actions['RODMAN_ARTICULATION_CHECK'])
    if snapshot(rig)!=before or diagnostic!=after:raise ValueError('Original body/head/native rig or diagnostic changed')
    bpy.context.scene['rodman_original_body_sha256']=json.loads((ROOT/'extra_characters/Rodman/source-manifest.json').read_text())['character_sha256']
    basketball(rig,profile);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.render.fps=60;bpy.context.scene.frame_set(0);bpy.context.scene['rodman_signature_pass']='owned chest pass and rising dunk with native ball release'
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        original_body_head_materials_native_rest_rig_and_diagnostic_preserved=True,clips=clips,source_game_motion_imported=False)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
