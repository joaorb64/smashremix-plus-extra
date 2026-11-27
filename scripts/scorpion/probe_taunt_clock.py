"""Actual inherited TauntBD native body-clock and common terminal callback.

Complements the input probe: this plays the actual25-body resource, while
rumble/audio/model appearance requests remain explicit visual service bounds.
No authoring, prospective resource injection, gameplay physics or input edits.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.source_contract import sha


class Case(A.NativeAirChecks):
    def slot(self,action):return'TAUNT'if action==0xBD else super().slot(action)

    def binding(self,slot,action=None):
        if slot!='TAUNT':return super().binding(slot,action)
        action=0xBD;record=[self.rom.word(0x80128DD8+action*20+i*4)for i in range(5)];index=record[0]>>22;params=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(params+index*12+i*4)for i in range(3)]
        self.assertEqual((index,file,command,flags),(0xA4,0x630,0xF64,0));self.assertEqual(record[1:],[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8])
        binary=bytes(self.table[file].extract('data'))
        self.assertEqual(hashlib.sha256(binary).hexdigest(),'ec966597e237900ed8ff1fefe62b18653ee6e9ea2624f47663976889b3193337')
        return dict(slot=slot,action=action,index=index,file=file,command=command,flags=flags,binary=binary,callbacks=record[1:])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Keep all prior clock observations')
    A.CONFIG=SimpleNamespace(capture=args.capture);Case.setUpClass();case=Case('test_01_actual11_common_parameter_files_flags_and_callbacks');c=case.fixture();rows=[];services=[];error=None;finished=False
    def voice(cpu):services.append(dict(kind='voice_or_sfx',clock=cpu.float_at(A.O+0x78),fgm=cpu.r[4]));cpu.r[2]=0
    def rumble(cpu):case.assertEqual(cpu.r[4],A.FP);services.append(dict(kind='rumble',clock=cpu.float_at(A.O+0x78),id=cpu.r[5],length=cpu.r[6]))
    def model(cpu):case.assertEqual(cpu.r[4],A.O);services.append(dict(kind='model_variant',clock=cpu.float_at(A.O+0x78),joint=cpu.r[5],variant=cpu.r[6]))
    c.traps[0x800269C0]=voice;c.traps[0x800E806C]=rumble;c.traps[0x800E8C70]=model
    try:
        case.load(c,'TAUNT');case.assertEqual(c.float_at(A.O+0x78),0.);rows.append(dict(update=0,resource_clock=0.,status_after=c.read(A.FP+0x24),flag1=c.read(A.FP+0x180)))
        for tick in range(1,241):
            case.advance(c);clock=c.float_at(A.O+0x78);flag=c.read(A.FP+0x180);c.run(0x800D94C4,a0=A.O,limit=250000);status=c.read(A.FP+0x24);rows.append(dict(update=tick,resource_clock=clock,flag1=flag,status_after=status))
            if status!=0xBD:
                case.assertEqual(status,0xA);case.assertEqual(clock,0.);finished=True;break
            case.assertEqual(clock,float(tick))
        case.assertTrue(finished,'Original finite Taunt did not end within bounded240 updates')
        case.assertEqual([(r['clock'],r['joint'],r['variant'])for r in services if r['kind']=='model_variant'],[(20.,16,1),(50.,16,0)])
    except Exception as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),pc=hex(c.pc),ra=hex(c.r[31]),arguments=[hex(c.r[i])for i in range(4,8)])
    result=dict(pass_all=error is None,helper_sha256=sha(__file__),qualified_fixture_sha256=sha(A.__file__),rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(case.package/'source-manifest.json'),actual_file_id=0x630,actual_native_flags=0,actual_body_count=25,rows=rows,services=services,natural_end_update=rows[-1]['update']if finished else None,error=error,source_saved=False,production_changed=False,actual_native_body_resource_and_clock=True,actual_generic_terminal_callback=True,explicit_boundaries=['qualified native descriptor/GC/resource fixture construction','audio allocationNULL/controller/model appearance requests','earlier unrelated SetStatus bookkeeping and resource descriptor boundary','terrain/world/input scheduling not exercised'])
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=result['pass_all'],updates=len(rows),natural_end=result['natural_end_update'],error=error)));raise SystemExit(0 if error is None else 1)


if __name__=='__main__':main()
