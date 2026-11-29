"""Held V11 source-native chain and final CSS/process production context.

These are acceptance checks only. They never run native code, export, install,
invent resources or alter the five source75/install/repeat production gates.
"""
import ast
import json
from pathlib import Path
from scripts.rodman import crouch_contract as S

ROOT=Path(__file__).resolve().parents[2]
CHAIN=ROOT/'artifacts/rodman/crouch-motion-20261128/native-v11-reviewed-chain-v3.json'
CHAIN_PINS=dict(entry=None,smoke=None,full=None)
PROCESS_REGRESSION=ROOT/'artifacts/rodman/crouch-motion-20261128/production75-proposed-v3/process-regression-v3/process-regression.json'
PROCESS_REGRESSION_PIN=None
BUDGET=ROOT/'artifacts/rodman/crouch-motion-20261128/production75-v11-budget-v3.json'
BUDGET_PIN=None
CSS=ROOT/'artifacts/shared-css-transition-v2-20261129/transition.json'
CSS_PIN='43e1b9b2169d128692f3adc4da39d2fe05d63a1073102f014dd59261b57cfe91'
CSS_FILES={
 'character_appender.py':'22cea5a19ecf8643604184facde5886fc793ad0242768aa0739a2b927746b590',
 'smashremix_extra/smashremix/characterselect.py':'7624c80362bd3181ff3ed531fdea141df06fb3b49f2bc392463c4d1f54a0c3ca',
 'smashremix_overwrite/ExtraCharacterSelect.asm':'b00f5fc56da4890181683bc6a71bfee659fa98c6498cb44c27336e3c9876c4e6'}
EXPECTED_NATIVE={
 'scripts/rodman/probe_crouch_native75_v11.py':'b2b5e3f338630f53bab8465112aa69d61e56ef0263d3024f41e70bc8c18f06ad',
 'scripts/rodman/crouch_native_player_av_v11.py':'14d3e31f43bdcc5c48a4fe4ee0da2302867d2298d5aa99d2386ea20159031650',
 'scripts/rodman/crouch_native_lookup_v10.py':'1429ce479dcc939c6fc4ce764f4fa37b15965c4f3778ea83588f7e49d76c51ca',
 'scripts/rodman/crouch_av_service_v11.py':'3110ce4c152144c0c7d2385362bde63a2bdcbddcb3750aa8c8db6ae7bba0f7ab',
 'scripts/rodman/probe_crouch_entry20_v11.py':'1629170e2034a7def6620de7d08059a0dbf90c1c2d9c9f808d784d7a69edadd2',
 'scripts/rodman/crouch_battle_stale_v3.py':'79799ff98967036134c68e226e3c8a19c97adb70985ff31c635167833c768f9c',
 'scripts/rodman/crouch_native_lifecycle.py':'9c7403d4d4409a3160bb4100600fc7822ddfe5607ef3a227d1facddfda461192'}
FULL_COUNTS=dict(all20_actual_source_resources=60,retained_six_tilt_constructors=12,
 retained_tilt_body_input_endpoints=476,retained_tilt_hand_Size=144,retained_tilt_stock_victim_group=78,
 crouch_native_constructor_input_body_end_Wait=482,source_hand_Size_and_own11=258,
 all10_actual_display_and_hook=140,all10_native_physics_map=40)
SMOKE_COUNTS=dict(crouch_native_constructor_input_body_end_Wait=236,source_hand_Size_and_own11=7)


def need(ok,message):
    if not ok:raise ValueError(message)


