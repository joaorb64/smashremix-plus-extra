"""Prospective quiet taunt on own compiled engine:25 native bodies, no new ROM claim.

Resource selection/GC construction/FTParts cache and successful input/Wait
constructors are declared boundaries. Native reset/load/play/parser/predicates
execute. Fresh installed File/parameter/resource/heap/boot proof remains required.
"""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
from types import SimpleNamespace
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_drmundo_motions_runtime as M
from tests import test_drmundo_recovery_runtime as R
from tests import test_drmundo_dash_runtime as D
from scripts.drmundo.taunt_moves import EVENT_WORDS,CALLBACKS
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
EVENT=0x81300000


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Observer(D.DashMips):
    def write(self,address,value,size=4):
        if address==R.FP+0x180 and value==1 and size==4 and hasattr(self,'taunt_flag_writes'):self.taunt_flag_writes.append(dict(pc=hex(self.pc),clock=self.float_at(R.O+0x78)))
        return super().write(address,value,size)


class Case(unittest.TestCase):
    actor_size=M.MundoMotionsCompiledTests.actor_size
    label=M.MundoMotionsCompiledTests.label
    old=M.MundoMotionsCompiledTests.old
    script=M.MundoMotionsCompiledTests.script
    record=M.MundoMotionsCompiledTests.record

    def binding(self,slot):
        if slot!='TAUNT':raise ValueError('Bounded prospective taunt only')
        return dict(index=0xA4,file=None,command=EVENT,flags=1,binary=self.binary,prospective_resource_selection=True)

    def fixture(self,facing=1,factor=1.):
        c=M.ordinary(self,'TAUNT',facing,factor);c.__class__=Observer;c.taunt_flag_writes=[];c.map(EVENT,struct.pack('>3I',*EVENT_WORDS));c.write(R.FP+0x34,60)
        for address,label in((0x800269C0,'FGM'),(0x800E8C70,'donor model'),(0x800E806C,'rumble')):
            def fail(cpu,label=label):self.fail('Quiet script reached '+label)
            c.traps[address]=fail
        return c

    def load(self,c):
        M.load(self,c);c.write(R.FP+0x86C,EVENT);c.float_at(R.FP+0x868,1.);c.run(0x800E02A8,a0=R.O,limit=120000)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing single outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every native prototype attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,body_rows=[],input_rows=[],size_initial_rows=[],source_saved=False);cpu=None
    def save():(out/'native-taunt-probe.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        author=json.loads((a.study_dir/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));build=json.loads((a.capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['rom']);symbols=Path(build['symbols']);binary=(a.study_dir/'animations/TAUNT.bin').read_bytes()
        if not audit['pass_all']or audit['quarter_count']!=241 or audit['hurtbox_rows']!=2651 or audit['source_sha256']!=author['candidate_sha256']or sha(author['candidate'])!=author['candidate_sha256']or hashlib.sha256(binary).hexdigest()!=audit['native_animation_sha256']:raise ValueError('Complete exact same-source taunt geometry required')
        if sha(rom)!=build['rom_sha256']or sha(symbols)!=build['symbols_sha256']:raise ValueError('Immutable own capture required')
        M.CONFIG=SimpleNamespace(rom=rom,symbols=symbols);Case.setUpClass=classmethod(M.MundoMotionsCompiledTests.setUpClass.__func__);Case.setUpClass();case=Case();case.binary=binary;case.tuning=dict(case.tuning,TAUNT=dict(action=0xBD));tracks=decode_tracks(binary,26)
        if len(author['baseline250_RAW'])!=250 or any(sha(case.package/n)!=h for n,h in author['baseline250_RAW'].items()):raise ValueError('Prototype requires exact own qualified250 input capture')
        if[case.rom.word(0x80128DD8+0xBD*20+i*4)for i in range(1,5)]!=list(CALLBACKS):raise ValueError('Measured original BD callbacks differ')
        for facing in(-1,1):
            cpu=case.fixture(facing);case.load(cpu);finishes=[]
            def wait(c):case.assertEqual((c.r[4],c.r[31]),(R.O,0x800D94AC));finishes.append(dict(target='0x8013E1C8',clock=c.float_at(R.O+0x78)))
            cpu.traps[0x8013E1C8]=wait
            for tick in range(61):
                if tick:cpu.run(0x800E07D4,a0=R.O,limit=120000);cpu.run(0x800E02A8,a0=R.O,limit=120000)
                error=max(max(abs(cpu.float_at(M.NODES+i*0x100+off)-value)for off,value in zip(M.TRS,unpack_pose(tracks[i].sample(tick))))for i in range(25));case.assertLess(error,.0001,(facing,tick));case.assertEqual(cpu.read(R.FP+0x8E8+29*4),0);case.assertEqual(cpu.float_at(R.O+0x78),float(tick)if tick<60 else 0.)
                # Initial0 is an initializer observation; main is called after
                # actual animation advancement, matching the measured engine.
                if tick:cpu.run(CALLBACKS[0],a0=R.O,limit=120000)
                case.assertEqual(len(finishes),int(tick==60));case.assertEqual(cpu.read(R.FP+0x180),int(tick==60));result['body_rows'].append(dict(facing=facing,tick=tick,native_clock=cpu.float_at(R.O+0x78),actual25_body_TRS_error=error,flag1=cpu.read(R.FP+0x180),actual_Wait_requests=len(finishes),unused29_DObj_is_NULL=True))
            case.assertEqual(len(cpu.taunt_flag_writes),1);save()
        for facing in(-1,1):
            cpu=case.fixture(facing);cpu.write(R.FP+0x24,0xBD);cpu.write(R.FP+0x180,0);cpu.write(R.FP+0x86C,EVENT);cpu.float_at(R.FP+0x868,1.);cpu.write(R.FP+0x1B4,0x8000,2);cpu.write(R.FP+0x1B8,0x2000,2);requests=[]
            def catch(c):case.assertEqual(c.r[4],R.O);requests.append('catch')
            def guard(c):case.assertEqual((c.r[4],c.r[5]),(R.O,0));requests.append('guard')
            cpu.traps[0x80149BA8]=catch;cpu.traps[0x80148BFC]=guard
            for tick in range(62):
                cpu.float_at(R.O+0x78,float(tick));cpu.run(0x800E02A8,a0=R.O,limit=120000);case.assertEqual(cpu.read(R.FP+0x180),int(tick>=60))
                for label,hold,tap,want in(('none',0,0,[]),('guard',0x2000,0,['guard']),('catch',0x2000,0x8000,['catch'])):
                    requests.clear();cpu.write(R.FP+0x1BC,hold,2);cpu.write(R.FP+0x1BE,tap,2);cpu.run(CALLBACKS[1],a0=R.O,limit=120000);case.assertEqual(requests,want if tick>=60 else[]);result['input_rows'].append(dict(facing=facing,event_clock=tick,flag1=cpu.read(R.FP+0x180),input=label,actual_constructor_requests=list(requests)))
            case.assertEqual(len(cpu.taunt_flag_writes),1);save()
        for facing in(-1,1):
            for factor in(.5,2.):
                cpu=case.fixture(facing,factor);case.load(cpu);error=max(max(abs(cpu.float_at(M.NODES+i*0x100+off)-value)for off,value in zip(M.TRS,unpack_pose(tracks[i].sample(0))))for i in range(25));case.assertLess(error,.0001);result['size_initial_rows'].append(dict(facing=facing,optional_size=factor,actual25_local_TRS_error=error,native_initial_load_only=True,world_size_or_physics_new_claim=False))
        if len(result['body_rows'])!=122 or len(result['input_rows'])!=372 or len(result['size_initial_rows'])!=4:raise ValueError('Actual prospective native proof incomplete')
        result.update(pass_all=True,source_sha256=author['candidate_sha256'],native_payload_sha256=hashlib.sha256(binary).hexdigest(),geometry_sha256=sha(a.audit),rom_sha256=sha(rom),symbols_sha256=sha(symbols),actual_native_ordinary25_reset_load_play=True,quiet_actual_event_parser_and_native_input_predicates=True,actual_finite60_main_requests_Wait=True,new_compiled_File_and_parameters_not_claimed=True,Wait_constructor_and_loaded_Idle_not_executed=True,explicit_boundaries=['Prospective TAUNT file/flag1/quiet12B event selection, not a newly compiled binding','Captured descriptors plus fixture-created25DObj/AObj/FTParts and total60-frame constructor field','Actual native reset/load and all25 native parse/play scripts execute; FTParts graphics cache refresh omitted','Actual shared update/interrupt predicates execute; successful catch/guard and Wait/status constructors are observed service sinks','No new ownership/runtime scratch/voice handles are introduced; interruption/KO/foreign routing remain fresh installed capture gates','No GPU/audio output/world gameplay claim'],live_gameplay_verified=False);save();print(json.dumps(dict(pass_all=True,body_rows=122,input_rows=372,size_initial_rows=4)))
    except BaseException:
        result.update(exception=traceback.format_exc(),error_context=None if cpu is None else dict(pc=hex(cpu.pc),ra=hex(cpu.r[31]),args=list(map(hex,cpu.r[4:8]))));save();raise


if __name__=='__main__':main()
