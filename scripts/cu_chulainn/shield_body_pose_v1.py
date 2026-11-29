"""Cu-owned measured fixed-foot two-link solve and body transfer; no fallback rig."""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.cu_chulainn.shield_body_data_v1 import need


def guide(rig):
    result={}
    for side in 'LR':
        a,b,c=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'))
        direction=(c.head-a.head).normalized();bend=b.head-a.head-direction*(b.head-a.head).dot(direction)
        need(bend.length>1e-7,'Measure actual own Idle knee plane; no guessed pole fallback')
        l0=(b.bone.head_local-a.bone.head_local).length;l1=(c.bone.head_local-b.bone.head_local).length
        result[side]=dict(target=c.head.copy(),orientation=c.matrix.to_quaternion(),bend=bend.normalized(),length=l0+l1)
    return result


def plant(rig,side,g,idle,rotation):
    upper,lower,end=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'))
    start=upper.head.copy();length0=(lower.bone.head_local-upper.bone.head_local).length
    length1=(end.bone.head_local-lower.bone.head_local).length
    delta=g['target']-start;direction=delta.normalized();distance=min((length0+length1)*.9998,max(abs(length0-length1)+.0002,delta.length))
    along=(length0**2-length1**2+distance**2)/(2*distance);height=math.sqrt(max(0.,length0**2-along**2))
    hint=rotation@g['bend'];bend=hint-direction*hint.dot(direction)
    need(bend.length>1e-7,'Actual transported own knee plane became singular')
    knee=start+direction*along+bend.normalized()*height;target=start+direction*distance
    for bone,tip,reference in((upper,knee,lower.bone.head_local-upper.bone.head_local),
                              (lower,target,end.bone.head_local-lower.bone.head_local)):
        bpy.context.view_layer.update();rest=bone.bone.matrix_local.to_quaternion()
        q=reference.normalized().rotation_difference((tip-bone.head).normalized())@rest
        bone.matrix=Matrix.LocRotScale(bone.head,q,(1,1,1));bone.location=idle[bone.name].to_translation();bone.scale=(1,1,1)
    bpy.context.view_layer.update();end.matrix=Matrix.LocRotScale(end.head,g['orientation'],(1,1,1))
    end.location=idle[end.name].to_translation();end.scale=(1,1,1);bpy.context.view_layer.update()


def smooth(t):return t*t*t*(t*(t*6-15)+10)


def body_values(row,tick):
    for a,b in zip(row['body_knots'],row['body_knots'][1:]):
        if tick<=b[0]:
            u=smooth((tick-a[0])/(b[0]-a[0]));return[x+(y-x)*u for x,y in zip(a[1:],b[1:])]
    return[0.,0.,0.,0.,0.]


def pose(rig,row,tick,idle,feet,arm_angles):
    yaw,lift,bend=arm_angles
    if tick in(0,row['duration']):return dict(endpoint_Idle0=True)
    py,sy,pitch,dip,right=body_values(row,tick);length=min(feet[s]['length']for s in'LR')
    pelvis=rig.pose.bones['pelvis'];head=pelvis.head.copy();rotation=Matrix.Rotation(py,4,'Z')@Matrix.Rotation(.25*pitch,4,'X')
    # Only source vertical body posing: no horizontal carrier or gameplay root motion.
    pelvis.matrix=Matrix.Translation(Vector((0,0,-dip*length)))@Matrix.Translation(head)@rotation@Matrix.Translation(-head)@pelvis.matrix
    bpy.context.view_layer.update()
    for name,angles in(('spine',(pitch,0,sy)),('neck',(-.35*pitch,0,-.40*sy))):
        bone=rig.pose.bones[name]
        bone.matrix_basis=idle[name]@Matrix.Rotation(angles[2],4,'Z')@Matrix.Rotation(angles[0],4,'X')
    bpy.context.view_layer.update()
    for side in'LR':plant(rig,side,feet[side],idle,rotation.to_3x3())
    upper=rig.pose.bones['upper_arm.L'];base=upper.matrix.to_quaternion()
    upper.matrix=Matrix.LocRotScale(upper.head,Quaternion(Vector((0,0,1)),yaw)@Quaternion(Vector((1,0,0)),lift)@base,(1,1,1))
    upper.location=idle[upper.name].to_translation();bpy.context.view_layer.update()
    fore=rig.pose.bones['forearm.L'];fore.matrix_basis=idle[fore.name]@Matrix.Rotation(bend,4,'X')
    upper=rig.pose.bones['upper_arm.R'];upper.matrix_basis=idle[upper.name]@Matrix.Rotation(right,4,'Z')@Matrix.Rotation(-.35*pitch,4,'X')
    fore=rig.pose.bones['forearm.R'];fore.matrix_basis=idle[fore.name]@Matrix.Rotation(.30*abs(right),4,'X')
    bpy.context.view_layer.update()
    return dict(pelvis_world_yaw=py,spine_local_yaw=sy,spine_local_pitch=pitch,visual_body_drop_m=dip*length,
                right_arm_counter_yaw=right,actual_foot_head_error_m={s:(rig.pose.bones['foot.'+s].head-feet[s]['target']).length for s in'LR'},
                only_vertical_pelvis_translation=True,both_original_Idle_foot_frames_targeted=True)
