"""Prospective matched43 ordinary25 Idle/Taunt native playback and quiet events.

Uses Achilles's actual immutable own ROM and matched staged source resources.
Resource lookup/DObj construction and FTParts cache are explicit services;
native reset/load/player/event interpreter and the finite common main run.
The Wait constructor boundary is observed, then the proposed own Idle loads
through the real native loader. This is not a newly compiled File/GPU proof.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.achilles.signature_pipeline import validate
from scripts.achilles.identity_layer import SOURCE,CLIPS,check_record
from scripts.rodman.kit_native_fixture import KitRom,KitMips,O,FP,TOP,ATTR,body_pose,fault_context
from scripts.rodman.kit_compiled_fixture import load_actual_body
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from tests.blitz_mips import symbols
import hashlib

PACKAGE=ROOT/'extra_characters/Achilles'
ROM_SHA='872b01ee5a920b691c3ac05ae75158b656f52c16f6a7b34876fae8ac3cb5c459'
SYMBOLS_SHA='824166d3d2c429bc22793558756c3ad7c215f1fd6af4a1ae63a69f2e7164ce76'
QUIET=0x81600000
ROWS={'IDLE':dict(action=10,index=4,callbacks=[0,0x8013E070,0x800D8BB4,0x800DDEE8]),
      'TAUNT':dict(action=189,index=164,callbacks=[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8])}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--stage-report-sha256',required=True);p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    stage,capture,output=a.stage.resolve(),a.capture.resolve(),a.output_dir.resolve()
    output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='achilles-prospective43-owned-quiet-identity-native-v1',pass_all=False,
        installed=False,compiled_new_File_proof=False,rows=[],finite_end_rows=[])
    c=None
    def save():(output/'native-identity.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        if sha(stage/'report.json')!=a.stage_report_sha256:raise ValueError('Exact actually reviewed complete43 stage required')
        manifest=validate(stage);record=check_record(manifest['quiet_identity'])
        before={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()}
        if len(before)!=83 or before!=manifest['quiet_identity']['original83_RAW']:
            raise ValueError('Prospective source gate requires unchanged complete uninstalled83 baseline')
        build=json.loads((capture/'build.json').read_text());rom_path,symbol_path=Path(build['rom']),Path(build['symbols'])
        if sha(rom_path)!=ROM_SHA or sha(symbol_path)!=SYMBOLS_SHA:raise ValueError('Actual own qualified Achilles capture required')
        rom=KitRom(rom_path);labels=symbols(symbol_path);params=labels['Character.ACHILLES_param_array']
        old_rows={}
        for slot,expected in ROWS.items():
            raw=[rom.word(0x80128DD8+expected['action']*20+4*i)for i in range(5)]
            if raw[0]>>22!=expected['index']or raw[1:]!=expected['callbacks']or rom.word(params+expected['index']*12+8)!=0:
                raise ValueError('Actual inherited callback/index/ordinary0 contract changed')
            old_rows[slot]=dict(action_words=raw,parameter_words=[rom.word(params+expected['index']*12+4*i)for i in range(3)])
        profile=json.loads((PACKAGE/'profile.json').read_text());main=(stage/'main.bin').read_bytes();model=(stage/'character.bin').read_bytes()
        attr=profile['engine']['attribute_offset'];attributes=main[attr:attr+profile['engine']['attribute_size']]
        offset=profile['descriptor']['high_offset'];case=SimpleNamespace(rom=rom,profile=profile,descriptor=model[offset:offset+27*44])
        binaries={slot:(stage/'animations'/(slot+'.bin')).read_bytes()for slot in ROWS}
        tracks={slot:decode_tracks(data,26)for slot,data in binaries.items()}
        def binding(slot):return dict(binary=binaries[slot],action=ROWS[slot]['action'],index=ROWS[slot]['index'],flags=0)
        for initial,duration in [('IDLE',240),('TAUNT',60)]:
            c=KitMips(rom);c.map(O,bytes(0x10000));c.map(ATTR,attributes);c.map(QUIET,bytes(4))
            c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+0x9C8,ATTR)
            c.write(FP+0x44,1);c.write(FP+0x8E8,TOP);c.write(FP+0x78,TOP+0x1C);c.write(TOP+0x84,0x8100E000)
            c.traps[0x800EB648]=lambda state:None
            finishes=[];active=[initial,0]
            def wait(state):
                finishes.append(dict(tick=active[1],native_caller=hex(state.r[31]-8),
                    clock_before=state.float_at(O+0x78),source_slot=active[0]))
                # Declared actual Wait constructor service boundary. The new
                # own Idle then executes the actual native reset/load/player.
                load_actual_body(case,state,binding('IDLE'),QUIET,1)
                active[0]='IDLE'
            c.traps[0x8013E1C8]=wait
            load_actual_body(case,c,binding(initial),QUIET,1)
            for tick in range(duration+1):
                active[1]=tick
                if tick:
                    c.run(0x800E07D4,a0=O,limit=160000)
                    c.run(0x800E02A8,a0=O,limit=160000)
                pose=body_pose(c);expected=tracks[initial]
                error=max(abs(value-reference)for j,values in enumerate(pose)for value,reference in zip(values,unpack_pose(expected[j].sample(tick))))
                if error>1e-4:raise ValueError('Actual full native identity body differs: '+str((initial,tick,error)))
                if c.read(FP+0x198)!=0 or c.read(FP+0x86C)!=0:raise ValueError('Actual ordinary0 or quiet END interpreter changed')
                if any(c.read(FP+0x294+i*0xC4)for i in range(4)):raise ValueError('Quiet identity unexpectedly enabled a hitbox')
                if initial=='TAUNT' and tick:
                    c.run(0x800D94C4,a0=O,limit=160000)
                    if len(finishes)!=(1 if tick==60 else 0):raise ValueError('Actual native finite Taunt main ended early/late')
                elif finishes:raise ValueError('Idle loop unexpectedly requested a finite endpoint')
                result['rows'].append(dict(initial=initial,tick=tick,maximum_native25_TRS_error=error,
                    actual_native_animation_clock=c.float_at(O+0x78),quiet_END=True,actual_flags=0))
            if initial=='TAUNT':
                if c.read(FP+0x24)!=10 or active[0]!='IDLE':raise ValueError('Matched proposed own Idle was not loaded after finite Taunt')
                result['finite_end_rows']=finishes
                for tick in range(1,5):
                    c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
                    error=max(abs(v-r)for j,values in enumerate(body_pose(c))for v,r in zip(values,unpack_pose(tracks['IDLE'][j].sample(tick))))
                    if error>1e-4:raise ValueError('Actual post-Taunt matched own Idle loading differs')
                    result['finite_end_rows'].append(dict(post_matched_Idle_tick=tick,maximum_native25_TRS_error=error))
            save()
        after={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()}
        if after!=before or sha(stage/'report.json')!=a.stage_report_sha256:raise ValueError('Read-only prospective native gate changed source83/stage43')
        result.update(pass_all=True,actual_source_sha256=SOURCE,rom_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
            actual_old_native_rows=old_rows,actual_new_clip_sha256=CLIPS,stage_report_sha256=a.stage_report_sha256,
            helper_sha256=sha(__file__),ordinary_fixture_sha256=sha(ROOT/'scripts/rodman/kit_compiled_fixture.py'),
            boundaries=['Prospective local resource buffers; real native reset/load/player/quiet interpreter and finite common main execute',
                'Actual Wait constructor body is a declared service, followed by real own-Idle reset/load; no full native constructor claim',
                'Original120 loop and finite60 authored tail unchanged; all83 baseline/current model16textures/41clips remain exact',
                'Actual new compiled Files/bindings, fresh complete build/heap/boot, GPU/audio output and manual gameplay remain required'])
        save();print(json.dumps(dict(pass_all=True,native_integer_rows=len(result['rows']),quiet=True,finite_Taunt=60,Idle_loop=120)))
    except BaseException:
        result['exception']=traceback.format_exc()
        if c is not None:result['fault_context']=fault_context(c,'Achilles prospective actual own native identity')
        save();raise


if __name__=='__main__':main()
