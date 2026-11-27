"""v6 PROP-only rolling correction; v5's two-step actor is byte-exact.

Forward (-Y) rolling uses increasing CCW MATERIAL phase. Static spiral winding
alone is not its animation direction. Both earlier copies remain uninstalled.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base
from scripts.skellington import forward_entrance as actor

REVISION='forward-material-roll-v6'
EXPECTED_BODY_SHA='71b69f295c5b4d9f8ec852b5757c30ddff72ad71143aed845b0fc9738b9b414a'
step=actor.step
yaw=actor.yaw


def coil_turn(frame):return 4.8+.4*base.smooth(frame/46)


def material_phase(frame):return math.atan2(.60,.90)+2.4*base.smooth(frame/46)


def curve(frame):
    length,height,radius,_,_=actor.shape(frame)
    points=[(length*i/6,height*i/6) for i in range(7)]
    theta=material_phase(frame);center=(length+radius*math.sin(theta),height-radius*math.cos(theta))
    for i in range(1,11):
        t=i/10;angle=theta-coil_turn(frame)*t;r=radius*(1-.55*t)
        points.append((center[0]-r*math.sin(angle),center[1]+r*math.cos(angle)))
    return points


def hill_vertices(frame):
    intake=actor.shape(frame)[4];c=math.cos(yaw(frame));s=math.sin(yaw(frame));out=[]
    for i,(y,z) in enumerate(curve(frame)):
        ratio=i/16;width=(.84*(1-ratio)**1.15+.08*ratio)*intake
        thickness=(.30*(1-ratio)**1.6+.025*ratio)*intake
        for x,h in ((-width/2,z),(width/2,z),(width/2,z-thickness),(-width/2,z-thickness)):
            out.append((c*x-s*y,s*x+c*y,h))
    return out


def configure():
    base.body_arc=actor.body_y;base.at_arc=actor.at_arc;base.hill_vertices=hill_vertices;base.PROP_CLEAR_MODE=0xD9FDF9FF


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('prepare','author','audit','render','render-packed','assemble'))
    p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--contacts-only',action='store_true')
    p.add_argument('--review-name',default='review');p.add_argument('--step',type=int,default=3)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if a.mode in ('author','audit','render','render-packed') and os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    configure();a.contact_frames=(0,10,20,30,40,46,50,54,60);a.full_front=True
    a.gif_views=('front','side','three-quarter');a.gif_suffix='-native' if 'packed' in a.review_name else ''
    a.caption='Skellington | forward ROLL study'
    if a.mode=='prepare':
        base.prepare(a);path=a.output_dir.resolve()/'study.json';m=json.loads(path.read_text())
        m.update(refinement_revision=REVISION,presentation_yaw_degrees=60,presentation_yaw_fade_ticks=[42,54],
            body_action='SKELLINGTON_STUDY_FORWARD_CURL_ENTRY_60',hill_action='STUDY_FORWARD_MATERIAL_ROLL_DOWN_60',
            direct_user_direction='Forward steps; hill rolls forward and disappears DOWN AND INWARD',
            actor_v5_native_bytes_must_match=EXPECTED_BODY_SHA,actor_v5_unchanged=True,
            study_markers=[['FORWARD_STEP_R',2],['R_PLANT',20],['FORWARD_STEP_L',22],['L_PLANT',40],['ARRIVE_NATIVE_SPAWN',46],['DOWN_INWARD_CLEANUP',54]],
            source_forward_axis='-Y before matched presentation yaw',material_phase_radians=[material_phase(0),material_phase(46)],
            all_coil_material_points_CCW_phase_change_radians=[2.0,2.4],
            static_winding_not_a_roll_direction_proof=True,coil_option='compact; fuller iconic spiral is a separate visual option',
            staging_selected=False,source_only_uninstalled=True,prior_v2_v3_v4_v5_preserved=True)
        path.write_text(json.dumps(m,indent=2)+'\n');return
    manifest=json.loads((a.output_dir/'study.json').read_text())
    if manifest.get('refinement_revision')!=REVISION:raise ValueError('Use fresh matching forward-roll study')
    if a.mode=='author':
        base.author(a,support_solver=actor.support,walk_frame=lambda f:(-f*44/46)%44)
        if base.sha(a.output_dir/'ENTRY_STUDY.bin')!=EXPECTED_BODY_SHA:raise ValueError('Prop-only correction changed accepted v5 actor bytes')
        (a.output_dir/'v5-actor-exact.json').write_text(json.dumps(dict(native_body_byte_exact=True,sha256=EXPECTED_BODY_SHA,unchanged_actor_pose_curves_and_timing=True),indent=2)+'\n')
    elif a.mode=='audit':
        from scripts.skellington.entry_native_pose import audit
        audit(a.output_dir.resolve(),configure_callback=configure,unrotate_point=actor.unrotate,surface_height=actor.surface)
    elif a.mode=='render-packed':
        from scripts.skellington.entry_prop_pose import PackedActorAndHill
        base.render(a,packed_prepare=PackedActorAndHill)
    else:getattr(base,a.mode)(a)


if __name__=='__main__':main()
