"""Fresh, uninstalled curled-hill revision; the original v2 reproducer stays valid.

This explicitly selects a lower walking shoulder and a deeper tapered mound.
The actor, rig, 60-tick entry contract and canonical package remain unchanged.
Blender modes must be scheduled by the coordinator through the existing lease.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base

REVISION='lower-shoulder-solid-mound-v3'
_original_vertices=base.hill_vertices


def body_arc(frame):
    # The curl remains visible behind Jack. He starts before its steepest rise,
    # rather than asking a planted boot to bridge the near-vertical crest.
    return sum(base.LENGTHS[:4])*(1-base.smooth(frame/base.ARRIVAL))


def hill_vertices(frame):
    retraction=1-base.smooth((frame-48)/6);out=[]
    for i,(y,z) in enumerate(base.curve(frame)):
        ratio=i/(len(base.CONTROL)-1)
        width=.84*(1-ratio)**1.15+.08*ratio
        # A full, tapered underside makes a compact hill section instead of a
        # wafer. This is original support geometry, not a claimed film mesh.
        thickness=.40*(1-ratio)**1.6+.025*ratio
        out.extend((x*retraction,y*retraction,h*retraction) for x,h in
                   ((-width/2,z),(width/2,z),(width/2,z-thickness),(-width/2,z-thickness)))
    return out


def surface(frame,y):
    """Actual top polygon height on the monotonic walking shoulder, no tangent proxy."""
    points=base.curve(frame)
    if y<=0:return 0.
    for a,b in zip(points[:6],points[1:7]):
        if a[0]-1e-8<=y<=b[0]+1e-8:
            if b[0]-a[0]<1e-8:raise ValueError('Vertical section entered walking lane')
            return a[1]+(b[1]-a[1])*(y-a[0])/(b[0]-a[0])
    # Extension is only legal on the fully unfurled, flat endpoint.
    if frame>=30:return 0.
    raise ValueError(f'Actual boot leaves walking shoulder: tick {frame}, y={y}')


def exact_leg(rig,side,target):
    """Two true rest lengths, original bone translations/scales, no .985 cap."""
    import bpy
    from mathutils import Matrix,Vector
    upper,lower,end=[rig.pose.bones[n+'.'+side] for n in ('thigh','shin','foot')]
    bpy.context.view_layer.update();start=upper.head.copy();target=Vector(target)
    l0=(lower.bone.head_local-upper.bone.head_local).length
    l1=(end.bone.head_local-lower.bone.head_local).length
    delta=target-start;distance=delta.length
    if not abs(l0-l1)+1e-6<distance<l0+l1-1e-6:
        raise ValueError(f'Unreachable coordinated leg {side}: {distance} vs {l0},{l1}')
    direction=delta.normalized();along=(l0*l0-l1*l1+distance*distance)/(2*distance)
    pole=Vector((0,-1,.04));bend=pole-direction*pole.dot(direction)
    if bend.length<1e-5:raise ValueError('Undefined knee pole')
    knee=start+direction*along+bend.normalized()*math.sqrt(max(0,l0*l0-along*along))
    for bone,child,tip in ((upper,lower,knee),(lower,end,target)):
        bpy.context.view_layer.update()
        current=bone.matrix.to_quaternion();reference=child.head-bone.head
        rotation=reference.normalized().rotation_difference((tip-bone.head).normalized())@current
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1))
        bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update()


def support_feet(rig,body,frame,clouds,y,z):
    import bpy
    from mathutils import Matrix,Vector
    feet={};targets={};rotations={};lifts={};original={}
    weight=1-base.smooth((frame-48)/6)
    for side in 'LR':
        foot=rig.pose.bones['foot.'+side];original[side]=foot.matrix.copy()
        oldhead=foot.head.copy();world=[foot.matrix@v for v in clouds[side]]
        lift=max(0,min(v.z for v in world)-z);lifts[side]=lift
        fy,fz,angle=base.at_arc(frame,body_arc(frame)+oldhead.y-y)
        orientation=Matrix.Rotation(angle,4,'X').to_quaternion()@body.foot_rot[side]
        rotated=[orientation@v for v in clouds[side]]
        # Solve against every real boot vertex and all intersected top faces.
        height=max(surface(frame,fy+v.y)-v.z for v in rotated)+lift+.0003
        targets[side]=Vector((oldhead.x,fy,height)).lerp(oldhead,1-weight)
        rotations[side]=orientation.slerp(foot.matrix.to_quaternion(),1-weight)
    pelvis=rig.pose.bones['pelvis'];original_root=pelvis.matrix.copy();correction=Vector((0,0,0))
    if weight:
        # Project one shared body translation into both leg reach balls. This
        # coordinates the authored pelvis and ground, instead of stretching a
        # bone or hiding the solver residual. Preserve exact lengths and IDs.
        hips={s:rig.pose.bones['thigh.'+s].head.copy() for s in 'LR'}
        limits={}
        for side in 'LR':
            upper,lower,end=[rig.pose.bones[n+'.'+side] for n in ('thigh','shin','foot')]
            limits[side]=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length-.002
        for iteration in range(48):
            worst=0.
            for side in 'LR':
                delta=targets[side]-(hips[side]+correction);excess=delta.length-limits[side]
                if excess>0:correction+=delta.normalized()*excess;worst=max(worst,excess)
            if worst<1e-7:break
        if correction.length>.12:raise ValueError(f'Excessive new body correction at {frame}: {correction.length}')
        pelvis.matrix=Matrix.Translation(correction)@original_root;bpy.context.view_layer.update()
        for side in 'LR':
            exact_leg(rig,side,targets[side]);foot=rig.pose.bones['foot.'+side]
            foot.matrix=Matrix.LocRotScale(foot.head,rotations[side],(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
            bpy.context.view_layer.update()
    for side in 'LR':
        foot=rig.pose.bones['foot.'+side];actual=[foot.matrix@v for v in clouds[side]]
        minimum=min(v.z-surface(frame,v.y) for v in actual)
        error=(foot.head-targets[side]).length
        if frame<48 and (error>.0001 or minimum<-.0001):
            raise ValueError(f'Refined real boot contact failed {frame}/{side}: residual={error}, penetration={minimum}')
        feet[side]=dict(head=tuple(foot.head),sole_z=min(v.z for v in actual),surface_z=surface(frame,foot.head.y),
            source_swing_lift=lifts[side],actual_top_surface_minimum=minimum,target_error=error,
            coordinated_body_translation=tuple(correction),correction_weight=weight,
            contact_guard_applies=frame<48)
    return feet


def configure():
    base.body_arc=body_arc;base.hill_vertices=hill_vertices;base.PROP_CLEAR_MODE=0xD9FDF9FF


def prepare(a):
    configure();base.prepare(a)
    path=a.output_dir.resolve()/'study.json';manifest=json.loads(path.read_text())
    manifest.update(refinement_revision=REVISION,baseline_study='v2/572bc96e',
        walking_shoulder_start_segment=4,original_prop_deeper_tapered_underside=True,
        contact_method='actual boot vertices vs piecewise top faces; shared body reach projection; exact two-link IK',
        source_only_uninstalled=True)
    path.write_text(json.dumps(manifest,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('prepare','author','audit','render','render-packed','assemble'))
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--contacts-only',action='store_true');parser.add_argument('--step',type=int,default=3)
    parser.add_argument('--review-name',default='review')
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if a.mode in ('author','audit','render','render-packed') and os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    configure();a.contact_frames=(0,1,6,15,30,46,54,60)
    if a.mode=='prepare':prepare(a)
    else:
        manifest=json.loads((a.output_dir/'study.json').read_text())
        if manifest.get('refinement_revision')!=REVISION:raise ValueError('Use fresh refined study, preserve historical v2')
        if a.mode=='author':base.author(a,support_solver=support_feet)
        elif a.mode=='audit':
            from scripts.skellington.entry_native_pose import audit
            audit(a.output_dir.resolve())
        elif a.mode=='render-packed':
            from scripts.skellington.entry_prop_pose import PackedActorAndHill
            base.render(a,packed_prepare=PackedActorAndHill)
        else:getattr(base,a.mode)(a)


if __name__=='__main__':main()
