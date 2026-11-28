"""Prospective ordinary25 source playback/parser/physical contact bookkeeping.

Uses existing ordinary native harness operations with actual Cu attributes,
profile, clips, model and tuning. No Rodman pose/attributes/gameplay is imported.
This is not victim damage, new compiled File or gameplay acceptance.
"""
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
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import numpy as np
from tests import test_cu_chulainn_signatures as C
from scripts.cu_chulainn import probe_hurley_runtime as P
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.cu_chulainn.native_audit import worlds,local
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import chain,target
from scripts.rodman.kit_native_fixture import KitRom,KitMips,O,FP,TOP,ATTR,NODES,PARTS,actor_size,map_contact_reset_arrays,body_pose,fault_context
from scripts.rodman.kit_compiled_fixture import load_actual_body
from tests.blitz_mips import float_word

REFLECTION_HELPER='8e3252e54c77fc9702b1aa123e655fbde23433c2fb129d74741fb15f6a36ed81'


class CuBodyRom(KitRom):
    @staticmethod
    def offset(a):
        if 0x80018F7C<=a<0x80018FBC:return a-0x7FFFF400
        return KitRom.offset(a)


class CuBodyMips(KitMips,C.CuMips):
    """Existing native FPU operations; no permissive unsupported-op fallback."""


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--source-fit',type=Path,required=True);p.add_argument('--reflection-probe',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,prospective_only=True,body_rows=[],contact_rows=[],parsed_hitbox_rows=[],bookkeeping_rows=[],end_rows=[])
    cpu=None;active=None
    def save():(out/'native-hurley-physical.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        fitdir,probe=a.source_fit.resolve(),a.reflection_probe.resolve()
        passed=read(probe/'native-hurley-probe.json')
        if (not passed['pass_all'] or passed['helper_sha256']!=REFLECTION_HELPER or sha(Path(P.__file__))!=REFLECTION_HELPER
                or passed['source_export_sha256']!=P.SOURCE_EXPORT or passed['rom_sha256']!=P.ROM
                or sha(probe/'hurley-fixture.bin')!=passed['assembled_sha256']):
            raise ValueError('Actual passed same-source own-ROM reflection/draw gate required first')
        for helper,key in(('hurley_runtime.py','runtime_helper_sha256'),('hurley_moves.py','moves_helper_sha256')):
            if sha(ROOT/'scripts/cu_chulainn'/helper)!=passed[key]:raise ValueError('Frozen actually tested runtime/events changed')
        report=read(fitdir/'source-reexport.json');geometry=read(fitdir/'weapon-fit-inputs.json')
        if sha(fitdir/'source-reexport.json')!=P.SOURCE_EXPORT:raise ValueError('Exact actual27/16 source export required')
        if (sha(fitdir/'weapon-fit-inputs.json')!=report['weapon_fit_inputs_sha256']
                or any(sha(fitdir/n)!=r['sha256'] for n,r in report['files'].items())):
            raise ValueError('Actual source-fit model/Main/all16 clips and weapon-fit payloads changed')
        C.CONFIG=SimpleNamespace(rom=a.capture.resolve()/'CuChulainn-signatures.z64',symbols=a.capture.resolve()/'symbols.log')
        C.CuCompiledTests.setUpClass();case=C.CuCompiledTests();case.rom=CuBodyRom(C.CONFIG.rom)
        if sha(C.CONFIG.rom)!=P.ROM or sha(C.CONFIG.symbols)!=passed['symbols_sha256']:raise ValueError('Same immutable own native engine required')
        package=ROOT/'extra_characters/CuChulainn';author=read(fitdir.parent/'authoring.json');baseline=author['baseline35_RAW']
        if len(baseline)!=35 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Canonical35 must remain uninstalled/exact')
        case.profile=read(package/'profile.json');model=(fitdir/'character.bin').read_bytes();main=(fitdir/'main.bin').read_bytes()
        offset=case.profile['engine']['attribute_offset'];attributes=main[offset:offset+case.profile['engine']['attribute_size']]
        case.size=struct.unpack_from('>f',attributes)[0];case.descriptor=model[case.profile['descriptor']['high_offset']:][:27*44]
        poison=case.labels['Size.fix_damage_._poison']
        coefficient_words=[case.rom.word(poison-8),case.rom.word(poison-4)]
        if coefficient_words!=[0x3C183F33,0x3C183FA6] or case.rom.word(poison+0x10)!=0x460031A4:
            raise ValueError('Actual captured native poison/giant damage LUI coefficients or CVT.W.S changed')
        coefficients=[struct.unpack('>f',struct.pack('>I',(w&65535)<<16))[0]for w in coefficient_words]
        result['actual_native_Size_damage']=dict(poison_label=hex(poison),coefficient_instruction_words=list(map(hex,coefficient_words)),
            poison_multiplier=coefficients[0],giant_multiplier=coefficients[1],native_round_to_nearest_even=True,source_script_damage_unchanged=True)
        source=(probe/'hurley-fixture.asm').read_text()
        if out.parent!=probe.parent:raise ValueError('Sibling output keeps the executed BASS relative include path exact')
        prefix,trailer=source.rsplit('\ndw ',1)
        exports=trailer.strip()+','+','.join('CuHurleyData.'+slot.lower()for slot in STUDY)+'\n'
        asm=out/'hurley-physical-fixture.asm';asm.write_text(prefix+'\ndw '+exports,encoding='ascii',newline='\n')
        binary_path=out/'hurley-physical-fixture.bin'
        with (out/'bass.stdout.log').open('w')as stdout,(out/'bass.stderr.log').open('w')as stderr:
            done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary_path),str(asm)],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if done.returncode:raise RuntimeError('Actual same-runtime/event export-table assembly failed')
        payload=binary_path.read_bytes();labels=dict(zip(('main_','display_','initial_script_','cleanup_empty_','cleanup_old_','actor_','model_','reflector',*STUDY),struct.unpack('>12I',payload[-48:])))
        old=(probe/'hurley-fixture.bin').read_bytes()
        if payload[:-48]!=old[:-32] or payload[-48:-16]!=old[-32:]:raise ValueError('Only four existing event addresses may be appended; executed code/data must be identical')
        loaded=bytearray(model)
        for field in chain(model,case.profile['donor']['character']['table_head']):struct.pack_into('>I',loaded,field,P.BASE+target(model,field))
        native={r['action']:r for r in read(fitdir.parent.parent/'inventory-v1.json')['actual_native_rows']}
        bindings={action:dict(action=action,index=native[action]['index'],flags=0,slot=slot,binary=(fitdir/'animations'/(slot+'.bin')).read_bytes())for slot,row in STUDY.items()for action in row['native_actions']}
        for facing in(-1,1):
            for factor in(.5,1.,2.):
                for slot,row in STUDY.items():
                    action=row['native_actions'][0];binding=bindings[action]
                    active=dict(group='whole_body_parser',slot=slot,action=action,facing=facing,Size_factor=factor)
                    c=CuBodyMips(case.rom);cpu=c;c.map(O,bytes(0x10000));c.map(ATTR,attributes);c.map(P.CODE,payload);c.map(P.BASE,loaded)
                    c.map(case.model_slot,struct.pack('>I',P.BASE));c.write(O+0x84,FP);c.write(O+0x74,TOP)
                    c.write(FP+4,O);c.write(FP+8,case.own_id);c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF)
                    c.write(FP+0x8E8,TOP) # actual Size routine dereferences joints[TopN] before body construction
                    c.write(FP+0x78,TOP+0x1C);c.write(FP+0x1B4,0x8000,2);c.write(TOP+0x84,0x8100E000)
                    map_contact_reset_arrays(case,c)
                    c.traps[0x800EB648]=lambda state:None
                    c.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5])
                    actor_size(case,c,factor)
                    load_actual_body(case,c,binding,labels[slot],facing)
                    for j in case.profile['joints'][:25]:
                        field=case.profile['descriptor']['high_offset']+j['index']*44+4
                        dl=target(model,field) if field in set(chain(model,case.profile['donor']['character']['table_head'])) else 0
                        c.write(NODES+j['index']*0x100+0x50,P.BASE+dl if dl else 0)
                    finish=[]
                    def wait(state):
                        callback=state.read(FP+0xA0C)
                        if callback:state.run(callback,a0=O)
                        state.write(FP+0xA0C,0);state.write(FP+0x24,0xA);finish.append(True)
                    c.traps[0x8013E1C8]=wait
                    tracks=decode_tracks(binding['binary'],26)
                    boxes=passed['fit']['spear_up' if slot=='SPEAR_UP_TILT' else 'hurley']
                    clouds=[geometry['spear_head_native_points'] if slot=='SPEAR_UP_TILT' else geometry['head_native_points']]
                    clouds+=[geometry['spear_shaft_native_points'] if slot=='SPEAR_UP_TILT' else geometry['shaft_and_grip_native_points']]*3
                    # Native full source playback, exact ordinary0 flags; initial
                    # frame0 then every integer through finite EOF observed.
                    for tick in range(row['duration']+1):
                        if tick:
                            c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
                        error=max(abs(v-w)for i,values in enumerate(body_pose(c))for v,w in zip(values,unpack_pose(tracks[i].sample(tick))))
                        if error>1e-4:raise ValueError('Actual native25 playback differs from own source BIN '+str((slot,tick,error)))
                        enabled=row['markers']['HIT_ON']<=tick<row['markers']['HIT_OFF']
                        if [bool(c.read(FP+0x294+i*0xC4))for i in range(4)]!=[enabled]*4:
                            raise ValueError('Actual native parser physical interval/count differs')
                        result['body_rows'].append(dict(**active,tick=tick,native25_TRS_error=error,actual_flags=c.read(FP+0x198),actual_four_hitboxes=enabled))
                        if enabled:
                            matrix=np.asarray(local([0,facing*math.pi/2,0,0,0,0,case.size*factor,case.size*factor,case.size*factor]))@np.asarray(worlds(case.profile,binding['binary'],tick)[12])
                            node=NODES+12*0x100;cache=PARTS+12*0x80;c.write(cache+5,1,1)
                            for r in range(4):
                                for col in range(4):c.float_at(cache+0x50+(col*4+r)*4,float(matrix[r,col]))
                            for index,box in enumerate(boxes):
                                hit=FP+0x294+index*0xC4
                                damage=box['damage'] if factor==1 else round(box['damage']*coefficients[0 if factor<1 else 1])
                                fields=(c.read(hit+4),c.read(hit+8),c.read(hit+12),c.read(hit+0x10),c.read(hit+0x14))
                                if tick==row['markers']['HIT_ON']:
                                    result['parsed_hitbox_rows'].append(dict(**active,tick=tick,index=index,actual_group_joint_damage_element_node=list(fields),
                                        script_damage=box['damage'],expected_native_Size_damage=damage,expected_hand_node=node))
                                if fields!=(0,16,damage,0,node):
                                    raise ValueError('Actual group0/strong-head-first/element0/native hand fields differ')
                                if abs(c.float_at(hit+0x24)-box['radius']*factor)>1e-4:raise ValueError('Native default Size or optional Size applied more than once')
                                for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                                c.r[5]=hit+0x44;c.run(0x800EDF24,a0=node,limit=160000)
                                center=np.asarray([c.float_at(hit+0x44+i*4)for i in range(3)])
                                cloud=np.asarray(clouds[index],float)
                                # Head sphere contains its complete attributed
                                # head. Shaft coverage is a union of all3spheres.
                                if index==0 and float(np.linalg.norm(cloud@matrix[:3,:3].T+matrix[:3,3]-center,axis=1).max())>c.float_at(hit+0x24)+1e-4:
                                    raise ValueError('Actual native world hit center/radius misses attributed head')
                            centers=np.asarray([[c.float_at(FP+0x294+i*0xC4+0x44+k*4)for k in range(3)]for i in range(1,4)])
                            shaft=np.asarray(clouds[1],float)@matrix[:3,:3].T+matrix[:3,3]
                            radii=np.asarray([c.float_at(FP+0x294+i*0xC4+0x24)for i in range(1,4)])
                            margin=float((np.linalg.norm(shaft[:,None,:]-centers[None,:,:],axis=2)-radii).min(axis=1).max())
                            if margin>1e-4:raise ValueError('Actual native shaft sphere union misses actual packed shaft/grip')
                            result['contact_rows'].append(dict(**active,tick=tick,actual_head_and_shaft_world_cloud_covered=True,shaft_maximum_outside=margin))
                            if tick==row['markers']['HIT_ON']:
                                victim=0x8100E800;c.map(0x801311A0,struct.pack('>8I',*(0xA1000000+i for i in range(8))))
                                toggle=case.labels['PokemonAnnouncer.toggle_announcer_'];clang=case.labels['PokemonAnnouncer.clang_announcement_'];av=[]
                                def announcer_off(state):
                                    if state.r[31]!=clang+0x10:raise ValueError('Only exact native contact AV-toggle boundary may be serviced')
                                    av.append(True);state.r[2]=1
                                c.traps[toggle]=announcer_off
                                for repeat in range(2):
                                    c.r[4:8]=[FP,0,victim,0];c.write(c.r[29]+0x10,0);c.write(c.r[29]+0x14,0);c.run(0x800E26BC,limit=160000)
                                for i in range(4):
                                    record=FP+0x294+i*0xC4+0x5C
                                    if [c.read(record+j*8)for j in range(4)]!=[victim,0,0,0] or not c.read(record+4)&0x80000000:
                                        raise ValueError('Native shared group0 repeated victim bookkeeping differs')
                                if len(av)!=2 or [c.read(0x801311A0+i*4)for i in range(8)]!=[0]*4+[0xA1000000+i for i in range(4,8)]:
                                    raise ValueError('Real contact record reset/neighbor arrays differ')
                                result['bookkeeping_rows'].append(dict(**active,actual_two_native_calls=True,all_four_group0_records_linked_once=True,victim_damage_not_executed=True,explicit_announcer_AV_calls=len(av)))
                        # Frame0 is the source/load observation, before the
                        # ordinary battle update dispatches a finite main.
                        if tick:c.run(0x800D94C4 if slot=='SPEAR_UP_TILT' else labels['main_'],a0=O,limit=160000)
                    if len(finish)!=1 or c.read(FP+0x24)!=0xA or c.read(FP+0x850) or any(c.read(FP+0x294+i*0xC4)for i in range(4)):
                        raise ValueError('Actual finite native main/cleanup/physical end differs')
                    result['end_rows'].append(dict(**active,actual_native_finite_Wait=True,all_four_hitboxes_off=True,owned_reflector_cleared=True))
        expected=6*sum(row['duration']+1 for row in STUDY.values())
        if len(result['body_rows'])!=expected or len(result['bookkeeping_rows'])!=24 or len(result['end_rows'])!=24:
            raise ValueError('All four source bodies/facings/Size complete traces required')
        if any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Prospective native work changed canonical35')
        result.update(pass_all=True,source_export_sha256=P.SOURCE_EXPORT,reflection_probe_sha256=sha(probe/'native-hurley-probe.json'),rom_sha256=P.ROM,
            symbols_sha256=sha(C.CONFIG.symbols),fighter_id=hex(case.own_id),helper_sha256=sha(__file__),assembled_sha256=sha(binary_path),
            unchanged_runtime_and_events_from_actual_passed_probe=True,all35_canonical_RAW_unchanged=True,
            boundaries=['Generic ordinary25 DObj/AObj/resource construction is supplied; actual ownCu native reset/load/player/parser and Size routines execute',
                'Native point transformation executes with explicitly supplied actual decoded hand matrices; GPU transform-cache construction remains a service',
                'Actual native group0 victim bookkeeping and four reset arrays execute twice; collision search/victim damage/knockback are not claimed',
                'New compiled constructors/table stores/File resources/model loader/heap/boot and nonreflectable/projectile-manager overload routes remain separate gates'],live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,body_rows=len(result['body_rows']),contact_rows=len(result['contact_rows']),bookkeeping_rows=24)))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else fault_context(cpu,'Cu prospective physical failure'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
