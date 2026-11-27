"""v5 direct-user direction study: TWO FORWARD steps, curl DOWN and INWARD.

Preserves all previous candidates and canonical files. Original hill geometry,
not a film asset. The character uses the actual source and native rig. No install.
"""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base
from scripts.skellington.refine_entrance import exact_leg

REVISION='forward-roll-down-inward-v5'


def yaw(frame):return math.pi/3*(1-base.smooth((frame-42)/12))


def shape(frame):
    travel=base.smooth(frame/46);intake=1-base.smooth((frame-46)/8)
    length=(.90-.52*travel)*intake
    height=.60*(1-travel)*intake-.18*(1-intake)
    radius=(.24-.10*travel)*intake
    clockwise_turn=4.8+2.4*travel
    return length,height,radius,clockwise_turn,intake


def curve(frame):
    length,height,radius,turn,intake=shape(frame)
    points=[(length*i/6,height*i/6) for i in range(7)]
    tangent=math.atan2(max(0,height),max(length,1e-8))
    center=(length+radius*math.sin(tangent),height-radius*math.cos(tangent))
    for i in range(1,11):
        t=i/10;angle=tangent-turn*t;r=radius*(1-.55*t)
        points.append((center[0]-r*math.sin(angle),center[1]+r*math.cos(angle)))
    return points


def body_y(frame):return .65*(1-base.smooth(frame/46))


def surface(frame,y):
    length,height,_,_,_=shape(frame)
    # The existing stage plane receives Jack as the visual hill sinks under it.
    # This is a source study of support, not a new platform/collision surface.
    if y<=0 or height<=0:return 0.
    if y>length+.003:raise ValueError(f'Boot leaves forward walking shoulder: {frame}, {y}>{length}')
    return height*y/length


def at_arc(frame,distance):
    length,height,_,_,_=shape(frame)
    return distance,surface(frame,distance),math.atan2(max(0,height),max(length,1e-8))


def hill_vertices(frame):
    intake=shape(frame)[4];c=math.cos(yaw(frame));s=math.sin(yaw(frame));out=[]
    for i,(y,z) in enumerate(curve(frame)):
        ratio=i/16;width=(.84*(1-ratio)**1.15+.08*ratio)*intake
        thickness=(.30*(1-ratio)**1.6+.025*ratio)*intake
        for x,h in ((-width/2,z),(width/2,z),(width/2,z-thickness),(-width/2,z-thickness)):
            out.append((c*x-s*y,s*x+c*y,h))
    return out


def unrotate(point,frame):
    from mathutils import Matrix
    return Matrix.Rotation(-yaw(frame),4,'Z')@point


def step(side,frame):
    # Head/facing is source -Y: decreasing Y is a real FORWARD step. The old
    # procedural WALK's first swing travels the other way; only this copied
    # study reverses its arm/body sampling and supplies explicit planted feet.
    start,end,y0,y1=(2,20,.77,.18) if side=='R' else (22,40,.53,-.12)
    t=max(0,min(1,(frame-start)/(end-start)))
    return y0+(y1-y0)*base.smooth(t),.105*math.sin(math.pi*t),start<frame<end


