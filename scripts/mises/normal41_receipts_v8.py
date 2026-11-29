"""Fail-closed corrected-A0C source/input/contact adoption receipt successor.

No native job, package mutation or positive full-contact pin is supplied here.
Callers must provide the literal SHA of the actual reviewed full receipt. The
five production approval pins remain owned by the separate closed contract.
"""
import hashlib
import json
import math
from pathlib import Path
import struct

from scripts.mises.attack_data import ATTACKS

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/mises/attacks-20261128'
SOURCE='b66a0414c8709150542c445c59379f83603b9de5f83e5d72e965843e029ac251'
RECORD='9fdc31bebc9b1301aa6705c0730fba7dadd6ce318fa3b10d3644185b6a34e6f2'
EXPORTER='2fadfba58b0b040ffb01dd57f658386aa95186a319c4ca008f01138bb06b5e24'
INPUT_FULL='1c35d46c92baa987c366f3dfc673ec0cb6f906ffa4e50ab83cbd0753f9190296'
SMOKE=None
SMOKE_REVIEW=None
SERIAL=CONTACT_FULL=None
STALE_WITNESS='2bc818e77d5aee8d4d919ad9159bd9b7799c405705d982edd76389fdd29dbe4f'
INPUT_SMOKE='fa0e9df1efd17d568962bec422f8d51913d006561a577befbfe4b12243e1f291'
def helper(name):return hashlib.sha256((ROOT/'scripts/mises'/name).read_bytes()).hexdigest()
INPUT_HELPER=helper('probe_normals_input_v5.py')
PLAYER=helper('normals_native_context_v3.py')
CONTACT_HELPER=helper('probe_normals_contacts_v8.py')
PHYSICAL='da1c8fb0fcb4a24abb42a98cdc5697807f3d49f1d34ec35ad0974c2a55986551'
LIFECYCLE=helper('normal_status_lifecycle.py')
STALE_ENVIRONMENT=helper('battle_stale_environment.py')
SOURCE_EXPORT='a5f27c08f82765dbcd5507c10f39d5897282ad7cadf8116356e31ce882b384dd'
FIELD_AUDIT='e27b24ba394e2a12b28a76bd6e4152f8564a219decba9026f8acfc433eaa6fd6'
ROM='b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97'
SIZE=1.0499999523162842
SCHEMA='mises-native-constructor-coupled-book-Size-own11-v8'
CONSTRUCTED=helper('constructed_normal_contacts.py')
IMPORT_PROVENANCE=BASE/'constructed-contact-final-css-preparation-v1/consumption-audit.json'
IMPORT_PROVENANCE_SHA='07f244f84f9c6d7b76817c94fe1dadb387fe7b647b4cce39469e9c5b72af1994'
EXECUTION_READY=BASE/'constructed-contact-final-css-ready-v1/readiness.json'
EXECUTION_READY_SHA='d3b5e91cc77a0462225c38baf70af6720e9e3ffd05e35d23d58529e0858bfd4d'
CSS_TRANSITION=ROOT/'artifacts/shared-css-transition-v2-20261129/transition.json'
CSS_TRANSITION_SHA='43e1b9b2169d128692f3adc4da39d2fe05d63a1073102f014dd59261b57cfe91'


def need(ok,message):
    if not ok:raise ValueError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def identities(rows,fields,expected,label):
    actual=[tuple(r[k]for k in fields)for r in rows]
    need(len(actual)==len(set(actual))==len(expected) and set(actual)==expected,'Complete unique actual row identities required: '+label)


