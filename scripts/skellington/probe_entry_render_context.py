"""Incremental actual-native renderer context and existing display delegation.

No candidate is installed. Executes native Master setup, native DObj traversal,
native cached matrix submission, native material/fog paths and the unchanged
owned SkellingtonVisuals callback. Cached matrices are a declared boundary;
this does not claim a GPU or native actor-constructor execution.
"""
from __future__ import annotations
import argparse
import copy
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
from scripts.skellington.entry_resource import matrix_translation
from scripts.skellington.probe_entry_display import CODE,GOBJ,FP,JOINT,CTX,RESOURCE,HEAP,ARENA,KIND,snapshot
from scripts.skellington_humanoid.profile import load_profile,target,chain
from skellington_mips import CompiledRom,Mips

MODEL=0x82400000;HEADS=0x800465B0;LIST=0x82500000;VISUAL_CODE=CODE+0x10000;CONTEXT=0x8100B000


class NativeRom(CompiledRom):
    @staticmethod
    def offset(a):
        if 0x80010000<=a<0x80020000:return a-0x7FFFF400
        return CompiledRom.offset(a)


def unpack_matrix(raw):
    ints=struct.unpack('>16h',raw[:32]);frac=struct.unpack('>16H',raw[32:])
    return tuple(ints[i]+frac[i]/65536 for i in range(16))


class DisplayState:
    """Fail-closed F3DEX2 state walker over actual submitted command bytes."""
    def __init__(self,read):self.read=read;self.state=dict(geometry=0,other_low=0,other_high=0);self.triangles=[];self.depth=0
    def walk(self,start,stop=None):
        for address in range(start,start+400000,8):
            if stop is not None and address==stop:return
            first,second=self.read(address),self.read(address+4);op=first>>24
            if op==0xDF:return
            if op==0xDE:
                self.walk(second)
                if first>>16&255:return
            elif op==0xD9:self.state['geometry']=(self.state['geometry']&(first&0xFFFFFF))|second
            elif op in (0xE2,0xE3):
                length=(first&255)+1;shift=32-(first>>8&255)-length
                if shift<0:raise ValueError('Invalid other-mode command')
                key='other_low'if op==0xE2 else'other_high';mask=((1<<length)-1)<<shift
                self.state[key]=(self.state[key]&~mask)|(second&mask)
            elif op in (0xFC,0xD7,0xFD,0xFA,0xFB,0xF8,0xF9):self.state[op]=(first,second)
            elif op in (0xF0,0xF2,0xF3,0xF4,0xF5):self.state[(op,second>>24&7)]=(first,second)
            elif op==0xDA:
                if first&1==0:self.depth+=1
                self.state['last_matrix_command']=None # matrix is verified separately, not persistent material state
            elif op==0xD8:self.depth-=1
            elif op in (5,6):
                self.triangles.append(copy.deepcopy(self.state))
                if op==6:self.triangles.append(copy.deepcopy(self.state))
            elif op in (1,0xE6,0xE7,0xE8):pass
            else:raise ValueError(f'Unreviewed native display command {first:#010x} at {address:#x}')
        raise ValueError('Unterminated display command traversal')


