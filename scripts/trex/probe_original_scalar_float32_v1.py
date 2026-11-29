"""Original-peer-only native arithmetic witness; zero geometry/candidate queries."""
import argparse,collections,hashlib,importlib.util,os,struct,sys,time,traceback
from pathlib import Path
from types import SimpleNamespace
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
path=ROOT/'artifacts/trex/original-clock-native-prefix-preparation-v1/proposed/probe_original_clock_native_prefix_v1.py'
spec=importlib.util.spec_from_file_location('frozen_trex_original_clock_prefix_for_scalar_diagnosis',path)
OLD=importlib.util.module_from_spec(spec);spec.loader.exec_module(OLD)
from scripts.trex import native_scalar_value_f32_v1 as V
S,P,F,L,C=OLD.S,OLD.P,OLD.F,OLD.L,OLD.C
BASE_CPU=C.ConstructorMips
NEGATIVE=ROOT/'artifacts/trex/original-clock-native-prefix-v1/native-prefix.json'
NEGATIVE_SHA='c2de301f7c7824e6bb3ec00b933ab9d35a67fc94be3ebf12563a24708b83ad79'
ROOT_REVIEW=NEGATIVE.with_name('root-original-peer-prefix-negative-review-v1.json')
ROOT_SHA='acedd84f0ac1b118a08b58fb7efa18d7b23c580820fcc0b941021411184866b2'
CODE_RANGE=(0x8000CCBC,0x8000CF6C)
CODE_SHA='05bf54e8a47a9d2c10b625888f6deb8577071c615a0ff8d6fd4824ba75310315'
SELECTED={'IDLE':(0,1,2,3,4),'FIVE_GUN':(0,1,2,3,4,32,33,36)}
TRACE_GAMES={12,13,19,21,34}
CHANNELS={1:0,2:1,3:2,5:3,6:4,7:5,8:6,9:7,10:8}
ENTRY_PCS={0x800E766C,0x8000BFE8,0x80008E78,0x8000CCBC}
CREATION_LABEL={}


