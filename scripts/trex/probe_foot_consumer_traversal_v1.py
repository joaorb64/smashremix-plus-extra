"""First real foot consumer prefixes; no complete slope/IK or actor acceptance."""
import argparse
import copy
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.trex import own_foot_attribute_writer_v1 as W
from tests.blitz_mips import MipsMemoryFault

Z = W.Z
K,N,S,P,F,L,C,D = Z.K,Z.N,Z.S,Z.P,Z.F,Z.L,Z.C,Z.D
SCRATCH = 0x81261000
STOP = dict(EBC=0x800EBC78,EBD=0x800EBD2C)
ENTRY = dict(EBC=0x800EBC0C,EBD=0x800EBD08)
TRACE_PCS = {0x800EBC18,0x800EBC3C,0x800EBC40,0x800EBC4C,0x800EDF24,
             0x800EBC50,0x800EE018,0x800EBC78,0x800EBD20,0x800EBD24,0x800EBD28}


def prerequisites(ready):
    K.need(ready['actual_four_foot_writer_and_consumer_prefix'] is None, 'Fresh prefix, never old rows or full IK acceptance')
    p = Z.ROOT/'artifacts/trex/native-default-Size-primitive-v1/native-default-Size.json'
    rp = p.with_name('root-native-Size-primitive-review-v1.json')
    r, review = S.read(p),S.read(rp)
    K.need(S.sha(p) == 'f43a3ed35518b93bd5aa48ea2c96fa9cb874184e881bfed9eec74c60165a25c5' and
           S.sha(rp) == 'e7c6c6d142467dd8a39c21af4d31bda4cb85e11db569a93f9d7ef2acf050bfd0' and
           r['completed'] and r['pass_native_default_Size_primitive_only'] and
           review['actual_result_sha256'] == S.sha(p) and review['actual_Main_default_Size'] == .25 and
           review['accepted_for_own_attribute_candidate_preparation_only'] and
           not review['full_actor_foot_IK_item_ECB_File_GPU_or_installation_accepted'],
           'Actual native Size boundary only; no transferred foot/actor positive')
    Z.body_proof(ready)


def code_guard(rom,ready):
    for row in ready['actual_native_consumer_ranges'].values():
        K.need(Z.sha_bytes(rom.block(row['start'],row['end_exclusive']-row['start'])) == row['sha256'],
               'Actual captured native consumer/forward/inverse bytes')
    words = {0x800EBC18:0x8FAE0078,0x800EBC3C:0x8DCF0010,0x800EBC48:0x0C03B7C9,
             0x800EBC4C:0x8DE40010,0x800EBC70:0x0C03B806,
             0x800EBD20:0x8C900010,0x800EBD24:0x8E020010,0x800EBD28:0xC44A001C}
    K.need(all(rom.word(pc) == word for pc,word in words.items()), 'Actual native child/grandchild/+X field operands')