def run(a):
    output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Preserve previous probes, use a fresh output folder')
    output.mkdir(parents=True);study=a.study_dir.resolve();manifest=json.loads((study/'study.json').read_text());base.verify(manifest)
    report=json.loads((a.resource_dir/'entry-hill-report.json').read_text());raw=(a.resource_dir/'entry_hill.bin').read_bytes()
    if not report.get('derived_double_winding')or base.sha(a.resource_dir/'entry_hill.bin')!=report['sha256']:raise ValueError('Requires verified derived resource')
    pointer=json.loads((a.pointer_probe/'probe.json').read_text());kernel=(a.pointer_probe/'entry-display.bin').read_bytes()
    if base.sha(a.pointer_probe/'entry-display.bin')!=pointer['assembled_sha256']or pointer['immutable_resource_sha256']!=report['sha256']:raise ValueError('Pointer probe/resource mismatch')
    prepare,restore,cache=struct.unpack('>3I',kernel[-12:]);rom=NativeRom(a.rom)
    image=bytearray(raw)
    for field,dest in report['relocations'].items():struct.pack_into('>I',image,int(field),RESOURCE+dest)
    profile=load_profile();source_body=(base.PACKAGE/'character.bin').read_bytes();body=bytearray(source_body)
    relocated_fields=set(chain(body,profile['donor']['character']['table_head']))
    for field in relocated_fields:
        struct.pack_into('>I',body,field,MODEL+target(body,field))
    # Assemble the current owned display callback unchanged, no draft copy.
    original=base.PACKAGE/'SkellingtonVisuals.asm'
    consts=(base.PACKAGE/'model_data.asm').read_text()
    names={n:int(v,0) for n,v in re.findall(r'constant\s+(\w+)\((0x[\dA-Fa-f]+|\d+)\)',(base.PACKAGE/'moves_data.asm').read_text())}
    needed=('NSP_HEAD_TAKE','NSP_HEAD_RELEASE','NSP_HEAD_RETURN','DSP_SCARE_ON','DSP_SCARE_OFF','TAUNT_HEAD_TAKE','TAUNT_HEAD_RELEASE','TAUNT_HEAD_RETURN')
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',output)).as_posix()
    prelude=f'arch n64.cpu\nendian msb\ninclude "{include}"\norigin 0\nbase {VISUAL_CODE}\n'+consts
    prelude+='scope Action {\n constant Taunt(0xBD)\n}\nscope Character {\n constant SKELLINGTON_file_4_ptr(0x81008000)\n}\n'
    prelude+='scope SkellingtonSpecial {\n constant NSP_GROUND(0xE4)\n constant DSP_GROUND(0xE6)\n}\n'
    prelude+='scope SkellingtonMovesData {\n'+''.join(f'constant {n}({names[n]})\n'for n in needed)+'}\n'
    asm=output/'original-visuals.asm';asm.write_text(prelude+original.read_text()+'\ndw SkellingtonVisuals.display_\n')
    binary=output/'original-visuals.bin';done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(asm)],capture_output=True,text=True,timeout=15)
    (output/'bass.stdout.log').write_text(done.stdout);(output/'bass.stderr.log').write_text(done.stderr)
    if done.returncode:raise RuntimeError('Original owned display callback assembly failed')
    visual_bytes=binary.read_bytes();visual=struct.unpack('>I',visual_bytes[-4:])[0]
    joints=[JOINT+i*0x100 for i in range(26)];parts=[0x81006000+i*0x20 for i in range(26)];xobjs=[0x81009000+i*0x80 for i in range(26)]

    def fixture():
        c=Mips(rom);c.map(CODE,kernel);c.map(VISUAL_CODE,visual_bytes);c.map(GOBJ,bytes(0xC000));c.map(RESOURCE,image);c.map(MODEL,body)
        c.map(0x80040000,bytes(0x10000));c.map(0x800D6000,bytes(0x1000));c.map(0x80130000,bytes(0x3000));c.map(HEAP,bytes(0x10000));c.map(LIST,bytes(0x10000))
        c.write(GOBJ+0x84,FP);c.write(FP+4,GOBJ);c.write(FP+8,KIND);c.write(FP+0x24,0xE0);c.write(GOBJ+0x74,JOINT);c.write(0x81008000,MODEL)
        c.write(HEADS,LIST);c.write(ARENA+4,HEAP);c.write(ARENA+8,HEAP+0x10000);c.write(ARENA+12,HEAP)
        c.write(0x801312F0,255,1);c.write(0x801312F1,0,1)
        for i in range(3):c.float_at(0x800D62D0+i*4,1)
        for j in profile['joints']:
            i=j['index'];node=joints[i];parent=j['parent'];c.write(FP+0x8E8+j['engine_id']*4,node);c.write(node+4,GOBJ);c.write(node+0x14,1 if parent is None else joints[parent]);c.write(node+0x84,parts[i])
            field=profile['descriptor']['high_offset']+i*44+4
            # A genuine NULL descriptor is not a pointer to resource byte0.
            # Only linked fields are relocated by the actual resource loader.
            pointer=MODEL+target(source_body,field)if field in relocated_fields else 0
            if field not in relocated_fields and struct.unpack_from('>I',source_body,field)[0]:raise ValueError('Unexpected unlinked non-NULL body descriptor')
            c.write(node+0x50,pointer)
            children=[v['index']for v in profile['joints']if v['parent']==i]
            if children:c.write(node+0x10,joints[children[0]])
            for left,right in zip(children,children[1:]):c.write(joints[left]+8,joints[right]);c.write(joints[right]+0xC,joints[left])
            c.write(node+0x56,1,1);c.write(node+0x58,xobjs[i]);c.write(xobjs[i]+4,1,1);c.write(xobjs[i]+5,2,1)
            matrix=matrix_translation((0,444.75,0)if i==0 else(0,0,0));data,off=c.region(xobjs[i]+8,64);data[off:off+64]=matrix
            if i==0:
                for start,values in ((0x1C,(0,444.75,0)),(0x30,(0,0,0)),(0x40,(1,1,1))):
                    for k,v in enumerate(values):c.float_at(node+start+k*4,v)
        return c

    def master(c):
        start=c.read(HEADS);c.r[20]=HEADS;c.run(0x800F2CB8,stop_at=0x800F2D20)
        commands=[(c.read(p),c.read(p+4))for p in range(start,c.read(HEADS),8)]
        if len(commands)!=3 or commands[1][0]!=0xD9FFFFFF:raise ValueError('Actual native Master context changed')
        return commands

    context_cpu=fixture();native_commands=master(context_cpu);lighting=native_commands[1][1]&0x20000
    if lighting!=0x20000:raise ValueError('Actual native Master does not establish Lighting')
    baseline=[];modified=[];draw_rows=[]
    for with_hill in (False,True):
        c=fixture();master(c)
        original_head=c.read(joints[8]+0x50);original_hand=c.read(joints[12]+0x50)
        if with_hill:
            c.r[5]=RESOURCE;c.r[6]=len(raw);c.r[7]=CONTEXT;c.float_at(GOBJ+0x78,20.5);c.run(prepare,a0=GOBJ)
            if not c.r[2]:raise ValueError('Qualified hill prepare failed')
        def native_draw(cpu):
            return_ra=cpu.r[31]
            cpu.run(0x800F1E60,a0=JOINT,limit=120000)
            cpu.r[31]=return_ra
        c.traps[0x800F293C]=native_draw;c.run(visual,a0=GOBJ,limit=150000)
        if (c.read(joints[8]+0x50),c.read(joints[12]+0x50))!=(original_head,original_hand):raise ValueError('Existing head/hand callback failed synchronous restoration')
        # Restore the own temporary field, after real native recursive traversal.
        if with_hill:c.r[5]=CONTEXT;c.run(restore,a0=GOBJ)
        if c.read(JOINT+0x50):raise ValueError('Own temporary root pointer remained')
        state=DisplayState(c.read);state.walk(LIST,stop=c.read(HEADS))
        count=264 if with_hill else 0
        actor=state.triangles[count:]
        if len(actor)!=3502:raise ValueError(f'Actual body traversal count differs: {len(actor)}')
        if with_hill:modified=actor
        else:baseline=actor
        draw_rows.append(dict(with_hill=with_hill,total_triangles=len(state.triangles),unique_hill_source_faces=132 if with_hill else 0,submitted_hill_orientations=count,
            final_state=repr(state.state),matrix_depth=state.depth,heap_consumed=c.read(ARENA+12)-HEAP,head_and_hand_restored=True,
            actual_native_calls=[hex(p)for p,args in c.calls],stream_bytes=c.read(HEADS)-LIST))
        if state.depth:raise ValueError('Actual emitted matrix stack did not balance')
    if baseline!=modified:raise ValueError('Native body per-triangle material/geometry context changed')
    if draw_rows[0]['final_state']!=draw_rows[1]['final_state']:raise ValueError('Next actor inherits changed display state')
    base.verify(manifest)
    result=dict(schema='skellington-native-render-context-study-v1',pass_all=True,installed=False,rom_sha256=base.sha(a.rom),resource_sha256=report['sha256'],
        helper_sha256=base.sha(Path(__file__)),original_visuals_sha256=base.sha(original),original_visuals_assembled_sha256=base.sha(binary),
        actual_native_master_commands=native_commands,actual_master_lighting_restore_mask=lighting,all3502_actor_triangle_contexts_exact=True,next_actor_final_context_exact=True,
        unique_source_hill_faces=132,submitted_hill_oriented_triangles=264,original65_actions97_files_preserved=True,draws=draw_rows,
        boundaries=['Native display camera/visibility and top-level draw entry are explicitly trapped; actual owned callback and native recursive default/material/fog/cached-matrix submission execute',
            'Cached DObj matrices use supplied native-layout matrices; uncached native matrix building and full TopN/Size placement remain pending',
            'F3DEX2 state and balanced matrix stack are inspected offline; no GPU/emulator execution claimed',
            'Production resource File6 loading, native allocation capacity and full wrapper caller-state/begin reset remain pending'])
    (output/'render-context.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('study-dir','resource-dir','pointer-probe','rom','output-dir'):p.add_argument('--'+flag,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator must use existing heavy-resource lease')
    try:run(a)
    except BaseException:
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
