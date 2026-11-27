"""Reversible 60-degree diagonal presentation option, not a selected entrance.

Rotates the entire scenic actor pose/carry AND original prop around the native
spawn. The rotation fades to zero with the existing entry join. No camera,
TopN, stage physics, rig, original Action or canonical resource is changed.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base
from scripts.skellington import refine_entrance as refined

REVISION='diagonal-solid-mound-v4-option'
YAW_DEGREES=60.


def angle(frame):return math.radians(YAW_DEGREES)*(1-base.smooth((frame-42)/12))


def unrotate(point,frame):
    from mathutils import Matrix
    return Matrix.Rotation(-angle(frame),4,'Z')@point


def hill_vertices(frame):
    c=math.cos(angle(frame));s=math.sin(angle(frame))
    return [(c*x-s*y,s*x+c*y,z) for x,y,z in refined.hill_vertices(frame)]


def support(rig,body,frame,clouds,y,z):
    import bpy
    from mathutils import Matrix
    feet=refined.support_feet(rig,body,frame,clouds,y,z)
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Rotation(angle(frame),4,'Z')@pelvis.matrix
    bpy.context.view_layer.update()
    for record in feet.values():record['measurement_frame']='unrotated walking shoulder';record['matched_actor_prop_yaw_radians']=angle(frame)
    return feet


def configure():
    base.body_arc=refined.body_arc;base.hill_vertices=hill_vertices;base.PROP_CLEAR_MODE=0xD9FDF9FF


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('prepare','author','audit','render','render-packed','assemble'))
    p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--contacts-only',action='store_true')
    p.add_argument('--review-name',default='review');p.add_argument('--step',type=int,default=3)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if a.mode in ('author','audit','render','render-packed') and os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    configure();a.contact_frames=(0,1,6,15,30,46,54,60);a.full_front=True
    a.gif_views=('front','side','three-quarter');a.gif_suffix='-native' if 'packed' in a.review_name else ''
    a.caption='Skellington | diagonal entrance option'
    if a.mode=='prepare':
        base.prepare(a);path=a.output_dir.resolve()/'study.json';m=json.loads(path.read_text())
        m.update(refinement_revision=REVISION,presentation_yaw_degrees=YAW_DEGREES,
            presentation_yaw_fade_ticks=[42,54],preserved_v3_candidate_sha256='e94c193cfece083419733d2b7bef2ce86f225ba350fa1f701e1b39900f0073ff',
            staging_selected=False,source_only_uninstalled=True,
            mirrored_native_route='Both actor scenic pose and prop must use saved B1C facing; live facing remains0')
        path.write_text(json.dumps(m,indent=2)+'\n');return
    manifest=json.loads((a.output_dir/'study.json').read_text())
    if manifest.get('refinement_revision')!=REVISION:raise ValueError('Keep earlier stages and use matching diagonal option')
    if a.mode=='author':base.author(a,support_solver=support)
    elif a.mode=='audit':
        from scripts.skellington.entry_native_pose import audit
        audit(a.output_dir.resolve(),configure_callback=configure,unrotate_point=unrotate)
    elif a.mode=='render-packed':
        from scripts.skellington.entry_prop_pose import PackedActorAndHill
        base.render(a,packed_prepare=PackedActorAndHill)
    else:getattr(base,a.mode)(a)


if __name__=='__main__':main()
