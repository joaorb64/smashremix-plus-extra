"""Original FGM73 plus exact native effect13 globals in an empty cosmetic pool.

No effect/player/constructor/math result is trapped. Two four-byte fixture
cells are explicit: captured Accessibility scratch and zero EF free capacity.
Native noforce/free<5, constructor NULL handling, parser and scratch clear run.
This is not a model of live EF residency or GPU/rendering availability.
"""
import hashlib
import struct
from scripts.rodman import crouch_av_service_v6 as AUDIO
from scripts.rodman.kit_native_fixture import O,FP,remember_fault
from scripts.rodman.kit_compiled_fixture import MOTION
from scripts.rodman import crouch_contract as C

# Preserve the original audio callback and its exact three corruption controls.
validate_submission=AUDIO.validate_submission
native_callsite=AUDIO.native_callsite
COMMAND,RESOURCE=AUDIO.COMMAND,AUDIO.RESOURCE
EFFECT_COMMAND,EFFECT_ID,EFFECT_OFFSET=0x98003400,13,0x240
FREE_COUNT=0x801313C0
NOFORCE=0x800FD4B8
ALLOC=0x800FD43C
CTOR=0x800FF3F4
ACTUAL_ENTRY40_POSITIVE=ACTUAL_SMOKE243_POSITIVE=ACTUAL_FULL1690_POSITIVE=None
EFFECT_WORDS={
    0x800EAF94:0x0C03FCFD,0x800FF408:0x0C03F52E,
    0x800FF3F4:0x27BDFFD0,0x800FF3F8:0xAFBF001C,0x800FF3FC:0xAFB00018,
    0x800FF400:0xAFA40030,0x800FF404:0xAFA50034,0x800FF40C:0xAFA60038,
    0x800FF410:0x14400003,0x800FF414:0x00408025,0x800FF418:0x10000058,0x800FF41C:0x00001025,
    0x800FF57C:0x8FBF001C,0x800FF580:0x8FB00018,0x800FF584:0x27BD0030,
    0x800FF588:0x03E00008,0x800FF58C:0,
    0x800FD4B8:0x27BDFFE8,0x800FD4BC:0xAFBF0014,0x800FD4C0:0x0C03F50F,0x800FD4C4:0x00002025,
    0x800FD4C8:0x8FBF0014,0x800FD4CC:0x27BD0018,0x800FD4D0:0x03E00008,0x800FD4D4:0,
    0x800FD43C:0x14800009,0x800FD440:0x3C058013,0x800FD444:0x3C048013,0x800FD448:0x248413C0,
    0x800FD44C:0x8C8E0000,0x800FD450:0x29C10005,0x800FD454:0x10200003,0x800FD458:0,
    0x800FD45C:0x03E00008,0x800FD460:0x00001025,
}


def need(ok,message):
    if not ok:raise ValueError(message)


