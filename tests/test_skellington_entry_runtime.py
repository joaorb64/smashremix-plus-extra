"""Captured native hill-entry ownership/lifecycle and exact resource checks."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_skellington_runtime as original
from scripts.skellington.entry_mips import EntryMips
from scripts.skellington.entry_native_files import FileRom,run as native_files
from scripts.skellington_humanoid.profile import chain
from skellington_mips import STOP

CONFIG=None
ROOT_JOINT=0x81008000;RESOURCE=0x82100000;HEAP=0x82200000;ARENA=0x800465D8


@unittest.skipUnless(CONFIG,'Requires an immutable matched Skellington entry capture')
class SkellingtonEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture=CONFIG.capture.resolve();build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
        rom=Path(build['captured_rom']);labels=capture/'symbols.log'
        original.CONFIG=argparse.Namespace(rom=rom,symbols=labels);original.SkellingtonCompiledTests.setUpClass()
        cls.engine=original.SkellingtonCompiledTests();cls.labels=cls.engine.labels;cls.rom=FileRom(rom);cls.capture=capture;cls.package=capture/'inputs'
        cls.structure=cls.engine.own_struct;cls.own=cls.engine.own_id;cls.table=cls.engine.table
        cls.file6=cls.rom.word(cls.structure+0x14);cls.cell=cls.rom.word(cls.structure+0x3C);cls.prop=bytes(cls.table[cls.file6].extract('data'))
        cls.relocated=bytearray(cls.prop)
        for field in chain(cls.prop,cls.table[cls.file6].tbl):struct.pack_into('>I',cls.relocated,field,RESOURCE+(struct.unpack_from('>I',cls.prop,field)[0]&65535)*4)

    def fixture(self,action=0xE0,frame=0,port=0):
        old=self.engine.fixture(action=action);c=EntryMips(self.rom);c.__dict__.update(old.__dict__);c.fcsr=0
        c.map(self.labels['SkellingtonEntry.cache'],self.rom.block(self.labels['SkellingtonEntry.cache'],128));c.map(RESOURCE,self.relocated);c.map(self.cell,struct.pack('>I',RESOURCE));c.map(ARENA,bytes(16));c.map(HEAP,bytes(0x4000))
        c.write(original.PLAYER+0x8F8,ROOT_JOINT);c.write(ROOT_JOINT+4,original.GOBJ);c.write(original.PLAYER+0xD,port,1)
        c.write(original.PLAYER+0x8E8,original.TOP) # the real native SetAir requires constructor TopN
        for offset,values in ((0x1C,(0,444.75,0)),(0x30,(0,0,0)),(0x40,(1,1,1))):
            for i,v in enumerate(values):c.float_at(ROOT_JOINT+offset+i*4,v)
        c.write(ARENA+4,HEAP);c.write(ARENA+8,HEAP+0x4000);c.write(ARENA+12,HEAP);c.float_at(original.GOBJ+0x78,frame)
        return c

    def test_real_main_dependency_file6_and_separate_animation_menu_bindings(self):
        self.assertEqual(self.prop,(self.package/'entry_hill.bin').read_bytes());self.assertEqual(len(self.prop),251216)
        main=self.table[self.rom.word(self.structure)];deps=[v[0]for v in struct.iter_unpack('>H',main.idx)]
        self.assertEqual(deps[-1],self.file6);self.assertEqual(deps.count(self.file6),1)
        self.assertEqual(self.rom.word(self.labels['Character.entry_script.table']+self.own*4),self.labels['SkellingtonEntry.entry_begin_'])
        menu=self.labels['Character.SKELLINGTON_menu_array'];old_id=self.rom.word(menu+0xA*12)
        self.assertEqual(bytes(self.table[old_id].extract('data')),(self.package/'animations/ENTRY.bin').read_bytes())
        for action in (0xE0,0xE1):
            row=self.labels['Character.SKELLINGTON_action_array']+(action-0xDC)*20;index=(self.rom.word(row)>>16)>>6
            anim=self.rom.word(self.rom.word(self.structure+0x64)+index*12)
            self.assertEqual(bytes(self.table[anim].extract('data')),(self.package/'animations/ENTRY_HILL.bin').read_bytes());self.assertNotEqual(anim,old_id)

    def test_actual_native_recursive_size_load_and_heap_capacity(self):
        native_files(argparse.Namespace(rom=self.capture/'Skellington.z64',symbols=self.capture/'symbols.log',character='SKELLINGTON',require_entry=True,package=self.package,output=self.capture/'entry-native-files.json'))

    def test_complete_native_appear_initializer_resets_each_port_before_native_continuation(self):
        for facing in (-1,1):
            for port in range(4):
                c=self.fixture(action=5,frame=0,port=port);changes=self.engine.boundaries(c)
                # Keep native SetAir, which the older common fixture bounded.
                c.traps.pop(0x800DEEC8,None);c.write(original.PLAYER+0x44,facing);c.write(original.PLAYER+0xEC,73)
                for i,value in enumerate((900.,135.,0.)):c.float_at(original.TOP+0x1C+i*4,value)
                cache=self.labels['SkellingtonEntry.cache']+port*32;c.write(cache+8,1)
                c.run(0x8013DBE0,a0=original.GOBJ,limit=30000)
                self.assertEqual(changes[0][0],0xE0 if facing==1 else 0xE1);self.assertEqual(c.read(cache),original.PLAYER);self.assertEqual(c.read(cache+4),original.GOBJ);self.assertEqual(c.read(cache+8),0)
                self.assertEqual(c.read(original.PLAYER+0xB1C),facing&0xFFFFFFFF);self.assertEqual(c.read(original.PLAYER+0xB20),73)
                self.assertEqual(c.read(original.PLAYER+0x191,1)&0x4F,0x43);self.assertEqual(c.read(original.PLAYER+0x14C),1)

    def test_full_captured_display_fractional_clock_cleanup_and_no_actor_write(self):
        for frame in (0,.4999,.5,20.5,53.5,54,60,float('nan')):
            c=self.fixture(frame=frame);observed=[]
            def display(cpu):
                pointer=cpu.read(ROOT_JOINT+0x50);observed.append(pointer)
                if pointer:
                    expected=RESOURCE+3328+int(math.floor(frame+.5))*4112
                    self.assertEqual(cpu.read(pointer+12),expected)
            c.traps[0x800F293C]=display;before=bytes(c.region(original.PLAYER,0x1000)[0][0x1000:0x2000])
            c.run(self.labels['SkellingtonEntry.display_'],a0=original.GOBJ,limit=40000)
            self.assertEqual(len(observed),1);self.assertEqual(bool(observed[0]),math.isfinite(frame)and 0<=frame<54);self.assertEqual(c.read(ROOT_JOINT+0x50),0)
            self.assertEqual(bytes(c.region(original.PLAYER,0x1000)[0][0x1000:0x2000]),before)

    def test_terminal_interruption_respawn_resource_failure_and_repeat_begin(self):
        c=self.fixture();c.traps[0x800F293C]=lambda cpu:None;draw=self.labels['SkellingtonEntry.display_']
        c.run(draw,a0=original.GOBJ);c.float_at(original.GOBJ+0x78,1);c.run(draw,a0=original.GOBJ);heap=c.read(ARENA+12)
        c.float_at(original.GOBJ+0x78,0);c.run(draw,a0=original.GOBJ);self.assertEqual(c.read(ARENA+12),heap)
        c.r[16]=original.PLAYER;c.r[17]=original.GOBJ;c.run(self.labels['SkellingtonEntry.entry_begin_'],stop_at=0x8013DD68)
        c.run(draw,a0=original.GOBJ);self.assertEqual(c.read(ARENA+12),heap+64)
        for action in (0,1,2,3,5,7,8,9,0xA,0x7F):
            c=self.fixture(action=action,frame=10);c.traps[0x800F293C]=lambda cpu:None;c.run(draw,a0=original.GOBJ);self.assertEqual(c.read(ARENA+12),HEAP);self.assertEqual(c.read(ROOT_JOINT+0x50),0)
        c=self.fixture(frame=10);c.write(self.cell,0);c.traps[0x800F293C]=lambda cpu:None;c.run(draw,a0=original.GOBJ);self.assertEqual(c.read(ARENA+12),HEAP)

    def test_captured_initial_hook_ownership_and_reciprocal_restore_guard(self):
        for pointer in (0x800F293C,self.labels['SkellingtonVisuals.display_'],0x81234560):
            c=self.fixture();c.r[3]=original.PLAYER;c.write(original.GOBJ+0x2C,pointer);c.run(self.labels['SkellingtonEntry.initial_script_'],stop_at=0x800D7F0C)
            self.assertEqual(c.read(original.GOBJ+0x2C),self.labels['SkellingtonEntry.display_']if pointer!=0x81234560 else pointer)
        for replacement in ('owner','FP','root','pointer'):
            c=self.fixture(frame=10);ctx=0x81009000;c.r[5]=RESOURCE;c.r[6]=len(self.prop);c.r[7]=ctx;c.run(self.labels['SkellingtonEntry.prepare_'],a0=original.GOBJ);self.assertEqual(c.r[2],1);old=c.read(ROOT_JOINT+0x50)
            if replacement=='owner':c.write(original.PLAYER+4,original.GOBJ+0x500)
            elif replacement=='FP':c.write(original.GOBJ+0x84,original.PLAYER+0x500)
            elif replacement=='root':c.write(original.PLAYER+0x8F8,ROOT_JOINT+0x100)
            else:c.write(ROOT_JOINT+0x50,old+0x100)
            expected=c.read(ROOT_JOINT+0x50);c.r[5]=ctx;c.run(self.labels['SkellingtonEntry.restore_'],a0=original.GOBJ);self.assertEqual(c.read(ROOT_JOINT+0x50),expected)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);CONFIG=p.parse_args();SkellingtonEntryTests.__unittest_skip__=False
    unittest.main(argv=[__file__],verbosity=2)
