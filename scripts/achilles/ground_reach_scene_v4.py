"""Closed-form own-reach pelvis pose correction; V3 upper body is retained."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.achilles import ground_drive_scene_v3 as V3
from scripts.achilles.ground_drive_scene_v3 import (
    action_record,assets,actions,reset,bind,protected43,key,load_profile,
    export_action,plant_foot,leg_length,
)
from scripts.achilles import ground_reach_data_v4 as D


def pose(rig,slot,tick):
    V3.pose(rig,slot,tick);row=D.MOTIONS[slot]
    report=dict(lowering_source_m=0.,reserve_source_m=0.,required_source_m=0.,side_reach={})
    if tick==0 or tick==row['duration']:return report
    unchanged={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    pelvis=rig.pose.bones['pelvis'];pelvis_rotation=pelvis.rotation_euler.copy();pelvis_scale=pelvis.scale.copy()
    lengths={side:leg_length(rig,side) for side in 'LR'};minimum=min(lengths.values())
    targets={}
    for side in 'LR':
        guide=D.swing(slot,tick,side);rest=rig.data.bones['foot.'+side].head_local
        target=rest+Vector((0,minimum*guide['forward'],minimum*guide['lift']));targets[side]=target
        head=rig.pose.bones['thigh.'+side].head;cap=D.REACH_FRACTION*lengths[side]
        horizontal=(head.x-target.x)**2+(head.y-target.y)**2
        D.need(horizontal<cap*cap,'No vertical own-reach solution; preserve mathematical blocker')
        vertical=math.sqrt(cap*cap-horizontal)
        D.need(head.z-target.z>=-vertical,'Lowering cannot resolve a target above the own reach sphere')
        required=max(0.,head.z-target.z-vertical)
        report['side_reach'][side]=dict(length_m=lengths[side],cap_m=cap,target_source=list(target),
            thigh_head_source=list(head),required_vertical_lowering_m=required)
        report['required_source_m']=max(report['required_source_m'],required)
    required=report['required_source_m']
    # A small proportional reserve addresses interpolation/grid variation; it
    # approaches zero with required correction and never expands solver reach.
    reserve=min(D.RESERVE_FRACTION*minimum*D.drive_envelope(slot,tick),required)
    correction=required+reserve
    D.need(correction<=D.MAX_LOWERING_FRACTION*minimum,'Declared visual pelvis lowering bound exceeded')
    report.update(lowering_source_m=correction,reserve_source_m=reserve,
        maximum_declared_lowering_source_m=D.MAX_LOWERING_FRACTION*minimum)
    if correction:
        pelvis.matrix=Matrix.Translation((0,0,-correction))@pelvis.matrix
        pelvis.rotation_euler=pelvis_rotation;pelvis.scale=pelvis_scale
        bpy.context.view_layer.update()
        for side,sign in(('L',1),('R',-1)):
            guide=D.swing(slot,tick,side);plant_foot(rig,side,targets[side],(sign*.2,-1,.1))
            foot=rig.pose.bones['foot.'+side];head=foot.head.copy()
            rotation=Matrix.Rotation(guide['yaw'],4,'Z')@Matrix.Rotation(guide['ankle'],4,'X')
            foot.matrix=Matrix.Translation(head)@rotation@Matrix.Translation(-head)@foot.matrix
            foot.location=(0,0,0);foot.scale=(1,1,1)
        bpy.context.view_layer.update()
    mutable={'pelvis',*(name+'.'+side for side in 'LR' for name in ('thigh','shin','foot'))}
    D.need(all(b.matrix_basis==unchanged[b.name] for b in rig.pose.bones if b.name not in mutable),
           'Reach correction changed an unrelated source local basis')
    D.need(tuple(pelvis.rotation_euler)==tuple(pelvis_rotation) and tuple(pelvis.scale)==tuple(pelvis_scale),
           'Reach correction changed V3 pelvis drive rotation/scale')
    report['V3_nonleg_source_bases_and_pelvis_rotation_scale_exact']=True
    report['head_target_error_m']={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in 'LR'}
    return report


def protected52(profile,rig,manifest,output=None):
    old50=V3.protected50(profile,rig,manifest,output/'v2-protected-animations' if output else None)
    ledger={row['action']:dict(slot=slot,**row) for slot,row in old50.items()}
    active=D.read(D.REFERENCE/'authoring.json')['actions']
    for slot in D.CHANGED:
        row=active[slot];data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=D.MOTIONS[slot]['loop'])
        D.need(data==(D.REFERENCE/'animations'/(slot+'.bin')).read_bytes(),'Protected V3 drive packet changed')
        ledger[row['action']]=dict(slot=slot,action=row['action'],sha256=row['sha256'],report=report)
    D.need(len(ledger)==52,'Exact52 unique old source Action packets required')
    full={}
    for slot,row in old50.items():
        choice=active[slot] if slot in D.CHANGED else row
        reference=D.REFERENCE/'animations'/(slot+'.bin')
        D.need(D.sha(reference)==choice['sha256'],'Actual complete V3 packet50 differs')
        if output:(output/'v3-protected-animations'/(slot+'.bin')).write_bytes(reference.read_bytes())
        full[slot]=choice
    return ledger,full
