"""Actual current-import A0C/stale24 source authority, held until real results.

No source/native job or package mutation. The48 victims remain stock0 one-box
controls; this module provides no own11, knockback, compiled or GPU acceptance.
"""
import hashlib
import json
import math
from pathlib import Path

from scripts.zangief.punch_data import PUNCHES
from scripts.zangief import punch_contract as OLD
from scripts.zangief.probe_punch_stale_lifecycle_v2 import require_witness
from scripts.zangief.punch_status_lifecycle_v2 import require_record

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/zangief/jabs-20261128'
SOURCE_EXPORT='1f209a3f290fba298632ebbe0c1495b91e692fca0ddd7cfc7811b6d30e085975'
EXPORT=BASE/'source-v4/source-export-v1'
READY=BASE/'lifecycle-final-css-ready-v3/readiness.json'
READY_SHA='bbec376e7eccf0e22214b1401e4fcfd13ac18a69e0bcbe4ef4721974c1110cd8'
CSS=ROOT/'artifacts/shared-css-transition-v2-20261129/transition.json'
CSS_SHA='43e1b9b2169d128692f3adc4da39d2fe05d63a1073102f014dd59261b57cfe91'
SHORT=SHORT_REVIEW=PLAYBACK=CONTACT=None
SHORT_PATH=BASE/'source-v4/native-A0C-stale-short-final-css-v3/native-stale-lifecycle-witness.json'
SHORT_REVIEW_PATH=SHORT_PATH.with_name('root-current-context-short-review-v3.json')
PLAYBACK_PATH=BASE/'source-v4/native-A0C-playback-final-css-v3/native-punch-playback.json'
CONTACT_PATH=BASE/'source-v4/native-A0C-contacts-final-css-v3/native-punch-contacts.json'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(value,label):need(isinstance(value,str)and len(value)==64,'Actual reviewed '+label+' pin is unset')
def helper(name):return sha(ROOT/'scripts/zangief'/name)
def identities(rows,fields,expected,label):
    actual=[tuple(r[k]for k in fields)for r in rows]
    need(len(actual)==len(set(actual))==len(expected)and set(actual)==expected,'Complete unique actual '+label+' records required')


def authority_paths():
    """Required actual inputs; future missing proofs stay missing, never projected."""
    export=read(EXPORT/'punch-export.json')
    return {READY,CSS,BASE/'lifecycle-final-css-preparation-v3/consumption-audit.json',
            SHORT_PATH,SHORT_REVIEW_PATH,PLAYBACK_PATH,CONTACT_PATH,
            EXPORT/'punch-export.json',EXPORT/'punch-proof-base.json',
            *(EXPORT/name for name in export['files'])}


def verify_source(path=EXPORT/'punch-export.json'):
    need(sha(path)==SOURCE_EXPORT,'Actual immutable reviewed source23 export1f209a3f required')
    r=read(path);base=read(Path(path).parent/'punch-proof-base.json');OLD.validate_base(base)
    need(r['pass_all']and not r['installed']and not r['source_saved']and not r['canonical_only']and
         r['source_sha256']==OLD.SOURCE and(r['source_Actions'],r['native_clips'])==(23,23)and
         r['all_old17_BINs_model_Main_and_ground_SPD_lariat_RAW_exact']and r['all_source_Actions_assets_exact']and
         r['current_inputs_RAW']==base['predecessor43_RAW']and r['source_base_proof_sha256']==sha(Path(path).parent/'punch-proof-base.json')and
         r['helper_sha256']==helper('export_punch_kit.py')and len(r['files'])==29 and
         all(sha(Path(path).parent/n)==row['sha256']for n,row in r['files'].items()),
         'Actual source23/native23/model/Main/old17 exact export required')
    return r


def verify_short():
    pin(SHORT,'current-context short');pin(SHORT_REVIEW,'current-context short/root review')
    need(sha(READY)==READY_SHA and sha(CSS)==CSS_SHA,'Exact current import and final-CSS transition required')
    need(sha(SHORT_PATH)==SHORT and sha(SHORT_REVIEW_PATH)==SHORT_REVIEW,'Actual fresh short/root RAW differs')
    r=require_witness(SHORT_PATH,SHORT,SOURCE_EXPORT);review=read(SHORT_REVIEW_PATH)
    need(review['schema']=='zangief-root-current-context-A0C-stale24-short-review-v3'and
         review['accepted_for_full_playback']and review['actual_short_sha256']==SHORT and
         review['actual_source_export_sha256']==SOURCE_EXPORT and review['actual_execution_readiness_sha256']==READY_SHA and
         review['actual_CSS_transition_sha256']==CSS_SHA and review['actual_short_job_exit_code']==0 and
         Path(review['actual_short_path']).resolve()==SHORT_PATH.resolve()and
         review['CSS_runtime_consumed']is False and review['full_playback_or_contacts_executed_by_short']is False,
         'Fresh same-V2 current-import short/root scope required; old callback/fresh-stale drafts cannot qualify')
    identities(r['constructor_rows'],('slot','facing'),{(s,f)for s in PUNCHES for f in(-1,1)},'short constructors')
    for row in r['constructor_rows']:
        need(len(row['actual_statuses'])==1,'One actual selected constructor per short row')
        require_record(row['actual_statuses'][0])
    need(r['actual_native_staling_functions_untrapped']and r['native_empty_stale_environment']['region'][1]==24 and
         r['native_empty_stale_environment']['all_fields_initialized_by_native'], 'Actual typed24 native initializer/staling required')
    return r


