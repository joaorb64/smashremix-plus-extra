"""Captured quiet menu rows: actual screen setter, body/events and terminal.

Reuse the qualified native25-node allocation/load fixture, not preview matrices.
Earlier unrelated status/GC construction, color animation and audio device IO
are explicit services. The actual menu setter/Sonic hook, body player, event
parser and NULL/positive screen callback branch execute from the captured ROM.
"""
import argparse,hashlib,json,math,os,re,sys,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.probe_menu_native import Case as ObservedCase,MenuRom,CALLBACK,FIXTURE_SHA
from scripts.scorpion.source_contract import sha
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.menu_data import MENU
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

CONFIG=None
ROLE={0:'IDLE',1:'MENU_VICTORY_1',2:'MENU_VICTORY_2',3:'MENU_SELECTED',4:'MENU_SELECTED',5:'MENU_LOSE'}


class MenuNativeChecks(ObservedCase):
    @classmethod
    def setUpClass(cls):
        if sha(A.__file__)!=FIXTURE_SHA:raise ValueError('Qualified full-body native fixture changed')
        A.CONFIG=SimpleNamespace(capture=CONFIG.capture);A.NativeAirChecks.setUpClass.__func__(cls);cls.rom=MenuRom(cls.capture/'ssb64asm_extra.z64')
        expected_clips=58 if cls.manifest.get('own_grounded_entry')else 56
        if not cls.manifest.get('own_menu_presentation')or len(cls.manifest['animations'])!=expected_clips:raise ValueError('Use the exact fresh menu/entry clip inventory')
        cls.menu_proof=json.loads((cls.package/'menu-source.json').read_text(encoding='utf-8'));cls.menu_author=json_record(cls.menu_proof,'authoring');cls.original_menu=json_record(cls.menu_proof,'native_menu')
        cls.menu=cls.rom.word(cls.struct+0x68);cls.menu_count=cls.rom.word(cls.rom.word(cls.struct+0x70))
        if cls.menu_count!=15:raise ValueError('Native menu allocation changed; never write slotF')
        cls.menu_rows=[dict(slot=i,file=cls.rom.word(cls.menu+i*12),event=cls.rom.word(cls.menu+i*12+4),flags=cls.rom.word(cls.menu+i*12+8))for i in range(15)]
        cls.current_input_hashes=json.loads((cls.capture/'source-inputs.json').read_text(encoding='utf-8'));cls.selected_slot=4
        selected=re.findall(r'^\s*select_pose:\s*(\d+)\s*$',(cls.package/'config.yaml').read_text(encoding='utf-8'),re.M)
        if selected!=['4']:raise ValueError('Selected menu config is not unchanged4')
        expected={0x80390594:0x0C03820C,0x8039059C:0x0C038472,0x803905A8:0x8DE209D4,0x803905AC:0x50400004,0x803905B4:0x0040F809,0x803905B8:0x8FA40020,0x803905D4:0xAFA00010,0x803905D8:0x24060000}
        if any(cls.rom.word(a)!=w for a,w in expected.items()):raise ValueError('Captured native menu setter/updater changed')
        sonic=cls.labels['Sonic.handle_select_anim_']
        if cls.rom.word(0x803905DC)!=(0x08000000|((sonic>>2)&0x3FFFFFF))or cls.rom.word(0x803905E0):raise ValueError('Existing native selection hook changed')
        cls.rows=[];cls.actual_bindings={}

    def binding(self,slot,action=None):
        if not slot.startswith('MENU_')or slot in MENU:return super().binding(slot,action)
        index=int(slot[5:]);self.assertIn(index,range(6));self.assertIn(action,(None,0x10000+index));row=self.menu_rows[index];name=ROLE[index];file=self.files['SCORPION_ANIM_'+name]
        self.assertEqual(row['file'],file);self.assertEqual(row['flags'],1);command=self.labels['Scorpion.ScorpionMenuData.quiet'];self.assertEqual(row['event'],command);self.assertEqual(self.rom.word(command),0)
        binary=bytes(self.table[file].extract('data'));self.assertEqual(binary,(self.package/'animations'/f'{name}.bin').read_bytes());self.assertEqual(hashlib.sha256(binary).hexdigest(),self.manifest['animations'][name]['sha256'])
        self.actual_bindings[index]=dict(slot=index,file=file,role=name,event=command,actual_event_words=[0],flags=1,sha256=hashlib.sha256(binary).hexdigest())
        if getattr(self,'poison_unused25',False):
            # Fixture-only copied-header negative control: all real25 body
            # scripts stay exact. The genuine flags1 selector must not read
            # the26th header slot as a body script.
            binary=bytearray(binary);binary[25*4:26*4]=(0x0000FFFF).to_bytes(4,'big');binary=bytes(binary)
        return dict(slot=slot,action=0x10000+index,index=index,file=file,command=command-A.MOTION,flags=1,binary=binary,callbacks=[])

    def test_menu_01_six_rows_alias_ordinary_flags_other_nine_exact(self):
        for i in range(6):self.binding('MENU_'+str(i))
        self.assertEqual(self.menu_rows[3]|{'slot':4},self.menu_rows[4]);original={r['slot']:r for r in self.original_menu['actual_menu_rows']}
        for i in range(6,15):self.assertEqual(self.menu_rows[i],original[i],i)
        self.assertEqual(len(self.actual_bindings),6);self.assertEqual(len(set(r['file']for r in self.actual_bindings.values())),5)
        for slot,row in self.menu_author['all52_original_action_reexports_exact'].items():self.assertEqual(sha(self.package/'animations'/f'{slot}.bin'),row)
        self.rows.append(dict(group='all15_current_rows',rows=self.menu_rows,all52_old_native_bytes_exact=True,selected_slot=4,menu3and4_alias_exact=True,slotF_not_allocated_or_written=True))

    def full(self,index,extra):
        name=ROLE[index];duration=275 if index==0 else 36 if index==5 else 120;loop=index in(0,5);tracks=decode_tracks((self.package/'animations'/f'{name}.bin').read_bytes(),26);c=self.fixture();c.r[5]=0x10000+index;c.run(0x803905CC,a0=A.O,limit=250000)
        self.assertEqual(c.status_requests,[dict(action=0x10000+index,slot='MENU_'+str(index),start=0.,speed=1.,preserve=0)]);rows=[];terminal=None
        for update in range(duration+extra+1):
            if update:c.run(0x80390584,a0=A.O,limit=250000)
            expected_tick=update%duration if loop else min(update,duration)
            # At finite END the native resource clock becomes0, but all25
            # actual body nodes hold the terminal pose through further updates.
            expected_clock=float(update%duration)if loop else float(update)if update<duration else 0.
            self.assertEqual(c.float_at(A.O+0x78),expected_clock,(index,update));self.assertEqual(c.read(A.FP+0x24),0x10000+index);self.assertEqual(c.read(A.FP+0x9D4),0)
            error=0.
            for i in range(25):
                actual=[c.float_at(A.NODES+i*0x100+off)for off in A.TRS];want=unpack_pose(tracks[i].sample(expected_tick));error=max(error,max(abs(a-b)for a,b in zip(actual,want)))
            self.assertLess(error,.0001,(index,update,error));self.assertEqual([r for r in c.menu_services if r['kind']=='sound_IO'],[]);self.assertEqual(c.graphics_requests,[])
            if update==duration:terminal=[c.float_at(A.NODES+i*0x100+off)for i in range(25)for off in A.TRS]
            if not loop and update>duration:self.assertEqual([c.float_at(A.NODES+i*0x100+off)for i in range(25)for off in A.TRS],terminal)
            rows.append(dict(update=update,clock=c.float_at(A.O+0x78),resource_pose_tick=expected_tick,status=c.read(A.FP+0x24),maximum_native_body_trs_error=error))
        self.rows.append(dict(group='actual_screen_full_body',slot=index,role=name,native_duration=duration,loop=loop,body_count=25,clocks=rows,loads=c.menu_loads,sound_requests=[],explicit_audio_device_and_color_services=True))

    def test_menu_02_actual_owned_idle275_loop(self):self.full(0,3)
    def test_menu_03_actual_finite120_three_gestures_and_held_terminal(self):
        for i in(1,2,4):
            with self.subTest(menu_slot=i):self.full(i,3)
    def test_menu_04_actual_lose36_two_loops(self):self.full(5,39)

    def test_menu_05_both_facings_alias_loads_and_native_ordinary_tree(self):
        rows=[]
        for facing in(-1,1):
            for index in range(6):
                self.poison_unused25=True
                try:c=self.fixture(facing);c.r[5]=0x10000+index;c.run(0x803905CC,a0=A.O,limit=250000)
                finally:self.poison_unused25=False
                self.assertEqual(c.read(A.FP+0x9D4),0);self.assertFalse(c.read(A.FP+0x198)&0xC0000000)
                self.assertEqual([c.read(A.FP+0x8E8+(i+4)*4)for i in range(25)],[A.NODES+i*0x100 for i in range(25)])
                self.assertAlmostEqual(c.float_at(A.TOP+0x34),facing*math.pi/2,places=6)
                rows.append(dict(facing=facing,menu_slot=index,clock=c.float_at(A.O+0x78),proc_update=0,ordinary_actual_body_nodes=25,unused_header25_poison_only=True))
        self.rows.append(dict(group='both_facing_native_menu_loads',rows=rows,root_scale_and_stage_physics_not_modified=True))

    def test_menu_06_real_NULL_dispatch_and_positive_callback_branch(self):
        c=self.fixture();c.r[5]=0x10004;c.run(0x803905CC,a0=A.O,limit=250000);self.assertEqual(c.read(A.FP+0x9D4),0);calls=[]
        def callback(cpu):self.assertEqual(cpu.r[4],A.O);calls.append(dict(argument=cpu.r[4],clock=cpu.float_at(A.O+0x78)))
        c.traps[CALLBACK]=callback;c.run(0x80390584,a0=A.O,limit=250000);self.assertEqual(calls,[]);c.write(A.FP+0x9D4,CALLBACK);c.run(0x80390584,a0=A.O,limit=250000);self.assertEqual(len(calls),1)
        self.rows.append(dict(group='actual_optional_callback_positive_control',calls=calls,only_control_replaces_NULL_callback=True))


TESTS=[n for n in MenuNativeChecks.__dict__ if n.startswith('test_menu_')]


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease only')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve previous native evidence')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(MenuNativeChecks(n)for n in TESTS));row=dict(pass_all=result.wasSuccessful()and not result.skipped,checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),helper_sha256=sha(__file__),qualified_full_body_fixture_sha256=sha(A.__file__),rom_sha256=sha(CONFIG.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(CONFIG.capture/'inputs/source-manifest.json'),actual_bindings=getattr(MenuNativeChecks,'actual_bindings',{}),rows=getattr(MenuNativeChecks,'rows',[]),
        explicit_boundaries=['qualified bounded native fighter/GC/descriptor/resource construction','earlier unrelated SetStatus bookkeeping; actual screen setter/existing Sonic hook execute','actual25-node animation/event parser and native NULL callback dispatch execute','color animation/audio device IO excluded; owned END commands must issue zero sound/effect requests','UI/GPU rendering/screen scheduler and live acceptance not claimed'],live_gameplay_verified=False)
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if row['pass_all']else 1)


if __name__=='__main__':main()
