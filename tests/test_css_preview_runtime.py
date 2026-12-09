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
from tests.css_native_files import compiled_fighter_count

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
        cls.fighter_count=compiled_fighter_count(cls.labels)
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
        q.write(0x8003CB30,0)
        # These are real static floats before the native single-player struct,
        # not its actor field. The normalized base only aligns fkind at +0x48.
        if screen in (0x11,0x13,0x14):
            q.write(self.panel(screen,0)+8,0xC4898000 if screen==0x11 else 0x40C90FDB)
        # Only the entry jumps are overlaid here. Native renderer/setter bodies
        # have their own explicit boundary or stop point in each caller test.
        for vram,offset in [(0x80136128,0x1343A8),(0x80135804,0x13DA04),(0x80133E30,0x143410),(0x8013476C,0x14A79C)]:
            q.map(vram,self.rom.data[offset:offset+8])
        if 'CharacterSelect.dynamic_css.cache_ready' in self.labels:
            q.write(self.address('dynamic_css.cache_ready'),1)
        for i in range(self.fighter_count):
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
        q.write(0x81010000+char*4,q.read(q.read(self.slot(index))+4))
    def panel(self,screen,port):
        if screen==0x10:return 0x8013BA88+0xBC*port
        if screen==0x12:return 0x80138558+0xB8*port
        return 0x80138EC0 if screen==0x11 else 0x80137620
    def live(self,q,port,char,screen=0x10):
        panel=self.panel(screen,port)
        obj=0x81100000+port*0x100
        player=0x81110000+port*0x100
        q.write(self.actor_field(screen,port),obj);q.write(panel+0x48,char)
        q.write(obj+0x84,player);q.write(player+8,char);q.write(player+0xD,port,1)
        return player
    def actor_field(self,screen,port=0):
        return self.panel(screen,port)+(8 if screen in(0x10,0x12)else 0x30)
    def execute(self,q,name,char=None):
        if name=='sync_slot_used_by_port':q.write(0x8003CB30,q.read(0x8003CB30)+1)
        q.run(self.address(name),a0=char,limit=30000)
        return q.r[2]
    def protect(self,q,previous,current):
        at=self.address('dynamic_css.slot_used_by_port')
        for i,value in enumerate(previous+current):q.write(at+i,value,1)

    def initialize(self,q):
        for off,value in [(0,0x10000),(4,0x8013C4C0),(8,0x803903E0),(12,0x802459D0)]:q.write(0x800465E8+off,value)
        q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x81100000)
        self.preload_boundary(q)
        self.execute(q,'initialize_dynamic_css_')

    def preload_boundary(self,q):
        def load(cpu):
            char=cpu.r[4];request=cpu.read(self.address('alt_malloc_size'))
            saved=cpu.r.copy();saved_pc=cpu.pc
            cpu.r[5]=16
            cpu.run(0x80004980,a0=request,limit=30000)
            pointer=cpu.r[2]
            cpu.r[:]=saved;cpu.pc=saved_pc
            cpu.write(0x81010000+char*4,pointer)
            cpu.write(0x800D62F8,cpu.read(0x800D62F8)+1)
        q.traps[0x800D786C]=load # File/DMA boundary; allocation runs real native malloc.

    def test_01_native_cache_plus_late_ui_allocations_fit_all_captured_baselines(self):
        # Actual first-native-model cursors in all three live captures. The
        # twelve unused originals are now skipped, not budgeted as live data.
        for screen,initial,floor in [(0x11,0x8023F870,0x801396D0),(0x12,0x8023E8F0,0x80138CC0),(0x10,0x802459D0,0x8013C4C0)]:
            with self.subTest(screen=screen):
                q=self.fixture(screen);ceiling=0x803903E0
                for off,value in [(0,0x10000),(4,floor),(8,ceiling),(12,initial)]:q.write(0x800465E8+off,value)
                q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x81100000)
                self.preload_boundary(q)
                self.execute(q,'initialize_dynamic_css_')
                allocations=[]
                for i in range(6):
                    hp=q.read(self.slot(i));begin=q.read(hp+4);end=q.read(hp+8)
                    if i:self.assertEqual(begin,q.read(hp+12))
                    else:self.assertTrue(begin<q.read(hp+12)<=end)
                    self.assertTrue(initial<=begin<end<=ceiling or self.labels['custom_heap']<=begin<end<=0x80800000)
                    allocations.append((begin,end))
                for i,(a,b) in enumerate(allocations):
                    for c,d in allocations[:i]:self.assertTrue(b<=c or d<=a)
                table=self.address('alt_malloc_table');count=(self.address('alt_req_list')-table)//4
                largest=sorted(set(q.read(table+i*4) for i in range(count)if i not in (8,48)),reverse=True)
                align=lambda x:(x+0x1000+15)&~15
                steps=self.address('dynamic_css.preload_steps')
                permanent=sum(q.read(steps+i*8+4)for i in range(2))
                self.assertEqual([b-a for a,b in allocations],[permanent]+[align(largest[0])]*5)
                # The first revision checked allocation only. Reserve 768 KiB
                # AFTER the cache for controls, portraits and preview objects.
                q.r[5]=16
                q.run(0x80004980,a0=0x60000,limit=30000)
                self.assertNotEqual(q.r[2],0)
                q.r[5]=16
                q.run(0x80004980,a0=0x60000,limit=30000)
                self.assertNotEqual(q.r[2],0)
                # Main-thread context in the live Training freeze: PC80006CF4,
                # a1=FEF0, while neither remaining region could satisfy it.
                q.r[5]=16
                q.run(0x80004980,a0=0xFEF0,limit=30000)
                self.assertNotEqual(q.r[2],0)
                info=self.address('expansion_expansion_ram')
                remaining=q.read(0x800465F0)-q.read(0x800465F4)+q.read(info+4)-q.read(info)
                self.assertGreaterEqual(remaining,0x10000)

    def test_02_four_simultaneous_changes_defer_then_retry_without_live_eviction(self):
        q=self.fixture()
        for port in range(4):self.assign(q,port+1,77+port);self.live(q,port,77+port)
        self.protect(q,[1,2,3,4],[1,2,3,4])
        pending=set(range(4));deferred=0
        for frame in range(4):
            for port in sorted(pending):
                proposed=81+port;old=q.read(self.panel(0x10,port)+0x48)
                q.r[5]=port
                accepted=self.execute(q,'defer_unavailable_preview_',proposed)
                if accepted==old:
                    self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',proposed),0)
                    self.assertNotEqual(q.read(0x81010000+old*4),0)
                    deferred+=1
                    continue
                self.assertEqual(accepted,proposed)
                result=self.execute(q,'clear_first_obsolete_heap_slot_',proposed)
                index=(result-self.slot(0))//16
                self.assertIn(index,range(1,6))
                self.assign(q,index,proposed);self.live(q,port,proposed)
                q.write(self.address('dynamic_css.curr_slot_used_by_port')+port,index,1)
                pending.remove(port)
            if not pending:break
            self.execute(q,'sync_slot_used_by_port')
        self.assertFalse(pending)
        self.assertGreater(deferred,0)
        for port in range(4):
            self.assertEqual(q.read(self.panel(0x10,port)+0x48),81+port)
            self.assertNotEqual(q.read(0x81010000+(81+port)*4),0)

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
        self.assertEqual(self.execute(q,'find_safe_preview_slot_',8),0)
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
                self.assertEqual(q.read(self.actor_field(screen,port)),0x81100000+port*0x100)

    def test_07_non_css_and_none_requests_bypass_preview_capacity(self):
        q=self.fixture(0x1A);self.protect(q,[1,2,3,4],[4,5,6,7])
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',79),79)
        q=self.fixture();self.protect(q,[1,2,3,4],[4,5,6,7])
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',NONE),NONE)
        # Random has a real question-mark fighter model in this repo. It must
        # obey capacity too; NONE alone is a non-model request.
        self.live(q,0,80)
        self.assertEqual(self.execute(q,'defer_unavailable_preview_',0x1B),80)

    def test_08_every_fighter_uses_a_fitting_slot_and_loaded_models_are_shared(self):
        for char in range(self.fighter_count):
            if char==NONE:continue
            with self.subTest(char=hex(char)):
                q=self.fixture();self.initialize(q);player=self.live(q,0,char)
                pointer=0x81010000+char*4
                q.r[2]=player;q.r[12]=pointer;q.r[13]=q.read(pointer);q.r[14]=0x100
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
                self.assertEqual(loads,[]if char in(8,48)else[char])
                self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')),0)
                self.assertEqual(q.read(self.address('alt_malloc_size')),0)
                self.assertEqual(q.read(0x800D62F8),123)
                self.assertEqual(q.read(self.address('dynamic_css.curr_slot_used_by_port'),1),0 if char in(8,48)else 1)
                q.r[13]=q.read(pointer)
                self.execute(q,'dynamically_load_character_')
                self.assertEqual(loads,[]if char in(8,48)else[char])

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
                # These UI updates follow the setter in the real VS wrapper.
                q.write(self.address('render_control_object'),0x81119000)
                q.write(0x81119044,0x81119100)
                q.traps[self.address('update_variant_indicators_')]=lambda cpu:None
                q.traps[self.address('update_stock_icon_and_count_indicators_')]=lambda cpu:None
                calls=[]
                def native_body(cpu):
                    calls.append(cpu.r[4])
                    if mode in('1p','bonus'):cpu.r[29]+=0x20
                q.traps[setter+8]=native_body
                q.run(self.address('character_change_._'+mode),limit=30000)
                self.assertEqual(calls,[])
                self.assertEqual(q.read(panel+0x48),80)
                self.assertEqual(drawn,[(79,port)])
                self.execute(q,'sync_slot_used_by_port')
                self.assertEqual(calls,[port])
                self.assertEqual(q.read(panel+0x48),79)

    def test_10_initial_native_preload_pass_is_sparse_but_live_and_non_css_loads_work(self):
        for screen in (0x10,0x11,0x12,0x13,0x14):
            with self.subTest(screen=screen):
                q=self.fixture(screen);q.write(self.address('dynamic_css.cache_ready'),0)
                calls=[];q.traps[0x800D786C]=lambda cpu:calls.append(cpu.r[4])
                for char in range(12):self.execute(q,'load_character_model_',char)
                self.assertEqual(calls,[])
                q.write(self.address('dynamic_css.cache_ready'),1)
                self.execute(q,'load_character_model_',0)
                self.assertEqual(calls,[0])
                self.assertEqual(q.read(self.address('alt_req_list')),0)
                self.assertEqual(q.read(self.address('alt_malloc_size')),0)
        q=self.fixture(0x1A);q.write(self.address('dynamic_css.cache_ready'),0)
        calls=[];q.traps[0x800D786C]=lambda cpu:calls.append(cpu.r[4])
        self.execute(q,'load_character_model_',0)
        self.assertEqual(calls,[0])

    def test_11_scene_reset_clears_owned_main_aliases_and_preserves_foreign_loads(self):
        q=self.fixture();self.assign(q,1,79);self.assign(q,2,82)
        q.write(self.slot(1)+8,int.from_bytes(bytes([80,81,250,NONE]),'big'))
        q.write(0x81010000+80*4,0x80701040)
        q.write(0x81010000+81*4,0x80200000)
        q.write(self.address('dynamic_css.alt_heap_pointer'),q.read(self.slot(1)))
        q.write(self.address('alt_req_list'),0x1234);q.write(self.address('alt_malloc_size'),0x5678)
        q.write(self.address('dynamic_css.pending_ids'),79)
        self.execute(q,'reset_preview_cache_')
        for char in (79,80,82):self.assertEqual(q.read(0x81010000+char*4),0)
        self.assertEqual(q.read(0x81010000+81*4),0x80200000)
        for i in range(8):
            self.assertEqual(q.read(self.slot(i)+4),NONE)
            self.assertEqual(q.read(self.slot(i)+8),0x1C1C1C1C)
            hp=q.read(self.slot(i))
            self.assertEqual([q.read(hp+off)for off in (4,8,12)],[0,0,0])
        for name in ('dynamic_css.cache_ready','dynamic_css.alt_heap_pointer','alt_req_list','alt_malloc_size'):
            self.assertEqual(q.read(self.address(name)),0)
        self.assertEqual([q.read(self.address('dynamic_css.pending_ids')+i*4)for i in range(4)],[0xFFFFFFFF]*4)
        self.assertEqual(q.read(self.address('dynamic_css.curr_slot_used_by_port')),0xFFFFFFFF)

    def test_12_general_heap_reset_hook_preserves_native_return_and_clears_cache(self):
        q=self.fixture();self.assign(q,1,79)
        q.write(self.address('expansion_expansion_ram'),0x80380000)
        q.write(self.address('expansion_expansion_ram')+4,0x803903E0)
        q.write(self.address('expansion_expansion_ram')+8,0x80700000)
        original_stack=q.r[29];q.r[29]-=0x18
        q.write(q.r[29]+0x14,0x8FFFFFFC)
        q.run(0x80004970,limit=30000)
        self.assertEqual(q.r[29],original_stack)
        self.assertEqual(q.read(self.address('dynamic_css.cache_ready')),0)
        self.assertEqual([q.read(self.address('expansion_expansion_ram')+off)for off in (0,4,8)],[0,0,0])

    def test_13_unselect_releases_ownership_after_render_grace_not_immediately(self):
        q=self.fixture();self.assign(q,1,104);self.live(q,0,104)
        self.protect(q,[1,255,255,255],[1,255,255,255])
        q.write(self.panel(0x10,0)+8,0);q.write(self.panel(0x10,0)+0x48,NONE)
        self.execute(q,'sync_slot_used_by_port')
        self.assertEqual(q.read(self.address('dynamic_css.curr_slot_used_by_port')),0xFFFFFFFF)
        self.assertNotEqual(self.execute(q,'find_safe_preview_slot_',79),self.slot(1))
        self.execute(q,'sync_slot_used_by_port')
        self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',79),self.slot(1))
        self.assertEqual(q.read(0x81010000+104*4),0)

    def test_14_direct_setter_callers_queue_without_destroying_old_preview(self):
        for mode,screen,port,entry in [('vs',0x10,3,0x80136128),('single',0x11,0,0x80135804),('training',0x12,1,0x80133E30),('bonus',0x13,0,0x8013476C)]:
            with self.subTest(mode=mode):
                q=self.fixture(screen);self.assign(q,1,80);self.live(q,port,80,screen)
                self.protect(q,[1,2,3,4],[4,5,255,255])
                panel=self.panel(screen,port);obj=q.read(self.actor_field(screen,port))
                q.write(panel+0x48,79)
                q.run(entry,a0=port,limit=30000)
                self.assertEqual(q.pc,0x8FFFFFFC)
                self.assertEqual(q.read(self.actor_field(screen,port)),obj)
                self.assertEqual(q.read(0x81010000+80*4),0x80701000)
                self.assertEqual(q.read(self.address('dynamic_css.pending_ids')+port*4),79)
                self.assertEqual(q.read(self.address('dynamic_css.pending_screens')+port,1),screen)
                calls=[]
                def native_body(cpu):
                    calls.append(cpu.r[4])
                    if mode in ('single','bonus'):cpu.r[29]+=0x20
                q.traps[entry+8]=native_body # Native rendering/body boundary after real guarded prologue.
                self.execute(q,'sync_slot_used_by_port')
                self.assertEqual(calls,[port])
                self.assertEqual(q.read(self.address('dynamic_css.pending_ids')+port*4),0xFFFFFFFF)

    def test_15_pending_changes_cancel_on_scene_or_target_change(self):
        for changed_scene in (False,True):
            q=self.fixture();self.live(q,0,80)
            q.write(self.address('dynamic_css.pending_ids'),79)
            q.write(self.address('dynamic_css.pending_screens'),0x10 if not changed_scene else 0x12,1)
            self.execute(q,'sync_slot_used_by_port')
            self.assertEqual(q.read(self.address('dynamic_css.pending_ids')),0xFFFFFFFF)

    def test_16_closed_training_slots_and_none_are_not_live_owners(self):
        q=self.fixture(0x12);self.assign(q,1,79);self.live(q,0,79,0x12)
        self.execute(q,'sync_slot_used_by_port')
        curr=self.address('dynamic_css.curr_slot_used_by_port')
        self.assertEqual([q.read(curr+i,1)for i in range(4)],[1,255,255,255])
        for char in (NONE,self.fighter_count,255,0xFFFFFFFF):
            self.assertEqual(self.execute(q,'get_heap_slot_for_char_id_',char),0xFFFFFFFF)
        q=self.fixture(0x11);self.assign(q,1,79);self.live(q,0,79,0x11)
        self.execute(q,'sync_slot_used_by_port')
        self.assertEqual([q.read(curr+i,1)for i in range(4)],[1,255,255,255])

    def test_17_repeated_scene_entries_clear_match_pointers_without_heap_growth(self):
        q=self.fixture()
        ends=[]
        for cycle in range(50):
            self.assign(q,1,79)
            q.write(0x81010000+82*4,0x80280000) # Separate preceding-match load.
            self.execute(q,'reset_preview_cache_')
            for off,value in [(0,0x10000),(4,0x8013C4C0),(8,0x803903E0),(12,0x802459D0)]:q.write(0x800465E8+off,value)
            q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x81100000)
            self.preload_boundary(q)
            self.execute(q,'load_additional_characters_')
            self.assertEqual(q.read(0x81010000+82*4),0)
            self.assertEqual(q.read(self.address('dynamic_css.cache_ready')),1)
            self.assertEqual(q.read(self.address('dynamic_css.curr_slot_used_by_port')),0xFFFFFFFF)
            ends.append(q.read(0x800465F4))
        self.assertEqual(len(set(ends)),1)

    def test_18_z_and_r_cycle_the_entire_bonus_roster_without_allocating(self):
        # Execute the real shared input handler, including token ownership,
        # portrait lookup, repeat timer and wraparound. Only settings UI/audio
        # are service boundaries; no preview renderer is exercised here.
        for screen,ports in [(0x10,range(4)),(0x11,range(1)),(0x12,range(2)),(0x13,range(1))]:
            for port in ports:
                with self.subTest(screen=screen,port=port):
                    q=self.fixture(screen)
                    q.traps[self.labels['Toggles.settings_shortcut']]=lambda cpu:cpu.r.__setitem__(4,0)
                    sounds=[];q.traps[0x800269C0]=lambda cpu:sounds.append(cpu.r[4])
                    indices=self.address('bonus_char_index_vs')
                    q.write(self.address('bonus_char_index_pointer'),indices)
                    roster=self.address('bonus_chars')
                    # This byte table ends at the next aligned label. Ignore
                    # alignment padding (Mario=0 is not a bonus-bookend entry).
                    count=0
                    while q.read(roster+count,1):count+=1
                    # Compare the byte-table extent to both actual compiled wrap
                    # immediates; the installed extra roster can grow.
                    wrap=self.address('check_variant_input_._set_bonus_char')
                    self.assertEqual(q.read(wrap+4)>>16,0x3418) # ori t8,r0,last
                    self.assertEqual(q.read(wrap+8)>>16,0x2F04) # sltiu a0,t8,count
                    self.assertEqual(q.read(wrap+4)&0xFFFF,count-1)
                    self.assertEqual(q.read(wrap+8)&0xFFFF,count)
                    last=self.rom.fighter_id(self.labels['Character.ZANGIEF_character_struct'])
                    self.assertEqual(q.read(roster+count-1,1),last)
                    portrait=q.read(self.address('portrait_id_table_pointer'))
                    panel=self.panel(screen,port)
                    q.write(panel+0x80,port)
                    q.r[3]=panel;q.r[5]=port
                    q.write(q.r[29]+0x10,last)
                    q.write(indices+port,count-1,1)
                    self.assertEqual(q.read(portrait+last,1),q.read(portrait+q.read(roster,1),1))
                    before=[q.read(q.read(self.slot(i))+12)for i in range(6)]
                    for button,step in [(0x2000,-1),(0x0010,1)]:
                        visited=set()
                        for press in range(count*3):
                            old=q.read(indices+port,1)
                            q.write(0x80045228+port*10,button,2)
                            q.write(self.address('variant_cycle_timer')+port*4,0xFFFFFFFF)
                            q.r[24]=button
                            self.execute(q,'check_variant_input_._shared')
                            new=q.read(indices+port,1)
                            self.assertEqual(new,(old+step)%count)
                            visited.add(new)
                        self.assertEqual(visited,set(range(count)))
                    # No token held: Z must not update any bonus index.
                    q.write(panel+0x80,0xFFFFFFFF)
                    old=q.read(indices)
                    self.execute(q,'check_variant_input_._shared')
                    self.assertEqual(q.read(indices),old)
                    self.assertEqual(before,[q.read(q.read(self.slot(i))+12)for i in range(6)])
                    self.assertEqual(len(sounds),count*6)

    def test_19_actual_training_exit_selects_css_before_new_arena_initialization(self):
        # Actual Training match exit (t2=0), not the CSS back button. Audio
        # services are boundaries. The task manager's destruction/render loop
        # is not simulated: execute its separate heap/CSS entry hooks afterward.
        for port in range(4):
            for temporary_owner in (-1,port):
                with self.subTest(port=port,temporary_owner=temporary_owner):
                    q=self.fixture(0x36)
                    start=0x80190600;offset=start-0x800797E0
                    q.map(start,self.rom.data[offset:offset+0xD0])
                    q.map(0x800A4AD0,bytes(0x40))
                    q.write(0x800A4AD0,0x36,1)
                    q.write(0x800A4AE3,port if temporary_owner<0 else (port+1)%4,1)
                    q.write(self.labels['Training.owner_player_port'],temporary_owner)
                    q.write(self.labels['Training.action_control_object'],0x81118000)
                    q.write(self.labels['Training.spam_practice_.timer'],75)
                    q.write(self.labels['Training.reset_counter'],7)
                    q.write(self.labels['Training.advance_frame_.freeze'],1)
                    for audio in (0x80020A74,0x80020D58,0x80020B38):
                        q.traps[audio]=lambda cpu:cpu.r.__setitem__(2,0)
                    stack=q.r[29];q.r[29]-=0x20
                    q.write(q.r[29]+0x1C,0x8FFFFFFC)
                    q.r[10]=0
                    q.run(0x80190668,limit=30000)
                    self.assertEqual(q.r[29],stack)
                    self.assertEqual(q.read(0x800A4AD0,1),0x12)
                    self.assertEqual(q.read(0x800A4AD1,1),0x36)
                    self.assertEqual(q.read(0x800A4AE3,1),port)
                    self.assertEqual(q.read(self.labels['Training.owner_player_port']),0xFFFFFFFF)
                    for name in ('Training.action_control_object','Training.spam_practice_.timer','Training.reset_counter','Training.advance_frame_.freeze'):
                        self.assertEqual(q.read(self.labels[name]),0)
                    q.write(0x81010000+104*4,0x80280000) # Previous match's Main.
                    q.r[29]-=0x18;q.write(q.r[29]+0x14,0x8FFFFFFC)
                    q.run(0x80004970,limit=30000)
                    self.assertEqual(q.read(self.address('dynamic_css.cache_ready')),0)
                    for off,value in [(0,0x10000),(4,0x80138CC0),(8,0x803903E0),(12,0x8023E8F0)]:q.write(0x800465E8+off,value)
                    q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x81100000)
                    self.preload_boundary(q)
                    self.execute(q,'load_additional_characters_')
                    self.assertEqual(q.read(0x81010000+104*4),0)
                    self.assertEqual(q.read(self.address('dynamic_css.cache_ready')),1)

    def test_20_non_css_constructor_loads_complete_files_without_touching_preview_state(self):
        for screen in (1,0x0E,0x15,0x16,0x17,0x1A,0x1E,0x30,0x34,0x35,0x36,0x77):
            for char in (2,79,104):
                with self.subTest(screen=screen,char=char):
                    q=self.fixture(screen);player=self.live(q,0,char)
                    pointer=0x81010000+char*4
                    q.r[2]=player;q.r[12]=pointer;q.r[13]=0;q.r[14]=0x100
                    q.write(self.address('dynamic_css.alt_heap_pointer'),0x81118000)
                    before=q.read(self.address('dynamic_css.curr_slot_used_by_port'))
                    calls=[]
                    def full_files(cpu):
                        calls.append(cpu.r[4])
                        self.assertEqual(cpu.read(self.address('alt_req_list')),0)
                        self.assertEqual(cpu.read(self.address('alt_malloc_size')),0)
                        self.assertEqual(cpu.read(self.address('dynamic_css.alt_heap_pointer')),0x81118000)
                        cpu.write(pointer,0x80280000)
                    q.traps[0x800D786C]=full_files # Explicit full native File/DMA boundary.
                    self.execute(q,'dynamically_load_character_')
                    self.assertEqual(calls,[char])
                    self.assertEqual(q.read(self.address('dynamic_css.curr_slot_used_by_port')),before)
                    self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')),0x81118000)
                    self.assertEqual(q.r[13],0x80280000)

    def test_21_compiled_model_dependency_closures_fit_actual_malloc_budgets(self):
        from tests.css_native_files import compiled_file_table
        table=compiled_file_table(self.rom)
        for fighter in range(self.fighter_count):
            if fighter==28:continue
            with self.subTest(fighter=fighter):
                data=self.rom.word(0x80116E10+fighter*4)
                main=self.rom.word(data)
                alternate=self.rom.word(self.address('alt_req_table')+fighter*4)
                visited=set()
                def size(file_id):
                    if file_id in visited:return 0
                    visited.add(file_id)
                    entry=table[file_id];payload=entry.data
                    n=struct.unpack_from('>I',payload,4)[0]if payload[:4]==b'vpk0'else len(payload)
                    req=entry.idx
                    if file_id==main and alternate:req=self.rom.data[alternate:alternate+len(req)]
                    return ((n+15)&~15)+sum(size(i[0])for i in struct.iter_unpack('>H',req))
                needed=size(main)
                budget=self.rom.word(self.address('alt_malloc_table')+fighter*4)+0x1000
                self.assertLessEqual(needed,budget)

    def test_22_simultaneous_original_extra_requests_dispatch_once_per_frame_fairly(self):
        for order in [(0,1),(1,0),(0,1,2,3),(3,2,1,0)]:
            with self.subTest(order=order):
                q=self.fixture()
                for index,char in enumerate((2,104,79,102),1):self.assign(q,index,char)
                calls=[]
                def native_body(cpu):
                    port=cpu.r[4]
                    char=cpu.read(self.panel(0x10,port)+0x48)
                    calls.append((cpu.read(0x8003CB30),port,char))
                    self.live(cpu,port,char)
                q.traps[0x80136130]=native_body # Full native graphics constructor is a boundary.
                targets=(104,2,79,102)
                for port in order:
                    self.live(q,port,80+port)
                    q.write(self.panel(0x10,port)+0x48,targets[port])
                    q.run(0x80136128,a0=port,limit=30000)
                self.assertEqual(calls,[])
                for frame in range(len(order)):
                    self.execute(q,'sync_slot_used_by_port')
                    self.assertEqual(len(calls),frame+1)
                    q.run(self.address('sync_slot_used_by_port'),limit=30000)
                    self.assertEqual(len(calls),frame+1) # Duplicate update cannot age history/rebuild twice.
                    self.assertEqual(q.read(self.address('dynamic_css.dispatching_preview')),0)
                self.assertEqual({port for _,port,_ in calls},set(order))
                self.assertEqual(len({frame for frame,_,_ in calls}),len(order))
                for _,port,char in calls:self.assertEqual(char,targets[port])

    def test_23_permanent_shared_family_is_loaded_once_and_never_recycled(self):
        q=self.fixture();self.initialize(q)
        self.assertEqual(self.execute(q,'get_heap_slot_for_char_id_',8),0)
        self.assertEqual(self.execute(q,'get_heap_slot_for_char_id_',48),0)
        hp=q.read(self.slot(0));floor=q.read(hp+4);ceiling=q.read(hp+8)
        for char in(8,48):self.assertTrue(floor<=q.read(0x81010000+char*4)<ceiling)
        self.assertEqual(self.execute(q,'preview_can_load_',8),1)
        self.assertEqual(self.execute(q,'preview_can_load_',48),1)
        self.assertEqual(self.execute(q,'clear_first_obsolete_heap_slot_',8),0)
        self.assertNotEqual(self.execute(q,'clear_first_obsolete_heap_slot_',79),self.slot(0))

    def test_24_unselected_single_player_without_actor_does_not_call_native_null_path(self):
        for screen,entry in [(0x11,0x80135804),(0x13,0x8013476C)]:
            with self.subTest(screen=screen):
                q=self.fixture(screen);panel=self.panel(screen,0)
                q.write(self.actor_field(screen),0);q.write(panel+0x48,NONE)
                calls=[];q.traps[entry+8]=lambda cpu:calls.append(True)
                q.run(entry,a0=3,limit=30000)
                self.execute(q,'sync_slot_used_by_port')
                self.assertEqual(calls,[])
                self.assertEqual(q.read(self.address('dynamic_css.pending_ids')),0xFFFFFFFF)

    def test_25_single_panel_queue_preserves_the_actual_controller_argument(self):
        for screen,entry in [(0x11,0x80135804),(0x13,0x8013476C)]:
            for controller in range(4):
                with self.subTest(screen=screen,controller=controller):
                    q=self.fixture(screen);self.assign(q,1,79)
                    player=self.live(q,0,80,screen);q.write(player+0xD,controller,1)
                    panel=self.panel(screen,0);q.write(panel+0x48,79)
                    calls=[]
                    def native_body(cpu):
                        calls.append(cpu.r[4]);cpu.r[29]+=0x20
                    q.traps[entry+8]=native_body
                    q.run(entry,a0=controller,limit=30000)
                    self.assertEqual(q.read(panel+0x48),80)
                    self.execute(q,'sync_slot_used_by_port')
                    self.assertEqual(calls,[controller])
                    self.assertEqual(q.read(panel+0x48),79)

    def test_26_native_relocation_shares_permanent_models_and_preserves_both_player_orders(self):
        from tests.css_native_files import NativePreviewFiles
        for order in[(104,2,79,102),(2,104,102,79)]:
            with self.subTest(order=order):
                f=NativePreviewFiles(self.rom,self.labels);f.initialize();q=f.cpu
                def roots(char):
                    data=q.read(0x80116E10+char*4)
                    return f.main(char),q.read(q.read(data+0x34))
                self.assertNotEqual(f.main(8),f.main(48))
                self.assertEqual(roots(8)[1],roots(48)[1])
                retained={8:roots(8),48:roots(48)}
                count=q.read(0x800D62F8)
                for port,char in enumerate(order):
                    self.assertNotEqual(f.load(char,port),0)
                    retained[char]=roots(char)
                    for owner,expected in retained.items():self.assertEqual(roots(owner),expected)
                    self.assertEqual(q.read(0x800D62F8),count)
                    self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')),0)
                self.assertGreater(len(f.dma_reads),0)
                self.assertGreater(len(f.decompressions),0)

    def test_27_native_story_fallback_publishes_complete_moveset_and_model_roots(self):
        from tests.css_native_files import NativePreviewFiles
        for char in range(self.fighter_count):
            if char in(27,28):continue # Random resolves before a match; NONE has no actor.
            with self.subTest(char=char):
                f=NativePreviewFiles(self.rom,self.labels,0x34);q=f.cpu
                self.assertNotEqual(f.load(char,0),0)
                data=q.read(0x80116E10+char*4)
                # Native metal/polygon variants can declare no primary motion
                # file. Require every declared main/submotion and model root.
                for file_field,cell_field in((4,0x2C),(8,0x30),(12,0x34)):
                    if q.read(data+file_field):
                        cell=q.read(data+cell_field)
                        self.assertNotEqual(cell,0)
                        self.assertNotEqual(q.read(cell),0)
                self.assertEqual(q.read(self.address('alt_req_list')),0)
                self.assertEqual(q.read(self.address('alt_malloc_size')),0)
                self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')),0)

    def test_28_every_fighter_relocates_inside_its_actual_slot_with_dk_still_live(self):
        from tests.css_native_files import NativePreviewFiles
        f=NativePreviewFiles(self.rom,self.labels);f.initialize();q=f.cpu
        dk=f.load(2,1)
        data=q.read(0x80116E10+2*4);dk_model=q.read(q.read(data+0x34))
        for char in range(self.fighter_count):
            if char in(2,28):continue
            with self.subTest(char=char):
                q.write(0x8013BA88+8,0) # Graphics destruction is an explicit boundary.
                main=f.load(char,0)
                q.run(self.address('get_heap_slot_for_char_id_'),a0=char,limit=30000)
                self.assertIn(q.r[2],range(6))
                hp=q.read(self.slot(q.r[2]));floor=q.read(hp+4);ceiling=q.read(hp+8)
                self.assertTrue(floor<=main<ceiling)
                current=q.read(0x80116E10+char*4)
                model=q.read(q.read(current+0x34))
                self.assertTrue(floor<=model<ceiling)
                self.assertLessEqual(q.read(hp+12),ceiling)
                self.assertEqual(f.main(2),dk)
                self.assertEqual(q.read(q.read(data+0x34)),dk_model)

    def test_29_actual_single_player_setter_never_touches_null_actor_on_empty_selection(self):
        q=self.fixture(0x11)
        # Map the complete actual native setter, rather than stopping at its
        # entry/prologue. With NONE + no actor, its unguarded native body writes
        # through NULL before any rendering service can be called.
        q.map(0x80135804,self.rom.data[0x13DA04:0x13DA04+0xB8])
        panel=self.panel(0x11,0);q.write(self.actor_field(0x11),0);q.write(panel+0x48,NONE)
        q.run(0x80135804,a0=0,limit=30000)
        self.execute(q,'sync_slot_used_by_port')
        self.assertEqual(q.read(self.actor_field(0x11)),0)
        self.assertEqual(q.read(panel+0x48),NONE)
        self.assertEqual(q.read(self.address('dynamic_css.pending_ids')),0xFFFFFFFF)

    def test_30_single_player_actor_fields_do_not_alias_static_matrix_constants(self):
        for screen,entry in[(0x11,0x80135804),(0x13,0x8013476C),(0x14,0x8013476C)]:
            with self.subTest(screen=screen):
                q=self.fixture(screen);self.assign(q,1,80);self.live(q,0,80,screen)
                panel=self.panel(screen,0)
                static=q.read(panel+8)
                self.execute(q,'sync_slot_used_by_port')
                curr=self.address('dynamic_css.curr_slot_used_by_port')
                self.assertEqual(q.read(curr,1),1)
                self.protect(q,[255]*4,[255]*4)
                self.assertNotEqual(self.execute(q,'find_safe_preview_slot_',79),self.slot(1))
                q.write(panel+0x48,79)
                q.run(entry,a0=3,limit=30000)
                self.assertEqual(q.read(panel+0x48),80)
                self.assertEqual(q.read(self.address('pending_preview_baselines')),80)
                self.assertEqual(q.read(panel+8),static)

    def test_31_training_tracks_live_human_models_on_every_physical_port(self):
        for port in range(4):
            with self.subTest(port=port):
                q=self.fixture(0x12);self.assign(q,1,80);self.live(q,port,80,0x12)
                self.execute(q,'sync_slot_used_by_port')
                curr=self.address('dynamic_css.curr_slot_used_by_port')
                self.assertEqual(q.read(curr+port,1),1)
                self.protect(q,[255]*4,[255]*4)
                self.assertNotEqual(self.execute(q,'find_safe_preview_slot_',79),self.slot(1))
                panel=self.panel(0x12,port);q.write(panel+0x48,79)
                q.run(0x80133E30,a0=port,limit=30000)
                self.assertEqual(q.read(self.address('dynamic_css.pending_ids')+4*port),79)
                self.assertEqual(q.read(panel+0x48),80)

    def test_32_queued_selection_refreshes_its_committed_name_on_every_css(self):
        cases=[(0x10,3,0x80136128,0x80136300),(0x11,0,0x80135804,0x801358C4),
               (0x12,2,0x80133E30,0x80133EE0),(0x13,0,0x8013476C,0x801347F8),
               (0x14,0,0x8013476C,0x801347F8)]
        for screen,port,setter,refresh in cases:
            with self.subTest(screen=screen):
                q=self.fixture(screen);self.assign(q,1,80);self.live(q,port,80,screen)
                panel=self.panel(screen,port)
                q.write(panel+(0x10 if screen in (0x10,0x12) else 0x34),0x81130000)
                seen=[]
                def label(cpu):seen.append((cpu.r[4],cpu.read(panel+0x48)))
                q.traps[refresh]=label
                def native(cpu):
                    actor=cpu.read(self.actor_field(screen,port))
                    cpu.write(cpu.read(actor+0x84)+8,cpu.read(panel+0x48))
                    if screen not in (0x10,0x12):cpu.r[29]+=0x20
                q.traps[setter+8]=native
                for kind in (34,104,79,34):
                    q.write(panel+0x48,kind)
                    q.run(setter,a0=port,limit=30000)
                    before=len(seen)
                    self.execute(q,'sync_slot_used_by_port')
                    self.assertEqual(seen[before:],[(port,kind)])
                    self.assertEqual(q.read(self.address('dynamic_css.pending_ids')+4*port),0xFFFFFFFF)

if __name__=='__main__':unittest.main()
