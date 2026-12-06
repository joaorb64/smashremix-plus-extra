"""Actual saved35/active7 visual authority; no pose construction or source save."""
from pathlib import Path
from scripts.zangief import ground_reach_data_v2 as OLD
ROOT,PACKAGE=OLD.ROOT,OLD.PACKAGE
need,read,sha,encode,contacts=OLD.need,OLD.read,OLD.sha,OLD.encode,OLD.contacts
STUDY=ROOT/'artifacts/zangief/ground-clearance-source35-v1'
AUTHOR_SHA='f5bc5d9c23b410fc2858a0823e38a0ece025b979553071e7fbb69ea468f81b19'
SOURCE_SHA='0da1856fe8807729db608b20217978c31aa492705c6694ae4a65d606dc93cbcf'
AUDIT=ROOT/'artifacts/zangief/ground-clearance-saved35-full1347-v1/source-native-ground-audit.json'
AUDIT_SHA='7291deb28edbb2d33bd9855f64172d40107c7234a73288f7000e48a8d51bba81'
REVIEW=AUDIT.with_name('root-saved35-full1347-review-v1.json')
REVIEW_SHA='ea1ac1ec1d2aa8720c2ccfccf1c45a4f4a7facdc6e4c1c244bbbbdbfc3f79715'
MOTIONS={'GROUND_WALK_SLOW': {'duration': 85,
                      'loop': True,
                      'stride': 0.08,
                      'lift': 0.035,
                      'drop': 0.018,
                      'lean': 0.035,
                      'arm': 0.045,
                      'action': 'ZANGIEF_GROUND_WALK_SLOW'},
 'GROUND_WALK_MIDDLE': {'duration': 95,
                        'loop': True,
                        'stride': 0.12,
                        'lift': 0.045,
                        'drop': 0.025,
                        'lean': 0.045,
                        'arm': 0.06,
                        'action': 'ZANGIEF_GROUND_WALK_MIDDLE_CLEARANCE_TRIAL_V5'},
 'GROUND_WALK_FAST': {'duration': 64,
                      'loop': True,
                      'stride': 0.15,
                      'lift': 0.06,
                      'drop': 0.035,
                      'lean': 0.065,
                      'arm': 0.075,
                      'action': 'ZANGIEF_GROUND_WALK_FAST_CLEARANCE_TRIAL_V5'},
 'GROUND_DASH': {'duration': 29,
                 'loop': False,
                 'stride': 0.18,
                 'lift': 0.07,
                 'drop': 0.04,
                 'lean': 0.12,
                 'arm': 0.095,
                 'action': 'ZANGIEF_GROUND_DASH_CLEARANCE_TRIAL_V5'},
 'GROUND_RUN': {'duration': 20,
                'loop': True,
                'stride': 0.21,
                'lift': 0.08,
                'drop': 0.05,
                'lean': 0.1,
                'arm': 0.1,
                'action': 'ZANGIEF_GROUND_RUN_CLEARANCE_TRIAL_V5'},
 'GROUND_BRAKE': {'duration': 30,
                  'loop': False,
                  'stride': 0.09,
                  'lift': 0.0,
                  'drop': 0.03,
                  'lean': -0.08,
                  'arm': 0.045,
                  'action': 'ZANGIEF_GROUND_BRAKE_CLEARANCE_TRIAL_V5'},
 'GROUND_TURN': {'duration': 12,
                 'loop': False,
                 'stride': 0.025,
                 'lift': 0.018,
                 'drop': 0.018,
                 'lean': 0.025,
                 'arm': 0.035,
                 'action': 'ZANGIEF_GROUND_TURN'}}
PACKET_SHA={'GROUND_WALK_SLOW': '529793c8dce295b8333d739a3db139698109f32cd68c72bed44adbe98dda2450',
 'GROUND_WALK_MIDDLE': '5825fc2a42df973707108d3813e1f57a2a6b66eafd4683b87aa5c3aa6b3394ef',
 'GROUND_WALK_FAST': '5cd1c4dc85453329256fc84fbb2e09dc2085635f871fed9606b48e34bd382d12',
 'GROUND_DASH': '40a53eb48c9d380fbb76aa001b27ae3328ab7002b1ae90db373eebd330483b31',
 'GROUND_RUN': '1c219b6cfe0eb908912836cd71392f476f797ecff6726a95a474079ad543ad90',
 'GROUND_BRAKE': '0a312f2d2c16164eb9a642c0bc4e4810ef921f206fc48b768a0a617106b110e4',
 'GROUND_TURN': '660a9d7d73c8a3e81ca3c65d445b3d9658ae34d125068eea4fcc3d24a1ecaac2'}
EXPECTED_INTEGERS=sum(v['duration']+1 for v in MOTIONS.values())
EXPECTED_QUARTERS=sum(4*v['duration']+1 for v in MOTIONS.values())