def verify_playback(path=PLAYBACK_PATH):
    pin(PLAYBACK,'full A0C/stale24 playback');verify_source();verify_short()
    need(sha(path)==PLAYBACK,'Actual full playback RAW differs')
    r=read(path)
    need(r['schema']=='zangief-native-punch-A0C-stale24-playback-v2'and r['pass_all']and
         r['source_sha256']==OLD.SOURCE and r['source_export_sha256']==SOURCE_EXPORT and
         r['actual_stale_lifecycle_witness_sha256']==SHORT and r['helper_sha256']==helper('probe_punch_playback_v2.py')and
         r['actual_status_lifecycle_helper_sha256']==helper('punch_status_lifecycle_v2.py')and
         r['typed_environment_helper_sha256']==helper('punch_battle_stale_v2.py')and
         r['actual_native_staling_functions_untrapped']and not r['complete_native_gate']and
         not r['physical_victim_contact_complete']and
         tuple(len(r[k])for k in('constructors','body_rows','input_rows','rapid_rows'))==(12,270,20,2),
         'Actual same-source12/270/20/2 corrected-lifecycle playback required; old source drafts are not authority')
    identities(r['constructors'],('slot','facing'),{(s,f)for s in PUNCHES for f in(-1,1)},'full constructors')
    identities(r['body_rows'],('slot','facing','tick'),{(s,f,t)for s,p in PUNCHES.items()for f in(-1,1)for t in range(p['duration']+1)},'270 body')
    expected={(s,f,c)for s in('JAB_1','JAB_2')for f in(-1,1)for c in('fresh_A','held_A_only','wrong_fresh_mask','none')}
    expected|={('JAB_3',f,c)for f in(-1,1)for c in('tap_release_rapid_threshold','none')}
    identities(r['input_rows'],('slot','facing','control'),expected,'20 native input')
    for row in r['constructors']+r['input_rows']+r['rapid_rows']:
        for request in row['statuses']:require_record(request)
    need(all(math.isfinite(row['actual25_TRS_error'])and 0<=row['actual25_TRS_error']<=1e-4 for row in r['body_rows'])and
         {row['facing']for row in r['rapid_rows']}=={-1,1}and
         all(row['actual_native_wraps']>=2 and row['actual_PauseScript_event_source_retained']and
             row['ready_timer_queue_bits_never_fabricated']for row in r['rapid_rows']),
         'Unchanged native body bound and actual two-cycle rapid/ready behavior required')
    return r


def verify_contact(path,expected_sha):
    pin(CONTACT,'full A0C/stale24 stock0 contact');verify_source();play=verify_playback()
    need(expected_sha==CONTACT and sha(path)==CONTACT,'Actual full corrected contact RAW differs')
    r=read(path)
    need(r['schema']=='zangief-native-punch-A0C-stale24-contacts-v2'and r['pass_all']and
         r['complete_native_gate']and r['physical_victim_contact_complete']and r['prospective_only']and
         r['source_sha256']==OLD.SOURCE and r['source_export_sha256']==SOURCE_EXPORT and
         r['helper_sha256']==helper('probe_punch_contacts_v2.py')and r['actual_playback_sha256']==PLAYBACK and
         hashlib.sha256(r['actual_playback_RAW'].encode()).hexdigest()==PLAYBACK and json.loads(r['actual_playback_RAW'])==play and
         (len(r['contact_rows']),len(r['victim_rows']))==(138,48)and r['all43_unchanged'],
         'Actual138 surfaces/48 stock0 ONE-BOX victims after corrected full playback required')
    expected={(s,f,z,t)for s,p in PUNCHES.items()for f in(-1,1)for z in(.5,1.,2.)for t in range(p['duration']+1)
              if any(a<=t<b for a,b in p['windows'])}
    identities(r['contact_rows'],('slot','facing','Size','tick'),expected,'138 hand/Size')
    identities(r['victim_rows'],('slot','facing','pulse','control'),
        {(s,f,i,c)for s,p in PUNCHES.items()for f in(-1,1)for i in range(len(p['windows']))for c in('hit','miss','sweep')},'48 stock0 victims')
    for row in r['contact_rows']:
        require_record(row['actual_constructor'])
        need(math.isfinite(row['actual_native_hand_maximum_outside'])and row['actual_native_hand_maximum_outside']<=1e-4 and
             math.isfinite(row['actual_radius'])and row['actual_radius']>0,'Unchanged native point/surface/radius bound')
    for row in r['victim_rows']:
        hit=row['control']!='miss';damage=row['parsed_damage']if hit else 0
        need(row['actual_collision']==hit and row['actual_victim_queue']==[damage,damage]and row['actual_owner_damage']==damage and
             row['actual_hitlog_count']==int(hit)and row['actual_group0_nonstacking']and row['actual_native_player_stats_and_stale_queue']and
             row['native_empty_stale_environment']['region'][1]==24 and
             row['native_empty_stale_environment']['all_fields_initialized_by_native']and
             len(bytes.fromhex(row['actual_post_case_stale_record']))==24,
             'Real stock0 queue/group/stat/native-stale controls required; no own11 or knockback claim')
    return r
