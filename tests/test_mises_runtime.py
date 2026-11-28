"""Captured compiled Mises move callbacks; graphics/stage/loading are boundaries.

Native kinetics, event parsing and joint-point transform execute from the ROM.
No emulator/gameplay/rendering result is implied. Run --capture FOLDER after build.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from blitz_mips import CompiledRom,Mips,symbols,float_word,word_float
from SSB import N64,SSBtbl
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.mises.audit_packed_motion import worlds,matrix,transform
from scripts.mises.signature_data import SLOTS
from scripts.mises.verify_package import verify

CONFIG=None
GOBJ,PLAYER,TOP,BOOK,PARTS,ATTR=0x81000000,0x81001000,0x81003400,0x81004000,0x81005000,0x81007000
ATTACKS,STRIDE,SCRIPT=0x294,0xC4,0x868
RADIUS=0x24 # native parser 0x800DF3C0: swc1 f4,0x24(t0), t0=FTAttackColl


class MisesMips(Mips):
    """Execute Size's cvt.w.s with the native default nearest-even FCSR."""
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==17 and (word>>21)&31==16 and word&63==36:
            self.pc=pc
            self.f[(word>>6)&31]=round(word_float(self.f[(word>>11)&31]))&0xffffffff
        else:
            super().ordinary(pc)


