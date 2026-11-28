"""Fresh captured kit player services; never uses a prospective kernel/script.

The common native SetStatus entry is a declared File lookup/DObj construction
service. It loads the ACTUAL compiled File/flags/index/events, runs native
reset/load/player and actual callback stores/global hook. All constructors,
main/input/physics/map code continue to execute from the immutable new ROM.
There is no Wait/Fall/box-out constructor fallback or private ASM mapping.
"""
import math,struct
from scripts.rodman.kit_compiled_resources import CapturedKit,post_compiled_hook,OWN_ACTIONS,OLD_ACTIONS
from scripts.rodman.kit_native_fixture import KitMips,O,FP,TOP,ATTR,NODES,TRS,AOBJS,PARTS,SCRIPT,ARRAY,COMMON,DESC,actor_size,map_contact_reset_arrays,dispatch_callbacks,body_pose,remember_fault
from tests.blitz_mips import float_word,word_float

MOTION=0x81250000


def load_actual_body(player,c,binding,events,facing):
    """Actual ordinary flags0/1, never force a native fall through own flags1."""
    binary=binding['binary'];flags=binding['flags'];profile=player.profile
    if flags not in(0,1)or int.from_bytes(binary[:4],'big')>>16!=1 or(int.from_bytes(binary[:4],'big')&65535)not in(25,26):raise ValueError('Unsupported actual body format; no prospective fallback')
    c.map(NODES,bytes(25*0x100));c.map(AOBJS,bytes(25*10*0x24));c.map(PARTS,bytes(25*0x80));c.map(SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32))
    c.map(DESC,player.descriptor[:25*44]+(0x12).to_bytes(4,'big')+bytes(40));c.map(0x80130100,player.rom.block(0x80130100,0x74))
    c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF)
    c.float_at(TOP+0x78,1.);c.float_at(TOP+0x34,facing*math.pi/2);c.write(FP+0x28,binding['index']);c.write(FP+0x198,flags);c.write(FP+0x9CC,ARRAY)
    c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.);children={}
    for joint in profile['joints'][:25]:children.setdefault(joint['parent'],[]).append(joint['index'])
    for i,joint in enumerate(profile['joints'][:25]):
        node=NODES+i*0x100;first=AOBJS+i*10*0x24;cache=PARTS+i*0x80;parent=joint['parent'];siblings=children[parent];at=siblings.index(i)
        c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
        c.write(node+0x14,TOP if parent is None else NODES+parent*0x100);c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0);c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0)
        c.write(ARRAY+i*4,SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
        for off in TRS:c.float_at(node+off,999.+i)
        for track in range(10):
            a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x100;c.r[17]=FP;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.)
        if player.rom.word(0x800E6F9C)!=0xAE2B0024:raise ValueError('Actual compiled status store differs')
        c.r[11]=binding['action'];c.ordinary(0x800E6F9C);c.run(0x800E766C,stop_at=0x800E780C,limit=120000)
        if {c.read(AOBJS+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)}!={0}:raise ValueError('Actual native body reset left poisoned AObj state')
        c.write(FP+0x86C,events);c.float_at(FP+0x868,1.);c.run(0x800E0830,a0=O,limit=120000)
        if c.read(FP+0x198)!=flags:raise ValueError('Actual captured body flags changed in native load')
    except BaseException:
        remember_fault(c,'actual compiled flags0/1 body reset/load/player before restore');raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


