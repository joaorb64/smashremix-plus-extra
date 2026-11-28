"""Real constructor/hidden/locks followed by native File loader and player.

Fresh own28/control and own32/four-setup-bit trees use actual bounded DObj,
XObj and FTParts initialization. AObjs are initialized/linked by native code;
only their finite allocate/free services are supplied. No pose/mode/NULL clear,
parser, clock, angle, matrix, collision or display result is trapped.
"""
import struct
from scripts.godzilla.constructor_fixture_v3 import (
    ConstructorRom,construct,snapshot,O,FP,MAIN,MOTION,PARTS,ALIAS_IDS,need)
from scripts.godzilla.native_bank_fixture import TRS,SCRIPT,NULL_ANIMATION
from scripts.godzilla.alias_setup import original_projection,draw_order
import figatree as FT

AOBJS=0x81800000
ANIM_NULL_VRAM=0x800D5E80
ANIM_NULL_ROM=0x51860


class LoaderRom(ConstructorRom):
    @staticmethod
    def offset(address):
        # Ordinary NULL-body literal belongs to ovl0, not the battle delta.
        if ANIM_NULL_VRAM<=address<ANIM_NULL_VRAM+4:return ANIM_NULL_ROM+address-ANIM_NULL_VRAM
        # Actual native AObj initialization and append, primary objman.c.
        if 0x80008E78<=address<0x80008EE4 or 0x80007E80<=address<0x80007E90:return address-0x7FFFF400
        return ConstructorRom.offset(address)


def literal_proof(rom):
    raw=int.from_bytes(rom.data[ANIM_NULL_ROM:ANIM_NULL_ROM+4],'big')
    need(raw==rom.word(ANIM_NULL_VRAM)==NULL_ANIMATION,'Exact independently read ovl0 ANIM_NULL literal required')
    need(rom.word(0x80008E78)==0x27BDFFE0 and
         rom.word(0x80008E84)>>26==3 and
         ((rom.word(0x80008E84)&0x3FFFFFF)<<2)==0x7E04,
         'Actual gcAddAObjForDObj prologue/finite allocator call changed')
    return dict(actual_ANIM_NULL_VRAM=hex(ANIM_NULL_VRAM),actual_ANIM_NULL_ROM=hex(ANIM_NULL_ROM),
        raw_ROM_and_mapped_word=hex(raw),native_AObj_initializer=hex(0x80008E78),
        native_AObj_allocator_service=hex(0x80007E04),no_original_ROM_bytes_changed=True)


class AnimPool:
    def __init__(self,c):
        self.active=set();self.available=[AOBJS+i*0x24 for i in reversed(range(400))];self.allocations=0;self.frees=0
        c.map(AOBJS,bytes([0xA5])*(400*0x24))
        c.traps[0x80007E04]=self.allocate
        c.traps[0x80007EB0]=self.release

    def allocate(self,c):
        need(c.r[31]==0x80008E8C,'Unexpected caller of bounded native AObj allocator')
        need(bool(self.available),'Bounded400 AObj pool exhausted')
        p=self.available.pop();need(p not in self.active,'Duplicate actual native AObj allocation')
        self.active.add(p);self.allocations+=1;c.r[2]=p

    def release(self,c):
        p=c.r[4];need(p in self.active,'Foreign/double actual AObj free')
        self.active.remove(p);self.available.append(p);self.frees+=1


def pointers(c,pools):
    found={g:c.read(FP+0x8E8+g*4)for g in range(37)};found={g:p for g,p in found.items()if p}
    need(len(set(found.values()))==len(found)and set(found.values())==pools.active['DObj'],
         'Actual allocated native DObj ownership differs from37-pointer array')
    return found


