"""Correct ovl0 routing for native collision's lbCommonSin/lbCommonCos.

The battle delta at the witnessed PC points into debug strings. Execute the
two actual ovl0 routines and their original 1024-float lookup/literals instead.
No shared MIPS semantics, instruction result or collision result is replaced.
"""
import math
import struct
from scripts.cu_chulainn.hurley_event_resources_v5 import need
from scripts.cu_chulainn.hurley_compiled import digest
from scripts.rodman.kit_native_fixture import fault_context
from tests.blitz_mips import float_word, word_float

OVL0_DELTA=0x80084620
ROM_RANGES=((0x800C7840,0x800C793C),(0x800D4CA0,0x800D5CA0),(0x800D5E60,0x800D5E6C))
RANGE_SHA256=(
    '07f08ffa300527d379bbafb67d1c25f21fcec0d4389495bae4af601c91b0db20',
    '926011ac7b1ae378cc87bd4cfee36388cbc9338106744efb41b394f096c893c0',
    '62ae1a0eaf5a0f3664673982dd80fc57797172d6fd9be7f90fee69bd8faaaebf',
)
NATIVE_CALLS={0x800ECE08:0x0C031E10,0x800ECE1C:0x0C031E2E,
              0x800ECE28:0x0C031E10,0x800ECE34:0x0C031E2E,
              0x800ECE40:0x0C031E10,0x800ECE4C:0x0C031E2E}


def native_lookup_definition(rom):
    for(start,end),expected in zip(ROM_RANGES,RANGE_SHA256):
        data=rom.data[start-OVL0_DELTA:end-OVL0_DELTA]
        need(digest(data)==expected,'Exact captured ovl0 native lookup text/table/literals changed')
    need(all(rom.word(pc)==word for pc,word in NATIVE_CALLS.items()),
         'Actual six native collision matrix sine/cosine call words changed')
    values=struct.unpack_from('>3I',rom.data,0x800D5E60-OVL0_DELTA)
    need(values==(0x4422F983,0x3FC90FDB,0x4422F983), 'Actual native lookup angle constants changed')
    return dict(actual_ovl0_delta=hex(OVL0_DELTA),
        actual_readonly_ranges=[dict(start=hex(a),end=hex(b),sha256=h)for(a,b),h in zip(ROM_RANGES,RANGE_SHA256)],
        actual_sine_entry='0x800C7840',actual_cosine_entry='0x800C78B8',
        actual_lookup_entries=1024,actual_collision_calls={hex(k):hex(v)for k,v in NATIVE_CALLS.items()},
        shared_interpreter_or_native_instructions_changed=False,native_math_result_supplied=False)


def native_lookup_controls(rom,mips_class,result):
    native_lookup_definition(rom)
    table=struct.unpack_from('>1024f',rom.data,0x800D4CA0-OVL0_DELTA)
    multiplier,quarter,cos_multiplier=struct.unpack_from('>3f',rom.data,0x800D5E60-OVL0_DELTA)
    # Independently implement the primary C's float32 index/sign/lookup rule;
    # the actual CPU executes its own TRUNC.W.S, quadrant branches and loads.
    f32=lambda v:word_float(float_word(v))
    angles=(-2*math.pi,-1.5*math.pi,-math.pi,-math.pi/2,-math.pi/8,-0.013,
            0.,0.013,math.pi/8,math.pi/2,math.pi,1.5*math.pi,2*math.pi)
    rows=[]
    for name,entry in(('sin',0x800C7840),('cos',0x800C78B8)):
        for angle in angles:
            actual_input=f32(angle)
            scaled=f32((f32(actual_input+quarter)if name=='cos'else actual_input)*
                       (cos_multiplier if name=='cos'else multiplier))
            index=math.trunc(scaled)&0xFFF
            offset=0x3FF-(index&0x3FF)if index&0x400 else index&0x3FF
            expected=float_word(-table[offset]if index&0x800 else table[offset])
            c=mips_class(rom);c.f[12]=float_word(actual_input)
            try:
                c.run(entry,limit=96)
                need(c.f[0]==expected and all(pc not in c.traps for pc in range(ROM_RANGES[0][0],ROM_RANGES[0][1],4)),
                     'Actual native lookup quadrant/state control differs from primary C semantics')
            except BaseException:
                result['actual_lookup_control_failure']=dict(function=name,angle=actual_input,
                    expected_F0_word=hex(expected),actual_context=fault_context(c,'Actual native ovl0 sine/cosine lookup'))
                raise
            rows.append(dict(function=name,actual_input=actual_input,primary_C_index=index,
                primary_C_table_index=offset,actual_F0_word=hex(c.f[0]),independent_expected_F0_word=hex(expected),
                native_text_quadrant_branches_and_table_read=True,native_math_not_trapped=True))
    need(len(rows)==26,'Actual both lookup functions/all thirteen signed quadrant inputs required')
    return rows


def verify_lookup_playback(subject,c):
    native_lookup_definition(subject.rom)
    need(all(pc not in c.traps for pc in range(ROM_RANGES[0][0],ROM_RANGES[0][1],4))and
         all(pc not in c.traps for pc in(0x800ECDE4,0x800EDF24)),
         'Native lookup/collision matrix/point bodies must never be trapped')
    need(all(address in c.reads for address in(0x800D5E60,0x800D5E64,0x800D5E68)),
         'Actual startup collision did not read all original sine/cosine literals')
    reads=[address for address in c.reads if 0x800D4CA0<=address<0x800D5CA0]
    need(len(reads)>=6 and all((address-0x800D4CA0)%4==0 for address in reads),
         'Actual native collision lookup table reads are missing or misaligned')
    return dict(pass_all=True,actual_collision_lookup_table_reads=len(reads),
        actual_lookup_indices=sorted({(a-0x800D4CA0)//4 for a in reads}),
        native_collision_matrix_and_point_bodies_not_trapped=True,
        native_sine_cosine_text_and_results_not_trapped=True,exact_original_ovl0_lookup_and_literals=True)
