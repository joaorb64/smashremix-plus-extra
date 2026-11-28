"""Matched recovery/throws and captured native ownership/damage regression.

Actual native event parser, catch/pull/hold/F+B selection, capture takeover,
victim transform, release/staling/anger and KO ownership clearing execute.
Status resource loading, joint-world matrix construction, terrain, damage-state
initialization, knockback magnitude and AV/stat storage are explicit boundaries.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_achilles_signatures as kit
from scripts.achilles.recovery_data import RECOVERY,markers,move_data
from scripts.achilles.native_audit import worlds,local,multiply,transform
from scripts.achilles.signature_data import artifact_digest
from scripts.achilles.identity_build_contract import identity_branch
from scripts.blitz_humanoid.profile import target
from blitz_mips import CompiledRom,float_word,word_float,STACK

CONFIG=None
O,FP,V,VFP,ATTR,TOP,VTOP,HAND=kit.O,kit.FP,kit.OTHER,kit.OFP,kit.ATTR,kit.TOP,kit.WTOP,kit.HAND
THIRD,TFP,TTOP,VATTR,CHILD,HEAVY,THROWN=(0x81100000+i*0x1000 for i in range(7))


class AchillesRecoveryDataTests(unittest.TestCase):
    def test_finite_physical_recovery_search_and_native_throw_release_contract(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=r.get('loop',False)),markers=list(markers(s).items())) for s,r in RECOVERY.items()}
        geometry=dict(spear=dict(hitboxes=[dict(center=(0,0,i*100),radius=70) for i in range(4)]),grab=dict(center=(-32,-36,10),radius=102))
        data=move_data(clips,geometry)
        self.assertEqual(len(RECOVERY),9);self.assertEqual(data.count(b'Moveset.HITBOX(16,'),8)
        self.assertIn(b'0,100,281,0,1)',data);self.assertIn(b'dw 0x34,8,45,85,0,45,0',data);self.assertIn(b'dw 0x34,9,45,90,0,45,0',data)
        self.assertEqual(data.count(b'0x5C000001'),1);self.assertEqual(data.count(b'0x5C000002'),1)
        self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'LOOP(',data)
        clips['THROW_B']['markers']=[('RELEASE',17),('END',36)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def test_installed_group_preserves_all32_reviewed_native_clips_and_original_hidden_profile(self):
        package=ROOT/'extra_characters/Achilles';m=json.loads((package/'source-manifest.json').read_text())
        identity=identity_branch(package,m)
        if not m.get('own_recovery_throws'):self.skipTest('Reviewed recovery/throws stage not installed')
        self.assertEqual(len(m['animations']),43 if identity else 41);self.assertEqual(len(m['original_combat_animation_bytes']),32)
        for slot,digest in m['original_combat_animation_bytes'].items():self.assertEqual(hashlib.sha256((package/'animations'/(slot+'.bin')).read_bytes()).hexdigest(),digest)
        for name,digest in m['generated_files'].items():self.assertEqual(artifact_digest(name,(package/name).read_bytes()),digest,name)
        profile=json.loads((package/'profile.json').read_text());self.assertEqual(profile['engine']['hidden_parts'][3],dict(root_engine_id=29,parent_engine_id=4,initialize_matrix=1,joint_kind=0))
        self.assertTrue(m['geometry']['recovery_intended_directions_verified']);self.assertLessEqual(m['geometry']['grab_maximum_outside_native'],0)


@unittest.skipUnless(CONFIG,'Requires matching new captured --rom and --symbols')
class AchillesRecoveryCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        kit.CONFIG=CONFIG;kit.AchillesCompiledTests.setUpClass();base=kit.AchillesCompiledTests
        cls.rom,cls.labels,cls.own_id,cls.package,cls.manifest=base.rom,base.labels,base.own_id,base.package,base.manifest
        if not cls.manifest.get('own_recovery_throws'):raise AssertionError('Capture predates owned recovery/throws')

    def fixture(self):
        c=kit.AchillesCompiledTests.fixture(self);c.map(THIRD,bytes(0x8000));c.matrix_nodes=[];c.damage=[];c.percent=[];c.loader_nodes=[];c.event_resource_boundaries=[]
        c.write(O+4,V);c.write(V+4,THIRD);c.write(THIRD,0x3E8);c.write(THIRD+0x84,TFP);c.write(THIRD+0x74,TTOP)
        c.write(TFP+4,THIRD);c.write(TFP+8,1);c.write(TFP+0xD,2,1);c.write(TFP+0x44,1);c.write(TFP+0x9C8,VATTR)
        profile=json.loads((self.package/'profile.json').read_text());main=(self.package/'main.bin').read_bytes();attr=profile['engine']['attribute_offset']
        native_attr=main[attr:attr+0x348];c.map(ATTR,native_attr);c.map(VATTR,native_attr)
        table=target(main,attr+0x338);c.map(THROWN,main[table:table+12*16]);c.write(ATTR+0x338,THROWN)
        c.write(VFP+0x9C8,VATTR);c.write(VFP+0x8E8,VTOP);c.write(VFP+0x44,-1&0xFFFFFFFF);c.write(VFP+0x2C,50)
        c.write(VTOP+0x10,CHILD);c.write(FP+0x910,HAND);c.write(FP+0x95C,0)
        for actor,fp,top in ((O,FP,TOP),(V,VFP,VTOP),(THIRD,TFP,TTOP)):
            c.write(fp+0x12,9,1)
            for off in (0x40,0x44,0x48):c.float_at(top+off,1.05 if actor==O else 1.)
            c.float_at(top+0x78,1.) # actual DObj.anim_speed; native parser subtracts this
        c.float_at(TOP+0x34,math.pi/2)
        announcer=self.labels['Toggles.entry_announcer_mode'];c.map(announcer,self.rom.block(announcer,8));c.write(announcer+4,2)
        c.map(0x8018CF80,bytes(4))
        def status(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);action=cpu.r[5];frame=cpu.r[6]
            # No actor status loader may receive a substituted hand in slot29.
            if actor==O:
                c.loader_nodes.append(cpu.read(fp+0x95C));self.assertNotEqual(cpu.read(fp+0x95C),HAND)
            old=cpu.read(fp+0xA0C)
            if old:cpu.run(old,a0=actor)
            cpu.run(0x800E8518,a0=actor);cpu.write(fp+0xA0C,0);cpu.write(fp+0x24,action);cpu.write(actor+0x78,frame)
            if action<0xDC:record=0x80128DD8+action*20
            else:record=self.labels['Character.ACHILLES_action_array']+(action-0xDC)*20
            motion=self.rom.word(record)>>22
            for i,off in enumerate((0x9D4,0x9D8,0x9E0,0x9E4),1):cpu.write(fp+off,self.rom.word(record+i*4))
            if actor==O and motion!=0x3FE:
                param=self.labels['Character.ACHILLES_param_array']+motion*12;flags=self.rom.word(param+8)
                cpu.write(FP+0x95C,HEAVY if flags&0x10000000 else 0)
                raw_script=self.rom.word(param+4);script=raw_script
                if raw_script==0x80000000:
                    # Native no-command sentinel; never a readable pointer.
                    script=0;c.event_resource_boundaries.append(dict(action=action,raw=raw_script,format='native no-moveset sentinel'))
                elif raw_script<0x80000000:
                    # Status/animation resource loading is an explicit boundary.
                    # Only inherited Wait/Fall event resources are omitted; every
                    # own recovery/grab/throw event is a captured direct pointer
                    # and still executes the real native interpreter below.
                    if action not in (0xE,0x1D):raise AssertionError('Unexpected unresolved native event resource: '+hex(action))
                    script=0;c.event_resource_boundaries.append(dict(action=action,raw=raw_script,format='inherited Captain mainmotion-file-relative events omitted at declared resource-loader boundary'))
                cpu.write(FP+0x86C,script);cpu.write(FP+0x8AC,script);cpu.float_at(FP+0x868,1.)
                cpu.run(0x800E02A8,a0=O) # actual captured frame0 event interpreter at resource-loader boundary
            if actor==O:
                cpu.r[5]=action;cpu.run(self.labels['AchillesGrabs.on_action_changed_'],a0=FP)
            cpu.statuses.append(action)
        c.traps[0x800E6F24]=status
        def finish(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);cpu.r[5]=0xE if not cpu.read(fp+0x14C) else 0x1D;cpu.r[6]=0;status(cpu)
        c.traps[0x800DEE54]=finish
        c.traps[0x800E0830]=lambda cpu:None # animation loader: exact own moves are parsed explicitly below
        c.traps[0x800E823C]=lambda cpu:None # voice/procDamage service
        c.traps[0x800E806C]=lambda cpu:None # rumble
        c.traps[0x80101500]=lambda cpu:None # native swirl AV
        c.traps[0x800EDF24]=lambda cpu:None # native catch swirl position query only
        c.traps[0x8014A72C]=lambda cpu:None # actual floor surface query during capture entry
        c.traps[0x8014ADB0]=lambda cpu:None # thrown separation terrain
        c.traps[0x800E8A24]=lambda cpu:None # hurt color/state service
        c.traps[0x800E9D78]=lambda cpu:cpu.f.__setitem__(0,float_word(70.)) # native knockback magnitude boundary
        c.traps[0x800E8AAC]=lambda cpu:cpu.r.__setitem__(2,1)
        c.traps[0x800E9814]=lambda cpu:None # native helpless color animation AV
        c.traps[0x80165024]=lambda cpu:None # native public helpless reaction AV
        def matrix(cpu):
            c.matrix_nodes.append(cpu.r[5]);self.assertIn(cpu.r[5],(HAND,HEAVY))
            slot='THROW_F' if c.read(FP+0x24)==0xA9 else 'THROW_B' if c.read(FP+0x24)==0xAA else 'GRAB_PULL'
            tick=max(0,min(RECOVERY[slot]['duration'],c.float_at(O+0x78)))
            world=worlds(profile,(self.package/'animations'/(slot+'.bin')).read_bytes(),tick)[6 if cpu.r[5]==HAND else 25]
            prefix=local([cpu.float_at(TOP+off)for off in (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)])
            world=multiply(prefix,world)
            # Boundary is the real requested joint's decoded saved pose; native
            # RotateScale still applies victim scale/TransN/world position.
            for row in range(4):
                for col in range(4):cpu.float_at(cpu.r[4]+row*16+col*4,world[col][row])
        c.traps[0x800C9A38]=matrix;c.traps[0x800EDA0C]=lambda cpu:None # native matrix->Euler output service
        def damage(cpu):
            self.assertEqual(cpu.read(FP+0x95C),HEAVY)
            c.damage.append(dict(actor=cpu.r[4],damage=cpu.r[6],angle=cpu.read(cpu.r[29]+0x10),lr=cpu.read(cpu.r[29]+0x14)))
            status(cpu)
        c.traps[0x80140EE4]=damage
        def percent(cpu):c.percent.append((cpu.r[4],cpu.r[5]));cpu.write(cpu.r[4]+0x2C,cpu.read(cpu.r[4]+0x2C)+cpu.r[5])
        c.traps[0x800EA248]=percent
        for address in (0x800EAA2C,0x800EA98C,0x800EA614):c.traps[address]=lambda cpu:None # stats/stale storage
        return c

    def label(self,name):return self.labels['AchillesRecovery.'+name]
    def grablabel(self,name):return self.labels['AchillesGrabs.'+name]
    def capture(self,c):
        c.run(0x80149BA8,a0=O);c.float_at(O+0x78,6);c.run(self.grablabel('grab_main_'),a0=O)
        self.assertEqual(c.read(FP+0x83C),self.grablabel('capture_'));c.write(FP+0x830,V)
        c.run(0x80149F04,a0=O);c.r[5]=O;c.run(self.grablabel('capture_'),a0=V)
        self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(V,O));self.assertEqual(c.read(FP+0x95C),HEAVY)
        self.assertEqual(c.read(VFP+0x9E0),self.grablabel('victim_physics_'))

    def test_actual_setair_after_startup_launch_and_floor_loss_commits_actual_jump_byte(self):
        for routine,ga in [('ground_',0),('air_',1)]:
            for max_jumps in (2,5):
                c=self.fixture();c.write(FP+0x14C,ga);c.write(ATTR+0x64,max_jumps)
                for off,value in [(0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)]:c.write(FP+off,value,1)
                c.run(self.label(routine),a0=O);c.run(self.label('main_'),a0=O);self.assertEqual(c.read(FP+0x17C),0)
                c.run(self.label('depart_'),a0=O);self.assertEqual(c.read(FP+0x148,1),max_jumps)
                c.float_at(O+0x78,6);c.run(self.label('main_'),a0=O);self.assertEqual(c.float_at(FP+0x4C),60.)
                self.assertEqual(c.read(FP+0x148,1),max_jumps);c.float_at(FP+0x4C,17.);c.run(self.label('main_'),a0=O);self.assertEqual(c.float_at(FP+0x4C),17.)
                c.run(self.label('land_'),a0=O);self.assertEqual(c.read(FP+0x148,1),0);self.assertEqual(c.read(FP+0x24),0x3B)
                before=len(c.writes)
                for callback in ('main_','depart_','land_','physics_','map_'):c.run(self.label(callback),a0=O)
                self.assertEqual(c.read(FP+0x24),0x3B);self.assertEqual(c.read(FP+0x148,1),0)
                self.assertEqual([c.read(FP+off,1)for off in (0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3])

    def test_real_native_capture_pulled_hold_and_hand_attachment_restore(self):
        c=self.fixture();self.capture(c);self.assertEqual(c.matrix_nodes[-1],HAND)
        c.float_at(O+0x78,12);c.run(self.grablabel('victim_physics_'),a0=V);self.assertEqual(c.read(FP+0x95C),HEAVY)
        c.float_at(O+0x78,-1);c.run(self.grablabel('pull_main_'),a0=O);self.assertEqual(c.read(FP+0x24),0xA8)
        c.run(self.grablabel('victim_physics_'),a0=V);self.assertEqual(c.read(VFP+0x24),0xAC)
        self.assertEqual(c.read(VFP+0x9E0),self.grablabel('victim_physics_'))

    def test_actual_native_helpless_initializer_after_finite_recovery_keeps_jumps_consumed(self):
        c=self.fixture();c.write(FP+0x14C,1);c.run(self.label('air_'),a0=O)
        c.float_at(O+0x78,6);c.run(self.label('main_'),a0=O)
        c.float_at(O+0x78,38);c.run(self.label('main_'),a0=O)
        self.assertEqual(c.read(FP+0x24),0x3A);self.assertEqual(c.read(FP+0x148,1),2)
        c.run(self.label('main_'),a0=O);self.assertEqual(c.read(FP+0x24),0x3A)

    def test_actual_native_victim_offset_uses_full_actor_prefix_and_victim_scale(self):
        profile=json.loads((self.package/'profile.json').read_text())
        for facing in (-1,1):
            for size in (.7,1.,1.3):
                c=self.fixture();self.capture(c);c.write(FP+0x24,0xA9);c.write(VFP+0x24,0xBA);c.float_at(O+0x78,16)
                values=[0.,facing*math.pi/2,0.,1200.,450.,70.,1.05*size,1.05*size,1.05*size]
                for off,value in zip((0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48),values):c.float_at(TOP+off,value)
                child=(40.,120.,-15.);victim_scale=(.9,1.2,.7)
                for i in range(3):c.float_at(CHILD+0x1C+i*4,child[i]);c.float_at(VTOP+0x40+i*4,victim_scale[i])
                c.run(self.grablabel('victim_physics_'),a0=V)
                matrix=multiply(local(values),worlds(profile,(self.package/'animations/THROW_F.bin').read_bytes(),16)[6])
                expected=transform(matrix,tuple(-a*b for a,b in zip(child,victim_scale)))
                for i,value in enumerate(expected):self.assertAlmostEqual(c.float_at(VTOP+0x1C+i*4),value,delta=.0005)
                self.assertEqual(c.read(FP+0x95C),HEAVY)

    def test_native_event_search_window_and_actual_wait_input_select_only_forward_or_back(self):
        c=self.fixture();c.run(0x80149BA8,a0=O)
        for frame in range(1,23):
            c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O)
            self.assertEqual(bool(c.read(FP+0x294)),6<=frame<10)
            if 6<=frame<10:self.assertEqual(c.read(FP+0x29C),10)
        for facing in (-1,1):
            for back in (False,True):
                c=self.fixture();self.capture(c);c.float_at(O+0x78,-1);c.run(self.grablabel('pull_main_'),a0=O)
                c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0xB18,5 if back else 0)
                c.write(FP+0x1C2,(-facing*80)&255,1);c.write(FP+0x1C4,0,1)
                c.run(self.grablabel('wait_interrupt_'),a0=O)
                self.assertEqual(c.read(FP+0x24),0xAA if back else 0xA9)
                self.assertEqual(c.read(VFP+0x24),0xBA)
                self.assertEqual(c.read(VFP+0x9E0),self.grablabel('victim_physics_'));self.assertEqual(c.read(FP+0x95C),HEAVY)

    def test_native_release_once_restored_before_damage_and_terminal_status_for_both_facings(self):
        for slot,action in [('THROW_F',0xA9),('THROW_B',0xAA)]:
            for facing in (-1,1):
                for clock in (RECOVERY[slot]['release'],RECOVERY[slot]['duration']+20,-1,0):
                    c=self.fixture();self.capture(c);c.write(FP+0x44,facing&0xFFFFFFFF);c.float_at(TOP+0x34,facing*math.pi/2);c.write(FP+0x2C,150)
                    c.write(FP+0x1C2,(-facing*80)&255,1);c.r[5]=int(slot=='THROW_F');c.run(0x8014A1E8,a0=O)
                    self.assertEqual(c.read(FP+0x24),action);self.assertEqual(c.read(FP+0x180),0)
                    c.write(FP+0x848,self.labels['AchillesRecoveryData.throw_'+slot[-1].lower()+'_descriptor'])
                    if clock==0:c.write(FP+0x17C,1) # actual terminal0 after a positive callback
                    c.write(FP+0x184,RECOVERY[slot]['direction']);c.float_at(O+0x78,clock)
                    c.run(self.grablabel('throw_main_'),a0=O)
                    expected=math.ceil(RECOVERY[slot]['damage']*1.3-.001)
                    self.assertEqual(c.percent,[(VFP,expected)]);self.assertEqual(c.damage[-1]['damage'],expected)
                    self.assertEqual(c.damage[-1]['lr'],((-facing if slot=='THROW_F' else facing)&0xFFFFFFFF))
                    self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,0));self.assertNotEqual(c.read(FP+0x95C),HAND)
                    c.run(self.grablabel('throw_main_'),a0=O);self.assertEqual(len(c.damage),1)

    def test_real_native_takeover_and_ko_leave_no_damage_or_foreign_pair_writes(self):
        c=self.fixture();self.capture(c);c.write(FP+0x24,0xA9);c.write(FP+0x184,1)
        c.traps[0x8014A6B4]=lambda cpu:None # new non-Achilles owner positioning boundary
        c.r[5]=THIRD;c.run(0x8014A860,a0=V)
        self.assertEqual(c.read(FP+0x840),0);self.assertEqual(c.read(VFP+0x844),THIRD)
        c.float_at(O+0x78,16);c.run(self.grablabel('throw_main_'),a0=O)
        self.assertEqual(c.read(VFP+0x844),THIRD);self.assertEqual(c.damage,[])
        c=self.fixture();self.capture(c);c.run(0x8014AF2C,a0=O)
        self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,0));self.assertEqual(c.damage,[])

    def test_missing_release_event_and_terminal_clock_separate_real_pair_without_damage(self):
        for clock in (-1,34,80):
            c=self.fixture();self.capture(c);c.r[5]=0xA9;c.r[6]=0;c.run(0x800E6F24,a0=O)
            c.run(self.grablabel('throw_main_'),a0=O);self.assertEqual(c.read(FP+0x840),V) # valid initial0
            c.float_at(O+0x78,clock);c.run(self.grablabel('throw_main_'),a0=O)
            self.assertEqual((c.read(FP+0x840),c.read(VFP+0x844)),(0,0));self.assertEqual(c.damage,[])

    def test_joint_restore_never_overwrites_a_replaced_actor_or_slot(self):
        for replace in ('slot','actor'):
            c=self.fixture();self.capture(c)
            def matrix(cpu):
                for row in range(4):
                    for col in range(4):cpu.float_at(cpu.r[4]+row*16+col*4,float(row==col))
                if replace=='slot':cpu.write(FP+0x95C,THROWN)
                else:cpu.write(O+0x84,TFP)
            c.traps[0x800C9A38]=matrix;c.run(self.grablabel('victim_physics_'),a0=V)
            self.assertEqual(c.read(FP+0x95C),THROWN if replace=='slot' else HAND)

    def test_replacement_during_throw_physics_never_aborts_releases_or_changes_new_actor(self):
        for kind in (1,self.own_id):
            c=self.fixture();self.capture(c);c.write(FP+0x24,0xA9);c.write(FP+0x184,1)
            c.write(FP+0x848,self.labels['AchillesRecoveryData.throw_f_descriptor']);c.float_at(O+0x78,16)
            c.write(TFP+8,kind);c.write(TFP+0x24,0xA9);c.write(TFP+0x184,0x12345678);c.write(TFP+0x840,V)
            def replace(cpu):
                for row in range(4):
                    for col in range(4):cpu.float_at(cpu.r[4]+row*16+col*4,float(row==col))
                cpu.write(O+0x84,TFP);cpu.write(TFP+4,O)
            c.traps[0x800C9A38]=replace;region,offset=c.region(TFP,0x1000);before=bytes(region[offset:offset+0x1000])
            c.run(self.grablabel('throw_main_'),a0=O)
            # Replacement itself may set its reciprocal owner, but our old
            # callback must make no other writes, release or status service.
            expected=bytearray(before);struct.pack_into('>I',expected,4,O)
            self.assertEqual(bytes(region[offset:offset+0x1000]),bytes(expected));self.assertEqual(c.damage,[])

    def test_native_throw_and_attachment_code_is_unpatched(self):
        stock=CompiledRom(ROOT/'smashremix/roms/original.z64')
        expected=bytearray(stock.block(0x8014A0C0,0x128))
        # Pinned existing Remix DK-clone extension; all remaining native bytes
        # stay exact. Its source is smashremix/src/dkshared.asm, not this pass.
        struct.pack_into('>II',expected,0xCC,0x08000000|((self.labels['DKShared.cargo_hold_fix_2']>>2)&0x3FFFFFF),0)
        self.assertEqual(self.rom.block(0x8014A0C0,0x128),bytes(expected))
        self.assertEqual(self.rom.block(0x8014A5F0,0xC4),stock.block(0x8014A5F0,0xC4))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--symbols',type=Path,required=True);CONFIG=ap.parse_args()
    AchillesRecoveryCompiledTests.__unittest_skip__=False;unittest.main(argv=[__file__],verbosity=2)
