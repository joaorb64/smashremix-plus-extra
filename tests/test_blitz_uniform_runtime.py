"""Execute the assembled team selector with real relocated uniform tables."""
from __future__ import annotations
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import yaml

from tests.blitz_mips import Mips, STOP, float_word
from scripts.blitz_humanoid.profile import chain,target

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Blitz'
CODE,HEADER,MODEL=0x80400000,0x80500000,0x80200000
ACTOR,ACTOR2=0x81000000,0x81010000
FIGHTER_ID=0x4D


class FixtureRom:
    def block(self,address,length):
        raise ValueError(f'Unmapped synthetic address {address:#x}')


class BlitzUniformRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata=json.loads((PACKAGE/'uniforms.json').read_text())
        cls.raw=(PACKAGE/'uniforms.bin').read_bytes()
        loaded=bytearray(cls.raw)
        for field in chain(cls.raw,4):struct.pack_into('>I',loaded,field,HEADER+target(cls.raw,field))
        for field in chain(cls.raw,0x1C):struct.pack_into('>I',loaded,field,MODEL+target(cls.raw,field))
        cls.loaded=bytes(loaded)
        addition=yaml.safe_load((PACKAGE/'additions/uniforms.yaml').read_text())['blitz-per-actor-uniforms']
        own='\n'.join(addition['line'])
        gengar='\n'.join(('lli t9, Character.id.GENGAR','bne t2, t9, pc() + 16','nop',
                          'j Gengar.Presentation.render_update_','nop'))
        with tempfile.TemporaryDirectory(prefix='blitz-uniform-runtime-') as directory:
            folder=Path(directory)
            registers=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
            source=Path(os.path.relpath(PACKAGE/'BlitzUniforms.asm',folder)).as_posix()
            fixture=folder/'uniforms.asm'
            fixture.write_text(f'''arch n64.cpu
endian msb
include "{registers}"
scope Character {{
 scope id {{
  constant BLITZ({FIGHTER_ID})
  constant GENGAR({FIGHTER_ID+1})
 }}
}}
scope BlitzSpecial {{
 constant NSP_GROUND(0xE4)
}}
scope BlitzModelData {{
 constant HAND_STRUCT_OFFSET(0x928)
}}
origin 0
base {CODE}
j BlitzUniforms.update_
nop
j BlitzUniforms.render_update_
nop
j dispatch_blitz_only
nop
j dispatch_both
nop
j dispatch_gengar_first
nop
dispatch_blitz_only:
lw t2, 0x0008(s8)
{own}
j other_fighter
nop
dispatch_both:
lw t2, 0x0008(s8)
{own}
{gengar}
j other_fighter
nop
dispatch_gengar_first:
lw t2, 0x0008(s8)
{gengar}
{own}
j other_fighter
nop
other_fighter:
lli v0, 0x700
jr t1
nop
scope Gengar {{
 scope Presentation {{
  scope render_update_: {{
   lli v0, 0x600
   jr t1
   nop
  }}
 }}
}}
scope CharEnvColor {{
 scope override_env_color_ {{
 _return:
 jr t1
 nop
 }}
}}
include "{source}"
''')
            output=folder/'uniforms.bin'
            result=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(output),str(fixture)],
                                  capture_output=True,text=True,timeout=15)
            if result.returncode:raise AssertionError(result.stdout+result.stderr)
            cls.patch=output.read_bytes()

    def actor(self,cpu,base,costume=0,action=0xA,frame=0):
        cpu.map(base,bytes(0x10000))
        cpu.write(base+8,FIGHTER_ID);cpu.write(base+0x10,costume,1)
        cpu.write(base+0x24,action);cpu.write(base+4,base+0x1000)
        cpu.write(base+0x9C8,base+0x2000)
        cpu.write(base+0x2000+self.metadata['constants']['ATTRIBUTES_DEPENDENCY'],HEADER)
        cpu.write(base+0x1078,float_word(frame))
        for index,joint in enumerate(self.metadata['joints']):
            offset=struct.unpack_from('>H',self.raw,0x20+index*2)[0]
            dobj=base+0x3000+index*0x100
            cpu.write(base+offset,dobj);cpu.write(dobj+0x50,0x80000000+index*4)

    def machine(self,costume=0):
        cpu=Mips(FixtureRom());cpu.map(CODE,self.patch);cpu.map(HEADER,self.loaded)
        self.actor(cpu,ACTOR,costume);self.actor(cpu,ACTOR2,3)
        cpu.writes.clear();cpu.reads.clear()
        return cpu

    def pointers(self,cpu,actor=ACTOR):
        return [cpu.read(actor+0x3000+index*0x100+0x50) for index,_ in enumerate(self.metadata['joints'])]

    def expected(self,costume,held=False):
        return [HEADER+self.metadata['variants'][f'{costume}:held' if held and joint==12 else f'{costume}:{joint}']
                for joint in self.metadata['joints']]

    def update(self,cpu,actor=ACTOR):
        cpu.writes.clear();cpu.run(CODE,a0=actor)

    def test_every_costume_changes_exactly_its_actor_dobjs(self):
        for costume in range(4):
            cpu=self.machine(costume);self.update(cpu)
            self.assertEqual(self.pointers(cpu),self.expected(costume))
            self.assertEqual(set(cpu.writes),{(ACTOR+0x3000+index*0x100+0x50,4)
                                             for index in range(len(self.metadata['joints']))})

    def test_invalid_costume_falls_back_to_bears_and_two_actors_are_independent(self):
        cpu=self.machine(255);immutable=bytes(cpu.region(HEADER,len(self.loaded))[0])
        self.update(cpu);self.assertEqual(self.pointers(cpu),self.expected(0))
        first=self.pointers(cpu)
        self.update(cpu,ACTOR2);self.assertEqual(self.pointers(cpu,ACTOR2),self.expected(3))
        self.assertEqual(self.pointers(cpu),first)
        self.assertEqual(bytes(cpu.region(HEADER,len(self.loaded))[0]),immutable)

    def test_ground_air_held_ball_uses_selected_uniform_and_interrupts_reset(self):
        for costume in range(4):
            for action in (0xE4,0xE5):
                for frame in (-1,0,1.99,2,6,11.99,12,20):
                    cpu=self.machine(costume);cpu.write(ACTOR+0x24,action);cpu.write(ACTOR+0x1078,float_word(frame))
                    self.update(cpu)
                    self.assertEqual(self.pointers(cpu),self.expected(costume,2<=frame<12),(costume,action,frame))
                    cpu.write(ACTOR+0x24,0xA);self.update(cpu)
                    self.assertEqual(self.pointers(cpu),self.expected(costume))

    def test_missing_or_wrong_residency_and_other_fighter_make_no_writes(self):
        for case in ('other','no_attributes','no_header','unaligned','below_ram','above_ram','end_of_ram','magic','version','costume_count','joint_count','stride','table','short','large','overflow'):
            cpu=self.machine()
            if case=='other':cpu.write(ACTOR+8,FIGHTER_ID+1)
            elif case=='no_attributes':cpu.write(ACTOR+0x9C8,0)
            elif case in ('no_header','unaligned','below_ram','above_ram','end_of_ram'):
                pointer={'no_header':0,'unaligned':HEADER+1,'below_ram':0x7FFFFFFC,'above_ram':0x80800000,'end_of_ram':0x807FFFF0}[case]
                cpu.write(ACTOR+0x2348,pointer)
            else:
                offset,value={'magic':(0,0),'version':(8,2),'costume_count':(12,5),'joint_count':(16,0),
                    'stride':(24,0),'table':(4,HEADER+0x44),'short':(20,0x13C),
                    'large':(20,0x3FFFC),'overflow':(20,0x7FFFFF00)}[case]
                cpu.write(HEADER+offset,value)
            before=self.pointers(cpu);self.update(cpu)
            self.assertEqual(cpu.writes,[],case);self.assertEqual(self.pointers(cpu),before,case)

    def test_null_actor_and_missing_geometry_joint_are_safe(self):
        cpu=self.machine();self.update(cpu,0);self.assertEqual(cpu.writes,[])
        offset=struct.unpack_from('>H',self.raw,0x20)[0];cpu.write(ACTOR+offset,0)
        self.update(cpu)
        self.assertEqual(len(cpu.writes),len(self.metadata['joints'])-1)

    def test_render_wrapper_preserves_integer_fpu_and_condition_state(self):
        cpu=self.machine(2)
        for register in range(1,32):
            if register!=29:cpu.r[register]=0x12000000+register
        cpu.r[9]=STOP;cpu.r[30]=ACTOR;cpu.r[31]=STOP
        cpu.f=[0x3F000000+index for index in range(32)];cpu.condition=True
        expected=cpu.r[:];fpu=cpu.f[:]
        cpu.run(CODE+8)
        self.assertEqual(cpu.r,expected);self.assertEqual(cpu.f,fpu);self.assertTrue(cpu.condition)
        self.assertEqual(self.pointers(cpu),self.expected(2))

    def test_assembled_addition_preserves_optional_gengar_and_other_dispatch(self):
        # Assemble the actual package addition, including its pc-relative
        # branch/delay slots, before and after the optional existing hook.
        for entry in (CODE+16,CODE+24,CODE+32):
            for identity in (FIGHTER_ID,FIGHTER_ID+1,FIGHTER_ID+2):
                cpu=self.machine(1);before=self.pointers(cpu)
                cpu.write(ACTOR+8,identity);cpu.r[30]=ACTOR;cpu.r[9]=STOP
                cpu.writes.clear();cpu.run(entry)
                if identity==FIGHTER_ID:
                    self.assertEqual(self.pointers(cpu),self.expected(1))
                else:
                    self.assertEqual(self.pointers(cpu),before)
                    self.assertEqual(cpu.r[2],0x600 if identity==FIGHTER_ID+1 and entry!=CODE+16 else 0x700)


if __name__=='__main__':unittest.main()
