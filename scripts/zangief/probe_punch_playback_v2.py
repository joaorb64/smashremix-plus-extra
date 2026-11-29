"""Prospective actual new body/event/constructor/input/rapid-loop gate.

Uses qualified43 native code with supplied actual source23 resources. No ready
flag, input queue, rapid timer or motion-clock value is fabricated after load.
This successor executes actual A0C motion/stat initialization and native stale24.
This gate does not claim a compiled51 File, physical victim damage or GPU pass.
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import traceback
from types import SimpleNamespace

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import word_float,float_word,CompiledRom,symbols
from scripts.rodman.kit_native_fixture import KitRom,KitMips,O,FP,TOP,ATTR,map_contact_reset_arrays,actor_size,body_pose,dispatch_callbacks,fault_context
from scripts.rodman.kit_compiled_fixture import load_actual_body
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.zangief import punch_contract as C
from scripts.zangief.punch_data import PUNCHES
from scripts.zangief.punch_status_lifecycle_v2 import before_resource_load,require_record
from scripts.zangief.punch_battle_stale_v2 import BATTLE,initialize as initialize_stale_environment

CODE=0x81600000
CONSTRUCTORS={'JAB_1':0x8014EA44,'JAB_2':0x8014EAD8,'JAB_3':0x8014EBB4,'RAPID_START':0x8014F0F4,'RAPID_LOOP':0x8014F3C0,'RAPID_END':0x8014F45C}


class Playback:
    def __init__(self,capture,export,receipt,proof,out):
        self.profile=C.read(ROOT/'extra_characters/Zangief/profile.json');build=C.read(capture/'build.json');self.rom=KitRom(build['rom']);self.labels=symbols(build['symbols']);character=self.labels['Character.ZANGIEF_character_struct'];self.own_id=self.rom.fighter_id(character)
        if(C.sha(build['rom']),C.sha(build['symbols']))!=(build['rom_sha256'],build['symbols_sha256'])or C.inventory(capture/'source-inputs')!=proof['predecessor43_RAW']:raise ValueError('Actual immutable qualified43 native source required')
        operands=json.loads(proof['operands_RAW']);primary=(ROOT/'src/Moveset.asm').read_text();macros=[]
        for name in('WAIT','END','GO_TO'):
            found=re.search(r'^    macro '+name+r'\([^\n]*\) \{\n.*?^    \}',primary,re.M|re.S)
            if not found:raise ValueError('Exact existing primary Moveset macro required: '+name)
            macros.append(found.group())
        events=C.commands(proof)
        if events!=(export/'jab_data.asm').read_bytes():raise ValueError('Actual source hand/event/native controls export changed')
        include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',out)).as_posix();asm=out/'punch-playback-fixture.asm';binary=out/'punch-playback-fixture.bin'
        asm.write_text('arch n64.cpu\nendian msb\ninclude "'+include+'"\norigin 0\nbase '+str(CODE)+'\nscope Moveset {\n'+'\n'.join(macros)+'\n}\n'+events.decode()+'\ndw '+','.join('ZangiefPunchData.'+s.lower()for s in PUNCHES)+'\n',encoding='ascii',newline='\n')
        with(out/'bass.stdout.log').open('w')as stdout,(out/'bass.stderr.log').open('w')as stderr:done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(asm)],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if done.returncode:raise RuntimeError('Actual native event fixture assembly failed')
        self.payload=binary.read_bytes();labels=dict(zip(PUNCHES,struct.unpack('>6I',self.payload[-24:])));self.assembled_sha256=C.sha(binary);main=(export/'main.bin').read_bytes();model=(export/'character.bin').read_bytes();off=self.profile['engine']['attribute_offset'];self.attributes=main[off:off+self.profile['engine']['attribute_size']];self.size=struct.unpack_from('>f',self.attributes)[0];self.descriptor=model[self.profile['descriptor']['high_offset']:][:27*44];self.rows={};self.tracks={}
        for row in operands['native_rows']:
            slot=row['slot'];action=row['action'];binding=dict(action=action,slot=slot,index=row['parameter_index'],flags=1,binary=(export/'animations'/(slot+'.bin')).read_bytes(),callbacks=tuple(row['original_native_callbacks']),row_address=int(row['native_row'],16),events=labels[slot]);self.rows[action]=binding;self.tracks[slot]=decode_tracks(binding['binary'],26)
        address=0x80128DD8+0xA*20;words=struct.unpack('>5I',self.rom.block(address,20));self.rows[0xA]=dict(action=0xA,slot='IDLE',index=words[0]>>22,flags=1,binary=(export/'animations/IDLE.bin').read_bytes(),callbacks=words[1:],row_address=address,events=0)
        hook=self.labels['Character.on_action_changed.table']+self.own_id*4
        if self.rom.word(hook)!=0:raise ValueError('An existing own hook must be preserved explicitly; no replacement supplied')
        for pc,word in{0x800EA5BC:0x3C048013,0x800EA5C0:0x24840D94,0x800EA74C:0x3C048013,0x800EA750:0x24840D96,0x800EA7D4:0x8F1850E8,0x800EA7D8:0x24010005}.items():
            if self.rom.word(pc)!=word:raise ValueError('Original bounded motion/stat/non1P native global ABI changed')
        self.hook=hook;self.parameter_array=self.rom.word(character+0x64)

    def callbacks(self,c,row,previous):
        saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
        try:
            c.r[29]-=0x180;c.r[17]=FP;c.r[16]=row['row_address'];c.run(0x800E7A30,stop_at=0x800E7AA4,limit=160000);c.write(c.r[29]+0x94,row['action']);c.write(c.r[29]+0x50,previous);c.run(0x800E7AA4,stop_at=0x800E7AAC,limit=160000)
            if tuple(c.read(FP+o)for o in(0x9D4,0x9DC,0x9E0,0x9E4))!=row['callbacks']or c.read(FP+0x9D8):raise ValueError('Actual native callbacks/accessory changed; no own-hook fallback')
        finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved

    def fixture(self,action,facing):
        c=KitMips(self.rom);self.last_fixture_cpu=c;self.last_fixture_subject=dict(action=action,facing=facing);c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.map(CODE,self.payload);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2);c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C);map_contact_reset_arrays(self,c);actor_size(self,c,1.)
        c.map(0x80130D94,struct.pack('>H',0x173));c.map(0x80130D96,struct.pack('>H',0x2A7));c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10));c.status_requests=[];c.status_lifecycle=[];c.audio=[];c.current=self.rows[action];c.facing=facing
        for off,n in((0x54,4),(0xD0,4),(0xE4,8)):c.map(BATTLE+off,bytes(n))
        initialize_stale_environment(self,c)
        c.traps[0x800EB648]=lambda state:None # supplied DObj/GPU transform cache
        for entry in(0x80149E24,0x80146064):c.traps[entry]=lambda state:state.r.__setitem__(2,0) # independent catch/item availability
        def audio(state):
            caller=state.r[31]-8;value=state.r[4]
            if self.rom.word(caller)!=0x0C009A70 or not(0x800DF0F0<=caller<0x800E02A8 or 0x800E80F0<=caller<0x800E8138)or value not in(41,43,340):raise ValueError('Undeclared native original-voice/device submission')
            state.audio.append(dict(caller=hex(caller),original_resource=value));state.r[2]=0
        c.traps[0x800269C0]=audio
        def status(state):
            requested=state.r[5];row=self.rows.get(requested)
            if row is None or state.r[4]!=O or(word_float(state.r[6]),word_float(state.r[7]),state.read(state.r[29]+0x10))!=(0.,1.,0):raise ValueError('Unsupplied native constructor/status ABI')
            previous=state.read(FP+0x24);state.status_requests.append(dict(previous=previous,action=requested,source_clock_before=state.float_at(O+0x78),actual_ready_before=state.read(FP+0x180),actual_buffer_before=state.read(FP+0xB18),source_pose_before=body_pose(state)));before_resource_load(self,state,row,0);load_actual_body(self,state,row,row['events'],state.facing);self.callbacks(state,row,previous);state.current=row
            state.status_requests[-1]['actual_pending_status_lifecycle']=state.status_lifecycle[-1]
            require_record(state.status_requests[-1])
        if audio.__code__.co_freevars!=('self',)or status.__code__.co_freevars!=('self',):
            raise ValueError('Zangief callbacks must capture immutable context, never an outer actor')
        c.traps[0x800E6F24]=status;before_resource_load(self,c,c.current,0);load_actual_body(self,c,c.current,c.current['events'],facing);self.callbacks(c,c.current,0xA);data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.parameter_array);c.write(FP+0x9C4,data);return c

    def advance(self,c,tap=0,held=0,release=0,callbacks=True):
        c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2);c.write(FP+0x1C0,release,2);c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
        if callbacks:dispatch_callbacks(self,c)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--export',dest='export_dir',type=Path,required=True);p.add_argument('--source-export-sha256',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--stale-witness',type=Path,required=True);p.add_argument('--stale-witness-sha256',required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);result=dict(pass_all=False,prospective_only=True,constructors=[],body_rows=[],input_rows=[],rapid_rows=[],audio_rows=[],physical_victim_contact_complete=False,complete_native_gate=False);cpu=None;active=None
    def save():(out/'native-punch-playback.json').write_bytes(C.encode(result))
    try:
        from scripts.zangief.probe_punch_stale_lifecycle_v2 import require_witness
        require_witness(a.stale_witness,a.stale_witness_sha256,a.source_export_sha256)
        result.update(schema='zangief-native-punch-A0C-stale24-playback-v2',actual_stale_lifecycle_witness_sha256=a.stale_witness_sha256)
        export=a.export_dir.resolve();receipt=C.read(export/'punch-export.json');proof=C.read(export/'punch-proof-base.json');C.validate_base(proof)
        if C.sha(export/'punch-export.json')!=a.source_export_sha256 or not receipt['pass_all']or(receipt['source_Actions'],receipt['native_clips'])!=(23,23)or receipt['source_sha256']!=C.SOURCE or any(C.sha(export/n)!=r['sha256']for n,r in receipt['files'].items()):raise ValueError('Actual passed source23/model/Main/23BIN export required')
        if C.inventory(ROOT/'extra_characters/Zangief')!=proof['predecessor43_RAW']:raise ValueError('Current43 must remain unchanged/uninstalled')
        x=Playback(a.capture.resolve(),export,receipt,proof,out)
        for facing in(-1,1):
            for slot,row in PUNCHES.items():
                active=dict(group='constructor',slot=slot,facing=facing);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS[slot],a0=O,limit=240000)
                if [r['action']for r in cpu.status_requests]!=[row['native_action']]or cpu.current['action']!=row['native_action']:raise ValueError('Actual six-route native constructor selected unexpected action')
                result['constructors'].append(dict(**active,statuses=cpu.status_requests,actual_clock=cpu.float_at(O+0x78),actual_ready=cpu.read(FP+0x180),actual_buffer=cpu.read(FP+0xB18),audio=cpu.audio))
                active=dict(group='full_body_events',slot=slot,facing=facing);cpu=x.fixture(row['native_action'],facing)
                for tick in range(row['duration']+1):
                    if tick:x.advance(cpu,callbacks=False)
                    sample=tick%row['duration']if row['loop']else tick;expected=np.asarray([unpack_pose(x.tracks[slot][i].sample(sample))for i in range(25)]);error=float(np.abs(np.asarray(body_pose(cpu))-expected).max())
                    if error>1e-4:raise ValueError('Actual full new25-node body playback differs from saved source BIN')
                    on=next((i for i,(a_,b_)in enumerate(row['windows'])if a_<=sample<b_),None);hits=[cpu.read(FP+0x294+i*0xC4)for i in range(4)]
                    if [bool(v)for v in hits]!=[on is not None,False,False,False]:raise ValueError('Actual native source-hand windows differ')
                    result['body_rows'].append(dict(**active,tick=tick,source_sample=sample,actual25_TRS_error=error,actual_ready=cpu.read(FP+0x180),actual_native_clock=cpu.float_at(O+0x78),active_hit_count=sum(bool(v)for v in hits)))
                result['audio_rows'].append(dict(**active,actual_original_device_calls=cpu.audio))
            for slot in('JAB_1','JAB_2'):
                for control in('fresh_A','held_A_only','wrong_fresh_mask','none'):
                    active=dict(group='actual_event_input',slot=slot,facing=facing,control=control);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS[slot],a0=O,limit=240000);cpu.status_requests.clear()
                    for frame in range(1,PUNCHES[slot]['duration']+4):
                        x.advance(cpu,tap=0x8000 if control=='fresh_A'and frame==1 else 0x4000 if control=='wrong_fresh_mask'and frame==1 else 0,held=0x8000 if control=='held_A_only'else 0)
                        if cpu.status_requests:break
                    expected=(0xBF if slot=='JAB_1'else 0xDC)if control=='fresh_A'else 0xA
                    if [r['action']for r in cpu.status_requests]!=[expected]:raise ValueError('Real ready/event/tap/held/wrong-mask jab route differs')
                    if control=='fresh_A'and not cpu.status_requests[0]['actual_ready_before']:raise ValueError('Native jab advanced without its actual parsed ready flag')
                    result['input_rows'].append(dict(**active,statuses=cpu.status_requests,native_flags_not_supplied=True,actual_original_device_calls=cpu.audio));save()
            for control in('tap_release_rapid_threshold','none'):
                active=dict(group='actual_jab3_rapid_entry',slot='JAB_3',facing=facing,control=control);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS['JAB_3'],a0=O,limit=240000);cpu.status_requests.clear();trace=[]
                for frame in range(1,37):
                    tap=0x8000 if control!='none'and frame%2==1 else 0;release=0x8000 if control!='none'and frame%2==0 else 0;x.advance(cpu,tap=tap,release=release);trace.append(dict(frame=frame,tap=tap,release=release,actual_motion_count=cpu.read(FP+0x158),actual_ready=cpu.read(FP+0x180),actual_timer=cpu.float_at(FP+0x150)))
                    if cpu.status_requests:break
                expected=0xDD if control!='none'else 0xA
                if[r['action']for r in cpu.status_requests]!=[expected]:raise ValueError('Actual Jab3 native tap/release rapid threshold or finite recovery differs')
                if control!='none'and not cpu.status_requests[0]['actual_ready_before']:raise ValueError('Actual rapid entry preceded source/native ready16')
                result['input_rows'].append(dict(**active,statuses=cpu.status_requests,whole_trace=trace,rapid_counter_ready_timer_bits_never_fabricated=True,actual_original_device_calls=cpu.audio));save()
            active=dict(group='sustained_rapid_then_native_release',facing=facing);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS['RAPID_START'],a0=O,limit=240000);cpu.status_requests.clear();wraps=0;last=None;trace=[]
            for frame in range(210):
                before=cpu.current['action'];clock=cpu.float_at(O+0x78);sustain=wraps<2;tap=0x8000 if sustain and frame%4==0 else 0;release=0x8000 if sustain and frame%4==1 else 0;x.advance(cpu,tap=tap,release=release);after=cpu.current['action'];new_clock=cpu.float_at(O+0x78)
                if before==after==0xDE and new_clock<clock:wraps+=1
                trace.append(dict(frame=frame,action=after,native_clock=new_clock,parsed_ready=cpu.read(FP+0x180),tap=tap,release=release,wraps=wraps))
                if after==0xA:break
            actions=[r['action']for r in cpu.status_requests]
            if wraps<2 or actions!=[0xDE,0xDF,0xA]:raise ValueError('Real rapid Start/at least two loops/PauseScript release/End/Idle route differs')
            result['rapid_rows'].append(dict(**active,actual_native_wraps=wraps,statuses=cpu.status_requests,whole_trace=trace,actual_PauseScript_event_source_retained=True,ready_timer_queue_bits_never_fabricated=True,actual_original_device_calls=cpu.audio));save()
        if(len(result['constructors']),len(result['body_rows']),len(result['input_rows']),len(result['rapid_rows']))!=(12,270,20,2):raise ValueError('All actual12/270/20/2 playback records required')
        if C.inventory(ROOT/'extra_characters/Zangief')!=proof['predecessor43_RAW']:raise ValueError('Prospective playback changed canonical43')
        result.update(pass_all=True,source_sha256=C.SOURCE,source_export_sha256=a.source_export_sha256,helper_sha256=C.sha(__file__),assembled_sha256=x.assembled_sha256,actual_status_lifecycle_helper_sha256=C.sha(ROOT/'scripts/zangief/punch_status_lifecycle_v2.py'),typed_environment_helper_sha256=C.sha(ROOT/'scripts/zangief/punch_battle_stale_v2.py'),actual_native_staling_functions_untrapped=True,
            boundaries=['Actual qualified43 native constructors/callback stores/unchanged own-hook route/ordinary player/parser/main-before-interrupt execute with actual new source23 body/event resources supplied',
                'Independent catch/item availability and DObj/GPU caches are services; actual MotionID/Stat/A0C and native stale24/get/damage/update execute. Non1P header0 excludes actual1P5 branch',
                'Only native original audio-device submission is serviced, with exact JAL/caller range/resource41/43/340 checks and every call recorded',
                'Physical point/Size/sweep/victim damage/group bookkeeping, compiled51/File25/resource/heap/boot and GPU/gameplay are separate remaining gates'])
        save();print(json.dumps(dict(pass_all=True,constructors=12,body_frames=270,input_cases=20,rapid_cases=2,complete_native_gate=False)))
    except BaseException:result.update(exception=traceback.format_exc(),active_case=active,native_context=None if cpu is None else fault_context(cpu,'Z actual source23 body/input/PauseScript playback failure'));save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
