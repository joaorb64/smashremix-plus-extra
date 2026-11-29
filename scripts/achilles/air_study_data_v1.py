"""Own46-capture ordinary-air source choices; no native binding or physics edits."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];PACKAGE=ROOT/'extra_characters/Achilles'
SOURCE='ac8b66db2a749dcc018a038fb29b869d4456e95d49602a503f05e82c266aae9c'
REFERENCE=ROOT/'artifacts/achilles/air-motion-preparation-v1/native-reference-v3/reference.json'
REFERENCE_SHA='358719b871b9183f6f2d0638b5fd5cba8e6da2ea03a18f65578020107745c9fb'  # Actual static own46 inventory only; no new source/native playback credit.
GROUND_READY=ROOT/'artifacts/achilles/ground-study-refinement-preparation-v2/readiness.json'
GROUND_SHA='c4ed8482a74bd3ebc07d8c36417f49ec17dece1033b21c461712719184fd79a2'
MOTIONS={
 'AIR_SQUAT':dict(duration=11,loop=False,grounded=True,policy='Idle0 to held own air/contact base from3 through11; actual visible native cut pending'),
 'AIR_JUMP_F':dict(duration=35,loop=False,grounded=False,policy='Own gathered air base to ordinary Fall0; native world travel omitted'),
 'AIR_JUMP_B':dict(duration=40,loop=False,grounded=False,policy='Own gathered air base to ordinary Fall0; captured XRotN transport pending'),
 'AIR_DOUBLE_JUMP_F':dict(duration=50,loop=False,grounded=False,policy='Own Fall0 base to FallAerial0'),
 'AIR_DOUBLE_JUMP_B':dict(duration=35,loop=False,grounded=False,policy='Own Fall0 base to FallAerial0; captured XRotN transport pending'),
 'AIR_FALL':dict(duration=8,loop=False,grounded=False,policy='Own braced air base; finite EOF holds, no auto-Idle'),
 'AIR_FALL_AERIAL':dict(duration=8,loop=True,grounded=False,policy='Own braced air base exact closed loop'),
 'AIR_LANDING_LIGHT':dict(duration=11,loop=False,grounded=True,policy='Own air/contact base, supported absorption to exact Idle0'),
 'AIR_LANDING_HEAVY':dict(duration=11,loop=False,grounded=True,policy='Own air/contact base, stronger absorption to Idle0; actual native rate.5 remains separate'),
}
PROPS={'Achilles_original_right_spear_shaft':{10,11,12},'Achilles_original_leaf_spearhead':{10,11,12},'Achilles_original_left_round_shield':{4,5,6}}
EXPECTED_QUARTERS=sum(r['duration']*4+1 for r in MOTIONS.values())
EXPECTED_INTEGER_LABELS=sum(r['duration']+1 for r in MOTIONS.values())
JOINS=[('AIR_SQUAT',0,'IDLE',0)]
JOINS += [('AIR_SQUAT',t,s,0)for t in(3,4,5,11)for s in('AIR_JUMP_F','AIR_JUMP_B')]
JOINS += [(s,MOTIONS[s]['duration'],'AIR_FALL',0)for s in('AIR_JUMP_F','AIR_JUMP_B')]
JOINS += [('AIR_FALL',0,s,0)for s in('AIR_DOUBLE_JUMP_F','AIR_DOUBLE_JUMP_B')]
JOINS += [(s,MOTIONS[s]['duration'],'AIR_FALL_AERIAL',0)for s in('AIR_DOUBLE_JUMP_F','AIR_DOUBLE_JUMP_B')]
JOINS += [('AIR_FALL',8,'AIR_FALL_AERIAL',0),('AIR_FALL_AERIAL',0,'AIR_FALL_AERIAL',8),('AIR_FALL',0,'AIR_FALL',8)]
JOINS += [(base,0,s,0)for base in('AIR_FALL','AIR_FALL_AERIAL')for s in('AIR_LANDING_LIGHT','AIR_LANDING_HEAVY')]
JOINS += [(s,11,'IDLE',0)for s in('AIR_LANDING_LIGHT','AIR_LANDING_HEAVY')]
FUTURE_PINS=dict(author=None,strict845=None,full_source_packed_movies=None,full_visual=None,
 native_phase=None,hidden_XRotN_transport=None,matched_export=None,install=None,repeat=None,public=None)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def need(ok,message):
    if not ok:raise ValueError(message)
def inventory():return{p.relative_to(PACKAGE).as_posix():sha(p)for p in sorted(PACKAGE.rglob('*'))if p.is_file()}


def baseline(check_reference_inputs=True):
    need(isinstance(REFERENCE_SHA,str)and len(REFERENCE_SHA)==64 and sha(REFERENCE)==REFERENCE_SHA,'Actual own46 static reference must be literally pinned before source author')
    ref=read(REFERENCE);current=inventory()
    need(ref['static_completed']and not ref['native_code_executed']and len(current)==86 and current==ref['canonical86_RAW']and
         current['achilles.blend']==SOURCE and len(ref['protected43_packets'])==43,'Exact current86/source44/43 required')
    need(sha(GROUND_READY)==GROUND_SHA,'Preserve rejected and fresh-ground source recipe')
    ground=read(GROUND_READY)
    need(len(ground['helper_sha256'])==39 and ground['input_count']==1705 and
         all(sha(ROOT/n)==h for n,h in ground['helper_sha256'].items()),'All frozen39 ground helpers must stay exact')
    if check_reference_inputs:
        need(all(sha(ROOT/n)==h for n,h in ground['actual_input_RAW_sha256'].items()),'All frozen1705 ground/rejected source inputs must stay exact')
    for slot,row in MOTIONS.items():
        old=ref['rows'][slot]
        need((old['parser_duration'],old['parser_loop'])==(row['duration'],row['loop']),'Own measured resource timing/loop differs: '+slot)
    return current,ref


def require_study(study,author_sha,audit_sha=None):
    need(isinstance(author_sha,str)and len(author_sha)==64 and sha(Path(study)/'authoring.json')==author_sha,'Actual source author SHA required')
    a=read(Path(study)/'authoring.json')
    need(a['schema']=='achilles-unbound-air-source53-v1'and a['pass_all']and a['base_source_sha256']==SOURCE and
         a['old44_Actions_exact']and a['protected43_packets_exact']and a['saved_readback_verified']and
         a['unbound_source_study']and not a['gameplay_binding']and
         sha(Path(study)/'achilles-air-study.blend')==a['candidate_sha256']and inventory()==a['complete_package_RAW_before'],
         'Actual saved source53 and unchanged complete86/native43 required')
    baseline(False)
    if audit_sha is not None:
        q=read(Path(study)/'source-packed-audit.json')
        need(sha(Path(study)/'source-packed-audit.json')==audit_sha and q['pass_all']and
             q['schema']=='achilles-unbound-air-source-packed845-v1'and q['quarter_poses']==EXPECTED_QUARTERS and
             q['candidate_sha256']==a['candidate_sha256']and q['author_sha256']==author_sha,'Actual complete strict845 proof required')
    return a