def context_contract(player):
    labels=player.labels;names=['Accessibility.ParamMakeEffect.'+n for n in('save_gobj','clear_gobj','gobj','_return_1','_return_2')]
    need(all(n in labels for n in names),'Actual captured Accessibility symbols required')
    save,clear,scratch,back1,back2=[labels[n]for n in names]
    jump=lambda address:0x08000000|((address>>2)&0x3FFFFFF)
    need(clear==save+0x14 and scratch==save+0x28 and back1==0x800EABFC and back2==0x800EB390,
        'Actual captured scratch/store/clear layout changed')
    words={save:0x3C010000|(scratch>>16),save+4:0x34210000|(scratch&65535),save+8:0xAC2F0000,
        save+12:jump(back1),save+16:0x24010049,clear:0x3C100000|(scratch>>16),clear+4:0x36100000|(scratch&65535),
        clear+8:0xAE000000,clear+12:jump(back2),clear+16:0x8FB00018,scratch:0,
        0x800EABF4:jump(save),0x800EABF8:0x00001825,0x800EB388:jump(clear),0x800EB38C:0x8FBF001C,
        **EFFECT_WORDS}
    need(all(player.rom.word(pc)==word for pc,word in words.items()),'Actual native Accessibility/effect13/noforce words differ')
    need(C.digest(player.motion)==AUDIO.MOTION_SHA256 and
        int.from_bytes(player.motion[EFFECT_OFFSET:EFFECT_OFFSET+4],'big')==EFFECT_COMMAND and
        int.from_bytes(player.motion[AUDIO.EVENT:AUDIO.EVENT+4],'big')==AUDIO.COMMAND,
        'Retained original FGM73/GFX13 stream changed')
    landing=[row for row in player.rows.values() if row['slot']=='LANDING_SPECIAL']
    need(len(landing)==1 and landing[0]['action']==0x3B and landing[0]['flags']==1,
        'Unique actual retained landing row required')
    need(all(int.from_bytes(player.motion[EFFECT_OFFSET+off:EFFECT_OFFSET+off+4],'big')==0
             for off in (4,8,12,16)), 'Original three effect arguments and following EOF changed')
    return dict(scratch=scratch,save_pc=save+8,clear_pc=clear+8,initial_scratch=0,free_count=FREE_COUNT,
        declared_cosmetic_EF_capacity=0,declared_free_count=0,not_live_EF_memory=True,
        actual_landing_row_index=landing[0]['index'],effect_command_bytes=16,
        no_effect_result_or_constructor_trap=True,source_effect_id=13,source_effect_offset=EFFECT_OFFSET,
        actual_native_words={hex(pc):hex(word)for pc,word in words.items()})


def validate_effect_request(player,row,contract):
    need(row['caller']==0x800DFBBC and row['effect_id']==13 and row['owner']==O and row['FP']==FP and
        row['character_id']==player.own_id and
        row['resource_row_index']==contract['actual_landing_row_index'] and
        row['native_status']==0x3B and row['observed_native_status_store_actions'] and
        row['observed_native_status_store_actions'][-1]==0x3B and
        ((row['native_status_scope']=='body_loader_status_store_only' and not row['completed_status_actions']) or
         (row['native_status_scope']=='native_status_lifecycle_then_body_load' and
          row['completed_status_actions'] and row['completed_status_actions'][-1]==0x3B)) and
        row['source_command']==row['native_header_word']==EFFECT_COMMAND and row['command_pointer']==MOTION+EFFECT_OFFSET and
        row['advanced_script_pointer']==MOTION+EFFECT_OFFSET+16 and row['scratch_before']==0 and
        row['declared_free_count']==0 and contract['declared_cosmetic_EF_capacity']==0,
        'Undeclared effect caller/resource/source/owner/capacity; no broad cosmetic service')