def support(rig,body,frame,clouds,y,z):
    import bpy
    from mathutils import Matrix,Vector
    feet={};targets={};rotations={};lifts={};phase={};weight=1-base.smooth((frame-48)/6)
    for side in 'LR':
        foot=rig.pose.bones['foot.'+side];fy,lift,swing=step(side,frame)
        length,height,_,_,_=shape(frame)
        angle=math.atan2(max(0,height),max(length,1e-8)) if fy>0 else 0
        orientation=Matrix.Rotation(angle,4,'X').to_quaternion()@body.foot_rot[side]
        offsets=[orientation@v for v in clouds[side]]
        target_z=max(surface(frame,fy+v.y)-v.z for v in offsets)+lift+.0003
        targets[side]=Vector((foot.head.x,fy,target_z)).lerp(foot.head,1-weight)
        rotations[side]=orientation.slerp(foot.matrix.to_quaternion(),1-weight);lifts[side]=lift;phase[side]=swing
    pelvis=rig.pose.bones['pelvis'];original=pelvis.matrix.copy();correction=Vector((0,0,0))
    if weight:
        hips={s:rig.pose.bones['thigh.'+s].head.copy() for s in 'LR'};limits={}
        for side in 'LR':
            upper,lower,end=[rig.pose.bones[n+'.'+side] for n in ('thigh','shin','foot')]
            limits[side]=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length-.002
        for iteration in range(48):
            worst=0.
            for side in 'LR':
                delta=targets[side]-(hips[side]+correction);excess=delta.length-limits[side]
                if excess>0:correction+=delta.normalized()*excess;worst=max(worst,excess)
            if worst<1e-7:break
        if correction.length>.12:raise ValueError(f'Forward study body correction exceeds12cm: {frame}, {correction.length}')
        pelvis.matrix=Matrix.Translation(correction)@original;bpy.context.view_layer.update()
        for side in 'LR':
            exact_leg(rig,side,targets[side]);foot=rig.pose.bones['foot.'+side]
            foot.matrix=Matrix.LocRotScale(foot.head,rotations[side],(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
            bpy.context.view_layer.update()
    for side in 'LR':
        foot=rig.pose.bones['foot.'+side];actual=[foot.matrix@v for v in clouds[side]]
        minimum=min(v.z-surface(frame,v.y) for v in actual);error=(foot.head-targets[side]).length
        if frame<48 and (error>.0001 or minimum<-.0001):raise ValueError(f'Actual forward boot support failed {frame}/{side}: {error}, {minimum}')
        feet[side]=dict(head=tuple(foot.head),sole_z=min(v.z for v in actual),surface_z=surface(frame,foot.head.y),
            source_swing_lift=lifts[side],is_forward_swing=phase[side],actual_top_surface_minimum=minimum,target_error=error,
            coordinated_body_translation=tuple(correction),correction_weight=weight,contact_guard_applies=frame<48,
            measurement_frame='unrotated forward shoulder; actor and prop share presentation yaw',matched_actor_prop_yaw_radians=yaw(frame))
    pelvis.matrix=Matrix.Rotation(yaw(frame),4,'Z')@pelvis.matrix;bpy.context.view_layer.update()
    return feet


def configure():
    base.body_arc=body_y;base.at_arc=at_arc;base.hill_vertices=hill_vertices;base.PROP_CLEAR_MODE=0xD9FDF9FF


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('prepare','author','audit','render','render-packed','assemble'))
    p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--contacts-only',action='store_true')
    p.add_argument('--review-name',default='review');p.add_argument('--step',type=int,default=3)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if a.mode in ('author','audit','render','render-packed') and os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    configure();a.contact_frames=(0,10,20,30,40,46,50,54,60);a.full_front=True
    a.gif_views=('front','side','three-quarter');a.gif_suffix='-native' if 'packed' in a.review_name else ''
    a.caption='Skellington | FORWARD curl study'
    if a.mode=='prepare':
        base.prepare(a);path=a.output_dir.resolve()/'study.json';m=json.loads(path.read_text())
        m.update(refinement_revision=REVISION,presentation_yaw_degrees=60,presentation_yaw_fade_ticks=[42,54],
            body_action='SKELLINGTON_STUDY_FORWARD_CURL_ENTRY_60',hill_action='STUDY_FORWARD_CURL_DOWN_60',
            direct_user_direction='Hill curls FORWARD under Jack and disappears DOWN AND INWARD; previous outward unfurl not final direction',
            reversible_step_choice='two forward steps: right2–20,left22–40; count remains tentative',
            source_forward_axis='-Y before matched presentation yaw',copied_walk_phase='reverse currentWALK sampling for forward swing; canonicalWALK unchanged',
            study_markers=[['FORWARD_STEP_R',2],['R_PLANT',20],['FORWARD_STEP_L',22],['L_PLANT',40],['ARRIVE_NATIVE_SPAWN',46],['DOWN_INWARD_CLEANUP',54]],
            staging_selected=False,source_only_uninstalled=True,prior_v2_v3_v4_preserved=True,
            source_path_contract=dict(body_y_start=.65,body_y_end=0,right_forward_step_y=[.77,.18],left_forward_step_y=[.53,-.12],
                curl_signed_turn_radians=[-4.8,-7.2],coil_center_moves='forward(-Y) and down(-Z)',terminal_intake='width/radius/path contract inward; crest sinks18cm below anchor by54'))
        path.write_text(json.dumps(m,indent=2)+'\n');return
    manifest=json.loads((a.output_dir/'study.json').read_text())
    if manifest.get('refinement_revision')!=REVISION:raise ValueError('Use matching fresh forward-direction study')
    if a.mode=='author':base.author(a,support_solver=support,walk_frame=lambda f:(-f*44/46)%44)
    elif a.mode=='audit':
        from scripts.skellington.entry_native_pose import audit
        audit(a.output_dir.resolve(),configure_callback=configure,unrotate_point=unrotate,surface_height=surface)
    elif a.mode=='render-packed':
        from scripts.skellington.entry_prop_pose import PackedActorAndHill
        base.render(a,packed_prepare=PackedActorAndHill)
    else:getattr(base,a.mode)(a)


if __name__=='__main__':main()