def require_study(study,author_sha):
    study=Path(study).resolve()
    need(study==STUDY.resolve() and author_sha==AUTHOR_SHA and sha(study/'authoring.json')==AUTHOR_SHA,
         'Actual saved35 author/study identity required; no source30 proof reuse')
    a=read(study/'authoring.json');audit=read(AUDIT);review=read(REVIEW)
    need(sha(AUDIT)==AUDIT_SHA and sha(REVIEW)==REVIEW_SHA and
         a['schema']=='zangief-source35-saved-matched-clearance-v1' and a['pass_all'] and
         a['candidate_sha256']==SOURCE_SHA and sha(a['candidate'])==SOURCE_SHA and
         (a['actual_source_Actions'],a['active_packet_count'],a['original_ground_packet_archive_count'])==(35,30,7) and
         a['protected30_actions_old23_packets_and_original7_exact'] and
         not a['root_TransN_physics_model_UV_pixels_Main_old23_or_current43_changed'] and
         (a['source_fps'],a['source_fps_base'])==(60,1.),
         'Actual saved/readback35,30 active packets,7 preserved originals and60Hz required')
    need(a['helper_sha256']==sha(ROOT/'scripts/zangief/author_ground_clearance_saved35_v1.py') and
         a['saved35_helper_sha256']==sha(ROOT/'scripts/zangief/ground_clearance_saved35_v1.py') and
         a['rule_helper_sha256']==sha(ROOT/'scripts/zangief/ground_clearance_rule_v6.py') and
         len(a['preserved30_actions'])==30 and len(a['appended5_actions'])==5 and
         not(set(a['preserved30_actions'])&set(a['appended5_actions'])) and
         a['all35_actions']=={**a['preserved30_actions'],**a['appended5_actions']} and
         a['active7_motions']==MOTIONS and a['matched_active7_packet_sha256']==PACKET_SHA,
         'Unmodified author/rule and all old30 plus appended5 Action authority required')
    need(audit['schema']=='zangief-saved35-matched-clearance-full1347-audit-v1' and audit['pass_all'] and
         not audit['violations'] and audit['source_sha256']==SOURCE_SHA and audit['authoring_sha256']==AUTHOR_SHA and
         audit['helper_sha256']==sha(ROOT/'scripts/zangief/audit_ground_clearance_saved35_v1.py') and
         (audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])==(1347,14817,14) and
         len(audit['quarters'])==len({(r['slot'],r['tick'])for r in audit['quarters']})==1347 and
         len(audit['loop_endpoints'])==4 and audit['matched_active7_packet_sha256']==PACKET_SHA and
         audit['matched_active7_actions']=={s:r['action']for s,r in MOTIONS.items()} and
         audit['maximum_TOTAL']<=2 and audit['maximum_motion']<=2 and
         review['schema']=='zangief-root-saved35-full1347-review-v1' and
         review['actual_saved_full1347_sha256']==AUDIT_SHA and review['actual_authoring_sha256']==AUTHOR_SHA and
         review['actual_source35_sha256']==SOURCE_SHA and review['matched_active7_packet_sha256']==PACKET_SHA and
         review['all1347_unique_quarters14817_hurt14_joins4_loops_verified'] and
         review['accepted_for_full_saved_source_and_packed_visual_preparation_only'] and
         not review['native_binding_physics_world_foot_sync_GPU_or_installation_accepted'],
         'Actual complete saved-source1347/root visual-only scope required; no native/install credit')
    OLD.base()
    need(OLD.inventory(PACKAGE)==a['canonical43_RAW'] and EXPECTED_INTEGERS==342 and EXPECTED_QUARTERS==1347,
         'Qualified canonical43 and unchanged seven original clock domains required')
    need(set(p.stem for p in (study/'animations').glob('*.bin'))==set(a['protected23_exports'])|set(MOTIONS) and
         len(a['protected23_exports'])==23 and set(a['new_animation_reports'])==set(MOTIONS),
         'Exactly23 protected plus7 actual active packets required')
    for slot,row in a['protected23_exports'].items():
        need(sha(study/'animations'/(slot+'.bin'))==row['sha256']==sha(OLD.EXPORT/'animations'/(slot+'.bin')),
             'Old23 source packet changed: '+slot)
    for slot,h in PACKET_SHA.items():
        need(sha(study/'animations'/(slot+'.bin'))==h==a['new_animation_reports'][slot]['sha256'],
             'Actual audited active7 packet changed: '+slot)
        need(sha(study/'original-ground-packets'/(slot+'.bin'))==a['original7_packet_sha256'][slot],
             'Original ground packet archive changed: '+slot)
    for name,h in a['protected_command_streams'].items():
        need(sha(study/name)==h==sha(OLD.EXPORT/name),'Protected command stream changed: '+name)
    for name in ('main.bin','character.bin'):
        need(sha(study/name)==sha(PACKAGE/name),'Source35 current model/Main reproduction changed: '+name)
    return a