class EffectContextMixin:
    """Observe native accesses/branches only; execute the original instructions."""
    def _effect_raw(self,address,size=4):
        return super().read(address,size)

    def read(self,address,size=4,*,instruction=False):
        contract=getattr(self,'effect_context_contract',None)
        if contract and instruction and address in (ALLOC,0x800FD45C,0x800FF418):
            word=super().read(address,size,instruction=instruction)
            self._effect_control_fetch(address,word,size)
            return word
        if contract and not instruction:
            if address in(FREE_COUNT-4,FREE_COUNT+4):
                raise ValueError('Effect pool head/particle bank outside declared zero-capacity branch')
            if address==FREE_COUNT:
                try:
                    need(size==4 and self.pc==0x800FD44C and self.r[31]==0x800FD4C8 and
                        self.effect_native_counts['nonforce_false_entry']==1 and self.effect_native_counts['free_count_reads']==0,
                        'Unexpected EF free-count reader/call chain')
                    need(self._effect_raw(contract['scratch'])==FP and len(self.effect_requests)==1 and
                        self._effect_raw(FP+0x24)==self.effect_requests[0]['native_status'],
                        'Native effect scratch/status no longer belongs to actual landing')
                    value=super().read(address,size,instruction=instruction)
                    need(value==0,'Declared empty cosmetic capacity mutated')
                    self.effect_native_counts['free_count_reads']+=1
                    return value
                except BaseException:
                    remember_fault(self,'actual native effect13 free-count read before any restore');raise
        return super().read(address,size,instruction=instruction)

    def _effect_control_fetch(self,pc,word,size):
        """Observe only actual control-word fetches; return no branch result.

        Mips.run dispatches BNE/JR/BEQ without ordinary(). Noncontrol double
        fetches therefore stay in ordinary() and cannot duplicate these counts.
        """
        try:
            need(size==4 and self.pc==pc and word==EFFECT_WORDS[pc],
                'Actual native effect control fetch/word differs')
            if pc==ALLOC:
                need(self.r[4]==0 and self.r[31]==0x800FD4C8 and
                    self.effect_native_counts['GetEffectNoForce']==1 and
                    self.effect_native_counts['nonforce_false_entry']==0,
                    'Actual noforce entry argument/chain or unique control fetch changed')
                self.effect_native_counts['nonforce_false_entry']+=1
            elif pc==0x800FD45C:
                need(self.r[31]==0x800FD4C8 and self.effect_native_counts['free_count_reads']==1 and
                    self.effect_native_counts['native_free_lt5_branch']==0,
                    'Native free<5 JR must follow exact zero read once')
                self.effect_native_counts['native_free_lt5_branch']+=1
            else:
                need(self.r[2]==0 and self.effect_native_counts['native_NULL_return']==1 and
                    self.effect_native_counts['native_ctor_NULL_branch']==0,
                    'Native DustHeavyDouble NULL branch must fetch once after real NULL return')
                self.effect_native_counts['native_ctor_NULL_branch']+=1
        except BaseException:
            remember_fault(self,'Actual native effect control fetch BEFORE branch execution/restoration');raise

    def write(self,address,value,size=4):
        contract=getattr(self,'effect_context_contract',None)
        if contract and address==FREE_COUNT:raise ValueError('Native path attempted to mutate zero-capacity EF count')
        if contract and address==contract['scratch']:
            try:
                need(size==4 and((self.pc==contract['save_pc'] and value==FP and self._effect_raw(address)==0)or
                    (self.pc==contract['clear_pc'] and value==0 and self._effect_raw(address)==FP and
                     self.effect_native_counts['native_NULL_return']==1)), 'Unexpected Accessibility scratch write/caller/value')
                before=self._effect_raw(address);super().write(address,value,size)
                self.effect_scratch_writes.append(dict(native_pc=hex(self.pc),before=before,after=self._effect_raw(address),size=size))
                return
            except BaseException:
                remember_fault(self,'actual native Accessibility scratch write before any restore');raise
        return super().write(address,value,size)

    def ordinary(self,pc):
        self.pc=pc
        contract=getattr(self,'effect_context_contract',None)
        if contract:
            try:
                if pc==0x800EABDC:
                    advanced=self._effect_raw(FP+0x86C)
                    row=dict(caller=self.r[31]-8,effect_id=self.r[5],owner=self.r[4],FP=self._effect_raw(O+0x84),
                        native_status=self._effect_raw(FP+0x24),character_id=self._effect_raw(FP+8),
                        resource_row_index=self._effect_raw(FP+0x28),
                        completed_status_actions=[record['actual_native_status'] for record in self.status_lifecycle],
                        observed_native_status_store_actions=[record['actual_native_status'] for record in self.effect_status_stores],
                        native_status_scope='native_status_lifecycle_then_body_load' if self.status_lifecycle else 'body_loader_status_store_only',
                        command_pointer=advanced-16,source_command=self._effect_raw(advanced-16),native_header_word=self.r[9],
                        advanced_script_pointer=advanced,scratch_before=self._effect_raw(contract['scratch']),
                        declared_free_count=self._effect_raw(FREE_COUNT),native_body_clock=self.float_at(O+0x78))
                    self.effect_attempts.append(dict(row))
                    validate_effect_request(self.effect_player,row,contract)
                    need(not self.effect_requests,'Only one original landing effect13 per fixture is declared')
                    self.effect_requests.append(row);self.effect_native_counts['ftParamMakeEffect_entry']+=1
                elif pc==CTOR:
                    need(len(self.effect_requests)==1 and self._effect_raw(contract['scratch'])==FP and self.r[31]-8==0x800EAF94,
                        'Actual effect13 dispatch/constructor changed')
                    self.effect_native_counts['DustHeavyDouble_ctor']+=1
                elif pc==NOFORCE:
                    need(self.r[31]-8==0x800FF408 and self.effect_native_counts['DustHeavyDouble_ctor']==1,
                        'Unexpected effect allocation caller; zero-capacity scope is effect13 only')
                    self.effect_native_counts['GetEffectNoForce']+=1
                elif pc==0x800FD4C8:
                    need(self.r[2]==0 and self.effect_native_counts['native_free_lt5_branch']==1,
                        'Actual native allocator did not return NULL through its own early branch')
                    self.effect_native_counts['native_NULL_return']+=1
                elif pc in(0x800FD4D8,0x800FD4F8,0x800CE9E8):
                    raise ValueError('Undeclared force/free/particle path outside empty effect13 scope')
            except BaseException:
                remember_fault(self,'actual native effect13 branch/constructor before any restore')
                self.actual_fault_context['actual_effect_attempts']=list(self.effect_attempts)
                raise
        result=super().ordinary(pc)
        if contract and pc==0x800E6F9C and self.r[17]==FP:
            try:
                need(self.effect_player.rom.word(pc)==0xAE2B0024 and self._effect_raw(FP+0x24)==self.r[11],
                    'Observed real body/status native store differs')
                self.effect_status_stores.append(dict(native_pc=hex(pc),actual_native_status=self._effect_raw(FP+0x24),
                    native_source_register_action=self.r[11],status_lifecycle_count=len(self.status_lifecycle)))
            except BaseException:
                remember_fault(self,'actual native status store observation before restore');raise
        return result


