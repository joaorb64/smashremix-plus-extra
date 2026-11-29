"""Private byte-reference/native scalar prefix, then held reference-only bank."""
import argparse,collections,hashlib,importlib.util,os,sys,time,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
path=ROOT/'artifacts/trex/original-clock-native-prefix-preparation-v1/proposed/probe_original_clock_native_prefix_v1.py'
spec=importlib.util.spec_from_file_location('trex_frozen_prefix_for_private_byte_reference',path)
OLD=importlib.util.module_from_spec(spec);spec.loader.exec_module(OLD)
from scripts.trex import byte_scalar_f32_v1 as B
S,P,F,L,C=OLD.S,OLD.P,OLD.F,OLD.L,OLD.C
WITNESS=ROOT/'artifacts/trex/original-peer-float32-witness-v1/original-scalar-witness.json'
WITNESS_SHA='3f2d3dfc19865175ee67a25c1f00f36a0873d45a4434c943011b758335c91eea'
ARITHMETIC_ROOT=WITNESS.with_name('root-float32-arithmetic-review-v1.json')
ARITHMETIC_ROOT_SHA='c576a151da1846bbf319cbfe4476c9076020052d31e44dfe691c10d70408c629'
SELECTED={'IDLE':(0,1,2,3,4,120),'FIVE_GUN':(0,1,2,3,4,32,33,36)}
BASE_CPU=C.ConstructorMips
CODE={
    (0x80008E78,0x80008EE4):'34528862616a3e1e0fdaf74075f024059aa36f17b16d033034b6c9ccfcd8a587',
    (0x8000BFE8,0x8000CCBC):'aa47824791f8333aecfd4fe64a86240aa676582c5b3f387bf0aa1c64ed948ffb',
    (0x8000CCBC,0x8000CF6C):'05bf54e8a47a9d2c10b625888f6deb8577071c615a0ff8d6fd4824ba75310315'}


class ScalarMips(BASE_CPU):
    def __init__(self,*args,**kwargs):
        self.actual_linear_arithmetic=collections.Counter();super().__init__(*args,**kwargs)
    def ordinary(self,pc):
        if pc in(0x8000CD9C,0x8000CDA4):self.actual_linear_arithmetic[pc]+=1
        return super().ordinary(pc)
    def run(self,*args,**kwargs):
        try:return super().run(*args,**kwargs)
        except BaseException:
            if not hasattr(self,'actual_fault_context'):self.actual_fault_context=OLD.fault_context(self,'Private byte scalar comparison BEFORE caller restore')
            raise


def authority():
    S.need(S.sha(WITNESS)==WITNESS_SHA and isinstance(ARITHMETIC_ROOT_SHA,str)and len(ARITHMETIC_ROOT_SHA)==64 and
           S.sha(ARITHMETIC_ROOT)==ARITHMETIC_ROOT_SHA,'Actual arithmetic witness/root literal transition required')
    w=S.read(WITNESS)
    S.need(w['diagnostic_completed']and len(w['rows'])==13 and len(w['intermediate'])==42 and
           (w['native_arithmetic_steps'],w['actual_ordered_expression_blocks'],w['maximum_captured_operand_value_word_difference'])==(2461,107,0)and
           len(w['old_unchanged_guard_rejections'])==5 and w['actual_kind_observation_counts']=={'3':1360,'1':77}and
           w['captured_operand_formula_does_not_qualify_a_complete_independent_byte_reader']and
           w['actual_full_reader_fix_or_newprefix_pass']is None,
           'Original STEP/CUBIC arithmetic proof supplies no new LINEAR or complete byte-reader credit')
    r=S.read(ARITHMETIC_ROOT)
    S.need(r['schema']=='root-trex-actual-original-peer-float32-arithmetic-review-v1'and
           r['actual_witness_sha256']==WITNESS_SHA and r['accepted_for_private_independent_byte_reader_preparation_only']and
           r['STEP_and_CUBIC_observed']and r['LINEAR_native_not_observed']and
           not r['independent_byte_parser_candidate_prefix_full866_geometry_END_return_File_GPU_qualified']and
           r['shared_readers_packets_source_Main_flags8_descriptor8_unchanged'],
           'Actual root STEP/CUBIC-only review is preparation authority, never LINEAR/full-reader credit')
    return w


