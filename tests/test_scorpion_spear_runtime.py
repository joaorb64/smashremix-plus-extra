"""Execute captured compiled spear callbacks with explicit native boundaries.

This fail-closed MIPS test is offline evidence, not an emulator/gameplay test.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from blitz_mips import CompiledRom,Mips,symbols,float_word,word_float

CONFIG=None
O,FP,V,VFP,W,WP,D,R,OT,VT,H=(0x81000000,0x81001000,0x81003000,0x81004000,
    0x81006000,0x81006400,0x81006800,0x81006900,0x81007000,0x81007100,0x81007200)


class SpearMips(Mips):
    def ordinary(self,pc):
        ins=self.read(pc,instruction=True)
        if ins>>26==17 and (ins>>21)&31==16 and ins&63==5:
            # Exactly COP1 ABS.S; inherited runner otherwise fails closed.
            self.pc=pc;self.f[(ins>>6)&31]=self.f[(ins>>11)&31]&0x7FFFFFFF
        else:super().ordinary(pc)


@unittest.skipUnless(CONFIG,'Requires fresh captured ROM/symbols')
class ScorpionSpearCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture=json.loads((CONFIG.rom.parent/'build.json').read_text())
        for path,key in ((CONFIG.rom,'rom_sha256'),(CONFIG.symbols,'symbols_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=capture[key]:raise AssertionError('Captured build identity differs')
        cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols)
        cls.own_id=cls.rom.fighter_id(cls.labels['Character.SCORPION_character_struct'])

    def label(self,name):
        matches=[value for key,value in self.labels.items() if key.endswith('ScorpionSpear.'+name)]
        self.assertEqual(len(matches),1,name)
        return matches[0]

    def fixture(self,port=0,x=1400):
        cpu=SpearMips(self.rom);cpu.map(O,bytes(0x10000));cpu.map(0x800466FC,struct.pack('>I',O))
        cpu.map(self.label('active_by_port'),bytes(32));cpu.write(self.label('active_by_port')+port*4,W)
        cpu.write(self.label('active_by_port')+16+port*4,O)
        cpu.write(O+4,V);cpu.write(O+0x84,FP);cpu.write(O+0x74,OT)
        cpu.write(FP+4,O);cpu.write(FP+8,self.own_id);cpu.write(FP+0xD,port,1)
        cpu.write(FP+0x24,0xE4);cpu.write(FP+0x44,1);cpu.float_at(O+0x78,12)
        cpu.write(FP+0xA0C,self.label('cleanup_')) # an actual initialized live cast owns this callback
        profile=json.loads((ROOT/'extra_characters/Scorpion/profile.json').read_text())
        hand=next(j['engine_id'] for j in profile['joints'] if j['name']=='hand.R')
        cpu.write(FP+0x8E8+4*hand,H)
        cpu.write(V+0x84,VFP);cpu.write(V+0x74,VT);cpu.write(VFP+0xD,(port+1)%4,1)
        cpu.write(VFP+0x24,0x28);cpu.write(VFP+0xB18,32)
        cpu.write(VFP+0x80C,port);cpu.write(VFP+0x820,2);cpu.write(VFP+0x824,1)
        cpu.write(VFP+0x810,1,2);cpu.write(VFP+0x82A,9,2)
        cpu.float_at(VT+0x1C,x)
        cpu.write(W+0x84,WP);cpu.write(W+0x74,D);cpu.write(D+0x10,R);cpu.float_at(D+0x40,1)
        cpu.float_at(D+0x1C,x);cpu.float_at(D+0x20,1400)
        cpu.write(WP+0x29C,O);cpu.write(WP+0x2B0,FP);cpu.write(WP+0x18,1)
        cpu.write(WP+0x14,0x7F112233) #nonzero player_num bytes must not masquerade as port
        cpu.write(WP+0x11,port,1);cpu.write(WP+0xC,1);cpu.write(WP+0x14E,9,2)
        cpu.write(WP+0x268,60);cpu.write(WP+0x2AC,16);cpu.write(WP+0x100,1)
        cpu.write(WP+0x214,V);cpu.write(WP+0x218,0x80000000)
        calls=[]
        def hand_position(state):
            p=state.r[5];state.float_at(p,cpu.float_at(OT+0x1C));state.float_at(p+4,1400);state.float_at(p+8,0)
        cpu.traps[0x800EDF24]=hand_position
        cpu.traps[0x8001863C]=lambda state:state.f.__setitem__(0,float_word(math.atan2(word_float(state.f[12]),word_float(state.f[14]))))
        def status(state):
            obj,action,frame=state.r[4:7];fp=state.read(obj+0x84)
            calls.append(('status',action,word_float(frame)))
            state.write(fp+0x24,action);state.write(obj+0x78,frame)
            # Declared engine boundary clears per-action event variables.
            state.write(fp+0x17C,0);state.write(fp+0x180,0);state.write(fp+0x184,0)
        cpu.traps[0x800E6F24]=status
        cpu.traps[0x800DEE54]=lambda state:calls.append(('wait/fall',))
        cpu.traps[0x800269C0]=lambda state:calls.append(('voice',state.r[4]))
        cpu.traps[0x80167A58]=lambda state:None
        def spawn(state):calls.append(('spawn',));state.r[2]=W
        cpu.traps[0x801655C8]=spawn
        return cpu,calls

    def contact(self,cpu):
        cpu.run(self.label('contact_'),a0=W)
        self.assertEqual(cpu.read(WP+0x2A0),1)

    def test_hurt_contact_pulls_toward_owner_for_every_port(self):
        for port in range(4):
            for x,sign in ((1400,-1),(-1400,1)):
                with self.subTest(port=port,x=x):
                    cpu,_=self.fixture(port,x);self.contact(cpu)
                    cpu.run(self.label('update_'),a0=W)
                    self.assertEqual(cpu.r[2],0)
                    self.assertEqual(cpu.float_at(VFP+0x54),95*sign)
                    self.assertEqual(cpu.float_at(VFP+0x6C),95*sign)
                    self.assertEqual(cpu.read(WP+0x100),0)
                    self.assertEqual(cpu.read(WP+0x2B8),(1<<16)|9)
                    self.assertEqual(cpu.read(VFP+0x24),0x28)
                    self.assertGreater(cpu.float_at(R+0x40),0)

    def test_mismatched_attribution_and_new_hit_never_write_victim_velocities(self):
        mutations=[(0x80C,3,4),(0x820,1,4),(0x824,8,4),(0x82A,10,2)]
        for offset,value,size in mutations:
            with self.subTest(offset=hex(offset)):
                cpu,_=self.fixture(1);self.contact(cpu);cpu.write(VFP+offset,value,size)
                before=len(cpu.writes);cpu.run(self.label('update_'),a0=W)
                self.assertEqual(cpu.read(WP+0x2A0),2)
                self.assertFalse(any(a in (VFP+0x54,VFP+0x58,VFP+0x6C) for a,size in cpu.writes[before:]))
        cpu,_=self.fixture();self.contact(cpu);cpu.run(self.label('update_'),a0=W)
        cpu.write(VFP+0x810,2,2);cpu.float_at(VFP+0x54,777)
        cpu.run(self.label('update_'),a0=W)
        self.assertEqual(cpu.float_at(VFP+0x54),777)
        self.assertEqual(cpu.read(WP+0x2A0),2)

    def test_capture_ended_hitstun_removed_or_replaced_target_cancels_without_writes(self):
        for mode in ('capture','hitstun','removed','replaced'):
            with self.subTest(mode=mode):
                cpu,_=self.fixture();self.contact(cpu);cpu.run(self.label('update_'),a0=W)
                if mode=='capture':cpu.write(VFP+0x24,0xAB)
                elif mode=='hitstun':cpu.write(VFP+0xB18,0)
                elif mode=='removed':cpu.write(O+4,0)
                else:cpu.write(V+0x84,VFP+0xC00)
                before=len(cpu.writes);cpu.run(self.label('update_'),a0=W)
                self.assertEqual(cpu.read(WP+0x2A0),2)
                self.assertFalse(any(a in (VFP+0x54,VFP+0x58,VFP+0x6C) for a,size in cpu.writes[before:]))

    def test_owner_interruption_and_target_close_release_owned_drag(self):
        for mode in ('interrupt','ko','swap','close','timeout'):
            with self.subTest(mode=mode):
                cpu,_=self.fixture();self.contact(cpu);cpu.run(self.label('update_'),a0=W)
                if mode=='interrupt':cpu.run(self.label('cleanup_'),a0=O)
                elif mode=='ko':cpu.write(FP+0x24,0)
                elif mode=='swap':cpu.write(FP+8,1)
                elif mode=='close':cpu.float_at(VT+0x1C,100)
                else:cpu.write(WP+0x2AC,1)
                cpu.run(self.label('update_'),a0=W)
                self.assertEqual(cpu.float_at(VFP+0x54),0)
                self.assertEqual(cpu.float_at(VFP+0x6C),0)
                self.assertEqual(cpu.r[2],1 if mode in ('interrupt','ko','swap') else 0)

    def test_shield_terrain_clang_reflect_absorb_are_bounded_nonpull_paths(self):
        for callback in ('return_','destroy_'):
            cpu,_=self.fixture();cpu.run(self.label(callback),a0=W)
            self.assertEqual(cpu.float_at(VFP+0x54),0)
            self.assertEqual(cpu.r[2],int(callback=='destroy_'))
        cpu,_=self.fixture();cpu.write(WP+0x82,0x20,2)
        cpu.run(self.label('map_'),a0=W);self.assertEqual(cpu.read(WP+0x2A0),2)
        cpu.write(WP+0x2AC,1);cpu.run(self.label('update_'),a0=W)
        self.assertEqual(cpu.r[2],1)

    def test_release_is_once_and_retract_seek_retains_live_handle(self):
        cpu,calls=self.fixture(2);cpu.write(self.label('active_by_port')+8,0)
        cpu.run(self.label('main_'),a0=O);cpu.run(self.label('main_'),a0=O)
        self.assertEqual(sum(c[0]=='spawn' for c in calls),1)
        self.assertEqual(sum(c[0]=='voice' for c in calls),1)
        cpu.write(FP+0x180,1);cpu.run(self.label('main_'),a0=O)
        self.assertIn(('status',0xE4,28),calls)
        self.assertEqual(cpu.read(self.label('active_by_port')+8),W)
        self.assertEqual(cpu.read(FP+0x17C),1)
        self.assertEqual(cpu.read(FP+0x184),0)
        cpu.run(self.label('cleanup_'),a0=O)
        self.assertEqual(cpu.read(self.label('active_by_port')+8),0)

    def test_pool_exhaustion_consumes_event_without_sound_or_stale_handle(self):
        cpu,calls=self.fixture();cpu.write(self.label('active_by_port'),0)
        cpu.traps[0x801655C8]=lambda state:state.r.__setitem__(2,0)
        cpu.run(self.label('main_'),a0=O);cpu.run(self.label('main_'),a0=O)
        self.assertEqual(cpu.read(FP+0x17C),1)
        self.assertFalse(any(c[0]=='voice' for c in calls))
        self.assertEqual(cpu.read(self.label('active_by_port')),0)

    def test_cleanup_exemption_is_consumed_once_and_cannot_leak_into_interrupt(self):
        cpu,_=self.fixture(3)
        cpu.write(FP+0x184,1)
        cpu.run(self.label('cleanup_'),a0=O)
        self.assertEqual(cpu.read(self.label('active_by_port')+12),W)
        self.assertEqual(cpu.read(FP+0x184),0)
        cpu.run(self.label('cleanup_'),a0=O)
        self.assertEqual(cpu.read(self.label('active_by_port')+12),0)

    def test_spawn_initialization_keeps_native_captain_initializer(self):
        cpu,calls=self.fixture(2);cpu.r[3]=FP
        cpu.traps[0x800D7E00]=lambda state:calls.append(('native_captain_initial',state.r[3]))
        cpu.run(self.label('initial_script_'),a0=O)
        self.assertIn(('native_captain_initial',FP),calls)
        self.assertEqual(cpu.read(self.label('active_by_port')+8),0)

    def test_late_old_owner_cleanup_cannot_clear_new_tag_owner_handle(self):
        cpu,_=self.fixture(1)
        cpu.write(self.label('active_by_port')+16+4,V)
        cpu.run(self.label('cleanup_'),a0=O)
        self.assertEqual(cpu.read(self.label('active_by_port')+4),W)

    def test_native_hitlag_preserves_pull_budget_and_does_not_write_velocity_early(self):
        cpu,_=self.fixture();self.contact(cpu);cpu.write(VFP+0x40,4)
        cpu.run(self.label('update_'),a0=W)
        self.assertEqual(cpu.read(WP+0x2AC),18)
        self.assertEqual(cpu.float_at(VFP+0x54),0)
        cpu.write(VFP+0x40,0);cpu.run(self.label('update_'),a0=W)
        self.assertEqual(cpu.read(WP+0x2AC),17)
        self.assertEqual(cpu.float_at(VFP+0x54),-95)

    def test_compiled_projectile_uses_valid_resident_tree_and_authored_world_axes(self):
        def data(name):
            hits=[v for k,v in self.labels.items() if k.endswith('ScorpionProjectileData.'+name)]
            self.assertEqual(len(hits),1,name);return hits[0]
        desc=self.label('projectile');attrs=data('attributes');nodes=data('nodes')
        self.assertEqual(self.rom.word(desc),0x01000000)
        self.assertEqual(self.rom.word(desc+8),data('file_ptr'))
        self.assertEqual(self.rom.word(data('file_ptr')),attrs)
        self.assertEqual(self.rom.word(attrs),nodes)
        self.assertEqual([self.rom.word(nodes+i*44) for i in range(3)],[0,1,18])
        self.assertEqual(self.rom.word(nodes+4),data('head_display'))
        self.assertEqual(self.rom.word(nodes+48),data('rope_display'))
        self.assertEqual(self.rom.word(attrs+0x24)>>16,240)
        points=[struct.unpack('>hhh',self.rom.block(data('head_vertices')+16*i,6)) for i in range(6)]
        self.assertEqual((min(p[0] for p in points),max(p[0] for p in points)),(-70,140))
        rope=[struct.unpack('>hhh',self.rom.block(data('rope_vertices')+16*i,6)) for i in range(4)]
        self.assertEqual((min(p[0] for p in rope),max(p[0] for p in rope)),(-100,0))

    def test_vertical_only_and_close_x_far_y_contacts_do_not_overshoot_sideways(self):
        for x,expected in ((0,0),(20,-20),(-20,20)):
            with self.subTest(x=x):
                cpu,_=self.fixture(x=x);cpu.float_at(VT+0x20,600)
                self.contact(cpu);cpu.run(self.label('update_'),a0=W)
                self.assertEqual(cpu.read(WP+0x2A0),1)
                self.assertEqual(cpu.float_at(VFP+0x54),expected)
                self.assertEqual(cpu.float_at(VFP+0x6C),expected)
                self.assertEqual(cpu.float_at(VFP+0x58),-40)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);p.add_argument('--symbols',type=Path,required=True)
    CONFIG=p.parse_args();ScorpionSpearCompiledTests.__unittest_skip__=False
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result
    print(json.dumps(dict(tests_run=result.testsRun,skipped=len(result.skipped),failures=len(result.failures),errors=len(result.errors),successful=result.wasSuccessful())))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