def call(cpu,kind,node,length,vec,delta=0.):
    """Restore only harness registers; never restore native DObj/AObj/cache data."""
    saved = cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition,cpu.pc
    reads,fetches = [],[]
    original_read = cpu.read
    def observe(address,size=4,*,instruction=False):
        value = original_read(address,size,instruction=instruction)
        if instruction and not cpu.end_inside_ordinary and address in TRACE_PCS:
            fetches.append(dict(pc=address,word=value,R=list(cpu.r),F=list(cpu.f)))
        elif not instruction:
            reads.append(dict(pc=cpu.pc,address=address,size=size,value=value))
        return value
    try:
        cpu.r[29] -= 0x100
        if kind == 'EBC':
            cpu.r[4],cpu.r[5],cpu.r[6],cpu.r[7] = C.FP,SCRATCH,SCRATCH+0x10,struct.unpack('>I',struct.pack('>f',length))[0]
            cpu.write(cpu.r[29]+0x10,node)
        else:
            vector = np.asarray(vec,np.float32).copy()
            vector[1] = np.float32(vector[1]+np.float32(delta))
            for i,v in enumerate(vector):cpu.float_at(SCRATCH+0x20+i*4,float(v))
            cpu.r[4],cpu.r[5],cpu.r[6],cpu.r[7] = node,struct.unpack('>I',struct.pack('>f',length))[0],SCRATCH+0x20,0
        cpu.read = observe
        cpu.run(ENTRY[kind],stop_at=STOP[kind],limit=500000)
        cpu.read = original_read
        result = dict(kind=kind,actual_stop_PC=cpu.pc,native_reads=reads,native_fetches=fetches,
                      length_model=length,length_world_argument_interpretation=length*.25,
                      full_consumer_math_or_slope_IK_completed=False)
        if kind == 'EBC':
            result['actual_world_sample_words'] = [cpu.read(SCRATCH+i*4) for i in range(3)]
            result['actual_root_local_sample_words'] = [cpu.read(cpu.r[29]+0x50+i*4) for i in range(3)]
            result['actual_native_forward_sample_calls'] = 1
            result['actual_native_inverse_consumer_calls'] = 1
        else:
            result.update(actual_child_pointer=cpu.r[16],actual_grandchild_pointer=cpu.r[2],
                          actual_native_thigh_translate_X_word=cpu.f[10],declared_local_delta_Y_model=delta,
                          declared_local_delta_Y_world=delta*.25,delta_and_vector_not_consumed_before_stop=True)
            K.need(not any(SCRATCH+0x20 <= x['address'] < SCRATCH+0x2C for x in reads),
                   'EBD scope ends before vector/slope math; do not imply neutral/small IK pass')
        return result
    except BaseException as error:
        error.foot_prefix_fault = dict(kind=kind,actual_PC=cpu.pc,R=list(cpu.r),F=list(cpu.f),
                                       reads=reads,fetches=fetches,before_harness_register_restore=True)
        raise
    finally:
        cpu.read = original_read
        cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition,cpu.pc = saved


