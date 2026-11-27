"""Bounded own-Mundo screen initializer/player/NULL observations.

Coordinator lease only. Uses captured25 native body descriptors and real
screen setter/Sonic hook/player/callback dispatch. Generic SetStatus resource
construction, color animation and audio output are explicit service boundaries.
No source, rendering, frame-rate, menu art or gameplay change is performed.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback
from pathlib import Path
from types import SimpleNamespace
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests import test_drmundo_motions_runtime as M
from tests import test_drmundo_recovery_runtime as R
from tests import test_drmundo_dash_runtime as D
from scripts.drmundo.probe_motion_status import StatusRom
from scripts.blitz_humanoid.animation import unpack_pose
import model_files as MF
import figatree as FT

CODE_DATA=[(2151220612, 2151220724, 'ab1d9c9250ee6cb4a8594ad86baeabf7d6600fced6a4b8e3a11c2cba4e555342'), (2151222248, 2151222296, '0ab11b0132bf6ceb36be8e3ead63190401accd6e8d0fdd342b7b717365a564f4'), (2151226960, 2151227016, '90786bbf05ebb195cc1813b73bf9cdbd31c37c3f4f319045e977f41c0a19dec3')]
CALLBACK=0x81770000


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(value):return (json.dumps(value,indent=2)+'\n').encode('utf-8')


class MenuRom(StatusRom):
    @staticmethod
    def offset(address):
        if 0x80390000<=address<0x80400000:
            if any(lo<=address<hi for lo,hi,unused in CODE_DATA):return address-0x80288A20
            raise ValueError('Unmapped menu overlay code/data/BSS: '+hex(address))
        return StatusRom.offset(address)


class Case(unittest.TestCase):
    actor_size=M.MundoMotionsCompiledTests.actor_size
    label=M.MundoMotionsCompiledTests.label
    old=M.MundoMotionsCompiledTests.old
    script=M.MundoMotionsCompiledTests.script
    record=M.MundoMotionsCompiledTests.record

    def binding(self,slot):
        index=int(slot[5:]);row=self.menu_rows[index];self.assertIn(index,range(6));resource=self.table[row['file']];binary=bytes(resource.extract('data'))
        return dict(index=index,file=row['file'],command=row['command'],flags=row['flags'],binary=binary)

    def load_menu(self,c,index):
        slot='MENU_'+str(index);status,callback=[self.rom.word(0x80390BE8+index*8+i*4) for i in range(2)]
        self.assertEqual((status,callback),(0x10000+index,0));self.assertEqual(c.read(R.FP+0x20),3);self.assertEqual(c.motion_slot,slot)
        M.load(self,c);row=self.binding(slot);c.write(R.FP+0x9D4,callback)
        c.write(R.FP+0x86C,0 if row['command']==0x80000000 else row['command']);c.float_at(R.FP+0x868,1.);c.run(0x800E02A8,a0=R.O,limit=200000)
        c.menu_loads.append(dict(slot=index,status=status,file=row['file'],flags=row['flags'],event=row['command'],proc_update=callback,actual_demo_descriptor=hex(0x80390BE8+index*8)))

    def fixture(self,index,facing=1):
        c=M.ordinary(self,'MENU_'+str(index),facing);c.write(R.FP+0x20,3);c.write(R.FP+0x34,self.resource_durations[index]);c.menu_loads=[];c.menu_requests=[];c.menu_services=[]
        def status(cpu):
            action=cpu.r[5];i=action-0x10000;self.assertIn(i,range(6));self.assertEqual((cpu.r[4],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(R.O,0,0x3F800000,0))
            saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
            try:self.load_menu(cpu,i)
            finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
            cpu.menu_requests.append(dict(action=action,slot=i,start=0.,speed=1.,preserve=0))
        def color(cpu):self.assertEqual(cpu.r[4],R.O);cpu.menu_services.append(dict(kind='color_animation',clock=cpu.float_at(R.O+0x78)))
        def sound(cpu):cpu.menu_services.append(dict(kind='audio_device',clock=cpu.float_at(R.O+0x78),fgm=cpu.r[4]));cpu.r[2]=0
        c.traps[0x800E6F24]=status;c.traps[0x800E11C8]=color;c.traps[0x800269C0]=sound
        return c


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required; no nested wrapper')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve each lifecycle attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,rows=[],initializer_rows=[],source_saved=False,canonical_changed=False);cpu=None;active=None
    def save():(out/'menu-lifecycle.json').write_bytes(payload(result))
    try:
        capture=a.capture.resolve();build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));source=capture/'source-inputs';manifest=json.loads((source/'source-manifest.json').read_text(encoding='utf-8'))
        qualification=capture/('taunt-qualification.json' if manifest.get('own_taunt') else 'air-qualification.json');q=json.loads(qualification.read_text(encoding='utf-8'));rom=capture/'DrMundo-bonesaw-dosage.z64';symbols=capture/'symbols.log'
        if not q['all_gates_passed'] or sha(rom)!=q['rom_sha256'] or sha(symbols)!=q['symbols_sha256']:raise ValueError('An explicit immutable qualified own capture is required')
        expected_count=253 if manifest.get('own_taunt') else 250;raw=q['raw_captured_input_hashes']
        if len(raw)!=expected_count or any(sha(source/n)!=h for n,h in raw.items()):raise ValueError('Exact captured qualified250 or253 RAW required')
        M.CONFIG=SimpleNamespace(rom=rom,symbols=symbols);Case.setUpClass=classmethod(M.MundoMotionsCompiledTests.setUpClass.__func__);Case.setUpClass();case=Case();case.rom=MenuRom(rom)
        for lo,hi,expected in CODE_DATA:
            case.assertEqual(hashlib.sha256(case.rom.block(lo,hi-lo)).hexdigest(),expected)
        for address in(0x80390580,0x803905F4,0x80390BE4,0x80390C18,0x80391E4C,0x80391E88,0x803929D0,0x803929D8,0x803929DC,0x803929E0):
            with case.assertRaises(ValueError):case.rom.word(address)
        menu=case.rom.word(case.struct+0x68);count=case.rom.word(case.rom.word(case.struct+0x70));case.assertEqual(count,15)
        case.menu_rows=[dict(slot=i,file=case.rom.word(menu+i*12),command=case.rom.word(menu+i*12+4),flags=case.rom.word(menu+i*12+8)) for i in range(15)]
        case.assertEqual(case.menu_rows[3]|{'slot':4},case.menu_rows[4]);menu_raw=case.rom.block(menu,15*12)
        expected={0x80390594:0x0C03820C,0x8039059C:0x0C038472,0x803905A8:0x8DE209D4,0x803905AC:0x50400004,0x803905B4:0x0040F809,0x803905B8:0x8FA40020,0x803905D4:0xAFA00010,0x803905D8:0x24060000}
        for address,word in expected.items():case.assertEqual(case.rom.word(address),word)
        sonic=case.labels['Sonic.handle_select_anim_'];case.assertEqual(case.rom.word(0x803905DC),0x08000000|((sonic>>2)&0x3FFFFFF));case.assertEqual(case.rom.word(0x803905E0),0)
        case.tuning=dict(case.tuning,**{'MENU_'+str(i):dict(action=0x10000+i) for i in range(6)})
        case.resource_durations={}
        fighter=MF.load(source/'main.bin',source/'character.bin',main_int_head=case.profile['donor']['main']['table_head'],main_ext_head=case.profile['donor']['main']['resource_head'],char_int_head=case.profile['donor']['character']['table_head'])
        for index in range(6):
            active=dict(slot=index,phase='resource_header');row=case.menu_rows[index];entry=case.table[row['file']];binary=bytes(entry.extract('data'));decoded=FT.load(fighter,binary,entry.tbl,row['flags']);frames=decoded['frames'];case.assertGreater(frames,1);case.assertLessEqual(frames,360);case.assertEqual(FT.joint_order(fighter,row['flags']),list(range(4,29)))
            case.resource_durations[index]=frames-1
            for facing in (-1,1):
                active.update(phase='actual_screen_initializer',facing=facing);cpu=case.fixture(index,facing);cpu.r[5]=0x10000+index;cpu.run(0x803905CC,a0=R.O,limit=250000)
                case.assertEqual(cpu.read(R.FP+0x24),0x10000+index);case.assertEqual(cpu.read(R.FP+0x9D4),0);case.assertEqual(len(cpu.menu_requests),1)
                result['initializer_rows'].append(dict(slot=index,facing=facing,actual_screen_setter=True,existing_Sonic_hook=hex(sonic),resource_loads=cpu.menu_loads,real_demo_proc_update_is_NULL=True))
            # Five independent payload/event families get complete clocks;
            # slot4 shares exact resource+events+flags with3 and gets actual
            # both-facing initializers above plus three dispatch updates.
            cpu=case.fixture(index);cpu.r[5]=0x10000+index;cpu.run(0x803905CC,a0=R.O,limit=250000);clocks=[];first_zero=None;first=[cpu.float_at(M.NODES+i*0x100+off) for i in range(25) for off in M.TRS]
            for tick in range(0,4 if index==4 else frames+3):
                active.update(phase='actual_screen_body_and_NULL_dispatch',update=tick)
                if tick:cpu.run(0x80390584,a0=R.O,limit=250000)
                clock=cpu.float_at(R.O+0x78);values=[cpu.float_at(M.NODES+i*0x100+off) for i in range(25) for off in M.TRS];case.assertTrue(math.isfinite(clock) and all(math.isfinite(v) for v in values));case.assertEqual(cpu.read(R.FP+0x24),0x10000+index);case.assertEqual(cpu.read(R.FP+0x9D4),0)
                if tick and clock==0 and first_zero is None:first_zero=tick
                clocks.append(dict(update=tick,native_clock=clock,status=cpu.read(R.FP+0x24),proc_update=0,all25_local_TRS=values,maximum_delta_from_initial=max(abs(x-y) for x,y in zip(values,first))))
            result['rows'].append(dict(slot=index,resource_sha256=hashlib.sha256(binary).hexdigest(),resource_frames=frames,resource_loop=decoded['loop'],resource_note=decoded['note'],native_first_zero_update=first_zero,actual25_player_observation_rows=clocks,full_clock_sequence_executed=index!=4,exact_alias_full_clock_bridge_to3=index==4,services=cpu.menu_services,actual_loads=cpu.menu_loads));save()
        active=dict(phase='optional_callback_positive_control');cpu=case.fixture(0);cpu.r[5]=0x10000;cpu.run(0x803905CC,a0=R.O,limit=250000);calls=[];cpu.write(R.FP+0x9D4,CALLBACK)
        def callback(c):case.assertEqual((c.r[4],c.r[31]),(R.O,0x803905BC));calls.append(dict(actor=c.r[4],clock=c.float_at(R.O+0x78),native_RA=hex(c.r[31])))
        cpu.traps[CALLBACK]=callback;cpu.run(0x80390584,a0=R.O,limit=250000);case.assertEqual(len(calls),1)
        case.assertEqual(case.rom.block(menu,15*12),menu_raw)
        if any(sha(source/n)!=h for n,h in raw.items()):raise ValueError('Read-only probe changed captured inputs')
        result.update(pass_all=True,rom_sha256=sha(rom),symbols_sha256=sha(symbols),qualification_sha256=sha(qualification),captured_managed_files=expected_count,source_sha256=manifest['blend_sha256'],helper_sha256=sha(__file__),actual_menu_count=count,all15_original_rows=case.menu_rows,protected9_rows=case.menu_rows[6:],readonly_overlay_blocks=CODE_DATA,unmapped_overlay_boundaries_and_BSS_reject=True,full3_4_alias=True,optional_callback_positive_control=calls,
                      body_scope='All25 actual native nodes are sampled for finite values during real player updates; no source/decoded parity, mesh/contact or rendered visual acceptance claim',
                      explicit_boundaries=['Immutable own qualified capture; no donor timing constants assumed','Bounded constructor-created25 native DObj/AObj/FTParts from actual calibrated5295 descriptors; native format0 reset/load/player execute','Actual screen setter and existing Sonic hook; earlier generic SetStatus bookkeeping/resource/event selection and actual demo NULL descriptor supplied at explicit constructor boundary','Actual screen animation/event/optional callback dispatch executes; color animation and sound device IO are observed services','Five unique complete clocks plus exact3/4 alias and both-facing initializers; no automatic gameplayIdle finish is assumed','No rendered menu/camera/VI/GPU/audio/terrain/scheduler/live gameplay proof'],live_gameplay_verified=False);active=None;save();print(json.dumps(dict(pass_all=True,initializers=len(result['initializer_rows']),menu_families=len(result['rows']),output=str(out/'menu-lifecycle.json'))))
    except BaseException:
        result.update(error=traceback.format_exc(),active_case=active,error_context=None if cpu is None else dict(pc=hex(cpu.pc),ra=hex(cpu.r[31]),args=[hex(v) for v in cpu.r[4:8]]));save();raise


if __name__=='__main__':main()
