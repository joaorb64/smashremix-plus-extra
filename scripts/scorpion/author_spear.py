"""Add editable spear cast/retract Actions to a new candidate, preserving source."""
import argparse
import math
import json
from pathlib import Path
import sys
import bpy
from mathutils import Euler,Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.rig import RIG_NAME


def action(rig,name,air):
    if bpy.data.actions.get(name):raise ValueError('Preserve existing authored spear Action')
    result=bpy.data.actions.new(name);result.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=result
    # Original full-body cast: wind back, sharp right-arm extension, left-arm
    # guard, anchored pull and recovery. These are actual bone keys at60Hz.
    poses=[(0,0,0,(-40,0,-10),(-35,0,0),(-35,0,35)),
           (7,-.06,22,(-30,-25,-45),(-85,0,0),(-55,0,35)),
           (12,-.055,-12,(-92,0,8),(8,0,0),(-55,0,35)),
           (20,-.045,-10,(-88,0,7),(5,0,0),(-60,0,35)),
           (28,-.06,-8,(-86,0,8),(7,0,0),(-62,0,35)),
           (36,-.09,18,(-65,-15,-8),(-100,0,0),(-72,0,15)),
           (44,-.07,12,(-50,-12,-12),(-105,0,0),(-60,0,28)),
           (56,0,0,(-40,0,-10),(-35,0,0),(-35,0,35))]
    for frame,height,turn,upper,fore,left in poses:
        rotations={'spine':(6,0,turn),'head':(0,0,-turn*.5),'upper_arm.R':upper,'forearm.R':fore,
            'upper_arm.L':left,'forearm.L':(-65,0,-10),'hand.R':(0,0,-10)}
        if air:rotations.update({'thigh.L':(-30,0,0),'shin.L':(50,0,0),'foot.L':(-15,0,0),
            'thigh.R':(18,0,0),'shin.R':(35,0,0),'foot.R':(-10,0,0)})
        else:rotations.update({'thigh.L':(-16,0,0),'shin.L':(25,0,0),'foot.L':(-10,0,0),
            'thigh.R':(8,0,0),'shin.R':(17,0,0),'foot.R':(-12,0,0)})
        for bone in rig.pose.bones:
            bone.rotation_mode='XYZ'
            rest=bone.bone.matrix_local.to_quaternion()
            world=Euler(tuple(math.radians(v) for v in rotations.get(bone.name,(0,0,0))),'XYZ').to_quaternion()
            bone.rotation_euler=(rest.inverted()@world@rest).to_euler('XYZ')
            bone.location=rest.inverted()@Vector((0,0,height)) if bone.name=='pelvis' else (0,0,0)
            if bone.bone.use_deform:bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if bone.name=='pelvis':bone.keyframe_insert('location',frame=frame,group=bone.name)
    for marker,frame in (('SPEAR_RELEASE',12),('SPEAR_RETRACT',28),('RECOVER_END',56)):
        result.pose_markers.new(marker).frame=frame
    for layer in result.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
    return result


def projectile_source():
    if bpy.data.scenes.get('ScorpionProjectileSource'):raise ValueError('Preserve existing projectile source')
    scene=bpy.data.scenes.new('ScorpionProjectileSource')
    geometry={'head':([(-70,-8,0),(-35,0,35),(-35,0,-35),(30,0,23),(140,0,0),(30,0,-23)],
        [(0,1,3),(0,3,4),(0,4,5),(0,5,2),(0,3,1),(0,4,3),(0,5,4),(0,2,5)],(.72,.77,.82,1)),
        'rope':([(0,-6,0),(-100,-6,0),(-100,6,0),(0,6,0)],[(0,1,2),(0,2,3)],(.44,.25,.095,1))}
    # Projectiles use world X forward/Y up, unlike a fighter's model-facing
    # axis. Use this profile's actual333.33units/metre inverse, not an assumed
    # world orientation or scale, and reverse it exactly during serialization.
    profile=json.loads((ROOT/'extra_characters/Scorpion/profile.json').read_text())
    inverse=Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    for name,(vertices,faces,color) in geometry.items():
        mesh=bpy.data.meshes.new('Scorpion_'+name+'_source')
        mesh.from_pydata([tuple(inverse@Vector(vertex)) for vertex in vertices],[],faces)
        obj=bpy.data.objects.new('ScorpionSpearHeadSource' if name=='head' else 'ScorpionRopeSource',mesh)
        scene.collection.objects.link(obj);mat=bpy.data.materials.new('Scorpion_projectile_'+name)
        mat.diffuse_color=color;mesh.materials.append(mat)
        obj['scorpion_projectile_role']=name
    scene['source_note']='Editable source of real generated projectile geometry; not a staged collision animation'


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.output.exists():raise FileExistsError('Write a new candidate; preserve authored source')
    bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()),load_ui=False)
    rig=bpy.data.objects[RIG_NAME]
    action(rig,'SCORPION_SPEAR_CAST',False);action(rig,'SCORPION_SPEAR_AIR',True);projectile_source()
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene=bpy.context.scene;scene.frame_start=0;scene.frame_end=56;scene.frame_set(0);scene.render.fps=60
    scene['scorpion_pending_signature']='First spear implementation compiled; runtime manual gates pending'
    a.output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()))


if __name__=='__main__':main()
