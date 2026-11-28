"""Owned ball format and captured native pass/dunk callback checks."""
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
from scripts.rodman.signature_data import basketball_bytes,move_data,TIMINGS
from scripts.blitz_humanoid.profile import chain,target
from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
from blitz_mips import CompiledRom,Mips,symbols,float_word

CONFIG=None
GOBJ,FP,WOBJ,WP,HAND,DOBJ,ATTR=0x81000000,0x81001000,0x81004000,0x81005000,0x81006000,0x81007000,0x81008000


class RodmanBallDataTests(unittest.TestCase):
    def test_two_native_attributes_share_real_texture_geometry_and_physical_interactions(self):
        points=[(30,0,0),(-30,0,0),(0,30,0),(0,-30,0),(0,0,30),(0,0,-30)]
        faces=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]*2
        source=dict(triangles=[[(points[i],(.5,.5)) for i in f] for f in faces],
            texture=dict(width=4,height=4,rgba16=b'\xF8\x01'*16,extension='EXTEND',filter='Closest',alpha=False))
        data=basketball_bytes(source)
        self.assertEqual(target(data,0),target(data,64));self.assertIn(64,chain(data,0))
        for offset,damage,angle in ((0,9,35),(64,12,270)):
            fields=decode_wpattributes_bitfields(data[offset:offset+64])
            self.assertEqual((fields['damage'],fields['angle'],fields['element']),(damage,angle,0))
            self.assertEqual((fields['can_reflect'],fields['can_shield'],fields['can_absorb']),(1,1,0))
            self.assertGreaterEqual(fields['size']/2,30)
        source['triangles'][0][0]=((130,0,0),(.5,.5))
        with self.assertRaises(ValueError):basketball_bytes(source)

    def test_saved_markers_and_endpoints_control_generated_native_timing(self):
        clips={slot:dict(report=dict(duration_ticks=n,source_fps=60,source_start=0,loop=slot in ('IDLE','FALL_SPECIAL')),
                        markers=list(markers.items())) for slot,(n,markers) in TIMINGS.items()}
        model=dict(held_football_display=4096,variants={'football':{'grip':[0,0,0]}})
        self.assertIn(b'DUNK_RELEASE(20)',move_data(clips,model))
        clips['DUNK_AIR']['markers']=[('BALL_SHOW',2),('LAUNCH',8),('BALL_RELEASE',20)]
        with self.assertRaises(ValueError):move_data(clips,model)


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class RodmanCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture=json.loads((CONFIG.rom.parent/'build.json').read_text())
        for path,key in ((CONFIG.rom,'rom_sha256'),(CONFIG.symbols,'symbols_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=capture[key]:raise AssertionError('Captured Rodman build identity differs')
        cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols)
        character=cls.labels['Character.RODMAN_character_struct']
        cls.own_id=cls.rom.fighter_id(character)
        # Bass constants/read32 aliases are deliberately absent from logfile.
        # Resolve the actual loader slot from Character's published struct ABI.
        cls.model_slot=cls.rom.word(character+0x34)
        table=cls.labels['Character.RODMAN_file_table']
        if not table<=cls.model_slot<table+32 or cls.model_slot%4:
            raise AssertionError('Captured model slot is outside the real fighter file table')
        continuation=cls.labels['RodmanBasketball.initial_script_._continue']
        jump=cls.rom.word(continuation)
        if jump>>26!=2:raise AssertionError('Captured initial-script tail is not a direct native jump')
        cls.native_initial=((continuation+4)&0xf0000000)|((jump&0x03ffffff)<<2)
        # Captain=7 in the native fighter ABI; verify the decoded jump really
        # retains the captured donor table entry rather than accepting any call.
        if cls.native_initial!=cls.rom.word(cls.labels['Character.initial_script.table']+7*4):
            raise AssertionError('Rodman initial tail differs from the actual captured Captain initializer')
        snapshot=CONFIG.rom.parent/'source-inputs';cls.package=snapshot if snapshot.is_dir() else ROOT/'extra_characters/Rodman'
        if capture.get('own_physical_kit')and not snapshot.is_dir():
            raise AssertionError('Current kit capture requires actual source-inputs; no current-package fallback')
        cls.manifest=json.loads((cls.package/'source-manifest.json').read_text())
        if hashlib.sha256((cls.package/'source-manifest.json').read_bytes()).hexdigest()!=capture['source_manifest_sha256']:
            raise AssertionError('Captured Rodman source/export identity differs')
        if cls.manifest.get('own_regular_A_tilts'):
            if not snapshot.is_dir():raise AssertionError('Current tilt capture requires every69 actual source input')
            from scripts.rodman.tilt_public_adapters import guard
            _,actual=guard(snapshot)
            if actual!=cls.manifest:raise AssertionError('Captured actual69 manifest differs from guarded source25 inputs')
            records=json.loads((snapshot/'kit-source.json').read_bytes())
            cls.qualified54_provenance=json.loads(records['old_manifest_RAW'])
        elif cls.manifest.get('own_photo_visual_layer'):
            if not snapshot.is_dir():raise AssertionError('Current visual capture requires its actual63 source inputs')
            from scripts.rodman.visual_contract import guard
            visual,actual=guard(snapshot)
            if actual!=cls.manifest:raise AssertionError('Captured visual layer differs from its guarded63 inputs')
            records=json.loads((snapshot/'kit-source.json').read_bytes())
            cls.qualified54_provenance=json.loads(records['old_manifest_RAW'])
        elif cls.manifest.get('own_physical_kit'):
            if not snapshot.is_dir():raise AssertionError('Current kit cannot present current files as a missing captured source set')
            from scripts.rodman.kit_contract import guard
            records,actual=guard(snapshot) # physical62 remains the tested subject
            if actual!=cls.manifest:raise AssertionError('Captured current kit differs from its guarded62 inputs')
            cls.qualified54_provenance=json.loads(records['old_manifest_RAW'])
        profile=json.loads((cls.package/'profile.json').read_text());main=(cls.package/'main.bin').read_bytes()
        cls.attributes=main[profile['engine']['attribute_offset']:profile['engine']['attribute_offset']+0x348]
        cls.max_jumps=struct.unpack_from('>I',cls.attributes,0x64)[0]

    def label(self,name):return self.labels['RodmanBasketball.'+name]

    def fixture(self):
        cpu=Mips(self.rom);cpu.map(GOBJ,bytes(0x10000))
        cpu.map(ATTR,self.attributes)
        cpu.write(GOBJ,0x3e8);cpu.write(GOBJ+0x84,FP);cpu.write(GOBJ+0x74,DOBJ);cpu.write(FP+4,GOBJ);cpu.write(FP+0x928,HAND);cpu.write(FP+8,self.own_id)
        cpu.write(FP+0x9c8,ATTR);cpu.write(FP+0x8e8,DOBJ);cpu.write(FP+0x44,1)
        cpu.write(WOBJ+0x84,WP);cpu.write(WOBJ+0x74,DOBJ);cpu.write(WP+0x18,1)
        def status(c):c.write(FP+0x24,c.r[5])
        cpu.traps[0x800E6F24]=status;cpu.traps[0x800DEE54]=lambda c:None
        cpu.traps[0x801438F0]=lambda c:None
        # Actual native SetAir/SetGround execute, including the byte jump
        # counter and real TopN Z writes. Do not replace them with GA-only
        # traps: that masked the post-launch refund in the original capture.
        return cpu

    def init(self,cpu,name):cpu.run(self.label(name),a0=GOBJ)

    def test_render_hook_preserves_existing_custom_draw_and_native_initialization(self):
        for draw in (0x800F293C,0x80112230):
            cpu=self.fixture();calls=[];cpu.r[3]=FP;cpu.write(FP+4,GOBJ);cpu.write(GOBJ+0x2c,draw)
            cpu.traps[self.native_initial]=lambda c:calls.append(c.r[3])
            cpu.run(self.label('initial_script_'),a0=GOBJ)
            self.assertEqual(calls,[FP])
            self.assertEqual(cpu.read(GOBJ+0x2c),self.label('display_') if draw==0x800f293c else draw)

    def test_initial_zero_terminal_zero_and_stale_callback_boundaries(self):
        for initial,main in (('pass_ground_','pass_main_'),('dunk_air_','dunk_main_')):
            cpu=self.fixture();ends=[];shots=[];self.init(cpu,initial)
            cpu.traps[0x800DEE54]=lambda c:ends.append('wait')
            cpu.traps[0x801438F0]=lambda c:ends.append('helpless')
            cpu.traps[self.label('fire_')]=lambda c:shots.append(True)
            cpu.float_at(GOBJ+0x78,0);cpu.run(self.label(main),a0=GOBJ)
            self.assertEqual((ends,shots),([],[]))
            cpu.float_at(GOBJ+0x78,1);cpu.run(self.label(main),a0=GOBJ)
            cpu.float_at(GOBJ+0x78,0);cpu.run(self.label(main),a0=GOBJ)
            self.assertEqual(ends,['wait' if initial.startswith('pass') else 'helpless'])
            cpu.run(self.label('cleanup_'),a0=GOBJ);cpu.write(FP+0x24,0x28)
            cpu.float_at(GOBJ+0x78,30);cpu.run(self.label(main),a0=GOBJ)
            self.assertEqual(shots,[])

    def test_pass_release_and_dunk_launch_release_are_once_even_when_frames_skip(self):
        for initial,main,expected in (('pass_air_','pass_main_',[('ball',0)]),
                                      ('dunk_ground_','dunk_main_',[('launch',1),('ball',1)])):
            cpu=self.fixture();events=[];self.init(cpu,initial)
            cpu.traps[self.label('launch_')]=lambda c:events.append(('launch',c.read(FP+0x17c)))
            cpu.traps[self.label('fire_')]=lambda c:events.append(('ball',c.r[5]))
            for frame in (0,1,25,25,26,33):
                cpu.float_at(GOBJ+0x78,frame);cpu.run(self.label(main),a0=GOBJ)
            self.assertEqual(events,expected)

    def test_dunk_commits_jumps_single_impulse_both_facings_and_current_kinetics(self):
        for facing in (-1,1):
            for air in (0,1):
                cpu=self.fixture();self.init(cpu,'dunk_air_' if air else 'dunk_ground_')
                self.assertEqual(cpu.read(FP+0x148,1),2)
                cpu.write(FP+0x44,facing);cpu.write(FP+0x14c,air)
                cpu.run(self.label('launch_'),a0=GOBJ)
                self.assertEqual(cpu.float_at(FP+0x48),facing*16)
                self.assertEqual(cpu.float_at(FP+0x4c),84);self.assertEqual(cpu.read(FP+0x14c),1)
                self.assertEqual(cpu.read(FP+0x148,1),self.max_jumps)

    def test_dunk_departure_interruption_and_genuine_native_landing_preserve_jump_lifecycle(self):
        self.assertEqual(self.max_jumps,2)
        # The pinned actual native ground setter stores one byte, never an
        # entire word. Keep distinct neighboring bytes as an ABI regression.
        self.assertEqual(self.rom.word(0x800DEEB4),0xa0800148)
        for maximum in (self.max_jumps,5):
            cpu=self.fixture();cpu.write(ATTR+0x64,maximum);self.init(cpu,'dunk_ground_')
            for offset,value in ((0x149,0xa5),(0x14a,0x5a),(0x14b,0xd3)):cpu.write(FP+offset,value,1)
            cpu.float_at(DOBJ+0x24,77.);cpu.run(self.label('depart_'),a0=GOBJ)
            self.assertEqual((cpu.read(FP+0x14c),cpu.read(FP+0x148,1)),(1,maximum))
            self.assertEqual(cpu.float_at(DOBJ+0x24),0.)
            cpu.run(self.label('cleanup_'),a0=GOBJ);cpu.write(FP+0x24,0x34)
            cpu.float_at(GOBJ+0x78,7);cpu.run(self.label('dunk_main_'),a0=GOBJ)
            self.assertEqual(cpu.read(FP+0x148,1),maximum) # no refund on hurt/KO/capture cleanup
            self.assertEqual(cpu.float_at(FP+0x4c),0.) # stale callback cannot launch after interruption
            cpu.run(0x800DEE98,a0=FP) # genuine grounded service after hurt; never invoke a stale dunk landing callback
            self.assertEqual((cpu.read(FP+0x14c),cpu.read(FP+0x148,1)),(0,0))
            self.assertEqual(tuple(cpu.read(FP+offset,1) for offset in (0x149,0x14a,0x14b)),(0xa5,0x5a,0xd3))
        cpu=self.fixture();self.init(cpu,'pass_ground_');cpu.run(self.label('depart_'),a0=GOBJ)
        self.assertEqual(cpu.read(FP+0x148,1),1) # ordinary pass departure retains native first-jump behavior
        cpu=self.fixture();self.init(cpu,'dunk_air_');cpu.write(FP+0x14c,1)
        cpu.run(self.label('dunk_land_'),a0=GOBJ)
        self.assertEqual((cpu.read(FP+0x24),cpu.read(FP+0x148,1)),(0x3b,0))
        cpu.float_at(GOBJ+0x78,7);cpu.run(self.label('dunk_main_'),a0=GOBJ)
        self.assertEqual(cpu.read(FP+0x148,1),0) # landing cannot restart the launched-state jump consumption

    def test_dunk_finishes_helpless_with_special_landing_and_no_interrupt(self):
        cpu=self.fixture();self.init(cpu,'dunk_air_');calls=[]
        def fall(c):
            calls.append(tuple(c.r[4:8]))
            self.assertEqual(c.read(c.r[29]+0x10),1)
            self.assertEqual(c.read(c.r[29]+0x14),float_word(.6))
            self.assertEqual(c.read(c.r[29]+0x18),0)
        cpu.traps[0x801438F0]=fall
        cpu.write(FP+0x17c,2);cpu.float_at(GOBJ+0x78,42)
        cpu.run(self.label('dunk_main_'),a0=GOBJ)
        self.assertEqual(calls,[(GOBJ,float_word(.65),0,1)])

    def test_kinetic_transitions_preserve_events_and_dunk_ground_contact_enters_landing(self):
        cpu=self.fixture();self.init(cpu,'pass_ground_');cpu.write(FP+0x17c,1)
        for name,air in (('depart_',1),('pass_land_',0)):
            cpu.run(self.label(name),a0=GOBJ);self.assertEqual(cpu.read(FP+0x14c),air)
            self.assertEqual(cpu.read(FP+0x17c),1)
        calls=[]
        cpu.traps[0x800E6F24]=lambda c:calls.append((c.r[5],c.r[7]))
        cpu.run(self.label('dunk_land_'),a0=GOBJ)
        self.assertEqual(calls,[(0x3b,float_word(.6))]);self.assertEqual(cpu.read(FP+0x14c),0)
        cpu.run(self.label('cleanup_'),a0=GOBJ)
        self.assertEqual([cpu.read(FP+v) for v in (0x17c,0x180,0x184)],[0,0,0])

    def test_constructor_abi_both_facings_modes_and_allocation_failure(self):
        for mode in (0,1):
            for facing in (-1,1):
                cpu=self.fixture();cpu.r[17]=0x12345678;cpu.r[5]=mode;cpu.write(WP+0x18,facing)
                def muzzle(c):
                    for off,value in ((0,150),(4,1600),(8,20)):c.float_at(c.r[5]+off,value)
                def construct(c):
                    self.assertEqual(c.r[17],FP);self.assertEqual(c.r[4],GOBJ)
                    self.assertEqual(c.r[5],self.label('dunk_projectile' if mode else 'pass_projectile'));c.r[2]=WOBJ
                cpu.traps[0x800EDF24]=muzzle;cpu.traps[0x801655C8]=construct
                cpu.run(self.label('fire_'),a0=GOBJ)
                self.assertEqual(cpu.float_at(WP+0x20),facing*(18 if mode else 55))
                self.assertEqual(cpu.float_at(WP+0x24),-70 if mode else 10)
                self.assertEqual(cpu.read(WP+0x268),75);self.assertEqual(cpu.r[17],0x12345678)
                cpu.traps[0x801655C8]=lambda c:c.r.__setitem__(2,0);cpu.r[5]=mode
                cpu.run(self.label('fire_'),a0=GOBJ)

    def test_ball_lifetime_gravity_and_spin_are_bounded_without_owner_cache(self):
        cpu=self.fixture();cpu.write(WP+0x268,2);calls=[]
        cpu.traps[0x80168088]=lambda c:calls.append(tuple(c.r[4:7]))
        cpu.run(self.label('ball_main_'),a0=WOBJ)
        self.assertEqual(calls,[(WP,float_word(.75),float_word(95.))]);self.assertEqual(cpu.r[2],0)
        self.assertAlmostEqual(cpu.float_at(DOBJ+0x38),.16)
        cpu.run(self.label('ball_main_'),a0=WOBJ);self.assertEqual(cpu.r[2],1);self.assertEqual(len(calls),1)

    def test_native_reflector_changes_flight_and_keeps_lifetime(self):
        cpu=self.fixture();cpu.write(WP+8,GOBJ);cpu.write(FP+0x44,-1);cpu.write(FP+0x850,HAND)
        cpu.write(WP+0x268,75);cpu.float_at(WP+0x20,55);cpu.float_at(WP+0x24,10)
        cpu.traps[0x8001863C]=lambda c:c.f.__setitem__(0,float_word(math.atan2(c.float_at(WP+0x24),c.float_at(WP+0x20))))
        cpu.run(0x80168A14,a0=WOBJ)
        self.assertEqual(cpu.float_at(WP+0x20),-55);self.assertEqual(cpu.read(WP+0x268),75)
        for name,offset in (('pass_projectile',0),('dunk_projectile',64)):
            descriptor=self.label(name);self.assertEqual(self.rom.word(descriptor+0xc),offset)
            self.assertEqual(self.rom.word(descriptor+0x18),0x80167c04)
            self.assertEqual(self.rom.word(descriptor+0x2c),0x80168a14)

    def test_native_swept_map_uses_actual_weapon_gobj_boundary(self):
        for collision in (False,True):
            cpu=self.fixture()
            def sweep(c):
                self.assertEqual(tuple(c.r[4:8]),(WP+0x2c,0x80167b8c,WOBJ,0));c.r[2]=int(collision)
            cpu.traps[0x800DA034]=sweep;cpu.run(0x80167c04,a0=WOBJ)
            self.assertEqual(bool(cpu.r[2]),collision)

    def test_held_ball_is_visible_only_before_release_and_hand_pointer_restores(self):
        cpu=self.fixture();base=0x81200000;original=0x81240000;seen=[]
        cpu.map(self.model_slot,struct.pack('>I',base))
        cpu.write(HAND+0x50,original)
        cpu.traps[0x800F293C]=lambda c:seen.append(c.read(HAND+0x50))
        held=base+self.manifest['basketball']['held_display']
        for action,release in ((0xe4,12),(0xe5,12),(0xeb,20),(0xee,20),(0x28,0)):
            for frame in (0,2,release-1,release,30):
                cpu.write(FP+0x24,action);cpu.float_at(GOBJ+0x78,frame)
                cpu.run(self.label('display_'),a0=GOBJ)
                self.assertEqual(seen[-1],held if 2<=frame<release else original)
                self.assertEqual(cpu.read(HAND+0x50),original)

    def test_reused_other_character_gobj_draw_never_accesses_rodman_hand_contract(self):
        cpu=self.fixture();cpu.write(FP+8,self.own_id^1);cpu.write(FP+0x928,0);calls=[]
        cpu.traps[0x800F293C]=lambda c:calls.append(c.r[4])
        cpu.run(self.label('display_'),a0=GOBJ)
        self.assertEqual(calls,[GOBJ]);self.assertNotIn(FP+0x928,cpu.reads)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path);p.add_argument('--symbols',type=Path)
    args,remaining=p.parse_known_args()
    if args.rom and args.symbols:CONFIG=args;RodmanCompiledTests.__unittest_skip__=False
    unittest.main(argv=[sys.argv[0],*remaining])
