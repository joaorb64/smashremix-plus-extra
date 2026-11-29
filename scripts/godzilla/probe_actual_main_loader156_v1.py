"""Prepared full156 player study using the actual emitted own32 Main.

The own28 control and complete per-tick player/NULL/independent-reader checks
remain exact. Only own32 construction reaches the real90-request Main and its
six actual captured dependencies. Prior loader12 success is a prerequisite,
not a replacement for this fresh unexecuted bridge.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import struct
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import numpy as np
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.godzilla.alias_setup import (
    BANK_SHA,EMITTED_SHA,EXPANDED_SHA,CONSTRUCTOR_SHA,ROM_SHA,MAIN_SHA,ALIAS_SOURCE,
    prospective_fighter,masks,ORIGINAL_LOCKS,sha,original_projection)
from scripts.godzilla.constructor_loader_fixture_v2 import (
    LoaderRom,literal_proof,install,state,projection,alias_null,pointers,TRS,O,FP,need)
from scripts.godzilla.probe_alias_bank_native import zero_branch,FILE0_SHA
from scripts.godzilla.constructor_fixture_v3 import ENTRIES
from scripts.godzilla.alias_setup_v2 import graph_policy
from scripts.godzilla import probe_actual_main_constructor_v1 as A
from scripts.godzilla import actual_main_loader_fixture_v1 as X
from scripts.rodman.kit_native_fixture import fault_context

SETUP_PROBE='9e0e97a31f7108b30553cff8ddc1b802bde834a995578542f9dab6f084a63296'
SETUP_POLICY='12961358fe3e45baa18e47d292f355728fe5a782785a68eebe4f492cee5b95b1'
ORIGINAL_SETUP_POLICY='45628b47190cc4e7231d79921c6913013b59b1738769b1b2887174bcf0d171d8'
SETUP_PROOF_SHA256='7ec14c591a9fe7d2f1f6b2ed570a2d4c295e44bacb54ed7f40a23d20c6a803ae'
SETUP_ROOT_REVIEW_SHA256='144b8907f9bee05308d9cc61228f4f0ad3eb024c7c60d9dcdfa3d466f741bdc0'
SMOKE_FILES=(0x1C7,0x756,0x9C0,0x9C3,0x9C6,0xA0E,0xA2C,0xA35,0xA4B,0xA78,0xA84,0xA85)


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def require_setup(path,expected,review_path,review_sha):
    """Read the exact producer schema, without inventing prospective success."""
    need(isinstance(SETUP_PROOF_SHA256,str) and isinstance(SETUP_ROOT_REVIEW_SHA256,str) and
         expected==SETUP_PROOF_SHA256 and review_sha==SETUP_ROOT_REVIEW_SHA256 and
         re.fullmatch('[0-9a-f]{64}',expected or '')is not None and sha(path)==expected and sha(review_path)==review_sha,
         'Explicit actual reviewed setup132 receipt SHA required; prospective positive pins are unset')
    p=read(path)
    need(p['schema']=='godzilla-own32-real-constructor-setup-lock-hidden11-study-v2'and
         p['pass_bounded_setup']and p['actual_constructor_cases']==4 and p['actual_paired_transition_rows']==66 and
         p['actual_constructor_transition_executions']==132 and p['actual_four_aliases_constructed']and
         p['original28_state_projection_bit_exact']and p['alias_setup_enabled_animlock_unchanged']and
         not p['installed']and not p['source_Main_written']and not p['functional_fighter_qualified']and
         p['actual_constructor_prerequisite_sha256']==CONSTRUCTOR_SHA and p['helper_sha256']==SETUP_PROBE and
         p['policy_helper_sha256']==SETUP_POLICY and p['original_policy_helper_sha256']==ORIGINAL_SETUP_POLICY and
         p['all66_paired_rows_saved_before_validation'] and
         p['all132_transition_executions_pre_and_post_match_actual_descriptor_hidden_policy'],
         'Actual same-policy132 V2 producer fields required')
    need(sha(ROOT/'scripts/godzilla/probe_alias_setup_v2.py')==SETUP_PROBE and
         sha(ROOT/'scripts/godzilla/alias_setup_v2.py')==SETUP_POLICY and
         sha(ROOT/'scripts/godzilla/alias_setup.py')==ORIGINAL_SETUP_POLICY,
         'Frozen actual V2 producer/reader/original setup policy changed')
    review=read(review_path)
    need(review['schema']=='godzilla-alias-setup-v2-root-review-v1' and
         review['accepted_for_constructor_loader12_preparation'] is True and
         review['actual_setup132_sha256']==expected and review['setup_producer_sha256']==SETUP_PROBE and
         review['graph_reader_sha256']==SETUP_POLICY and
         (review['actual_constructor_cases'],review['actual_paired_transition_rows'],review['actual_transition_executions'])==(4,66,132) and
         review['original28_projection_exact'] is True and review['no_native_display_or_functional_acceptance'] is True,
         'Actual reviewed positive V2 setup132 boundary required')
    need(set(p['cases'])=={'detail1','detail2'}and len(p['actual_all11_motion_flag_classes'])==11,'Actual paired high/low11 setup cases required')
    for detail in (1,2):
        case=p['cases']['detail'+str(detail)]
        need(case['detail']==detail and len(case['transitions'])==33 and
             all(row['validation_complete'] is True for row in case['transitions']) and
             all(case['actual_native_entry_counts'][n]>0 for n in ('setup_parts','SetAnimLocks','ClearAnimLocks','native_hidden_create','native_hidden_reparent_TransN','native_hidden_eject','native_matrix')),
             'Actual original constructor/lock/hidden native paths missing')
    for name,h in p['actual_input_RAW_sha256'].items():need(sha(name)==h,'Pinned setup132 input changed: '+name)
    return p


def prepared_model(donor,emitted):
    manifest=read(donor/'manifest.json');files=manifest['fighter_files']
    need(sha(donor/'manifest.json')=='3f98cadd9e4f0cc21f52ae814e8b41eae229a98b17a22eabf58c2187c0751279'and
         sha(donor/files['main'])==MAIN_SHA,'Actual matched donor metadata/Main required')
    fighter=MF.load(donor/files['main'],donor/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
    raw=(emitted/'character-cache-study.bin').read_bytes();proof=read(emitted/'emitted-cache-context.json');need(sha(emitted/'emitted-cache-context.json')==EMITTED_SHA and sha(emitted/'character-cache-study.bin')==proof['character_sha256']and proof['pass_all']and proof['actual_decoded_faces']==600,'Actual immutable emitted source600 model required')
    desc=proof['actual_DObjDesc'];relocations=MF.chain(raw,files['char_int_head']);character=bytearray(raw);descriptors=bytearray(raw[desc:desc+32*44+4]);base=0x81400000
    need(len(descriptors)==32*44+4 and struct.unpack_from('>I',descriptors,32*44)[0]==MF.DOBJDESC_END,'Actual own32 complete descriptor/sentinel required')
    for field,target in relocations.items():struct.pack_into('>I',character,field,base+target)
    for i in range(32):
        field=desc+44*i+4;need(field in relocations,'Actual own descriptor-pair relocation missing');struct.pack_into('>I',descriptors,44*i+4,base+relocations[field])
    joints=MF.read_skeleton(raw,relocations,desc);need(len(joints)==32,'Actual own32 joints required')
    own28=copy.deepcopy(fighter);own28.details['hi']['joints']=copy.deepcopy(joints[:28]);own32,policy=prospective_fighter(fighter);own32.details['hi']['joints']=copy.deepcopy(joints)
    need(masks(own28)['animlock']==masks(own32)['animlock']==ORIGINAL_LOCKS,'Original six native lock bits must remain exact')
    old_desc=bytes(descriptors[:28*44])+MF.DOBJDESC_END.to_bytes(4,'big')
    return own28,own32,old_desc,bytes(descriptors),bytes(character),policy


def initial_projection(value):
    return original_projection(dict(value,nodes={int(g):r for g,r in value['nodes'].items()}))


ACTUAL_CTOR='b10d0169a11bd0a4f507aec5bece8eec1cfa14afba21bb102dd496fea1ead492'
ACTUAL_CTOR_REVIEW='13d9483d278e58f73a364146dc55e6acc3cf39326146a728a40158ab69736062'
ACTUAL_CTOR_HELPER='4418ab9a1ee1f6535d2562d7bdde36dd6e3bdf688975b4d2c3119dca82959773'
ACTUAL_EMISSION='7bcf2fcc39790dcbecf084b102460f5da62a437519a839276aa2f541c8e49e63'
ACTUAL_MAIN_LOADER_POSITIVE=None
ACTUAL_MAIN_LOADER12_POSITIVE=None
ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE=None
LOADER12_PRODUCER='3b2a58d9f9870de651099497a4070d10d51b9714a6cdd9a4d063718c5ae0d727'
REFERENCE_LOADER='038913f9190cc9079583af2ccc9064da969bb950dbb5e3a90abf54fbd7396645'
REFERENCE_LOADER_REVIEW='c547b09020cced6bdb040e33d2536e0a3240e12beebc2d104684ac08af2e7e3e'


def actual_main_context(a):
    need(sha(a.reference_loader_proof)==REFERENCE_LOADER and sha(a.reference_loader_root_review)==REFERENCE_LOADER_REVIEW,
         'Actual reviewed synthetic-context loader12 prerequisite required, not actualMain acceptance')
    reference=read(a.reference_loader_proof)
    need(reference['schema']=='godzilla-real-constructor-loader12-high-low-v2' and reference['pass_bounded_loader12'] and
         reference['actual_12_Files']==12 and reference['actual_paired_high_low_cases']==24 and reference['actual_paired_integer_samples']==1256 and
         not reference['full156_passed'] and not reference['functional_fighter_qualified'],
         'Actual prior paired12/1256 scope required')
    need(sha(a.main_constructor_proof)==ACTUAL_CTOR and sha(a.main_constructor_root_review)==ACTUAL_CTOR_REVIEW and
         sha(ROOT/'scripts/godzilla/probe_actual_main_constructor_v1.py')==ACTUAL_CTOR_HELPER,
         'Actual reviewed emitted-Main constructor/helper proof required')
    ctor=read(a.main_constructor_proof);review=read(a.main_constructor_root_review)
    need(ctor['schema']=='godzilla-actual-Main-native-constructor-hidden66-v1' and ctor['pass_actual_Main_constructor'] and
         ctor['actual_constructor_cases']==2 and ctor['actual_hidden_transition_executions']==66 and
         ctor['helper_sha256']==ACTUAL_CTOR_HELPER and ctor['actual_Main_emission_sha256']==ACTUAL_EMISSION and
         ctor['actual_original_projection_bit_exact_to_setup132'] and not ctor['installed'] and
         not ctor['actual_FigaTree_loader_player_executed'] and not ctor['functional_fighter_qualified'],
         'Actual Main constructor66 is preparation for a fresh loader, not loader acceptance')
    need(review['schema']=='godzilla-actual-Main-hidden66-root-review-v1' and
         review['accepted_for_actual_Main_loader_and_default_draw_preparation'] and
         review['actual_constructor_sha256']==ACTUAL_CTOR and review['actual_Main_emission_sha256']==ACTUAL_EMISSION and
         review['actual_saved_graphs_compared']==134 and review['actual_two_initial_and132_transition_snapshots_entirely_equal_source_setup'] and
         review['actual_Main_COMMON_descriptor_auxiliary_arrays_not_overridden'] and
         not review['full156_loader_moving_draw_heap_functional_GPU_accepted'],
         'Actual134 complete snapshot root review required')
    inputs={str(q.resolve()):sha(q)for q in (a.main_constructor_proof,a.main_constructor_root_review,a.candidate_dir/'actual-main-model.json',a.reference_loader_proof,a.reference_loader_root_review)}
    for path,h in ctor['actual_input_RAW_sha256'].items():need(sha(path)==h,'Actual constructor input changed: '+path);inputs[path]=h
    proof=read(a.candidate_dir/'actual-main-model.json');need(sha(a.candidate_dir/'actual-main-model.json')==ACTUAL_EMISSION and
        proof['pass_emission'] and proof['schema']=='godzilla-actual-Main-own32-containers-v1' and proof['actual_total_requests']==90 and
        not proof['installed'] and not proof['functional_fighter_qualified'],'Actual uninstalled real Main candidate required')
    candidate=proof['candidate'];manifest=read(a.donor_dir/'manifest.json')
    need(sha(a.donor_dir/'manifest.json')==A.E.MANIFEST_SHA,'Actual donor metadata changed')
    for key in ('main','character','main_reqlist'):
        need(sha(candidate[key])==candidate[key+'_sha256'],'Actual candidate byte changed: '+key);inputs[candidate[key]]=candidate[key+'_sha256']
    fighter,attrs=A.E.validate_pair(candidate['main'],candidate['character'],candidate['main_internal_head'],candidate['main_external_head'],candidate['character_internal_head'],manifest)
    requests=Path(candidate['main_reqlist']).read_text().splitlines();need(requests[-1]=='END OF FILE','Actual request terminator required');requests=requests[:-1]
    resources={}
    for key,row in proof['actual_captured_dependencies'].items():
        need(sha(row['path'])==row['sha256'],'Actual captured dependency changed: '+key);inputs[row['path']]=row['sha256']
        resources[int(key)]=dict(data=Path(row['path']).read_bytes(),internal_head=row['internal_head'],external_head=row['external_head'],requests=row['requests'])
    need(len(resources)==6 and len(requests)==90,'Actual full constructor resource/request closure required')
    return fighter,requests,resources,inputs


def require_actual12(a):
    need(isinstance(ACTUAL_MAIN_LOADER12_POSITIVE,str) and isinstance(ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE,str) and
         re.fullmatch('[0-9a-f]{64}',ACTUAL_MAIN_LOADER12_POSITIVE or '') is not None and
         re.fullmatch('[0-9a-f]{64}',ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE or '') is not None and
         sha(a.actual_main_loader12_proof)==ACTUAL_MAIN_LOADER12_POSITIVE and
         sha(a.actual_main_loader12_root_review)==ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE and
         sha(ROOT/'scripts/godzilla/probe_actual_main_loader12_v1.py')==LOADER12_PRODUCER,
         'Future actual reviewed real-Main loader12 pins are unset; prior synthetic loader12 is insufficient')
    r=read(a.actual_main_loader12_proof);review=read(a.actual_main_loader12_root_review)
    need(r['schema']=='godzilla-actual-Main-constructor-loader12-high-low-v1' and r['pass_bounded_loader12'] and
         r['actual_12_Files']==12 and r['actual_paired_high_low_cases']==24 and r['actual_paired_integer_samples']==1256 and
         r['actual_Main_emission_sha256']==ACTUAL_EMISSION and r['actual_Main_constructor_sha256']==ACTUAL_CTOR and
         r['actual_candidate_Main_commonparts_descriptors_auxiliaries_not_overridden'] and r['actual_six_dependencies_mapped'] and
         r['helper_sha256']==LOADER12_PRODUCER and not r['full156_passed'] and not r['installed'] and
         not r['functional_fighter_qualified'] and len(r['resources'])==24 and
         all(row['all_original_native_state_bit_exact'] and row['alias_rest_inactive_no_AObjs'] and row['maximum_independent_reader_error']<=1e-4 for row in r['resources'].values()),
         'Actual complete real-Main12/24/1256 receipt required before full156')
    need(review['schema']=='godzilla-actual-Main-loader12-root-review-v1' and review['accepted_for_actual_Main_full156'] and
         review['actual_loader12_sha256']==ACTUAL_MAIN_LOADER12_POSITIVE and review['actual_Main_emission_sha256']==ACTUAL_EMISSION and
         review['actual_constructor_sha256']==ACTUAL_CTOR and review['all24_trace_hashes_and_original_TRS_bit_exact'] and
         review['all_current_and_archived_helpers_and_inputs_after_exact'] and
         not review['full156_or_display_or_heap_functional_GPU_qualified'],
         'Future actual root review is required; no proposed success is accepted')
    return {str(q.resolve()):sha(q)for q in (a.actual_main_loader12_proof,a.actual_main_loader12_root_review)}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir','bank-dir','expanded-dir','emitted-study','setup-proof','file-zero-proof','rom','output-dir','candidate-dir','main-constructor-proof','main-constructor-root-review','reference-loader-proof','reference-loader-root-review','actual-main-loader12-proof','actual-main-loader12-root-review'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--setup-proof-sha256',required=True);p.add_argument('--setup-root-review',type=Path,required=True);p.add_argument('--setup-root-review-sha256',required=True);a=p.parse_args();prior_actual12=require_actual12(a);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='godzilla-actual-Main-constructor-loader156-high-low-v1',pass_bounded_loader12=False,full156_passed=False,installed=False,actual_native_display_executed=False,functional_fighter_qualified=False,resources={})
    start=time.monotonic();old_cpu=new_cpu=None
    def save():(out/'native-constructor-loader.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        setup=require_setup(a.setup_proof,a.setup_proof_sha256,a.setup_root_review,a.setup_root_review_sha256);bank_path=a.bank_dir/'native-axis-bank.json';expanded_path=a.expanded_dir/'render-alias-bank.json';bank=read(bank_path);expanded=read(expanded_path)
        need(sha(bank_path)==BANK_SHA and bank['pass_all']and bank['actual_retargeted_nonzero_Files']==156 and sha(expanded_path)==EXPANDED_SHA and expanded['pass_all']and expanded['all156_original_program_control_RATE_LOOP_and_parser_order_static_parity'],'Actual complete V5/static156 expansion required')
        need(sha(a.rom)==ROM_SHA and sha(a.file_zero_proof)==FILE0_SHA==bank['actual_File0_engine_proof_sha256'],'Actual unchanged native capture/File0 proof required')
        own28,own32,d28,d32,character,policy=prepared_model(a.donor_dir,a.emitted_study);rom=LoaderRom(a.rom)
        own32,actual_requests,actual_resources,actual_inputs=actual_main_context(a)
        result.update(actual_Main_emission_sha256=ACTUAL_EMISSION,actual_Main_constructor_sha256=ACTUAL_CTOR,actual_Main_constructor_root_review_sha256=ACTUAL_CTOR_REVIEW,actual_candidate_Main_commonparts_descriptors_auxiliaries_not_overridden=True,actual_six_dependencies_mapped=True)
        graph28,graph32=graph_policy(own28,d32),graph_policy(own32,d32)
        result.update(actual_setup132_sha256=a.setup_proof_sha256,actual_setup_root_review_sha256=a.setup_root_review_sha256,actual_graph_policy28=graph28,actual_graph_policy32=graph32,actual_bank156_sha256=BANK_SHA,actual_static_NULL32_bank_sha256=EXPANDED_SHA,actual_emitted600_sha256=EMITTED_SHA,actual_ROM_sha256=ROM_SHA,actual_literal_and_AObj_native_code=literal_proof(rom),prospective_policy=policy,actual_File0_branch=zero_branch(rom,read(a.file_zero_proof)))
        all_rows=[(k,r)for k,r in bank['resources'].items()if 'binary'in r];selected={}
        for k,r in sorted(all_rows,key=lambda t:t[1]['decoded_frames']):selected.setdefault(r['flags'],k)
        rows=list(all_rows)
        need(len(rows)==156 and len({r['original_File']for k,r in rows})==156 and set(SMOKE_FILES)<={r['original_File']for k,r in rows} and len({r['flags']for k,r in rows})==11,'All156 distinct actual Files including all11 flags and wide A84/A85 required')
        inputs={str(p.resolve()):sha(p)for p in(a.setup_proof,a.setup_root_review,bank_path,expanded_path,a.emitted_study/'emitted-cache-context.json',a.emitted_study/'character-cache-study.bin',a.file_zero_proof,a.rom)}
        for k,r in all_rows:
            for q,h in ((Path(r['binary']),r['binary_sha256']),(Path(expanded['resources'][k]['binary']),expanded['resources'][k]['binary_sha256'])):need(sha(q)==h,'Actual original/expanded program changed: '+k);inputs[str(q)]=h
        inputs.update(actual_inputs);inputs.update(prior_actual12)
        (out/'traces').mkdir();samples=0
        for key,row in rows:
            target=expanded['resources'][key];binary=Path(row['binary']).read_bytes();new_binary=Path(target['binary']).read_bytes();duration=2*row['decoded_frames']+3
            for detail in (1,2):
                result['active_pair']=dict(resource=key,original_File=row['original_File'],flags=row['flags'],detail=detail,native_samples_required=duration)
                save()
                old_cpu,lp,la,li=install(rom,own28,d28,character,detail,binary,row['internal_head'],row['flags'],policy=graph28)
                new_cpu,rp,ra,ri=X.install(rom,own32,d32,character,detail,new_binary,target['internal_head'],row['flags'],policy=graph32,requests=actual_requests,resources=actual_resources)
                actual_setup=setup['cases']['detail'+str(detail)]
                need(initial_projection(li['initial_constructor'])==initial_projection(actual_setup['original28_initial'])and initial_projection(ri['initial_constructor'])==initial_projection(actual_setup['initial']),'Actual original/new constructor states differ from setup132 proof')
                order=li['pre_load_parser_order'];new_order=ri['pre_load_parser_order']
                need([g for g in new_order if g not in ALIAS_SOURCE]==order and len(new_order)==len(order)+4 and order==FT.joint_order(own28,row['flags'])and new_order==FT.joint_order(own32,row['flags']),'Actual allocated hidden/root parser membership differs from independent reader/static expansion')
                array,ptrs=FT.pointer_array(binary,row['internal_head']);expected={g:(MF.simulate_anim(binary,ptrs,offset,duration)[0]if row['flags']&8 else FT.simulate16(binary,offset,duration)[0])for g,offset in zip(order,array)if offset is not None}
                ps=pointers(old_cpu,lp);current={g:dict(zip(JA.EDITABLE,[old_cpu.float_at(ps[g]+off)for off in TRS]))for g in ps}
                # Reader state must start from descriptor reset before the first
                # native player, so unspecified channels cannot copy a wrong
                # first-player result from the implementation under review.
                for g in current:current[g]=dict(zip(JA.EDITABLE,[struct.unpack('>f',w.to_bytes(4,'big'))[0]for w in li['loaded_before_first_player']['graph']['nodes'][g]['local_TRS_words']]))
                left_trace=[];right_trace=[];clocks=[];maximum=0.;null_reads=0
                for tick in range(duration):
                    if tick:
                        old_cpu.run(0x800E07D4,a0=O,limit=700000);new_cpu.run(0x800E07D4,a0=O,limit=700000)
                    left=state(old_cpu,lp,la,policy=graph28);right=state(new_cpu,rp,ra,delta=16,policy=graph32)
                    need(projection(left)==projection(right),'Actual original native TRS/program/clock/flags/locks/matrix/graph differs: '+str((key,detail,tick)))
                    alias_null(new_cpu,rp,ra,ri['alias_descriptor_rest_TRS'],ri['alias_initial_inactive_clock_words'])
                    ps=pointers(old_cpu,lp)
                    for g,sequence in expected.items():
                        current[g].update({JA.NAMES[k]:v for k,v in sequence[tick].items()if k!=3});actual=[old_cpu.float_at(ps[g]+off)for off in TRS];wanted=[current[g][name]for name in JA.EDITABLE];error=max(abs(a-b)for a,b in zip(actual,wanted));maximum=max(maximum,error)
                        need(error<=1e-4,'Actual native source program differs from independent existing reader: '+str((key,detail,tick,g,error)))
                    for g in ri['actual_parser_NULL_games']:
                        node=pointers(new_cpu,rp)[g];need(new_cpu.read(node+0x74)==0xFF7FFFFF and not new_cpu.read(new_cpu.read(node+0x84)+0xE,1),'Actual NULL program became active')
                        need([new_cpu.read(node+off)for off in TRS]==ri['loaded_before_first_player']['graph']['nodes'][g]['local_TRS_words'],'Native NULL program changed real neutral-reset rest TRS')
                        if g in ALIAS_SOURCE:null_reads+=1
                    left_trace.append([left['graph']['nodes'][g]['local_TRS_words']for g in left['graph']['present_game_joints']]);right_trace.append([right['graph']['nodes'][g]['local_TRS_words']for g in left['graph']['present_game_joints']]);clocks.append(left['GObj_frame_word'])
                trace=out/'traces'/(key+'-detail'+str(detail)+'.npz');np.savez_compressed(trace,old_TRS=np.asarray(left_trace,np.uint32),new_original_TRS=np.asarray(right_trace,np.uint32),GObj_clock=np.asarray(clocks,np.uint32),game_order=np.asarray(left['graph']['present_game_joints']))
                result['resources'][key+'-detail'+str(detail)]=dict(original_File=row['original_File'],flags=row['flags'],detail=detail,native_samples=duration,initial_native_constructor28=li['initial_constructor'],initial_native_constructor32=ri['initial_constructor'],actual_pre_loader28=li['pre_loader'],actual_pre_loader32=ri['pre_loader'],actual_parser_order28=order,actual_parser_order32=new_order,actual_graph_validation28=li['actual_descriptor_hidden_graph_validation'],actual_graph_validation32=ri['actual_descriptor_hidden_graph_validation'],actual_post_player_final28=left,actual_post_player_final32=right,maximum_independent_reader_error=maximum,alias_NULL_sample_checks=null_reads,all_original_native_state_bit_exact=True,alias_rest_inactive_no_AObjs=True,trace_sha256=sha(trace),actual_native_entry_counts28={k:old_cpu.native_entries[v]for k,v in ENTRIES.items()},actual_native_entry_counts32={k:new_cpu.native_entries[v]for k,v in ENTRIES.items()},actual_pool_counts28=dict(lp.counts),actual_pool_counts32=dict(rp.counts),actual_native_AObj_allocations28=la.allocations,actual_native_AObj_allocations32=ra.allocations)
                samples+=duration;save();print(json.dumps(dict(completed_pairs=len(result['resources']),File=row['original_File'],detail=detail,samples=duration)),flush=True)
        need(len(result['resources'])==312 and samples==29884 and all(sha(p)==h for p,h in inputs.items()),'Complete156 high/low pairs and29884 paired samples with immutable actual inputs required')
        result.update(pass_bounded_loader12=False,pass_full156_loader=True,full156_passed=True,actual_native_constructor_executed=True,actual_FigaTree_loader_player_executed=True,actual_156_Files=156,actual_11_flag_classes=sorted({r['flags']for k,r in rows}),actual_paired_high_low_cases=312,actual_paired_integer_samples=samples,actual_input_RAW_sha256=inputs,helper_sha256=sha(__file__),fixture_sha256=sha(ROOT/'scripts/godzilla/actual_main_loader_fixture_v1.py'),preserved_graph_fixture_sha256=sha(ROOT/'scripts/godzilla/constructor_loader_fixture_v2.py'),original_native_fixture_sha256=sha(ROOT/'scripts/godzilla/constructor_loader_fixture.py'),all_native_samples_full_descriptor_hidden_graph_guarded=True,elapsed_seconds=time.monotonic()-start,
            boundaries=['Actual parts constructor/hidden/locks then native loader and ordinary player; full MakeFighter/resource heap lookup is not executed',
                'Only finite DObj/XObj/AObj allocate/free services; native FTParts/AObj initialize/link, parser/TRS/matrix/angle/clock instructions execute',
                'Four private setup bits only; original six locks and11 flags unchanged, original helpers may be absent, TransN parenting is native',
                'Every initial/pre-loader/post-detach/player graph matches actual descriptor and hidden rules with all reciprocal links; no static32 table',
                'Actual emitted own32 Main COMMON/descriptor/auxiliary arrays and six real captured dependencies are used; default/electric drawing remains unqualified',
                'Four aliases stay trueNULL inactive/rest without AObjs; native alias TRS copying and drawing are separate unexecuted gates',
                'Full156 integer loader/player parity is not fractional600 moving surfaces, display/cache visibility, source export, package installation, heap/GPU or functional fighter acceptance'])
        save();print(json.dumps(dict(pass_full156_loader=True,Files=156,high_low_pairs=312,paired_samples=samples,full156=True)))
    except BaseException as error:
        failed=getattr(error,'actual_constructor_cpu',None)
        result['exception']=traceback.format_exc()
        for name in ('actual_loader_graph_observation','actual_loader_install_observation'):
            if hasattr(error,name):result[name]=getattr(error,name)
        for name,c in [('old28',old_cpu),('new32',new_cpu),('install',failed)]:
            if c is not None:result[name+'_fault_context']=fault_context(c,'actual-constructor loader12')
        result['elapsed_seconds']=time.monotonic()-start;save();raise


if __name__=='__main__':main()
