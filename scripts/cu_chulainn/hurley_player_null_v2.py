"""Proposed typed-NULL actual-File loader; original125 failure stays frozen.

The existing generic construction service assumes all tracks are present.
Inherited native ShieldBreak has six NULLs. Preserve those pointers and let
the same real native descriptor reset/load/player handle rest transforms.
No rest pose, source motion, memory bound or native instruction is replaced.
"""
import math
import struct
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,AOBJS,PARTS,SCRIPT,ARRAY,COMMON,DESC,TRS,remember_fault


def descriptor_rest_TRS(descriptor,index):
    # DObjDesc stores translate,rotate,scale. Diagnostic body_pose/TRS stores
    # rotate,translate,scale; compare native fields rather than swapped axes.
    values=struct.unpack_from('>9f',descriptor,index*44+8)
    return values[3:6]+values[:3]+values[6:]


def load_actual_body(player,c,binding,events,facing,*,status_flags=0):
    if status_flags not in (0,0x1000) or (status_flags and binding['action']!=0x9E):raise ValueError('Only actual ShieldBreak status preservation flag1000 is supplied')
    binary=binding['binary'];flags=binding['flags'];profile=player.profile;entries=int.from_bytes(binary[:4],'big')&65535
    if flags not in(0,1)or int.from_bytes(binary[:4],'big')>>16!=1 or entries not in(25,26):raise ValueError('Actual Cu ordinary25/26 format required, no body fallback')
    c.map(NODES,bytes(25*0x100));c.map(AOBJS,bytes(25*10*0x24));c.map(PARTS,bytes(25*0x80));c.map(SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32));c.map(DESC,player.descriptor[:25*44]+(0x12).to_bytes(4,'big')+bytes(40));c.map(0x80130100,player.rom.block(0x80130100,0x74));c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.float_at(TOP+0x34,facing*math.pi/2);c.write(FP+0x28,binding['index']);c.write(FP+0x198,flags);c.write(FP+0x9CC,ARRAY);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.);children={}
    for joint in profile['joints'][:25]:children.setdefault(joint['parent'],[]).append(joint['index'])
    nulls=[]
    for i,joint in enumerate(profile['joints'][:25]):
        node=NODES+i*0x100;first=AOBJS+i*10*0x24;cache=PARTS+i*0x80;parent=joint['parent'];siblings=children[parent];at=siblings.index(i);c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1);c.write(node+0x14,TOP if parent is None else NODES+parent*0x100);c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0);c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0)
        pointer=int.from_bytes(binary[i*4:i*4+4],'big');offset=(pointer&65535)*4
        if pointer and not entries*4<=offset<len(binary):raise ValueError('Actual File script pointer outside bounded animation data')
        c.write(ARRAY+i*4,SCRIPT+offset if pointer else 0)
        if not pointer:nulls.append(i)
        # NULL animation slots retain the real DObj construction rest pose.
        # Poisoned999 transforms were valid only for fully populated scripts.
        # These nine floats come directly from this captured model descriptor.
        for off,value in zip(TRS,descriptor_rest_TRS(player.descriptor,i)):c.float_at(node+off,value)
        for track in range(10):
            a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        # Exact native SetStatus frame: +98 is saved a2/frame_begin, +9C
        # is saved a3/anim_speed, and +A0 is the caller's fifth argument
        # at callerSP+10 after the real -90 prologue. Preservation1000 is
        # DAMAGEPLAYER, not an animation start time or motion flag.
        guards={0x800E6F24:0x27BDFF70,0x800E6F40:0xAFA60098,
                0x800E6FB0:0x8FB000A0,0x800E77D0:0x8FA60098,
                0x800E77E0:0xC7B0009C,0x800E76A8:0x8C790008,
                0x800E76AC:0xAC59001C,0x800E76C0:0x8C680014,
                0x800E76C4:0xAC480030,0x800E75B0:0x00008025}
        if any(player.rom.word(pc)!=word for pc,word in guards.items()):raise ValueError('Actual native SetStatus frame/start/speed/preservation slots changed')
        if player.rom.word(0x800D5E80)!=0xFF7FFFFF:raise ValueError('Actual ovl0 ANIM_NULL literal required; no rest/player fallback')
        c.r[29]-=0x90;c.r[17]=FP
        # This register has become the no-hidden-loop index here; preservation
        # flags remain saved at+A0. Execute the real native index initializer.
        c.ordinary(0x800E75B0)
        c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O)
        c.float_at(c.r[29]+0x98,0.);c.float_at(c.r[29]+0x9C,1.)
        c.write(c.r[29]+0xA0,status_flags)
        if player.rom.word(0x800E6F9C)!=0xAE2B0024:raise ValueError('Actual captured native status store differs')
        c.r[11]=binding['action'];c.ordinary(0x800E6F9C);c.run(0x800E766C,stop_at=0x800E780C,limit=120000)
        reset_kinds=[[c.read(AOBJS+(i*10+t)*0x24+5,1)for t in range(10)]for i in range(25)]
        # Native gcAddDObjAnimJoint clears all10 kinds only for scripted nodes.
        # NULL branches leave old AObjs intact but disable the WHOLE DObj using
        # actual ANIM_NULL and parts.is_have_anim=false. Inspect ALL250 slots;
        # preserve exact poison in every NULL slot instead of forcing clears.
        if any(set(kinds)!={2 if i in nulls else 0}for i,kinds in enumerate(reset_kinds)):raise ValueError('Actual Cu typed all250 reset/NULL-poison invariant failed')
        if binding['action']==0x9E and nulls!=[3,9,15,18,20,23]:raise ValueError('Actual inherited NULL6 identity changed')
        if any(c.read(NODES+i*0x100+0x74)!=0xFF7FFFFF or c.read(PARTS+i*0x80+0xE,1)!=0 for i in nulls):raise ValueError('Native NULL sentinel/inactive flags not established')
        before_player_reads=len(c.reads)
        c.write(FP+0x86C,events);c.float_at(FP+0x868,1.);c.run(0x800E0830,a0=O,limit=120000)
        native_player_reads=c.reads[before_player_reads:]
        if any(AOBJS+i*10*0x24<=address<AOBJS+(i+1)*10*0x24 for i in nulls for address in native_player_reads):raise ValueError('Ordinary native player read an inactive NULL AObj bank')
        if any(c.read(AOBJS+(i*10+t)*0x24+5,1)!=2 or c.float_at(AOBJS+(i*10+t)*0x24+0x10)!=9999. for i in nulls for t in range(10)):raise ValueError('Native player consumed or rewrote skipped NULL poison')
        if c.read(FP+0x198)!=flags or any(c.read(ARRAY+i*4)for i in nulls):raise ValueError('Native load changed actual flags or NULL track slots')
        c.actual_status_loader_ABI=dict(native_SetStatus_stack_bytes=0x90,
            frame_begin_stack_offset=0x98,actual_frame_begin=c.float_at(c.r[29]+0x98),
            anim_speed_stack_offset=0x9C,actual_anim_speed=c.float_at(c.r[29]+0x9C),
            status_preservation_stack_offset=0xA0,actual_status_preservation_flags=c.read(c.r[29]+0xA0),
            actual_motion_flags=flags,native_hidden_loop_index_initialized=True,
            all250_channel_slots_inspected=True,scripted_channels_reset=(25-len(nulls))*10,
            inactive_NULL_poison_channels_preserved=len(nulls)*10,native_NULL_AObj_player_reads=0,
            all250_poisoned_AObj_kinds_cleared=not bool(nulls),actual_reset_kinds_by_body_slot=reset_kinds)
        c.actual_null_rest_slots=list(nulls)
        c.actual_null_rest_TRS={i:[c.float_at(NODES+i*0x100+off)for off in TRS]for i in nulls}
        if any(max(abs(a-b)for a,b in zip(c.actual_null_rest_TRS[i],descriptor_rest_TRS(player.descriptor,i)))>1e-5 for i in nulls):raise ValueError('NULL joints differ from actual captured descriptor rest after native load')
    except BaseException:remember_fault(c,'Cu actual compiled ordinary/NULL descriptor reset/load/player');raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