def main():
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Root existing sole lease only')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();ready=S.read(a.readiness);Z.frozen(ready);prerequisites(ready)
    K.need(not a.output.exists() and a.output.resolve().is_relative_to(Z.ROOT/'artifacts/trex'),'Fresh private writer/prefix output')
    a.output.mkdir(parents=True)
    output=a.output/'foot-consumer-traversal.json'
    result=dict(schema='trex-private-four-foot-source-writer-native-traversal-v1',completed=False,old_negatives=[],new_prefixes=[],
                all866_leg_local_domain=None,full_IK_grip_ECB_actor_File_GPU_or_installation=False)
    cpu=None;started=time.perf_counter()
    def save():S.write(output,result)
    try:
        old,new,requests,report=W.emit(a.output/'candidate');result['source_writer']=report
        normalized,refs=N.actual_normalized_candidate(ready)
        clip=normalized['clips']['IDLE'];binary=Path(clip['path']).read_bytes()
        unused,domain=N.N.program_domain(binary,clip['internal_head'],120,True)
        subject=F.subject(ready)
        ref,programs,ends=N.B.clip(binary,clip['internal_head'],subject['rest'],1)
        K.need(np.array_equal(ref.view(np.uint32),refs['IDLE'][:1].view(np.uint32)),
               'Exact independently qualified byte-F32 Idle0 reference')
        rom=L.LoaderRom(P.ROM);code_guard(rom,ready)
        inventory=S.read(Z.INVENTORY)
        def install(fighter):
            factory=P.C.ConstructorMips
            try:
                P.C.ConstructorMips=Z.SizeMips
                c,pools,anims,entry=P.install(rom,fighter,requests,1,binary,clip['internal_head'],8)
            finally:P.C.ConstructorMips=factory
            K.need(c.region(SCRATCH,0x100) is None,'Exact bounded scratch arena must not overlap any resource')
            c.map(SCRATCH,bytes([0xA5])*0x100)
            c.trex_Size_pools,c.trex_Size_anims=pools,anims
            Z.native_Size_fragment(c,inventory,fighter.attr)
            before,check=N.state_check(c,pools,anims,Z.Size_root_observer_entry(entry,.25),domain,ref,programs,0)
            K.need(check['all_scalar_AObj_cursor_clock_words_exact'],'Unchanged actual source/NULL/resource load at Size.25')
            K.need(not any(pc in c.traps for pc in (ENTRY['EBC'],ENTRY['EBD'],0x800EDF24,0x800EE018,0x800EDE00)),
                   'Consumer/point/inverse results cannot be trapped')
            return c,pools,anims,before
        for side in ('r','l'):
            for kind in ('EBC','EBD'):
                result['active_phase']=dict(subject='original',side=side,kind=kind);save()
                cpu,pools,anims,before=install(old);attrs=W.JAT.joint_attrs(old);ps=L.pointers(cpu,pools)
                K.need(before['graph']['nodes'][attrs['foot'][side]]['child'] is None,'Original actual foot selector is a leaf')
                try:call(cpu,kind,ps[attrs['foot'][side]],attrs['foot'][side+'_len'],(0,0,0))
                except MipsMemoryFault as error:
                    K.need(error.address==0x10 and error.pc==({'EBC':0x800EBC4C,'EBD':0x800EBD24}[kind]),
                           'Only the precise original native missing-child failure is expected')
                    K.need(L.state(cpu,pools,anims)==before,'Old native child failure cannot mutate actor state')
                    result['old_negatives'].append(dict(side=side,kind=kind,native_fault=error.foot_prefix_fault))
                else:raise ValueError('Original leaf mapping unexpectedly passed native child traversal')
        for side,chain in (('l',(22,23,24,25)),('r',(27,28,29,30))):
            for delta in (0.,.001):
                result['active_phase']=dict(subject='candidate',side=side,delta_model=delta);save()
                cpu,pools,anims,before=install(new);ps=L.pointers(cpu,pools);attrs=W.JAT.joint_attrs(new)
                K.need(attrs['foot'][side]==chain[0] and all(before['graph']['nodes'][g]['child']==h for g,h in zip(chain,chain[1:])),
                       'Actual new own chain, no created helper/substitution')
                ebc=call(cpu,'EBC',ps[chain[0]],attrs['foot'][side+'_len'],None)
                after=L.state(cpu,pools,anims)
                cache_fields={'native_transform_mode','native_transform_aux_word','native_local_matrix_words'}
                K.need(all({k:v for k,v in after['graph']['nodes'][g].items() if k not in cache_fields} ==
                           {k:v for k,v in before['graph']['nodes'][g].items() if k not in cache_fields}
                           for g in before['graph']['nodes']) and
                       {k:v for k,v in after.items() if k!='graph'} == {k:v for k,v in before.items() if k!='graph'} and
                       {k:v for k,v in after['graph'].items() if k!='nodes'} == {k:v for k,v in before['graph'].items() if k!='nodes'},
                       'Native sampling/inverse may alter caches only, never body/source/NULL/AObj state')
                vector=D.words(ebc['actual_root_local_sample_words'])
                ebd=call(cpu,'EBD',ps[chain[0]],attrs['foot'][side+'_len'],vector,delta)
                K.need(ebd['actual_child_pointer']==ps[chain[1]] and ebd['actual_grandchild_pointer']==ps[chain[2]] and
                       ebd['actual_native_thigh_translate_X_word']==cpu.read(ps[chain[2]]+0x1C) and
                       L.state(cpu,pools,anims)==after,'Exact native pointer/+X field traversal, not a completed IK solve')
                result['new_prefixes'].append(dict(side=side,chain=list(chain),EBC=ebc,EBD=ebd,actual_state_after=after))
                save()
        K.need(len(result['old_negatives'])==len(result['new_prefixes'])==4,'All four negative controls/four new prefixes')
        Z.frozen(ready)
        result.update(completed=True,pass_four_field_writer_and_native_traversal_only=True,
                      actual_native_forward_sample_calls=4,actual_native_inverse_consumer_calls=4,
                      source_original_all866_leg_local_false_preserved=True,helper_sha256=S.sha(__file__),
                      actual_readiness_sha256=S.sha(a.readiness),seconds=time.perf_counter()-started)
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc()
        result['fault_before_restore']=getattr(error,'foot_prefix_fault',None) or getattr(error,'actual_pre_restore_fault_context',None)
        if cpu is not None and result['fault_before_restore'] is None:result['fault_before_restore']=getattr(cpu,'actual_fault_context',None)
        try:save()
        except BaseException:error.add_note('Secondary foot-prefix save failure: '+traceback.format_exc())
        raise


if __name__=='__main__':main()
