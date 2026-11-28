"""Bounded prospective own-ROM hurley lifecycle, draw and native reflection.

This does not qualify new compiled resources or physical victim damage. The
retained Cu fixture supplies allocation/status loading, stage queries and GPU
rendering. Native finite main, ellipsoid collision, reflector hit bookkeeping,
NONE direction and retained Cu initialization/cleanup/delegation execute.
"""
import argparse
import hashlib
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

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import numpy as np
from tests import test_cu_chulainn_signatures as C
from scripts.blitz_humanoid.profile import chain,target
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.cu_chulainn.hurley_moves import move_data
from scripts.cu_chulainn.hurley_runtime import runtime_source,model_constants
from scripts.cu_chulainn.native_audit import worlds,local
from tests.blitz_mips import float_word,CompiledRom

SOURCE_EXPORT='820080409abaa85f32d59d8a18409fc2a3445b70956f9217d638d1dc4f241a05'
ROM='d5a05f3e5a8ef32f4a82884649b2732d828f6c7be88391c861981ae506c07076'
BASE=0x81200000
CODE=0x81600000
POINT,PREV,MATRIX,SCALE=(0x81018000+i*0x100 for i in range(4))


class CuReflectRom(CompiledRom):
    @staticmethod
    def offset(address):
        # V1 actual PC0x80018F7C is resident syVectorMag3D, ROM0x19B7C.
        # Its exact64 bytes square/sum xyz, call real resident sqrtf0x80033510,
        # and return at18FB4 with delay18FB8. No vector/collision service trap.
        if 0x80018F7C<=address<0x80018FBC:return address-0x7FFFF400
        return CompiledRom.offset(address)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def assemble(case,folder,model,profile,report,geometry):
    events,fit=move_data(geometry)
    constants=model_constants(model,profile,report['model'])
    runtime=runtime_source(constants)
    (folder/'CuHurley.asm').write_bytes(runtime)
    (folder/'hurley_data.asm').write_bytes(events)
    primary=(ROOT/'src/Moveset.asm').read_text()
    macros=[]
    for name in('WAIT','HITBOX','END_HITBOXES','END'):
        m=re.search(r'^    macro '+name+r'\([^\n]*\) \{\n.*?^    \}',primary,re.M|re.S)
        if not m:raise ValueError('Missing exact primary Moveset macro '+name)
        macros.append(m.group())
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
    prelude=f'arch n64.cpu\nendian msb\ninclude "{include}"\n'
    prelude+='scope OS {\n macro align(size) {\n while (pc() % {size}) {\n db 0\n }\n }\n}\n'
    prelude+='scope Reflect {\n scope reflect_type {\n constant NONE(1)\n }\n}\n'
    prelude+=f'scope Character {{\n scope id {{\n constant CUCHULAINN({case.own_id})\n }}\n constant CUCHULAINN_file_4_ptr({case.model_slot})\n}}\n'
    prelude+='scope CuSpecials {\n'+''.join(f' constant {n}({case.label(n)})\n'for n in('initial_script_','display_','cleanup_'))+'}\n'
    exports=('main_','display_','initial_script_','cleanup_empty_','cleanup_old_','actor_','model_')
    trailer=[*(f'CuHurley.{n}'for n in exports),'CuHurleyData.head_reflector']
    asm=folder/'hurley-fixture.asm'
    asm.write_text(prelude+f'origin 0\nbase {CODE}\n'+runtime.decode()+'\nscope Moveset {\n'+'\n'.join(macros)+'\n}\n'+events.decode()+'\ndw '+','.join(trailer)+'\n',encoding='ascii',newline='\n')
    output=folder/'hurley-fixture.bin'
    with (folder/'bass.stdout.log').open('w')as stdout,(folder/'bass.stderr.log').open('w')as stderr:
        done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(output),str(asm)],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if done.returncode:raise RuntimeError('Prospective Cu BASS failed; preserve exact source/logs')
    binary=output.read_bytes()
    labels=dict(zip((*exports,'reflector'),struct.unpack('>'+str(len(trailer))+'I',binary[-4*len(trailer):])))
    return binary,labels,fit,constants


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser()
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--source-fit',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,prospective_only=True,phase_rows=[],cleanup_rows=[],display_rows=[],collision_rows=[],owner_direction_rows=[])
    cpu=None;active=None
    def save():(out/'native-hurley-probe.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        fitdir=a.source_fit.resolve()
        if sha(fitdir/'source-reexport.json')!=SOURCE_EXPORT:raise ValueError('Actual passed27/16 source-fit receipt required')
        report,geometry=read(fitdir/'source-reexport.json'),read(fitdir/'weapon-fit-inputs.json')
        if not report['pass_all'] or sha(fitdir/'weapon-fit-inputs.json')!=report['weapon_fit_inputs_sha256']:
            raise ValueError('Actual evaluated active source head cloud required')
        for n,r in report['files'].items():
            if sha(fitdir/n)!=r['sha256']:raise ValueError('Actual same-source exported payload changed: '+n)
        author=read(fitdir.parent/'authoring.json');baseline=author['baseline35_RAW']
        package=ROOT/'extra_characters/CuChulainn'
        if len(baseline)!=35 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Exact uninstalled35 baseline required')
        C.CONFIG=SimpleNamespace(rom=a.capture.resolve()/'CuChulainn-signatures.z64',symbols=a.capture.resolve()/'symbols.log')
        if sha(C.CONFIG.rom)!=ROM:raise ValueError('Exact immutable own Cu capture required')
        C.CuCompiledTests.setUpClass();case=C.CuCompiledTests();case.rom=CuReflectRom(C.CONFIG.rom)
        profile=read(package/'profile.json');model=(fitdir/'character.bin').read_bytes()
        payload,labels,fit,constants=assemble(case,out,model,profile,report,geometry)
        loaded=bytearray(model)
        for field in chain(model,profile['donor']['character']['table_head']):struct.pack_into('>I',loaded,field,BASE+target(model,field))

        def fixture(action=0xC3,tick=10.,port=0):
            nonlocal cpu
            c=case.fixture();cpu=c;c.map(CODE,payload);c.map(BASE,loaded)
            c.write(case.model_slot,BASE);c.write(C.FP+0x24,action);c.float_at(C.O+0x78,tick)
            c.write(C.FP+0xD,port,1);c.write(C.HAND+4,C.O);c.write(C.ROOT_NODE+4,C.O)
            c.write(C.ROOT_NODE+0x50,0);c.write(C.HAND+0x50,BASE+constants['HIGH_HAND_DL'])
            c.write(C.O+0x2C,labels['display_']);c.traps[0x800F293C]=lambda state:None
            c.traps[case.native_initial]=lambda state:None
            def wait(state):
                callback=state.read(C.FP+0xA0C)
                if callback:
                    state.run(callback,a0=C.O)
                state.write(C.FP+0xA0C,0)
                state.write(C.FP+0x24,0xA)
                state.float_at(C.O+0x78,0)
            c.traps[0x8013E1C8]=wait
            return c

        for port in range(4):
            for drawer in(0x800F293C,case.label('display_'),0x80112230):
                c=fixture(port=port);c.write(C.O+0x2C,drawer);c.r[3]=C.FP;seen=[]
                c.traps[case.native_initial]=lambda state:seen.append(state.r[3])
                c.run(labels['initial_script_'])
                expected=labels['display_'] if drawer in(0x800F293C,case.label('display_')) else drawer
                if seen!=[C.FP] or c.read(C.O+0x2C)!=expected:
                    raise ValueError('Retained native initialization/foreign draw hook preservation differs')
                result['display_rows'].append(dict(group='initial',port=port,prior_draw=drawer,installed_draw=expected,retained_initializer_tail=True))

        # Native finite main executes. Waiting is a supplied status-loader
        # boundary, with the actual cleanup callback invoked before reset.
        for port in range(4):
            for action in range(0xC1,0xC6):
                for tick in(-1.,0.,8.75,9.,13.75,14.,27.,30.):
                    active=dict(group='phase',port=port,action=action,tick=tick)
                    c=fixture(action,tick,port);c.float_at(C.FP+0x18,1.)
                    c.run(labels['main_'],a0=C.O)
                    enabled=9<=tick<14
                    if (c.read(C.FP+0x850)==labels['reflector'])!=enabled or bool(c.read(C.FP+0x18C)&0x04000000)!=enabled:
                        raise ValueError('Exact physical/reflection[9,14) native-main phase differs')
                    result['phase_rows'].append(dict(**active,active=enabled,native_finite_main_executed=True))
        for previous in(0,case.label('cleanup_')):
            for tick in(9.,14.):
                active=dict(group='cleanup',prior=previous,tick=tick)
                c=fixture(tick=9.);c.write(C.FP+0xA0C,previous);c.float_at(C.FP+0x18,1.)
                c.run(labels['main_'],a0=C.O)
                callback=c.read(C.FP+0xA0C)
                for i in range(4):c.write(C.FP+0x17C+4*i,0x771100+i)
                c.run(callback,a0=C.O)
                expected=case.label('cleanup_') if previous else 0
                if c.read(C.FP+0x850) or c.read(C.FP+0x18C)&0x04000000 or c.read(C.FP+0xA0C)!=expected:
                    raise ValueError('Own descriptor cleanup/prior callback restoration differs')
                flags=[c.read(C.FP+0x17C+4*i)for i in range(4)]
                if flags!=([0]*4 if previous else [0x771100+i for i in range(4)]):raise ValueError('Retained B flags changed outside its explicit predecessor cleanup')
                result['cleanup_rows'].append(dict(**active,prior_callback_restored=True,old_flags=flags))
        for foreign in('descriptor','cleanup','GObj_FP','FP_backlink','kind','status'):
            c=fixture();active=dict(group='foreign_main',mutation=foreign)
            if foreign=='descriptor':c.write(C.FP+0x850,0x8101E000);c.write(C.FP+0x18C,0xA55A1234)
            elif foreign=='cleanup':c.write(C.FP+0xA0C,0x800D8CCC)
            elif foreign=='GObj_FP':c.write(C.O+0x84,C.OFP)
            elif foreign=='FP_backlink':c.write(C.FP+4,C.OTHER)
            elif foreign=='kind':c.write(C.FP+8,0)
            else:c.write(C.FP+0x24,0xE4)
            c.float_at(C.FP+0x18,1.);write_start=len(c.writes)
            c.run(labels['main_'],a0=C.O)
            if foreign=='descriptor':
                if (c.read(C.FP+0x850),c.read(C.FP+0x18C))!=(0x8101E000,0xA55A1234):raise ValueError('Foreign reflector/flags overwritten')
            elif foreign=='cleanup':
                if c.read(C.FP+0xA0C)!=0x800D8CCC or c.read(C.FP+0x850):raise ValueError('Foreign status cleanup overwritten')
            elif any(C.FP<=address<C.FP+0xC00 for address,size in c.writes[write_start:]):
                raise ValueError('Stale main wrote into foreign actor/status')
            result['cleanup_rows'].append(dict(**active,foreign_state_preserved=True))

        # Direct native render is a sink; every borrow and restoration boundary
        # is observed, including recursive, part replacement and model changes.
        for port in range(4):
            for tick in(-1.,0.,2.75,3.,9.,14.,26.75,27.,30.):
                c=fixture(tick=tick,port=port);seen=[]
                c.traps[0x800F293C]=lambda state:seen.append(state.read(C.HAND+0x50))
                c.run(labels['display_'],a0=C.O)
                expected=BASE+constants['HAND_HURL' if 3<=tick<27 else 'HIGH_HAND_DL']
                if seen!=[expected] or c.read(C.HAND+0x50)!=BASE+constants['HIGH_HAND_DL']:
                    raise ValueError('Visibility[3,27)/synchronous restoration differs')
                result['display_rows'].append(dict(port=port,tick=tick,draw_DL=seen[0],restored=True))
        mutations=('FP_backlink','GObj_FP','kind','model_base','hand_pointer','root_pointer','hand_owner','root_owner','hand_DL','root_DL','high_descriptor','low_descriptor','stamp','status','recursive')
        for mutation in mutations[:13]:
            active=dict(group='pre_draw_guard',mutation=mutation);c=fixture();seen=[]
            if mutation=='FP_backlink':c.write(C.FP+4,C.OTHER)
            elif mutation=='GObj_FP':c.write(C.O+0x84,C.OFP)
            elif mutation=='kind':c.write(C.FP+8,0)
            elif mutation=='model_base':c.write(case.model_slot,0)
            elif mutation=='hand_pointer':c.write(C.FP+0x928,C.HAND+0x100)
            elif mutation=='root_pointer':c.write(C.FP+0x8F8,C.ROOT_NODE+0x100)
            elif mutation=='hand_owner':c.write(C.HAND+4,C.OTHER)
            elif mutation=='root_owner':c.write(C.ROOT_NODE+4,C.OTHER)
            elif mutation=='hand_DL':c.write(C.HAND+0x50,BASE+0x100)
            elif mutation=='root_DL':c.write(C.ROOT_NODE+0x50,BASE+0x100)
            elif mutation=='high_descriptor':c.write(BASE+constants['HIGH_HAND_FIELD'],0)
            elif mutation=='low_descriptor':c.write(BASE+constants['LOW_HAND_FIELD'],0)
            else:c.write(BASE+constants['STAMP_OFFSET'],0)
            start=len(c.writes);c.traps[0x800F293C]=lambda state:seen.append(state.read(C.HAND+0x50))
            c.run(labels['display_'],a0=C.O)
            if len(seen)!=1 or seen[0]==BASE+constants['HAND_HURL'] or any(address in(C.HAND+0x50,C.ROOT_NODE+0x50)for address,size in c.writes[start:]):
                raise ValueError('Failed model/anatomy/ownership guard borrowed a foreign joint')
            result['display_rows'].append(dict(**active,no_borrow_or_stale_write=True))
        for mutation in mutations:
            active=dict(group='post_draw_ownership',mutation=mutation);c=fixture();after=[];seen=[]
            def draw(state):
                seen.append(state.read(C.HAND+0x50))
                if mutation=='FP_backlink':state.write(C.FP+4,C.OTHER)
                elif mutation=='GObj_FP':state.write(C.O+0x84,C.OFP)
                elif mutation=='kind':state.write(C.FP+8,0)
                elif mutation=='model_base':state.write(case.model_slot,0)
                elif mutation=='hand_pointer':state.write(C.FP+0x928,C.HAND+0x100)
                elif mutation=='root_pointer':state.write(C.FP+0x8F8,C.ROOT_NODE+0x100)
                elif mutation=='hand_owner':state.write(C.HAND+4,C.OTHER)
                elif mutation=='root_owner':state.write(C.ROOT_NODE+4,C.OTHER)
                elif mutation=='hand_DL':state.write(C.HAND+0x50,BASE+0x100)
                elif mutation=='root_DL':state.write(C.ROOT_NODE+0x50,BASE+0x100)
                elif mutation=='high_descriptor':state.write(BASE+constants['HIGH_HAND_FIELD'],0)
                elif mutation=='low_descriptor':state.write(BASE+constants['LOW_HAND_FIELD'],0)
                elif mutation=='stamp':state.write(BASE+constants['STAMP_OFFSET'],0)
                elif mutation=='status':state.write(C.FP+0x24,0xE4)
                elif len(seen)==1:
                    saved=(state.r.copy(),state.f.copy(),state.hi,state.lo,state.condition)
                    state.run(labels['display_'],a0=C.O)
                    state.r[:],state.f[:],state.hi,state.lo,state.condition=saved
                after.append(len(state.writes))
            c.traps[0x800F293C]=draw;c.run(labels['display_'],a0=C.O)
            if mutation in('status','recursive'):
                if c.read(C.HAND+0x50)!=BASE+constants['HIGH_HAND_DL']:raise ValueError('Still-owned borrow was not restored')
            elif any(address==C.HAND+0x50 for address,size in c.writes[after[-1]:]):
                raise ValueError('Stale draw restored through replaced model/anatomy/owner/DL')
            result['display_rows'].append(dict(**active,actual_draw_boundary_count=len(seen),post_draw_ownership_respected=True))

        # Actual native ellipsoid code receives inverse full animated hand FK,
        # actual facing/top Size, and actual axis scales. All active source and
        # packed head points are transformed to world first; identity tests do
        # not stand in for these native-axis/Size tests.
        for facing in(-1,1):
            for factor in(.5,1.,1.5):
                size=geometry['default_actor_size']*factor
                for row in geometry['actual60_active_source_head_rows']:
                    active=dict(group='native_collision',facing=facing,Size_factor=factor,slot=row['slot'],tick=row['tick'])
                    c=fixture(tick=row['tick']);desc=labels['reflector'];r=fit['reflector']
                    hand=np.asarray(worlds(profile,(fitdir/'animations'/(row['slot']+'.bin')).read_bytes(),row['tick'])[12],float)
                    top=np.asarray(local([0,facing*math.pi/2,0,100,-40,70,size,size,size]),float)
                    world=top@hand;inverse=np.linalg.inv(world)
                    for i in range(4):
                        for j in range(4):c.float_at(MATRIX+i*16+j*4,float(inverse[j,i]))
                    scales=np.linalg.norm(world[:3,:3],axis=0)
                    for i in range(3):c.float_at(SCALE+i*4,float(scales[i]))
                    sp=c.r[29]
                    for off,val in((0x10,MATRIX),(0x14,desc+8),(0x18,desc+20),(0x1C,SCALE),(0x20,2),(0x24,0),(0x28,0)):c.write(sp+off,val)
                    def collide(point,previous=None,hitsize=0):
                        a=world@np.asarray([*point,1.]);b=world@np.asarray([*(point if previous is None else previous),1.])
                        for i in range(3):c.float_at(POINT+4*i,float(a[i]));c.float_at(PREV+4*i,float(b[i]))
                        c.r[4:8]=[POINT,PREV,float_word(hitsize),3 if previous is not None else 1]
                        c.run(0x800EE750,limit=20000)
                        return bool(c.r[2])
                    points=geometry['head_native_points']+row['source_head_in_actual_native_hand_local']
                    for point in points:
                        if not collide(point):raise ValueError('Actual native transformed collision excludes measured head vertex '+str(point))
                    outside=[p for p in geometry['shaft_and_grip_native_points'] if sum(((x-y)/z)**2 for x,y,z in zip(p,r['center'],r['radii']))>1.5**2]
                    if not outside:raise ValueError('Actual grip/shaft outside control absent')
                    for point in outside:
                        if collide(point):raise ValueError('Head reflector includes measured behind-head shaft/grip point')
                    lo=list(r['center']);hi=list(lo);lo[0]-=r['radii'][0]*2;hi[0]+=r['radii'][0]*2
                    if not collide(hi,lo,2):raise ValueError('Actual native swept reflector collision missed crossing projectile')
                    result['collision_rows'].append(dict(**active,actual_native_head_points=len(points),actual_behind_head_shaft_misses=len(outside),native_swept_crossing=True,world_axis_scales=list(map(float,scales))))

        # Native reflected hit record/owner/stat flags and ordinary NONE facing
        # direction. Owner is preserved after our finite action cleans up.
        for facing in(-1,1):
            for damage in(12,24,25):
                c=fixture();active=dict(group='owner_direction',facing=facing,damage=damage)
                c.write(C.FP+0x850,labels['reflector']);c.write(C.FP+0x44,facing)
                c.write(C.WP+4,C.W);c.float_at(C.TOP+0x1C,-100);c.float_at(C.WTOP+0x1C,100)
                c.write(C.FP+0x28E,0x1234,2);c.write(C.FP+0x290,0x5678,2)
                c.write(C.WP+0x104,damage);c.float_at(C.WP+0x108,1.)
                c.r[4:8]=[C.WP,C.WP+0x100,C.FP,C.O];c.run(0x800E31B4)
                overloaded=damage>fit['reflector']['damage_resist']
                if c.read(C.WP+0x214)!=C.O or not c.read(C.WP+0x218,1)&0x20:
                    raise ValueError('Real native reflector-hit owner/stat record differs')
                if bool(c.read(C.FP+0x7D8))!=overloaded or c.read(C.WP+0x254)!=(0 if overloaded else C.O):
                    raise ValueError('Native ordinary resistance/overload ownership differs')
                c.float_at(C.WP+0x20,-25.);c.r[4:6]=[C.WP,C.FP];c.run(0x801680EC)
                if c.float_at(C.WP+0x20)!=25*facing:raise ValueError('Native NONE direction does not use own facing')
                owner=c.read(C.WP+0x254)
                c.write(C.FP+0xA0C,labels['cleanup_empty_']);c.run(labels['cleanup_empty_'],a0=C.O)
                if c.read(C.WP+0x254)!=owner or c.read(C.FP+0x850):raise ValueError('Action cleanup changed already-reflected projectile lifetime/owner')
                result['owner_direction_rows'].append(dict(**active,native_overload_recorded=overloaded,owner_after_cleanup=owner,reflected_world_velocity=25*facing))
        if any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Prospective runtime probe changed canonical35')
        result.update(pass_all=True,source_export_sha256=SOURCE_EXPORT,rom_sha256=ROM,symbols_sha256=sha(C.CONFIG.symbols),fighter_id=hex(case.own_id),fit=fit,display_constants=constants,
            helper_sha256=sha(__file__),runtime_helper_sha256=sha(ROOT/'scripts/cu_chulainn/hurley_runtime.py'),moves_helper_sha256=sha(ROOT/'scripts/cu_chulainn/hurley_moves.py'),assembled_sha256=sha(out/'hurley-fixture.bin'),
            boundaries=['Own baseline ROM only; prospective code is assembled into a declared fixture region, no new compiled File loading acceptance',
                'Actual native finite main/ellipsoid transformed and swept collision/reflection hit statistics/NONE direction execute',
                'DObj/model resource construction, native initialization tail and GPU draw are supplied services; native old Cu display/cleanup delegate bytes execute',
                'Real physical parser, victim damage/nonstacking, all six constructor/callback bindings, native model loader and boot/heap still require separate captured qualification',
                'Projectile-manager frame lifecycle/nonreflectable dispatch and native overload shieldbreak status remain pending; only actual reflector hit record/owner retention/direction are proved here'],
            live_gameplay_verified=False,GPU_output_verified=False,new_physical_damage_or_compiled_character_qualified=False)
        save();print(json.dumps(dict(pass_all=True,phase_rows=len(result['phase_rows']),collision_rows=len(result['collision_rows']),display_rows=len(result['display_rows']))))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else dict(pc=hex(cpu.pc),registers=list(map(hex,cpu.r)),last_reads=list(map(hex,cpu.reads[-32:])),last_writes=[(hex(x),n)for x,n in cpu.writes[-32:]]))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