@unittest.skipUnless(CONFIG,'Requires fresh matching captured ROM/source/symbols')
class MisesRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts.mises.normal41_public_adapters import install_runtime_context
        if install_runtime_context(cls,CONFIG.capture):return
        cls.capture=CONFIG.capture.resolve();build=json.loads((cls.capture/'build.json').read_text(encoding='utf-8-sig'))
        cls.package=cls.capture/'inputs';cls.report=verify(cls.package);cls.profile=json.loads((cls.package/'profile.json').read_text());cls.contract=json.loads((cls.package/'signature-contract.json').read_text())
        cls.rom=CompiledRom(cls.capture/'ssb64asm_extra.z64');cls.labels=symbols(Path(build['symbols']))
        for path,field in ((cls.capture/'ssb64asm_extra.z64','rom_sha256'),(Path(build['symbols']),'symbols_sha256'),(cls.capture/'File.asm','file_definitions_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=build[field].lower():raise AssertionError('Captured identity mismatch '+field)
        raw=json.loads((cls.capture/'source-inputs.json').read_text(encoding='utf-8-sig'))
        if any(hashlib.sha256((cls.package/n).read_bytes()).hexdigest()!=h for n,h in raw.items()):raise AssertionError('Raw captured input mismatch')
        cls.struct=cls.labels['Character.MISES_character_struct'];cls.own_id=cls.rom.fighter_id(cls.struct);cls.table=SSBtbl.fromROM(N64(cls.rom.data))
        cls.main=bytes(cls.table[cls.rom.word(cls.struct)].extract('data'));cls.attrs=cls.rom.word(cls.struct+0x60)
        cls.size=struct.unpack_from('>f',cls.main,cls.attrs)[0];cls.data={n:int(v,0) for n,v in re.findall(r'constant\s+(\w+)\((-?(?:0x[0-9A-Fa-f]+|\d+))\)',(cls.package/'moves_data.asm').read_text())}
        cls.file_ids={n:int(v,16) for n,v in re.findall(r'constant\s+(MISES_ANIM_\w+)\((?:0x)?([0-9A-Fa-f]+)\)',(cls.capture/'File.asm').read_text())}

    def label(self,name):return self.labels['MisesSpecial.'+name]

    def fixture(self,action=0xE4,facing=1,air=False):
        cpu=MisesMips(self.rom);cpu.map(GOBJ,bytes(0x10000));cpu.write(GOBJ+0x84,PLAYER);cpu.write(GOBJ+0x74,TOP);cpu.write(PLAYER+4,GOBJ);cpu.write(PLAYER+8,self.own_id)
        cpu.write(PLAYER+0x24,action);cpu.write(PLAYER+0x44,facing);cpu.write(PLAYER+0x14C,int(air));cpu.write(PLAYER+0x9C8,ATTR)
        cpu.map(ATTR,self.main[self.attrs:self.attrs+0x348]);cpu.float_at(GOBJ+0x78,0);cpu.float_at(TOP+0x78,1)
        for i in range(30):cpu.write(PLAYER+0x8E8+i*4,0x81008000+i*0x100)
        cpu.write(PLAYER+0x8E8,TOP);cpu.write(PLAYER+0x8E8+10*4,BOOK);return cpu

    def status_boundaries(self,cpu):
        changes=[]
        def status(c):
            changes.append(('status',c.r[5],word_float(c.r[6]),word_float(c.r[7]),c.read(c.r[29]+0x10)))
            c.write(c.read(c.r[4]+0x84)+0x24,c.r[5]);c.float_at(c.r[4]+0x78,word_float(c.r[6]))
        def fall(c):
            changes.append(('helpless',word_float(c.r[5]),c.r[6],c.r[7],c.read(c.r[29]+0x10),word_float(c.read(c.r[29]+0x14)),c.read(c.r[29]+0x18)))
            c.write(PLAYER+0x24,0x3A);c.write(PLAYER+0x14C,1);c.write(PLAYER+0x148,1,1)
        cpu.traps[0x800E6F24]=status;cpu.traps[0x801438F0]=fall;cpu.traps[0x800DEE54]=lambda c:changes.append(('wait/fall',))
        # Deliberately do NOT trap actual mpCommonSetFighterAir/Ground.
        return changes

    def test_owned_inputs_and_no_native_catch_callbacks(self):
        for side in ('ground','air'):
            for family in ('nsp','usp'):
                table=self.labels[f'Character.{side}_{family}.table'];self.assertEqual(self.rom.word(table+self.own_id*4),self.label(f'initial_{family}_{side}_'))
        for action,main,collision in ((0xE4,'nsp_main_','nsp_collision_'),(0xE5,'nsp_main_','nsp_collision_'),(0xEB,'usp_main_','usp_collision_'),(0xEE,'usp_main_','usp_collision_')):
            words=struct.unpack('>5I',self.rom.block(self.labels['Character.MISES_action_array']+(action-0xDC)*20,20))
            self.assertEqual(words[1:],(self.label(main),0,self.label('physics_'),self.label(collision)))

    def test_all_seven_registered_animation_resources_are_exact(self):
        self.assertEqual(self.attrs,self.profile['engine']['attribute_offset']);self.assertAlmostEqual(self.size,self.contract['physical_book']['actual_default_size'])
        action_ids={'IDLE':0xA,'NSP_GROUND':0xE4,'NSP_AIR':0xE5,'USP_GROUND':0xEB,'USP_AIR':0xEE,'FALL_SPECIAL':0x3A,'LANDING_SPECIAL':0x3B}
        for slot in SLOTS:
            data=bytes(self.table[self.file_ids['MISES_ANIM_'+slot]].extract('data'));self.assertEqual(data,(self.package/'animations'/f'{slot}.bin').read_bytes())
            tracks=decode_tracks(data,26);self.assertEqual(set(tracks),set(range(26)));self.assertEqual(all(t.loop for t in tracks.values()),slot in ('IDLE','FALL_SPECIAL'))
            action=action_ids[slot]
            record=self.rom.block(self.labels['Character.MISES_action_array']+(action-0xDC)*20,20) if action>=0xDC else self.rom.data[0xA45D8+action*20:0xA45D8+(action+1)*20]
            index=struct.unpack_from('>H',record)[0]>>6;resource,moves,flags=struct.unpack('>III',self.rom.block(self.rom.word(self.struct+0x64)+index*12,12))
            self.assertEqual(resource,self.file_ids['MISES_ANIM_'+slot]);self.assertEqual(flags,1)
            if slot!='IDLE':
                target='NSP_moveset' if slot.startswith('NSP_') else 'USP_moveset' if slot.startswith('USP_') else 'empty_moveset'
                self.assertEqual(moves,self.labels['MisesMovesData.'+target])

    def test_initial_zero_is_valid_then_terminal_zero_finishes(self):
        for family,action in (('nsp',0xE4),('usp',0xEB)):
            cpu=self.fixture(action);changes=self.status_boundaries(cpu)
            cpu.run(self.label('initial_'+family+'_ground_'),a0=GOBJ);changes.clear()
            cpu.run(self.label(family+'_main_'),a0=GOBJ);self.assertEqual(changes,[]);self.assertEqual(cpu.read(PLAYER+0x184),0)
            cpu.float_at(GOBJ+0x78,1);cpu.run(self.label(family+'_main_'),a0=GOBJ);self.assertEqual(cpu.read(PLAYER+0x184),1);self.assertEqual(changes,[])
            cpu.float_at(GOBJ+0x78,0);cpu.run(self.label(family+'_main_'),a0=GOBJ)
            self.assertEqual(changes[0][0],'helpless' if family=='usp' else 'wait/fall')

    def test_actual_set_air_consumes_max_jumps_and_impulse_occurs_once(self):
        for facing in (-1,1):
            for air in (False,True):
                cpu=self.fixture(0xEE if air else 0xEB,facing,air);self.status_boundaries(cpu)
                cpu.run(self.label('initial_usp_air_' if air else 'initial_usp_ground_'),a0=GOBJ)
                cpu.write(PLAYER+0x148,0,1);cpu.float_at(GOBJ+0x78,10) # skipped the launch frame
                cpu.run(self.label('usp_main_'),a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER+0x14C),1);self.assertEqual(cpu.read(PLAYER+0x148,1),cpu.read(ATTR+0x64))
                self.assertEqual(cpu.float_at(PLAYER+0x48),8*facing);self.assertEqual(cpu.float_at(PLAYER+0x4C),70);self.assertEqual(cpu.read(PLAYER+0x17C),2)
                cpu.float_at(PLAYER+0x4C,63);cpu.run(self.label('usp_main_'),a0=GOBJ);cpu.run(self.label('launch_'),a0=GOBJ)
                self.assertEqual(cpu.float_at(PLAYER+0x4C),63)

    def test_walkoff_during_up_startup_reconsumes_jumps_after_real_set_air(self):
        for action in (0xEB,0xE4):
            cpu=self.fixture(action);self.status_boundaries(cpu);cpu.write(PLAYER+0x148,2,1)
            cpu.run(self.label('depart_'),a0=GOBJ);self.assertEqual(cpu.read(PLAYER+0x14C),1)
            self.assertEqual(cpu.read(PLAYER+0x148,1),cpu.read(ATTR+0x64) if action==0xEB else 1)

    def test_stale_or_foreign_callbacks_cannot_change_new_state(self):
        for foreign in (False,True):
            for name in ('nsp_main_','usp_main_','physics_','nsp_collision_','usp_collision_','launch_','depart_','nsp_land_','usp_land_'):
                cpu=self.fixture(0xEB if foreign else 0xA);events=self.status_boundaries(cpu)
                if foreign:cpu.write(PLAYER+8,self.own_id+1)
                cpu.float_at(GOBJ+0x78,12);cpu.write(PLAYER+0x17C,1);cpu.write(PLAYER+0x184,1);cpu.float_at(PLAYER+0x48,123);cpu.float_at(PLAYER+0x4C,321)
                before=(cpu.read(PLAYER+0x24),cpu.read(PLAYER+0x17C),cpu.read(PLAYER+0x184),cpu.read(PLAYER+0x148,1),cpu.float_at(PLAYER+0x48),cpu.float_at(PLAYER+0x4C))
                cpu.run(self.label(name),a0=GOBJ);self.assertEqual(events,[],(foreign,name));self.assertEqual(before,(cpu.read(PLAYER+0x24),cpu.read(PLAYER+0x17C),cpu.read(PLAYER+0x184),cpu.read(PLAYER+0x148,1),cpu.float_at(PLAYER+0x48),cpu.float_at(PLAYER+0x4C)),(foreign,name))

    def test_cleanup_is_owned_and_helpless_has_no_cancel(self):
        cpu=self.fixture(0xEE,air=True);events=self.status_boundaries(cpu);cpu.write(PLAYER+0x184,1);cpu.float_at(GOBJ+0x78,38);cpu.run(self.label('usp_main_'),a0=GOBJ)
        self.assertEqual(events[0],('helpless',word_float(float_word(.65)),0,1,1,1.,0));self.assertEqual(cpu.read(PLAYER+0x148,1),cpu.read(ATTR+0x64))
        for foreign in (False,True):
            cpu=self.fixture();cpu.write(PLAYER+0x17C,2);cpu.write(PLAYER+0x180,3);cpu.write(PLAYER+0x184,1)
            if foreign:cpu.write(PLAYER+8,self.own_id+1)
            cpu.run(self.label('cleanup_'),a0=GOBJ);self.assertEqual(tuple(cpu.read(PLAYER+v) for v in (0x17C,0x180,0x184)),(2,3,1) if foreign else (0,0,0))

    def test_collision_routes_and_up_landing_keep_native_lifecycle(self):
        for family,action in (('nsp',0xE4),('usp',0xEB)):
            for air in (False,True):
                cpu=self.fixture(action,air=air);routed=[]
                for address in (0x800DDDDC,0x800DE6E4,0x800DE80C):
                    cpu.traps[address]=lambda c,address=address:routed.append((address,c.r[5]))
                cpu.run(self.label(family+'_collision_'),a0=GOBJ)
                expected=(0x800DDDDC,self.label('depart_')) if not air else (0x800DE80C if family=='usp' else 0x800DE6E4,self.label(family+'_land_'))
                self.assertEqual(routed,[expected])
        cpu=self.fixture(0xEE,air=True);changes=self.status_boundaries(cpu);cpu.run(self.label('usp_land_'),a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER+0x14C),0);self.assertEqual(changes,[('status',0x3B,0.,1.,0)])

    def test_air_move_physics_runs_native_gravity_instead_of_freezing(self):
        cpu=self.fixture(0xE5,air=True);cpu.float_at(PLAYER+0x4C,20);cpu.run(self.label('physics_'),a0=GOBJ)
        self.assertLess(cpu.float_at(PLAYER+0x4C),20)

    def script_fixture(self,air=False,size=1.):
        cpu=self.fixture(0xE5 if air else 0xE4,air=air)
        for name,length in (('hitbox_direction_.apply_direction_.hitbox_dir_table',80),('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table',48),('set_hitbox_hitlag_mul.player_table',48),('set_hitbox_di_mul.player_table',48)):
            address=self.labels['Command.'+name];cpu.map(address,self.rom.block(address,length))
        cpu.map(self.labels['Size.multiplier_table'],struct.pack('>4f',size,1,1,1));cpu.traps[0x800269C0]=lambda c:None;cpu.traps[0x800EA54C]=lambda c:c.r.__setitem__(2,c.r[5])
        cpu.map(0x801311A0,bytes(0x20));toggle=self.labels.get('PokemonAnnouncer.toggle_announcer_')
        if toggle:cpu.traps[toggle]=lambda c:c.r.__setitem__(2,1)
        cpu.float_at(PLAYER+SCRIPT,1);cpu.write(PLAYER+SCRIPT+4,self.labels['MisesMovesData.NSP_moveset']);return cpu

    def apply_actual_constructor_scale(self,cpu,size):
        address=self.labels['Size.multiplier_table'];cpu.map(address,self.rom.block(address,0x60))
        for name in ('KirbyHats.magic_hat_on','KirbyHats.taunt_loses_power','KirbyHats.spawn_with_hat'):
            cpu.map(self.labels[name],bytes(16))
        cpu.r[3]=PLAYER;cpu.r[10]=0x8100F000;cpu.f[0]=float_word(self.size)
        cpu.run(self.labels['Size.initialize_base_multiplier_table_'])
        self.assertEqual(cpu.float_at(self.labels['Size.base_multiplier_table']),self.size)
        cpu.float_at(address,size);cpu.r[17]=PLAYER;cpu.r[25]=PLAYER+0x80
        cpu.run(self.labels['Size.adjust_top_joint_and_ecb_'])
        actual=tuple(cpu.float_at(TOP+0x40+i*4) for i in range(3))
        for value in actual:self.assertAlmostEqual(value,self.size*size,places=5)
        return actual

    def test_actual_constructor_and_topn_scale_hooks_apply_default_once(self):
        self.assertEqual(self.rom.word(0x800D7CB8),0xC4C00000) # actual constructor lwc1 f0,0(a2)
        target=(self.rom.word(0x800D7CB4)&0x3FFFFFF)<<2|0x80000000
        self.assertEqual(target,self.labels['Size.initialize_base_multiplier_table_'])
        for size in (.5,1.,2.):self.apply_actual_constructor_scale(self.fixture(),size)

    def test_native_command_window_and_kinetic_landing_preserve_victim_records(self):
        cpu=self.script_fixture(air=True)
        for frame in range(37):
            cpu.float_at(GOBJ+0x78,frame);cpu.run(0x800E02A8,a0=GOBJ)
            self.assertEqual(bool(cpu.read(PLAYER+ATTACKS)),12<=frame<16,frame)
            if frame==13:
                cpu.write(PLAYER+ATTACKS+0x70,0x1234ABCD);before=bytes(cpu.read(PLAYER+ATTACKS+i,1) for i in range(STRIDE*4))
                ptr=cpu.read(PLAYER+SCRIPT+4);cpu.run(self.label('nsp_land_'),a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER+0x24),0xE5);self.assertEqual(cpu.read(PLAYER+SCRIPT+4),ptr)
                self.assertEqual(bytes(cpu.read(PLAYER+ATTACKS+i,1) for i in range(STRIDE*4)),before)

    def test_compiled_book_center_and_radius_cover_actual_packed_prop(self):
        book=self.contract['physical_book'];points=np.array(book['local_vertices'],float)
        for facing in (-1,1):
            for size in (.5,1.,2.):
                for slot in ('NSP_GROUND','NSP_AIR'):
                    tracks=decode_tracks((self.package/'animations'/f'{slot}.bin').read_bytes(),26)
                    for frame in range(12,16):
                        cpu=self.script_fixture(air=slot.endswith('AIR'),size=size)
                        actual_scale=self.apply_actual_constructor_scale(cpu,size)
                        for tick in range(frame+1):cpu.run(0x800E02A8,a0=GOBJ)
                        self.assertEqual(self.rom.word(0x800DF3C0),0xE5040024)
                        hit=PLAYER+ATTACKS;self.assertEqual(cpu.read(hit+0x14),BOOK);self.assertAlmostEqual(cpu.float_at(hit+RADIUS),64*size)
                        hand=matrix((0,facing*math.pi/2,0,0,0,0,*actual_scale))@worlds(tracks,frame,self.profile)[6]
                        cpu.write(BOOK+4,GOBJ);cpu.write(BOOK+0x84,PARTS);cpu.write(PARTS+5,1,1)
                        for r in range(4):
                            for c in range(4):cpu.float_at(PARTS+0x50+(c*4+r)*4,float(hand[r,c]))
                        for axis in range(3):cpu.write(hit+0x44+axis*4,cpu.read(hit+0x18+axis*4))
                        cpu.r[5]=hit+0x44;cpu.run(0x800EDF24,a0=BOOK)
                        center=np.array([cpu.float_at(hit+0x44+i*4) for i in range(3)])
                        maximum=float(np.linalg.norm(transform(points,hand)-center,axis=1).max());self.assertLessEqual(maximum,cpu.float_at(hit+RADIUS))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);CONFIG=p.parse_args();MisesRuntimeTests.__unittest_skip__=False
    run=unittest.main(argv=[__file__],verbosity=2,exit=False);r=run.result
    summary=dict(tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful())
    from scripts.mises.normal41_public_adapters import runtime_summary
    summary.update(runtime_summary(MisesRuntimeTests))
    (CONFIG.capture/'compiled-runtime-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary));raise SystemExit(0 if r.wasSuccessful() and not r.skipped else 1)
