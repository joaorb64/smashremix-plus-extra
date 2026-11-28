"""Actual own-ROM reflectable gate, weapon manager and overload status route.

One declared weapon/world, original Cu attributes and actual animated hand
matrix caches. The native broad phase, can_reflect branch, local collision,
hit statistics, owner transfer, old spear reflect callback and finite lifetime
run. Resource/DObj construction, stage/AV/status loading stay explicit services.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import numpy as np
from tests import test_cu_chulainn_signatures as C
from scripts.cu_chulainn import probe_hurley_runtime as P
from scripts.cu_chulainn.native_audit import worlds,local
from scripts.blitz_humanoid.profile import chain,target

PROBE='720b15bebc48403a82566a05e21c2752177b821f8a122557998295d21d0e2a2b'
CACHE=0x8101D000
BATTLE=0x8101E000


class CuRouteRom(P.CuReflectRom):
    @staticmethod
    def offset(address):
        # V3 reached real resident DObj animation after the overload status.
        # Exact functionCCBC..CF68 (JRRA/delay), plus its referencedDE38..DE6C
        # float literals. Ordinary interpreter/FPU code remains native.
        if 0x8000CCBC<=address<0x8000CF6C or 0x8003DE38<=address<0x8003DE70:
            return address-0x7FFFF400
        return P.CuReflectRom.offset(address)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--source-fit',type=Path,required=True);p.add_argument('--reflection-probe',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,prospective_only=True,dispatch_rows=[],manager_rows=[],overload_rows=[])
    cpu=None;active=None
    def save():(out/'native-hurley-reflection-routes.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        fitdir,probe=a.source_fit.resolve(),a.reflection_probe.resolve()
        passed=read(probe/'native-hurley-probe.json')
        if sha(probe/'native-hurley-probe.json')!=PROBE or not passed['pass_all'] or sha(fitdir/'source-reexport.json')!=P.SOURCE_EXPORT:
            raise ValueError('Exact actual passed transformed-collision/lifecycle/source-fit receipts required')
        exported=read(fitdir/'source-reexport.json')
        if (sha(fitdir/'weapon-fit-inputs.json')!=exported['weapon_fit_inputs_sha256']
                or any(sha(fitdir/n)!=r['sha256'] for n,r in exported['files'].items())):
            raise ValueError('Actual source-fit model/Main/all16 clips and weapon-fit payloads changed')
        for name,key in(('hurley_runtime.py','runtime_helper_sha256'),('hurley_moves.py','moves_helper_sha256')):
            if sha(ROOT/'scripts/cu_chulainn'/name)!=passed[key]:raise ValueError('Actually tested code/tuning changed')
        payload=(probe/'hurley-fixture.bin').read_bytes()
        if sha(probe/'hurley-fixture.bin')!=passed['assembled_sha256']:raise ValueError('Actual same runtime/data kernel changed')
        labels=dict(zip(('main_','display_','initial_script_','cleanup_empty_','cleanup_old_','actor_','model_','reflector'),struct.unpack('>8I',payload[-32:])))
        C.CONFIG=SimpleNamespace(rom=a.capture.resolve()/'CuChulainn-signatures.z64',symbols=a.capture.resolve()/'symbols.log')
        if sha(C.CONFIG.rom)!=P.ROM or sha(C.CONFIG.symbols)!=passed['symbols_sha256']:raise ValueError('Same immutable own Cu native ROM/symbols required')
        C.CuCompiledTests.setUpClass();case=C.CuCompiledTests();case.rom=CuRouteRom(C.CONFIG.rom)
        # V4 reached the original ShieldBreak sound submission only after its
        # real status/body path. This fixture supplies AV devices, not audio
        # threads/heaps. Pin the actual caller JAL/delay and original ID0F;
        # no other native/gameplay caller may use this service.
        if (case.rom.word(0x801494F4),case.rom.word(0x801494F8))!=(0x0C009A70,0x2404000F):
            raise ValueError('Actual original ShieldBreak audio caller/resource changed')
        package=ROOT/'extra_characters/CuChulainn';profile=read(package/'profile.json')
        baseline=read(fitdir.parent/'authoring.json')['baseline35_RAW']
        if len(baseline)!=35 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Canonical35 remains uninstalled before actual reflection gates')
        model=(fitdir/'character.bin').read_bytes();main=(fitdir/'main.bin').read_bytes()
        attributes=main[profile['engine']['attribute_offset']:][:profile['engine']['attribute_size']]
        loaded=bytearray(model)
        for field in chain(model,profile['donor']['character']['table_head']):struct.pack_into('>I',loaded,field,P.BASE+target(model,field))
        geometry=read(fitdir/'weapon-fit-inputs.json');size=geometry['default_actor_size']

        def fixture(facing,slot,tick,can_reflect,damage):
            nonlocal cpu
            c=case.fixture();cpu=c;c.map(P.CODE,payload);c.map(P.BASE,loaded);c.map(C.ATTR,attributes)
            c.write(C.TOP+4,C.O) # native post-status animation player writes its parent GObj.anim_frame
            c.write(case.model_slot,P.BASE);c.write(C.FP+0x24,dict(HURLEY_HIGH=0xC1,HURLEY_MID=0xC3,HURLEY_LOW=0xC4)[slot])
            c.float_at(C.O+0x78,tick);c.write(C.FP+0x44,facing&0xFFFFFFFF)
            c.write(C.FP+0xC,2,1);c.write(C.FP+0xD,3,1);c.write(C.FP+0x12,6,1)
            c.write(C.FP+0x18,9);c.write(C.FP+0xB4C,2)
            c.write(C.ROOT_NODE+4,C.O);c.write(C.HAND+4,C.O);c.write(C.ROOT_NODE+0x50,0)
            c.write(C.HAND+0x50,P.BASE+passed['display_constants']['HIGH_HAND_DL'])
            c.write(C.FP+0x34,55);c.write(C.FP+0x5BC,0) # reflection-only control: no fighter hurtboxes supplied
            c.run(labels['main_'],a0=C.O)
            active=9<=tick<14
            if (c.read(C.FP+0x850)==labels['reflector'])!=active:raise ValueError('Same-source runtime reflector phase differs')
            matrix=np.asarray(local([0,facing*np.pi/2,0,0,0,0,size,size,size]))@np.asarray(worlds(profile,(fitdir/'animations'/(slot+'.bin')).read_bytes(),tick)[12])
            inverse=np.linalg.inv(matrix);scales=np.linalg.norm(matrix[:3,:3],axis=0)
            c.write(C.HAND+0x84,CACHE);c.map(CACHE,bytes(0x100))
            # Cache construction is supplied from exact own decoded animation;
            # native inverse-cache lookup/wrapper and actual collision execute.
            for off in(5,6,7):c.write(CACHE+off,1,1)
            for i in range(4):
                for j in range(4):
                    c.float_at(CACHE+0x50+i*16+j*4,float(matrix[j,i]))
                    c.float_at(CACHE+0x9C+i*16+j*4,float(inverse[j,i]))
            for i in range(3):c.float_at(CACHE+0x90+4*i,float(scales[i]))
            # The inherited fixture's throw-muzzle service accepts only the
            # old spear grip. Native ShieldBreak instead requests this actual
            # reflector center; run the real point API with the populated cache.
            c.traps.pop(0x800EDF24,None)
            center=matrix@np.asarray([*passed['fit']['reflector']['center'],1.])
            c.write(C.W+4,0);c.write(C.WP+4,C.W);c.write(C.WP+8,C.OTHER)
            c.write(C.WP+0x100,1);c.write(C.WP+0x104,damage);c.float_at(C.WP+0x108,1.)
            c.float_at(C.WP+0x128,2.);c.write(C.WP+0x144,1,1)
            c.write(C.WP+0x148,4 if can_reflect else 0,1);c.write(C.WP+0x150,1)
            for off in(0x154,0x160):
                for i in range(3):c.float_at(C.WP+off+4*i,float(center[i]))
            c.write(C.WP+0x268,17);c.float_at(C.WP+0x20,-25.)
            c.write(C.WP+0x290,case.rom.word(case.label('spear_projectile')+44))
            c.map(0x80046704,struct.pack('>I',C.W))
            c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10))
            c.map(0x801311A0,bytes(32))
            return c

        for facing in(-1,1):
            for slot in('HURLEY_HIGH','HURLEY_MID','HURLEY_LOW'):
                for tick in(8.75,9.,13.75,14.):
                    for can_reflect in(False,True):
                        active=dict(group='actual_search_dispatch',facing=facing,slot=slot,tick=tick,can_reflect=can_reflect)
                        c=fixture(facing,slot,tick,can_reflect,12)
                        c.run(0x800E4ED4,a0=C.O,limit=180000)
                        expected=can_reflect and 9<=tick<14
                        if bool(c.read(C.WP+0x254))!=expected or bool(c.read(C.WP+0x218,1)&0x20)!=expected:
                            raise ValueError('Actual native broad-phase/can_reflect/finite dispatch differs')
                        result['dispatch_rows'].append(dict(**active,actual_hit_search_ran=True,actual_reflected_hit_record=expected,
                            actual_original_attributes_broad_phase=True,reflection_only_no_hurt_collision_fixture=True))
                        if not expected:continue
                        c.run(0x80166BE4,a0=C.W,limit=180000)
                        if (c.read(C.WP+8),c.read(C.WP+0x254),c.read(C.WP+0x268))!=(C.O,0,17) or c.float_at(C.WP+0x20)!=25*facing:
                            raise ValueError('Actual projectile manager did not transfer owner/clear transient hit/retain lifetime and NONE direction')
                        if [c.read(C.WP+off,1)for off in(0x10,0x11,0x12)]!=[2,3,6] or c.read(C.WP+0x14)!=9 or c.read(C.WP+0x2BC)!=2:
                            raise ValueError('Actual manager did not copy new owner team/port/handicap/player/display roles')
                        # Leaving the action must not revoke already transferred
                        # projectile ownership or reset its remaining lifetime.
                        callback=c.read(C.FP+0xA0C);c.run(callback,a0=C.O)
                        c.run(case.label('spear_projectile_main_'),a0=C.W,limit=180000)
                        if c.read(C.WP+8)!=C.O or c.read(C.WP+0x268)!=16 or c.read(C.FP+0x850):
                            raise ValueError('Actual finite projectile lifetime/owner survives source action cleanup incorrectly')
                        result['manager_rows'].append(dict(**active,actual_manager_owner=C.O,transient_reflect_gobj_cleared=True,
                            actual_spear_callback_none_direction=25*facing,lifetime_before_after=[17,16],
                            actual_reflected_damage=c.read(C.WP+0x104),owner_survives_action_cleanup=True))

        for facing in(-1,1):
            for damage in(24,25):
                active=dict(group='native_overload',facing=facing,damage=damage)
                c=fixture(facing,'HURLEY_MID',10.,True,damage);c.run(0x800E4ED4,a0=C.O,limit=180000)
                if bool(c.read(C.FP+0x7D8))!=(damage==25):raise ValueError('Actual search/stat resistance threshold differs')
                # Explicit AV effect sink only; real shield-break constructor,
                # native point lookup, native SetAir and cleanup route continue.
                effects=[];sounds=[];c.traps[0x8010155C]=lambda state:effects.append(tuple(state.r[4:6]))
                def audio_submission(state):
                    if (state.pc,state.r[31],state.r[4])!=(0x800269C0,0x801494FC,0xF):
                        raise ValueError('Undeclared audio device caller/resource '+str((hex(state.pc),hex(state.r[31]),hex(state.r[4]))))
                    sounds.append(dict(caller_return=hex(state.r[31]),original_FGM_ID=state.r[4],device_submission_only=True))
                    state.r[2]=0 # no audio-player allocation supplied by this fixture
                c.traps[0x800269C0]=audio_submission
                before=len(c.statuses);c.run(0x800E61EC,a0=C.O,limit=240000)
                if damage==25:
                    if len(c.statuses)!=before+1 or c.read(C.FP+0x850) or c.read(C.FP+0x18C)&0x04000000 or not effects or len(sounds)!=1:
                        raise ValueError('Native overload did not enter actual finite shield-break status/owned cleanup')
                elif len(c.statuses)!=before or effects or sounds:
                    raise ValueError('Ordinary NONE24 acquired a recoil/overload status')
                if c.read(C.FP+0x7D8):raise ValueError('Native frame did not clear consumed overload record')
                result['overload_rows'].append(dict(**active,actual_native_frame_params=True,new_native_statuses=c.statuses[before:],
                    native_reflect_damage_consumed=True,explicit_AV_effect_calls=len(effects),explicit_audio_submission_calls=sounds,ordinary_NONE_has_no_recoil=damage==24))
        if any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Native route probe changed canonical35')
        result.update(pass_all=True,source_export_sha256=P.SOURCE_EXPORT,reflection_probe_sha256=PROBE,
            helper_sha256=sha(__file__),rom_sha256=P.ROM,symbols_sha256=sha(C.CONFIG.symbols),fighter_id=hex(case.own_id),
            all35_canonical_RAW_unchanged=True,live_gameplay_verified=False,GPU_output_verified=False,
            boundaries=['Single original-Cu ordinary spear allocation/weapon fields and animated hand cache construction are supplied fixture services',
                'Actual native fighter broad-phase/can_reflect dispatch/special volume/hit stats, weapon manager owner transfer/reflect callback and finite lifetime run',
                'Actual frame-parameter overload dispatcher/ShieldBreak constructor/native SetAir and own cleanup run; status body/resource loading remains a declared service',
                'AV devices only: effect submission sink and exact original ShieldBreak caller801494F4/sound0F audio submission; no audio heap/thread/output is emulated',
                'No fighter hurtboxes supplied in reflection-only controls; victim damage/contact search, new compiled tables/resources/heap/boot and live gameplay remain separate gates'])
        save();print(json.dumps(dict(pass_all=True,dispatch=len(result['dispatch_rows']),manager=len(result['manager_rows']),overload=len(result['overload_rows']))))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else dict(pc=hex(cpu.pc),registers=list(map(hex,cpu.r)),last_reads=list(map(hex,cpu.reads[-32:])),last_writes=[(hex(x),n)for x,n in cpu.writes[-32:]]))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
