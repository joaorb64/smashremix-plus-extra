"""Rodman's ordinary25 native player fixture; explicit construction services.

No other character's attributes, body, pose, tuning or runtime are imported.
The DObj/AObj construction and resource lookup are supplied fixture services;
captured native reset/load,16-bit parser, playback, script events and callback
dispatch execute. New compiled File loading/GPU/terrain remain separate gates.
"""
import math
import struct
from tests.blitz_mips import CompiledRom, Mips, float_word, word_float

O, FP, TOP, ATTR = 0x81000000, 0x81001000, 0x81007000, 0x81008000
NODES, AOBJS, PARTS = 0x81010000, 0x81100000, 0x81110000
SCRIPT, ARRAY, COMMON, DESC, ROW = 0x81200000, 0x81210000, 0x81220000, 0x81221000, 0x81222000
CODE = 0x81600000
TRS = (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


class KitRom(CompiledRom):
    @staticmethod
    def offset(address):
        # Actual ovl0 ordinary FigaTree add-parts functions and their exact
        # resident AObj initializer/literal. The generic battle delta fetches
        # a different function with a+0x48 epilogue at800C87F4. See preserved
        # V3 native-register/ROM-word diagnosis; no DObj/NULL map or trap.
        if 0x800C86E8 <= address < 0x800C88AC:
            return address - 0x80084620
        if 0x8000BD1C <= address < 0x8000BD54 or 0x8003DDD0 <= address < 0x8003DDD4:
            return address - 0x7FFFF400
        # Exact resident boot-DMA text/constants used by ordinary16-bit AObjs.
        if 0x8000BFE8 <= address < 0x8000E008 or 0x8003DDE0 <= address < 0x8003E000:
            return address - 0x7FFFF400
        return CompiledRom.offset(address)


class KitMips(Mips):
    def ordinary(self, pc):
        word=self.read(pc,instruction=True)
        # Existing bounded interpreter's missing native DIVU/ABS.S/CVT.W.S
        # semantics, scoped by exact opcodes. No unsupported-opcode fallback.
        if word >> 26 == 0 and word & 63 == 27:
            a,b=self.r[word>>21&31],self.r[word>>16&31]
            if not b:raise AssertionError('Native unsigned division by zero')
            self.lo,self.hi=a//b,a%b;self.pc=pc;return
        if word >> 26 == 17 and word>>21&31 == 16 and word&63 in (5,36):
            self.pc=pc;value=self.f[word>>11&31]
            self.f[word>>6&31]=value&0x7FFFFFFF if word&63==5 else round(word_float(value))&0xFFFFFFFF
            return
        super().ordinary(pc)


def fault_context(c,fragment):
    """Diagnostics only; capture before any synthetic-frame register restore."""
    return dict(fragment=fragment,pc=hex(c.pc),ra=hex(c.r[31]),all_GPR_words=[hex(v)for v in c.r],
                all_FPU_words=[hex(v)for v in c.f],hi=hex(c.hi),lo=hex(c.lo),FPU_condition=c.condition,
                last_native_service_calls=c.calls[-256:],last_data_reads=[hex(v)for v in c.reads[-256:]],
                last_data_writes=[(hex(address),size)for address,size in c.writes[-256:]])


def remember_fault(c,fragment):
    if not hasattr(c,'actual_fault_context'):c.actual_fault_context=fault_context(c,fragment)


def install_body(case,c,binary,action,index,events,facing):
    """Fixture constructs exact25 DObjs; native loader/player overwrites poison."""
    if len(binary)<104 or int.from_bytes(binary[:4],'big')>>16!=1:
        raise ValueError('Expected actual finite ordinary16 source pointer array')
    profile=case.profile
    c.map(NODES,bytes(25*0x100));c.map(AOBJS,bytes(25*10*0x24));c.map(PARTS,bytes(25*0x80))
    c.map(SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32))
    descriptor=case.descriptor[:25*44]+(0x12).to_bytes(4,'big')+bytes(40)
    c.map(DESC,descriptor);c.map(0x80130100,case.rom.block(0x80130100,0x74))
    c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES)
    c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.)
    c.float_at(TOP+0x34,facing*math.pi/2)
    c.write(FP+0x28,index);c.write(FP+0x198,1);c.write(FP+0x9CC,ARRAY)
    c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    children={}
    for joint in profile['joints'][:25]:children.setdefault(joint['parent'],[]).append(joint['index'])
    for i,joint in enumerate(profile['joints'][:25]):
        node=NODES+i*0x100;first=AOBJS+i*10*0x24;cache=PARTS+i*0x80
        parent=joint['parent'];siblings=children[parent];at=siblings.index(i)
        c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first)
        c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
        c.write(node+0x14,TOP if parent is None else NODES+parent*0x100)
        c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0)
        c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0)
        c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0)
        c.write(ARRAY+i*4,SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
        for off in TRS:c.float_at(node+off,999.+i)
        for track in range(10):
            a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0)
            c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x100;c.r[17]=FP;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O)
        c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.)
        if case.rom.word(0x800E6F9C)!=0xAE2B0024:raise ValueError('Actual native new-status store differs')
        c.r[11]=action;c.ordinary(0x800E6F9C)
        c.run(0x800E766C,stop_at=0x800E780C,limit=120000)
        if {c.read(AOBJS+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)}!={0}:
            raise ValueError('Actual native reset failed to clear poisoned25 AObj banks')
        c.write(FP+0x86C,events);c.float_at(FP+0x868,1.)
        c.run(0x800E0830,a0=O,limit=120000)
    except BaseException:
        remember_fault(c,'ordinary25 native reset/load/frame-zero player before restore')
        raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def post_status_hook(case,c,action,previous,callbacks,hook):
    """Actual native callback stores THEN actual per-character hook dispatch."""
    if [case.rom.word(pc) for pc in (0x800E7A3C,0x800E7A44,0x800E7A4C,0x800E7A80)] != [0xAE3809D4,0xAE2D09DC,0xAE3909E0,0xAE2909E4]:
        raise ValueError('Captured native main/interrupt/physics/map stores differ')
    field=case.labels['Character.on_action_changed.table']+case.own_id*4
    if case.rom.word(field)!=0:raise ValueError('Existing nonzero Rodman action hook must be chained explicitly')
    c.map(field,struct.pack('>I',hook));c.map(ROW,struct.pack('>5I',0,*callbacks))
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        # A private synthetic SetStatus frame, never the caller's real frame.
        c.r[29]-=0x180;c.r[17]=FP;c.r[16]=ROW
        c.run(0x800E7A30,stop_at=0x800E7AA4,limit=120000)
        if [c.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4)]!=list(callbacks):
            raise ValueError('Native callback stores did not execute before owned hook')
        # Accessory is deliberately poisoned AFTER its real native NULL store;
        # the owned post-status hook must not treat9D8 as interrupt or touch it.
        accessory=0xA5517C39;c.write(FP+0x9D8,accessory)
        c.write(c.r[29]+0x94,action);c.write(c.r[29]+0x50,previous)
        c.run(0x800E7AA4,stop_at=0x800E7AAC,limit=120000)
        if c.read(FP+0x9D8)!=accessory:raise ValueError('Owned hook overwrote native accessory9D8')
        c.write(FP+0x9D8,0) # restore the supplied native NULL before playback
    except BaseException:
        remember_fault(c,'native callback stores/post-status hook before restore')
        raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def dispatch_callbacks(case,c):
    """Real captured main wrapper and interrupt ordering; input provider omitted."""
    if [case.rom.word(pc)for pc in(0x800E1988,0x800E19A8,0x800E19B8)] != [0x8CC209D4,0x8CC209DC,0x0040F809]:
        raise ValueError('Actual native main-before-interrupt fragment differs')
    jal=case.rom.word(0x800E1998)
    target=((0x800E199C)&0xF0000000)|((jal&0x03FFFFFF)<<2)
    if jal>>26!=3 or target!=case.labels['SSonicUSP.teleport_cancel_patch_']:
        raise ValueError('Actual native main dispatch wrapper differs')
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x80;c.write(c.r[29]+0x20,O);c.r[6]=FP
        # NULL interrupt branches directly to19CC;19C8 alone is not a common
        # exit. Stop before the unrelated Combo/match-stat continuation.
        c.run(0x800E1988,stop_at=0x800E19CC,limit=160000)
    except BaseException:
        remember_fault(c,'actual main-before-interrupt dispatch before restore')
        raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def body_pose(c):
    return [[c.float_at(NODES+i*0x100+off)for off in TRS]for i in range(25)]


