"""Six targeted inherited-main controls at actual Wait8013E1C8.

Reuses the closed250-file inventory/resource evidence. Actual main/hook/end
condition executes; native Wait/status resource loading is the declared sink.
"""
import argparse,json,os,sys,traceback,hashlib
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_drmundo_recovery_runtime as recovery
from tests import test_drmundo_dash_runtime as dash


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease only')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve first callback-only observations')
    out.mkdir(parents=True);result=dict(pass_all=False,rows=[],no_250_inventory_or_resource_decode_repeat=True,source_saved=False);cpu=None
    try:
        ref=args.reference_dir/'reference.json'
        if sha(ref)!='ec4273e5e3e34f74c2e95c157c684654392a0c0e8966f521c597c4cf748e2d73':raise ValueError('Exact first resource/source reference required')
        source=json.loads(ref.read_text(encoding='utf-8'));build=json.loads((args.capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['rom']);symbols=Path(build['symbols'])
        if sha(rom)!=source['rom_sha256']or sha(symbols)!=source['symbols_sha256']:raise ValueError('Immutable own capture changed')
        recovery.CONFIG=dash.CONFIG=SimpleNamespace(rom=rom,symbols=symbols);dash.MundoDashCompiledTests.setUpClass();case=dash.MundoDashCompiledTests();callback=source['native_taunt']['callbacks'][0]
        case.assertEqual(callback,0x800D94C4);case.assertEqual([case.rom.word(a)for a in(0x800D9488,0x800D9494,0x800D94A4)],[0xC4860078,0x4604303E,0x00A0F809])
        for facing in(-1,1):
            for clock in(1.,0.,-1.):
                cpu=case.fixture(facing,1.);cpu.write(recovery.FP+0x24,0xBD);cpu.float_at(recovery.O+0x78,clock);case.assertEqual(cpu.float_at(recovery.TOP+0x78),1.);calls=[]
                def wait(c):
                    case.assertEqual((c.r[4],c.r[31]),(recovery.O,0x800D94AC));calls.append(dict(target=hex(c.pc),return_address=hex(c.r[31]),actor=hex(c.r[4])))
                cpu.traps[0x8013E1C8]=wait;cpu.run(callback,a0=recovery.O,limit=100000);case.assertEqual(len(calls),0 if clock>0 else 1);result['rows'].append(dict(facing=facing,resource_clock=clock,actual_native_main=hex(callback),actual_Wait_requests=calls,Wait_and_status_loading_IO_boundary=True))
        result.update(pass_all=True,reference_sha256=sha(ref),rom_sha256=sha(rom),symbols_sha256=sha(symbols),native_duration_ticks=60,actual_native_clock_le_zero_transition_target='0x8013E1C8',source_authoring_may_retain_original60_ticks=True,move_parser_and_new_source_animation_not_executed=True);print(json.dumps(dict(pass_all=True,controls=len(result['rows']))))
    except BaseException:
        result['error_context']=dict(pc=None if cpu is None else hex(cpu.pc),ra=None if cpu is None else hex(cpu.r[31]));(out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
    finally:(out/'finish-reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
