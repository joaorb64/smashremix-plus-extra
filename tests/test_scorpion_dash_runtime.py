"""Captured C0 routes, original cubic parser/TransN selector, Size and native physics.

GC DObj/FTParts allocation, animation-resource load, transform-cache refresh,
floor query and status-resource loading are explicit service boundaries. Actual
hidden creation/add/eject, detach, anim locks,16-bit cubic parse/play, native
TransN physics, hit events/Size, real hit reset and finite dispatch execute.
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
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import test_scorpion_attacks_runtime as attacks
import test_scorpion_special_runtime as special
import test_scorpion_combat_runtime as combat
from scripts.scorpion.dash_native_fixture import root_fixture,hidden_transition,detach_transn,TRANS,PARTS,AOBJS,SCRIPT
from scripts.scorpion.dash_layout import FLAGS,DASH,ROOT_SHA
from scripts.scorpion.dash_decode import split_body
from scripts.scorpion.audit_specials import worlds,matrix,transform,joint_cloud
import figatree as FT

CONFIG=None
O,FP,TOP=special.O,special.FP,special.TOP
BODY=0x81008600


@unittest.skipUnless(CONFIG,'Requires captured33-clip dash ROM/inputs')
class ScorpionDashRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        attacks.CONFIG=CONFIG;attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(cls)
        prototype=getattr(CONFIG,'prototype_study',None)
        if prototype:
            folder=Path(prototype);cls.dash=dict(authoring=json.loads((folder/'authoring.json').read_text()),packed_dash_audit=json.loads((folder/'packed-dash-audit.json').read_text()),body_animation_hex=(folder/'body-animation.bin').read_bytes().hex())
            cls.native=(folder/'animations/DASH_ATTACK.bin').read_bytes();start=(int.from_bytes(cls.native[:4],'big')&65535)*4;end=(int.from_bytes(cls.native[4:8],'big')&65535)*4;cls.dash['root_script_hex']=cls.native[start:end].hex()
        else:
            if not cls.manifest.get('own_native_dash'):raise ValueError('Capture predates dash installation')
            cls.dash=json.loads((cls.package/'dash-source.json').read_text());cls.native=(cls.package/'animations/DASH_ATTACK.bin').read_bytes()
        cls.root=bytes.fromhex(cls.dash['root_script_hex']);cls.tracks,actual=split_body(cls.native,bytes.fromhex(cls.dash['body_animation_hex']));cls.boxes=cls.dash['packed_dash_audit']['physical_bounds']
        cls.root_values=FT.simulate16(cls.root,0,41)[0];cls.native_root_trace=[]
        if hashlib.sha256(actual).hexdigest()!=ROOT_SHA:raise ValueError('Captured root script differs')

    def label(self,name,scope='ScorpionDashData'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)
    def fixture(self,*,facing=1,size=1.):return attacks.ScorpionAttackRuntimeTests.fixture(self,0xC0,facing=facing,size=size)
    def actor_size(self,c,size):return special.ScorpionSpecialRuntimeTests.actor_size(self,c,size)

    def root_actor(self,*,facing=1,size=1.):
        c=self.fixture(facing=facing,size=size);actual=self.actor_size(c,size);c.float_at(TOP+0x34,facing*math.pi/2)
        events=root_fixture(self,c,self.main,self.attrs,O=O,FP=FP,TOP=TOP,root_script=self.root)
        c.native_instruction_tail=[];original=c.ordinary
        def trace(pc):
            c.native_instruction_tail.append((hex(pc),hex(c.read(pc,instruction=True))));c.native_instruction_tail[:]=c.native_instruction_tail[-24:];return original(pc)
        c.ordinary=trace
        c.traps[0x800EB648]=lambda cpu:None # FTParts transform-cache refresh, not parser/physics
        hidden_transition(self,c,FP,FLAGS);self.assertEqual(c.read(FP+0x8EC),TRANS)
        detach_transn(self,c,FP,TOP,BODY)
        c.write(TRANS+0x74,0xFEFFFFFF);c.float_at(TRANS+0x7C,0.);c.write(TRANS+0x70,SCRIPT);c.write(TRANS+0x6C,AOBJS)
        return c,events,actual

    def test_compiled_c0_has_new_actual_mixed26_file_but_original_native_callbacks(self):
        action=0x80128DD8+0xC0*20;self.assertEqual([self.rom.word(action+i*4)for i in range(1,5)],[0x800D94C4,0,0x800D8C14,0x800DDF44])
        params=self.labels['Character.SCORPION_param_array']+(self.rom.word(action)>>22)*12
        self.assertEqual([self.rom.word(params+i*4)for i in range(3)],[self.files['SCORPION_ANIM_DASH_ATTACK'],self.label('dash_attack'),FLAGS])
        file=self.table[self.files['SCORPION_ANIM_DASH_ATTACK']];self.assertEqual(bytes(file.extract('data')),self.native)

    def test_actual_hidden_selector_create_reuse_detach_eject_and_anim_lock_clear(self):
        c,events,actual=self.root_actor();self.assertEqual(events,[('gc_allocate',TRANS)])
        self.assertEqual(c.read(FP+0x198),FLAGS);self.assertEqual(c.read(PARTS+0x100),3)
        c.run(0x800EB7F4,a0=FP);self.assertEqual(c.read(PARTS+0x100),0);self.assertEqual(c.read(PARTS+0x200+5,1),0)
        hidden_transition(self,c,FP,FLAGS);self.assertEqual(c.read(TOP+0x10),TRANS);self.assertEqual(c.read(TRANS+0x10),BODY)
        detach_transn(self,c,FP,TOP,BODY);hidden_transition(self,c,FP,1)
        self.assertEqual(c.read(FP+0x8EC),0);self.assertEqual(c.read(TOP+0x10),BODY);self.assertEqual(c.read(BODY+8),0)
        self.assertEqual(events[-1],('gc_eject',TRANS));self.assertEqual(sum(e[0]=='gc_allocate'for e in events),1)

    def test_actual_cubic_parse_and_transn_physics_apply_original_carry_once_both_facings_sizes(self):
        for facing in (-1,1):
            for size in (.5,1.,2.):
                with self.subTest(facing=facing,size=size):
                    c,events,actual=self.root_actor(facing=facing,size=size);total=0.;previous=0.
                    hook=self.labels['Command.translation_multiplier_.apply_ground_z_'];giant=self.rom.word(hook+0x54);poison=self.rom.word(hook+0x6C)
                    self.assertEqual((giant,poison),(0x3C093F19,0x3C093FCC))
                    compensation=special.word_float(((poison if size<1 else giant)&65535)<<16)if size!=1 else 1.
                    translation_table=self.labels['Command.translation_multiplier_.multiplier_table'];translation=c.float_at(translation_table+c.read(FP+0xD,1)*4);self.assertEqual(translation,1.)
                    native_factor=actual[2]*translation*compensation
                    for frame in range(41):
                        
                        try:c.run(0x800E07D4,a0=O)
                        except Exception as exc:raise AssertionError(f'Native animation PC={c.pc:#x}, tail={c.native_instruction_tail}, calls={c.calls[-12:]}: {exc}')from exc
                        value=c.float_at(TRANS+0x24);expected=self.root_values[frame].get(6,0.)
                        self.assertAlmostEqual(value,expected,delta=.003);self.assertAlmostEqual(c.float_at(FP+0x1A4),previous,delta=.003)
                        before=tuple(c.read(TOP+off)for off in (0x1C,0x20,0x24));c.run(0x800D8C14,a0=O)
                        self.assertAlmostEqual(c.float_at(FP+0x60),(value-previous)*native_factor,delta=.004)
                        self.assertAlmostEqual(c.float_at(FP+0x48),(value-previous)*native_factor*facing,delta=.004)
                        self.assertEqual(before,tuple(c.read(TOP+off)for off in (0x1C,0x20,0x24)))
                        self.assertEqual(c.read(BODY+0x14),TOP);self.assertEqual(c.read(TRANS+0x10),0) # never a rendering body parent
                        total+=c.float_at(FP+0x48);self.native_root_trace.append(dict(frame=frame,facing=facing,optional_size=size,actual_top_scale=list(actual),native_translation_multiplier=translation,native_size_compensation=compensation,native_transn_z=value,native_previous_transn_z=c.float_at(FP+0x1A4),native_ground_speed=c.float_at(FP+0x60),native_world_x_velocity=c.float_at(FP+0x48),cumulative_native_velocity_x=total,body_parent=c.read(BODY+0x14),carrier_child=c.read(TRANS+0x10),position_integration_not_executed=True));previous=value
                    self.assertAlmostEqual(total,1136.75*native_factor*facing,delta=.02)

    def test_actual_parser_two_shared_group_volumes_and_every_forearm_palm_vertex(self):
        for facing in (-1,1):
            for size in (.5,1.,2.):
                c=self.fixture(facing=facing,size=size);actual=self.actor_size(c,size);c.float_at(FP+0x868,1);c.write(FP+0x86C,self.label('dash_attack'))
                for frame in range(41):
                    c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O)
                    for index,name in enumerate(('forearm.R','hand.R')):
                        hit=FP+0x294+index*0xC4;active=8<=frame<14;self.assertEqual(bool(c.read(hit)),active)
                        if not active:continue
                        box=self.boxes[name];joint=box['joint_index'];node=c.read(FP+0x8E8+box['engine_joint']*4);self.assertEqual(c.read(hit+0x14),node)
                        self.assertAlmostEqual(c.float_at(hit+0x24),box['radius_native']*size);self.assertEqual(c.read(hit+0x28),45);self.assertEqual((c.read(hit+4),c.read(hit+0x10)),(0,0))
                        if size==1:self.assertEqual(c.read(hit+0xC),10)
                        prefix=matrix((0,facing*math.pi/2,0,700+self.root_values[frame].get(6,0)*actual[2]*facing,300,20,*actual));w=prefix@worlds(self.tracks,frame,self.profile)[joint]
                        cache=0x8100D000+index*0x100;c.write(node+4,O);c.write(node+0x84,cache);c.write(cache+5,1,1)
                        for r in range(4):
                            for col in range(4):c.float_at(cache+0x50+(col*4+r)*4,float(w[r,col]))
                        for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                        c.r[5]=hit+0x44;c.run(0x800EDF24,a0=node);center=np.asarray([c.float_at(hit+0x44+i*4)for i in range(3)])
                        self.assertLessEqual(float(np.linalg.norm(transform(joint_cloud(self.model,self.profile,joint),w)-center,axis=1).max()),c.float_at(hit+0x24))
                    self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in (2,3)))
                    if frame==8:
                        victim=0x8100E000;c.r[4:8]=[FP,0,victim,0];c.write(c.r[29]+0x10,0);c.write(c.r[29]+0x14,0);c.run(0x800E26BC)
                        c.r[4:8]=[FP,0,victim,0];c.run(0x800E26BC)
                        for index in range(2):
                            record=FP+0x294+index*0xC4+0x5C;self.assertEqual([c.read(record+i*8)for i in range(4)],[victim,0,0,0]);self.assertTrue(c.read(record+4)&0x80000000)

    def test_native_dash_completion_and_unchanged_map_delegate_fall_only_without_floor(self):
        c=self.fixture();calls=[];c.traps[0x8013E1C8]=lambda cpu:calls.append('wait')
        for frame in (40.,1.):c.float_at(O+0x78,frame);c.run(0x800D94C4,a0=O);self.assertEqual(calls,[])
        c.float_at(O+0x78,0.);c.run(0x800D94C4,a0=O);self.assertEqual(calls,['wait'])
        for floor in (0,1):
            c=self.fixture();calls=[];c.traps[0x800DDE50]=lambda cpu:cpu.r.__setitem__(2,floor);c.traps[0x8013F9E0]=lambda cpu:calls.append('fall')
            c.run(0x800DDF44,a0=O);self.assertEqual(calls,[]if floor else ['fall'])

    def test_reachable_native_interruption_clears_hits_and_late_special_callbacks_leave_new_fp_exact(self):
        c=self.fixture();c.float_at(FP+0x868,1);c.write(FP+0x86C,self.label('dash_attack'))
        for frame in range(9):c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O)
        self.assertNotEqual(c.read(FP+0x294),0);combat.ScorpionCombatRuntimeTests.landing_status_services(self,c)
        c.r[5]=0x28;c.r[6]=0;c.r[7]=special.float_word(1.);c.write(c.r[29]+0x10,0);c.run(0x800E6F24,a0=O)
        self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))
        before=bytes(c.read(FP+i,1)for i in range(0xC00))
        for scope,name in (('ScorpionSpear','main_'),('ScorpionSpecial','usp_main_'),('ScorpionSpecial','dsp_main_'),('ScorpionAttacks','inactive_main_')):
            c.run(self.label(name,scope),a0=O);self.assertEqual(before,bytes(c.read(FP+i,1)for i in range(0xC00)))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);CONFIG=ap.parse_args();ScorpionDashRuntimeTests.__unittest_skip__=False
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result
    report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful(),fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),native_root_trace=ScorpionDashRuntimeTests.native_root_trace)
    (CONFIG.capture/'dash-runtime-summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if result.wasSuccessful()and not result.skipped else 1)
