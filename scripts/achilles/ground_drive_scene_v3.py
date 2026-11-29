"""Two new source takes; V2 foot targets and unrelated Actions remain owned."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.achilles.ground_study_scene_v3 import (
    action_record,assets,actions,reset,bind,protected43,key,load_profile,
    export_action,plant_foot,leg_length,
)
from scripts.achilles import ground_study_scene_v3 as V2
from scripts.achilles import ground_drive_data_v3 as D


def pose(rig,slot,tick):
    D.need(slot in D.CHANGED,'Only the two new drive takes may be authored')
    V2.pose(rig,slot,tick)
    row=D.MOTIONS[slot]
    if tick==0 or tick==row['duration']:return
    phase=tick/row['duration'];env=D.envelope(slot,tick)
    drive=D.drive_envelope(slot,tick);wave=math.sin(math.tau*phase);choice=D.DRIVE[slot]
    # Replace the previous small pelvis pitch, retaining its translation and yaw.
    # Rotate around the same pelvis head, not TopN/TransN or the gameplay root.
    pelvis=rig.pose.bones['pelvis'];head=pelvis.head.copy()
    translation=pelvis.location.copy();scale=pelvis.scale.copy()
    delta=choice['pelvis_pitch']*drive-.035*env
    pelvis.matrix=Matrix.Translation(head)@Matrix.Rotation(delta,4,'X')@Matrix.Translation(-head)@pelvis.matrix
    pelvis.location=translation;pelvis.scale=scale
    bpy.context.view_layer.update()
    # Re-solve the own legs against EXACTLY V2's independent target trajectories.
    # Support/swing/ankle policies and stride amplitude are not enlarged.
    length=min(leg_length(rig,side) for side in 'LR')
    for side,sign in(('L',1),('R',-1)):
        guide=D.swing(slot,tick,side);rest=rig.data.bones['foot.'+side].head_local
        target=rest+Vector((0,length*guide['forward'],length*guide['lift']))
        plant_foot(rig,side,target,(sign*.2,-1,.1))
        foot=rig.pose.bones['foot.'+side];head=foot.head.copy()
        rotation=Matrix.Rotation(guide['yaw'],4,'Z')@Matrix.Rotation(guide['ankle'],4,'X')
        foot.matrix=Matrix.Translation(head)@rotation@Matrix.Translation(-head)@foot.matrix
        foot.location=(0,0,0);foot.scale=(1,1,1)
    spine=rig.pose.bones['spine'];neck=rig.pose.bones['neck']
    spine.rotation_mode=neck.rotation_mode='XYZ'
    spine.rotation_euler=(choice['spine_pitch']*drive,0,-.035*wave*drive)
    neck.rotation_euler=(choice['neck_pitch']*drive,0,.015*wave*drive)
    for side,sign in(('L',1),('R',-1)):
        upper=rig.pose.bones['upper_arm.'+side];upper.rotation_mode='XYZ'
        amplitude=row['arm']*(.72 if side=='L'else 1.)
        upper.rotation_euler=(sign*amplitude*wave*drive,0,sign*.018*drive)
    bpy.context.view_layer.update()


def protected50(profile,rig,manifest,output=None):
    """Reexport ALL 50 old V2 takes, distinct from the new active seven set."""
    old=D.read(D.REFERENCE/'authoring.json');rows=dict(manifest['animations']);rows.update(old['actions'])
    D.need(len(rows)==50,'Exact old V2 resource50 ledger')
    result={}
    for slot,row in rows.items():
        loop=(row['report']['loop'] if slot in manifest['animations'] else D.MOTIONS[slot]['loop'])
        data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=loop)
        reference=D.REFERENCE/'animations'/(slot+'.bin')
        D.need(data==reference.read_bytes(),'Original V2 Action packet changed: '+slot)
        if output is not None:(output/(slot+'.bin')).write_bytes(data)
        result[slot]=dict(action=row['action'],sha256=D.sha(reference),report=report)
    return result
