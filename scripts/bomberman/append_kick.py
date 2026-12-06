"""Add the intentional kick Action without rewriting the existing source set."""
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.bomberman.author import motion,A,AI

path=ROOT/'extra_characters/Bomberman/bomberman.blend'
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
rig=bpy.data.objects['fighter']
if 'BOMBERMAN_KICK_GROUND'in bpy.data.actions:raise ValueError('Preserve the existing kick source')
act=bpy.data.actions.new('BOMBERMAN_KICK_GROUND');act.use_fake_user=True
act['bomberman_native_slot']='KICK_GROUND';act['bomberman_loop']=False;act['bomberman_ticks']=26
act['n64_flags']='00000001';act['n64_loop']=False;rig.animation_data.action=act
for t in range(27):
    rotations,root=motion('KICK_GROUND',t,26)
    for bone in rig.pose.bones:
        bone.rotation_mode='QUATERNION';bone.matrix_basis=Matrix.Identity(4)
        if not bone.name.startswith('joint_'):continue
        index=int(bone.name[-2:]);B=bone.bone.matrix_local.to_3x3().normalized()
        if index in rotations:
            rx,ry,rz=rotations[index];D=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X')
            bone.rotation_quaternion=(B.inverted()@A.to_3x3()@D@AI.to_3x3()@B).to_quaternion()
        if index==0:bone.location=B.inverted()@A.to_3x3()@Vector(root)
        for prop in ('location','rotation_quaternion','scale'):bone.keyframe_insert(prop,frame=t,group=bone.name)
rig.animation_data.action=bpy.data.actions['BOMBERMAN_IDLE'];bpy.context.scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(path))
