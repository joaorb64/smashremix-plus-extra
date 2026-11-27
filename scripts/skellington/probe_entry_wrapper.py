"""Assembled owned display-wrapper/begin/delegation lifecycle probe, uninstalled.

Existing Visuals and initial-script source execute unchanged. Native display
and the two inner initializer continuations are explicit boundaries; actual
native renderer context and matrix construction are qualified separately.
"""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.skellington import entrance_study as base
from scripts.skellington.entry_mips import EntryMips
from scripts.skellington.entry_runtime_source import CALLER
from scripts.skellington.probe_entry_display import CODE,GOBJ,FP,JOINT,RESOURCE,HEAP,ARENA,KIND,NoRom,snapshot
from skellington_mips import STOP


def run(a):
    output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Use a fresh wrapper probe folder')
    output.mkdir(parents=True);study=a.study_dir.resolve();manifest=json.loads((study/'study.json').read_text());base.verify(manifest)
    runtime=a.runtime.resolve();resource=(a.resource_dir/'entry_hill.bin').read_bytes();report=json.loads((a.resource_dir/'entry-hill-report.json').read_text())
    if base.sha(a.resource_dir/'entry_hill.bin')!=report['sha256']:raise ValueError('Resource differs')
    image=bytearray(resource)
    for field,dest in report['relocations'].items():struct.pack_into('>I',image,int(field),RESOURCE+dest)
    special=(base.PACKAGE/'SkellingtonSpecial.asm').read_text();initial=re.search(r'    scope initial_script_: \{.*?\n    \}',special,re.S).group()
    source=(base.PACKAGE/'SkellingtonVisuals.asm').read_text();model=(base.PACKAGE/'model_data.asm').read_text();moves=(base.PACKAGE/'moves_data.asm').read_text()
    values={n:int(v,0)for n,v in re.findall(r'constant\s+(\w+)\((0x[\dA-Fa-f]+|\d+)\)',moves)}
    needed=('NSP_HEAD_TAKE','NSP_HEAD_RELEASE','NSP_HEAD_RETURN','DSP_SCARE_ON','DSP_SCARE_OFF','TAUNT_HEAD_TAKE','TAUNT_HEAD_RELEASE','TAUNT_HEAD_RETURN')
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',output)).as_posix()
    prelude=f'arch n64.cpu\nendian msb\ninclude "{include}"\norigin 0\nbase {CODE}\n'
    prelude+='scope OS {\n macro align(size) {\n while (pc() % {size}) {\n db 0\n }\n }\n}\n'
    prelude+='scope Character {\n scope id {\n constant SKELLINGTON('+str(KIND)+')\n }\n constant SKELLINGTON_file_6_ptr(0x8100A000)\n constant SKELLINGTON_file_4_ptr(0x81008000)\n}\n'
    prelude+='scope Action {\n constant Taunt(0xBD)\n}\n'+model
    prelude+='scope SkellingtonMovesData {\n'+''.join(f'constant {n}({values[n]})\n'for n in needed)+'}\n'
    actual_special={n:int(v,0)for n,v in re.findall(r'constant\s+(\w+)\((0x[\dA-Fa-f]+|\d+)\)',special)}
    prelude+='scope SkellingtonSpecial {\n'+''.join(f'constant {n}({actual_special[n]})\n'for n in ('NSP_GROUND','DSP_GROUND','ACTIVE_HEAD'))+initial+'\n}\n'
    asm=output/'wrapper.asm';asm.write_text(prelude+source+'\n'+runtime.read_text()+'\ndw SkellingtonEntry.display_,SkellingtonEntry.entry_begin_,SkellingtonEntry.initial_script_,SkellingtonEntry.cache,SkellingtonVisuals.display_,SkellingtonSpecial.initial_script_\n')
    binary=output/'wrapper.bin';done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(asm)],capture_output=True,text=True,timeout=20)
    (output/'bass.stdout.log').write_text(done.stdout);(output/'bass.stderr.log').write_text(done.stderr)
    if done.returncode:raise RuntimeError('Complete owned wrapper assembly failed')
    code=binary.read_bytes();display,begin,initialize,cache,visuals,original_initial=struct.unpack('>6I',code[-24:]);native=0x800F293C;checks=[]

    def fixture(action=0xE0,frame=0,kind=KIND):
        c=EntryMips(NoRom());c.map(CODE,code);c.map(GOBJ,bytes(0xC000));c.map(RESOURCE,image);c.map(ARENA,bytes(16));c.map(HEAP,bytes(0x4000))
        c.write(GOBJ+0x84,FP);c.write(FP+4,GOBJ);c.write(FP+8,kind);c.write(FP+0x24,action);c.write(FP+0x8F8,JOINT);c.write(JOINT+4,GOBJ)
        for off,xyz in ((0x1C,(0,444.75,0)),(0x30,(0,0,0)),(0x40,(1,1,1))):
            for i,v in enumerate(xyz):c.float_at(JOINT+off+i*4,v)
        c.write(FP+0x918,0x81005000);c.write(FP+0x928,0x81005200);c.write(0x81005050,0x82426370);c.write(0x81005250,0x8242BD40)
        c.write(0x81008000,0x82400000);c.write(0x8100A000,RESOURCE);c.float_at(GOBJ+0x78,frame)
        c.write(ARENA+4,HEAP);c.write(ARENA+8,HEAP+0x4000);c.write(ARENA+12,HEAP)
        for i in range(2,29):c.r[i]=0x61000000+i
        c.r[4]=GOBJ;c.r[31]=STOP;c.f=[0x3F800000+i for i in range(32)];c.hi=0xABCDEF01;c.lo=0xCDEF0123;c.fcsr=0x11243;c.condition=True
        return c

    def state(c):return dict(gpr=c.r[2:29],fpu=c.f[:],hi=c.hi,lo=c.lo,fcsr=(c.fcsr&~0x800000)|(int(c.condition)<<23),sp=c.r[29])
    def service(c):
        for i,name in CALLER:c.r[i]=0x71000000+i
        for i in range(20):c.f[i]=0x40000000+i
        c.hi=0xAA55CC33;c.lo=0x11223344;c.fcsr=0x10123;c.condition=False

    observations=[]
    for action,frame in ((0xE0,0),(0xE1,.5),(0xE0,20.5),(0xE0,54),(0xE4,12),(0xE4,26),(0xE6,20),(0xBD,40),(0xBD,120),(0xA,20)):
        before_native=[];cpus=[]
        for wrapped in (False,True):
            c=fixture(action,frame)
            def native_service(cpu):
                before_native.append((wrapped,state(cpu),cpu.read(0x81005050),cpu.read(0x81005250)))
                service(cpu)
            c.traps[native]=native_service;c.run(display if wrapped else visuals,a0=GOBJ,limit=40000);cpus.append(c)
            if c.read(JOINT+0x50)or(c.read(0x81005050),c.read(0x81005250))!=(0x82426370,0x8242BD40):raise ValueError('Wrapper/original visual pointers survived draw')
        if state(cpus[0])!=state(cpus[1]):raise ValueError(f'Wrapper changed original delegate result at {action:#x}/{frame}')
        original_input=dict(before_native[0][1]);wrapped_input=before_native[1][1]
        # The owned wrapper has a real private stack frame; native display has
        # no incoming stack arguments. Everything else must match exactly.
        if wrapped_input['sp']!=original_input['sp']-0x130:raise ValueError('Wrapper stack is not its declared private frame')
        original_input['sp']-=0x130
        if original_input!=wrapped_input:raise ValueError(f'Prepare changed original native input caller state at {action:#x}/{frame}')
        if before_native[0][2:]!=before_native[1][2:]:raise ValueError('Head/hand substitution changed inside native display')
        observations.append(dict(action=action,clock=frame,complete_original_native_inputs_and_delegate_results_exact=True,head_at_native=before_native[0][2],hand_at_native=before_native[0][3]))
    checks.append('Ten entry/ordinary/head toss/scare/taunt/menu cases: complete caller GPR/FPU32/HILO/FCSR exactly match unchanged owned Visuals before native draw and after delegate')

    for mode in ('missing-resource','busy-root','heap-full','foreign-kind','changed-owner'):
        c=fixture();c.traps[native]=service
        if mode=='missing-resource':c.write(0x8100A000,0)
        elif mode=='busy-root':c.write(JOINT+0x50,0x82300000)
        elif mode=='heap-full':c.write(ARENA+12,HEAP+0x4000)
        elif mode=='foreign-kind':c.write(FP+8,0)
        else:c.write(FP+4,GOBJ+0x400)
        old=c.read(JOINT+0x50);c.run(display,a0=GOBJ,limit=40000)
        if c.read(JOINT+0x50)!=old:raise ValueError('Failure path changed a root field')
    checks.append('Absent resource, root busy, scratch full, foreign kind and changed reciprocal owner remain safe and delegate without own stale pointer writes')

    # Reentrant draw takes a separate stack/context; the outer pointer remains.
    c=fixture();calls=[]
    def reentrant(cpu):
        calls.append(cpu.read(JOINT+0x50))
        if len(calls)==1:
            outer=cpu.read(JOINT+0x50);ret=cpu.r[31];cpu.run(display,a0=GOBJ,limit=40000);cpu.r[31]=ret
            if cpu.read(JOINT+0x50)!=outer:raise ValueError('Recursive busy prepare destroyed outer binding')
        service(cpu)
    c.traps[native]=reentrant;c.run(display,a0=GOBJ,limit=60000)
    if len(calls)!=2 or not calls[0]or calls[0]!=calls[1]or c.read(JOINT+0x50):raise ValueError('Reentrant full display lifecycle differs')
    checks.append('Full recursive display uses the original outer draw pointer and restores it only at outer return')

    for port in range(4):
        c=fixture();c.write(FP+0xD,port,1);c.write(cache+port*32+8,1);c.r[16]=FP;c.r[17]=GOBJ
        before=state(c);c.run(begin,stop_at=0x8013DD68)
        if state(c)!=before or c.read(cache+port*32)!=FP or c.read(cache+port*32+4)!=GOBJ or c.read(cache+port*32+8):raise ValueError('Entry begin altered native initializer context or failed reset')
    checks.append('Four-port begin resets private started state while preserving the native inner initializer stack/register/FPU/HILO/FCSR context')
    for current in (native,visuals,display,0x81234560):
        c=fixture();c.r[3]=FP;c.write(GOBJ+0x2C,current);c.write(FP+0xADC,0xABCD);c.run(initialize,stop_at=0x800D7F0C)
        expected=display if current in (native,visuals,display)else current
        if c.read(GOBJ+0x2C)!=expected or c.read(FP+0xADC):raise ValueError('Initial script failed original head reset/callback ownership')
    checks.append('Initial-script hook installs once from native/owned Visuals, preserves foreign callback and executes original head reset before native continuation')

    base.verify(manifest)
    result=dict(schema='skellington-complete-entry-wrapper-study-v1',pass_all=True,installed=False,runtime_sha256=base.sha(runtime),resource_sha256=report['sha256'],helper_sha256=base.sha(Path(__file__)),
        cpu_extension_sha256=base.sha(ROOT/'scripts/skellington/entry_mips.py'),assembled_sha256=base.sha(binary),assembled_bytes=len(code),checks=checks,observations=observations,
        explicit_boundaries=['Native top-level display service is a deterministic bounded callback; actual native renderer context and uncached matrix execution use separate receipts',
            'Native initial-script and entry-begin inner continuations are stop boundaries; fresh captured full native initializer remains required',
            'Actual production File6 loading/resource capacity and matched export/build still pending; no GPU/gameplay acceptance claimed'])
    (output/'wrapper.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k!='observations'}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('study-dir','resource-dir','runtime','output-dir'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator must use existing heavy-resource lease')
    try:run(a)
    except BaseException:
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
