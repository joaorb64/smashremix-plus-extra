"""Scorpion-owned analytic posing on the unchanged native 26-joint rig."""
import math
from mathutils import Matrix,Vector


def copy_pose(rig):return {b.name:b.matrix_basis.copy() for b in rig.pose.bones}


def apply_pose(rig,pose):
    import bpy
    for name,matrix in pose.items():rig.pose.bones[name].matrix_basis=matrix
    bpy.context.view_layer.update()


def blend(a,b,t):
    result={}
    for name in a:
        x,q,s=a[name].decompose();y,r,v=b[name].decompose()
        result[name]=Matrix.LocRotScale(x.lerp(y,t),q.slerp(r,t),s.lerp(v,t))
    return result


def solve_chain(rig,upper_name,lower_name,end_name,target,pole,reach=.985):
    import bpy
    upper,lower,end=[rig.pose.bones[n] for n in (upper_name,lower_name,end_name)];bpy.context.view_layer.update()
    start=upper.head.copy();a=(lower.bone.head_local-upper.bone.head_local).length;b=(end.bone.head_local-lower.bone.head_local).length
    delta=Vector(target)-start
    if delta.length<1e-8:delta=Vector((0,0,-1))
    maximum=(a+b)*reach if reach<1 else a+b-1e-7
    distance=min(maximum,max(abs(a-b)+.002,delta.length));direction=delta.normalized()
    along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0,a*a-along*along))
    bend=Vector(pole)-direction*Vector(pole).dot(direction)
    if bend.length<1e-6:bend=direction.cross(Vector((1,0,0)))
    elbow=start+direction*along+bend.normalized()*height;target=start+direction*distance
    for bone,tip in ((upper,elbow),(lower,target)):
        bpy.context.view_layer.update();rest=bone.bone.matrix_local.to_quaternion()
        orientation=(rest@Vector((0,1,0))).rotation_difference((tip-bone.head).normalized())@rest
        bone.matrix=Matrix.LocRotScale(bone.head,orientation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update()


class Posing:
    def __init__(self,rig,idle):
        self.rig=rig;self.idle=idle;apply_pose(rig,idle)
        self.feet={s:rig.pose.bones['foot.'+s].head.copy() for s in 'LR'}
        self.hand_rot={s:rig.pose.bones['hand.'+s].matrix.to_quaternion() for s in 'LR'}
        self.foot_rot={s:rig.pose.bones['foot.'+s].matrix.to_quaternion() for s in 'LR'}

    def arm(self,side,target,book_yaw=0.):
        import bpy
        sign=1 if side=='L' else -1
        solve_chain(self.rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.05,-.4))
        hand=self.rig.pose.bones['hand.'+side];orientation=Matrix.Rotation(book_yaw,4,'Z').to_quaternion()@self.hand_rot[side]
        hand.matrix=Matrix.LocRotScale(hand.head,orientation,(1,1,1));hand.location=(0,0,0);hand.scale=(1,1,1);bpy.context.view_layer.update()

    def pose(self,*,crouch=0.,lean=0.,head=0.,left=None,right=None,air=0.,yaw=0.,book_yaw=0.):
        import bpy
        apply_pose(self.rig,self.idle);pelvis=self.rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix
        self.rig.pose.bones['spine'].rotation_euler.x+=lean;self.rig.pose.bones['spine'].rotation_euler.y+=yaw
        self.rig.pose.bones['head'].rotation_euler.x+=head;bpy.context.view_layer.update()
        for side in 'LR':
            target=self.feet[side]+Vector((0,.04 if air else 0,air))
            solve_chain(self.rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(0,-1,.04),reach=1.)
            foot=self.rig.pose.bones['foot.'+side];foot.matrix=Matrix.LocRotScale(foot.head,self.foot_rot[side],(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
        if left is not None:self.arm('L',left,book_yaw)
        if right is not None:self.arm('R',right)
        bpy.context.view_layer.update();return copy_pose(self.rig)

    def plant_feet(self):
        """Original source foot transforms, without changing pelvis or links."""
        import bpy
        for side in 'LR':
            solve_chain(self.rig,'thigh.'+side,'shin.'+side,'foot.'+side,self.feet[side],(0,-1,.04),reach=1.)
            foot=self.rig.pose.bones['foot.'+side]
            foot.matrix=Matrix.LocRotScale(foot.head,self.foot_rot[side],(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
        bpy.context.view_layer.update()
