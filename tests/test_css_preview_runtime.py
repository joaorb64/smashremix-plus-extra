"""Execute captured CSS cache code and native malloc; no emulator/GPU claims.

Set CSS_TEST_ROM and CSS_TEST_SYMBOLS to a matched compiled full-roster build.
The only renderer service is object registration; native malloc/heap reset,
slot searches, recycling, screen callers and selection deferral execute bytes.
"""
import os
from pathlib import Path
import struct
import unittest
from tests.blitz_mips import Mips, Rom, symbols

NONE=0x1C
CSS_ROM=os.environ.get('CSS_TEST_ROM')
CSS_SYMBOLS=os.environ.get('CSS_TEST_SYMBOLS')

class CssRom(Rom):
    def __init__(self,path):
        super().__init__(path)
        instruction=struct.unpack_from('>I',self.data,0x1040)[0]
        assert instruction >> 16 == 0x3C04
        self.source=(instruction & 0xFFFF)<<16
    def offset(self,address):
        if 0x80400000<=address<0x80800000:return self.source+address-0x80400000
        if 0x80000400<=address<0x80084800:return address-0x7FFFF400
        return super().offset(address)

@unittest.skipUnless(CSS_ROM and CSS_SYMBOLS,'Supply captured CSS ROM/symbols')
class CssPreviewRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=CssRom(CSS_ROM)
        cls.labels=symbols(CSS_SYMBOLS)
    def address(self,name):return self.labels['CharacterSelect.'+name]
    def fixture(self,screen=0x10):
        q=Mips(self.rom)
        q.map(0x80000400,self.rom.data[0x1000:0x81000])
        heap=self.labels['custom_heap']
        q.map(0x80400000,self.rom.block(0x80400000,heap-0x80400000))
        q.map(0x800A4AD0,bytes([screen]))
        q.map(0x80110000,bytes(0x30000))
        q.map(0x81000000,bytes(0x30000))
        q.map(0x81100000,bytes(0x20000))
        q.map(0x800D62E0,bytes(0x40))
        for i in range(125):
            q.write(0x80116E10+i*4,0x81000000+i*0x100)
            q.write(0x81000028+i*0x100,0x81010000+i*4)
        for i in range(8):
            slot=self.address('dynamic_css.heap_slot_0')+i*16
            hp=q.read(slot)
            for off,value in [(4,0x80700000+i*0x1000),(8,0x80701000+i*0x1000),(12,0x80700000+i*0x1000)]:q.write(hp+off,value)
            q.write(slot+4,NONE)
            q.write(slot+8,int.from_bytes(bytes([NONE])*4,'big'))
        used=self.address('dynamic_css.slot_used_by_port')
        q.write(used,0xFFFFFFFF);q.write(used+4,0xFFFFFFFF)
        return q
    def slot(self,index):return self.address('dynamic_css.heap_slot_0')+index*16
    def assign(self,q,index,char):
        q.write(self.slot(index)+4,char)
        q.write(0x81010000+char*4,0x80700000+index*0x1000)
    def panel(self,screen,port):
        if screen==0x10:return 0x8013BA88+0xBC*port
        if screen==0x12:return 0x80138558+0xB8*port
        return 0x80138EC0 if screen==0x11 else 0x80137620
    def live(self,q,port,char,screen=0x10):
        panel=self.panel(screen,port)
        obj=0x81100000+port*0x100
        player=0x81110000+port*0x100
        q.write(panel+8,obj);q.write(panel+0x48,char)
        q.write(obj+0x84,player);q.write(player+8,char);q.write(player+0xD,port,1)
        return player
    def execute(self,q,name,char=None):
        q.run(self.address(name),a0=char,limit=30000)
        return q.r[2]
    def protect(self,q,previous,current):
        at=self.address('dynamic_css.slot_used_by_port')
        for i,value in enumerate(previous+current):q.write(at+i,value,1)

    def initialize(self,q):
        for off,value in [(0,0x10000),(4,0x801396D0),(8,0x803903E0),(12,0x8032E4A0)]:q.write(0x800465E8+off,value)
        q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x81100000)
        self.execute(q,'initialize_dynamic_css_')

    def test_01_native_malloc_reserves_all_slots_inside_real_1p_heap_regions(self):
        q=self.fixture(0x11)
        # Read-only crash capture: first large preload (Sonic) started here,
        # after the actual 1P screen setup and twelve original model loads.
        initial=0x8032E4A0;ceiling=0x803903E0
        for off,value in [(0,0x10000),(4,0x801396D0),(8,ceiling),(12,initial)]:q.write(0x800465E8+off,value)
        allocations=[]
        # Object registration is a renderer boundary, not a malloc substitute.
        q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x81100000)
        self.execute(q,'initialize_dynamic_css_')
        for i in range(8):
            hp=q.read(self.slot(i));floor=q.read(hp+4);end=q.read(hp+8)
            self.assertEqual(floor,q.read(hp+12))
            self.assertTrue(initial<=floor<end<=ceiling or self.labels['custom_heap']<=floor<end<=0x80800000)
            allocations.append((floor,end))
        for i,(a,b) in enumerate(allocations):
            for c,d in allocations[:i]:self.assertTrue(b<=c or d<=a)
        sizes=[b-a for a,b in allocations]
        table=self.address('alt_malloc_table')
        count=(self.address('alt_req_list')-table)//4
        largest=sorted(set(q.read(table+i*4) for i in range(12,count)),reverse=True)
        align=lambda x:(x+0x1000+15)&~15
        self.assertEqual(sizes,[align(largest[0])]+[align(largest[1])]*7)
        self.assertEqual(q.read(self.address('dynamic_css.slot_used_by_port')),0xFFFFFFFF)
        info=self.address('expansion_expansion_ram')
        remaining=q.read(0x800465F0)-q.read(0x800465F4)+q.read(info+4)-q.read(info)
        self.assertGreaterEqual(remaining,0x10000,'Keep the native CSS object buffer available')

    def test_02_four_simultaneous_changes_defer_then_retry_without_live_eviction(self):
        q=self.fixture()
        for port in range(4):self.assign(q,port+1,77+port);self.live(q,port,77+port)
        self.protect(q,[1,2,3,4],[1,2,3,4])
        for port in range(3):
            result=self.execute(q,'clear_first_obsolete_heap_slot_',81+port)
            self.assertEqual(result,self.slot(5+port))
            self.assign(q,5+port,81+port);self.live(q,port,81+port)
            q.write(self.address('dynamic_css.curr_slot_used_by_port')+port,5+port,1)
        oldfiles=[q.read(0x81010000+i*4) for i in range(77,84)]
        q.r[5]=3
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',84),80)
        self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',84),0)
        self.assertEqual(oldfiles,[q.read(0x81010000+i*4) for i in range(77,84)])
        self.execute(q,'sync_slot_used_by_port')
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',84),84)
        self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',84),self.slot(1))
        self.assertEqual(q.read(0x81010000+77*4),0)
        for i in range(80,84):self.assertNotEqual(q.read(0x81010000+i*4),0)

    def test_03_1p_and_bonus_preserve_old_model_and_previous_frame(self):
        for screen in (0x11,0x13,0x14):
            with self.subTest(screen=screen):
                q=self.fixture(screen);self.assign(q,1,79);self.live(q,0,79,screen)
                self.protect(q,[1,255,255,255],[1,255,255,255])
                self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',100),self.slot(2))
                self.assertNotEqual(q.read(0x81010000+79*4),0)

    def test_04_live_shared_models_and_variant_aliases_are_protected(self):
        q=self.fixture();self.assign(q,1,79)
        q.write(self.slot(1)+8,80,1)
        self.live(q,0,80);self.live(q,1,79)
        self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',81),self.slot(2))
        q.r[5]=2
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',79),79)
        self.assertNotEqual(q.read(0x81010000+79*4),0)

    def test_05_large_slot_is_exclusive_and_exhaustion_is_non_mutating(self):
        q=self.fixture()
        self.protect(q,[1,2,3,4],[4,5,6,7])
        before=bytes(q.region(self.slot(0),128)[0])
        self.assertEqual(self.execute(q,'find_safe_preview_slot_',79),0)
        self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',79),0)
        self.assertEqual(self.execute(q,'find_safe_preview_slot_',59),self.slot(0))
        self.assertEqual(before,bytes(q.region(self.slot(0),128)[0]))

    def test_06_all_preview_change_callers_defer_before_committing_or_destroying(self):
        for mode,screen,port in [('vs',0x10,3),('1p',0x11,0),('training',0x12,1),('bonus',0x13,0)]:
            with self.subTest(mode=mode):
                q=self.fixture(screen);self.protect(q,[1,2,3,4],[4,5,6,7])
                self.live(q,port,80,screen)
                panel=self.panel(screen,port)
                if mode=='vs':q.r[8]=79;q.r[4]=port;q.r[7]=panel
                elif mode=='training':q.r[6]=79;q.r[3]=panel;q.write(panel+0x80,port)
                else:q.r[2]=79;q.r[3]=panel+0x28
                q.run(self.address('character_change_._'+mode),limit=30000)
                self.assertEqual(q.read(panel+0x48),80)
                self.assertEqual(q.read(panel+8),0x81100000+port*0x100)

    def test_07_non_css_and_none_requests_bypass_preview_capacity(self):
        q=self.fixture(0x1A);self.protect(q,[1,2,3,4],[4,5,6,7])
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',79),79)
        q=self.fixture();self.protect(q,[1,2,3,4],[4,5,6,7])
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',NONE),NONE)
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',0x1B),0x1B)

    def test_08_every_extra_uses_a_fitting_slot_and_loaded_models_are_shared(self):
        for char in [59]+list(range(0x4D,0x69)):
            with self.subTest(char=hex(char)):
                q=self.fixture();self.initialize(q);player=self.live(q,0,char)
                pointer=0x81010000+char*4
                q.r[2]=player;q.r[12]=pointer;q.r[13]=0;q.r[14]=0x100
                q.r[22]=0x81118000;q.write(q.r[22],char)
                q.write(0x800D62F8,123)
                loads=[]
                def loader(cpu):
                    self.assertEqual(cpu.r[4],char)
                    hp=cpu.read(self.address('dynamic_css.alt_heap_pointer'))
                    self.assertNotEqual(hp,0)
                    requested=cpu.read(self.address('alt_malloc_size'))
                    self.assertGreater(requested,0)
                    self.assertLessEqual(requested,cpu.read(hp+8)-cpu.read(hp+4))
                    cpu.write(pointer,cpu.read(hp+4)+0x20)
                    cpu.write(0x800D62F8,138)
                    loads.append(char)
                q.traps[0x800D786C]=loader # Declared native file/DMA loader boundary.
                self.execute(q,'dynamically_load_character_')
                self.assertEqual(loads,[char])
                self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')),0)
                self.assertEqual(q.read(self.address('alt_malloc_size')),0)
                self.assertEqual(q.read(0x800D62F8),123)
                self.assertEqual(q.read(self.address('dynamic_css.curr_slot_used_by_port'),1),0 if char==59 else 1)
                q.r[13]=q.read(pointer)
                self.execute(q,'dynamically_load_character_')
                self.assertEqual(loads,[char])

    def test_09_ready_changes_keep_native_setter_arguments_and_commit_id(self):
        for mode,screen,port,setter in [('vs',0x10,3,0x80136128),('1p',0x11,0,0x80135804),('training',0x12,1,0x80133E30),('bonus',0x13,0,0x8013476C)]:
            with self.subTest(mode=mode):
                q=self.fixture(screen);self.live(q,port,80,screen);self.assign(q,1,79)
                panel=self.panel(screen,port)
                if mode=='vs':q.r[8]=79;q.r[4]=port;q.r[7]=panel
                elif mode=='training':q.r[6]=79;q.r[3]=panel;q.write(panel+0x80,port);q.write(q.r[29]+0x20,port)
                else:q.r[2]=79;q.r[3]=panel+0x28;q.write(q.r[29]+0x18,port)
                drawn=[]
                q.traps[self.address('draw_variant_indicator_')]=lambda cpu:drawn.append((cpu.r[4],cpu.r[5]))
                q.run(self.address('character_change_._'+mode),stop_at=setter,limit=30000)
                self.assertEqual(q.pc,setter)
                self.assertEqual(q.r[4],port)
                self.assertEqual(q.read(panel+0x48),79)
                self.assertEqual(drawn,[(79,port)])

if __name__=='__main__':unittest.main()
