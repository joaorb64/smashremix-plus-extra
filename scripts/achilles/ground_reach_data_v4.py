"""Ground source55 reach repair, separate from every earlier source branch."""
from pathlib import Path
from scripts.achilles import ground_drive_data_v3 as V3
from scripts.achilles.ground_drive_data_v3 import (
    ROOT,PACKAGE,SOURCE,PROPS,MOTIONS,CHANGED,EXPECTED_QUARTERS,EXPECTED_INTEGER_LABELS,
    sha,digest,read,need,inventory,envelope,swing,require_mapping,DRIVE,drive_envelope,
)
REFERENCE=ROOT/'artifacts/achilles/ground-study-source-v3'
REFERENCE_PINS={
 'authoring.json':'d08f2c6cdcfa5221b5219e26fc79f05b1883e72c178695e6d6997439654f6e2e',
 'achilles-ground-study.blend':'d374b7d29901aeb1cb5acc5a81367bbef63559088089a0d8a23588d4d98dc857',
 'source-packed-audit.json':'d51daa34641189881391dd75d5c204ad7a13c25d0fc02ec9e2fb0d57869f6e80',
}
WITNESS=ROOT/'artifacts/achilles/ground-drive-sole-diagnosis-v1/witness-v1/whole-foot-witness.json'
WITNESS_SHA='089b66c93570ea3c398a0330c7bb04926c8458a8a185ca0c16699b633686b136'
ATTRIBUTION=ROOT/'artifacts/achilles/ground-drive-sole-diagnosis-v1/reach-attribution-v1.json'
ATTRIBUTION_SHA='3b53a6239e959226e95b17708e6a14817a6392709cfce56cfd2440865918cf5b'
ACTIONS={slot:'ACHILLES_'+slot+('_DRIVE_REACH_V4' if slot in CHANGED else '') for slot in MOTIONS}
REACH_FRACTION=.9998 # Same existing own plant_foot solver, never enlarged.
RESERVE_FRACTION=.001
MAX_LOWERING_FRACTION=.014
BODY_POSE_CHOICE=(V3.BODY_POSE_CHOICE+' V4 additionally lowers only visual pelvis1/engine5 '
    'when own target-to-thigh geometry exceeds the unchanged .9998 leg reach. '
    'Declared reserve <=.001 own leg length and total correction <=.014; '
    'V3 pitch/spine/arms and V2 independent foot targets remain unchanged.')


def reference_inventory():
    result=V3.reference_inventory()
    for name,h in REFERENCE_PINS.items():need(sha(REFERENCE/name)==h,'Preserve V3 source/negative: '+name)
    need(sha(WITNESS)==WITNESS_SHA and sha(ATTRIBUTION)==ATTRIBUTION_SHA,'Actual whole-foot attribution changed')
    w=read(WITNESS)
    need(w['diagnostic_completed'] and w['failed_stance_reproduced'] and w['floor_delta_positive_and_not_a_breach'] and
         w['source_samples']==20 and w['source_V3']==REFERENCE_PINS['achilles-ground-study.blend'],
         'Actual saved/direct foot witness required, not an orientation hypothesis')
    paths={REFERENCE/n for n in REFERENCE_PINS}|{WITNESS,ATTRIBUTION}
    author=read(REFERENCE/'authoring.json')
    for folder,records in (('animations',{**author['protected50_V2_exports'],**author['actions']}),
                           ('v2-protected-animations',author['protected50_V2_exports'])):
        actual={p.stem:p for p in (REFERENCE/folder).glob('*.bin')}
        need(len(actual)==50 and set(actual)==set(records),'Complete immutable V3 packet set50')
        for slot,p in actual.items():need(sha(p)==records[slot]['sha256'],'V3 packet changed: '+slot);paths.add(p)
    result.update({str(p.resolve()):sha(p) for p in sorted(paths)})
    return result


def require_study(study,author_sha,audit_sha=None):
    study=Path(study).resolve();need(isinstance(author_sha,str) and len(author_sha)==64 and sha(study/'authoring.json')==author_sha,'Actual V4 author SHA required')
    a=read(study/'authoring.json')
    need(a['schema']=='achilles-unbound-ground-reach-source-v4' and a['pass_all'] and
         a['base_source_sha256']==SOURCE and a['input_V3_source_sha256']==REFERENCE_PINS['achilles-ground-study.blend'] and
         a['old53_Actions_exact'] and a['protected52_unique_old_packet_exports_exact'] and a['protected43_packets_exact'] and
         a['unchanged_five_active_packets_exact'] and a['saved_readback_verified'] and len(a['all55_Actions'])==55 and
         a['active_action_names']==ACTIONS and sha(study/'achilles-ground-study.blend')==a['candidate_sha256'] and
         a['unbound_source_study'] and a['rejected_reference_RAW']==reference_inventory(),'Actual saved source55 and old53/52 protection required')
    need(inventory()==a['complete_package_RAW_before'],'Current86 changed')
    for folder,base in (('v2-protected-animations',V3.REFERENCE),('v3-protected-animations',REFERENCE)):
        actual={p.stem:p for p in (study/folder).glob('*.bin')}
        need(len(actual)==50 and set(actual)==set(a['protected50_V3_exports']),'Complete protected packet50 copies')
        for slot,p in actual.items():need(p.read_bytes()==(base/'animations'/(slot+'.bin')).read_bytes(),'Protected packet copy changed')
    active={p.stem:p for p in (study/'animations').glob('*.bin')}
    need(len(active)==50 and set(active)==set(a['protected50_V3_exports']),'Complete active packet50 set')
    for slot,p in active.items():
        expected=(a['actions'][slot]['sha256'] if slot in MOTIONS else a['protected50_V3_exports'][slot]['sha256'])
        need(sha(p)==expected,'Active packet changed')
        if slot not in CHANGED:need(p.read_bytes()==(REFERENCE/'animations'/(slot+'.bin')).read_bytes(),'Unchanged active48/five ground clips changed')
    if audit_sha is not None:
        need(isinstance(audit_sha,str) and len(audit_sha)==64 and sha(study/'source-packed-audit.json')==audit_sha,'Actual V4 strict SHA required')
        q=read(study/'source-packed-audit.json')
        need(q['schema']=='achilles-unbound-ground-reach-source-packed-v4' and q['pass_all'] and
             q['quarter_poses']==1319 and q['candidate_sha256']==a['candidate_sha256'] and q['author_sha256']==author_sha,
             'Actual fresh full1319 unchanged-bound pass required')
    return a
