"""Captured own native32 grab/capture/throw ownership and real anchor math.

Original29 source-matrix construction, status/resource loading, floor queries,
damage-state initialization, knockback magnitude and AV/stat storage are stated
boundaries. Real right16 point, auxiliary matrix/Euler, victim physics, capture,
takeover, release/staling and ownership clearing execute captured instructions.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_subzero_special_runtime as special
from tests import test_subzero_ice as ice
from scripts.subzero.probe_grab_anchor import AnchorRom,matrix,transform
from scripts.subzero.grab_data import GRABS
from scripts.subzero.native_specials import worlds as source_worlds,triangles
from scripts.blitz_humanoid.profile import target
from tests.blitz_mips import float_word,word_float
from SSB import N64,SSBtbl

def joint_cloud(body,profile,index):
    field=profile['descriptor']['high_offset']+index*profile['descriptor']['stride_bytes']+4
    return np.asarray(sorted({p for tri in triangles(body,target(body,field),profile['donor']['character']['table_head'])for p,c in tri}),float)

O,FP,TOP,HAND,ATTR=special.O,special.FP,special.TOP,ice.DOBJ,special.ATTR
V,VFP,VTOP,CHILD,VATTR,THROWN=0x81100000,0x81101000,0x81102000,0x81103000,0x81104000,0x81105000
THIRD,TFP,TTOP=0x81200000,0x81201000,0x81202000
HEAVY,LEFT,RPARTS=0x81010000,0x81011000,0x81012000


@unittest.skipUnless(ice.ROM and ice.SYMBOLS,'Set matching SUBZERO_ICE_ROM and SUBZERO_ICE_SYMBOLS')
class SubZeroGrabRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        special.SubZeroSpecialCompiledTests.setUpClass.__func__(cls)
        if not cls.manifest.get('own_grabs'):raise unittest.SkipTest('Historical capture predates native grabs')
        cls.capture_dir=Path(ice.ROM).parent;cls.rom=AnchorRom(Path(ice.ROM));cls.profile=json.loads((cls.package/'profile.json').read_text())
        cls.struct=cls.labels['Character.SUBZERO_character_struct'];cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.main=bytes(cls.table[cls.rom.word(cls.struct)].extract('data'));cls.attrs=cls.rom.word(cls.struct+0x60);cls.size=struct.unpack_from('>f',cls.main,cls.attrs)[0]
        cls.geometry=cls.manifest['grab_geometry'];cls.tracks={s:(cls.package/'animations'/(s+'.bin')).read_bytes()for s in GRABS};cls.body=bytes(cls.table[cls.rom.word(cls.struct+0xC)].extract('data'))

    def label(self,name,scope='SubZeroGrabs'):return self.labels[scope+'.'+name]

    def fixture(self,*,facing=1,size=1.,port=0):
        c=special.SubZeroSpecialCompiledTests.fixture(self);c.rom=self.rom;c.map(HEAVY,bytes(0x4000));c.map(0x800466FC,struct.pack('>I',O));c.write(FP+0x78,TOP+0x1C)
        c.map(V,bytes(0x7000));c.map(THIRD,bytes(0x4000));c.damage=[];c.percent=[];c.statuses=[];c.matrix_nodes=[];c.loader_nodes=[];c.current_pose=('GRAB',0)
        self.assertEqual((self.rom.word(0x80130240),self.rom.word(0x80130244)),(0x3FC90FDB,0xBFC90FDB))
        c.map(0x80130240,self.rom.block(0x80130240,8));cache=self.label('anchor_cache');c.map(cache,bytes(0x600))
        for actor,fp,top,kind,p in ((O,FP,TOP,self.own_id,port),(V,VFP,VTOP,0,1),(THIRD,TFP,TTOP,1,2)):
            c.write(actor,0x3E8);c.write(actor+0x84,fp);c.write(actor+0x74,top);c.write(fp+4,actor);c.write(fp+8,kind);c.write(fp+0xD,p,1)
            c.write(fp+0x44,(-facing if actor==V else facing)&0xFFFFFFFF);c.write(fp+0x12,9,1);c.write(fp+0x8E8,top)
            for i in range(3):c.float_at(top+0x40+i*4,self.size*size if actor==O else 1.)
            c.float_at(top+0x34,(facing if actor!=V else -facing)*math.pi/2);c.float_at(top+0x78,1.)
        c.write(O+4,V);c.write(V+4,THIRD);c.write(THIRD+4,0)
        # Actual stock-kind0 attributes, rather than an invented victim damage
        # profile. Its TransN is a declared nonzero geometry stress witness.
        stock=struct.unpack_from('>I',self.rom.data,0x92610)[0];main=bytes(self.table[self.rom.word(stock)].extract('data'));offset=self.rom.word(stock+0x60)
        c.map(VATTR,main[offset:offset+0x348]);c.write(VFP+0x9C8,VATTR);c.write(TFP+0x9C8,VATTR)
        table=target(self.main,self.attrs+0x338);c.map(THROWN,self.main[table:table+12*16]);c.write(ATTR+0x338,THROWN)
        c.write(VTOP+0x10,CHILD);c.write(FP+0x928,HAND);c.write(FP+0x910,LEFT);c.write(FP+0x95C,0);c.write(VFP+0x2C,50)
        for i,value in enumerate((18.,395.,-12.)):c.float_at(CHILD+0x1C+i*4,value)
        for name,length in (('hitbox_direction_.apply_direction_.hitbox_dir_table',80),('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table',48),
            ('set_hitbox_hitlag_mul.player_table',48),('set_hitbox_di_mul.player_table',48)):
            address=self.labels['Command.'+name];c.map(address,self.rom.block(address,length))
        announcer=self.labels['Toggles.entry_announcer_mode'];c.map(announcer,self.rom.block(announcer,8));c.write(announcer+4,2)
        c.map(0x8018CF80,bytes(4))
        c.traps[0x800269C0]=lambda cpu:None
        # Actual native staling executes against the base fixture's explicit battle state.
        def status(cpu):
            actor,action,start=cpu.r[4],cpu.r[5],cpu.r[6];fp=cpu.read(actor+0x84)
            if actor==O:
                node=cpu.read(fp+0x95C);c.loader_nodes.append(node);self.assertNotEqual(node,HAND);self.assertFalse(cache<=node<cache+0x600)
            old=cpu.read(fp+0xA0C);cpu.write(fp+0x24,action) # actual NEWstatus-before-cleanup contract
            if old:cpu.run(old,a0=actor)
            cpu.run(0x800E8518,a0=actor);cpu.write(fp+0xA0C,0);cpu.write(actor+0x78,start)
            record=0x80128DD8+action*20 if action<0xDC else self.labels['Character.SUBZERO_action_array']+(action-0xDC)*20
            motion=self.rom.word(record)>>22;cpu.write(fp+0x28,motion)
            for i,off in enumerate((0x9D4,0x9D8,0x9E0,0x9E4),1):cpu.write(fp+off,self.rom.word(record+i*4))
            if actor==O and motion!=0x3FE:
                param=self.labels['Character.SUBZERO_param_array']+motion*12;flags=self.rom.word(param+8)
                cpu.write(FP+0x95C,HEAVY if flags&0x10000000 else 0);script=self.rom.word(param+4)
                if action in (0xA6,0xA7,0xA9,0xAA):
                    slot={0xA6:'GRAB',0xA7:'GRAB_PULL',0xA9:'THROW_F',0xAA:'THROW_B'}[action];c.current_pose=(slot,max(0,min(GRABS[slot]['duration'],word_float(start))))
                    if script<0x80400000:raise AssertionError('Own direct events not captured')
                else:script=0 # inherited Wait/Fall/Hurt resource load is outside this fixture
                cpu.write(FP+0x86C,script);cpu.write(FP+0x8AC,script);cpu.float_at(FP+0x868,1.)
                if script:cpu.run(0x800E02A8,a0=O)
            if actor==O:
                cpu.r[5]=action;cpu.run(self.label('on_action_changed_'),a0=FP)
            cpu.statuses.append((actor,action))
        c.traps[0x800E6F24]=status
        def finish(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);cpu.r[5]=0x1A if cpu.read(fp+0x14C)else 0xA;cpu.r[6]=0;status(cpu)
        c.traps[0x800DEE54]=finish
        c.traps[0x800E0830]=lambda cpu:None # animation resource loader; own events execute above
        c.traps[0x800E823C]=lambda cpu:None # voice/procDamage service
        c.traps[0x800E806C]=lambda cpu:None # rumble
        c.traps[0x80101500]=lambda cpu:None # catch swirl AV
        c.traps[0x8014A72C]=lambda cpu:None # capture floor surface query
        c.traps[0x8014ADB0]=lambda cpu:None # pair-separation terrain
        c.traps[0x800E8A24]=lambda cpu:None # hurt color/state initialization
        c.traps[0x800E9D78]=lambda cpu:cpu.f.__setitem__(0,float_word(70.)) # native knockback magnitude boundary
        c.traps[0x800E8AAC]=lambda cpu:cpu.r.__setitem__(2,1)
        c.traps[0x800E9814]=lambda cpu:None
        c.traps[0x80165024]=lambda cpu:None
        def source_matrix(cpu):
            node=cpu.r[5];cpu.matrix_nodes.append(node)
            if node==HEAVY:
                w=self.actor_world(c,25);w[:3,:3]/=np.linalg.norm(w[:3,:3],axis=0)[None,:]
                for r in range(4):
                    for col in range(4):cpu.float_at(cpu.r[4]+(col*4+r)*4,float(w[r,col]))
            elif cache<=node<cache+0x600:
                service=cpu.traps.pop(0x800C9A38)
                try:cpu.run(0x800C9A38)
                finally:cpu.traps[0x800C9A38]=service
            else:raise AssertionError('Unexpected/left-hand matrix request '+hex(node))
        c.traps[0x800C9A38]=source_matrix
        def damage(cpu):
            self.assertEqual(cpu.read(FP+0x95C),HEAVY)
            c.damage.append(dict(actor=cpu.r[4],damage=cpu.r[6],angle=cpu.read(cpu.r[29]+0x10),lr=cpu.read(cpu.r[29]+0x14)))
            status(cpu)
        c.traps[0x80140EE4]=damage
        def percent(cpu):c.percent.append((cpu.r[4],cpu.r[5]));cpu.write(cpu.r[4]+0x2C,cpu.read(cpu.r[4]+0x2C)+cpu.r[5])
        c.traps[0x800EA248]=percent
        for address in (0x800EAA2C,0x800EA98C,0x800EA614):c.traps[address]=lambda cpu:None
        # Execute the actual per-port Size constructor/TopN adjustment, then
        # evaluate the source point against its real resulting actor scale.
        address=self.labels['Size.multiplier_table'];c.map(address,self.rom.block(address,0x60))
        for name in ('KirbyHats.magic_hat_on','KirbyHats.taunt_loses_power','KirbyHats.spawn_with_hat'):c.map(self.labels[name],bytes(16))
        c.r[3]=FP;c.r[10]=0x8100F000;c.f[0]=float_word(self.size);c.run(self.labels['Size.initialize_base_multiplier_table_'])
        c.float_at(address+port*4,size);c.r[17]=FP;c.r[25]=FP+0x80;c.run(self.labels['Size.adjust_top_joint_and_ecb_'])
        for i in range(3):self.assertAlmostEqual(c.float_at(TOP+0x40+i*4),self.size*size,places=5)
        self.set_pose(c,'GRAB',0)
        return c

    def actor_world(self,c,joint):
        slot,tick=c.current_pose;pose=[np.asarray(m,float)for m in source_worlds(self.profile,self.tracks[slot],tick)]
        prefix=matrix(tuple(c.float_at(TOP+off)for off in (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)))
        return prefix@pose[joint]

    def set_pose(self,c,slot,tick):
        c.current_pose=(slot,tick);c.float_at(O+0x78,tick)
        # Native catch swirl queries genuine29 before the owned victim
        # callback. It needs the same real owner/FTParts cache as right/left,
        # not merely a nonzero hidden29 table pointer.
        for node,joint,parts in ((HAND,12,RPARTS),(LEFT,6,RPARTS+0x100),(HEAVY,25,RPARTS+0x200)):
            w=self.actor_world(c,joint);c.write(node+4,O);c.write(node+0x84,parts);c.write(parts+5,1,1)
            for r in range(4):
                for col in range(4):c.float_at(parts+0x50+(col*4+r)*4,float(w[r,col]))

    def begin_search(self,c):
        c.run(0x80149BA8,a0=O)
        self.assertEqual(c.read(FP+0x294),0) # frame0 already parsed by status loader
        for frame in range(1,8):self.set_pose(c,'GRAB',frame);c.run(0x800E02A8,a0=O)
        c.run(self.label('grab_main_'),a0=O);self.assertEqual(c.read(FP+0x83C),self.label('capture_'));self.assertNotEqual(c.read(FP+0x294),0)

    def capture_victim(self,c):
        self.begin_search(c)
        c.write(FP+0x830,V);c.run(0x80149F04,a0=O);self.set_pose(c,'GRAB_PULL',0);c.r[5]=O;c.run(self.label('capture_'),a0=V)
        self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(V,O));self.assertEqual(c.read(FP+0x95C),HEAVY)
        self.assertEqual(c.read(VFP+0x9E0),self.label('victim_physics_'))

    def held(self,c):
        self.capture_victim(c);self.set_pose(c,'GRAB_PULL',14);c.float_at(O+0x78,-1);c.run(self.label('pull_main_'),a0=O);self.assertEqual(c.read(FP+0x24),0xA8)

    def test_four_flags_native_hidden_selection_and_hold_sentinel(self):
        self.assertEqual(self.rom.word(self.labels['Character.on_action_changed.table']+self.own_id*4),self.label('on_action_changed_'))
        for action,slot in ((0xA6,'GRAB'),(0xA7,'GRAB_PULL'),(0xA9,'THROW_F'),(0xAA,'THROW_B')):
            index=self.rom.word(0x80128DD8+action*20)>>22;param=self.labels['Character.SUBZERO_param_array']+index*12
            self.assertEqual((self.rom.word(param+4),self.rom.word(param+8)),(self.label(slot.lower(),'SubZeroGrabsData'),0x10000001))
        self.assertEqual(self.rom.word(0x80128DD8+0xA8*20)>>22,0x3FE)
        for before,after,operation in ((0,0x10000000,'create'),(0x10000000,0,'eject')):
            c=self.fixture();calls=[]
            for address,name in ((0x800E69C4,'create'),(0x800E6CE0,'retain'),(0x800E6E00,'eject')):c.traps[address]=lambda cpu,name=name:calls.append((name,cpu.r[5]))
            c.r[2]=after;c.r[3]=before;c.r[16]=0;c.r[17]=FP;c.r[24]=after;c.r[4]=0xFFFFFFE0
            c.run(0x800E75D0,stop_at=0x800E766C);self.assertEqual(calls,[(operation,3)])

    def test_real_search_window_right16_and_source_mesh_default_size_once(self):
        points=joint_cloud(self.body,self.profile,12);box=self.geometry['hand.R']
        for facing in (-1,1):
            for size in (.5,1.,2.):
                c=self.fixture(facing=facing,size=size);c.run(0x80149BA8,a0=O)
                self.assertEqual(c.read(FP+0x294),0) # the loader executed frame0 once
                for frame in range(1,25):
                    self.set_pose(c,'GRAB',frame);c.run(0x800E02A8,a0=O);active=GRABS['GRAB']['on']<=frame<GRABS['GRAB']['off'];self.assertEqual(bool(c.read(FP+0x294)),active)
                    if active:
                        self.assertEqual((c.read(FP+0x29C),c.read(FP+0x2A8)),(16,HAND));self.assertEqual(c.float_at(FP+0x2B8),box['radius']*size)
                        w=self.actor_world(c,12);center=transform(np.asarray([box['center']]),w)[0]
                        self.assertLessEqual(float(np.linalg.norm(transform(points,w)-center,axis=1).max()),c.float_at(FP+0x2B8))

    def test_actual_native_capture_pull_hold_and_restored_golden_helper(self):
        c=self.fixture();self.held(c);self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(V,O));self.assertEqual(c.read(FP+0x95C),HEAVY)
        self.assertTrue(all(n==HEAVY or self.label('anchor_cache')<=n<self.label('anchor_cache')+0x600 for n in c.matrix_nodes))
        self.assertNotIn(LEFT,c.matrix_nodes);self.assertEqual(c.read(self.label('anchor_cache')+0x170),0)

    def test_actual_upright_native_matrix_point_both_facings_and_size_with_wrist_negative_control(self):
        observations=[]
        for facing in (-1,1):
            for size in (.5,1.,2.):
                c=self.fixture(facing=facing,size=size);self.capture_victim(c);c.write(FP+0x24,0xA9);c.write(VFP+0x24,0xB9);self.set_pose(c,'THROW_F',16)
                for i,value in enumerate((.9,1.2,.7)):c.float_at(VTOP+0x40+i*4,value)
                c.run(self.label('victim_physics_'),a0=V)
                angles=[c.float_at(VTOP+0x30+i*4)for i in range(3)];location=[c.float_at(VTOP+0x1C+i*4)for i in range(3)];scales=[c.float_at(VTOP+0x40+i*4)for i in range(3)]
                w=matrix((*angles,*location,*scales));child=np.array([c.float_at(CHILD+0x1C+i*4)for i in range(3)]);point=transform(child[None,:],w)[0]
                self.assertLess(float(np.linalg.norm(point-self.actor_world(c,12)[:3,3])),.02);self.assertGreater(w[1,1]/scales[1],.99999)
                # This source's wrist-up points almost sideways (Y=.0376263,
                # about87.84degrees from upright), rather than Scorpion's
                # inverted wrist. A whole-wrist copy still fails the upright
                # victim contract; compare its real direction to the positive
                # native29 result instead of importing another actor's pose.
                wrist=self.actor_world(c,12);wrist_up=wrist[:3,1]/np.linalg.norm(wrist[:3,1]);native_up=w[:3,1]/scales[1]
                dot=float(np.dot(wrist_up,native_up));self.assertLess(abs(dot),.25)
                observations.append(dict(facing=facing,optional_size=size,actual_wrist_up=wrist_up.tolist(),native_victim_up=native_up.tolist(),wrong_whole_wrist_up_dot=dot))
                self.assertEqual(c.read(FP+0x95C),HEAVY)
        print(json.dumps(dict(subzero_source_specific_wrist_negative_control=observations)),flush=True)

    def test_real_wait_input_and_bthrow_entry_world_hand_continuity(self):
        for facing in (-1,1):
            for back in (False,True):
                c=self.fixture(facing=facing);self.held(c);before=self.actor_world(c,12)[:3,3].copy();lr=c.read(FP+0x44)
                c.write(FP+0xB18,5 if back else 0);c.write(FP+0x1C2,(-facing*80)&255,1);c.write(FP+0x1C4,0,1)
                c.run(self.label('wait_interrupt_'),a0=O);slot='THROW_B'if back else 'THROW_F'
                self.assertEqual(c.read(FP+0x24),0xAA if back else 0xA9);self.assertEqual(c.read(FP+0x44),lr)
                self.set_pose(c,slot,0);after=self.actor_world(c,12)[:3,3]
                self.assertLess(float(np.linalg.norm(after-before)),.3);self.assertEqual(c.read(VFP+0x9E0),self.label('victim_physics_'))
                # Pulled Y remains floor-constrained; native thrown physics
                # uses the full3D anchor. WorldX/Z must have no entry LR pop.
                c.run(self.label('victim_physics_'),a0=V);angles=[c.float_at(VTOP+0x30+i*4)for i in range(3)]
                position=[c.float_at(VTOP+0x1C+i*4)for i in range(3)];scales=[c.float_at(VTOP+0x40+i*4)for i in range(3)]
                point=transform(np.array([[18.,395.,-12.]]),matrix((*angles,*position,*scales)))[0]
                self.assertLess(float(np.linalg.norm(point-after)),.02)

    def test_real_release_damage_once_both_directions_and_terminal_clocks(self):
        for slot,action in (('THROW_F',0xA9),('THROW_B',0xAA)):
            for facing in (-1,1):
                for clock in (GRABS[slot]['release'],GRABS[slot]['duration']+10,-1,0):
                    c=self.fixture(facing=facing);self.capture_victim(c);c.write(FP+0x1C2,(-facing*80)&255,1);c.r[5]=int(slot=='THROW_F');c.run(0x8014A1E8,a0=O)
                    self.assertEqual(c.read(FP+0x24),action);self.set_pose(c,slot,GRABS[slot]['release']);c.write(FP+0x848,self.label('throw_'+slot[-1].lower()+'_descriptor','SubZeroGrabsData'))
                    c.write(FP+0x184,GRABS[slot]['direction']);c.float_at(O+0x78,clock)
                    if clock==0:c.write(FP+0x17C,1)
                    c.run(self.label('throw_main_'),a0=O);self.assertEqual(c.percent,[(VFP,GRABS[slot]['damage'])]);self.assertEqual(c.damage[-1]['damage'],GRABS[slot]['damage'])
                    self.assertEqual(c.damage[-1]['lr'],((-facing if slot=='THROW_F'else facing)&0xFFFFFFFF));self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,0))
                    # Damage/status services have already asserted genuine29
                    # before entry. A completed native Idle unloads that hidden
                    # node; require the current native descriptor's flags,
                    # rather than retain a grab-only helper after the throw.
                    state=c.read(FP+0x24)
                    if state not in (0xA9,0xAA):self.assertEqual(state,0xA)
                    motion=self.rom.word(0x80128DD8+state*20)>>22;flags=self.rom.word(self.labels['Character.SUBZERO_param_array']+motion*12+8)
                    self.assertEqual(c.read(FP+0x95C),HEAVY if flags&0x10000000 else 0)
                    cache=self.label('anchor_cache');self.assertEqual([c.read(cache+i)for i in (0x170,0x174,0x178,0x17C)],[0]*4)
                    c.run(self.label('throw_main_'),a0=O);self.assertEqual(len(c.damage),1)

    def test_actual_takeover_and_native_ko_separation_never_release_new_owner(self):
        c=self.fixture();self.capture_victim(c);c.write(FP+0x24,0xA9);c.write(FP+0x184,1)
        c.traps[0x8014A6B4]=lambda cpu:None # unrelated new captor's initial position boundary
        c.r[5]=THIRD;c.run(0x8014A860,a0=V);self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,THIRD))
        c.float_at(O+0x78,16);c.run(self.label('throw_main_'),a0=O);self.assertEqual(c.read(VFP+0x844),THIRD);self.assertEqual(c.damage,[])
        c=self.fixture();self.capture_victim(c);c.run(0x8014AF2C,a0=O);self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,0));self.assertEqual(c.damage,[])

    def test_missing_release_valid_initial_zero_then_finite_no_damage_separation(self):
        for clock in (-1,36,90):
            c=self.fixture();self.capture_victim(c);c.r[5]=0xA9;c.r[6]=0;c.r[7]=float_word(1);c.write(c.r[29]+0x10,0);c.run(0x800E6F24,a0=O)
            c.run(self.label('throw_main_'),a0=O);self.assertEqual(c.read(FP+0x840),V)
            c.float_at(O+0x78,clock);c.run(self.label('throw_main_'),a0=O);self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,0));self.assertEqual(c.damage,[])

    def test_post_service_same_kind_replacement_cannot_mutate_release_or_finish_new_actor(self):
        for kind in (1,self.own_id):
            c=self.fixture();self.capture_victim(c);c.write(FP+0x24,0xA9);c.write(FP+0x184,1);self.set_pose(c,'THROW_F',16)
            c.write(TFP+8,kind);c.write(TFP+0x24,0xA9);c.write(TFP+0x184,0x12345678);c.write(TFP+0x840,V)
            original=c.traps[0x800C9A38]
            def replace(cpu):original(cpu);cpu.write(O+0x84,TFP);cpu.write(TFP+4,O)
            c.traps[0x800C9A38]=replace;region,offset=c.region(TFP,0x1000);before=bytearray(region[offset:offset+0x1000]);struct.pack_into('>I',before,4,O)
            c.run(self.label('throw_main_'),a0=O);self.assertEqual(bytes(region[offset:offset+0x1000]),bytes(before));self.assertEqual(c.damage,[])
            self.assertEqual(c.read(self.label('anchor_cache')+0x170),0)

    def test_foreign_stale_callbacks_and_original29_slot_change_fail_closed(self):
        for name in ('grab_main_','pull_main_','wait_interrupt_','throw_main_'):
            c=self.fixture();c.write(FP+0x24,0x28);c.write(FP+0x184,1);before=bytes(c.read(FP+i,1)for i in range(0xC00));c.run(self.label(name),a0=O)
            self.assertEqual(before,bytes(c.read(FP+i,1)for i in range(0xC00)));self.assertEqual(c.damage,[])
        c=self.fixture();self.capture_victim(c);original=c.traps[0x800C9A38]
        def replace(cpu):original(cpu);cpu.write(FP+0x95C,LEFT)
        c.traps[0x800C9A38]=replace;c.run(self.label('victim_physics_'),a0=V);self.assertEqual(c.read(FP+0x95C),LEFT);self.assertEqual(c.read(self.label('anchor_cache')+0x170),0)

    def test_capture_service_replacement_cannot_rebind_a_new_same_kind_actor(self):
        c=self.fixture();self.begin_search(c);c.write(FP+0x830,V);c.run(0x80149F04,a0=O)
        c.write(TFP+8,self.own_id);c.write(TFP+0x24,0xA7);c.write(TFP+0x840,V);c.write(TFP+0x184,0x12345678)
        def capture_service(cpu):
            hook=cpu.traps.pop(0x8014A860)
            try:cpu.run(0x8014A860)
            finally:cpu.traps[0x8014A860]=hook
            cpu.write(O+0x84,TFP);cpu.write(TFP+4,O)
        c.traps[0x8014A860]=capture_service;region,offset=c.region(TFP,0x1000);expected=bytearray(region[offset:offset+0x1000]);struct.pack_into('>I',expected,4,O)
        c.r[5]=O;c.run(self.label('capture_'),a0=V)
        self.assertEqual(bytes(region[offset:offset+0x1000]),bytes(expected));self.assertEqual(c.damage,[])

    def test_private_cache_port_residency_nested_busy_and_service_abort_controls(self):
        for port in range(4):
            c=self.fixture(port=port);self.capture_victim(c);cache=self.label('anchor_cache')+port*0x180
            self.assertIn(cache,c.matrix_nodes);self.assertEqual(c.read(cache+0x170),0)
            for other in range(4):self.assertEqual(c.read(self.label('anchor_cache')+other*0x180+0x170),0)
        c=self.fixture();self.capture_victim(c);cache=self.label('anchor_cache');c.write(cache+0x170,1);c.write(cache+0x174,0x12345678)
        before=(c.read(FP+0x95C),c.float_at(VTOP+0x1C));c.run(self.label('victim_physics_'),a0=V)
        self.assertEqual((c.read(FP+0x95C),c.float_at(VTOP+0x1C)),before);self.assertEqual(c.read(cache+0x174),0x12345678)

    def test_shared_native_throw_matrix_euler_and_attachment_text_is_unpatched(self):
        stock=AnchorRom(ROOT/'smashremix/roms/original.z64');expected=bytearray(stock.block(0x8014A0C0,0x128))
        # Existing repository DK-clone extension is pinned separately; this
        # pass neither installs nor changes that global native compatibility.
        struct.pack_into('>II',expected,0xCC,0x08000000|((self.labels['DKShared.cargo_hold_fix_2']>>2)&0x3FFFFFF),0)
        self.assertEqual(self.rom.block(0x8014A0C0,0x128),bytes(expected))
        for address,length in ((0x8014A5F0,0xC4),(0x800EDA0C,0x17C),(0x800C9A38,0x4F8)):
            self.assertEqual(self.rom.block(address,length),stock.block(address,length))


if __name__=='__main__':unittest.main()
