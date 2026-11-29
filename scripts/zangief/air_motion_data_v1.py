"""Unbound ordinary-air source defaults; source/presentation/native clocks differ."""
import hashlib,json,math
from pathlib import Path
from scripts.zangief import ground_motion_data_v1 as B
ROOT=B.ROOT;PACKAGE=B.PACKAGE;SEED=B.SEED;EXPORT=B.EXPORT;DONOR=B.DONOR
SOURCE=B.SOURCE;AUTHOR=B.AUTHOR;SOURCE_EXPORT=B.SOURCE_EXPORT;GROUND_AUDIT=B.GROUND_AUDIT;GROUND_AUDIT_SHA=B.GROUND_AUDIT_SHA
need=B.need;sha=B.sha;read=B.read;encode=B.encode;inventory=B.inventory;require_mapping=B.require_mapping
HEADERS=ROOT/'artifacts/zangief/air-motion-preparation-v1/actual-air-headers.json'
HEADERS_SHA='c072ed4fd368637d30cd5bda3f6e91126649a2faf058c793f9f43f3e3f758572'
CLOCKS=ROOT/'artifacts/zangief/air-motion-preparation-v1/actual-air-clock-evidence.json'
CLOCKS_SHA='b0330c0da33ac4da77b3f02606e72dd9672942ac4c8d5d1fe1a0d5eb229b130f'
# duration is nominal presentation intervals, NOT observed game update count.
# native_duration is saved60Hz Action/encoded-animation intervals. Heavy .5 is
# static primary/native constructor evidence only; actual0/1/end still unproved.
MOTIONS={
 'AIR_SQUAT':dict(duration=4,native_duration=4,rate=1.,loop=False,start='IDLE',end='LAUNCH',grounded=True),
 'AIR_JUMP_F':dict(duration=35,native_duration=35,rate=1.,loop=False,start='LAUNCH',end='FALL',grounded=False),
 'AIR_JUMP_B':dict(duration=40,native_duration=40,rate=1.,loop=False,start='LAUNCH',end='FALL',grounded=False),
 'AIR_JUMP_AERIAL_F':dict(duration=50,native_duration=50,rate=1.,loop=False,start='FALL',end='FALL',grounded=False),
 'AIR_JUMP_AERIAL_B':dict(duration=35,native_duration=35,rate=1.,loop=False,start='FALL',end='FALL',grounded=False),
 'AIR_FALL':dict(duration=8,native_duration=8,rate=1.,loop=False,start='FALL',end='FALL',grounded=False),
 'AIR_FALL_AERIAL':dict(duration=8,native_duration=8,rate=1.,loop=True,start='FALL',end='FALL',grounded=False),
 'AIR_LAND_LIGHT':dict(duration=11,native_duration=11,rate=1.,loop=False,start='FALL',end='IDLE',grounded=True),
 'AIR_LAND_HEAVY':dict(duration=22,native_duration=11,rate=.5,loop=False,start='FALL',end='IDLE',grounded=True),
}
for slot,row in MOTIONS.items():row['action']='ZANGIEF_'+slot
CHANGED=B.CHANGED
EXPECTED_QUARTERS=sum(r['duration']*4+1 for r in MOTIONS.values())
EXPECTED_INTEGERS=sum(r['duration']+1 for r in MOTIONS.values())
EXPECTED_NATIVE_INTEGERS=sum(r['native_duration']+1 for r in MOTIONS.values())
EXPECTED_NATIVE_QUARTERS=sum(r['native_duration']*4+1 for r in MOTIONS.values())
def contacts(row):return sorted({0,1,row['duration']/4,row['duration']/2,3*row['duration']/4,row['duration']})
def animation_tick(row,presentation_tick):return presentation_tick*row['rate']
def step(slot,tick,side):return dict(stance=MOTIONS[slot]['grounded'])
def join_reference(slot,presentation_tick):
    r=MOTIONS[slot]
    return r['start']if presentation_tick==0 else r['end']if presentation_tick==r['duration']else None
def base():
    a,e,p=B.base();need(sha(HEADERS)==HEADERS_SHA and sha(CLOCKS)==CLOCKS_SHA,
        'Actual qualified43 ordinary air header/static primary clock subjects changed')
    need(read(HEADERS)['actual_attribute_fields']['kneebend_anim_length']==4.,'Own four-tick static knee-bend attribute changed')
    return a,e,p
def require_study(study,author_sha):
    a=read(Path(study)/'authoring.json')
    need(len(author_sha)==64 and sha(Path(study)/'authoring.json')==author_sha and a['pass_all']and
        a['schema']=='zangief-source23-original-air9-v1'and a['base_source_sha256']==SOURCE and
        a['actual_source_Actions']==32 and a['protected23_save_reload_reexports_exact']and sha(a['candidate'])==a['candidate_sha256'],
        'Actual completed fresh source32 author/readback required')
    need(a['data_sha256']==sha(__file__)and a['scene_helper_sha256']==sha(ROOT/'scripts/zangief/air_motion_scene_v1.py')and
        a['helper_sha256']==sha(ROOT/'scripts/zangief/author_air_motion_v1.py')and len(a['preserved23_actions'])==23 and
        len(a['new9_actions'])==9 and set(a['new_animation_reports'])==set(MOTIONS),'Same actual air9 author/clock/pose helpers required')
    base();return a
