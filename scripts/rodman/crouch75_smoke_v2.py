"""Bounded actual75/23-File smoke before full captured9; no promotion."""
import argparse
import os
from pathlib import Path
import sys
import traceback
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.rodman import crouch75_contract as C
from scripts.rodman.crouch75_compiled import CapturedCrouch75
from scripts.rodman.crouch75_player_v2 import CapturedCrouch75Player
from scripts.rodman import crouch_native_checks_v2 as CHECK
from scripts.rodman import tilt_capture_checks as TILT
from scripts.rodman.kit_native_fixture import fault_context

SCOPE=dict(actual_resources=23,tilt_constructor_rows=12,crouch_rows=236,hand_own11_rows=7)


class Case(unittest.TestCase):
    def __init__(self,player,clouds):
        super().__init__();self.player=player;self.context=player.context;self.clouds=clouds;self.rows=[];self.cpu=None
    def fixture(self,*args,**kwargs):
        self.cpu=self.player.fixture(*args,**kwargs);return self.cpu


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='rodman-actual75-short-captured-smoke-v1',pass_bounded_smoke=False,
        full_native9_qualified=False,groups={},GPU_or_live_gameplay_verified=False)
    case=None
    def save():(a.output/'native-crouch75-smoke.json').write_bytes(C.encode(result))
    try:
        ctx=CapturedCrouch75(a.capture);player=CapturedCrouch75Player(ctx);profile=ctx.profile
        f=MF.load(ctx.package/'main.bin',ctx.package/'character.bin',main_int_head=profile['donor']['main']['table_head'],
            main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        hi=f.details['hi'];g,_=MF.decode_model(f,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        if len(g.tris)!=1992:raise ValueError('Actual photographed actor geometry required')
        clouds={}
        for tri in g.tris:
            for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        clouds={j:np.asarray(sorted(v),float)for j,v in clouds.items()};case=Case(player,clouds)
        result.update(rom_sha256=ctx.build['rom_sha256'],symbols_sha256=ctx.build['symbols_sha256'],
            source75_RAW=ctx.build['source75_RAW'],all23_actual_resources=ctx.resource_rows)
        for name,fn,count in [('tilt_constructors',TILT.constructors,12),
                ('crouch',lambda c:CHECK.crouch_constructor_input_body_end(c,True),236),
                ('hand_own11',lambda c:CHECK.source_hand_and_own11(c,True),7)]:
            case.rows=[];result['groups'][name]=case.rows;fn(case)
            if len(case.rows)!=count:raise ValueError('Actual same-capture short scope incomplete: '+name)
            save()
        result.update(pass_bounded_smoke=True,actual_scope=SCOPE,helper_sha256=C.sha(__file__),
            reader_sha256=C.sha(ROOT/'scripts/rodman/crouch75_compiled.py'),
            player_sha256=C.sha(ROOT/'scripts/rodman/crouch75_player_v2.py'),
            native_checks_sha256=C.sha(ROOT/'scripts/rodman/crouch_native_checks_v2.py'),
            boundary='Actual compiled75 short resource/constructor/crouch/own11 controls only; no full9/old34/heap/boot/GPU qualification')
        save();print(C.encode(dict(pass_bounded_smoke=True,actual_scope=SCOPE)).decode(),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc()
        if case is not None and case.cpu is not None:result['native_error_context']=getattr(case.cpu,'actual_fault_context',None)or fault_context(case.cpu,'actual75 short smoke')
        (a.output/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');save();raise


if __name__=='__main__':main()