def require_native_full(native,raw_sha):
    need(all(isinstance(h,str)and len(h)==64 for h in CHAIN_PINS.values()),
         'Actual fresh V11 entry40/smoke243/full1690 literal pins remain unset')
    authority=S.read(CHAIN)
    need(authority['schema']=='rodman-reviewed-native-v11-three-gate-chain-v3' and
         set(authority['files'])==set(CHAIN_PINS),'Exactly three reviewed actual V11 gates required')
    values={}
    for name,row in authority['files'].items():
        need(set(row)=={'path','sha256'} and row['sha256']==CHAIN_PINS[name] and
             S.sha(row['path'])==CHAIN_PINS[name],'Actual V11 chain changed: '+name)
        values[name]=S.read(row['path'])
    entry,smoke,full=(values[k]for k in('entry','smoke','full'))
    need(native==full and raw_sha==CHAIN_PINS['full'],'Embedded native proof must be the actual full V11 file')
    need(entry['schema']=='rodman-source20-native-entry-AV-effect13-stale24-v11' and entry['pass_all'] and
         len(entry['entry_rows'])==40 and len(entry['stale_rows'])==4 and len(entry['AV_negative_controls'])==3 and
         len(entry['effect_negative_controls'])==5 and len(entry['effect_contexts'])==20 and
         sum(len(r['requests'])for r in entry['effect_contexts'])==1 and
         all(r['actual_scratch_after']==r['actual_free_count_after']==0 and
             r['explicit_empty_headless_cosmetic_pool'] and not r['actual_effect_or_particle_residency_verified'] and
             not r['GPU_verified']for r in entry['effect_contexts']) and
         entry['source_export_sha256']==S.SOURCE_EXPORT and not entry['complete_native_gate'],
         'Complete fresh V11 entry/status/AV/effect/lookup scope required')
    for field,name in [('helper_sha256','probe_crouch_entry20_v11.py'),
        ('source_player_sha256','crouch_native_player_av_v11.py'),('AV_helper_sha256','crouch_av_service_v11.py'),
        ('typed_environment_helper_sha256','crouch_battle_stale_v3.py'),('lookup_helper_sha256','crouch_native_lookup_v10.py')]:
        need(entry[field]==EXPECTED_NATIVE['scripts/rodman/'+name],'Actual V11 entry helper changed')
    for value,phase,counts in((smoke,'smoke',SMOKE_COUNTS),(full,'full',FULL_COUNTS)):
        need(value['schema']=='rodman-source29-prospective-native75-AV-effect13-v11' and value['pass_all'] and
             value['phase']==phase and value['native_row_counts']==counts and
             all(len(value['groups'][name])==count for name,count in counts.items()) and
             value['source_export_sha256']==S.SOURCE_EXPORT and value['source_sha256']==S.SOURCE and
             value['actual_entry20_AV_witness_sha256']==value['actual_stale_witness_sha256']==CHAIN_PINS['entry'] and
             value['helper_sha256']==EXPECTED_NATIVE['scripts/rodman/probe_crouch_native75_v11.py'] and
             all(value['frozen_helpers'].get(name)==h for name,h in EXPECTED_NATIVE.items()) and
             not value['actual_new_compiled23_Files_verified'],'Actual same-helper fresh V11 source scope required')
    need(smoke['frozen_helpers']==full['frozen_helpers'] and not smoke['complete_native_gate'] and
         full['complete_native_gate'] and full['physical_victim_contact_complete'] and
         full['all_new_tilt_and_crouch_bindings_executed'] and
         S.digest(full['actual_smoke_RAW'].encode())==full['actual_smoke_sha256']==CHAIN_PINS['smoke'] and
         json.loads(full['actual_smoke_RAW'])==smoke,'Fresh V11 smoke/full chain cannot use old or partial rows')
    need(all(S.sha(ROOT/name)==h for name,h in EXPECTED_NATIVE.items()),'Executed V11 producer bytes changed')
    return full


def css_context():
    need(S.sha(CSS)==CSS_PIN and all(S.sha(ROOT/n)==h for n,h in CSS_FILES.items()),
         'Final356546b CSS/appender/module/ASM transition changed')
    return dict(capsule_sha256=CSS_PIN,required_working_RAW=CSS_FILES)


def require_process(candidate):
    need(PROCESS_REGRESSION_PIN is not None and S.sha(PROCESS_REGRESSION)==PROCESS_REGRESSION_PIN,
         'Actual owned-process six-case regression pin remains unset')
    value=S.read(PROCESS_REGRESSION)
    need(value['schema']=='rodman-real-owned-process-cleanup-regression-v1' and value['pass_all'] and
         value['candidate_sha256']==S.sha(candidate) and len(value['cases'])==6 and
         len({r['name']for r in value['cases']})==6 and all(r['pass_all']for r in value['cases']) and
         value['separate_sentinel_closed_normally'] and value['only_candidate_step_AST_executed'],
         'Actual unchanged-candidate process cleanup evidence required, not native/build credit')
    return value


def require_budget():
    need(BUDGET_PIN is not None and S.sha(BUDGET)==BUDGET_PIN,
         'Actual V11-derived reviewed production runtime budget remains unset')
    value=S.read(BUDGET)
    need(value['schema']=='rodman-reviewed-V11-production75-runtime-budget-v3' and value['root_reviewed'] and
         value['native_gate_sha256']==CHAIN_PINS and value['full_captured9_seconds']==9000 and
         value['same_capture_smoke_seconds']==1800 and value['legacy_six_seconds']==2400 and
         value['public_wrapper_seconds']==21600 and value['no_rows_or_queries_trimmed'],
         'Exact reviewed finite phase budgets required')
    for row in value['timing_evidence'].values():
        need(S.sha(row['path'])==row['sha256'],'Actual phase timing evidence changed')
    need(set(value['timing_evidence'])=={'V11_full1690','V11_fresh243','baseline_actual_six'},
         'Actual V11 and historical six-case timing sources required')
    full,smoke,legacy=(value['timing_evidence'][n]['seconds']for n in('V11_full1690','V11_fresh243','baseline_actual_six'))
    need(all(type(t)in(int,float)and 0<t<9000 for t in(full,smoke,legacy)) and
         9000>=2*(full+smoke+legacy) and 2400>=2*legacy and 1800>=2*smoke,
         'Proposed caps do not cover actual evidence; review a new explicit budget instead of trimming')
    return value