def verify_source_receipt(path,raw):
    need(sha(path)==SOURCE_EXPORT,'Actual existing immutable source41 export required')
    r=read(path)
    need(r['schema']=='mises-actual-source17-complete41-export-v1' and r['pass_all'] and r['source_regenerated'] and
        r['source25_sha256']==SOURCE and r['normal_source_sha256']==RECORD and
        (r['native_clips'],r['registered_resources'],r['actual_source_quarter_poses'],r['actual_source_vertices'])==(17,19,1267,723) and
        r['geometry_support_body_book_pass'] and r['original7_native_and_model_RAW_exact'] and r['only264_Main_bytes_permitted'] and
        r['no_ignored_study_inputs_needed_for_canonical_regeneration'] and r['files41_RAW']==raw and len(raw)==41 and
        r['helper_sha256']==EXPORTER==sha(ROOT/'scripts/mises/export_normal_source.py') and
        r['installed'] is False and r['canonical_only_repeat_required_after_install_before_build'] and not r['GPU_or_live_gameplay_verified'],
        'Actual JSON-book-corrected source25/native17/full41/1267 export receipt required')
    need(set(r['maximum'])=={'source_packed','codec','source_foot','packed_foot','body_gap'} and
        all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=2 for v in r['maximum'].values()) and
        set(r['minimum'])=={'floor','active_book_margin'} and math.isfinite(r['minimum']['floor']) and
        math.isfinite(r['minimum']['active_book_margin']) and r['minimum']['floor']>=-2 and r['minimum']['active_book_margin']>=0,
        'Unchanged complete source/codec/feet/floor/body/book bounds required')
    return r


def verify_actual_short_chain():
    paths={
        BASE/'stale-combo-witness-v1/native-stale-combo-witness.json':STALE_WITNESS,
        BASE/'stale-combo-witness-v1/root-short-controls-review-v1.json':'efc7853018607d45460254f4e8ebf057d83bbb5d585138939eacec87b27c3288',
        BASE/'normal-stale24-input-smoke-v1/native-normals-input.json':INPUT_SMOKE,
        BASE/'normal-stale24-input-smoke-v1/root-nine-input-review-v1.json':'ad0224aa0fc7db796bddf7172dfb07c7a5dc8f8ea7bb800d2c3c69a2616e458c',
    }
    need(all(sha(p)==h for p,h in paths.items()),'Actual reviewed typed24 short and same-helper9 evidence changed')
    witness=read(BASE/'stale-combo-witness-v1/native-stale-combo-witness.json')
    smoke=read(BASE/'normal-stale24-input-smoke-v1/native-normals-input.json')
    need(witness['schema']=='mises-native-typed-stale-and-combo-tail-witness-v1'and witness['pass_all']
        and len(witness['stale_rows'])==4 and len(witness['combo_rows'])==3 and witness['all_native_staling_functions_untrapped']
        and witness['source_context_sha256']==PLAYER and witness['stale_environment_helper_sha256']==STALE_ENVIRONMENT
        and witness['status_lifecycle_sha256']==LIFECYCLE and not witness['complete_native_gate']
        and not witness['physical_contact_complete']and not witness['new_compiled_Files_verified'],
        'Actual4 stale/3 combo controls retain their narrow source scope')
    need(smoke['schema']=='mises-prospective-own7-native-input-constructors-v5-A0C-stale24'
        and smoke['pass_all']and smoke['phase']=='smoke'and len(smoke['input_rows'])==9
        and len(smoke['controlled_crouch_endpoint_rows'])==40
        and [r['action']for r in smoke['controlled_crouch_native_transitions']]==[0x1D,0x1E]
        and smoke['actual_stale_witness_sha256']==STALE_WITNESS and smoke['helper_sha256']==INPUT_HELPER
        and smoke['player_sha256']==PLAYER and smoke['true_A0C_lifecycle_verified']
        and smoke['typed_stale_environment_helper_sha256']==STALE_ENVIRONMENT
        and not smoke['complete_native_gate']and not smoke['physical_victim_contact_complete']
        and not smoke['new_compiled_File_verified'],'Actual same-helper9/40 smoke is not full input/contact approval')
    return witness,smoke


