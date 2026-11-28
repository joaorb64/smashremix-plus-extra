"""Exact native LCG state and declared zero-capacity startup AV allocations.

Native RNG, motion/event/texture handlers and effect constructors execute.
Only the two named allocation devices return NULL; no particles are supplied.
The existing ReflectBreak and audio boundaries remain separately owned.
"""
import struct
from scripts.cu_chulainn.hurley_event_resources_v5 import need, MOTION_BASE
from scripts.cu_chulainn.hurley_compiled import digest
from scripts.rodman.kit_native_fixture import FP, fault_context
from tests.blitz_mips import float_word

RESIDENT_DELTA=0x7FFFF400
RNG_START,RNG_END=0x80018948,0x80018994
RNG_SEED,RNG_POINTER=0x8003B940,0x8003B944
PARTICLE_BANK=0x801313C4
RNG_WORDS=(0x3C038004,0x8C63B944,0x3C010003,0x342143FD,0x8C620000,
    0x00410019,0x3C010026,0x34219EC3,0x00001012,0x00411021,0x00027403,
    0x31CFFFFF,0x448F2000,0x3C014780,0x44814000,0x468021A0,0xAC620000,
    0x03E00008,0x46083003)


def rng_definition(rom):
    raw=rom.data
    resident=lambda address:struct.unpack_from('>I',raw,address-RESIDENT_DELTA)[0]
    need(tuple(resident(pc)for pc in range(RNG_START,RNG_END,4))==RNG_WORDS,
         'Actual resident native LCG words changed')
    need(tuple(resident(pc)for pc in range(0x800188F0,0x80018904,4))==
         (0x3C0E8004,0x25CEB940,0x3C018004,0x03E00008,0xAC2EB944),
         'Native SetRandomSeedPtr default-address derivation changed')
    signed=lambda word:((word&65535)^0x8000)-0x8000
    pointer=((RNG_WORDS[0]&65535)<<16)+signed(RNG_WORDS[1])
    seed=((resident(0x800188F0)&65535)<<16)+signed(resident(0x800188F4))
    need((pointer,seed)==(RNG_POINTER,RNG_SEED)and resident(pointer)==seed and resident(seed)==1,
         'Captured native seed pointer/default initial1 data changed')
    return dict(actual_seed_address=hex(seed),actual_pointer_address=hex(pointer),
        actual_initial_seed=1,actual_initial_pointer=hex(resident(pointer)),
        actual_resident_text_sha256=digest(raw[RNG_START-RESIDENT_DELTA:RNG_END-RESIDENT_DELTA]),
        exact_native_LCG_multiplier=214013,exact_native_LCG_increment=2531011,
        deterministic_fixture_initial_seed1=True,native_RNG_result_supplied=False)


def prepare_rng(c,rom):
    c.actual_rng_definition=rng_definition(rom)
    c.map(RNG_SEED,struct.pack('>I',1));c.map(RNG_POINTER,struct.pack('>I',RNG_SEED))
    c.actual_rng_accesses=[]


def memory_word(c,address):
    data,offset=c.region(address,4)
    return struct.unpack_from('>I',data,offset)[0]


class RngMemoryGuard:
    def read(self,address,size=4,*,instruction=False):
        if hasattr(self,'actual_rng_accesses')and not instruction and address<RNG_POINTER+4 and address+size>RNG_SEED:
            need(size==4 and(address,self.pc)in((RNG_POINTER,0x8001894C),(RNG_SEED,0x80018958)),
                 'Undeclared native RNG seed/pointer read')
            self.actual_rng_accesses.append(dict(kind='read',address=hex(address),pc=hex(self.pc),value=memory_word(self,address)))
        return super().read(address,size,instruction=instruction)

    def write(self,address,value,size=4):
        if hasattr(self,'actual_rng_accesses')and address<RNG_POINTER+4 and address+size>RNG_SEED:
            need((address,size,self.pc)==(RNG_SEED,4,0x80018988), 'Undeclared native RNG state/pointer write')
            expected=(memory_word(self,RNG_SEED)*214013+2531011)&0xFFFFFFFF
            need(value&0xFFFFFFFF==expected, 'Native LCG state differs from independent integer recurrence')
            self.actual_rng_accesses.append(dict(kind='write',address=hex(address),pc=hex(self.pc),value=value&0xFFFFFFFF))
        return super().write(address,value,size)


def native_rng_controls(rom,mips_class,result):
    rows=[]
    for seed in(0,1,0xFFFFFFFF):
        c=mips_class(rom);data,offset=c.region(RNG_SEED,4)
        struct.pack_into('>I',data,offset,seed) # Explicit independent-control initial state only.
        expected=seed
        for step in range(3):
            expected=(expected*214013+2531011)&0xFFFFFFFF
            expected_float=float_word(((expected>>16)&65535)/65536.)
            try:
                c.run(RNG_START,limit=64)
                need(memory_word(c,RNG_SEED)==expected and c.f[0]==expected_float and
                     memory_word(c,RNG_POINTER)==RNG_SEED and RNG_START not in c.traps,
                     'Actual native LCG state/float/delay-slot control failed')
            except BaseException:
                result['actual_LCG_control_failure']=dict(initial_seed=seed,step=step+1,
                    expected_state=expected,expected_F0_word=hex(expected_float),
                    actual_context=fault_context(c,'Independent actual native LCG control'))
                raise
            rows.append(dict(initial_seed=seed,step=step+1,actual_state=memory_word(c,RNG_SEED),
                independent_expected_state=expected,actual_F0_word=hex(c.f[0]),
                independent_expected_F0_word=hex(expected_float),native_RNG_not_trapped=True))
        need(len(c.actual_rng_accesses)==9,'All nine actual native pointer/read/write accesses per seed required')
    return rows


