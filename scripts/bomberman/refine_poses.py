"""Refine existing own Actions; preserve the selected mesh, rig and materials."""
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.bomberman.author import CLIPS,motion,A,AI

path=ROOT/'extra_characters/Bomberman/bomberman.blend'
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
rig=bpy.data.objects['fighter']
for name,(end,loop)in CLIPS.items():
    old=bpy.data.actions['BOMBERMAN_'+name];bpy.data.actions.remove(old)
    act=bpy.data.actions.new('BOMBERMAN_'+name);act.use_fake_user=True
    act['bomberman_native_slot']=name;act['bomberman_loop']=loop;act['bomberman_ticks']=end
    act['n64_flags']='00000001';act['n64_loop']=loop;rig.animation_data.action=act
    for t in range(end+1):
        rotations,root=motion(name,t,end)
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