def map_contact_reset_arrays(case,c):
    arrays=(('hitbox_direction_.apply_direction_.p1_hitbox_dir',16),
            ('set_hitbox_fgm_.apply_fgm_.p1_hitbox_fgm',8),
            ('set_hitbox_hitlag_mul.p1_hitbox',8),('set_hitbox_di_mul.p1_hitbox',8))
    for name,length in arrays:
        address=case.labels['Command.'+name];c.map(address,case.rom.block(address,length))


def actor_size(case,c,factor):
    address=case.labels['Size.multiplier_table'];c.map(address,case.rom.block(address,0x60))
    # The captured base initializer touches only these per-port toggle cells.
    for name in('KirbyHats.magic_hat_on','KirbyHats.taunt_loses_power','KirbyHats.spawn_with_hat'):
        c.map(case.labels[name],case.rom.block(case.labels[name],16))
    c.r[3]=FP;c.r[10]=0x8100F000;c.f[0]=float_word(case.size)
    c.run(case.labels['Size.initialize_base_multiplier_table_'])
    c.float_at(address,factor);c.r[17]=FP;c.r[25]=FP+0x80
    c.run(case.labels['Size.adjust_top_joint_and_ecb_'])
    values=tuple(c.float_at(TOP+0x40+i*4)for i in range(3))
    if max(abs(v-case.size*factor)for v in values)>2e-5:raise ValueError('Actual Size/default multiplication differs')
    return values
