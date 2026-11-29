"""Real emitted Main/character constructor and hidden transitions; no overrides.

Only finite native pool services and faithful captured resource relocation are
supplied. No synthetic COMMON/DESC/material/costume arrays, forced nodes/modes,
native instruction result, File player, display or functional-fighter claim.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.godzilla import emit_alias_main_v1 as E
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.godzilla.constructor_loader_fixture import LoaderRom,literal_proof
from scripts.godzilla import probe_constructor_loader_v2 as L
from scripts.godzilla.alias_setup import original_projection
from scripts.godzilla.alias_setup_v2 import graph_policy,validate_graph,FLAG_CLASSES
from scripts.rodman.kit_native_fixture import fault_context

ACTUAL_MAIN_EMISSION_PROOF_SHA256='7bcf2fcc39790dcbecf084b102460f5da62a437519a839276aa2f541c8e49e63'
ACTUAL_MAIN_CONSTRUCTOR_ACCEPTED_SHA256=None
RESOURCE_BASE=0x82000000
RESOURCE_STRIDE=0x40000


def materialized(data,ih,eh,requests,base,addresses,sizes):
    internal,external=E.exact_chain(data,ih),E.exact_chain(data,eh)
    E.need(not(set(internal)&set(external)) and len(requests)==len(external),'Actual internal/external request contract differs')
    result=bytearray(data)
    for field,target in internal.items():
        E.need(target<len(data),'Actual internal target outside supplied resource');struct.pack_into('>I',result,field,base+target)
    for (field,target),request in zip(external.items(),requests):
        E.need(request in addresses and target<sizes[request],'Actual ordered external target outside real captured resource')
        struct.pack_into('>I',result,field,addresses[request]+target)
    return bytes(result)


def saved(value):return dict(value,nodes={int(g):r for g,r in value['nodes'].items()})


def compare_saved_setup(actual,reference,label):
    previous=saved(reference)
    E.need(original_projection(actual)==original_projection(previous),
        'Actual candidate Main changed original TRS/flags/locks/modes/matrices/graph: '+label)
    E.need(all(actual['nodes'][g]==previous['nodes'][g] for g in (32,33,34,35)),
        'Actual candidate Main changed observed real NULL alias fields: '+label)


def actual_constructor(rom,fighter,requests,resources,detail):
    """Same native fragment/pools as C.construct, using actual Main pointers."""
    c=C.ConstructorMips(rom)
    E.need(rom.word(C.COSTUME_SCRATCH)==0x0000FFFF,'Actual captured costume scratch initializer changed')
    c.map(C.COSTUME_SCRATCH,rom.block(C.COSTUME_SCRATCH,4));c.map(C.O,bytes(0x10000))
    ordered=sorted(resources);addresses={E.CHARACTER_TOKEN:C.CHARACTER};sizes={E.CHARACTER_TOKEN:len(fighter.char)}
    for i,fid in enumerate(ordered):
        E.need(0<=i<32,'Bounded actual resource address count exceeded')
        addresses[f'0x{fid:04X}']=RESOURCE_BASE+i*RESOURCE_STRIDE;sizes[f'0x{fid:04X}']=len(resources[fid]['data'])
    for fid in ordered:
        row=resources[fid];key=f'0x{fid:04X}'
        c.map(addresses[key],materialized(row['data'],row['internal_head'],row['external_head'],
            [f'0x{x:04X}'for x in row['requests']],addresses[key],addresses,sizes))
    c.map(C.MAIN,materialized(fighter.main,fighter.load_args['main_int_head'],fighter.load_args['main_ext_head'],
        requests,C.MAIN,addresses,sizes))
    c.map(C.CHARACTER,materialized(fighter.char,fighter.load_args['char_int_head'],E.CAP,[],C.CHARACTER,addresses,sizes))
    # Deliberately no maps at C.COMMON, C.DESC, C.EMPTY_MATERIALS or
    # C.EMPTY_COSTUME: all those inputs must be reached through actual Main.
    c.map(C.MOTION,bytes(12));pools=C.Pools(c)
    c.write(C.O+0x84,C.FP);c.write(C.FP+4,C.O);c.write(C.FP+8,0x35)
    c.write(C.FP+0xE,detail,1);c.write(C.FP+0x10,0,1)
    c.write(C.FP+0x9C8,C.MAIN+fighter.attr);c.write(C.FP+0x190,0)
    c.r[29]-=0x100;c.r[3],c.r[4]=C.FP,C.O
    c.r[16],c.r[20],c.r[21],c.r[22]=0,C.MAIN+fighter.attr,C.FP,C.DESC_ARG
    c.write(c.r[29]+0x60,C.O);c.constructor_attr=fighter.attr
    try:
        c.run(0x800D8260,stop_at=0x800D8450,limit=1000000)
        E.need(c.native_entries[C.ENTRIES['setup_parts']]==1 and c.native_entries[C.ENTRIES['SetAnimLocks']]==1 and
            c.native_entries[C.ENTRIES['FTParts_native_initialization']]>0 and c.native_entries[C.ENTRIES['native_matrix']]>0,
            'Actual candidate Main constructor/FTParts/locks/matrix routines must execute')
    except BaseException as error:
        error.actual_constructor_cpu=c;error.actual_allocator_counts=dict(pools.counts);raise
    return c,pools,dict(actual_resource_addresses=addresses,actual_resource_sizes=sizes,
        candidate_Main_used_without_COMMON_or_descriptor_or_auxiliary_override=True,
        actual_commonparts_pointer=c.read(C.MAIN+fighter.attr+MF.A_COMMONPARTS))


def alias_inactive(c,observation):
    for game in (32,33,34,35):
        node=c.read(C.FP+0x8E8+4*game)
        E.need(node and c.read(node+0x6C)==c.read(node+0x70)==0 and c.read(node+0x74)==0xFF7FFFFF and
            not c.read(c.read(node+0x84)+0xE,1),'Actual alias acquired a program/AObj or active animation')
        E.need(observation['nodes'][game]['native_transform_mode']==0,'Actual ordinary NULL alias changed native matrix mode')


def main():
    E.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('candidate-dir','donor-dir','setup-proof','setup-root-review','rom','output-dir'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--candidate-proof-sha256',required=True);p.add_argument('--setup-proof-sha256',required=True);p.add_argument('--setup-root-review-sha256',required=True);a=p.parse_args()
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='godzilla-actual-Main-native-constructor-hidden66-v1',pass_actual_Main_constructor=False,
        installed=False,actual_FigaTree_loader_player_executed=False,native_display_executed=False,
        full_MakeFighter_or_heap_executed=False,functional_fighter_qualified=False,GPU_or_live_accepted=False,
        old28_shield_compatibility_resolved=False,cases={});cpu=None
    def save():E.write(out/'actual-main-constructor.json',result)
    try:
        E.need(isinstance(ACTUAL_MAIN_EMISSION_PROOF_SHA256,str) and a.candidate_proof_sha256==ACTUAL_MAIN_EMISSION_PROOF_SHA256 and
            E.sha(a.candidate_dir/'actual-main-model.json')==ACTUAL_MAIN_EMISSION_PROOF_SHA256,
            'Literal actual reviewed Main emission pin unset; prospective metadata is not acceptance')
        setup=L.require_setup(a.setup_proof,a.setup_proof_sha256,a.setup_root_review,a.setup_root_review_sha256)
        proof=E.read(a.candidate_dir/'actual-main-model.json');candidate=proof['candidate']
        E.need(proof['schema']=='godzilla-actual-Main-own32-containers-v1' and proof['pass_emission'] and not proof['installed'] and
            not proof['functional_fighter_qualified'] and proof['actual_total_requests']==90 and proof['actual_source_prefix_sha256']==E.MODEL_SHA and
            proof['actual_layout_and_routing']['source_prefix_RAW_exact'] and
            proof['actual_layout_and_routing']['old28_shield_A77_requests_preserved_unresolved'],
            'Exact actual source-prefix/real-array/ordered-request candidate required')
        manifest=E.read(a.donor_dir/'manifest.json');E.need(E.sha(a.donor_dir/'manifest.json')==E.MANIFEST_SHA,'Actual donor metadata changed')
        for key in ('main','character','main_reqlist'):E.need(E.sha(candidate[key])==candidate[key+'_sha256'],'Actual candidate bytes changed: '+key)
        fighter,attrs=E.validate_pair(candidate['main'],candidate['character'],candidate['main_internal_head'],candidate['main_external_head'],candidate['character_internal_head'],manifest)
        requests=Path(candidate['main_reqlist']).read_text().splitlines();E.need(requests[-1]=='END OF FILE','Exact native request terminator required');requests=requests[:-1]
        resources={}
        inputs={str(q.resolve()):E.sha(q)for q in (a.candidate_dir/'actual-main-model.json',a.setup_proof,a.setup_root_review,a.donor_dir/'manifest.json',a.rom)}
        for path,h in proof['actual_input_RAW_sha256'].items():E.need(E.sha(path)==h,'Actual emission input changed: '+path);inputs[path]=h
        for key,row in proof['actual_captured_dependencies'].items():
            E.need(E.sha(row['path'])==row['sha256'],'Actual captured dependency changed: '+key);inputs[row['path']]=row['sha256']
            resources[int(key)]=dict(data=Path(row['path']).read_bytes(),internal_head=row['internal_head'],external_head=row['external_head'],requests=row['requests'])
        for key in ('main','character','main_reqlist'):inputs[candidate[key]]=candidate[key+'_sha256']
        E.need(E.sha(a.rom)==E.ROM_SHA and len(resources)==6,'Exact captured native engine/six-resource closure required')
        rom=LoaderRom(a.rom);result['actual_ANIM_NULL_and_AObj_literals']=literal_proof(rom)
        desc=fighter.details['hi']['dobjdesc'];raw=fighter.char[desc:desc+32*44+4];policy=graph_policy(fighter,raw)
        for detail in (1,2):
            cpu,pools,mapping=actual_constructor(rom,fighter,requests,resources,detail)
            initial=C.snapshot(cpu,pools);validate_graph(initial,policy,'initial_constructor');alias_inactive(cpu,initial)
            old_case=setup['cases']['detail'+str(detail)]
            compare_saved_setup(initial,old_case['initial'],'initial detail'+str(detail))
            case=dict(detail=detail,actual_mapping=mapping,initial=initial,transitions=[]);result['cases']['detail'+str(detail)]=case;save()
            prior=0
            for selected in FLAG_CLASSES:
                for phase,target in [('enter',selected),('retained_TransN_reparent',selected),('eject_to_zero',0)]:
                    actual=C.transition(cpu,pools,target)
                    row=dict(selected_flag_class=selected,phase=phase,target_flags=target,actual=actual,validation_complete=False);case['transitions'].append(row);save()
                    for when in ('pre_loader','post_native_detach_and_locks'):
                        validate_graph(actual[when],policy,when)
                        compare_saved_setup(actual[when],old_case['transitions'][prior]['own32'][when],str((detail,selected,phase,when)))
                    alias_inactive(cpu,actual['post_native_detach_and_locks']);row['validation_complete']=True;prior+=1;save()
            case['actual_native_entry_counts']={name:cpu.native_entries[pc]for name,pc in C.ENTRIES.items()};case['actual_pool_counts']=dict(pools.counts)
            E.need(all(case['actual_native_entry_counts'][name]>0 for name in ('setup_parts','SetAnimLocks','ClearAnimLocks','native_hidden_create','native_hidden_reparent_TransN','native_hidden_eject','native_matrix')),
                'Required actual candidate Main native constructor/hidden/locks/matrix paths missing');save()
        E.need(sum(len(c['transitions'])for c in result['cases'].values())==66 and all(r['validation_complete']for c in result['cases'].values()for r in c['transitions']) and
            all(E.sha(p)==h for p,h in inputs.items()),'Actual66 transitions and immutable source/candidate/dependency bytes required')
        result.update(pass_actual_Main_constructor=True,actual_constructor_cases=2,actual_hidden_transition_executions=66,actual_11_flag_classes=list(FLAG_CLASSES),
            actual_Main_emission_sha256=ACTUAL_MAIN_EMISSION_PROOF_SHA256,actual_original_projection_bit_exact_to_setup132=True,
            actual_input_RAW_sha256=inputs,helper_sha256=E.sha(__file__),actual_candidate_attributes=attrs,
            boundaries=['Actual supplied Main/commonparts/descriptors/material and costume arrays; no fixture substitute',
                'Finite actual DObj/XObj allocate/free services and six faithfully relocated captured resources only',
                'Actual captured Giga engine-template context; no new fighter ID or full MakeFighter/Size/allocation claim',
                'No loader/player, default/electric draw, alias moving refresh, hidden-cache policy, all156 or fractional600 claim',
                'Original28 shield compatibility/nonbody presentation/native special callbacks remain pending'])
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc();failed=getattr(error,'actual_constructor_cpu',cpu)
        if failed is not None:result['fault_context']=fault_context(failed,'actual emitted Godzilla Main constructor')
        save();raise


if __name__=='__main__':main()