def verify_input_receipt(path,expected_sha=None):
    need(isinstance(INPUT_FULL,str) and len(INPUT_FULL)==64 and expected_sha==INPUT_FULL and sha(path)==INPUT_FULL,
        'Corrected-A0C full input positive pin is unset or changed; old5c is historical only')
    verify_actual_short_chain()
    r=read(path)
    need(r.get('actual_smoke_report_sha256')==INPUT_SMOKE,'Full input must consume the actual same-helper9 smoke')
    need(isinstance(STALE_WITNESS,str)and len(STALE_WITNESS)==64 and
        r['actual_stale_witness_sha256']==STALE_WITNESS and
        r['typed_stale_environment_helper_sha256']==STALE_ENVIRONMENT==helper('battle_stale_environment.py'),
        'Actual typed24 native initialization/staling/first combo-tail witness pin required')
    need(r['schema']=='mises-prospective-own7-native-input-constructors-v5-A0C-stale24' and r['phase']=='full' and r['pass_all'] and
        r['true_A0C_lifecycle_verified'] and r['field_audit_sha256']==FIELD_AUDIT and
        r['lifecycle_helper_sha256']==LIFECYCLE==helper('normal_status_lifecycle.py') and
        r['helper_sha256']==INPUT_HELPER==sha(ROOT/'scripts/mises/probe_normals_input_v5.py') and
        r['player_sha256']==PLAYER==sha(ROOT/'scripts/mises/normals_native_context_v3.py') and r['rom_sha256']==ROM and
        [len(r[k])for k in ('input_rows','body_rows','combo_rows','end_rows')]==[18,450,6,14] and
        r['actual_owned_book_faces']==48 and r['actual_default_Size']==SIZE and r['actual_two_predicate_tables_only'] and
        r['new_compiled_File_verified'] is False and r['installed'] is False and
        r['complete_native_gate'] is False and r['physical_victim_contact_complete'] is False,
        'Actual V5 typed24 input18/body450/combo6/finite14 scope required; broader gates stay false')
    identities(r['input_rows'],('facing','actual_status'),{(f,a)for f in (-1,1)for a in (0xBE,0xBF,0xC1,0xC2,0xC3,0xC4,0xC5,0xC7,0xC9)},'native inputs')
    from scripts.mises.normal_status_lifecycle import require_record
    for row in r['input_rows']:require_record(row['actual_constructor_request'])
    identities(r['body_rows'],('slot','facing','tick'),{(s,f,t)for s,spec in ATTACKS.items()for f in (-1,1)for t in range(spec['duration']+1)},'body/event windows')
    identities(r['end_rows'],('slot','facing'),{(s,f)for s in ATTACKS for f in (-1,1)},'finite endpoints')
    need(all(row['maximum_native25_error']<=1e-4 for row in (*r['input_rows'],*r['body_rows'])) and
        all(row['final_Wait_constructor_not_trapped'] and row['native_CrouchWait_constructor']==(row['slot']=='DTILT')for row in r['end_rows']),
        'Actual native pose and real owned CrouchWait endpoint requirements changed')
    need(len(r['actual_input_proof_pins'])==10,'Actual complete source/native input authority required')
    for p,h in r['actual_input_proof_pins'].items():need(sha(p)==h,'Actual source/native input archive changed: '+p)
    return r


