"""Captured native physical leap; explicit resource-loader/terrain/AV boundaries."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tests.blitz_mips import CompiledRom,Mips,symbols,word_float,STACK

CONFIG=None
O,FP,HAND,TOP,ATTR,BATTLE=(0x81000000,0x81001000,0x81006000,0x8100B000,0x8100C000,0x8100D000)


class RecoveryMips(Mips):
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==17 and (word>>21)&31==16 and word&63==36:
            self.pc=pc;self.f[(word>>6)&31]=round(word_float(self.f[(word>>11)&31]))&0xffffffff
        else:super().ordinary(pc)


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class MundoRecoveryCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package=CONFIG.rom.parent/'source-inputs';build=json.loads((CONFIG.rom.parent/'build.json').read_text(encoding='utf-8-sig'))
        if not cls.package.is_dir():raise AssertionError('Recovery capture must freeze its own source inputs')
        for path,key in [(CONFIG.rom,'rom_sha256'),(CONFIG.symbols,'symbols_sha256'),(cls.package/'source-manifest.json','source_manifest_sha256')]:
            if hashlib.sha256(path.read_bytes()).hexdigest()!=build[key]:raise AssertionError('Captured recovery identity differs: '+key)
        cls.manifest=json.loads((cls.package/'source-manifest.json').read_text());cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols)
        if not cls.manifest.get('own_recovery'):raise AssertionError('Capture predates physical recovery')
        cls.own_id=cls.rom.fighter_id(cls.labels['Character.DRMUNDO_character_struct'])

    def label(self,name):return self.labels['DrMundoRecovery.'+name]
    def old(self,name):return self.labels['DrMundoSpecials.'+name]
    def record(self,action):return 0x80128DD8+action*20 if action<0xDC else self.labels['Character.DRMUNDO_action_array']+(action-0xDC)*20
    def script(self,action):return self.rom.word(self.labels['Character.DRMUNDO_param_array']+(self.rom.word(self.record(action))>>22)*12+4)

    def fixture(self):
        c=RecoveryMips(self.rom);c.map(O,bytes(0x10000));c.statuses=[];c.heals=[]
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0x44,1);c.write(FP+0x24,0xE)
        c.write(FP+0x8E8,TOP);c.write(FP+0x9C8,ATTR);c.float_at(TOP+0x78,1.);c.float_at(FP+0xFC,1.)
        profile=json.loads((self.package/'profile.json').read_text());start=profile['engine']['attribute_offset']
        c.map(ATTR,(self.package/'main.bin').read_bytes()[start:start+profile['engine']['attribute_size']])
        for joint in range(4,30):c.write(FP+0x8E8+joint*4,HAND)
        c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(self.labels['Size.multiplier_table'],struct.pack('>4f',1,1,1,1))
        for name,length in [('Command.hitbox_direction_.apply_direction_.p1_hitbox_dir',64),('Command.set_hitbox_fgm_.apply_fgm_.p1_hitbox_fgm',32),('Command.set_hitbox_hitlag_mul.p1_hitbox',32),('Command.set_hitbox_di_mul.p1_hitbox',32)]:
            pointer=self.labels[name];c.map(pointer,self.rom.block(pointer,length))
        toggle=self.labels['Toggles.entry_charged_smashes'];c.map(toggle,self.rom.block(toggle,8));c.write(toggle+4,0)
        def status(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);action=cpu.r[5];frame=cpu.r[6];old=cpu.read(fp+0xA0C)
            cpu.write(fp+0x24,action);cpu.write(actor+0x78,frame) # real NEWstatus-before-oldcleanup order
            if old:cpu.run(old,a0=actor)
            cpu.run(0x800E8518,a0=actor);cpu.write(fp+0xA0C,0)
            if action in (0xE4,0xE5,0xE6,0xE7,0xEB,0xEE,0x3A,0x3B):
                cpu.write(fp+0x86C,self.script(action));cpu.float_at(fp+0x868,1.);cpu.run(0x800E02A8,a0=actor)
            c.statuses.append(action)
        def finish(cpu):
            cpu.r[5]=0x1D if cpu.read(cpu.read(cpu.r[4]+0x84)+0x14C)else 0xE;cpu.r[6]=0;status(cpu)
        c.traps[0x800E6F24]=status;c.traps[0x800DEE54]=finish
        c.traps[0x800E9814]=lambda cpu:None;c.traps[0x80165024]=lambda cpu:None # helpless color/public AV only
        def heal(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5]),(FP,0xffffffff));c.heals.append(cpu.read(FP+0x2C));cpu.write(FP+0x2C,max(0,cpu.read(FP+0x2C)-1))
        c.traps[self.labels['Character.add_percent_']]=heal
        return c

    def tick(self,c,tick,parse=False):
        c.float_at(O+0x78,tick)
        if parse:c.run(0x800E02A8,a0=O)
        c.run(self.label('main_'),a0=O)
    def status(self,c,action):c.r[5]=action;c.r[6]=0;c.run(0x800E6F24,a0=O)

    def test_initial_zero_terminal_zero_negative_and_late_callback_are_finite(self):
        for initializer,ga in [('ground_',0),('air_',1)]:
            for terminal in (0,-1):
                c=self.fixture();c.write(FP+0x14C,ga);c.run(self.label(initializer),a0=O);self.tick(c,0);self.assertEqual(len(c.statuses),1)
                self.tick(c,1);self.tick(c,terminal);self.assertEqual(c.read(FP+0x24),0x3A);before=list(c.statuses)
                self.tick(c,40);self.assertEqual(c.statuses,before);self.assertEqual(c.read(FP+0x188),0)

    def test_actual_setair_both_facings_launch_once_and_jump_byte_neighbors(self):
        for facing in (-1,1):
            for maximum in (2,5):
                for ga in (0,1):
                    c=self.fixture();c.write(FP+0x44,facing&0xffffffff);c.write(FP+0x14C,ga);c.write(ATTR+0x64,maximum)
                    for offset,value in ((0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+offset,value,1)
                    c.run(self.label('air_'if ga else'ground_'),a0=O);self.assertEqual(c.read(FP+0x148,1),maximum)
                    self.tick(c,6);self.assertEqual(c.float_at(FP+0x4C),0.);self.tick(c,7)
                    self.assertEqual((c.float_at(FP+0x48),c.float_at(FP+0x4C)),(11*facing,58.));self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(1,maximum))
                    c.float_at(FP+0x4C,17.);self.tick(c,7);self.tick(c,8);self.assertEqual(c.float_at(FP+0x4C),17.)
                    self.assertEqual([c.read(FP+o,1)for o in (0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3])

    def test_actual_floor_loss_preserves_source_clock_and_commits_after_setair(self):
        c=self.fixture();c.write(ATTR+0x64,5);c.run(self.label('ground_'),a0=O);self.tick(c,3)
        c.traps[0x800DA034]=lambda cpu:cpu.r.__setitem__(2,0);c.run(self.label('map_'),a0=O)
        self.assertEqual((c.read(FP+0x24),c.float_at(O+0x78),c.read(FP+0x14C),c.read(FP+0x148,1)),(0xEB,3.,1,5));self.assertEqual(len(c.statuses),1)
        self.tick(c,7);self.assertEqual(c.float_at(FP+0x4C),58.);self.assertEqual(c.read(FP+0x148,1),5)

    def test_actual_helpless_and_landing_initializer_reset_real_jump_byte_and_interrupt(self):
        c=self.fixture();c.run(self.label('ground_'),a0=O);self.tick(c,99)
        self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C),c.read(FP+0x148,1)),(0x3A,1,c.read(ATTR+0x64)));self.assertEqual(c.float_at(FP+0x4C),0.)
        c=self.fixture();c.write(FP+0x14C,1);c.run(self.label('air_'),a0=O);c.write(FP+0xB18,123);c.write(FP+0x148,5,1);c.write(FP+0x149,0xA5,1)
        c.run(self.label('land_'),a0=O)
        self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C),c.read(FP+0x148,1),c.read(FP+0xB18)),(0x3B,0,0,0));self.assertEqual(c.read(FP+0x149,1),0xA5)

    def test_real_native_parser_two_boxes_one_group_size_once_and_stale(self):
        for optional in (.7,1.,1.3):
            c=self.fixture();c.float_at(self.labels['Size.multiplier_table'],optional);c.write(FP+0x2C,50);c.run(self.label('ground_'),a0=O)
            for tick in range(1,19):
                c.run(0x800E02A8,a0=O);active=8<=tick<18
                for index,name,damage in [(0,'cleaver',11),(1,'body',7)]:
                    coll=FP+0x294+index*0xC4;self.assertEqual(bool(c.read(coll)),active,(optional,tick,index))
                    if active:
                        base=damage if optional==1 else round(damage*word_float(0x3F330000 if optional<1 else 0x3FA60000));box=self.manifest['recovery_geometry'][name]
                        self.assertEqual((c.read(coll+4),c.read(coll+8),c.read(coll+12),c.read(coll+16)),(0,box['engine_joint'],base,0))
                        self.assertEqual(c.float_at(coll+0x24),math.trunc(2*box['radius']*optional)/2)
            self.assertEqual(c.read(FP+0x2C),50);self.assertEqual(c.heals,[]);self.assertNotIn(0x800EA54C,c.traps)
        c=self.fixture();c.write(BATTLE+0x90,1,2);c.write(BATTLE+0x92,8,2);c.r[4:8]=[0,11,1,9];c.run(0x800EA54C);self.assertEqual(c.r[2],9)

    def test_actual_native_cliff_wrapper_selects_landing_or_ledge_without_ecb_edits(self):
        for cliff in (False,True):
            c=self.fixture();c.write(FP+0x14C,1);c.run(self.label('air_'),a0=O);c.write(FP+0xD2,0x1000 if cliff else 0,2);queries=[]
            def terrain(cpu):queries.append(tuple(cpu.r[4:8]));cpu.r[2]=1
            def ledge(cpu):cpu.r[5]=0x54;cpu.r[6]=0;cpu.run(0x800E6F24,a0=O)
            c.traps[0x800DA034]=terrain;c.traps[0x80144C24]=ledge
            data,off=c.region(FP+0x78,0xAC);before=bytes(data[off:off+0xAC]);c.run(self.label('map_'),a0=O)
            self.assertEqual(queries,[(FP+0x78,0x800DE45C,O,1)]);self.assertEqual(c.read(FP+0x24),0x54 if cliff else 0x3B);self.assertEqual(c.read(FP+0x188),0)
            data,off=c.region(FP+0x78,0xAC);self.assertEqual(bytes(data[off:off+0xAC]),before)

    def test_real_legacy_cleanup_before_and_after_entry_cannot_repeat_launch(self):
        c=self.fixture();c.run(self.old('throw_ground_'),a0=O);c.write(FP+0x17C,1);c.write(FP+0x184,1)
        c.run(self.label('ground_'),a0=O);self.assertEqual([c.read(FP+o)for o in (0x17C,0x180,0x184)],[0,0,0])
        self.tick(c,7);c.float_at(FP+0x4C,19.);c.run(self.old('cleanup_'),a0=O);self.tick(c,8)
        self.assertEqual(c.float_at(FP+0x4C),19.);self.assertEqual(c.read(FP+0x188)&3,3);self.assertEqual(c.heals,[])

    def test_recovery_cleanup_leaves_real_regeneration_flags_and_healing_intact(self):
        c=self.fixture();c.write(FP+0x2C,50);c.write(FP+0x14C,1);c.run(self.label('air_'),a0=O);self.tick(c,7)
        c.run(self.old('dosage_air_'),a0=O);self.assertEqual((c.read(FP+0x188),c.read(FP+0x180)),(0,30))
        c.run(self.label('cleanup_'),a0=O);c.float_at(O+0x78,30);c.run(self.old('dosage_main_'),a0=O)
        self.assertEqual((c.read(FP+0x2C),c.heals),(49,[50]));self.assertEqual(c.read(FP+0x180),60)

    def test_foreign_interrupted_stale_and_same_kind_new_recovery_fail_closed(self):
        c=self.fixture();c.run(self.label('ground_'),a0=O);self.status(c,0x34);c.write(FP+0x188,0x12345678);c.float_at(FP+0x4C,23.)
        for name in ('main_','cleanup_','physics_','map_','depart_','land_'):c.float_at(O+0x78,99);c.run(self.label(name),a0=O)
        self.assertEqual((c.read(FP+0x24),c.read(FP+0x188),c.float_at(FP+0x4C)),(0x34,0x12345678,23.))
        for name in ('ground_','air_','main_','cleanup_'):
            c=self.fixture();c.write(FP+8,0);c.write(FP+0x188,0x12345678);c.run(self.label(name),a0=O);self.assertEqual(c.read(FP+0x188),0x12345678);self.assertEqual(c.statuses,[])
        c=self.fixture();c.run(self.label('ground_'),a0=O);c.run(self.label('air_'),a0=O);c.run(self.label('cleanup_'),a0=O);self.tick(c,0);self.tick(c,7);self.assertEqual(c.float_at(FP+0x4C),58.)

    def test_original_fp_ownership_survives_native_service_replacement_and_routes_are_exact(self):
        for callback,native in [('launch_',0x800DEEC8),('depart_',0x800DEEC8),('land_',0x800DEE98)]:
            c=self.fixture();c.write(FP+0x14C,1 if callback=='land_'else 0);c.run(self.label('air_'if callback=='land_'else'ground_'),a0=O);saved=[]
            def service(cpu):
                del cpu.traps[native];cpu.run(native,a0=FP);data,off=cpu.region(FP,0x1000);snapshot=bytearray(data[off:off+0x1000]);snapshot[0x148]=0x77
                cpu.map(O+0x2000,snapshot);cpu.write(O+0x84,O+0x2000);saved.append(bytes(snapshot))
            c.traps[native]=service;c.run(self.label(callback),a0=O);data,off=c.region(O+0x2000,0x1000);self.assertEqual(bytes(data[off:off+0x1000]),saved[0]);self.assertEqual(c.r[29],STACK)
        for action,slot in ((0xEB,'USP_GROUND'),(0xEE,'USP_AIR'),(0x3A,'FALL_SPECIAL'),(0x3B,'LANDING_SPECIAL')):
            self.assertEqual(self.script(action),self.labels['DrMundoRecoveryData.'+slot.lower()])
            if action>=0xDC:self.assertEqual([self.rom.word(self.record(action)+i*4)for i in range(1,5)],[self.label('main_'),0,self.label('physics_'),self.label('map_')])
        for name,routine in [('ground_usp','ground_'),('air_usp','air_')]:self.assertEqual(self.rom.word(self.labels['Character.'+name+'.table']+self.own_id*4),self.label(routine))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);p.add_argument('--symbols',type=Path,required=True);args,rest=p.parse_known_args();CONFIG=args
    MundoRecoveryCompiledTests.__unittest_skip__=False;unittest.main(argv=[sys.argv[0],*rest])