def state(c,pools,anims,delta=0):
    """Observe actual pointers, reciprocal graph, modes and native program state."""
    ps=pointers(c,pools);inverse={p:g for g,p in ps.items()}
    def link(p):
        need(p in(0,1)or p in inverse,'Native graph escaped actual allocated ownership')
        return None if p==0 else 'GObj-root'if p==1 else inverse[p]
    def script(p):return p-SCRIPT-delta if SCRIPT<=p<SCRIPT+0x40000 else p
    rows={};seen=set()
    for game,node in ps.items():
        need(c.read(node+4)==O,'Actual native node belongs to foreign GObj')
        part=c.read(node+0x84);need(PARTS<=part<PARTS+96*0xE0 and(part-PARTS)%0xE0==0 and c.read(part+0xD,1)==game,'Actual native FTParts pool/game tag changed')
        objects=[];p=c.read(node+0x6C)
        while p:
            need(p in anims.active and p not in seen,'Foreign/shared/cyclic native AObj list')
            seen.add(p);track=c.read(p+4,1);need(1<=track<=10,'Unexpected actual native AObj track')
            objects.append(dict(track=track,kind=c.read(p+5,1),words=[c.read(p+off)for off in range(8,0x20,4)],interpolation_pointer=script(c.read(p+0x20))))
            p=c.read(p)
        objects.sort(key=lambda r:r['track']);need(len({r['track']for r in objects})==len(objects),'Duplicate actual native track')
        xobjs=[]
        for i in range(c.read(node+0x56,1)):
            p=c.read(node+0x58+i*4);need(p in pools.active['XObj'],'Foreign native transform object')
            xobjs.append(dict(kind=c.read(p+4,1),state=c.read(p+5,1)))
        rows[game]=dict(parent=link(c.read(node+0x14)),child=link(c.read(node+0x10)),next=link(c.read(node+8)),prev=link(c.read(node+0xC)),
            local_TRS_words=[c.read(node+off)for off in TRS],flags=c.read(node+0x54,1),
            script_cursor=script(c.read(node+0x70)),wait_word=c.read(node+0x74),frame_word=c.read(node+0x7C),
            FTParts_flags=c.read(part+0xC,1),is_have_anim=c.read(part+0xE,1),native_transform_mode=c.read(part),
            native_transform_aux_word=c.read(part+4),native_local_matrix_words=[c.read(part+0x10+i*4)for i in range(16)],XObjs=xobjs,AObjs=objects)
    need(seen==anims.active,'Allocated native AObj is outside actual DObj lists')
    observed=dict(nodes=rows,present_game_joints=sorted(rows),is_use_animlocks_bit=bool(c.read(FP+0x190,1)&0x10),
        motion_flags=c.read(FP+0x198),original_hidden_helper_game9_present=9 in rows,original_hidden_helper_game31_present=31 in rows)
    draw_order(observed)
    return dict(graph=observed,GObj_frame_word=c.read(O+0x78),previous_TransN_words=[c.read(FP+off)for off in (0x19C,0x1A0,0x1A4)])


def projection(observed):
    return dict(observed,graph=original_projection(observed['graph']))


def alias_null(c,pools,anims,reference,clocks):
    ps=pointers(c,pools);need(set(ALIAS_IDS)<=ps.keys(),'Actual four setup aliases missing')
    for game in ALIAS_IDS:
        node=ps[game];part=c.read(node+0x84)
        need(c.read(node+0x6C)==0 and c.read(node+0x70)==0 and c.read(node+0x74)==NULL_ANIMATION and c.read(part+0xE,1)==0,
             'Actual NULL alias acquired AObj/program/active animation')
        need([c.read(node+off)for off in TRS]==reference[game], 'Native NULL alias no longer holds its real descriptor rest')
        need(c.read(node+0x7C)==clocks[game],'Inactive NULL alias native clock changed')


def install(rom,fighter,descriptors,character,detail,binary,head,flags):
    c,pools=construct(rom,fighter,descriptors,character,detail);c.constructor_attr=fighter.attr
    initial=snapshot(c,pools);initial_ps=pointers(c,pools);alias_clocks={g:c.read(initial_ps[g]+0x7C)for g in ALIAS_IDS if g in initial_ps};anims=AnimPool(c);array,relocations=FT.pointer_array(binary,head)
    data=bytearray(binary)
    for field,target in relocations.items():struct.pack_into('>I',data,field,SCRIPT+target)
    c.map(SCRIPT,data)
    c.map(0x80130100,rom.block(0x80130100,0x74))
    c.write(FP+0x9CC,SCRIPT);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    # Resume the actual SetStatus hidden/neutral/load/detach/locks fragment.
    # Resource lookup and caller frame are services, no body instruction trap.
    saved=c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
    try:
        c.r[29]-=0x100;c.r[16],c.r[17],c.r[14]=0,FP,MOTION;c.write(MOTION+8,flags);c.write(c.r[29]+0x80,0)
        c.run(0x800E75B8,stop_at=0x800E766C,limit=500000)
        before=snapshot(c,pools);ps=pointers(c,pools);children={g:[]for g in ps}
        for game,row in before['nodes'].items():
            child=row['child']
            while child is not None:
                children[game].append(child);child=before['nodes'][child]['next']
        top=children[0];need(len(top)==1,'Actual pre-loader tree must have one TopN child')
        order=[]
        def walk(game):
            order.append(game)
            for child in children[game]:walk(child)
        walk(top[0]);need(len(order)==len(array),'Actual constructor parser order/array length mismatch')
        c.write(c.r[29]+0x84,MAIN+fighter.attr);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.);c.write(c.r[29]+0xA0,0)
        c.run(0x800E766C,stop_at=0x800E78A8,limit=700000)
        loaded=state(c,pools,anims)
        aliases={g:initial['nodes'][g]['local_TRS_words']for g in ALIAS_IDS if g in initial['nodes']}
        for g,wanted in aliases.items():need([c.read(ps[g]+off)for off in TRS]==wanted,'Native loader changed a NULL alias descriptor-rest pose')
        c.run(0x800E07D4,a0=O,limit=700000)
        return c,pools,anims,dict(initial_constructor=initial,pre_loader=before,pre_load_parser_order=order,
            actual_parser_NULL_games=[g for g,start in zip(order,array)if start is None],loaded_before_first_player=loaded,alias_descriptor_rest_TRS=aliases,alias_initial_inactive_clock_words=alias_clocks)
    except BaseException as error:
        error.actual_constructor_cpu=c;raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
