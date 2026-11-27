"""Prospective same-v3 native Dash->Run request and actual no-tween reset/load/play.

Resource selection/allocation and DObj/AObj construction are explicit prototype
boundaries. Native SetStatus's descriptor reset/FigaTree load block, all25 native
parsers/players, initializer and input/window logic execute from the own ROM.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_drmundo_recovery_runtime as native
from tests import test_drmundo_dash_runtime as dash
from tests.blitz_mips import float_word,word_float
from scripts.drmundo.probe_motion_reference import MotionRom
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
NODES,AOBJS,PARTS,SCRIPT,ARRAY,COMMON,DESC=0x81008000,0x81100000,0x81110000,0x81200000,0x81210000,0x81220000,0x81221000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


class StatusRom(MotionRom):
    @staticmethod
    def offset(address):
        if 0x8000BD1C<=address<0x8000BD54 or 0x8003DDD0<=address<0x8003DDD4:return address-0x7FFFF400
        if 0x800C86E8<=address<0x800C88AC or 0x800D5E80<=address<0x800D5E84:return address-0x80084620
        return MotionRom.offset(address)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(capture,study,output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    if output.exists():raise FileExistsError('Preserve prior native attempts')
    output.mkdir(parents=True);result=dict(pass_all=False,rows=[])
    def save():(output/'native-status.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['rom']);symbols=Path(build['symbols'])
        author=json.loads((study/'authoring.json').read_text())
        if sha(rom)!=build['rom_sha256']or sha(symbols)!=build['symbols_sha256']or sha(Path(author['candidate']))!=author['candidate_sha256']:raise ValueError('Exact own capture/source required')
        native.CONFIG=dash.CONFIG=SimpleNamespace(rom=rom,symbols=symbols);dash.MundoDashCompiledTests.setUpClass();case=dash.MundoDashCompiledTests();case.rom=StatusRom(rom)
        if any(sha(case.package/n)!=h for n,h in author['baseline231_files'].items()):raise ValueError('Use exact own231 captured source inputs')
        profile=case.profile;binary=(study/'animations/RUN.bin').read_bytes();run=decode_tracks(binary,26);old=decode_tracks((study/'animations/DASH.bin').read_bytes(),26)
        model=(case.package/'character.bin').read_bytes();start=profile['descriptor']['high_offset'];desc=model[start:start+27*44]
        if int.from_bytes(desc[26*44:26*44+4],'big')!=18:raise ValueError('Actual26 descriptor/sentinel required')
        case.assertEqual(case.rom.word(0x800E6F9C),0xAE2B0024)
        case.assertEqual(case.rom.word(0x8000BD30),0xA0400005)
        case.assertEqual(case.rom.word(0x8013EF40),0xC4620070)
        result.update(rom_sha256=sha(rom),source_sha256=author['candidate_sha256'],new_run_payload_sha256=sha(study/'animations/RUN.bin'),old_dash_payload_sha256=sha(study/'animations/DASH.bin'))
        children={}
        for j in profile['joints'][:25]:children.setdefault(j['parent'],[]).append(j['index'])
        for facing in(-1,1):
            for poison in(False,True):
                for frame,stick in((15.,80),(15.99,80),(16.,49),(16.,50),(16.5,80),(16.999,80),(17.,80)):
                    active=dict(facing=facing,poison_old_pose=poison,frame=frame,stick_forward=stick);result['active']=active;save()
                    c=case.fixture(facing,1.);c.rom=case.rom;c.write(FP+0x24,0xF);c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1)
                    for i in range(30):c.write(FP+0x8E8+i*4,0)
                    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.)
                    c.map(AOBJS,bytes(25*10*0x24));c.map(PARTS,bytes(25*0x80));c.map(SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32));c.map(DESC,desc)
                    c.map(0x80130100,case.rom.block(0x80130100,0x74));c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1);c.write(FP+0x9CC,ARRAY);c.write(FP+0x198,1);c.write(FP+0x86C,0);c.float_at(FP+0x868,1.)
                    for i in range(26):c.write(ARRAY+i*4,SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
                    for i,j in enumerate(profile['joints'][:25]):
                        node=NODES+i*0x100;first=AOBJS+i*10*0x24;parent=j['parent'];siblings=children[parent];at=siblings.index(i);cache=PARTS+i*0x80
                        c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x14,TOP if parent is None else NODES+parent*0x100);c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0);c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0)
                        c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
                        values=unpack_pose(old[i].sample(frame))
                        for offset,value in zip(TRS,values):c.float_at(node+offset,999.+i if poison else value)
                        for track in range(10):
                            a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
                    c.traps[0x800EB648]=lambda cpu:None # graphics transform-cache refresh only
                    requests=[]
                    def status(cpu):
                        request=dict(actor=cpu.r[4],action=cpu.r[5],frame_word=cpu.r[6],rate_word=cpu.r[7],preserve=cpu.read(cpu.r[29]+0x10))
                        case.assertEqual(request,dict(actor=O,action=0x10,frame_word=0,rate_word=float_word(1.),preserve=0))
                        saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
                        try:
                            cpu.r[29]-=0x100;cpu.r[17]=FP;cpu.write(cpu.r[29]+0x84,ATTR);cpu.write(cpu.r[29]+0x90,O);cpu.write(cpu.r[29]+0x98,0);cpu.float_at(cpu.r[29]+0x9C,1.);cpu.r[11]=0x10;cpu.ordinary(0x800E6F9C)
                            cpu.run(0x800E766C,stop_at=0x800E780C,limit=120000)
                            case.assertEqual({cpu.read(AOBJS+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)},{0})
                            cpu.run(0x800E0830,a0=O,limit=120000)
                        finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
                        maximum=max(abs(cpu.float_at(NODES+i*0x100+offset)-value)for i in range(25)for offset,value in zip(TRS,unpack_pose(run[i].sample(0))))
                        case.assertLess(maximum,1e-5);case.assertAlmostEqual(cpu.float_at(O+0x78),0.,delta=1e-6)
                        requests.append(dict(**request,all25_native_local_value_error=maximum,old_values_overwritten_without_euler_blend=True))
                    c.traps[0x800E6F24]=status;c.run(0x8013EF2C,a0=O,limit=160000)
                    expected=16<=frame<17 and stick>=50;case.assertEqual(bool(requests),expected)
                    if expected:case.assertEqual(c.float_at(FP+0x60),75.)
                    result['rows'].append(dict(**active,actual_transition=bool(requests),requests=requests));save()
        result.pop('active',None);result.update(pass_all=True,native_setstatus_reset_load_play_executed=True,actual25_dobjs=True,
            explicit_boundaries=['prospective resource selection/allocation and pointer relocation','DObj/FTParts/AObj construction from exact own descriptors','earlier unrelated status cleanup/services before actual NEWstatus store','graphics transform-cache refresh'],
            new7_resources_installed_or_compiled=False,live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,rows=len(result['rows']),positive=sum(r['actual_transition']for r in result['rows']))))
    except Exception:
        save();(output/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();probe(a.capture.resolve(),a.study_dir.resolve(),a.output_dir.resolve())