def frozen(ready):
    F.frozen(ready)
    S.need(all(S.sha(v['path'])==v['sha256']==ready['actual_input_RAW_sha256'][p]
               for p,v in ready['additional_input_archives'].items()),'New actual witness/static-input archives must remain exact')


def reference_compare(slot,by_role,states,ends,rest):
    """Complete byte-only bank checks; no native cycle/END acceptance."""
    old,new=by_role['original'],by_role['candidate']
    period=480 if slot=='IDLE'else 384
    count=961 if slot=='IDLE'else 401
    S.need(old.shape==new.shape==(count,33,9)and old.dtype==new.dtype==np.float32 and
           np.isfinite(old).all()and np.isfinite(new).all(),'Complete finite reference spans required')
    angular=list(OLD.ANGULAR_SCALE)
    S.need(np.array_equal(old[:,:,angular].view(np.uint32),new[:,:,angular].view(np.uint32)),
           'Complete old/new angular and scale Float32 words must remain exact')
    report=dict(quarters=count,old_new_angular_scale_words_exact=True,roles={})
    for role,values in by_role.items():
        programs=states[role]
        S.need(set(ends[role].values())=={period},'Original120/96 first LOOP/END quarter must remain exact')
        null=sorted(set(range(4,37))-set(programs))
        S.need(all(np.array_equal(values[:,g-4].view(np.uint32),
                                np.repeat(rest[g-4][None],count,axis=0).view(np.uint32))for g in null),
               'Byte-reference true NULL entries preserve own rest words for every sample')
        r=dict(program_count=len(programs),NULL_games=null,first_control_quarters=ends[role])
        if slot=='IDLE':
            S.need(all(not q['ended']for p in programs.values()for q in p),
                   'No finite END substituted for the actual Idle jump')
            # Initial cubic setup and later loop entry need not be equivalent.
            # Preserve and report every difference rather than assuming closure.
            a,b=values[:481],values[480:961]
            differing=np.argwhere(a.view(np.uint32)!=b.view(np.uint32))
            r.update(first_vs_second_cycle_different_words=len(differing),
                first_vs_second_cycle_maximum_scalar_delta=float(np.abs(a.astype(float)-b.astype(float)).max()),
                first_cycle_difference=None if not len(differing)else differing[0].tolist(),
                second_cycle_checked_not_native_loop_qualification=True)
        else:
            S.need(all(not any(q['ended']for q in p[:period])and all(q['ended']for q in p[period:])
                       and all(q==p[period]for q in p[period:])for p in programs.values()),
                   'Actual byte END must stop state evolution and preserve every AObj operand/clock/cursor word')
            held=np.repeat(values[period:period+1],count-period,axis=0)
            S.need(np.array_equal(values[period:].view(np.uint32),held.view(np.uint32)),
                   'Every byte-driven finite-end/hold scalar word must remain exact')
            r.update(finite_END_quarter=period,held_samples=count-period,all_hold_scalar_and_AObj_words_exact=True,
                FIVE_GUN_source2e_minus5_return_unaccepted=True)
        report['roles'][role]=r
    return report