def install(player,c):
    contract=context_contract(player)
    # These exact two mutable cells are fixture environment, not ROM rewrites.
    for address in(contract['scratch'],FREE_COUNT):
        need(c.region(address,4)is None,'Refuse overlapping preexisting mutable effect global')
    c.map(contract['scratch'],player.rom.block(contract['scratch'],4));c.map(FREE_COUNT,bytes(4))
    c.effect_context_contract=contract;c.effect_player=player
    from collections import Counter
    c.effect_native_counts=Counter();c.effect_scratch_writes=[];c.effect_requests=[];c.effect_attempts=[];c.effect_status_stores=[]
    need(all(pc not in c.traps for pc in(0x800EABDC,CTOR,NOFORCE,ALLOC,0x800DFBBC)),
        'Effect/parser/constructor/allocator native result may not be trapped')
    AUDIO.install(player,c)


def report(c):
    contract=c.effect_context_contract
    scratch=c._effect_raw(contract['scratch']);free=c._effect_raw(FREE_COUNT)
    need(scratch==free==0,'Scratch must be natively cleared and empty cosmetic capacity unchanged')
    if c.effect_requests:
        names=('ftParamMakeEffect_entry','DustHeavyDouble_ctor','GetEffectNoForce','nonforce_false_entry',
            'free_count_reads','native_free_lt5_branch','native_NULL_return','native_ctor_NULL_branch')
        need(all(c.effect_native_counts[n]==1 for n in names) and len(c.effect_scratch_writes)==2,
            'Complete actual native effect13/early-NULL/store/clear path required')
    else:need(not c.effect_native_counts and not c.effect_scratch_writes,'A non-effect fixture acquired cosmetic activity')
    return dict(contract=contract,requests=c.effect_requests,native_counts=dict(c.effect_native_counts),
        actual_status_store_observations=c.effect_status_stores,full_constructor_credit_supplied_by_effect_context=False,
        actual_scratch_writes=c.effect_scratch_writes,actual_scratch_after=scratch,actual_free_count_after=free,
        explicit_empty_headless_cosmetic_pool=True,actual_effect_or_particle_residency_verified=False,GPU_verified=False,
        original_event_and_clock_or_physical_bounds_changed=False)