class ObservedMips(BASE_CPU):
    def __init__(self,*args,**kwargs):
        self.scalar_label=dict(CREATION_LABEL);self.scalar_trace=[];self.scalar_entries=collections.Counter();self.inside_ordinary=0
        super().__init__(*args,**kwargs)
    def peek(self,address,size=4):
        found=self.region(address,size)
        return None if found is None else int.from_bytes(found[0][found[1]:found[1]+size],'big')
    def tag(self):
        dobj,aobj=self.r[7],self.r[16];part=self.peek(dobj+0x84);game=None if part is None else self.peek(part+0xD,1)
        operands=[self.peek(aobj+off)for off in range(8,0x20,4)]
        if game not in TRACE_GAMES or any(x is None for x in operands):return None
        return dict(game=game,dobj=hex(dobj),aobj=hex(aobj),track=self.peek(aobj+4,1),kind=self.peek(aobj+5,1),aobj_operand_words=operands)
    def read(self,address,size=4,*,instruction=False):
        result=super().read(address,size,instruction=instruction)
        if instruction and not self.inside_ordinary:
            if address in ENTRY_PCS:self.scalar_entries[address]+=1
            op=result>>26;is_control=op in(2,3,4,5,6,7,20,21,22,23)or(op==0 and result&63 in(8,9))or(op==17 and result>>21&31==8)
            if CODE_RANGE[0]<=address<CODE_RANGE[1]and is_control and self.scalar_label.get('selected'):
                tag=self.tag()
                if tag is not None:self.scalar_trace.append(dict(label=dict(self.scalar_label),pc=hex(address),word=hex(result),
                    instruction_class='actual_control_fetch',condition=self.condition,**tag))
        return result
    def ordinary(self,pc):
        observe=CODE_RANGE[0]<=pc<CODE_RANGE[1]and self.scalar_label.get('selected');tag=self.tag()if observe else None
        before=self.f.copy()if tag is not None else None;condition=self.condition
        self.inside_ordinary+=1
        try:answer=super().ordinary(pc)
        finally:self.inside_ordinary-=1
        if tag is not None:
            instruction=self.rom.word(pc);row=dict(label=dict(self.scalar_label),pc=hex(pc),word=hex(instruction),
                instruction_class='actual_ordinary_step',condition_before=condition,condition_after=self.condition,
                changed_FPR_words=[[i,before[i],self.f[i]]for i in range(32)if before[i]!=self.f[i]],**tag)
            if instruction>>26==17 and instruction>>21&31==16 and instruction&63 in(0,1,2,3):
                fs,ft,fd=instruction>>11&31,instruction>>16&31,instruction>>6&31
                row.update(arithmetic={0:'ADD.S',1:'SUB.S',2:'MUL.S',3:'DIV.S'}[instruction&63],
                    operand_registers=[fs,ft],operand_words=[before[fs],before[ft]],result_register=fd,result_word=self.f[fd])
            self.scalar_trace.append(row)
        return answer
    def run(self,*args,**kwargs):
        try:return super().run(*args,**kwargs)
        except BaseException:
            if not hasattr(self,'actual_fault_context'):self.actual_fault_context=OLD.fault_context(self,'Original peer scalar witness BEFORE caller restore')
            raise


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    parser=argparse.ArgumentParser();parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();ready=S.read(a.readiness);F.frozen(ready)
    S.need(S.sha(NEGATIVE)==NEGATIVE_SHA and S.sha(ROOT_REVIEW)==ROOT_SHA,'Actual original-peer-only negative/root literals required')
    negative,review=S.read(NEGATIVE),S.read(ROOT_REVIEW)
    S.need(not negative['completed']and not negative['pass_prefix_only']and negative['actual_point_queries']==8700 and len(negative['rows'])==3 and
           review['actual_native_prefix_sha256']==NEGATIVE_SHA and review['original1e_minus4_scalar_guard_unchanged']and
           review['accepted_for_independent_reference_native_Float32_arithmetic_diagnosis_only']and
           review['native_fresh9_full866_timeout_END_return_File_GPU_positive']is None,'Actual old scalar failure never becomes a completed prefix')
    S.need(CODE_SHA is not None and len(CODE_SHA)==64,'Actual captured inline player code literal required')
    protected=(OLD.ENC,P.BASE,F.NEUTRAL,OLD.CONST,NEGATIVE.parent)
    S.need(not a.output.exists()and all(a.output.resolve()!=p.resolve()and p.resolve()not in a.output.resolve().parents for p in protected),
           'Fresh isolated original-peer arithmetic witness output required');a.output.mkdir(parents=True)
    result=dict(schema='trex-original-program-peer-native-Float32-scalar-witness-v1',diagnostic_completed=False,rows=[],
        actual_original_peer_points=0,new_candidate_installed=False,new_candidate_points=0,
        actual_new9_full866_timeout_END_return_File_GPU_positive=None,shared_reader_or_packet_or_source_changed=False)
    cpu=None;trace_records=[];started=time.perf_counter()
    def save():S.write(a.output/'original-scalar-witness.json',result)
    try:
        subject=F.subject(ready);profile,proof=subject['profile'],subject['proof'];neutral=S.read(F.NEUTRAL/'native33-neutral-smoke.json')
        seed=neutral['descriptor_only_seed'];fighter=OLD.MF.load(F.NEUTRAL/'main.bin',F.NEUTRAL/'character.bin',*seed['main_heads'],seed['character_head'])
        requests=(F.NEUTRAL/'main_reqlist.txt').read_text().splitlines();S.need(requests.pop()=='END OF REQ LIST','Exact ordered seed requests required')
        rom=L.LoaderRom(P.ROM);result['format32_dependency']=L.literal_proof(rom);result['zero_lock_contract']=P.zero_lock_native_contract(rom)
        S.need(S.sha(P.ROM)==L.ROM_SHA256 and hashlib.sha256(rom.block(CODE_RANGE[0],CODE_RANGE[1]-CODE_RANGE[0])).hexdigest()==CODE_SHA,
               'Actual unchanged native inline player words required')
        result['actual_player_code_sha256']=CODE_SHA;result['actual_negative_sha256']=NEGATIVE_SHA;result['actual_negative_root_sha256']=ROOT_SHA
        actual_kinds=collections.Counter();old_guard_rejects=[];maximum_word_error=0
        for slot,selected in SELECTED.items():
            info=proof['clips'][slot];binary=(P.BASE/'animations'/(slot+'.bin')).read_bytes();duration=120 if slot=='IDLE'else 96;loop=slot=='IDLE'
            S.need(S.sha(P.BASE/'animations'/(slot+'.bin'))==info['sha256'],'Unmodified original peer packet changed')
            unused,domain=OLD.program_domain(binary,info['internal_head'],duration,loop)
            expected=S.decoded_clip(binary,info['internal_head'],subject['rest'],max(selected)+1)
            CREATION_LABEL.clear();CREATION_LABEL.update(slot=slot,quarter=0,tick=0.,selected=True,phase='original cold actual loader/first player')
            old_factory=P.C.ConstructorMips
            try:
                P.C.ConstructorMips=ObservedMips;cpu,pools,anims,entry=P.install(rom,fighter,requests,1,binary,info['internal_head'],8)
            finally:P.C.ConstructorMips=old_factory
            S.need(type(cpu)is ObservedMips and not any(pc in cpu.traps for pc in(OLD.PLAYER,0x8000CCBC,0x8000CDB4,0x8000CE34,0x8000BFE8)),
                'Observer must not add parser/player/arithmetic result traps')
            result.setdefault('cold_entries',[]).append(dict(slot=slot,entry=entry,actual_allocator_calls=anims.allocations,
                native_initializer_fetches=cpu.scalar_entries[0x80008E78],actual_native_setup_counts=dict(cpu.native_entries)))
            for quarter in range(max(selected)+1):
                tick=quarter/4;cpu.scalar_label=dict(slot=slot,quarter=quarter,tick=tick,selected=quarter in selected,phase='original ordinary sequential player')
                if quarter:cpu.run(OLD.PLAYER,a0=C.O,limit=700000)
                state=L.state(cpu,pools,anims);nodes=state['graph']['nodes'];actual=np.asarray([OLD.D.words(nodes[g]['local_TRS_words'])for g in range(4,37)],np.float32)
                old_error=float(np.abs(actual-expected[quarter]).max());old_rejected=False
                try:OLD.check_state(cpu,pools,anims,entry,domain,expected[quarter],tick)
                except ValueError as error:
                    S.need(str(error)=='Actual new parser/player differs from independent byte reader'and old_error>1e-4,
                           'Unexpected original structural/parser guard failure; never admit it as arithmetic')
                    old_rejected=True;old_guard_rejects.append(dict(slot=slot,tick=tick,old_error=old_error,original_guard_still_rejected=True))
                checks=[]
                for game,node in nodes.items():
                    for obj in node['AObjs']:
                        S.need(obj['track']in CHANNELS,'No interpolation-path substitution in scalar witness')
                        prediction=V.evaluate(obj['kind'],obj['words']);actual_word=node['local_TRS_words'][CHANNELS[obj['track']]]
                        equal=prediction['value_word']==actual_word;maximum_word_error=max(maximum_word_error,abs(prediction['value_word']-actual_word))
                        actual_kinds[obj['kind']]+=1
                        checks.append(dict(game=game,track=obj['track'],kind=obj['kind'],native_operand_words=obj['words'],
                            actual_value_word=actual_word,predicted_Float32_value_word=prediction['value_word'],all_value_words_exact=equal,
                            native_operation_predictions=prediction['operations']if quarter in selected and game in TRACE_GAMES else []))
                        if not equal:
                            result['first_formula_word_failure']=dict(slot=slot,tick=tick,check=checks[-1]);save()
                        S.need(equal,'Captured-native-operand Float32 expression differs; preserve exact counterexample')
                result.setdefault('intermediate',[]).append(dict(slot=slot,tick=tick,old_double_reader_maximum=old_error,
                    original1e_minus4_guard_rejected=old_rejected,actual_AObjs=len(anims.active),all_captured_operand_native_value_words_exact=True))
                if quarter in selected:
                    result['rows'].append(dict(slot=slot,tick=tick,actual_state=state,old_independent_channels=expected[quarter].tolist(),checks=checks))
                if slot=='IDLE'and quarter==1:
                    actual_node=nodes[34];captured=negative['active_parser_original_peer']['actual_state']['graph']['nodes']['34']
                    S.need(actual_node['local_TRS_words'][3]==captured['local_TRS_words'][3]==0x44E04D28 and
                           V.word(expected[quarter,30,3])==0x44E04D29 and
                           next(obj['words']for obj in actual_node['AObjs']if obj['track']==5)==
                           next(obj['words']for obj in captured['AObjs']if obj['track']==5),
                           'Exact original game34TX one-ULP failure/operands must reproduce')
                    result['exact_saved_game34TX_quarter_failure_reproduced']=True
                save()
            S.need(cpu.scalar_entries[0x80008E78]==anims.allocations and anims.allocations==len(anims.active),
                   'Actual initializer must execute for every bounded native allocator result, no synthetic AObj construction')
            owned={}
            for game,pointer in L.pointers(cpu,pools).items():
                obj=cpu.peek(pointer+0x6C)
                while obj:
                    S.need(obj in anims.active and obj not in owned,'Actual native AObj list ownership differs')
                    owned[obj]=game;obj=cpu.peek(obj)
            S.need(all(int(row['aobj'],16)in owned and owned[int(row['aobj'],16)]==row['game']for row in cpu.scalar_trace),
                   'Arithmetic observer must follow actual owned native DObj/AObj pairs')
            if cpu.scalar_trace and(not trace_records or trace_records[-1]is not cpu.scalar_trace[-1]):trace_records.extend(cpu.scalar_trace)
        S.need(len(result['rows'])==13 and len(result['intermediate'])==42 and any(r['slot']=='IDLE'and r['tick']==.25 for r in old_guard_rejects),
               'All13 selected/42 intermediate original-peer states and retained exact old rejection required')
        # Compare every selected native arithmetic step to its independent
        # elementary operation and to the PC-tagged AObj expression above.
        arithmetic=0;expression_steps=0;expression_sequences={}
        for row in trace_records:
            if 'arithmetic'not in row:continue
            left,right=map(V.value,row['operand_words']);op=row['arithmetic']
            predicted=V.word(left+right if op=='ADD.S'else left-right if op=='SUB.S'else left*right if op=='MUL.S'else left/right)
            S.need(predicted==row['result_word'],'Actual elementary native FPU rounding differs; do not change a reader')
            row['elementary_Float32_word_exact']=True;arithmetic+=1
            expression=V.evaluate(row['kind'],row['aobj_operand_words'])
            operation=next((item for item in expression['operations']if item['pc']==row['pc']),None)
            if operation is not None:
                S.need(operation['operation']==row['arithmetic']and operation['operand_words']==row['operand_words']and
                       operation['result_word']==row['result_word'],
                       'Actual native operand/operation order differs from proposed private expression')
                row['AObj_expression_operands_and_result_words_exact']=True;expression_steps+=1
                key=(row['label']['slot'],row['label']['quarter'],row['game'],row['track'],row['aobj'])
                seq=expression_sequences.setdefault(key,dict(actual=[],expected=[item['pc']for item in expression['operations']]))
                seq['actual'].append(row['pc'])
        for sequence in expression_sequences.values():
            expected=sequence['expected'];actual=sequence['actual']
            S.need(len(actual)%len(expected)==0 and actual==expected*(len(actual)//len(expected)),
                   'Actual complete ordered native value-expression blocks differ')
        S.need(arithmetic>0 and expression_steps>0 and trace_records and
               any(key[:4]==('IDLE',1,34,5)for key in expression_sequences),
               'Actual native arithmetic/expression trace including original game34TX quarter required')
        trace_path=a.output/'actual-native-player-instructions.json';S.write(trace_path,trace_records);F.frozen(ready)
        result.update(diagnostic_completed=True,native_instruction_trace_sha256=S.sha(trace_path),native_arithmetic_steps=arithmetic,
            actual_kind_observation_counts=dict(actual_kinds),old_unchanged_guard_rejections=old_guard_rejects,
            actual_expression_steps=expression_steps,actual_ordered_expression_blocks=len(expression_sequences),
            maximum_captured_operand_value_word_difference=maximum_word_error,
            captured_operand_formula_does_not_qualify_a_complete_independent_byte_reader=True,
            original_program_scalar_reference_only_no_new_candidate_or_geometry_credit=True,
            shared_readers_writers_source_packets_Main_flags8_descriptor8_unchanged=True,
            actual_full_reader_fix_or_newprefix_pass=None,seconds=time.perf_counter()-started,helper_sha256=S.sha(__file__))
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc();cpu=getattr(error,'actual_constructor_cpu',cpu)
        if cpu is not None:
            result['pre_restore_fault_context']=getattr(cpu,'actual_fault_context',OLD.fault_context(cpu,'Original-peer scalar diagnostic'))
            if cpu.scalar_trace and(not trace_records or trace_records[-1]is not cpu.scalar_trace[-1]):trace_records.extend(cpu.scalar_trace)
        if trace_records:S.write(a.output/'partial-native-player-instructions.json',trace_records)
        save();raise


if __name__=='__main__':main()
