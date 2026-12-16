"""Execute captured Bomberman callbacks as MIPS; no emulator/gameplay claim.

Own callbacks, native Item gravity/kinetics/state/attack refresh, fighter kinetics
and model-part selection execute actual captured bytes. File/render allocation,
full status loading, fighter input routing and stage geometry are explicit
service boundaries. No source-code simulation supplies the move behavior.
Run through the coordinator's heavy_resource lease with --rom and --symbols.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from blitz_mips import CompiledRom,Mips,symbols,float_word,word_float
from SSB import N64,SSBtbl

CONFIG=None
O,FP,TOP,TORSO,PARTS=0x81000000,0x81001000,0x81003000,0x81004000,0x81004400
IBASE,IT,DOBJ=0x81008000,0x81008200,0x81008700
BOMB,MAIN,MODEL=0x81200000,0x81400000,0x81500000

SLOTS=[('ThrowGround',0xDF,'ground_nsp','NSP_GROUND',28,8),
       ('ThrowAir',0xE0,'air_nsp','NSP_AIR',28,8),
       ('JetGround',0xE1,'ground_usp','USP_GROUND',52,8),
       ('JetAir',0xE2,'air_usp','USP_AIR',52,8),
       ('DropGround',0xE3,'ground_dsp','DSP_GROUND',26,9),
       ('DropAir',0xE4,'air_dsp','DSP_AIR',26,9),
       ('KickGround',0xE5,None,'KICK_GROUND',26,9)]


class BombermanMips(Mips):
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==17 and (word>>21)&31==16 and word&63==5:
            self.pc=pc
            self.f[(word>>6)&31]=self.f[(word>>11)&31]&0x7fffffff
        else:super().ordinary(pc)


def relocated(entry,base,external_bases):
    raw=bytearray(entry.extract('data'))
    def chain(head):
        if head is None:return []
        fields=[];seen=set()
        while head!=0x3fffc:
            if head in seen or head%4 or not 0<=head<=len(raw)-4:
                raise ValueError('Malformed captured relocation chain')
            seen.add(head);fields.append(head)
            head=struct.unpack_from('>H',raw,head)[0]*4
        return fields
    internal=chain(entry.tbl);external=chain(entry.res)
    ids=[int.from_bytes(entry.idx[i:i+2],'big') for i in range(0,len(entry.idx),2)]
    if len(ids)!=len(external):raise ValueError('Captured dependency count differs')
    for off in internal:
        target=struct.unpack_from('>H',raw,off+2)[0]*4
        struct.pack_into('>I',raw,off,base+target)
    for off,fid in zip(external,ids):
        target=struct.unpack_from('>H',raw,off+2)[0]*4
        # Unused dependencies stay unmapped so unexpected traversal fails.
        struct.pack_into('>I',raw,off,external_bases.get(fid,0x81800000+fid*0x10000)+target)
    return raw


@unittest.skipUnless(CONFIG,'Requires matching captured Bomberman ROM/symbols')
class BombermanRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols)
        cls.struct=cls.labels['Character.BOMBERMAN_character_struct']
        cls.own_id=cls.rom.fighter_id(cls.struct)
        cls.table=SSBtbl.fromROM(N64(cls.rom.data))
        cls.main_id=cls.rom.word(cls.struct);cls.model_id=cls.rom.word(cls.struct+0xC)
        cls.bomb_id=cls.rom.word(cls.struct+0x14)
        cls.file6_ptr=cls.rom.word(cls.struct+0x3C)
        cls.attr_off=cls.rom.word(cls.struct+0x60)
        cls.bases={cls.main_id:MAIN,cls.model_id:MODEL,cls.bomb_id:BOMB}
        cls.main=relocated(cls.table[cls.main_id],MAIN,cls.bases)
        cls.model=relocated(cls.table[cls.model_id],MODEL,cls.bases)
        cls.bomb=relocated(cls.table[cls.bomb_id],BOMB,cls.bases)
        cls.item_kind=cls.rom.word(cls.label('item_info_array','BombermanBomb'))
        if cls.rom.word(cls.label('item_info_array','BombermanBomb')+4)!=cls.file6_ptr:
            raise ValueError('Captured own Item descriptor and FTData file6 disagree')

    @classmethod
    def label(cls,name,scope='BombermanSpecial'):
        suffix=scope+'.'+name
        found=[v for k,v in cls.labels.items() if k==suffix or k.endswith('.'+suffix)]
        if len(found)!=1:raise ValueError('Missing/ambiguous captured label '+suffix)
        return found[0]

    def fixture(self,action=0xDF,*,air=False,facing=1,detail=1):
        c=BombermanMips(self.rom)
        c.map(O,bytes(0x30000));c.map(MAIN,self.main);c.map(MODEL,self.model);c.map(BOMB,self.bomb)
        c.map(0x800466FC,struct.pack('>I',O));c.map(0x80046700,bytes(4))
        c.map(0x800A50E8,struct.pack('>I',O+0x27000)) # actual match_info -> ordinary stage0
        c.map(0x80130000,bytes(0x5000));c.map(0x8018D000,bytes(0x1000))
        c.map(self.file6_ptr,struct.pack('>I',BOMB))
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP)
        c.float_at(TOP+0x78,1.) # native motion clock reads DObj.anim_speed
        c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0xE,detail,1)
        c.write(FP+0x24,action);c.write(FP+0x44,facing);c.write(FP+0x14C,int(air))
        c.write(FP+0x78,TOP+0x1C);c.write(FP+0x9C8,MAIN+self.attr_off)
        c.write(FP+0x8E8,TOP);c.write(FP+0x8E8+6*4,TORSO)
        c.write(TORSO+0x84,PARTS);c.write(FP+0x981,0,1) # modelpart status CURRENT byte
        c.write(FP+0xA0C,self.label('cleanup_'))
        c.float_at(O+0x78,1.)
        c.materials=[]
        # Native ClearAttackCollAll resets Remix per-player command tables.
        # Preserve actual captured table contents/pointers; only make them RAM.
        for name,length in (('hitbox_direction_.apply_direction_.hitbox_dir_table',80),
                            ('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table',48),
                            ('set_hitbox_hitlag_mul.player_table',48),
                            ('set_hitbox_di_mul.player_table',48)):
            address=self.labels['Command.'+name]
            c.map(address,self.rom.block(address,length))
        c.traps[0x800091F4]=lambda x:c.materials.append(('remove',x.r[4]))
        c.traps[0x800C8CB8]=lambda x:c.materials.append(('add',tuple(x.r[4:8])))
        # Native ftParamGetStatUpdateCount is global bookkeeping, not a move.
        c.traps[0x800EA74C]=lambda x:x.r.__setitem__(2,1)
        return c

    def statuses(self,c):
        events=[]
        def apply(x,action,frame=0):
            x.write(FP+0x24,action) # native order: NEW ID precedes old proc_status
            callback=x.read(FP+0xA0C)
            if callback:
                x.run(callback,a0=O);x.write(FP+0xA0C,0)
            x.write(O+0x78,frame)
        def status(x):
            values=tuple(x.r[5:8])+(x.read(x.r[29]+0x10),)
            events.append(('status',)+values);apply(x,values[0],values[1])
        def done(x):
            events.append(('done',));apply(x,0xE if x.read(FP+0x14C) else 0xA)
        def fall(x):
            events.append(('fall',word_float(x.r[5]),x.r[6],x.r[7],x.read(x.r[29]+0x10),
                           word_float(x.read(x.r[29]+0x14)),x.read(x.r[29]+0x18)))
            apply(x,0x3A);x.write(FP+0x14C,1)
        c.traps[0x800E6F24]=status;c.traps[0x800DEE54]=done;c.traps[0x801438F0]=fall
        return events

    def item(self,c,index=0,*,owner=O,kind=None,valid=True,ground=True,x=90,y=30,timer=180):
        obj=IBASE+index*0x1000;it=obj+0x200;node=obj+0x700
        c.write(obj+0x84,it);c.write(obj+0x74,node);c.write(it+4,obj)
        c.write(it+8,owner);c.write(it+0xC,self.item_kind if kind is None else kind)
        c.write(it+0x2D4,BOMB+0x40 if valid else 0xDEAD0000)
        c.write(it+0x354,FP)
        c.write(it+0x378,self.label('main_','BombermanBomb'))
        c.write(it+0x37C,self.label('map_','BombermanBomb'))
        c.write(it+0x24,1);c.write(it+0x108,int(not ground));c.write(it+0x2C0,timer)
        c.write(it+0x160,1);c.float_at(node+0x1C,x);c.float_at(node+0x20,y)
        return obj,it,node

    def constructor(self,c,*,exhausted=False):
        """Trap Item allocation ONLY for callback unit cases, record exact ABI.

        Dedicated constructor tests below execute actual itManagerMakeItem.
        """
        made=[]
        def create(x):
            vals=tuple(x.r[4:8]);flags=x.read(x.r[29]+0x10)
            pos=tuple(x.float_at(vals[2]+i*4) for i in range(3))
            vel=tuple(x.float_at(vals[3]+i*4) for i in range(3))
            made.append(dict(args=vals,flags=flags,pos=pos,vel=vel))
            if exhausted:x.r[2]=0;return
            obj,it,node=self.item(c,len(made)-1,owner=0,ground=False,x=pos[0],y=pos[1])
            for i,v in enumerate(vel):x.float_at(it+0x2C+i*4,v)
            x.r[2]=obj
        c.traps[0x8016E174]=create
        return made

    def effects(self,c):
        calls=[]
        c.traps[0x801005C8]=lambda x:calls.append(('particle',x.r[4]))
        c.traps[0x800269C0]=lambda x:calls.append(('sound',x.r[4]))
        return calls

    def native_constructor_services(self,c):
        """Native Item fields with explicit GC/tree/pool/stat service boundaries.

        The actual fresh native factory probe separately tests root promotion;
        this callback fixture supplies the post-promotion visible DObj only.
        """
        processes=[]
        c.traps[0x8016DFAC]=lambda x:x.r.__setitem__(2,IT)
        c.traps[0x80009968]=lambda x:x.r.__setitem__(2,IBASE)
        c.traps[0x80009DF4]=lambda x:None
        c.traps[0x800EA5BC]=lambda x:x.r.__setitem__(2,1)
        def nodes(x):
            self.assertEqual(x.r[4],IBASE)
            self.assertEqual(x.r[5],x.read(BOMB+0x40))
            self.assertEqual(x.r[6],0,'Owned bomb has no MObj table')
            x.write(IBASE+0x74,DOBJ)
            x.write(DOBJ+4,IBASE);x.write(DOBJ+0x14,1)
            desc=x.r[5]
            self.assertEqual(x.read(desc),0)
            if x.read(desc+44)==1:
                raw=bytes(self.table[self.bomb_id].extract('data'))
                from scripts.bomberman.bomb_floor import R9_BOMB, R10_BOMB
                from scripts.bomberman.bomb_wick import R12_BOMB
                from scripts.bomberman.bomb_tilt import R14_BOMB
                transform = self.rom.word(self.label('item_info_array','BombermanBomb') + 12)
                self.assertIn(hashlib.sha256(raw).hexdigest(),
                              {0x1B000000: (R9_BOMB,), 0x1C000000: (R10_BOMB, R12_BOMB, R14_BOMB)}[transform])
                self.assertEqual(x.read(desc+4),0,'Native disposable parent has no display list')
                self.assertEqual(x.read(desc+88),0x12)
                desc+=44 # Explicit GC boundary supplies the promoted child.
            else:
                self.assertEqual(x.read(desc+44),0x12) # Historical single-root callback subject.
            x.write(DOBJ+0x50,x.read(desc+4))
            for i in range(3):
                x.write(DOBJ+0x1C+i*4,x.read(desc+8+i*4))
                x.write(DOBJ+0x30+i*4,x.read(desc+20+i*4))
                x.write(DOBJ+0x40+i*4,x.read(desc+32+i*4))
        c.traps[0x8000F720]=nodes
        c.traps[0x800C9424]=lambda x:None # render-tree detach service
        c.traps[0x80008188]=lambda x:processes.append(tuple(x.r[4:8]))
        return processes

    def test_six_inputs_seven_complete_callback_arrays(self):
        for name,action,table,slot,_,_ in SLOTS:
            if table:self.assertEqual(self.rom.word(self.labels['Character.'+table+'.table']+4*self.own_id),self.label('initial_','Bomberman'+name))
            raw=struct.unpack('>5I',self.rom.block(self.labels['Character.BOMBERMAN_action_array']+(action-0xDC)*20,20))
            self.assertEqual(raw[1:],(self.label('main_','Bomberman'+name),0,
                                     self.label('physics_','Bomberman'+name),self.label('collision_','Bomberman'+name)))
            params=self.rom.word(self.struct+0x64)+(raw[0]>>22)*12
            anim,script,flags=struct.unpack('>3I',self.rom.block(params,12))
            self.assertGreater(len(self.table[anim].extract('data')),0)
            self.assertNotEqual(script,0x80000000)

    def test_initial_frame_zero_and_terminal_zero_all_six(self):
        for name,action,_,_,_,_ in SLOTS:
            c=self.fixture(0xA,air=name.endswith('Air'));events=self.statuses(c)
            c.run(self.label('initial_','Bomberman'+name),a0=O);events.clear()
            self.assertEqual(c.read(FP+0x24),action)
            self.assertEqual([c.read(FP+k) for k in (0x17C,0x180,0x184)],[0,0,0])
            c.run(self.label('main_','Bomberman'+name),a0=O);self.assertEqual(events,[])
            c.float_at(O+0x78,1.);c.run(self.label('main_','Bomberman'+name),a0=O)
            c.float_at(O+0x78,0.);c.run(self.label('main_','Bomberman'+name),a0=O)
            self.assertEqual(len(events),1,name)

    def test_release_once_on_repeated_skipped_and_landing_frames(self):
        for name,action,_,_,_,marker in [s for s in SLOTS if 'Jet' not in s[0]]:
            c=self.fixture(action,air=name.endswith('Air'));self.statuses(c);made=self.constructor(c)
            if name=='KickGround':
                obj,it,_=self.item(c);c.write(0x80046700,obj)
            c.float_at(O+0x78,marker+3);c.write(FP+0x17C,1)
            c.run(self.label('main_','Bomberman'+name),a0=O)
            self.assertEqual(len(made),0 if name=='KickGround' else 1)
            self.assertEqual(c.read(FP+0x180),1)
            if name=='KickGround':
                self.assertEqual(c.float_at(it+0x2C),44.)
                c.float_at(it+0x2C,20.) # duplicate marker must not restart slide
            for frame in (marker+3,marker+4):
                c.float_at(O+0x78,frame);c.write(FP+0x17C,1)
                c.run(self.label('main_','Bomberman'+name),a0=O)
            c.run(self.label('bomb_land_'),a0=O)
            c.write(FP+0x17C,1);c.run(self.label('main_','Bomberman'+name),a0=O)
            self.assertEqual(len(made),0 if name=='KickGround' else 1)
            self.assertEqual(c.read(FP+0x24),action)
            if name=='KickGround':self.assertEqual(c.float_at(it+0x2C),20.)

    def test_actual_native_event_parser_raises_flag0_at_owned_release_markers(self):
        for name,action,_,_,_,marker in SLOTS:
            c=self.fixture(action,air=name.endswith('Air'));self.statuses(c)
            raw=struct.unpack('>5I',self.rom.block(self.labels['Character.BOMBERMAN_action_array']+(action-0xDC)*20,20))
            params=self.rom.word(self.struct+0x64)+(raw[0]>>22)*12
            script=self.rom.word(params+4)
            c.float_at(FP+0x868,1.);c.write(FP+0x86C,script)
            c.traps[0x800269C0]=lambda x:None
            for frame in range(marker+1):
                c.float_at(O+0x78,frame)
                c.run(0x800E02A8,a0=O)
                self.assertEqual(c.read(FP+0x17C),int(frame>=marker),(name,frame))

    def test_pool_failure_consumes_attempt_and_native_constructor_failure(self):
        c=self.fixture();made=self.constructor(c,exhausted=True)
        c.float_at(O+0x78,8);c.write(FP+0x17C,1)
        c.run(self.label('main_','BombermanThrowGround'),a0=O)
        c.write(FP+0x17C,1);c.run(self.label('main_','BombermanThrowGround'),a0=O)
        self.assertEqual(len(made),1)
        # Execute real native constructor until its real free-list NULL return.
        c=self.fixture();c.traps[0x8016DFAC]=lambda x:x.r.__setitem__(2,0)
        c.r[5]=self.label('item_info_array','BombermanBomb');c.r[6]=TOP;c.r[7]=TOP+12
        c.run(self.label('spawn_','BombermanBomb'),a0=O)
        self.assertEqual(c.r[2],0)

    def test_actual_native_item_constructor_uses_own_footer_callbacks_and_bounds(self):
        c=self.fixture();processes=self.native_constructor_services(c)
        c.float_at(TOP,180.);c.float_at(TOP+4,250.);c.float_at(TOP+8,0.)
        c.float_at(TOP+12,43.);c.float_at(TOP+16,24.);c.float_at(TOP+20,0.)
        c.r[5]=self.label('item_info_array','BombermanBomb');c.r[6]=TOP;c.r[7]=TOP+12
        c.run(self.label('spawn_','BombermanBomb'),a0=O)
        self.assertEqual(c.r[2],IBASE);self.assertEqual(c.read(IBASE+0x84),IT)
        self.assertEqual(c.read(IT+0xC),self.item_kind)
        self.assertEqual(c.read(IT+0x2D4),BOMB+0x40)
        self.assertEqual(c.read(IT+0x378),self.label('main_','BombermanBomb'))
        self.assertEqual(c.read(IT+0x37C),self.label('map_','BombermanBomb'))
        self.assertEqual(c.read(IT+8),O);self.assertEqual(c.read(IT+0x354),FP)
        self.assertEqual(c.read(IT+0x2C0),180);self.assertEqual(c.read(IT+0x248),0)
        self.assertEqual(c.read(IT+0x10C),0)
        self.assertEqual([c.float_at(DOBJ+0x1C+i*4) for i in range(3)],[180.,250.,0.])
        self.assertEqual([c.float_at(IT+0x2C+i*4) for i in range(3)],[43.,24.,0.])
        self.assertEqual(len(processes),3)
        self.assertEqual(processes[0][1],0x8016F534)

    def test_neutral_or_foreign_factory_parent_preserves_native_neutral_owner(self):
        for parent in (0,0xDEADBEEF,self.own_id+1):
            c=self.fixture();self.native_constructor_services(c)
            c.r[5]=self.label('item_info_array','BombermanBomb');c.r[6]=TOP;c.r[7]=TOP+12
            if parent==0xDEADBEEF:c.write(O,0x400)
            elif parent:c.write(FP+8,parent)
            c.run(self.label('spawn_','BombermanBomb'),a0=O if parent else 0)
            self.assertEqual(c.read(IT+8),0);self.assertEqual(c.read(IT+0x354),0)
            self.assertEqual(c.read(IT+0x2C0),180)

    def test_ground_drop_and_air_drop_vectors_have_no_forward_throw(self):
        for action,name in ((0xE3,'DropGround'),(0xE4,'DropAir')):
            c=self.fixture(action,air=action==0xE4,facing=-1);made=self.constructor(c)
            c.r[5]=1;c.run(self.label('release_','BombermanBomb'),a0=O)
            self.assertEqual(made[0]['vel'],(0.,-8.,0.))
            self.assertEqual(made[0]['pos'],(-85.,110.,0.))
            self.assertEqual(c.read(IT+0x2C0),180)
        c=self.fixture(facing=-1);made=self.constructor(c);c.r[5]=0
        c.run(self.label('release_','BombermanBomb'),a0=O)
        self.assertEqual(made[0]['vel'],(-26.,44.,0.))

    def test_kick_only_own_grounded_matching_descriptor_preserves_fuse(self):
        for failure in (None,'foreign_owner','creator_stamp','kind','descriptor','air_bomb','air_actor','behind','height','range','blast'):
            c=self.fixture(0xE5,air=failure=='air_actor');made=self.constructor(c)
            obj,it,node=self.item(c,owner=0xDEADBEEF if failure=='foreign_owner' else O,
                                  kind=self.item_kind+1 if failure=='kind' else None,
                                  valid=failure!='descriptor',ground=failure!='air_bomb',
                                  x=-90 if failure=='behind' else 300 if failure=='range' else 90,
                                  y=200 if failure=='height' else 30,timer=73)
            if failure=='blast':c.write(it+0x378,self.label('blast_main_','BombermanBomb'))
            if failure=='creator_stamp':c.write(it+0x354,FP+0xC00)
            c.write(0x80046700,obj);c.r[5]=3
            c.run(self.label('release_','BombermanBomb'),a0=O)
            if failure is None:
                self.assertEqual(made,[]);self.assertEqual(c.float_at(it+0x2C),44.);self.assertEqual(c.read(it+0x2C0),73)
                self.assertEqual(c.read(it+0x358),0)
                self.assertNotEqual(c.read(it+0x10C),0)
                self.assertEqual(c.float_at(it+0x138),96.)
            else:
                self.assertEqual(made,[],failure)
                self.assertEqual(c.r[2],0,failure)
            if failure=='descriptor':
                self.assertNotIn(it+8,c.reads,'Invalid descriptor must fail before owner read')

    def test_kicked_bomb_fighter_contact_detonates_but_floor_landing_stays_timed(self):
        for facing in (-1,1):
            c=self.fixture(0xE5,facing=facing);obj,it,node=self.item(c,x=90*facing,timer=73);self.effects(c)
            c.write(0x80046700,obj);c.r[5]=3;c.run(self.label('release_','BombermanBomb'),a0=O)
            self.assertEqual(c.float_at(it+0x2C),44.*facing)
            c.write(it+0x380,self.label('explode_','BombermanBomb'))
            c.run(c.read(it+0x380),a0=obj)
            self.assertEqual(c.read(it+0x350),1);self.assertEqual(c.read(it+0x2C0),18)
            self.assertEqual(c.read(it+0x110),12);self.assertEqual(c.float_at(it+0x138),275.)
        c=self.fixture(0xE5);obj,it,node=self.item(c,timer=73)
        c.write(0x80046700,obj);c.r[5]=3;c.run(self.label('release_','BombermanBomb'),a0=O)
        c.write(it+0x108,1)
        c.traps[0x801737B8]=lambda x:x.write(it+0x8E,0x800,2)
        c.run(self.label('map_','BombermanBomb'),a0=obj)
        self.assertEqual(c.read(it+0x350),0);self.assertEqual(c.read(it+0x2C0),73)
        self.assertEqual(c.read(it+0x108),0)

    def test_down_entry_dry_scan_selects_intentional_kick_without_item_writes(self):
        for nearby in (False,True):
            c=self.fixture(0xA);events=self.statuses(c);made=self.constructor(c)
            obj,it,_=self.item(c,x=90 if nearby else 400,timer=51)
            c.write(0x80046700,obj)
            before=bytes(c.read(it+i,1) for i in range(0x3A0))
            c.run(self.label('initial_','BombermanDropGround'),a0=O)
            self.assertEqual(c.read(FP+0x24),0xE5 if nearby else 0xE3)
            self.assertEqual(before,bytes(c.read(it+i,1) for i in range(0x3A0)))
            self.assertEqual(made,[])
            self.assertEqual(events[0][1],0xE5 if nearby else 0xE3)

    def test_selected_kick_whiffs_if_bomb_gone_without_fallback_placement(self):
        for missing in ('retired','invalid','air_actor'):
            c=self.fixture(0xA);self.statuses(c);made=self.constructor(c)
            obj,it,_=self.item(c);c.write(0x80046700,obj)
            c.run(self.label('initial_','BombermanDropGround'),a0=O)
            self.assertEqual(c.read(FP+0x24),0xE5)
            if missing=='retired':c.write(0x80046700,0)
            elif missing=='invalid':c.write(it+0x2D4,0xDEADBEEF)
            else:c.run(self.label('depart_'),a0=O)
            c.write(FP+0x17C,1);c.float_at(O+0x78,9.)
            c.run(self.label('main_','BombermanKickGround'),a0=O)
            self.assertEqual(made,[]);self.assertEqual(c.read(FP+0x180),1)

    def test_three_bomb_cap_is_per_current_owner_without_persistent_counter(self):
        c=self.fixture();made=self.constructor(c);objects=[]
        for i in range(3):objects.append(self.item(c,i,x=500+i*200)[0])
        for a,b in zip(objects,objects[1:]):c.write(a+4,b)
        c.write(0x80046700,objects[0]);c.r[5]=0
        c.run(self.label('release_','BombermanBomb'),a0=O);self.assertEqual(made,[])
        c.write(objects[-1]+0x200+8,0xDEADBEEF);c.r[5]=0
        c.run(self.label('release_','BombermanBomb'),a0=O);self.assertEqual(len(made),1)

    def test_fuse_180_updates_independent_of_creator_death_and_blast_retires(self):
        c=self.fixture();obj,it,node=self.item(c,ground=True);fx=self.effects(c)
        c.write(O+0x84,0) # no callback may dereference the dead creator
        for tick in range(179):
            c.run(self.label('main_','BombermanBomb'),a0=obj)
            self.assertEqual(c.read(it+0x350),0)
        c.run(self.label('main_','BombermanBomb'),a0=obj)
        self.assertEqual(c.read(it+0x350),1);self.assertEqual(c.read(it+8),0)
        self.assertEqual(c.read(it+0x378),self.label('blast_main_','BombermanBomb'))
        self.assertEqual(c.read(it+0x110),12);self.assertEqual(c.float_at(it+0x138),275.)
        self.assertEqual(c.read(it+0x158,1),2);self.assertEqual(c.read(it+0x154,1),1)
        self.assertEqual([x[0] for x in fx],['particle','sound'])
        for _ in range(3):c.run(self.label('explode_','BombermanBomb'),a0=obj)
        self.assertEqual(len(fx),2)
        outcomes=[]
        for _ in range(3):c.run(self.label('blast_main_','BombermanBomb'),a0=obj);outcomes.append(c.r[2])
        self.assertEqual(outcomes,[0,0,1])

    def test_native_item_gravity_ground_friction_and_map_transition(self):
        c=self.fixture();obj,it,node=self.item(c,ground=False,timer=100)
        c.run(self.label('main_','BombermanBomb'),a0=obj)
        self.assertEqual(c.float_at(it+0x30),-1.5);self.assertEqual(c.read(it+0x2C0),99)
        c.write(it+0x108,0);c.float_at(it+0x2C,44.)
        c.run(self.label('main_','BombermanBomb'),a0=obj)
        self.assertAlmostEqual(c.float_at(it+0x2C),44*.992,places=4)
        c.run(self.label('begin_air_','BombermanBomb'),a0=obj)
        self.assertEqual(c.read(it+0x108),1);self.assertEqual(c.read(it+0x2C0),98)
        self.assertEqual(c.read(it+0x378),self.label('main_','BombermanBomb'))

    def test_native_item_map_service_routes_floor_wall_and_departure(self):
        for kinetic,mask in ((0,0),(0,0x21),(1,0x800),(1,0x20)):
            c=self.fixture();obj,it,node=self.item(c,ground=not kinetic,timer=20)
            services=[]
            def ground(x):services.append(('ground',x.r[5]));x.write(it+0x8E,mask,2)
            def air(x):services.append(('air',x.r[5]));x.write(it+0x8E,mask,2);x.r[2]=int(bool(mask))
            c.traps[0x801735A0]=ground;c.traps[0x801737B8]=air
            c.traps[0x801737EC]=lambda x:services.append(('rebound',tuple(x.r[5:8])))
            c.float_at(it+0x2C,44.);c.float_at(it+0x30,-10.)
            c.run(self.label('map_','BombermanBomb'),a0=obj)
            if not kinetic:self.assertEqual(services[0],('ground',self.label('begin_air_','BombermanBomb')))
            if not kinetic and mask:self.assertEqual(c.float_at(it+0x2C),0.)
            if kinetic and mask==0x800:self.assertEqual(c.read(it+0x108),0);self.assertEqual(c.float_at(it+0x30),0.)
            if kinetic and mask==0x20:self.assertEqual(services[1][0],'rebound')
            self.assertEqual(c.read(it+0x2C0),20)

    def test_jet_launch_steer_thrust_end_and_special_fall_are_finite(self):
        for name,action in (('JetGround',0xE1),('JetAir',0xE2)):
            c=self.fixture(action,air=name.endswith('Air'));events=self.statuses(c)
            c.run(self.label('initial_','Bomberman'+name),a0=O);events.clear()
            self.assertEqual(c.read(FP+0x148,1),c.read(MAIN+self.attr_off+0x64))
            for frame in (0,7):
                c.float_at(O+0x78,frame);c.run(self.label('main_','Bomberman'+name),a0=O)
                self.assertEqual(c.read(FP+0x180),0)
            c.float_at(O+0x78,8);c.write(FP+0x17C,1)
            c.run(self.label('main_','Bomberman'+name),a0=O)
            self.assertEqual(c.read(FP+0x14C),1)
            for stick in (-127,-80,0,80,127):
                c.write(FP+0x1C2,stick,1)
                c.run(self.label('physics_'),a0=O)
                self.assertLessEqual(abs(c.float_at(FP+0x48)),25.60001)
                self.assertEqual(c.float_at(FP+0x4C),32.)
            c.float_at(O+0x78,35);c.run(self.label('main_','Bomberman'+name),a0=O)
            self.assertEqual(c.read(FP+0x180),2)
            calls=[];c.traps[0x800D90E0]=lambda x:calls.append('gravity')
            c.run(self.label('physics_'),a0=O);self.assertEqual(calls,['gravity'])
            c.float_at(O+0x78,52);c.run(self.label('main_','Bomberman'+name),a0=O)
            self.assertEqual(events,[('fall',.75,0,1,1,18.,0)])
            self.assertEqual(c.read(FP+0x24),0x3A)

    def test_walkoff_bomb_landing_preserve_release_and_jet_reconsumes_jumps(self):
        for action in (0xDF,0xE1):
            c=self.fixture(action);c.write(FP+0x180,1)
            c.run(self.label('depart_'),a0=O)
            self.assertEqual(c.read(FP+0x14C),1);self.assertEqual(c.read(FP+0x180),1)
            expected=c.read(MAIN+self.attr_off+0x64) if action==0xE1 else 1
            self.assertEqual(c.read(FP+0x148,1),expected)
        c=self.fixture(0xE0,air=True);c.write(FP+0x180,1)
        c.run(self.label('bomb_land_'),a0=O)
        self.assertEqual(c.read(FP+0x180),1);self.assertEqual(c.read(FP+0x24),0xE0)
        self.assertEqual(c.read(FP+0x14C),0)

    def test_jet_map_stops_walls_and_respects_native_cliff_status_change(self):
        for mask in (0,1,0x20,0x400):
            c=self.fixture(0xE2,air=True);c.write(FP+0x180,1);routes=[]
            def map_service(x):routes.append(x.r[5]);x.write(FP+0xCE,mask,2)
            c.traps[0x800DE80C]=map_service
            c.run(self.label('collision_'),a0=O)
            self.assertEqual(routes,[self.label('jet_land_')])
            self.assertEqual(c.read(FP+0x180),3 if mask else 1)
        c=self.fixture(0xE2,air=True);c.write(FP+0x180,1)
        c.traps[0x800DE80C]=lambda x:x.write(FP+0x24,0x73) # actual cliff state is service-owned
        c.run(self.label('collision_'),a0=O)
        self.assertEqual(c.read(FP+0x24),0x73)
        c=self.fixture(0xE2,air=True);events=self.statuses(c)
        c.run(self.label('jet_land_'),a0=O)
        self.assertEqual(c.read(FP+0x14C),0);self.assertEqual(events[0][1],0x3B)

    def test_cleanup_actual_native_torso_variant_reset_all_lods_and_interruptions(self):
        for detail in (1,2):
            for new_action in (0x28,0x3B,0,0xA):
                c=self.fixture(0xE2,air=True,detail=detail)
                c.r[5]=6;c.r[6]=2;c.run(0x800E8C70,a0=O)
                old=c.read(TORSO+0x50);self.assertEqual(c.read(FP+0x981,1),2)
                c.write(FP+0x24,new_action);c.write(FP+0x17C,1);c.write(FP+0x180,1)
                c.run(self.label('cleanup_'),a0=O)
                self.assertEqual(c.read(FP+0x981,1),0)
                self.assertNotEqual(c.read(TORSO+0x50),old)
                self.assertEqual([c.read(FP+k) for k in (0x17C,0x180,0x184)],[0,0,0])

    def test_stale_and_foreign_special_callbacks_and_late_cleanup_are_quiet(self):
        for action,actor in ((0x28,self.own_id),(0xDF,self.own_id+1)):
            for name in ('bomb_main_','jet_main_','physics_','collision_','depart_','bomb_land_','jet_land_'):
                c=self.fixture(action);c.write(FP+8,actor);c.write(FP+0x17C,1)
                before=bytes(c.read(FP+i,1) for i in range(0xC00))
                c.r[5]=0xDF if name!='jet_main_' else 0xE1
                c.run(self.label(name),a0=O)
                self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)))
        c=self.fixture(0x28);c.write(FP+0xA0C,0x12345678);c.write(FP+0x17C,9)
        c.run(self.label('cleanup_'),a0=O);self.assertEqual(c.read(FP+0x17C),9)


class BombermanEntryChecks:
    """Attached only by --with-entry for captures that contain the owned entry."""
    def test_entry_tables_and_both_appear_slots_use_own_callbacks(self):
        self.assertEqual(self.rom.word(self.labels['Character.entry_script.table']+self.own_id*4),self.label('begin_','BombermanEntrance'))
        self.assertEqual(struct.unpack('>2I',self.rom.block(self.labels['Character.entry_action.table']+self.own_id*8,8)),(0xDD,0xDE))
        for action in (0xDD,0xDE):
            words=struct.unpack('>5I',self.rom.block(self.labels['Character.BOMBERMAN_action_array']+(action-0xDC)*20,20))
            self.assertEqual(words[1:],(self.label('main_','BombermanEntrance'),0,
                                        self.label('physics_','BombermanEntrance'),self.label('collision_','BombermanEntrance')))
            row=self.rom.word(self.struct+0x64)+(words[0]>>22)*12
            self.assertEqual(self.rom.word(row+4),self.label('moveset','BombermanEntrance'))
            self.assertEqual(self.rom.word(self.label('moveset','BombermanEntrance')),0)

    def test_entry_native_jump_continuation_restores_saved_facing_without_pipe(self):
        for facing in (-1,1):
            c=self.fixture(0xDD,air=True);c.r[16]=FP;c.r[17]=O
            c.write(FP+0xB1C,facing);c.write(FP+0x44,0);c.write(FP+0xB24,1)
            c.run(self.label('begin_','BombermanEntrance'),stop_at=0x8013DD68)
            self.assertEqual(c.read(FP+0x44),facing&0xffffffff)
            self.assertEqual(c.read(FP+0xB24),0)
            self.assertEqual(c.calls,[],'Hook must tail into effect-free common setup')
        c=self.fixture(0xDD,air=True);c.r[16]=FP;c.r[17]=O;c.write(FP+8,self.own_id+1)
        before=bytes(c.read(FP+i,1) for i in range(0xC00))
        c.run(self.label('begin_','BombermanEntrance'),stop_at=0x8013DD68)
        self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)))

    def test_entry_45tick_and_terminal0_run_native_facing_position_floor_restore(self):
        for end in (45,0):
            c=self.fixture(0xDE,air=True);completed=[]
            c.write(FP+0xB1C,-1);c.write(FP+0xB20,7)
            for k,v in enumerate((300.,70.,0.)):c.float_at(FP+0x854+k*4,v);c.float_at(TOP+0x1C+k*4,v)
            c.traps[0x8013E1C8]=lambda x:completed.append(x.r[4]) # Wait loading boundary only
            c.float_at(O+0x78,0.)
            c.run(self.label('main_','BombermanEntrance'),a0=O);self.assertEqual(completed,[])
            for frame in (1,20,44):
                c.float_at(O+0x78,frame);c.run(self.label('main_','BombermanEntrance'),a0=O)
                self.assertEqual(completed,[])
            c.float_at(O+0x78,end);c.run(self.label('main_','BombermanEntrance'),a0=O)
            self.assertEqual(completed,[O]);self.assertEqual(c.read(FP+0x44),0xffffffff)
            self.assertEqual(c.read(FP+0xEC),7)
            self.assertEqual([c.float_at(TOP+0x1C+k*4) for k in range(3)],[300.,70.,0.])

    def test_entry_quiet_physics_needs_no_transn_and_stale_callbacks_are_quiet(self):
        c=self.fixture(0xDD,air=True)
        for k in range(3):c.float_at(FP+0x48+k*4,30.);c.float_at(TOP+0x1C+k*4,100.+k)
        c.run(self.label('physics_','BombermanEntrance'),a0=O)
        self.assertEqual([c.float_at(FP+0x48+k*4) for k in range(3)],[0.,0.,0.])
        self.assertEqual([c.float_at(TOP+0x1C+k*4) for k in range(3)],[100.,101.,102.])
        for action in (0xA,0xDF):
            c=self.fixture(action);before=bytes(c.read(FP+i,1) for i in range(0xC00))
            c.run(self.label('physics_','BombermanEntrance'),a0=O)
            c.run(self.label('main_','BombermanEntrance'),a0=O)
            self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--symbols',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--with-entry',action='store_true',help='Require owned quiet entry in this capture')
    CONFIG=ap.parse_args();BombermanRuntimeTests.__unittest_skip__=False
    if CONFIG.with_entry:
        for name,method in vars(BombermanEntryChecks).items():
            if name.startswith('test_'):setattr(BombermanRuntimeTests,name,method)
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result
    report=dict(schema='bomberman-compiled-runtime-v1',tests_run=result.testsRun,
                failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
                successful=result.wasSuccessful(),rom_sha256=hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest(),
                symbols_sha256=hashlib.sha256(CONFIG.symbols.read_bytes()).hexdigest(),
                fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                owned_entry_checks_requested=CONFIG.with_entry,
                boundaries=['GC/item allocation in callback units','fighter status loading',
                            'native stage geometry','material/render submission','FX/audio allocation'],
                not_established=['live gameplay','GPU rendering','stage collision feel'])
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True)
    CONFIG.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report));raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