def state_check(cpu,pools,anims,entry,domain,values,programs,quarter,observation):
    state,error=OLD.check_state(cpu,pools,anims,entry,domain,values[quarter],quarter/4,observation=observation)
    actual=np.asarray([OLD.D.words(state['graph']['nodes'][g]['local_TRS_words'])for g in range(4,37)],np.float32)
    differing=np.argwhere(actual.view(np.uint32)!=values[quarter].view(np.uint32))
    observation.update(actual_scalar_different_words=len(differing),first_different_scalar=None if not len(differing)else differing[0].tolist())
    S.need(not len(differing),'Byte-driven Float32 scalar words differ; unchanged1e-4 guard is independently retained')
    for game,prediction in programs.items():
        predicted=prediction[quarter];actual=state['graph']['nodes'][game]
        expected={track:dict(kind=row['kind'],words=row['words'])for track,row in predicted['tracks'].items()}
        observed={row['track']:dict(kind=row['kind'],words=row['words'])for row in actual['AObjs']}
        observation.update(active_game=game,expected_byte_state=predicted)
        S.need(expected==observed,'Byte-driven actual AObj kind/inverse/elapsed/value/tangent words differ at '+str((game,quarter)))
        S.need((predicted['wait_word'],predicted['frame_word'],predicted['cursor'])==
               (actual['wait_word'],actual['frame_word'],actual['script_cursor']),
               'Byte-driven wait/frame/program cursor words differ at '+str((game,quarter)))
    return state,error


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole resource lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--mode',choices=['prefix','reference'],required=True)
    p.add_argument('--output',type=Path,required=True)
    for name in('prefix','prefix-root'):p.add_argument('--'+name,type=Path)
    for name in('prefix-sha256','prefix-root-sha256'):p.add_argument('--'+name)
    a=p.parse_args();ready=S.read(a.readiness);frozen(ready);authority()
    S.need(ready['actual_full_byte_reference']is None,'Never predeclare the reference result')
    if a.mode=='reference':
        S.need(ready['actual_scalar_prefix']is not None and ready['actual_scalar_prefix']==a.prefix_sha256 and
               ready['actual_scalar_prefix_root']==a.prefix_root_sha256 and S.sha(a.prefix)==a.prefix_sha256 and
               S.sha(a.prefix_root)==a.prefix_root_sha256,'Fresh all866/second-cycle/hold reference held until actual bounded native prefix/root')
        proof,review=S.read(a.prefix),S.read(a.prefix_root)
        S.need(proof['schema']=='trex-private-byte-Float32-native-scalar-prefix-v1'and proof['completed']and
               proof['pass_scalar_prefix_only']and proof['reader_sha256']==S.sha(B.__file__)and proof['probe_sha256']==S.sha(__file__)and
               S.sha(a.prefix.with_name('byte-scalar-arrays.npz'))==proof['arrays_sha256']and proof['all_scalar_Float32_words_exact']and
               (proof['selected_rows'],proof['intermediate_rows'],proof['ordinary_updates'])==(28,316,312)and
               proof['actual_new_LINEAR_kind2_and_native_opcodes_executed']and proof['all_byte_AObj_state_and_cursor_clock_words_exact']and
               review['schema']=='trex-root-actual-private-byte-scalar-prefix-review-v1'and
               review['actual_scalar_prefix_sha256']==a.prefix_sha256 and review['accepted_for_fresh_all866_byte_reference_only']and
               review['native_geometry_or_full866_native_budget_positive']is None,
               'Actual same-reader bounded native LINEAR/STEP/CUBIC proof permits reference-only stage')
    else:S.need(ready['actual_scalar_prefix']is None,'First scalar prefix must not borrow a previous run')
    protected=(OLD.ENC,P.BASE,F.NEUTRAL,WITNESS.parent)
    S.need(not a.output.exists()and all(a.output.resolve()!=p.resolve()and p.resolve()not in a.output.resolve().parents for p in protected),
           'Fresh isolated output; preserve every scalar/reference attempt and all source/packet evidence');a.output.mkdir(parents=True)
    result=dict(schema='trex-private-byte-Float32-native-scalar-prefix-v1'if a.mode=='prefix'else'trex-private-byte-Float32-reference-bank-v1',
        pass_scalar_prefix_only=False,completed=False,rows=[],intermediate=[],actual_point_queries=0,
        full866_native_timeout=None,full866_native_geometry_or_END_or_File_GPU_positive=None,
        FIVE_GUN_typed_source2e_minus5_return_still_unaccepted=True)
    cpu=None;buffers={};started=time.perf_counter()
    def save():S.write(a.output/'byte-scalar-result.json',result)
    try:
        profile,source=S.read(P.BASE/'profile.json'),S.read(P.BASE/'selected-native33-fit.json')
        rest=np.asarray([[j['bind_local_values'][k]for k in F.KEYS]for j in profile['joints']],np.float32)
        S.need(rest.shape==(33,9)and profile['own_Size']==.25 and profile['proposed_animation_flags']==8 and
               S.sha(P.BASE/'profile.json')==source['profile_sha256'],'Exact own33 Float32 rest/Size.25/profile8')
        enc=S.read(OLD.ENC/'original-clock-encoded866.json');encoding_root=S.read(OLD.ENC/'root-original-clock-encoded866-review-v1.json')
        S.need(S.sha(OLD.ENC/'original-clock-encoded866.json')==OLD.ENC_SHA and
               S.sha(OLD.ENC/'root-original-clock-encoded866-review-v1.json')==OLD.REVIEW_SHA and
               enc['completed']and enc['pass_encoded_world2']and enc['quarter_rows']==866 and
               encoding_root['actual_encoding_sha256']==OLD.ENC_SHA and
               encoding_root['accepted_for_original_clock_native_prefix_preparation_only']and
               not enc['endpoint_diagnostics']['FIVE_GUN']['source_2e_minus5_return_comparison'],
               'Actual immutable original-clock bytes only; no source return reclassification')
        if a.mode=='prefix':
            neutral=S.read(F.NEUTRAL/'native33-neutral-smoke.json');seed=neutral['descriptor_only_seed']
            S.need(S.sha(F.NEUTRAL/'main.bin')==seed['main_sha256']and S.sha(F.NEUTRAL/'character.bin')==seed['character_sha256'],
                   'Exact descriptor-only own seed bytes required')
            fighter=OLD.MF.load(F.NEUTRAL/'main.bin',F.NEUTRAL/'character.bin',*seed['main_heads'],seed['character_head'])
            attributes=OLD.JAT.joint_attrs(fighter)
            S.need(attributes['joints']==33 and attributes['animlock']==[0,0]and OLD.MF.f32(fighter.main,fighter.attr)==.25 and
                   attributes['setup']==profile['proposed_setup']and attributes['hidden']==profile['proposed_hidden_controls_only'],
                   'Actual Main descriptor8/zero locks/own profile remain unchanged')
            requests=(F.NEUTRAL/'main_reqlist.txt').read_text(encoding='utf-8').splitlines()
            S.need(requests.pop()=='END OF REQ LIST','Exact seed requests')
            rom=L.LoaderRom(P.ROM);result['format32_dependency']=L.literal_proof(rom);result['original_zero_locks']=P.zero_lock_native_contract(rom)
            S.need(S.sha(P.ROM)==L.ROM_SHA256 and all(hashlib.sha256(rom.block(lo,hi-lo)).hexdigest()==sha
                   for(lo,hi),sha in CODE.items()),'Captured actual allocator/parser/player words changed')
            result['native_code_ranges_sha256']={hex(lo)+'..'+hex(hi):sha for(lo,hi),sha in CODE.items()}
        native_linear=0;updates=0;kinds=collections.Counter()
        for slot,selected in SELECTED.items():
            packets={'original':((P.BASE/'animations'/(slot+'.bin')).read_bytes(),source['clips'][slot]['internal_head']),
                     'candidate':(Path(enc['clips'][slot]['path']).read_bytes(),8)}
            S.need(S.sha(Path(enc['clips'][slot]['path']))==enc['clips'][slot]['sha256']and
                   S.sha(P.BASE/'animations'/(slot+'.bin'))==source['clips'][slot]['sha256'],'Actual original/candidate packet changed')
            duration=120 if slot=='IDLE'else 96
            ledgers={};domains={}
            for role,(binary,head)in packets.items():
                unused,programs=OLD.B.programs(binary,head,duration,slot=='IDLE')
                ledgers[role]=[None if p is None else p['nontranslation_ledger']for p in programs]
                unused,domains[role]=OLD.program_domain(binary,head,duration,slot=='IDLE')
            for before,after in zip(ledgers['original'],ledgers['candidate']):
                S.need((after in(None,[])if before is None else before==after),
                       'Original angular/scale event clocks/opcodes/value/rate words changed')
            oldactive={g for g,v in domains['original'].items()if v};newactive={g for g,v in domains['candidate'].items()if v}
            S.need(len(oldactive)==(17 if slot=='IDLE'else 16)and newactive==oldactive|{26,31},
                   'Only actual original and two fixed leaf program domains are permitted')
            if a.mode=='reference':
                count=961 if slot=='IDLE'else 401
                by_role={};by_state={};by_end={}
                for role,(binary,head)in packets.items():
                    values,programs,ends=B.clip(binary,head,rest,count)
                    by_role[role]=values;by_state[role]=programs;by_end[role]=ends
                    buffers[role+'_'+slot+'_first']=values[:duration*4+1].copy()
                    buffers[role+'_'+slot+'_second_cycle_or_finite_hold']=values
                    statepath=a.output/(role+'_'+slot+'-reference-state.json')
                    S.write(statepath,dict(states=programs,first_control_quarters=ends))
                    result.setdefault('reference_state_archives_sha256',{})[statepath.name]=S.sha(statepath)
                result['rows'].append(dict(slot=slot,**reference_compare(slot,by_role,by_state,by_end,rest)))
                continue
            cpus={};refs={};states={};entries={};actual_arrays={}
            for role,(binary,head)in packets.items():
                refs[role]=B.clip(binary,head,rest,max(selected)+1);domain=domains[role]
                old_factory=P.C.ConstructorMips
                result['active_case']=dict(slot=slot,role=role,tick=0.,phase='cold actual constructor/loader/first player');save()
                cold_started=time.perf_counter()
                try:
                    P.C.ConstructorMips=ScalarMips;created,pools,anims,entry=P.install(rom,fighter,requests,1,binary,head,8)
                finally:P.C.ConstructorMips=old_factory
                S.need(not any(pc in created.traps for pc in(OLD.PLAYER,0x800E766C,0x8000BFE8,0x8000CCBC,0x8000BB04)),
                       'Actual native parser/player/speed path may not be trapped')
                cpus[role]=(created,pools,anims,domain);entries[role]=entry;actual_arrays[role]=[]
                result.setdefault('cold_entries',[]).append(dict(slot=slot,role=role,actual_entry=entry,
                    actual_program_count=len(refs[role][1]),actual_AObjs=len(anims.active),
                    cold_constructor_loader_firstplayer_seconds=time.perf_counter()-cold_started))
            for quarter in range(max(selected)+1):
                for role,(created,pools,anims,domain)in cpus.items():
                    cpu=created
                    result['active_case']=dict(slot=slot,role=role,tick=quarter/4,phase='ordinary native player'if quarter else'first loaded scalar state');save()
                    if quarter:
                        update_started=time.perf_counter();cpu.run(OLD.PLAYER,a0=C.O,limit=700000);updates+=1
                        result.setdefault('ordinary_update_timings',[]).append(dict(slot=slot,role=role,quarter=quarter,
                            seconds=time.perf_counter()-update_started))
                    values,programs,unused=refs[role]
                    result['active_case']['phase']='independent byte scalar/AObj/cursor/clock comparison';save()
                    result['active_comparison']={}
                    state,error=state_check(cpu,pools,anims,entries[role],domain,values,programs,quarter,result['active_comparison']);states[role]=state
                    local=np.asarray([OLD.D.words(state['graph']['nodes'][g]['local_TRS_words'])for g in range(4,37)],np.float32)
                    actual_arrays[role].append(local)
                    for node in state['graph']['nodes'].values():
                        for obj in node['AObjs']:kinds[(role,obj['kind'])]+=1
                    result['intermediate'].append(dict(slot=slot,role=role,tick=quarter/4,maximum_scalar_error=error,
                        all_byte_AObj_state_and_cursor_clock_words_exact=True,actual_AObjs=len(anims.active)))
                    if quarter in selected:result['rows'].append(dict(slot=slot,role=role,tick=quarter/4,actual_state=state))
                for game,row in states['candidate']['graph']['nodes'].items():
                    old=states['original']['graph']['nodes'][game]
                    S.need(all(row['local_TRS_words'][i]==old['local_TRS_words'][i]for i in OLD.ANGULAR_SCALE),
                           'Actual old/new angular or scale words changed; no normalization')
                save()
            for role,values in actual_arrays.items():buffers[role+'_'+slot+'_actual_prefix']=np.asarray(values,np.float32)
            candidate=cpus['candidate'][0];native_linear+=candidate.actual_linear_arithmetic[0x8000CDA4]
            result.setdefault('native_opcode_counts',[]).append(dict(slot=slot,role='candidate',
                LINEAR_MUL= candidate.actual_linear_arithmetic[0x8000CD9C],LINEAR_ADD=candidate.actual_linear_arithmetic[0x8000CDA4]))
        if a.mode=='prefix':
            S.need((len(result['rows']),len(result['intermediate']),updates)==(28,316,312)and
                   native_linear>0 and kinds['candidate',2]>0 and kinds['original',1]>0 and kinds['original',3]>0 and
                   all(r['LINEAR_MUL']==r['LINEAR_ADD']and r['LINEAR_ADD']>0 for r in result['native_opcode_counts']),
                   'Complete fresh scalar prefix and actual new LINEAR execution required')
            result.update(pass_scalar_prefix_only=True,selected_rows=28,intermediate_rows=316,ordinary_updates=312,
                actual_new_LINEAR_kind2_and_native_opcodes_executed=True,all_byte_AObj_state_and_cursor_clock_words_exact=True,
                all_scalar_Float32_words_exact=True,maximum_scalar_error=max(r['maximum_scalar_error']for r in result['intermediate']),
                actual_kind_counts={str(k):v for k,v in kinds.items()},no_geometry_or_cache_mode_override_or_pose_injection=True)
        else:
            S.need(all(sum(len(buffers[role+'_'+slot+'_first'])for slot in SELECTED)==866 for role in packets),
                   'Complete first866 byte samples for each peer required')
            result.update(reference_only_completed=True,first_bank_quarters=866,second_Idle_quarters=961,finite_plus_hold_quarters=401,
                actual_native_full_cycles_END_or_finite_hold_accepted=False)
        np.savez_compressed(a.output/'byte-scalar-arrays.npz',**buffers);frozen(ready)
        result.update(completed=True,arrays_sha256=S.sha(a.output/'byte-scalar-arrays.npz'),reader_sha256=S.sha(B.__file__),
            probe_sha256=S.sha(__file__),execution_readiness_sha256=S.sha(a.readiness),
            arithmetic_witness_sha256=WITNESS_SHA,arithmetic_root_sha256=ARITHMETIC_ROOT_SHA,
            shared_readers_writers_source_Main_all_packets_flags8_clocks120_96_unchanged=True,seconds=time.perf_counter()-started)
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc();cpu=getattr(error,'actual_constructor_cpu',cpu)
        if cpu is not None:result['pre_restore_fault_context']=getattr(cpu,'actual_fault_context',OLD.fault_context(cpu,'Byte scalar comparison'))
        save();raise


if __name__=='__main__':main()
