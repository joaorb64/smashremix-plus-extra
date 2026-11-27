"""Incremental, UNINSTALLED ROOT4/graphics-arena assembly probe.

Executes the real BASS-produced draft with the qualified immutable hill and
actual packed ROOT4 TRS. Native resource loading, rendering, matrix preparation
and full display-callback state restoration remain explicit later gates.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.skellington import entrance_study as base
from scripts.skellington_humanoid.animation import decode_tracks,unpack_pose
from skellington_mips import Mips

CODE=0x80700000
GOBJ,FP,TOP,JOINT,CTX=0x81000000,0x81001000,0x81003000,0x81003200,0x81004000
RESOURCE,HEAP,ARENA=0x82100000,0x82200000,0x800465D8
KIND=0x7E # Explicit fixture identity, never an installed fighter ID.


class NoRom:
    def block(self,address,length):raise ValueError(f'Unmapped incremental probe {address:#x}')


def snapshot(cpu,address,size):
    data,offset=cpu.region(address,size);return bytes(data[offset:offset+size])


def run(a):
    folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Use a new output directory; retain failed probes')
    folder.mkdir(parents=True)
    study=a.study_dir.resolve();manifest=json.loads((study/'study.json').read_text());base.verify(manifest)
    resource_dir=a.resource_dir.resolve();report=json.loads((resource_dir/'entry-hill-report.json').read_text());raw=(resource_dir/'entry_hill.bin').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=report['sha256'] or len(raw)!=251216:raise ValueError('Unreviewed immutable resource')
    if report['body_sha256']!=base.sha(study/'ENTRY_STUDY.bin'):raise ValueError('Body/prop resource mismatch')
    image=bytearray(raw)
    for field,dest in report['relocations'].items():struct.pack_into('>I',image,int(field),RESOURCE+dest)
    root_pose=unpack_pose(decode_tracks((study/'ENTRY_STUDY.bin').read_bytes(),26)[0].sample(0))
    if root_pose!=(0.,0.,0.,0.,444.75,0.,1.,1.,1.):raise ValueError('Review actual ROOT4 contract')
    source=a.runtime.resolve();include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
    geometry_restore=0x20000 if report.get('derived_double_winding')else 0x20400
    definitions=dict(OWN_KIND=KIND,RESOURCE_BYTES=len(raw),INVERSE_OFFSET=report['relocations']['12'],POSE_STRIDE=4112,POSE0_DL=3328,GEOMETRY_RESTORE_MASK=geometry_restore)
    text=f'arch n64.cpu\nendian msb\ninclude "{include}"\norigin 0\nbase {CODE}\n'
    text+='scope OS {\n macro align(size) {\n while (pc() % {size}) {\n db 0\n }\n }\n}\n'
    text+=''.join(f'constant {k}({v})\n' for k,v in definitions.items())
    text+=source.read_text()+'\ndw SkellingtonEntry.prepare_,SkellingtonEntry.restore_,SkellingtonEntry.cache\n'
    asm=folder/'entry-display.asm';asm.write_text(text);binary=folder/'entry-display.bin'
    result=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(asm)],capture_output=True,text=True,timeout=20)
    (folder/'bass.stdout.log').write_text(result.stdout);(folder/'bass.stderr.log').write_text(result.stderr)
    if result.returncode:raise RuntimeError('Display study assembly failed')
    code=binary.read_bytes();prepare,restore,cache=struct.unpack('>3I',code[-12:]);checks=[];samples=[]

    def fixture():
        c=Mips(NoRom());c.map(CODE,code);c.map(GOBJ,bytes(0x9000));c.map(RESOURCE,image);c.map(HEAP,bytes(0x2000));c.map(ARENA,bytes(16))
        c.write(GOBJ+0x84,FP);c.write(FP+4,GOBJ);c.write(FP+8,KIND);c.write(FP+0x24,0xE0);c.write(FP+0x8F8,JOINT)
        c.write(FP+0x44,0);c.write(FP+0xB1C,1);c.write(JOINT+4,GOBJ)
        for start,values in ((0x1C,root_pose[3:6]),(0x30,root_pose[:3]),(0x40,root_pose[6:])):
            for i,value in enumerate(values):c.float_at(JOINT+start+i*4,value)
        c.write(ARENA+4,HEAP);c.write(ARENA+8,HEAP+0x2000);c.write(ARENA+12,HEAP+3)
        return c

    def call(c,frame=0,context=CTX,obj=GOBJ,resource=RESOURCE,size=len(raw)):
        c.float_at(obj+0x78,frame);c.r[5]=resource;c.r[6]=size;c.r[7]=context
        body=snapshot(c,FP,0x1000);saved=[0x51000000+i for i in range(8)];fpu=[0x3F800000+i for i in range(12)]
        c.r[16:24]=saved;c.f[20:32]=fpu;sp=c.r[29]
        c.run(prepare,a0=obj)
        if c.r[16:24]!=saved or c.f[20:32]!=fpu or c.r[29]!=sp:raise AssertionError('Kernel callee-save violation')
        if snapshot(c,FP,0x1000)!=body:raise AssertionError('Actor FP was changed')
        return bool(c.r[2])

    def end(c,context=CTX,obj=GOBJ):
        c.r[5]=context;c.run(restore,a0=obj)

    # Actual packed root and immutable resource, with clock around all half
    # boundaries. Actor clock/physics and current saved facing stay untouched.
    for action in (0xE0,0xE1):
        for facing in (-1,1):
            for frame in (0.,.4999,.5,.5001,1.,20.4999,20.5,20.5001,47.75,53.4999,53.5,53.9999):
                c=fixture();c.write(FP+0x24,action);c.write(FP+0xB1C,facing)
                if not call(c,frame):raise AssertionError('Qualified active draw rejected')
                pointer=c.read(JOINT+0x50);pose=min(60,math.floor(frame+.5))
                expected=[(0xDA380000,RESOURCE+320),(0xDE000000,RESOURCE+3328+pose*4112),(0xD8380002,0x40),(0xE7000000,0),(0xD9FFFFFF,geometry_restore),(0xDF000000,0)]
                actual=[(c.read(pointer+i*8),c.read(pointer+i*8+4)) for i in range(6)]
                if actual!=expected or pointer!=HEAP+16 or c.read(ARENA+12)!=pointer+64:raise AssertionError('Real wrapper/heap/pose mismatch')
                if c.float_at(GOBJ+0x78)!=struct.unpack('>f',struct.pack('>f',frame))[0]:raise AssertionError('Actor clock snapped')
                end(c)
                if c.read(JOINT+0x50):raise AssertionError('Root display pointer survived restore')
                samples.append(dict(action=action,facing=facing,clock=frame,pose=pose,draw_pointer=pointer))
    checks.append('48 active fractional clocks, saved facings and E0/E1; actual packed ROOT4; 64-byte aligned graphics-arena allocation; synchronous pointer restore')

    # Terminal/start semantics; production still needs explicit entry begin.
    c=fixture();assert call(c,0);end(c);assert call(c,1);end(c)
    if call(c,0):raise AssertionError('Terminal zero redrew first pose')
    for frame in (-1.,54.,60.,float('nan'),float('inf')):
        c=fixture();before=c.read(ARENA+12)
        if call(c,frame) or c.read(ARENA+12)!=before or c.read(JOINT+0x50):raise AssertionError('Nonactive clock drew or allocated')
    checks.append('Valid initial zero; positive then terminal zero; negative/NaN/infinite/hide54 fail closed')

    # Recursive/repeated draw, pointer takeover and interruption restoration.
    c=fixture();assert call(c,12);outer=c.read(JOINT+0x50);position=c.read(ARENA+12)
    if call(c,12,CTX+0x40) or c.read(JOINT+0x50)!=outer or c.read(ARENA+12)!=position:raise AssertionError('Recursive draw clobbered outer binding')
    end(c,CTX+0x40);c.write(FP+0x24,0x78);end(c)
    if c.read(JOINT+0x50):raise AssertionError('Interrupt prevented own pointer restoration')
    c.write(FP+0x24,0xE0);assert call(c,13);second=c.read(JOINT+0x50)
    if second==outer or second<outer+64:raise AssertionError('Repeated draw reused live task storage')
    c.write(JOINT+0x50,0x82300000);end(c)
    if c.read(JOINT+0x50)!=0x82300000:raise AssertionError('Restore overwrote later owner pointer')
    checks.append('Recursive busy path, interrupted own draw restore, repeated draw unique task space, later pointer takeover')

    for modify in (lambda c:c.write(GOBJ+0x84,FP+0x2000),lambda c:c.write(FP+4,GOBJ+0x400),lambda c:c.write(FP+8,0),lambda c:c.write(FP+0x8F8,JOINT+0x400)):
        c=fixture();assert call(c,4);old=c.read(JOINT+0x50);modify(c);end(c)
        if c.read(JOINT+0x50)!=old:raise AssertionError('Stale restore wrote previous actor/node')
    checks.append('Replacement FP, changed reciprocal FP owner, foreign identity and replacement root never overwritten by stale restore')

    for label,modify in (
        ('foreign kind',lambda c:c.write(FP+8,0)),('wrong owner',lambda c:c.write(FP+4,GOBJ+0x400)),
        ('outside action',lambda c:c.write(FP+0x24,0x5)),('bad port',lambda c:c.write(FP+0xD,4,1)),
        ('root nonnull DL',lambda c:c.write(JOINT+0x50,0x82300000)),('root owner',lambda c:c.write(JOINT+4,GOBJ+0x400)),
        ('root translation',lambda c:c.float_at(JOINT+0x20,444.7287)),('root rotation',lambda c:c.float_at(JOINT+0x30,.1)),
        ('root scale',lambda c:c.float_at(JOINT+0x44,2)),('bad resource magic',lambda c:c.write(RESOURCE,0)),
        ('bad pose relocation',lambda c:c.write(RESOURCE+64,RESOURCE+3328+8)),
        ('heap below start',lambda c:c.write(ARENA+12,HEAP-4)),('heap exhausted',lambda c:c.write(ARENA+12,HEAP+0x1FD0))):
        c=fixture();modify(c);pointer=c.read(JOINT+0x50);heap=c.read(ARENA+12)
        if call(c,0) or c.read(JOINT+0x50)!=pointer or c.read(ARENA+12)!=heap:raise AssertionError(f'Failed guard: {label}')
    for resource,size in ((0,len(raw)),(RESOURCE,len(raw)-4)):
        c=fixture();c.reads.clear()
        if call(c,0,resource=resource,size=size) or RESOURCE in c.reads:raise AssertionError('Absent/wrong-sized resource read')
    checks.append('Identity/action/port/root/actual TRS/resource relocation/arena boundaries; no pointer or heap change on failure')

    # Every port owns distinct cache, reset graphics task receives fresh arena.
    c=fixture();assert call(c,4);first_cache=c.read(CTX+28);end(c)
    c.write(FP+0xD,3,1);assert call(c,0);last_cache=c.read(CTX+28);end(c)
    if first_cache==last_cache or last_cache-first_cache!=96:raise AssertionError('Per-port clock cache alias')
    c.write(ARENA+4,HEAP+0x1000);c.write(ARENA+12,HEAP+0x1003)
    assert call(c,1)
    if c.read(JOINT+0x50)!=HEAP+0x1010:raise AssertionError('Next graphics task used old arena')
    end(c);checks.append('Four distinct port cache addresses; task-reset allocation uses current native graphics arena')

    base.verify(manifest)
    receipt=dict(schema='skellington-entry-real-root-pointer-heap-study-v1',pass_all=True,installed=False,
        runtime_sha256=base.sha(source),probe_sha256=base.sha(Path(__file__)),assembled_sha256=base.sha(binary),assembled_bytes=len(code),
        immutable_resource_sha256=report['sha256'],resident_bytes=len(raw),graphics_arena_address=ARENA,graphics_bytes_per_draw=64,
        root_engine_id=4,root_fp_pointer_offset=0x8F8,root_display_offset=0x50,actual_packed_root_trs=root_pose,
        actor_not_snapped_or_modified=True,checks=checks,samples=samples,
        explicit_boundaries=['Resident resource address/actual size supplied to kernel; production File6 loading/heap residency not proven',
            'Native gcPrepDObjMatrix, CPU fog-state decisions and GPU execution not executed by this incremental pointer probe',
            'DL has a balanced matrix push/pop and explicit geometry restore request; actual inherited render-state parity remains pending',
            'Full callback caller-register/FPU preservation and existing SkellingtonVisuals recursive display delegation remain pending',
            'Production entry initializer must reset own cache each entry; this draft tests owner replacement but not repeat begin hook'])
    (folder/'probe.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items()if k!='samples'}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--resource-dir',type=Path,required=True)
    p.add_argument('--runtime',type=Path,default=ROOT/'scripts/skellington/entry_display_study.asm');p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator must run via existing heavy-resource lease')
    try:run(a)
    except BaseException:
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
