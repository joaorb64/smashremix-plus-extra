"""Captured native SPD/capture/throw integration and lariat lifetime checks.

Actual common catch/pulled/thrown/release code executes. Explicit boundaries are
status animation loading, world matrix construction, terrain, audiovisual IO,
damage-state initialization, knockback calculation and battle-stat services.
This is offline callback evidence, never an emulator/gameplay claim.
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
from scripts.zangief.signature_data import move_data,TIMINGS
from scripts.blitz_humanoid.animation import decode_tracks
from blitz_mips import CompiledRom,Mips,symbols,float_word,word_float

CONFIG=None
O,FP,V,VFP,OTHER,OFP,ATTR,VATTR,HAND,HEAVY,DOBJ,VDOBJ,CHILD=(0x81000000,0x81001000,0x81003000,0x81004000,
    0x81006000,0x81007000,0x81008000,0x81009000,0x8100A000,0x8100B000,0x8100C000,0x8100D000,0x8100E000)


class ZangiefDataTests(unittest.TestCase):
    def test_real_grab_timing_and_throw_descriptors_are_owned_not_damage_pull(self):
        profile=json.loads((ROOT/'extra_characters/Zangief/profile.json').read_text())
        clips={slot:dict(report=dict(duration_ticks=n,source_fps=60,source_start=0,loop=slot=='FALL_SPECIAL'),markers=list(markers.items()))
               for slot,(n,markers) in TIMINGS.items()}
        data=move_data(profile,clips)
        self.assertIn(b'dw 0x34,22,80,65,0,70,0',data)
        self.assertIn(b'dw -1,0,361,0,0,20,0',data)
        self.assertIn(b'0,100,281,0,1)',data)
        clips['SPD_HOLD']['markers']=[('LIFT',7),('DROP',24)]
        with self.assertRaises(ValueError):move_data(profile,clips)


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class ZangiefCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build=json.loads((CONFIG.rom.parent/'build.json').read_text(encoding='utf-8-sig'))
        if hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest().lower()!=build['rom_sha256'].lower():raise AssertionError('Captured ROM hash differs')
        if hashlib.sha256(CONFIG.symbols.read_bytes()).hexdigest().lower()!=build['symbols_sha256'].lower():raise AssertionError('Captured symbols hash differs')
        cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols)
        cls.own_id=cls.rom.fighter_id(cls.labels['Character.ZANGIEF_character_struct'])
        action_table=cls.labels['Character.ZANGIEF_action_array']
        def action_for(callback):
            matches=[0xdc+i for i in range(64) if cls.rom.word(action_table+i*20+4)==cls.labels[callback]]
            if len(matches)!=1:raise AssertionError('Captured added action is not unique: '+callback)
            return matches[0]
        cls.hold=action_for('ZangiefSPD.hold_main_')
        # Recovery shares start_main_, so its distinct animation parameter is
        # the added action immediately following the unique owned hold action.
        cls.recovery=cls.hold+1
        if cls.rom.word(action_table+(cls.recovery-0xdc)*20+4)!=cls.labels['ZangiefSPD.start_main_']:
            raise AssertionError('Captured recovery callback differs from owned added action')

    def label(self,name):return self.labels['ZangiefSPD.'+name]

    def fixture(self):
        cpu=Mips(self.rom);cpu.map(O,bytes(0x12000));cpu.map(0x800466FC,struct.pack('>I',O))
        cpu.map(0x8018CF80,bytes(4));cpu.events=[];cpu.native_damage=[];cpu.stat_damage=[];cpu.matrix_nodes=[]
        # Execute the real optional announcer toggle on its actual mode2/off
        # branch. No stage/scene services are needed for that native early exit.
        announcer=self.labels['Toggles.entry_announcer_mode']
        cpu.map(announcer,self.rom.block(announcer,8));cpu.write(announcer+4,2)
        cpu.write(O+4,V);cpu.write(V+4,OTHER);cpu.write(O+0x84,FP);cpu.write(V+0x84,VFP);cpu.write(OTHER+0x84,OFP)
        cpu.write(O+0x74,DOBJ);cpu.write(V+0x74,VDOBJ);cpu.write(VDOBJ+0x10,CHILD)
        for entity,fp,kind,attr,port in ((O,FP,self.own_id,ATTR,0),(V,VFP,0,VATTR,1),(OTHER,OFP,1,VATTR,2)):
            cpu.write(fp+4,entity);cpu.write(fp+8,kind);cpu.write(fp+0xd,port,1);cpu.write(fp+0x12,9,1)
            cpu.write(fp+0x18,port);cpu.write(fp+0x20,1);cpu.write(fp+0x24,0x0e);cpu.write(fp+0x44,1)
            cpu.write(fp+0x9c8,attr);cpu.write(attr+0x64,2);cpu.write(attr+0x334,29)
        cpu.write(FP+0x928,HAND);cpu.write(FP+0x95c,HEAVY);cpu.write(FP+0x830,V)
        cpu.write(VFP+0x2c,50)
        for offset in (0x40,0x44,0x48):cpu.float_at(VDOBJ+offset,1)
        self.engine_boundaries(cpu)
        return cpu

    def status(self,c,gobj,status,frame=0.):
        fp=c.read(gobj+0x84);old=c.read(fp+0xa0c)
        c.write(fp+0x24,status);c.float_at(gobj+0x78,frame)
        c.write(fp+0x192,c.read(fp+0x192,1)&~0x20,1)
        if old:
            c.run(old,a0=gobj)
        c.write(fp+0xa0c,0)
        # Native status service installs these callbacks. Own capture code
        # subsequently installs its bounded held-victim callbacks explicitly.
        c.write(fp+0x9d4,0x8014aaf0 if status==0xba else 0)
        c.write(fp+0x9e0,0x8014ab64 if status==0xba else 0x800d90e0)
        c.write(fp+0x9e4,0x8014ab8c if status==0xba else 0)
        c.write(fp+0x9e8,0)
        for offset in (0x86c,0x88c,0x8ac,0x8cc):c.write(fp+offset,0x81234560 if status==0xba else 0x81234580)
        if gobj==O and status==self.hold:c.write(fp+0x848,self.labels['ZangiefMovesData.throw_data'])
        if gobj==O and status==0xe4:c.write(fp+0x848,self.labels['ZangiefMovesData.abort_data'])

    def engine_boundaries(self,cpu):
        def set_status(c):self.status(c,c.r[4],c.r[5],word_float(c.r[6]))
        cpu.traps[0x800E6F24]=set_status
        cpu.traps[0x800E0830]=lambda c:None # animation-event loader; actual packed data checked separately
        cpu.traps[0x800E823C]=lambda c:None # voice/damage callback service during native capture entry
        cpu.traps[0x800E806C]=lambda c:None # rumble IO
        cpu.traps[0x80101500]=lambda c:None # native catch-swirl effect
        def joint_position(c):
            for offset,value in ((0,1000.),(4,1500.),(8,0.)):c.float_at(c.r[5]+offset,value)
        cpu.traps[0x800EDF24]=joint_position
        cpu.traps[0x8014A6B4]=lambda c:None # initial pulled-position pass; real held Thrown physics executes below
        cpu.traps[0x8014A72C]=lambda c:None # terrain map for the initial pulled state
        cpu.traps[0x800DEEC8]=lambda c:c.write(c.r[4]+0x14c,1)
        cpu.traps[0x800DEE98]=lambda c:c.write(c.r[4]+0x14c,0)
        cpu.traps[0x800DEE54]=lambda c:self.status(c,c.r[4],0xe if c.read(c.read(c.r[4]+0x84)+0x14c)==0 else 0x1d)
        cpu.traps[0x801438F0]=lambda c:cpu.events.append(('helpless',tuple(c.r[4:8]),c.read(c.r[29]+0x10),c.read(c.r[29]+0x14)))
        def matrix(c):
            cpu.matrix_nodes.append(c.r[5])
            for row in range(4):
                for col in range(4):c.float_at(c.r[4]+row*16+col*4,float(row==col))
            for i,value in enumerate((1000.,1500.,0.)):c.float_at(c.r[4]+48+i*4,value)
        cpu.traps[0x800C9A38]=matrix # engine joint-to-world builder; pointer must be the actual wrapping hand
        cpu.traps[0x800EDA0C]=lambda c:None # matrix->Euler service; native position transform still executes
        cpu.traps[0x8014ADB0]=lambda c:None # terrain-safe thrown separation; native release calls it before damage
        cpu.traps[0x800E8A24]=lambda c:None # hurt color/state overlay service
        cpu.traps[0x800E9D78]=lambda c:c.f.__setitem__(0,float_word(70.)) # native knockback service
        cpu.traps[0x800EA54C]=lambda c:c.r.__setitem__(2,c.r[5]) # staling service, fixture stale multiplier1
        cpu.traps[0x800E8AAC]=lambda c:c.r.__setitem__(2,1) # fixture's actual normal hurt status
        def damage(c):
            gobj,status,damage,knockback=c.r[4:8]
            cpu.native_damage.append(dict(gobj=gobj,status=status,damage=damage,angle=c.read(c.r[29]+0x10),lr=c.read(c.r[29]+0x14)))
            self.status(c,gobj,0x34 if status==0xffffffff else status)
        cpu.traps[0x80140EE4]=damage # engine damage-state initialization, not a bespoke fake capture state
        def percent(c):
            cpu.stat_damage.append((c.r[4],c.r[5]));c.write(c.r[4]+0x2c,c.read(c.r[4]+0x2c)+c.r[5])
        cpu.traps[0x800EA248]=percent # percent/battle-state storage service
        for address in (0x800EAA2C,0x800EA98C,0x800EA614):cpu.traps[address]=lambda c:None # score/stale-queue storage services

    def capture(self,cpu):
        cpu.run(self.label('initial_ground_'),a0=O)
        self.assertEqual(cpu.read(FP+0x838),self.label('catch_'))
        self.assertEqual(cpu.read(FP+0x83c),self.label('capture_'))
        self.assertEqual(cpu.read(FP+0x194,1),0x10)
        self.assertTrue(cpu.read(FP+0x192,1)&0x20)
        cpu.run(self.label('catch_'),a0=O)
        self.assertEqual(cpu.read(FP+0x840),V);self.assertEqual(cpu.read(FP+0x24),self.hold)
        cpu.r[5]=O;cpu.run(self.label('capture_'),a0=V)
        self.assertEqual(cpu.read(VFP+0x844),O);self.assertEqual(cpu.read(VFP+0x24),0xba)
        self.assertEqual(cpu.read(VFP+0x9e0),self.label('victim_physics_'))
        self.assertEqual(cpu.read(VFP+0x193,1),0x3f)
        self.assertEqual([cpu.read(VFP+off) for off in (0x86c,0x88c,0x8ac,0x8cc)],[0,0,0,0])

    def test_real_native_capture_hold_link_immunity_and_synchronous_hand_attachment(self):
        cpu=self.fixture();self.capture(cpu)
        self.assertEqual(cpu.read(FP+0x95c),HEAVY);self.assertEqual(cpu.matrix_nodes[-1],HAND)
        self.assertEqual(tuple(cpu.float_at(VDOBJ+off) for off in (0x1c,0x20,0x24)),(1000.,1500.,0.))
        cpu.run(self.label('victim_physics_'),a0=V)
        self.assertEqual(cpu.read(FP+0x95c),HEAVY);self.assertEqual(cpu.matrix_nodes[-1],HAND)

    def test_true_landed_native_throw_damages_releases_once_and_credits_real_owner(self):
        cpu=self.fixture();self.capture(cpu)
        cpu.write(FP+0x17c,2);cpu.write(FP+0x14c,1);cpu.float_at(O+0x78,35)
        cpu.run(self.label('land_'),a0=O)
        self.assertEqual(cpu.stat_damage,[(VFP,22)]);self.assertEqual(cpu.read(VFP+0x2c),72)
        self.assertEqual(cpu.native_damage[-1]['damage'],22);self.assertEqual(cpu.native_damage[-1]['angle'],80)
        self.assertEqual((cpu.read(FP+0x840),cpu.read(VFP+0x844)),(0,0))
        self.assertEqual(cpu.read(VFP+0x193,1),0);self.assertEqual(cpu.read(FP+0x24),self.recovery)
        cpu.run(self.label('land_'),a0=O);self.assertEqual(cpu.stat_damage,[(VFP,22)])
        self.assertEqual(cpu.read(VFP+0x86c),0x81234580) # native next-status service restored its own event stream

    def test_shared_throw_hook_preserves_damage_stack_argument_on_both_announcer_branches(self):
        for mode in (2,1): # real native toggle: off/normal, or all/Pokemon
            cpu=self.fixture();cpu.write(self.labels['Toggles.entry_announcer_mode']+4,mode)
            stack=cpu.r[29];cpu.write(stack+0x10,80);cpu.write(stack+0x50,22);cpu.write(stack+0x68,V)
            cpu.r[2]=0x12345678;cpu.r[5]=0x34;cpu.r[7]=float_word(70.);cpu.r[25]=0x87654321
            # Announcer selection/play is AV-only. Its decision to skip audio
            # does not bypass the actual throw hook, native toggle or restore.
            cpu.traps[self.labels['PokemonAnnouncer.announcer_main_']]=lambda c:c.r.__setitem__(2,1)
            cpu.run(self.labels['PokemonAnnouncer.throw_hit_announcement_'],stop_at=0x8014b1ac)
            self.assertEqual(cpu.r[4],V);self.assertEqual(cpu.r[6],22)
            self.assertEqual(cpu.r[2],0x12345678);self.assertEqual(cpu.r[5],0x34)
            self.assertEqual(cpu.r[7],float_word(70.));self.assertEqual(cpu.r[25],0x87654321)
            self.assertEqual(cpu.r[29],stack)

    def test_abort_early_floor_contact_timeout_and_owner_interrupt_have_zero_damage(self):
        for scenario in ('early_land','timeout','interrupt'):
            cpu=self.fixture();self.capture(cpu)
            if scenario=='early_land':cpu.float_at(O+0x78,10);cpu.run(self.label('land_'),a0=O)
            elif scenario=='timeout':cpu.float_at(O+0x78,64);cpu.run(self.label('hold_main_'),a0=O)
            else:self.status(cpu,O,0x28)
            self.assertEqual(cpu.stat_damage,[]);self.assertEqual(cpu.read(VFP+0x2c),50)
            self.assertEqual(cpu.native_damage[-1]['damage'],0)
            self.assertEqual((cpu.read(FP+0x840),cpu.read(VFP+0x844)),(0,0))
            self.assertEqual(cpu.read(VFP+0x193,1),0)

    def test_whiff_ground_departure_and_air_attempt_do_not_create_capture(self):
        for routine in ('initial_ground_','initial_air_'):
            cpu=self.fixture();cpu.write(FP+0x830,0);cpu.run(self.label(routine),a0=O)
            for frame in (0,1,27,28):cpu.float_at(O+0x78,frame);cpu.run(self.label('start_main_'),a0=O)
            self.assertEqual((cpu.read(FP+0x840),cpu.read(VFP+0x844)),(0,0));self.assertEqual(cpu.stat_damage,[])
            self.assertEqual(cpu.native_damage,[])
        cpu=self.fixture();cpu.run(self.label('initial_ground_'),a0=O)
        cpu.run(self.label('whiff_depart_'),a0=O);self.assertEqual(cpu.read(FP+0x14c),1)

    def test_initializers_do_not_overwrite_an_existing_foreign_native_capture(self):
        for routine in ('initial_ground_','initial_air_'):
            cpu=self.fixture();cpu.write(FP+0x844,OTHER);before=len(cpu.writes)
            cpu.run(self.label(routine),a0=O)
            self.assertEqual(cpu.read(FP+0x844),OTHER)
            self.assertFalse(any(FP<=a<FP+0x1000 for a,size in cpu.writes[before:]))

    def test_victim_replaced_captor_or_fp_stamp_is_not_written_by_old_cleanup(self):
        for replacement in ('other_link','other_kind','other_fp'):
            for callback in ('victim_cleanup_','victim_update_','victim_physics_'):
                cpu=self.fixture();self.capture(cpu)
                if replacement=='other_link':cpu.write(VFP+0x844,OTHER)
                elif replacement=='other_kind':cpu.write(FP+8,self.own_id^1)
                else:cpu.write(O+0x84,OFP)
                before=len(cpu.writes);cpu.run(self.label(callback),a0=V)
                self.assertFalse(any(VFP<=a<VFP+0x1000 or FP<=a<FP+0x1000 or OFP<=a<OFP+0x1000 for a,size in cpu.writes[before:]))

    def test_victim_interruption_clears_only_owned_links_and_owner_recovers_without_damage(self):
        cpu=self.fixture();self.capture(cpu)
        self.status(cpu,V,0x34)
        self.assertEqual((cpu.read(FP+0x840),cpu.read(VFP+0x844)),(0,0))
        self.assertEqual(cpu.read(VFP+0x193,1),0)
        cpu.run(self.label('hold_main_'),a0=O)
        self.assertEqual(cpu.read(FP+0x24),self.recovery)
        self.assertEqual(cpu.native_damage,[]);self.assertEqual(cpu.stat_damage,[])

    def test_first_zero_is_valid_but_terminal_zero_and_negative_eof_release_safely(self):
        for ending in (0,-1):
            cpu=self.fixture();self.capture(cpu)
            cpu.run(self.label('hold_main_'),a0=O)
            self.assertEqual(cpu.read(FP+0x24),self.hold)
            cpu.float_at(O+0x78,1);cpu.run(self.label('hold_main_'),a0=O)
            cpu.float_at(O+0x78,ending);cpu.run(self.label('hold_main_'),a0=O)
            self.assertEqual(cpu.read(FP+0x24),self.recovery)
            self.assertEqual(cpu.native_damage[-1]['damage'],0);self.assertEqual(cpu.stat_damage,[])
            cpu.run(self.label('start_main_'),a0=O) # recovery's own initial zero
            self.assertEqual(cpu.read(FP+0x24),self.recovery)

    def test_missing_owner_or_changed_reciprocity_releases_only_the_orphan(self):
        for missing in (True,False):
            cpu=self.fixture();self.capture(cpu)
            if missing:cpu.write(0x800466FC,V) # owner no longer belongs to native live list
            else:cpu.write(FP+0x840,OTHER)
            before=len(cpu.writes);cpu.run(self.label('victim_update_'),a0=V)
            self.assertEqual(cpu.read(VFP+0x844),0);self.assertEqual(cpu.native_damage[-1]['damage'],0)
            self.assertEqual(cpu.stat_damage,[]);self.assertEqual(cpu.read(FP+0x95c),HEAVY)
            self.assertFalse(any(FP<=a<FP+0x1000 or OFP<=a<OFP+0x1000 for a,size in cpu.writes[before:]))

    def test_launch_drop_are_consumed_once_and_no_damage_occurs_before_landing(self):
        cpu=self.fixture();self.capture(cpu)
        for frame in (0,1,6,6,24,24,25):cpu.float_at(O+0x78,frame);cpu.run(self.label('hold_main_'),a0=O)
        self.assertEqual(cpu.read(FP+0x17c),2);self.assertEqual(cpu.float_at(FP+0x4c),-85)
        self.assertEqual(cpu.native_damage,[]);self.assertEqual(cpu.stat_damage,[])

    def test_lariat_launch_helpless_landing_cleanup_and_stale_callbacks(self):
        cpu=self.fixture();cpu.run(self.labels['ZangiefLariat.air_'],a0=O)
        self.assertEqual(cpu.read(FP+0x148,1),2)
        for frame in (0,1,5,5,20,44):cpu.float_at(O+0x78,frame);cpu.run(self.labels['ZangiefLariat.main_'],a0=O)
        self.assertEqual(cpu.float_at(FP+0x4c),76);self.assertEqual(len(cpu.events),1)
        self.assertEqual(cpu.events[0][0],'helpless');self.assertEqual(cpu.events[0][2],1)
        cpu.run(self.labels['ZangiefLariat.cleanup_'],a0=O)
        self.assertEqual([cpu.read(FP+o) for o in (0x17c,0x180,0x184)],[0,0,0])
        cpu.write(FP+0x24,0x28);before=len(cpu.writes)
        cpu.run(self.labels['ZangiefLariat.main_'],a0=O)
        cpu.run(self.labels['ZangiefLariat.land_'],a0=O)
        self.assertFalse(any(FP<=a<FP+0x1000 for a,size in cpu.writes[before:]))
        cpu.write(FP+0x24,0xee);cpu.run(self.labels['ZangiefLariat.land_'],a0=O)
        self.assertEqual(cpu.read(FP+0x24),0x3b)

    def test_compiled_native_grab_and_lariat_hit_group_windows_match_saved_pose_contract(self):
        def decode(name):
            pc=self.labels['ZangiefMovesData.'+name];frame=0;events=[]
            for _ in range(40):
                word=self.rom.word(pc);op=word>>26
                if word==0:break
                if op==1:frame+=word&0x03ffffff;pc+=4
                elif op==3:
                    events.append(dict(frame=frame,attack=(word>>23)&7,group=(word>>20)&7,bone=(word>>13)&127,damage=(word>>5)&255,
                        radius=(self.rom.word(pc+4)>>16)/2,air=self.rom.word(pc+12)&1,ground=(self.rom.word(pc+12)>>1)&1,
                        angle=(self.rom.word(pc+12)>>22)&1023));pc+=20
                elif op==6:events.append(dict(frame=frame,clear=True));pc+=4
                elif op==12:pc+=8 # native THROW_DATA pointer
                else:raise AssertionError('Unexpected owned moveset opcode: '+hex(word))
            return events
        grab=[e for e in decode('start_moveset') if 'bone' in e]
        self.assertEqual(len(grab),1);self.assertEqual((grab[0]['frame'],grab[0]['bone'],grab[0]['damage'],grab[0]['angle'],grab[0]['air']),(6,4,0,281,0))
        lariat=decode('lariat_moveset');hits=[e for e in lariat if 'bone' in e]
        self.assertEqual([(e['frame'],e['bone'],e['damage'],e['group']) for e in hits],
                         [(frame,bone,damage,0) for frame,damage in ((8,4),(22,7)) for bone in (6,10,16)])
        self.assertEqual([(e['bone'],e['radius']) for e in hits],[(bone,radius) for _ in range(2) for bone,radius in ((6,235),(10,153),(16,153))])
        self.assertEqual([e['frame'] for e in lariat if e.get('clear')],[0,16,30])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path);p.add_argument('--symbols',type=Path)
    args,remaining=p.parse_known_args()
    if args.rom and args.symbols:CONFIG=args;ZangiefCompiledTests.__unittest_skip__=False
    unittest.main(argv=[sys.argv[0],*remaining])