def prepare_zero_capacity_av(c,rom):
    need((rom.word(0x80100684),rom.word(0x80100688),rom.word(0x8010068C),
          rom.word(0x800FEEC8),rom.word(0x800FEECC))==
         (0x8C8413C4,0x0C033A7A,0x2405005B,0x0C03F6BF,0x2484DF4C),
         'Actual startup native particle/effect allocator call words changed')
    c.map(PARTICLE_BANK,bytes(4)) # Declared bank0 namespace with zero allocator capacity.
    c.actual_zero_capacity_AV_calls=[]
    def allocate(state):
        kind='particle_script'if state.pc==0x800CE9E8 else'effect_descriptor'
        wanted=(0x800CE9E8,0x80100690,0,0x5B)if kind=='particle_script'else(0x800FDAFC,0x800FEED0,0x8012DF4C,0)
        actual=(state.pc,state.r[31],state.r[4],state.r[5]if kind=='particle_script'else 0)
        need(actual==wanted and state.read(FP+0x24)==0x9E and
             sum(r['kind']==kind for r in state.actual_zero_capacity_AV_calls)==0,
             'Undeclared startup zero-capacity AV allocator caller/resource/count')
        state.actual_zero_capacity_AV_calls.append(dict(kind=kind,entry=hex(state.pc),
            actual_return_address=hex(state.r[31]),actual_A0=hex(state.r[4]),
            actual_A1=hex(state.r[5]),capacity=0,actual_returned_pointer=0))
        state.r[2]=0
    c.traps[0x800CE9E8]=allocate;c.traps[0x800FDAFC]=allocate


def startup_audit(subject):
    words={0xC7C:0x9BF88800,0xC8C:0x4400015F,0xC90:0x74000003,
           0xC94:0x90000000,0xC44:0xAC000006,0xC48:0x98007C00,
           0xC58:0x80000003,0xC5C:0x98002800,0xC6C:0x04000004}
    need(subject.native_end_rows[0x9E]['event']==0xC7C and
         all(struct.unpack_from('>I',subject.motion,offset)[0]==word for offset,word in words.items()),
         'Retained complete startup command chain through first WAIT4 changed')
    # Native original dispatch table targets identify the three actual effects.
    need([subject.rom.word(0x8012FF64+i*4)for i in(10,31,34)]==[0x800EAF40,0x800EB1A8,0x800EB204],
         'Actual original effect10/31/34 dispatch changed')
    return dict(ordered_commands=[dict(offset=hex(i),word=hex(words[i]))for i in
        (0xC7C,0xC8C,0xC90,0xC94,0xC44,0xC48,0xC58,0xC5C,0xC6C)],
        first_wait_offset='0xC6C',first_wait_ticks=4,
        only_Main_metadata_pointer_read='attr+0x330 actual selected part0 three-byte entry',
        remaining_own_attributes_read='voice flag, Size, effect_joint_ids: original scalar values',
        native_effect31='SparkleWhiteScale8010066C -> script allocator800CE9E8/5B, capacity0',
        native_effect10='ShockSmall800FEEB0 -> effect allocator800FDAFC/8012DF4C, capacity0',
        particle_rendering_or_GPU_acceptance=False)


def verify_startup(subject,c):
    need(memory_word(c,RNG_POINTER)==RNG_SEED and
         all(pc not in c.traps for pc in(RNG_START,0x8010066C,0x800FEEB0,0x800EABDC,0x800E9654)),
         'Native RNG/effect constructors/event/texture body replaced')
    calls=c.actual_zero_capacity_AV_calls
    need(len(calls)==2 and {r['kind']for r in calls}=={'particle_script','effect_descriptor'},
         'Actual two zero-capacity allocations through first WAIT4 required')
    cursor=0
    for offset in(0xC7C,0xC8C,0xC90,0xC94,0xC98,0xC44,0xC48,0xC58,0xC5C,0xC6C):
        address=MOTION_BASE+offset
        need(address in c.reads[cursor:],'Actual startup command/read order incomplete')
        cursor=c.reads.index(address,cursor)+1
    need(c.read(FP+0x86C)==MOTION_BASE+0xC70 and c.float_at(FP+0x868)>0,
         'Native motion parser did not stop after actual first WAIT4')
    writes=[r for r in c.actual_rng_accesses if r['kind']=='write']
    need(len(writes)==6 and len(c.actual_rng_accesses)==18,'Actual two three-axis scatter LCG paths required')
    return dict(pass_all=True,actual_native_first_WAIT4_reached=True,
        actual_first_wait_next_pointer=hex(c.read(FP+0x86C)),actual_remaining_wait=c.float_at(FP+0x868),
        actual_native_LCG_steps=len(writes),actual_native_rng_accesses=c.actual_rng_accesses,
        actual_final_seed=memory_word(c,RNG_SEED),actual_zero_capacity_AV_calls=calls,
        allocator_failure_paths_native=True,ReflectBreak_boundary_separate=True,
        actual_particle_or_effect_objects_allocated=0,particle_GPU_acceptance=False)
