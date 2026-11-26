"""Native format and captured compiled Mundo callbacks; no emulator claim."""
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
from scripts.drmundo.signature_data import SLOTS,projectile_bytes,move_data,align_projectile_source
from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
from scripts.blitz_humanoid.profile import chain,target
from blitz_mips import CompiledRom,Mips,symbols,float_word

CONFIG=None
GOBJ,FP,WOBJ,WP,HAND,DOBJ=0x81000000,0x81001000,0x81004000,0x81005000,0x81006000,0x81007000


class MundoDataTests(unittest.TestCase):
    def test_fighter_model_forward_is_rotated_into_weapon_plane_and_centered(self):
        source=[[((-5,-20,-30),(70,40,20,255)),((5,20,200),(160,150,140,255)),((0,20,-30),(100,90,80,255))]]
        aligned,report=align_projectile_source(source)
        points=[xyz for tri in aligned for xyz,color in tri]
        span=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
        self.assertEqual(span,[230,40,10])
        for axis in range(3):self.assertLessEqual(abs(min(p[axis] for p in points)+max(p[axis] for p in points)),1)
        self.assertEqual([color for xyz,color in aligned[0]],[color for xyz,color in source[0]])
        self.assertEqual(report['model_to_projectile_rotation'],[[0,0,1],[0,1,0],[-1,0,0]])
        data=projectile_bytes({'triangles':aligned});decoded=decode_wpattributes_bitfields(data)
        self.assertGreaterEqual(decoded['size']//2,max(abs(v) for p in points for v in p))
        top,center,bottom,width=struct.unpack_from('>hhhh',data,0x1c)
        self.assertGreaterEqual(top,max(p[1] for p in points));self.assertLessEqual(bottom,min(p[1] for p in points))
        self.assertGreaterEqual(width,max(abs(p[0]) for p in points));self.assertEqual(center,0)

    def test_source_projectile_display_uses_real_relocations_and_physical_interactions(self):
        source={'triangles':[[((0,0,0),(40,30,20,255)),((80,0,0),(90,90,90,255)),((0,100,0),(90,80,80,255))]]}
        data=projectile_bytes(source);decoded=decode_wpattributes_bitfields(data)
        self.assertEqual(decoded['damage'],10);self.assertEqual(decoded['element'],0)
        self.assertEqual(decoded['can_absorb'],0)
        self.assertEqual((decoded['can_reflect'],decoded['can_shield']),(1,1))
        display=target(data,0);fields=chain(data,0)
        self.assertEqual(fields,[0,display+36]);self.assertEqual(target(data,fields[1]),64)
        self.assertEqual(struct.unpack_from('>I',data,display+40)[0],0x05000204)
        with self.assertRaises(ValueError):projectile_bytes({'triangles':[]})
        source['triangles'][0][0]=((40000,0,0),(0,0,0,255))
        with self.assertRaises(ValueError):projectile_bytes(source)

    def test_game_events_reject_inconsistent_actual_action_markers(self):
        fixture={slot:dict(report=dict(loop=False,duration_ticks=46 if slot.startswith('BONESAW') else 180,
                        source_start=0,source_fps=60),markers=[('BONESAW_RELEASE',14)] if slot.startswith('BONESAW') else
                        [('DOSAGE_HEAL_'+str(i+1),f) for i,f in enumerate((30,60,90,120,150))]) for slot in SLOTS}
        self.assertIn(b'HEAL_COUNT(5)',move_data(fixture))
        fixture['DOSAGE_AIR']['markers'][-1]=('DOSAGE_HEAL_5',151)
        with self.assertRaises(ValueError):move_data(fixture)


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class MundoCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture=json.loads((CONFIG.rom.parent/'build.json').read_text())
        for path,key in ((CONFIG.rom,'rom_sha256'),(CONFIG.symbols,'symbols_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=capture[key]:raise AssertionError('Captured build identity differs')
        cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols)

    def label(self,name):return self.labels['DrMundoSpecials.'+name]

    def fixture(self):
        cpu=Mips(self.rom);cpu.map(GOBJ,bytes(0x10000))
        cpu.write(GOBJ+0x84,FP);cpu.write(WOBJ+0x84,WP);cpu.write(WOBJ+0x74,DOBJ);cpu.write(FP+0x928,HAND)
        cpu.write(WP+0x18,1)
        cpu.traps[0x800E6F24]=lambda c:c.write(FP+0x24,c.r[5])
        cpu.traps[0x800DEE54]=lambda c:None
        return cpu

    def init(self,cpu,name):
        cpu.run(self.label(name),a0=GOBJ)
        self.assertEqual(cpu.read(FP+0x17c),0);self.assertEqual(cpu.read(FP+0x180),30)
        self.assertEqual(cpu.read(FP+0xA0c),self.label('cleanup_'))
        self.assertEqual(cpu.read(FP+0x184),0)

    def test_first_frame_zero_keeps_throw_and_dosage_active(self):
        for initial,main in (('throw_ground_','throw_main_'),('dosage_air_','dosage_main_')):
            cpu=self.fixture();ends=[];shots=[]
            cpu.traps[0x800DEE54]=lambda c:ends.append(True)
            cpu.traps[self.label('fire_')]=lambda c:shots.append(True)
            self.init(cpu,initial);cpu.float_at(GOBJ+0x78,0)
            cpu.run(self.label(main),a0=GOBJ)
            self.assertEqual((ends,shots),([],[]))

    def test_release_consumed_once_with_repeated_skipped_frames(self):
        cpu=self.fixture();shots=[];self.init(cpu,'throw_ground_')
        cpu.traps[self.label('fire_')]=lambda c:shots.append(c.read(FP+0x17c))
        for frame in (0,1,13,17,17,18,45,46):
            cpu.float_at(GOBJ+0x78,frame);cpu.run(self.label('throw_main_'),a0=GOBJ)
        self.assertEqual(shots,[1])

    def test_native_terminal_zero_and_negative_end_finish_without_extra_events(self):
        for initial,main in (('throw_ground_','throw_main_'),('dosage_air_','dosage_main_')):
            for terminal in (0,-1):
                cpu=self.fixture();ends=[];self.init(cpu,initial)
                cpu.traps[0x800DEE54]=lambda c:ends.append(True)
                for frame in (0,1,terminal):
                    cpu.float_at(GOBJ+0x78,frame);cpu.run(self.label(main),a0=GOBJ)
                self.assertEqual(ends,[True])

    def test_stale_callbacks_after_interruption_cannot_spawn_or_heal(self):
        for initial,main in (('throw_ground_','throw_main_'),('dosage_air_','dosage_main_')):
            cpu=self.fixture();calls=[];self.init(cpu,initial)
            cpu.traps[self.label('fire_')]=lambda c:calls.append('spawn')
            self.heal_service(cpu,calls);cpu.write(FP+0x2c,50)
            cpu.run(self.label('cleanup_'),a0=GOBJ);cpu.write(FP+0x24,0x28)
            cpu.float_at(GOBJ+0x78,100);before=len(cpu.writes)
            cpu.run(self.label(main),a0=GOBJ)
            self.assertEqual(calls,[]);self.assertEqual(cpu.read(FP+0x2c),50)
            self.assertFalse(any(FP<=address<FP+0x1000 for address,size in cpu.writes[before:]))

    def heal_service(self,cpu,calls):
        def heal(c):
            self.assertEqual((c.r[4],c.r[5]),(FP,0xffffffff))
            before=c.read(FP+0x2c);self.assertGreater(before,0)
            calls.append(before);c.write(FP+0x2c,before-1)
        cpu.traps[self.labels['Character.add_percent_']]=heal

    def test_heal_milestones_repeat_skip_and_floor_at_zero(self):
        for damage in (0,1,3,100):
            cpu=self.fixture();calls=[];self.init(cpu,'dosage_ground_');self.heal_service(cpu,calls)
            cpu.write(FP+0x2c,damage)
            for frame in (0,29,30,30,31,95,95,150,151,179):
                cpu.float_at(GOBJ+0x78,frame);cpu.run(self.label('dosage_main_'),a0=GOBJ)
            self.assertEqual(len(calls),min(damage,5));self.assertEqual(cpu.read(FP+0x2c),max(0,damage-5))
            self.assertEqual(cpu.read(FP+0x17c),5);self.assertEqual(cpu.read(FP+0x180),180)

    def test_interruption_clears_channel_and_fresh_entry_requires_new_windup(self):
        cpu=self.fixture();calls=[];self.init(cpu,'dosage_air_');self.heal_service(cpu,calls);cpu.write(FP+0x2c,50)
        cpu.float_at(GOBJ+0x78,60);cpu.run(self.label('dosage_main_'),a0=GOBJ)
        self.assertEqual(len(calls),2)
        cpu.run(self.label('cleanup_'),a0=GOBJ)
        self.assertEqual((cpu.read(FP+0x17c),cpu.read(FP+0x180)),(0,0))
        self.init(cpu,'dosage_ground_');cpu.float_at(GOBJ+0x78,29)
        cpu.run(self.label('dosage_main_'),a0=GOBJ);self.assertEqual(len(calls),2)
        cpu.float_at(GOBJ+0x78,30);cpu.run(self.label('dosage_main_'),a0=GOBJ)
        self.assertEqual(len(calls),3)

    def test_floor_loss_landing_preserve_consumed_events_and_dosage_threshold(self):
        cpu=self.fixture();self.init(cpu,'dosage_ground_');cpu.write(FP+0x17c,2);cpu.write(FP+0x180,90)
        cpu.traps[0x800DEEC8]=lambda c:c.write(c.r[4]+0x14c,1)
        cpu.traps[0x800DEE98]=lambda c:c.write(c.r[4]+0x14c,0)
        for name,expected in (('depart_',1),('land_',0)):
            cpu.run(self.label(name),a0=GOBJ)
            self.assertEqual(cpu.read(FP+0x14c),expected)
            self.assertEqual((cpu.read(FP+0x17c),cpu.read(FP+0x180)),(2,90))

    def test_constructor_uses_real_fighter_abi_and_allocation_failure_is_safe(self):
        for facing in (-1,1):
            cpu=self.fixture();cpu.write(WP+0x18,facing);cpu.r[17]=0x12345678
            def muzzle(c):
                for offset,value in ((0,100),(4,1400),(8,10)):c.float_at(c.r[5]+offset,value)
            def constructor(c):
                self.assertEqual((c.r[4],c.r[5],c.r[17]),(GOBJ,self.label('projectile'),FP));c.r[2]=WOBJ
            cpu.traps[0x800EDF24]=muzzle;cpu.traps[0x801655C8]=constructor
            cpu.run(self.label('fire_'),a0=GOBJ)
            self.assertEqual(cpu.float_at(WP+0x20),facing*65);self.assertEqual(cpu.read(WP+0x268),70)
            self.assertAlmostEqual(cpu.float_at(DOBJ+0x38),math.pi if facing<0 else 0,places=6)
            self.assertEqual(cpu.r[17],0x12345678)
            cpu.traps[0x801655C8]=lambda c:c.r.__setitem__(2,0)
            cpu.run(self.label('fire_'),a0=GOBJ)

    def test_native_reflection_turns_actual_blade_and_preserves_finite_lifetime(self):
        cpu=self.fixture();cpu.write(WP+8,GOBJ);cpu.write(FP+0x44,-1)
        cpu.write(FP+0x850,HAND);cpu.write(WP+0x268,70);cpu.float_at(WP+0x20,65)
        cpu.traps[0x8001863C]=lambda c:c.f.__setitem__(0,float_word(math.atan2(c.float_at(WP+0x24),c.float_at(WP+0x20))))
        cpu.run(0x80168A14,a0=WOBJ)
        self.assertEqual(cpu.float_at(WP+0x20),-65);self.assertEqual(cpu.read(WP+0x268),70)
        self.assertAlmostEqual(abs(cpu.float_at(DOBJ+0x38)),math.pi,places=6)

    def test_projectile_native_lifetime_and_interaction_descriptor(self):
        address=self.label('projectile')
        self.assertEqual(self.rom.word(address+0x18),0x80167C04)
        self.assertEqual(self.rom.word(address+0x2c),0x80168A14)
        cpu=self.fixture();cpu.write(WP+0x268,2)
        cpu.run(self.label('projectile_main_'),a0=WOBJ);self.assertEqual(cpu.r[2],0)
        cpu.run(self.label('projectile_main_'),a0=WOBJ);self.assertEqual(cpu.r[2],1)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path);p.add_argument('--symbols',type=Path)
    args,remaining=p.parse_known_args()
    if args.rom and args.symbols:
        CONFIG=args;MundoCompiledTests.__unittest_skip__=False
    unittest.main(argv=[sys.argv[0],*remaining])
