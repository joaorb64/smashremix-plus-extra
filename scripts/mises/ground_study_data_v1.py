"""Unbound original ground7 branch from exact source25/native17/current27."""
from scripts.mises.taunt_study_data_v1 import ROOT,PACKAGE,TEMPLATE,SOURCE_SHA,sha,read,need,baseline
STUDY={
 'WALK_SLOW':dict(action='MISES_WALK_SLOW_STUDY',duration=85,loop=True,stride=.025,lift=.012,lean=.008),
 'WALK_MIDDLE':dict(action='MISES_WALK_MIDDLE_STUDY',duration=95,loop=True,stride=.045,lift=.018,lean=.012),
 'WALK_FAST':dict(action='MISES_WALK_FAST_STUDY',duration=64,loop=True,stride=.065,lift=.024,lean=.018),
 'DASH':dict(action='MISES_DASH_STUDY',duration=29,loop=False,stride=.07,lift=.03,lean=.03,move_end=16),
 'RUN':dict(action='MISES_RUN_STUDY',duration=20,loop=True,stride=.09,lift=.035,lean=.035),
 'BRAKE':dict(action='MISES_BRAKE_STUDY',duration=30,loop=False,stride=.045,lift=.014,lean=-.025,move_end=24),
 'TURN':dict(action='MISES_TURN_STUDY',duration=12,loop=False,stride=.018,lift=.012,lean=.005,move_end=6),
}
ALLOWED={'pelvis','spine','upper_arm.R',*[n+'.'+s for n in('thigh','shin','foot')for s in'LR']}
PINS={k:None for k in('source32_author','strict1347','full_source_packed_visual','native_ground','export','install','repeat','public','GPU')}
INVENTORY=ROOT/'artifacts/mises/ground-motion-preparation-v1/own-ground-inventory-v2.json'
INVENTORY_SHA='0c4c8f2f3ac9ab4b6bd777637aff27748f2928be55135d0a819c54350b6cc4e1'

def counts():
    return dict(new_Actions=7,total_Actions=32,protected_native=17,total_packets=24,
        integer_poses=sum(s['duration']+1 for s in STUDY.values()),quarters=sum(s['duration']*4+1 for s in STUDY.values()),joins=14,
        full_RAW_frames=4*sum(s['duration']+1 for s in STUDY.values()),GIFs=28,boards=56)

def verify_author(folder,source_sha,author_sha):
    from pathlib import Path
    folder=Path(folder);r=read(folder/'authoring.json');raw,current,record=baseline()
    need(sha(folder/'authoring.json')==author_sha and r['schema']=='mises-original-ground7-source32-v1'and r['pass_all']and
         r['candidate_sha256']==source_sha==sha(r['candidate'])and(r['original_Actions'],r['total_Actions'])==(25,32)and
         r['protected41_RAW']==raw and r['canonical27_RAW']==current and set(r['clips'])==set(STUDY)and
         r['saved_readback_passed']and not r['installed'],'Actual complete source32 readback/protected source25/current27/staged41')
    need(len(r['original17_native_SHA256'])==17 and r['actual_book']==record['actual_book']and
         r['inventory_sha256']==sha(INVENTORY),'Own17 book/native headers required; no source branch relabel')
    for slot,spec in STUDY.items():
        need(r['clips'][slot]['spec']==spec and sha(folder/'animations'/(slot+'.bin'))==r['clips'][slot]['packet_sha256'],
             'Every actual new source/action/native packet must match its own recipe')
    return r