class FreshKitPlayer:
    def __init__(self,context):
        if not isinstance(context,CapturedKit):raise TypeError('Actual immutable captured62 context required')
        self.context=context;self.rom=context.rom;self.labels=context.labels;self.own_id=context.own_id;self.profile=context.profile
        offset=self.rom.word(context.struct+0x60)
        if offset!=self.profile['engine']['attribute_offset']:raise ValueError('Actual compiled attributes select a different source structure')
        self.attributes=context.main[offset:offset+self.profile['engine']['attribute_size']]
        self.size=struct.unpack_from('>f',self.attributes)[0];self.max_jumps=struct.unpack_from('>I',self.attributes,0x64)[0]
        start=self.profile['descriptor']['high_offset'];self.descriptor=context.model[start:start+27*44]
        self.motion_file=self.rom.word(context.struct+4);self.motion=bytes(context.table[self.motion_file].extract('data'))
        self.model_slot=self.rom.word(context.struct+0x34)

    def event_pointer(self,binding):
        event=binding['event']
        if binding['action']in OWN_ACTIONS:
            # Reader already proves actual resident own command/label identity.
            if event!=self.labels['RodmanKitData.'+binding['slot'].lower()]:raise ValueError('Refuse prospective event fallback')
            return event
        if event==0x80000000:return 0
        if event>=0x80000000:return event
        if not 0<=event<len(self.motion):raise ValueError('Actual retained command offset is outside the captured motion File')
        return MOTION+event

    def fixture(self,action=0xBE,facing=1,factor=1.,air=False):
        c=KitMips(self.rom);c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.map(NODES,bytes(0x10000));c.map(MOTION,self.motion)
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0x9C8,ATTR)
        c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x14C,int(air));c.write(FP+0x1B4,0x8000,2)
        c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000)
        c.write(FP+0x78,TOP+0x1C);map_contact_reset_arrays(self,c)
        # Primary exact external-item head only; original item scanning remains.
        c.map(0x80046700,bytes(4));c.map(0x800466FC,struct.pack('>I',O));c.map(0x80046704,struct.pack('>I',0x6D7E8192))
        c.traps[0x800EB648]=lambda cpu:None # native FTParts/GPU transform-cache construction boundary
        c.traps[0x800EA54C]=lambda cpu:cpu.r.__setitem__(2,cpu.r[5]) # independent stale-damage statistic selection
        c.status_requests=[];c.factor=factor;c.facing=facing;c.current_binding=None
        actor_size(self,c,factor)
        def status(cpu):
            if cpu.r[4]!=O or cpu.read(O+0x84)!=FP or cpu.read(FP+4)!=O:raise ValueError('Actual status owner/argument ABI changed')
            requested=cpu.r[5];previous=cpu.read(FP+0x24);start=word_float(cpu.r[6]);speed=word_float(cpu.r[7]);preserve=cpu.read(cpu.r[29]+0x10)
            if requested in self.context.binding_rows:
                binding=self.context.binding_rows[requested]
                if start!=0 or speed!=1. or preserve!=0:raise ValueError('New kit must request actual ordinary0/1/no-preserve load')
            elif requested in self.context.native_end_bindings:
                binding=self.context.native_end_bindings[requested]
                if start!=0 or speed!=1.:raise ValueError('Actual native Fall endpoint load ABI changed')
                caller=cpu.r[31]-8
                if self.rom.word(caller)!=0x0C039BC9:raise ValueError('Fall load must come from actual native constructor call, no private fallback')
            else:raise ValueError('Requested unprovided compiled action; no constructor fallback: '+hex(requested))
            c.status_requests.append(dict(previous=previous,action=requested,index=binding['index'],actual_File=binding['file'],actual_events=binding['event'],flags=binding['flags'],preserve=preserve,source_clock_before=c.float_at(O+0x78),source_pose_before=body_pose(c)))
            load_actual_body(self,c,binding,self.event_pointer(binding),facing)
            post_compiled_hook(self.context,c,binding,previous)
            c.current_binding=binding
        c.traps[0x800E6F24]=status
        # Constructor methods and Wait/Fall are deliberately NOT trapped here.
        c.r[4]=O;c.r[5]=action;c.r[6]=0;c.r[7]=float_word(1.);c.write(c.r[29]+0x10,0);status(c);c.status_requests.clear()
        return c

    def advance(self,c,tap=0,held=0):
        c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2)
        c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
        dispatch_callbacks(self,c)
        return c.current_binding

    def native_initial(self,c,air=False):
        field=self.labels['Character.'+('air_dsp'if air else'ground_dsp')+'.table']+self.own_id*4
        pointer=self.rom.word(field);expected=self.labels['RodmanKit.'+('box_air_'if air else'box_ground_')]
        if pointer!=expected:raise ValueError('Actual compiled box-out input table does not own constructor')
        c.run(pointer,a0=O,limit=160000)

    def native_hook(self,c,new_action,previous):
        binding=self.context.binding_rows[new_action]
        post_compiled_hook(self.context,c,binding,previous)
