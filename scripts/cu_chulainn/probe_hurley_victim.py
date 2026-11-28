"""Prospective real fighter search/damage/group0 gate, not a compiled42 test.

Uses the passed own source/parser kernel and a supplied stock-kind0 one-box
victim. Native point transforms, broad phase, rectangle collision, damage
queue, hit log, stale queue and player statistics execute. DObj/cache/world
construction and impact sound submission remain declared fixture services.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import numpy as np
from SSB import N64,SSBtbl
from tests import test_cu_chulainn_signatures as C
from scripts.cu_chulainn import probe_hurley_runtime as P
from scripts.cu_chulainn.probe_hurley_physical import CuBodyMips,CuBodyRom
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.cu_chulainn.native_audit import worlds,local
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,PARTS,actor_size,map_contact_reset_arrays,fault_context
from scripts.rodman.kit_compiled_fixture import load_actual_body

PHYSICAL='ec9cf17aa979023b44e46ed9019806c5f654a6267bdb95a3771fa74c4cd24e10'
ROUTES='7d71fa23e9b5d3c22723457c67e42ce36f5baeeafca4a6e6f0c0ba6f109e6eb0'
V,VFP,VT,VCACHE,VATTR=(0x81700000+i*0x1000 for i in range(5))
BATTLE=0x81705000
ACACHE=0x81706000


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def cache(c,node,address,matrix):
    c.write(node+0x84,address);inverse=np.linalg.inv(matrix)
    for off in (5,6,7):c.write(address+off,1,1)
    for i in range(4):
        for j in range(4):
            c.float_at(address+0x50+i*16+j*4,float(matrix[j,i]))
            c.float_at(address+0x9C+i*16+j*4,float(inverse[j,i]))
    for i in range(3):c.float_at(address+0x90+i*4,float(np.linalg.norm(matrix[:3,i])))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--source-fit',type=Path,required=True)
    p.add_argument('--physical',type=Path,required=True);p.add_argument('--routes',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,prospective_only=True,rows=[]);cpu=None;active=None
    def save():(out/'native-hurley-victim.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        physical=read(a.physical);routes=read(a.routes);fit=a.source_fit.resolve();export=read(fit/'source-reexport.json')
        if (sha(a.physical),sha(a.routes),sha(fit/'source-reexport.json'))!=(PHYSICAL,ROUTES,P.SOURCE_EXPORT) or not physical['pass_all'] or not routes['pass_all']:
            raise ValueError('Actual passed physical804/routes48+12+4 and source27/16 required')
        kernel=a.physical.resolve().parent/'hurley-physical-fixture.bin';payload=kernel.read_bytes()
        if sha(kernel)!=physical['assembled_sha256'] or any(sha(fit/n)!=r['sha256']for n,r in export['files'].items()):raise ValueError('Actual same code/events/model/source BINs changed')
        for name,expected in (('hurley_runtime.py','cfec68f8b489edfdd1587033e1d22ae7a9fe28a90cec47d8f481a067f4ce2938'),('hurley_moves.py','7d46146b326cffe61069bedbf64f53dcdd2caf527a2d026bee6070c6a044d095')):
            if sha(ROOT/'scripts/cu_chulainn'/name)!=expected:raise ValueError('Frozen passed gameplay code/tuning changed')
        labels=dict(zip(('main_','display_','initial_script_','cleanup_empty_','cleanup_old_','actor_','model_','reflector',*STUDY),struct.unpack('>12I',payload[-48:])))
        C.CONFIG=SimpleNamespace(rom=a.capture.resolve()/'CuChulainn-signatures.z64',symbols=a.capture.resolve()/'symbols.log')
        if sha(C.CONFIG.rom)!=P.ROM or sha(C.CONFIG.symbols)!=physical['symbols_sha256']:raise ValueError('Actual own immutable native engine required')
        C.CuCompiledTests.setUpClass();case=C.CuCompiledTests();case.rom=CuBodyRom(C.CONFIG.rom)
        package=ROOT/'extra_characters/CuChulainn';baseline=read(fit.parent/'authoring.json')['baseline35_RAW']
        if len(baseline)!=35 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Original35 must remain unchanged/uninstalled')
        case.profile=read(package/'profile.json');model=(fit/'character.bin').read_bytes();main=(fit/'main.bin').read_bytes()
        offset=case.profile['engine']['attribute_offset'];attributes=main[offset:offset+case.profile['engine']['attribute_size']]
        case.size=struct.unpack_from('>f',attributes)[0];case.descriptor=model[case.profile['descriptor']['high_offset']:][:27*44]
        native={r['action']:r for r in read(fit.parent.parent/'inventory-v1.json')['actual_native_rows']}
        table=SSBtbl.fromROM(N64(case.rom.data));stock=struct.unpack_from('>I',case.rom.data,0x92610)[0]
        stock_main=bytes(table[case.rom.word(stock)].extract('data'));so=case.rom.word(stock+0x60);stock_attrs=stock_main[so:so+0x348]
        if len(stock_attrs)!=0x348:raise ValueError('Actual stock-kind0 victim attributes required')
        for facing in (-1,1):
            for slot,row in STUDY.items():
                tick=row['markers']['HIT_ON'];action=row['native_actions'][0]
                binding=dict(action=action,index=native[action]['index'],flags=0,slot=slot,binary=(fit/'animations'/(slot+'.bin')).read_bytes())
                for control in ('head_shaft_overlap','shaft_only','miss'):
                    active=dict(facing=facing,slot=slot,tick=tick,control=control)
                    c=CuBodyMips(case.rom);cpu=c;c.map(O,bytes(0x10000));c.map(ATTR,attributes);c.map(P.CODE,payload)
                    c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,case.own_id);c.write(FP+0x9C8,ATTR)
                    c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x8E8,TOP);c.write(FP+0x78,TOP+0x1C);c.write(FP+0x1B4,0x8000,2)
                    c.write(TOP+0x84,0x8100E000);map_contact_reset_arrays(case,c)
                    c.traps[0x800EB648]=lambda state:None # unrelated player material animation resource
                    c.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5]) # isolated fresh unstaled attack input
                    actor_size(case,c,1.);load_actual_body(case,c,binding,labels[slot],facing)
                    for _ in range(tick):c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
                    matrix=np.asarray(local([0,facing*math.pi/2,0,0,0,0,case.size,case.size,case.size]))@np.asarray(worlds(case.profile,binding['binary'],tick)[12])
                    c.map(ACACHE,bytes(0x200));cache(c,NODES+12*0x100,ACACHE,matrix)
                    centers=[];radii=[]
                    for i in range(4):
                        h=FP+0x294+i*0xC4
                        if c.read(h)!=1 or (c.read(h+4),c.read(h+8),c.read(h+12),c.read(h+0x10))!=(0,16,12 if i==0 else 8,0):raise ValueError('Actual native new4 group0/body16/12+8 parsed event differs')
                        for axis in range(3):c.write(h+0x44+axis*4,c.read(h+0x18+axis*4))
                        c.r[5]=h+0x44;c.run(0x800EDF24,a0=NODES+12*0x100,limit=160000)
                        centers.append(np.asarray([c.float_at(h+0x44+k*4)for k in range(3)]));radii.append(c.float_at(h+0x24))
                        # Explicit fresh-transfer position finalization; no
                        # swept travel or full battle frame is claimed here.
                        c.write(h,2)
                        for axis in range(3):c.write(h+0x50+axis*4,c.read(h+0x44+axis*4))
                    if control=='head_shaft_overlap':
                        delta=centers[1]-centers[0];distance=float(np.linalg.norm(delta));lo=max(0.,distance-radii[1]+2.);hi=min(distance,radii[0]-2.)
                        if lo>=hi:raise ValueError('Measured native head/first shaft have no genuine overlap control')
                        point=centers[0]+delta/distance*((lo+hi)/2);expected=12;expected_index=0
                    elif control=='shaft_only':point=centers[3];expected=8;expected_index=next(i for i in range(1,4)if np.linalg.norm(point-centers[i])<radii[i])
                    else:point=centers[0]+np.asarray([0,0,1.])*10000;expected=0;expected_index=None
                    c.map(V,bytes(0x100));c.map(VFP,bytes(0xC00));c.map(VT,bytes(0x100));c.map(VCACHE,bytes(0x200));c.map(VATTR,stock_attrs)
                    c.write(V+0x84,VFP);c.write(V+0x74,VT);c.write(VFP+4,V);c.write(VFP+8,0);c.write(VFP+0xC,1,1);c.write(VFP+0xD,1,1)
                    c.write(VFP+0x9C8,VATTR);c.float_at(VFP+0x81C,1.);c.write(VFP+0x8E8,VT);c.write(VT+4,V)
                    for off in (0x5AC,0x5B4,0x5B8,0x5BC):c.write(VFP+off,1)
                    c.write(VFP+0x5BC+4,4);c.write(VFP+0x5BC+8,VT)
                    for axis in range(3):c.float_at(VT+0x1C+axis*4,float(point[axis]));c.float_at(VFP+0x5BC+0x20+axis*4,1.)
                    vm=np.eye(4);vm[:3,3]=point;cache(c,VT,VCACHE,vm)
                    c.write(O+4,V);c.write(V+4,0);c.map(0x800466FC,struct.pack('>I',O))
                    c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10))
                    # Exact native player0 stale/stat fields and player1 damage
                    # fields, witnessed by EA614/EA98C stride0x74 instructions.
                    for off,n in ((0x54,4),(0x7C,20),(0xD0,4),(0xE4,8)):c.map(BATTLE+off,bytes(n))
                    c.map(0x801311A0,bytes(32));c.map(0x801311C0,bytes(4));c.map(0x801311C8,bytes(10*28))
                    av=[];ann=case.labels['PokemonAnnouncer.toggle_announcer_'];clang=case.labels['PokemonAnnouncer.clang_announcement_']
                    def announcer(state):
                        if state.r[31]!=clang+0x10:raise ValueError('Unexpected announcer AV caller')
                        state.r[2]=1
                    c.traps[ann]=announcer
                    original=case.labels['Command.set_hitbox_fgm_.apply_fgm_._original']
                    def sound(state):
                        if state.r[31]!=original+8:raise ValueError('Unexpected impact audio submission caller')
                        h=FP+0x294+(0 if expected_index is None else expected_index)*0xC4;flags=state.read(h+0x3C,2);kind=(flags>>9)&15;level=(flags>>13)&7
                        if kind>=8 or level>=3:raise ValueError('Actual hit sound descriptor outside original table')
                        wanted=struct.unpack('>H',case.rom.block(0x80128D00+kind*6+level*2,2))[0]
                        if state.r[4]!=wanted:raise ValueError('Original parsed impact audio resource differs')
                        av.append(dict(caller_return=hex(state.r[31]),actual_original_resource=wanted));state.r[2]=0
                    c.traps[0x800C8654]=sound
                    overlaps=[]
                    for i in range(4):c.r[5]=VFP+0x5BC;c.run(0x800EFBA4,a0=FP+0x294+i*0xC4,limit=180000);overlaps.append(bool(c.r[2]))
                    if (control=='head_shaft_overlap'and not all(overlaps[:2]))or(control=='shaft_only'and overlaps[0])or(control=='miss'and any(overlaps)):raise ValueError('Actual native collision control geometry differs')
                    queues=[]
                    for _ in range(2):c.run(0x800E4870,a0=V,limit=250000);queues.append(c.read(VFP+0x7F0))
                    if queues!=[expected,expected] or c.read(FP+0x7B0)!=expected or c.read(0x801311C0)!=bool(expected):raise ValueError('Actual victim queue/head priority/shared group once differs')
                    if [c.read(BATTLE+off)for off in (0x54,0xD0,0xE4,0xE8)]!=[expected,expected,expected,int(bool(expected))]:raise ValueError('Actual native player damage/combo statistics differ')
                    if len(av)!=bool(expected):raise ValueError('Impact AV submission count differs from actual unique hit')
                    if expected and c.read(0x801311C8+4)!=FP+0x294+expected_index*0xC4:raise ValueError('Actual hit log does not attribute first native head/shaft')
                    result['rows'].append(dict(**active,actual_native_sphere_rectangle_overlaps=overlaps,actual_victim_damage_queue=queues,actual_native_attack_damage=c.read(FP+0x7B0),actual_hitlog_count=c.read(0x801311C0),actual_first_hit_index=expected_index,actual_player_statistics=True,actual_native_stale_queue=True,explicit_AV_calls=av))
                    save()
        if len(result['rows'])!=24 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('All24 own controls/original35 unchanged required')
        result.update(pass_all=True,source_export_sha256=P.SOURCE_EXPORT,physical_proof_sha256=PHYSICAL,routes_proof_sha256=ROUTES,helper_sha256=sha(__file__),rom_sha256=P.ROM,stock_victim_attributes_sha256=hashlib.sha256(stock_attrs).hexdigest(),all35_canonical_unchanged=True,
            boundaries=['Own source/event DObj and fresh-transfer position finalization are supplied; actual point transforms/search/collision/damage queue/hitlog/stats/stale/group records execute',
                'Victim is a supplied stock-kind0 single1-unit normal hurtbox translated to measured real head/shaft overlap, shaft-only or far miss',
                'Fresh unstaled attack input and impact AV devices are explicit services; no damage/collision/stat function is trapped',
                'No whole battle frame, knockback/status response, fresh compiled42 File/constructors/resources/heap/GPU/live acceptance'])
        save();print(json.dumps(dict(pass_all=True,actual_victim_rows=24)))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else fault_context(cpu,'Cu prospective actual victim failure'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
