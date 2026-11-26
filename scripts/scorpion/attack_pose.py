"""A-group IK uses actual rest endpoint vectors, including native helpers.

The source shin's longitudinal Y is not exactly the shin->ankle vector:
the fixed native helper contributes 0.0112838 radians / 2.15145 native units
of transverse displacement. Aim the actual unchanged link, not nominal +Y.
The existing accepted special-author helper remains untouched.
"""
import math
import bpy
from mathutils import Matrix,Vector


def solve_chain(rig,upper_name,lower_name,end_name,target,pole):
    upper,lower,end=[rig.pose.bones[n] for n in (upper_name,lower_name,end_name)];bpy.context.view_layer.update()
    rest_vectors=[lower.bone.head_local-upper.bone.head_local,end.bone.head_local-lower.bone.head_local]
    a,b=[v.length for v in rest_vectors];start=upper.head.copy();delta=Vector(target)-start
    if delta.length<1e-8:raise ValueError('Degenerate A-group limb target')
    distance=min(a+b-1e-7,max(abs(a-b)+1e-7,delta.length));direction=delta.normalized()
    along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0,a*a-along*along))
    bend=Vector(pole)-direction*Vector(pole).dot(direction)
    if bend.length<1e-6:bend=direction.cross(Vector((1,0,0)))
    elbow=start+direction*along+bend.normalized()*height;actual_target=start+direction*distance
    for bone,tip,reference in zip((upper,lower),(elbow,actual_target),rest_vectors):
        bpy.context.view_layer.update();rest=bone.bone.matrix_local.to_quaternion()
        rotation=reference.normalized().rotation_difference((tip-bone.head).normalized())@rest
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update()
    if (end.head-actual_target).length>5e-5:raise ValueError('Actual A-group rest-vector IK differs from solved endpoint')


def arm(posing,side,target):
    rig=posing.rig;solve_chain(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(1 if side=='L' else -1,.05,-.4))
    hand=rig.pose.bones['hand.'+side];hand.matrix=Matrix.LocRotScale(hand.head,posing.hand_rot[side],(1,1,1));hand.location=(0,0,0);hand.scale=(1,1,1)
    bpy.context.view_layer.update()
