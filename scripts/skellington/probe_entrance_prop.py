"""Assemble and execute the UNINSTALLED hill buffer/lifecycle prototype.

Actual BASS output and actual exported prop bytes execute in a fail-closed MIPS
runner. No ROM is patched. File loading, GPU submission and model-matrix setup
are outside this prototype; a passed buffer test does not establish residency.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.skellington import entrance_study as base
from skellington_mips import Mips

CODE=0x80700000
GOBJ,FP,RESOURCE,BUFFER=0x81000000,0x81001000,0x82100000,0x82200000
KIND=0x7E  # explicit isolated-fixture identity, NOT an installed fighter ID


class NoRom:
    def block(self,address,length):raise ValueError(f'Unmapped prototype instruction/data {address:#x}')


def assemble(folder,report):
    values=dict(STUDY_KIND=KIND,PROP_BYTES=report['bytes'],PROP_DL=3008,PROP_MOTION=4168,
        PRIVATE_PAYLOAD=report['private_buffers_per_actor_bytes'],PRIVATE_DL=32+report['vertex_buffer_bytes'],
        DL_BYTES=report['display_bytes'],MOTION_STRIDE=report['packed_cache_vertices']*6,VERTICES=report['packed_cache_vertices'])
    source=ROOT/'scripts/skellington/entrance_prop_study.asm'
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
    prelude=f'arch n64.cpu\nendian msb\ninclude "{include}"\norigin 0\nbase {CODE}\n'
    prelude+=''.join(f'constant {name}({v})\n' for name,v in values.items())
    text=prelude+source.read_text()+'\ndw SkellingtonHillStudy.begin_,SkellingtonHillStudy.update_\n'
    asm=folder/'prototype.asm';asm.write_text(text)
    out=folder/'prototype.bin';result=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(out),str(asm)],capture_output=True,text=True,timeout=15)
    (folder/'bass.stdout.log').write_text(result.stdout);(folder/'bass.stderr.log').write_text(result.stderr)
    if result.returncode:raise RuntimeError('Prop feasibility assembly failed')
    payload=out.read_bytes();return payload,dict(zip(('begin','update'),struct.unpack('>2I',payload[-8:])))


def relocated(data,report):
    result=bytearray(data)
    for field,destination in report['relocations'].items():struct.pack_into('>I',result,int(field),RESOURCE+destination)
    return result


def audit_existing_visibility(a):
    """Cheap exact action-domain check using already reviewed assembled bytes."""
    prototype=a.existing_visibility.resolve();receipt=json.loads((prototype/'prototype.json').read_text())
    payload=(prototype/'prototype.bin').read_bytes()
    if hashlib.sha256(payload).hexdigest()!=receipt['assembled_sha256'] or base.sha(ROOT/'scripts/skellington/entrance_prop_study.asm')!=receipt['prototype_asm_sha256']:
        raise ValueError('Existing assembled visibility code/source does not match reviewed receipt')
    begin,update=struct.unpack('>2I',payload[-8:]);study=a.study_dir.resolve();manifest=json.loads((study/'study.json').read_text());base.verify(manifest)
    raw=(study/'hill-native-feasibility.bin').read_bytes();image=relocated(raw,manifest['native_prop']);rows=[]
    for action in (*range(256),0xFFFFFFFF):
        c=Mips(NoRom());c.map(CODE,payload);c.map(GOBJ,bytes(0x5000));c.map(RESOURCE,image);c.map(BUFFER,bytes(0x1100))
        c.write(GOBJ+0x84,FP);c.write(FP+4,GOBJ);c.write(FP+8,KIND);c.write(FP+0x24,action);c.write(FP+0xB1C,1);c.float_at(GOBJ+0x78,3)
        c.write(BUFFER+0x14,0xBADF00D);c.write(BUFFER+0x18,1)
        c.r[5]=RESOURCE;c.r[6]=len(raw);c.r[7]=BUFFER;c.run(update,a0=GOBJ,limit=25000)
        expected=action in (0xE0,0xE1)
        if bool(c.r[2])!=expected or bool(c.read(BUFFER+0x18))!=expected:raise AssertionError(f'Actual assembled visibility action predicate failed at {action:#x}')
        if not expected and RESOURCE in c.reads:raise AssertionError('Outside-state path read absent/unneeded resource')
        rows.append(dict(action=action,visible=bool(c.r[2])))
    result=dict(schema='skellington-actual-assembled-action-domain-v1',assembled_sha256=receipt['assembled_sha256'],prototype_asm_sha256=receipt['prototype_asm_sha256'],
        actual_actions_checked=len(rows),actual_native_names={'Entry':5,'Revive1':7,'Revive2':8,'ReviveWait':9},
        only_appear_E0_E1_visible=True,all_native_respawn_states_hidden=True,outside_states_hide_before_resource_reads=True,
        helper_sha256=base.sha(Path(__file__)),installed=False,pass_all=True,samples=rows)
    output=a.output_dir.resolve()/'visibility.json';output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='samples'}))


def run(a):
    folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Use fresh prototype folder; preserve failed evidence')
    folder.mkdir(parents=True);study=a.study_dir.resolve();report=json.loads((study/'hill-native-feasibility.json').read_text());manifest=json.loads((study/'study.json').read_text())
    base.verify(manifest);raw=(study/'hill-native-feasibility.bin').read_bytes()
    if base.sha(study/'hill-native-feasibility.bin')!=report['sha256']:raise ValueError('Prop differs from source-backed export')
    if (report['bytes'],report['packed_cache_vertices'],report['vertex_buffer_bytes'],report['display_bytes'])!=(71512,184,2944,1160):raise ValueError('Prototype constants require explicit re-review for a different prop budget')
    if struct.unpack_from('>II',raw,3024)!=(0xD9FDF9FF,5):raise ValueError('Actual prop DL must clear lighting and both cull directions')
    payload,labels=assemble(folder,report);image=relocated(raw,report);checks=[]
    def fixture():
        c=Mips(NoRom());c.map(CODE,payload);c.map(GOBJ,bytes(0x5000));c.map(RESOURCE,image);c.map(BUFFER,bytes(0x4000))
        c.write(GOBJ+0x84,FP);c.write(FP+4,GOBJ);c.write(FP+8,KIND);c.write(FP+0x24,0xE0);c.write(FP+0x44,0);c.write(FP+0xB1C,1)
        c.r[5]=RESOURCE;c.r[6]=len(raw);c.r[7]=BUFFER
        return c
    def update(c,frame=0,buffer=BUFFER,obj=GOBJ):
        c.float_at(obj+0x78,frame);c.r[5]=RESOURCE;c.r[6]=len(raw);c.r[7]=buffer
        before=bytes(c.region(FP,0x1000)[0][0x1000:0x2000])
        saved=[0x55000000+i for i in range(8)]
        for i,v in enumerate(saved):c.r[16+i]=v
        fpu=[0x3F800000+i for i in range(12)]
        for i,v in enumerate(fpu):c.f[20+i]=v
        stack=c.r[29];c.run(labels['update'],a0=obj,limit=25000)
        if c.r[16:24]!=saved or c.f[20:32]!=fpu or c.r[29]!=stack:raise AssertionError('Prototype violates callee-saved ABI')
        if bytes(c.region(FP,0x1000)[0][0x1000:0x2000])!=before:raise AssertionError('Prototype touched fighter data')
        return c.r[2]
    def assert_vertices(c,tick,buffer=BUFFER):
        motion=4168+tick*184*6
        for i in range(184):
            got=tuple(c.read(buffer+32+i*16+j*2,2) for j in range(3));expected=struct.unpack_from('>3H',raw,motion+i*6)
            if got!=expected:raise AssertionError('Actual packed coordinate update differs')
            if c.read(buffer+32+i*16+6,2)!=0:raise AssertionError('Vtx flag mutated')
            if c.read(buffer+32+i*16+8,8)!=int.from_bytes(raw[64+i*16+8:64+i*16+16],'big'):raise AssertionError('UV/RGBA mutated')
        dl=buffer+32+2944
        for offset in range(0,1160,8):
            first,second=struct.unpack_from('>II',image,3008+offset)
            expected=(buffer+32+second-RESOURCE-64) if first>>24==1 else second
            if (c.read(dl+offset),c.read(dl+offset+4))!=(first,expected):raise AssertionError('Actual private display relocation differs')
    c=fixture()
    for facing in (-1,1):
        for action in (0xE0,0xE1):
            c.r[4]=BUFFER;c.run(labels['begin']);c.write(FP+0xB1C,facing);c.write(FP+0x24,action)
            for tick in range(54):
                if update(c,tick)!=BUFFER+2976 or c.r[3]!=facing&0xFFFFFFFF:raise AssertionError('Visible entry or saved-facing output differs')
                assert_vertices(c,tick)
            checks.append(dict(kind='all54visibleposes',saved_facing=facing,live_facing=0,action=action,vertices_per_pose=184))
    for final in (54.,60.,-1.,float('nan'),float('inf')):
        c=fixture()
        if update(c,final)!=0 or c.read(BUFFER+0x18):raise AssertionError('Nonactive/NaN/end pose remains visible')
    c=fixture();update(c,0);update(c,1)
    if update(c,0):raise AssertionError('Native terminal zero redraws first pose')
    c.r[4]=BUFFER;c.run(labels['begin'])
    if not update(c,0):raise AssertionError('Explicit repeated-entry initialization fails')
    checks.append(dict(kind='initial0_positive_terminal0_repeat_begin',pass_all=True))
    for action in (0,1,2,3,0xA,0xAB,0xE2):
        c=fixture();update(c,4);c.write(FP+0x24,action)
        if update(c,5) or c.read(BUFFER+0x18):raise AssertionError('Interrupted/dead/respawn/foreign status draws prop')
    for field,value in ((8,0),(4,GOBJ+0x200),(0xB1C,0)):
        c=fixture();c.write(FP+field,value)
        if update(c,0):raise AssertionError('Foreign identity/owner/facing accepted')
    c=fixture();c.r[5]=0;c.r[6]=len(raw);c.r[7]=BUFFER;c.run(labels['update'],a0=GOBJ)
    if c.r[2] or RESOURCE in c.reads:raise AssertionError('Absent resource read before residency boundary')
    for field,value in ((0,0),(4,2),(8,RESOURCE+3016),(12,RESOURCE+4172)):
        c=fixture();c.write(RESOURCE+field,value)
        if update(c,3):raise AssertionError('Wrong resident prop header accepted')
    c=fixture();c.r[5]=RESOURCE;c.r[6]=len(raw)-4;c.r[7]=BUFFER;c.run(labels['update'],a0=GOBJ)
    if c.r[2] or RESOURCE in c.reads:raise AssertionError('Wrong resource size read/accepted')
    checks.append(dict(kind='interruption_KO_respawn_foreign_owner_resource_guards',pass_all=True))
    c=fixture();update(c,7);first=bytes(c.region(BUFFER,4136)[0][:4136]);other=GOBJ+0x3000;other_fp=FP+0x1000
    c.write(other+0x84,other_fp);c.write(other_fp+4,other);c.write(other_fp+8,KIND);c.write(other_fp+0x24,0xE1);c.write(other_fp+0xB1C,-1)
    if update(c,31,BUFFER+0x2000,other)!=BUFFER+0x2000+2976:raise AssertionError('Second actor failed')
    assert_vertices(c,31,BUFFER+0x2000)
    if first!=bytes(c.region(BUFFER,4136)[0][:4136]):raise AssertionError('Actors share mutable vertex/display state')
    checks.append(dict(kind='two_actors_distinct_tick_facing_buffer',pass_all=True))
    base.verify(manifest)
    result=dict(schema='skellington-entry-prop-assembled-prototype-v1',pass_all=True,installed=False,
        prototype_asm_sha256=base.sha(ROOT/'scripts/skellington/entrance_prop_study.asm'),helper_sha256=base.sha(Path(__file__)),assembled_sha256=hashlib.sha256(payload).hexdigest(),
        actual_source_backed_prop_sha256=report['sha256'],assembled_code_bytes=len(payload),private_payload_bytes=4104,private_metadata_bytes=32,total_per_actor_bytes=4136,
        all_original_canonical_files_exact=len(manifest['protected_source_hashes']),position_samples_verified=54*184*4,
        no_fighter_body_joint_physics_or_pointer_writes=True,saved_facing_B1C_not_live44=True,
        checked_callee_saved_registers_fpu=True,integer_tick_full_speed_entry_only=True,
        explicit_boundaries=['resident base/size supplied by future owned resource binding; no File slot claimed',
            'private buffer selection/allocation supplied by future actor lifecycle',
            'begin_ reset must run on every entry initialization, including skipped outside draws',
            'GPU command submission and shared body/prop TopN matrix setup are not executed',
            'caller-saved render registers/state must be preserved by a future synchronous display wrapper'],checks=checks)
    (folder/'prototype.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--existing-visibility',type=Path,help='Light guard audit using an already assembled/hashed prototype, no BASS job');a=p.parse_args()
    if a.existing_visibility:audit_existing_visibility(a);raise SystemExit(0)
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator must use existing shared lease')
    try:run(a)
    except BaseException:
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
