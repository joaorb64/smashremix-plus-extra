"""Prospective own callback binding through actual common constructors/hook.

Only the originally zero Cu table cell is overlaid with the new adjunct. The
passed runtime/event kernel prefix remains byte exact. Common action rows,
staling IDs, native hook code and all other character cells remain unchanged.
Resource/body construction is supplied from actual own source16 clips; this
does not claim fresh compiled File/table qualification.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_cu_chulainn_signatures as C
from tests.blitz_mips import word_float
from scripts.cu_chulainn import probe_hurley_runtime as P
from scripts.cu_chulainn.hurley_contract import binding_runtime_source
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.cu_chulainn.hurley_runtime import model_constants
from scripts.cu_chulainn.hurley_compiled import CuConstructorRom
from scripts.cu_chulainn.probe_hurley_physical import CuBodyMips
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,actor_size,map_contact_reset_arrays,body_pose,fault_context
from scripts.rodman.kit_compiled_fixture import load_actual_body

PHYSICAL='ec9cf17aa979023b44e46ed9019806c5f654a6267bdb95a3771fa74c4cd24e10'
MODEL_BASE=0x81800000 # Separate from body SCRIPT/ARRAY/COMMON/DESC812xxxxx


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--source-fit',type=Path,required=True)
    p.add_argument('--physical',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);result=dict(pass_all=False,prospective_only=True,rows=[],guard_rows=[])
    cpu=None;active=None
    def save():(out/'native-hurley-binding.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        physical=read(a.physical);fit=a.source_fit.resolve();export=read(fit/'source-reexport.json')
        if sha(a.physical)!=PHYSICAL or not physical['pass_all']or sha(fit/'source-reexport.json')!=P.SOURCE_EXPORT:raise ValueError('Actual passed source27/16/physical804 required')
        frozen=a.physical.resolve().parent;old=(frozen/'hurley-physical-fixture.bin').read_bytes()
        if sha(frozen/'hurley-physical-fixture.bin')!=physical['assembled_sha256']or out.parent!=frozen.parent:raise ValueError('Exact passed kernel and sibling BASS include context required')
        if any(sha(fit/n)!=r['sha256']for n,r in export['files'].items()):raise ValueError('Actual source-fit payload changed')
        prefix=(frozen/'hurley-physical-fixture.asm').read_text().rsplit('\ndw ',1)[0]
        fields=('CuHurley.main_','CuHurley.display_','CuHurley.initial_script_','CuHurley.cleanup_empty_','CuHurley.cleanup_old_','CuHurley.actor_','CuHurley.model_','CuHurleyData.head_reflector',*('CuHurleyData.'+s.lower()for s in STUDY),'CuHurleyBinding.on_action_changed_')
        asm=out/'binding-fixture.asm';asm.write_bytes(prefix.encode('ascii')+binding_runtime_source()+('\ndw '+','.join(fields)+'\n').encode('ascii'))
        binary=out/'binding-fixture.bin'
        with (out/'bass.stdout.log').open('w')as stdout,(out/'bass.stderr.log').open('w')as stderr:
            done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(asm)],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if done.returncode:raise RuntimeError('Actual callback adjunct assembly failed')
        payload=binary.read_bytes()
        if payload[:len(old)-48]!=old[:-48]:raise ValueError('Proven runtime/event kernel prefix changed')
        names=('main_','display_','initial_script_','cleanup_empty_','cleanup_old_','actor_','model_','reflector',*STUDY,'binding_')
        labels=dict(zip(names,struct.unpack('>13I',payload[-52:])))
        C.CONFIG=SimpleNamespace(rom=a.capture.resolve()/'CuChulainn-signatures.z64',symbols=a.capture.resolve()/'symbols.log')
        if sha(C.CONFIG.rom)!=P.ROM or sha(C.CONFIG.symbols)!=physical['symbols_sha256']:raise ValueError('Actual immutable own native capture required')
        C.CuCompiledTests.setUpClass();case=C.CuCompiledTests();case.rom=CuConstructorRom(C.CONFIG.rom)
        package=ROOT/'extra_characters/CuChulainn';baseline=read(fit.parent/'authoring.json')['baseline35_RAW']
        if len(baseline)!=35 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Original35 must remain uninstalled')
        field=case.labels['Character.on_action_changed.table']+case.own_id*4
        if case.rom.word(field)!=0 or (case.rom.word(0x800E7AA4),case.rom.word(0x800E7AA8))!=(0x0C125FFC,0):raise ValueError('Actual unused own hook cell/shared hook instruction differs')
        case.profile=read(package/'profile.json');model=(fit/'character.bin').read_bytes();main=(fit/'main.bin').read_bytes()
        offset=case.profile['engine']['attribute_offset'];attributes=main[offset:offset+case.profile['engine']['attribute_size']]
        case.size=struct.unpack_from('>f',attributes)[0];case.descriptor=model[case.profile['descriptor']['high_offset']:][:27*44]
        constants=model_constants(model,case.profile,export['model']);loaded=bytearray(model)
        internal=chain(model,case.profile['donor']['character']['table_head'])
        for at in internal:struct.pack_into('>I',loaded,at,MODEL_BASE+target(model,at))
        rows={action:dict(action=action,slot=slot,flags=0,binary=(fit/'animations'/(slot+'.bin')).read_bytes())for slot,row in STUDY.items()for action in row['native_actions']}
        rows[0xA]=dict(action=0xA,slot='IDLE',flags=1,binary=(fit/'animations/IDLE.bin').read_bytes())
        for action,row in rows.items():
            row['row_address']=0x80128DD8+action*20;words=struct.unpack('>5I',case.rom.block(row['row_address'],20));row['index']=words[0]>>22;row['callbacks']=words[1:]
            if action!=0xA and row['callbacks']!=(0x800D94C4,0,0x800D8CCC,0x800DDF44):raise ValueError('Original common finite callback tuple changed')
        def install_model(c):
            c.map(MODEL_BASE,loaded);c.map(case.model_slot,struct.pack('>I',MODEL_BASE))
            for j in case.profile['joints'][:25]:
                at=case.profile['descriptor']['high_offset']+j['index']*44+4;dl=target(model,at)if at in internal else 0
                c.write(NODES+j['index']*0x100+0x50,MODEL_BASE+dl if dl else 0)
        def fixture(facing):
            nonlocal cpu
            c=CuBodyMips(case.rom);cpu=c;c.map(O,bytes(0x10000));c.map(ATTR,attributes);c.map(P.CODE,payload)
            c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,case.own_id);c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF)
            c.write(FP+0x1B4,0x8000,2);c.write(FP+0x8E8,TOP);c.write(FP+0x78,TOP+0x1C);c.write(TOP+4,O);c.write(TOP+0x84,0x8100E000)
            map_contact_reset_arrays(case,c);actor_size(case,c,1.);c.map(field,struct.pack('>I',labels['binding_']))
            c.traps[0x800EB648]=lambda state:None;c.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5])
            c.traps[0x80146064]=lambda state:state.r.__setitem__(2,0) # independent unavailable item interrupt
            c.status_requests=[]
            def status(state):
                requested=state.r[5];row=rows.get(requested)
                if state.r[4]!=O or row is None or (word_float(state.r[6]),word_float(state.r[7]),state.read(state.r[29]+0x10))!=(0.,1.,0):raise ValueError('Unsupplied constructor/status ABI')
                previous=state.read(FP+0x24);callback=state.read(FP+0xA0C)
                if callback:state.run(callback,a0=O)
                state.write(FP+0xA0C,0);load_actual_body(case,state,row,labels.get(row['slot'],0),facing);install_model(state)
                saved=(state.r.copy(),state.f.copy(),state.hi,state.lo,state.condition)
                try:
                    state.r[29]-=0x180;state.r[17]=FP;state.r[16]=row['row_address']
                    state.run(0x800E7A30,stop_at=0x800E7AA4,limit=160000)
                    if tuple(state.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))!=row['callbacks']:raise ValueError('Real native original callback stores differ')
                    state.write(state.r[29]+0x94,requested);state.write(state.r[29]+0x50,previous)
                    state.run(0x800E7AA4,stop_at=0x800E7AAC,limit=160000)
                finally:state.r[:],state.f[:],state.hi,state.lo,state.condition=saved
                c.status_requests.append(requested)
            c.traps[0x800E6F24]=status
            load_actual_body(case,c,rows[0xA],0,facing);install_model(c)
            data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,case.rom.word(case.labels['Character.CUCHULAINN_character_struct']+0x64));c.write(FP+0x9C4,data)
            return c
        for facing in(-1,1):
            for expected,x,y in ((0xC1,80,80),(0xC2,80,25),(0xC3,80,0),(0xC4,80,-25),(0xC5,80,-80),(0xC7,0,80)):
                active=dict(facing=facing,expected_action=expected,stick=[x,y]);c=fixture(facing)
                c.write(FP+0x1C2,x&255,1);c.write(FP+0x1C3,y&255,1);c.run(0x8014FA50 if expected==0xC7 else 0x8014F760,a0=O,limit=240000)
                wanted=(labels['main_']if expected!=0xC7 else 0x800D94C4,0,0x800D8CCC,0x800DDF44)
                actual=tuple(c.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))
                tracks=decode_tracks(rows[expected]['binary'],26);error=max(abs(v-w)for i,values in enumerate(body_pose(c))for v,w in zip(values,unpack_pose(tracks[i].sample(1))))
                if c.status_requests!=[expected]or actual!=wanted or error>1e-4 or c.float_at(O+0x78)!=1. or c.read(FP+0x198)!=0 or c.read(FP+0x9D8):raise ValueError('Actual constructorâ†’shared hookâ†’own main/extra tick1 differs')
                result['rows'].append(dict(**active,actual_constructor_ran=True,actual_shared_hook_ran=True,actual_callbacks=list(actual),actual25_TRS_error=error,actual_clock=1.,all_shared_row_and_staling_bytes_unchanged=True))
        for label in ('valid','foreign_kind','broken_reciprocal','unrelated_up','status_mismatch','foreign_main','foreign_accessory','nonordinary_flags','foreign_root_owner','foreign_hand_owner','changed_model_stamp','changed_low_descriptor','NULL_model'):
            active=dict(group='own_adjunct_guard',control=label);c=fixture(1);c.write(FP+0x24,0xC3);c.write(FP+0x198,0)
            for off,value in ((0x9D4,0x800D94C4),(0x9DC,0),(0x9D8,0),(0x9E0,0x800D8CCC),(0x9E4,0x800DDF44)):c.write(FP+off,value)
            requested=0xC3
            if label=='foreign_kind':c.write(FP+8,1)
            elif label=='broken_reciprocal':c.write(O+0x84,FP+0x100)
            elif label=='unrelated_up':requested=0xC7;c.write(FP+0x24,requested)
            elif label=='status_mismatch':c.write(FP+0x24,0xC4)
            elif label=='foreign_main':c.write(FP+0x9D4,0x12345678)
            elif label=='foreign_accessory':c.write(FP+0x9D8,0x12345678)
            elif label=='nonordinary_flags':c.write(FP+0x198,1)
            elif label=='foreign_root_owner':c.write(NODES+4,O+0x200)
            elif label=='foreign_hand_owner':c.write(NODES+12*0x100+4,O+0x200)
            elif label=='changed_model_stamp':c.write(MODEL_BASE+constants['STAMP_OFFSET'],0)
            elif label=='changed_low_descriptor':c.write(MODEL_BASE+constants['LOW_HAND_FIELD'],0)
            elif label=='NULL_model':c.write(case.model_slot,0)
            previous=tuple(c.read(FP+off)for off in (0x9D4,0x9D8,0x9DC,0x9E0,0x9E4))
            c.r[5]=requested;c.run(labels['binding_'],a0=FP,limit=120000)
            after=tuple(c.read(FP+off)for off in (0x9D4,0x9D8,0x9DC,0x9E0,0x9E4))
            expected=(labels['main_'],*previous[1:])if label=='valid'else previous
            if after!=expected:raise ValueError('Own callback guard overwrote foreign/anatomy/accessory/nonforward state: '+label)
            result['guard_rows'].append(dict(**active,only_valid_own_main_replaced=label=='valid',all_other_callbacks_preserved=True))
        if len(result['rows'])!=12 or len(result['guard_rows'])!=13 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('All12 actual constructors/original35 unchanged required')
        result.update(pass_all=True,helper_sha256=sha(__file__),physical_proof_sha256=PHYSICAL,source_export_sha256=P.SOURCE_EXPORT,
            adjunct_source_sha256=hashlib.sha256(binding_runtime_source()).hexdigest(),assembled_sha256=sha(binary),proven_kernel_prefix_exact=True,
            single_own_originally_zero_hook_cell=hex(field),all_other_hook_table_cells_unmapped=True,no_a2_previous_action_dependency=True,
            boundaries=['Prospective one-own-cell overlay only; actual old-ROM constructors/shared callback stores/existing shared hook and own adjunct execute',
                'Actual source body/resource/DObj/model construction is supplied, native ordinary loader/player/extra tick1 execute',
                'Thirteen direct adjunct controls verify only valid own main is replaced, retaining all accessory/interrupt/physics/map and foreign/unrelated callbacks',
                'No new compiled File/table/model loader/heap/GPU/live qualification; complete newly compiled main playback remains separate'])
        save();print(json.dumps(dict(pass_all=True,actual_constructor_hook_rows=12)))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else fault_context(cpu,'Cu actual constructor/hook binding failure'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
