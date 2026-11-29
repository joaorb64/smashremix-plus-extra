"""Own measured Zangief legs/body posing and exact protected23 serializer."""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.zangief import ground_motion_data_v1 as D
from scripts.zangief import inspect_tilt_source as I
from scripts.zangief.crouch_pose import apply,guide_from_idle,solve_leg
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model


def actions():return{a.name:I.digest(I.action_record(a))for a in bpy.data.actions}


def protected23(rig,profile,proof,*,model=True,output=None):
    reports={}
    for slot,row in proof['animations'].items():
        binary,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        D.need(binary==(D.EXPORT/'animations'/(slot+'.bin')).read_bytes()and report['sha256']==row['sha256'],
            'Exact actual protected23 export recipe changed: '+slot)
        reports[slot]=dict(action=row['action'],loop=row['loop'],sha256=row['sha256'])
        if output is not None:
            path=output/'animations'/(slot+'.bin');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(binary)
    if model:
        for name in('main','character'):
            D.need(D.sha(D.DONOR/(name+'.bin'))==profile['donor'][name]['sha256'],'Actual original Z donor input changed')
        main,body,report=export_model(profile,rig,(D.DONOR/'main.bin').read_bytes(),(D.DONOR/'character.bin').read_bytes())
        D.need(main==(D.EXPORT/'main.bin').read_bytes()and body==(D.EXPORT/'character.bin').read_bytes(),
            'Exact acquired4093 model/Main reexport changed')
        if output is not None:
            (output/'main.bin').write_bytes(main);(output/'character.bin').write_bytes(body)
    return reports


def guide(rig,idle):
    g=guide_from_idle(rig,idle)
    for side in 'LR':
        g[side]['goal_pole']=g[side]['pole'].copy()
        g[side]['leg_length_m']=g[side]['upper_length_m']+g[side]['lower_length_m']
    return g


def pose(rig,idle,guides,slot,tick):
    r=D.MOTIONS[slot];apply(rig,idle)
    if tick in(0,r['duration']):return dict(exact_Idle=True,legs=[],pelvis_pose_offset_m=[0.,0.,0.])
    phase=tick/r['duration'];wave=math.sin(math.tau*phase);env=D.envelope(slot,tick)
    length=min(g['leg_length_m']for g in guides.values())
    dip=wave*wave if r['loop']else env
    offset=Vector((.006*length*wave*env,(.012*length*env if slot=='GROUND_BRAKE'else 0.),-r['drop']*length*dip))
    pelvis=rig.pose.bones['pelvis'];head=pelvis.head.copy()
    rotation=Matrix.Rotation(.012*wave*env,4,'Y')
    if slot=='GROUND_TURN':rotation=Matrix.Rotation(.10*env,4,'Z')@rotation
    pelvis.matrix=Matrix.Translation(offset)@Matrix.Translation(head)@rotation@Matrix.Translation(-head)@pelvis.matrix
    bpy.context.view_layer.update();details=[]
    for side in 'LR':
        target=D.step(slot,tick,side);g=dict(guides[side])
        g['foot_target']=g['foot_target']+Vector((0,length*target['forward'],length*target['lift']))
        g['foot_q']=Quaternion(Vector((0,0,1)),target['yaw'])@g['foot_q']
        detail=solve_leg(rig,side,g,0.)
        details.append(dict(**detail,target_source_m=list(g['foot_target']),**target))
    rig.pose.bones['spine'].rotation_euler.x+=r['lean']*env
    rig.pose.bones['spine'].rotation_euler.y+=.018*wave*env
    rig.pose.bones['head'].rotation_euler.x-=.35*r['lean']*env
    for side,sign in(('L',1),('R',-1)):
        rig.pose.bones['upper_arm.'+side].rotation_euler.x+=sign*r['arm']*wave*env
        rig.pose.bones['forearm.'+side].rotation_euler.x+=sign*.045*env
    bpy.context.view_layer.update()
    for bone in rig.pose.bones:
        if bone.name not in D.CHANGED:
            D.need(max(abs(bone.matrix_basis[i][j]-idle[bone.name][i][j])for i in range(4)for j in range(4))<=2e-5,
                'Ground acting changed an undeclared root/compatibility/hand basis: '+bone.name)
    return dict(exact_Idle=False,legs=details,pelvis_pose_offset_m=list(offset),measured_leg_length_m=length,
        body_pelvis_descriptor=1,body_pelvis_game_joint=5,native_TransN_game1_not_used=True)


def key(rig,action,poses,profile):
    rig.animation_data.action=action;previous={};first={}
    for tick,values in enumerate(poses):
        bpy.context.scene.frame_set(tick)
        for b in rig.pose.bones:b.matrix_basis=values[b.name]
        for j in profile['joints']:
            if j['index']in profile['authoring']['immutable_joints']:continue
            b=rig.pose.bones[j['name']];b.rotation_mode='XYZ'
            closed=tick==len(poses)-1 and all(values[b.name][r][c]==poses[0][b.name][r][c]for r in range(4)for c in range(4))
            b.rotation_euler=first[b.name]if closed else b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ')
            if tick==0:first[b.name]=b.rotation_euler.copy()
            previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
            if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
    for curve in I.curves(action):
        for k in curve.keyframe_points:k.interpolation='LINEAR'
    action.update_tag();maximum=0.
    for tick,expected in enumerate(poses):
        actual=I.sample(rig,action,tick)
        error=max(abs(actual[n][r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4))
        maximum=max(maximum,error);D.need(error<=2e-5,'Actual keyed locomotion differs from solved source')
    return maximum