def verify_contact_smoke():
    need(all(isinstance(pin,str)and len(pin)==64 for pin in(SMOKE,SMOKE_REVIEW)),
        'Actual constructor-coupled short3+3/root review pins unset; cold0/0 cannot qualify contact')
    path=BASE/'normal-constructed-contact-smoke-final-css-v2/native-normals-contacts.json'
    review=path.with_name('root-coupled-smoke-review-v2.json')
    need(sha(path)==SMOKE and sha(review)==SMOKE_REVIEW,'Actual coupled smoke/review changed')
    need(sha(IMPORT_PROVENANCE)==IMPORT_PROVENANCE_SHA and sha(EXECUTION_READY)==EXECUTION_READY_SHA
        and sha(CSS_TRANSITION)==CSS_TRANSITION_SHA,'Exact explicit current-import/final-CSS transition records required')
    r,v=read(path),read(review)
    need(r['schema']==SCHEMA and r['phase']=='smoke'and r['pass_all']
        and r['helper_sha256']==CONTACT_HELPER==helper('probe_normals_contacts_v8.py')
        and r['constructed_helper_sha256']==CONSTRUCTED==helper('constructed_normal_contacts.py')
        and r['player_sha256']==PLAYER and r['input_proof_sha256']==INPUT_FULL
        and r['actual_stale_witness_sha256']==STALE_WITNESS
        and r['field_audit_sha256']==FIELD_AUDIT and r['lifecycle_helper_sha256']==LIFECYCLE
        and r['typed_stale_environment_helper_sha256']==STALE_ENVIRONMENT
        and r['preserved_physical_helper_sha256']==PHYSICAL
        and [len(r[k])for k in('cold_component_startups','constructed_startups','surface_rows','victim_rows')]==[1,1,3,3]
        and (r['actual_cold_native_samples'],r['actual_native_constructor_calls'],r['actual_explicit_advances_to_first_active'])==(9,1,7)
        and r['actual_constructor_coupled_contact_tags_verified']and r['cold_component_only_not_physical_authority']
        and r['all_control_clones_independent']and r['all_original_startups_unchanged_after_each_control']
        and r['physical_contact_scope_complete']is False,
        'Actual coupled short/native tags/queue/independence required, not an old cold V6/V7 smoke')
    from scripts.mises.normal_status_lifecycle import require_record
    for row in r['constructed_startups'][0]['actual_constructor_requests']:require_record(row)
    need(v['schema']=='mises-root-actual-constructed-contact-smoke-final-css-review-v1'
        and v['accepted_for_full_constructed_contact_168_126']
        and v['actual_same_helper_smoke_sha256']==SMOKE and v['actual_full_input_sha256']==INPUT_FULL
        and v['full_constructed_contact_run_executed']is False
        and v['fresh_same_helper_smoke_executed']and v['actual_job_exit_code']==0
        and Path(v['actual_smoke_path']).resolve()==path.resolve()
        and v['actual_execution_readiness_sha256']==EXECUTION_READY_SHA
        and v['actual_consumption_audit_sha256']==IMPORT_PROVENANCE_SHA
        and v['actual_shared_css_transition_sha256']==CSS_TRANSITION_SHA
        and v['CSS_runtime_consumed']is False
        and v['newly_recorded_modules_are_current_provenance_only'],
        'Actual fresh same-V8 current-import smoke/root review required; oldd887 cannot substitute')
    return r



def own_descriptors(folder):
    folder=Path(folder);profile=read(folder/'profile.json');main=(folder/'main.bin').read_bytes();attr=profile['engine']['attribute_offset']
    result=[]
    for i in range(11):
        words=struct.unpack_from('>3i6f',main,attr+0x104+i*0x24)
        result.append(dict(joint=words[0],placement=words[1],grabbable=words[2],offset=list(words[3:6]),original_full_size=list(words[6:]),runtime_half_size=[x/2 for x in words[6:]]))
    return result


