"""Full156 paired original28/NULL32 native constructor-loader/player study.

Uses the unchanged actually passed loader12 fixture/policy. No display, alias
TRS refresh, surfaces, completed Main/LOD/electric, heap, GPU or fighter claim.
The full156 positive acceptance pin remains unset until execution and review.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import numpy as np
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.godzilla import probe_constructor_loader_v2 as L
from scripts.godzilla.alias_setup import BANK_SHA,EXPANDED_SHA,EMITTED_SHA,ROM_SHA,ALIAS_SOURCE,sha
from scripts.godzilla.constructor_loader_fixture_v2 import LoaderRom,literal_proof,install,state,projection,alias_null,pointers,TRS,O,need
from scripts.godzilla.probe_alias_bank_native import zero_branch,FILE0_SHA
from scripts.godzilla.constructor_fixture_v3 import ENTRIES
from scripts.godzilla.alias_setup_v2 import graph_policy
from scripts.rodman.kit_native_fixture import fault_context

read,require_setup,prepared_model,initial_projection=L.read,L.require_setup,L.prepared_model,L.initial_projection
LOADER12_PROOF_SHA256='038913f9190cc9079583af2ccc9064da969bb950dbb5e3a90abf54fbd7396645'
LOADER12_ROOT_REVIEW_SHA256='c547b09020cced6bdb040e33d2536e0a3240e12beebc2d104684ac08af2e7e3e'
FULL156_ACCEPTED_PROOF_SHA256=None
FLAG_RESOURCE_COUNTS={0:84,0x40000001:19,0x40000000:17,1:16,0x80000000:7,
    0x10000000:3,0x50000000:3,0x10000001:2,0xA0000000:2,0x40000009:2,0x18000001:1}


def require_loader12(a):
    need(a.loader_proof_sha256==LOADER12_PROOF_SHA256 and
         a.loader_root_review_sha256==LOADER12_ROOT_REVIEW_SHA256 and
         sha(a.loader_proof)==LOADER12_PROOF_SHA256 and
         sha(a.loader_root_review)==LOADER12_ROOT_REVIEW_SHA256,'Actual immutable loader12 and root review required')
    proof,review=read(a.loader_proof),read(a.loader_root_review)
    need(proof['schema']=='godzilla-real-constructor-loader12-high-low-v2' and proof['pass_bounded_loader12'] and
         (proof['actual_12_Files'],proof['actual_paired_high_low_cases'],proof['actual_paired_integer_samples'])==(12,24,1256) and
         proof['actual_setup132_sha256']==a.setup_proof_sha256 and
         proof['actual_setup_root_review_sha256']==a.setup_root_review_sha256 and
         proof['all_native_samples_full_descriptor_hidden_graph_guarded'] and
         proof['helper_sha256']==sha(ROOT/'scripts/godzilla/probe_constructor_loader_v2.py') and
         proof['fixture_sha256']==sha(ROOT/'scripts/godzilla/constructor_loader_fixture_v2.py') and
         not proof['installed'] and not proof['full156_passed'],'Actual same-policy loader12 boundary required')
    need(review['schema']=='godzilla-constructor-loader12-v2-root-review-v1' and
         review['actual_loader12_sha256']==LOADER12_PROOF_SHA256 and
         review['actual_setup132_sha256']==a.setup_proof_sha256 and
         (review['actual_12_Files'],review['actual_paired_high_low_cases'],review['actual_paired_integer_samples'])==(12,24,1256) and
         review['all24_trace_archives_current_exact_and_old_new_original_TRS_equal'] and
         review['all_original28_bit_exact_aliases_NULL'] and
         review['maximum_independent_existing_reader_error']<=review['unchanged_reader_bound']==1e-4 and
         review['full156_display600_Main_heap_GPU_functional_acceptance'] is False,
         'Actual reviewed positive loader12 facts required; no draw acceptance prerequisite')
    for path,digest in proof['actual_input_RAW_sha256'].items():
        need(sha(path)==digest,'Actual loader12 input changed: '+path)
    need(len(proof['resources'])==24,'Actual full24 loader12 pairs required')
    for key,row in proof['resources'].items():
        need(sha(a.loader_proof.parent/'traces'/(key+'.npz'))==row['trace_sha256'] and
             row['all_original_native_state_bit_exact'] and row['alias_rest_inactive_no_AObjs'] and
             row['maximum_independent_reader_error']<=1e-4,'Actual loader12 trace/guard changed: '+key)
    return proof


def first_control_extent(data,start,pointers,wide):
    """Read command boundaries/timing only; no pose sampling or native execution.

    The existing readers remain the independent pose oracle during actual native
    playback. This inventory sums blocking durations until first END/LOOP,
    solely to measure the finite work plan from actual immutable program bytes.
    """
    cursor,elapsed,targets=start,0,{start};ops=Counter()
    for unused in range(200000):
        width=4 if wide else 2
        need(0<=cursor<=len(data)-width,'Command outside actual resource')
        word=MF.u32(data,cursor) if wide else MF.u16(data,cursor)
        op=word>>25 if wide else word>>11;ops[op]+=1
        if op==0:return dict(first_terminal_tick=elapsed,terminal='END',commands=dict(ops))
        if wide:
            flags=(word>>15)&1023;duration=word&32767
            if op in (1,14):
                need(cursor+4 in pointers,'Native32 jump relocation missing')
                target=pointers[cursor+4]
                need(0<=target<=len(data)-4,'Native32 jump outside resource')
                if target in targets:return dict(first_terminal_tick=elapsed,terminal='LOOP',commands=dict(ops))
                targets.add(target);cursor=target;continue
            cursor+=4
            if op in (3,4,5,6,7,8,9,10,11,17):cursor+=flags.bit_count()*(8 if op in (5,6) else 4)
            elif op==13:cursor+=4
            else:need(op in (2,12,15,16),'Unsupported native32 inventory command')
            if op in (2,3,5,8,10,15,16,17):elapsed+=duration
        else:
            cursor+=2;flags=(word>>1)&1023;duration=0
            if op==FT.LOOP:
                need(cursor+2<=len(data),'Native16 LOOP operand missing')
                target=cursor+int(FT.s16(data,cursor)/2)*2
                need(0<=target<=len(data)-2,'Native16 LOOP outside resource')
                return dict(first_terminal_tick=elapsed,terminal='LOOP',commands=dict(ops))
            if op in (1,2,3,4,5,6,7,8,9,10,11,14) and word&1:
                need(cursor+2<=len(data),'Native16 duration missing');duration=MF.u16(data,cursor);cursor+=2
            if op in (2,3,4,5,6,7,8,9,10):cursor+=flags.bit_count()*(4 if op in (4,5) else 2)
            elif op==FT.TRAI:cursor+=4
            else:need(op in (1,11,14),'Unsupported native16 inventory command')
            if op in (FT.WAIT,FT.LIN_BLOCK,FT.CUB_BLOCK,FT.CUB0_BLOCK,FT.STEP_BLOCK,FT.SETFLAGS):elapsed+=duration
        need(cursor<=len(data),'Command payload outside actual resource')
    raise ValueError('Actual resource control walk exceeded explicit bound')


def sequence_plan(bank,expanded):
    """All156 actual files, exact retained bytes/NULL roles and measured ticks."""
    need(set(bank['resources'])==set(expanded['resources']),'Actual complete old/new resource inventory differs')
    zero={k:r for k,r in bank['resources'].items() if 'binary' not in r}
    need(zero=={'0000-00000000':{'original_descriptor_preserved':True,'retargeted':False,'no_animation_File':0}} and
         all(expanded['resources'][k]==r for k,r in zero.items()),'Actual File0 sentinel contract changed')
    rows=sorted(((k,r)for k,r in bank['resources'].items()if 'binary'in r),key=lambda t:(t[1]['original_File'],t[1]['flags']))
    need(len(rows)==156 and len({r['original_File']for k,r in rows})==156 and
         dict(Counter(r['flags']for k,r in rows))==FLAG_RESOURCE_COUNTS,
         'Exact all156 distinct Files/all11 flag classes required')
    inventory={}
    for key,row in rows:
        target=expanded['resources'][key];data=Path(row['binary']).read_bytes();new=Path(target['binary']).read_bytes()
        need(sha(row['binary'])==row['binary_sha256'] and sha(target['binary'])==target['binary_sha256'] and
             target['original_File']==row['original_File'] and target['flags']==row['flags'] and
             len(data)==row['bytes'] and len(new)==len(data)+16<=0x3FFFC,'Actual immutable complete resource bytes changed: '+key)
        old_array,old_ptrs=FT.pointer_array(data,row['internal_head']);new_array,new_ptrs=FT.pointer_array(new,target['internal_head'])
        old_order,new_order=target['original_joint_order'],target['expanded_joint_order']
        need(len(old_array)==len(old_order)==target['old_pointer_count'] and
             len(new_array)==len(new_order)==target['new_pointer_count']==len(old_array)+4 and
             [g for g in new_order if g not in ALIAS_SOURCE]==old_order and
             {g for g in new_order if g not in old_order}==set(ALIAS_SOURCE),'Actual four NULL parser slots/order changed: '+key)
        for i,game in enumerate(new_order):
            old=None if game in ALIAS_SOURCE else old_array[old_order.index(game)]
            need(new_array[i]==(None if old is None else old+16),'Actual old/NULL program pointer role changed: '+key)
            if game in ALIAS_SOURCE:need(new[4*i:4*i+4]==bytes(4),'Alias must be true NULL pointer')
        old_blob,new_blob=bytearray(data[len(old_array)*4:]),bytearray(new[len(new_array)*4:])
        for field in old_ptrs:
            if field>=len(old_array)*4:
                off=field-len(old_array)*4;old_blob[off:off+4]=bytes(4);new_blob[off:off+4]=bytes(4)
        need(old_blob==new_blob,'Original program/control/provenance bytes changed beyond relocation: '+key)
        extents=[first_control_extent(data,sc,old_ptrs,bool(row['flags']&8)) for sc in sorted(set(x for x in old_array if x is not None))]
        need(bool(extents),'Actual nonzero File has no body/control program')
        # figatree.load returns max first-terminal index + 1 (inclusive samples).
        measured=max(r['first_terminal_tick']for r in extents)+1
        need(measured==row['decoded_frames'],'Actual command timing differs from inclusive bank frame count: '+key)
        inventory[key]=dict(original_File=row['original_File'],flags=row['flags'],format_bits=32 if row['flags']&8 else 16,
            original_sha256=row['binary_sha256'],expanded_sha256=target['binary_sha256'],
            old_parser_entries=len(old_array),new_parser_entries=len(new_array),old_NULL_slots=old_array.count(None),
            distinct_script_starts=len(extents),max_first_terminal_tick=measured-1,decoded_inclusive_samples=measured,
            paired_samples_per_detail=2*measured+3,terminal_counts=dict(Counter(r['terminal']for r in extents)),
            command_counts=dict(sum((Counter(r['commands'])for r in extents),Counter())))
    total=sum(r['paired_samples_per_detail']for r in inventory.values())*2
    need(total==29884 and sum(r['decoded_inclusive_samples']for r in inventory.values())==7237 and
         sorted(r['original_File']for r in inventory.values()if r['format_bits']==32)==[0xA84,0xA85],
         'Measured actual complete156 high/low/timing plan changed')
    return rows,dict(resources=inventory,nonzero_Files=156,flag_counts=FLAG_RESOURCE_COUNTS,paired_high_low_cases=312,
        actual_native_constructor_executions_planned=624,paired_integer_samples=total,
        native_old_and_new_player_observations_planned=2*total,alias_NULL_sample_checks_planned=4*total,
        timing_inventory_is_static_not_native_acceptance=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir','bank-dir','expanded-dir','emitted-study','setup-proof','file-zero-proof','rom','output-dir'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--loader-proof',type=Path,required=True);p.add_argument('--loader-proof-sha256',required=True);p.add_argument('--loader-root-review',type=Path,required=True);p.add_argument('--loader-root-review-sha256',required=True);p.add_argument('--setup-proof-sha256',required=True);p.add_argument('--setup-root-review',type=Path,required=True);p.add_argument('--setup-root-review-sha256',required=True);a=p.parse_args();out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='godzilla-real-constructor-loader156-high-low-v1',pass_bounded_loader156=False,full156_passed=False,installed=False,actual_native_display_executed=False,functional_fighter_qualified=False,resources={})
    start=time.monotonic();old_cpu=new_cpu=None
    def save():(out/'native-constructor-loader.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        setup=require_setup(a.setup_proof,a.setup_proof_sha256,a.setup_root_review,a.setup_root_review_sha256);loader12=require_loader12(a);bank_path=a.bank_dir/'native-axis-bank.json';expanded_path=a.expanded_dir/'render-alias-bank.json';bank=read(bank_path);expanded=read(expanded_path)
        need(sha(bank_path)==BANK_SHA and bank['pass_all']and bank['actual_retargeted_nonzero_Files']==156 and sha(expanded_path)==EXPANDED_SHA and expanded['pass_all']and expanded['all156_original_program_control_RATE_LOOP_and_parser_order_static_parity'],'Actual complete V5/static156 expansion required')
        need(sha(a.rom)==ROM_SHA and sha(a.file_zero_proof)==FILE0_SHA==bank['actual_File0_engine_proof_sha256'],'Actual unchanged native capture/File0 proof required')
        own28,own32,d28,d32,character,policy=prepared_model(a.donor_dir,a.emitted_study);rom=LoaderRom(a.rom)
        graph28,graph32=graph_policy(own28,d32),graph_policy(own32,d32)
        result.update(actual_setup132_sha256=a.setup_proof_sha256,actual_setup_root_review_sha256=a.setup_root_review_sha256,actual_graph_policy28=graph28,actual_graph_policy32=graph32,actual_bank156_sha256=BANK_SHA,actual_static_NULL32_bank_sha256=EXPANDED_SHA,actual_emitted600_sha256=EMITTED_SHA,actual_ROM_sha256=ROM_SHA,actual_literal_and_AObj_native_code=literal_proof(rom),prospective_policy=policy,actual_File0_branch=zero_branch(rom,read(a.file_zero_proof)))
        rows,plan=sequence_plan(bank,expanded);all_rows=rows
        result.update(actual_loader12_sha256=LOADER12_PROOF_SHA256,actual_loader12_root_review_sha256=LOADER12_ROOT_REVIEW_SHA256,
            full156_accepted_proof_sha256=FULL156_ACCEPTED_PROOF_SHA256,actual_static_sequence_work_plan=plan)
        inputs={str(p.resolve()):sha(p)for p in(a.setup_proof,a.setup_root_review,a.loader_proof,a.loader_root_review,bank_path,expanded_path,a.emitted_study/'emitted-cache-context.json',a.emitted_study/'character-cache-study.bin',a.file_zero_proof,a.rom)}
        for prior in (setup,loader12):
            for path,digest in prior['actual_input_RAW_sha256'].items():
                resolved=str(Path(path).resolve())
                need(resolved not in inputs or inputs[resolved]==digest,'Prerequisite input maps disagree: '+path)
                inputs[resolved]=digest
        for key,row in loader12['resources'].items():
            trace=a.loader_proof.parent/'traces'/(key+'.npz');inputs[str(trace.resolve())]=row['trace_sha256']
        for k,r in all_rows:
            for q,h in ((Path(r['binary']),r['binary_sha256']),(Path(expanded['resources'][k]['binary']),expanded['resources'][k]['binary_sha256'])):need(sha(q)==h,'Actual original/expanded program changed: '+k);inputs[str(q)]=h
        (out/'traces').mkdir();samples=0
        for key,row in rows:
            target=expanded['resources'][key];binary=Path(row['binary']).read_bytes();new_binary=Path(target['binary']).read_bytes();duration=2*row['decoded_frames']+3
            for detail in (1,2):
                result['active_pair']=dict(resource=key,original_File=row['original_File'],flags=row['flags'],detail=detail,native_samples_required=duration)
                save()
                old_cpu,lp,la,li=install(rom,own28,d28,character,detail,binary,row['internal_head'],row['flags'],policy=graph28)
                new_cpu,rp,ra,ri=install(rom,own32,d32,character,detail,new_binary,target['internal_head'],row['flags'],policy=graph32)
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
        need(len(result['resources'])==312 and samples==29884 and all(sha(p)==h for p,h in inputs.items()),'Complete156 high/low pairs and immutable actual inputs required')
        result.update(pass_bounded_loader156=True,full156_passed=True,actual_native_constructor_executed=True,actual_FigaTree_loader_player_executed=True,actual_156_Files=156,actual_11_flag_classes=sorted({r['flags']for k,r in rows}),actual_paired_high_low_cases=312,actual_paired_integer_samples=samples,actual_input_RAW_sha256=inputs,helper_sha256=sha(__file__),fixture_sha256=sha(ROOT/'scripts/godzilla/constructor_loader_fixture_v2.py'),original_native_fixture_sha256=sha(ROOT/'scripts/godzilla/constructor_loader_fixture.py'),all_native_samples_full_descriptor_hidden_graph_guarded=True,elapsed_seconds=time.monotonic()-start,
            boundaries=['Actual parts constructor/hidden/locks then native loader and ordinary player; full MakeFighter/resource heap lookup is not executed',
                'Only finite DObj/XObj/AObj allocate/free services; native FTParts/AObj initialize/link, parser/TRS/matrix/angle/clock instructions execute',
                'Four private setup bits only; original six locks and11 flags unchanged, original helpers may be absent, TransN parenting is native',
                'Every initial/pre-loader/post-detach/player graph matches actual descriptor and hidden rules with all reciprocal links; no static32 table',
                'Actual own high/low commonpart selector uses same emitted own32 descriptor in this study; completed LOD/modelpart/electric assets are unqualified',
                'Four aliases stay trueNULL inactive/rest without AObjs; native alias TRS copying and drawing are separate unexecuted gates',
                'All156 loader/player/clock/parser only; no fractional600 moving surfaces, alias TRS copy, display/cache visibility, source export, package installation, heap/GPU or functional fighter acceptance'])
        save();print(json.dumps(dict(pass_bounded_loader156=True,Files=156,high_low_pairs=312,paired_samples=samples,full156=True,functional_fighter=False)))
    except BaseException as error:
        failed=getattr(error,'actual_constructor_cpu',None)
        result['exception']=traceback.format_exc()
        for name in ('actual_loader_graph_observation','actual_loader_install_observation'):
            if hasattr(error,name):result[name]=getattr(error,name)
        for name,c in [('old28',old_cpu),('new32',new_cpu),('install',failed)]:
            if c is not None:result[name+'_fault_context']=fault_context(c,'actual-constructor loader156')
        result['elapsed_seconds']=time.monotonic()-start;save();raise


if __name__=='__main__':main()
