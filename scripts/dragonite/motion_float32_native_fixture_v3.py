"""Actual own-Main constructor, native flags8/raw-Float32 ordinary30 loader/player bridge.

Only finite AObj allocation/free and caller/resource setup are services. No
COMMON/descriptors/NULL reset, transform mode, animation or point result is supplied.
"""
import struct
from collections import Counter
import hashlib
import figatree as FT
from scripts.dragonite import probe_prepost_constructor_v4 as P
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.godzilla import constructor_loader_fixture as L
from scripts.dragonite import native_float32_motion_reader_v1 as R
from scripts.rodman.kit_native_fixture import remember_fault


def observe_run_faults(cpu):
    """Snapshot a real run exception before loader/point finally restores.

    Arguments, return values, instructions, registers and all native services
    pass through unchanged. This observer supplies no execution result.
    """
    P.D.need(not hasattr(cpu,'native32_run_fault_observer_installed'),'Refuse a duplicate run observer')
    original=cpu.run
    def observed(*args,**kwargs):
        try:
            return original(*args,**kwargs)
        except BaseException as error:
            remember_fault(cpu,'Actual native32 cpu.run exception BEFORE caller register restoration')
            cpu.actual_fault_context.setdefault('actual_run_entry',hex(args[0]) if args else None)
            cpu.actual_fault_context.setdefault('actual_run_stop_at',hex(kwargs['stop_at']) if 'stop_at'in kwargs else None)
            cpu.actual_fault_context.setdefault('captured_before_native_point_or_loader_finally',True)
            error.actual_constructor_cpu=cpu
            raise
    cpu.run=observed
    cpu.native32_run_fault_observer_installed=True


class MotionRom(P.NativeRom):
    @staticmethod
    def offset(address):
        if L.ANIM_NULL_VRAM<=address<L.ANIM_NULL_VRAM+4:return L.ANIM_NULL_ROM+address-L.ANIM_NULL_VRAM
        if 0x8000BAA0<=address<0x8000BB4C:return address-0x7FFFF400
        if 0x80008E78<=address<0x80008EE4 or 0x80007E80<=address<0x80007E90:return address-0x7FFFF400
        return P.NativeRom.offset(address)


def state(cpu,pools,anims):
    result=L.state(cpu,pools,anims)
    for key in ('original_hidden_helper_game9_present','original_hidden_helper_game31_present'):
        result['graph'].pop(key)
    return result


def install(rom,fighter,requests,detail,binary,duration):
    L.literal_proof(rom)
    closure=rom.block(0x8000BAA0,0xAC)
    P.D.need(hashlib.sha256(closure).hexdigest()=='47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea' and
        rom.word(0x8000BB04)==0x27BDFFD8 and rom.word(0x8000BB24)==0xE6140078 and
        rom.word(0x8000BB28)==0x0C002EA8 and rom.word(0x800E7800)==0x0C002EC1 and
        rom.word(0x800E8330)==0x8EC90198 and rom.word(0x800E8334)==0x00095F00 and
        rom.word(0x800E8340)==0x0C002FFA and rom.word(0x800E8350)==0x0C03B08E,
        'Actual resident tree/speed closure and native flag8 parser dispatch changed')
    R.decode_clip(binary,duration)  # Independent scalar/clock format guard only; no native result supplied.

    cpu,pools,unresolved=P.actual_constructor(rom,fighter,requests,detail)
    observe_run_faults(cpu)
    counts=Counter();ordinary=cpu.ordinary
    def observed_ordinary(pc):
        if pc in (0x800E75B8,0x800E766C,0x800E07D4,0x800C86E8,0x80008E78,0x8000BAA0,0x8000BB04,0x8000BFE8,0x800EC238):counts[pc]+=1
        return ordinary(pc)
    cpu.ordinary=observed_ordinary;cpu.actual_motion_entry_counts=counts
    initial=P.graph(cpu,pools)[0]
    anims=L.AnimPool(cpu);array,relocations=FT.pointer_array(binary,0)
    P.D.need(len(array)==30 and len(binary)<=0x3FFFC,'Actual complete ordinary30 motion File required')
    data=bytearray(binary)
    for field,target in relocations.items():struct.pack_into('>I',data,field,L.SCRIPT+target)
    cpu.map(L.SCRIPT,data);cpu.map(C.MOTION,bytes(16))
    cpu.map(0x80130100,rom.block(0x80130100,0x74))
    cpu.write(C.FP+0x9CC,L.SCRIPT);cpu.float_at(C.FP+0xF8,0.);cpu.float_at(C.FP+0xFC,.25)
    saved=cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition
    try:
        cpu.r[29]-=0x100;cpu.r[16],cpu.r[17],cpu.r[14]=0,C.FP,C.MOTION
        cpu.write(C.MOTION+8,8);cpu.write(cpu.r[29]+0x80,0)
        cpu.run(0x800E75B8,stop_at=0x800E766C,limit=500000)
        before,pointers=P.graph(cpu,pools)
        children={game:[]for game in pointers}
        for game,row in before['nodes'].items():
            child=row['child']
            while child is not None:
                children[int(game)].append(child);child=before['nodes'][child]['next']
        top=children[0];P.D.need(len(top)==1,'Actual native pre-loader TopN child must be unique')
        order=[]
        def walk(game):
            order.append(game)
            for child in children[game]:walk(child)
        walk(top[0])
        P.D.need(len(order)==len(array)==30,'Observed actual Main tree/ordinary array order differs; no synthetic32 padding')
        cpu.write(cpu.r[29]+0x84,C.MAIN+fighter.attr);cpu.write(cpu.r[29]+0x90,C.O)
        cpu.write(cpu.r[29]+0x98,0);cpu.float_at(cpu.r[29]+0x9C,.25);cpu.write(cpu.r[29]+0xA0,0)
        cpu.run(0x800E766C,stop_at=0x800E78A8,limit=700000)
        loaded=state(cpu,pools,anims)
        P.D.need(loaded['graph']['motion_flags']==8,'Actual native loader did not install flag8')
        active_speeds={game:cpu.read(pointers[game]+0x78)for game,start in zip(order,array)if start is not None}
        P.D.need(bool(active_speeds) and all(word==0x3E800000 for word in active_speeds.values()),
                 'Native loader must actually install quarter-speed on every scripted DObj')
        cpu.run(0x800E07D4,a0=C.O,limit=700000)
        P.D.need(counts[0x8000BFE8]>0 and counts[0x800EC238]==0 and counts[0x8000BB04]==1,
            'Real Float32 parser and speed services must execute; native16 parser must not')
        cpu.map(P.POINT,bytes(16))  # Declared Vec3f query input/output only.
        return cpu,pools,anims,dict(initial_actual_constructor=initial,actual_pre_loader=before,actual_parser_order=order,
            actual_NULL_program_games=[game for game,start in zip(order,array)if start is None],
            loaded_before_first_player=loaded,after_first_player=state(cpu,pools,anims),
            actual_scripted_DObj_speed_words=active_speeds,
            actual_entry_frame=0.,actual_entry_speed=.25,actual_motion_flags=8,actual_status_flags=0,
            unresolved_guide_resources_not_consumed_or_fabricated=unresolved,ANIM_NULL_literal=L.literal_proof(rom))
    except BaseException as error:
        remember_fault(cpu,'Actual native32 loader/guard exception BEFORE install finally restoration')
        error.actual_constructor_cpu=cpu;raise
    finally:
        cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