def verify_contact_receipt(path,expected_sha,folder):
    need(isinstance(CONTACT_FULL,str)and len(CONTACT_FULL)==64 and expected_sha==CONTACT_FULL and sha(path)==CONTACT_FULL,
        'Literal actual constructor-coupled full contact pin unset/changed; cold or smoke insufficient')
    smoke=verify_contact_smoke();r=read(path)
    need(r['schema']==SCHEMA and r['phase']=='full'and r['pass_all']and r['physical_contact_scope_complete']
        and r['helper_sha256']==CONTACT_HELPER and r['constructed_helper_sha256']==CONSTRUCTED
        and r['player_sha256']==PLAYER and r['preserved_physical_helper_sha256']==PHYSICAL
        and r['input_proof_sha256']==INPUT_FULL and r['actual_coupled_smoke_sha256']==SMOKE
        and r['actual_stale_witness_sha256']==STALE_WITNESS and r['field_audit_sha256']==FIELD_AUDIT
        and r['lifecycle_helper_sha256']==LIFECYCLE and r['typed_stale_environment_helper_sha256']==STALE_ENVIRONMENT
        and r['actual_input_pins']==smoke['actual_input_pins']and r['actual_events_sha256']==smoke['actual_events_sha256']
        and r['victim_attributes_sha256']==smoke['victim_attributes_sha256']
        and r['own_default_Size']==SIZE and r['actual_book_faces']==48
        and r['actual_constructor_coupled_contact_tags_verified']and r['cold_component_only_not_physical_authority']
        and r['all_control_clones_independent']and r['all_original_startups_unchanged_after_each_control']
        and (r['actual_cold_native_samples'],r['actual_native_constructor_calls'],r['actual_explicit_advances_to_first_active'],r['actual_independent_physical_controls'])==(480,54,396,126)
        and r['installed']is False and r['complete_native_gate']is False and r['new_compiled_File_verified']is False
        and r['native_fighter_or_GPU_qualified']is False and r['live_gameplay_verified']is False,
        'Actual separate cold42/480 plus real constructed42/native tags/168+126 required; no compiled/install acceptance')
    expected={(s,f,z)for s in ATTACKS for f in(-1,1)for z in(.5,1.,2.)}
    identities(r['cold_component_startups'],('slot','facing','Size'),expected,'separate42 cold body startups')
    identities(r['constructed_startups'],('slot','facing','Size'),expected,'actual42 constructed startups')
    from scripts.mises.constructed_normal_contacts import SCENARIOS
    from scripts.mises.normal_status_lifecycle import require_record
    for row in r['cold_component_startups']:
        need(row['actual_native_samples']==ATTACKS[row['slot']]['on']+1==len(row['samples'])
            and row['physical_stale_or_gameplay_acceptance']is False
            and all(s['actual_native25_error']<=1e-4 for s in row['samples']),
            'Every480 preserved cold body samples remain separate from physical authority')
    for row in r['constructed_startups']:
        slot=row['slot'];actions=([0xBE]if slot=='JAB_2'else[0x1D]if slot=='DTILT'else[])+[SCENARIOS[slot][1]]
        need([q['action']for q in row['actual_constructor_requests']]==actions
            and row['actual_constructor_calls']==len(actions)
            and row['actual_loaded0_clock']==0. and row['actual_final_postconstructor_clock']==1.
            and row['explicit_advance_calls_to_first_active']==ATTACKS[slot]['on']-1
            and row['maximum_post1_native25_error']<=1e-4 and row['no_pending_callback_or_tag_or_clock_supplied'],
            'Actual constructor prerequisites/native loaded0/post1/first-active advance records required')
        for q in row['actual_constructor_requests']:require_record(q)
    identities(r['surface_rows'],('slot','facing','Size','tick'),
        {(s,f,z,t)for s,spec in ATTACKS.items()for f in(-1,1)for z in(.5,1.,2.)for t in range(spec['on'],spec['off'])},'all168 constructed book surfaces')
    identities(r['victim_rows'],('slot','facing','Size','control'),
        {(s,f,z,c)for s in ATTACKS for f in(-1,1)for z in(.5,1.,2.)for c in('hit','miss','sweep')},'all126 constructed own11 controls')
    descriptors=own_descriptors(folder)
    need(all(row['own_full11_descriptors']==descriptors and row['native_hurtbox_copy_and_halving_executed']
        and row['intact_volumes_not_resized']and row['repeated_search_group0_once']for row in r['victim_rows'])
        and all(row['actual_book_surface_maximum_outside']<=1e-4 for row in r['surface_rows']),
        'Unchanged whole11 native descriptors/halving/group/book bounds required')
    for row in r['victim_rows']:
        before,after,tags=row['actual_empty_stale_before'],row['actual_stale_after'],row['actual_parsed_motion_tags']
        need((after==before)if row['control']=='miss'else(after['index']==1 and tags in after['entries']),
            'Actual parsed constructor tags must enqueue once on hit/sweep and stay unchanged on miss')
    return r

