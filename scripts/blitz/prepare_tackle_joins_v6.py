"""Fresh private94 source/export study from current owned92, never installs.

Requires completed real ground and natural-air lifecycles before choosing the
source joins. The existing owned92 profile is retained as historical authority;
the new named private role is explicit and must not be passed to that old guard.
"""
from __future__ import annotations
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz_humanoid.profile import read_donor,derive_profile,load_profile
from scripts.blitz.native_motion import stage_native_support

PRIVATE_SCHEMA='blitz-private-owned92-plus-two-supported-tackle-join-Actions-source-v6'


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','ground-lifecycle','air-lifecycle','output','blender'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--air-sha256',required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    a=p.parse_args();source=O.chain(a.source_package);out=O.chain(a.output)
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole heavy lease required')
    O.need(not out.exists() and source!=out and source not in out.parents and out not in source.parents,
           'Fresh output disjoint from public source required')
    parent=O.guard(source);before=parent['inventory'];O.need(len(before)==122,'Current complete owned122 required')
    ground=O.chain(a.ground_lifecycle);air=O.chain(a.air_lifecycle)
    native={str(p):O.sha(p.read_bytes()) for p in (ground,air)}
    O.need(native[str(ground)]=='71e42f32369cc9113b6455eee84e76c976dfab947223d2797cb786f96d5c2bda'
           and native[str(air)]==a.air_sha256,'Actual lifecycle pins required')
    for p_ in (ground,air):O.need(json.loads(p_.read_bytes())['passed'] is True,'Completed actual native lifecycles required')
    helpers={p.relative_to(ROOT).as_posix():O.sha(p.read_bytes()) for p in
        [Path(__file__).absolute(),*sorted((ROOT/'scripts/blitz').glob('*.py')),
         *sorted((ROOT/'scripts/blitz_humanoid').glob('*.py')),ROOT/'SSB.py']}
    delays={str(p):O.sha(p.read_bytes()) for p in (ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm')}
    rom=O.chain(a.rom);rom_sha=O.sha(rom.read_bytes());O.need(rom_sha==O.ORIGINAL_ROM_SHA,'Locked original ROM differs')
    out.mkdir(parents=True);stage=out/'Blitz';stage.mkdir();donor=out/'donor';donor.mkdir()
    report=dict(schema='blitz-private-current92-supported-tackle-join-study-and-matched-export-v6',passed=False,installed=False,
        parent_owned_profile_sha256=parent['profile_sha256'],parent_source_RAW=before,helpers=helpers,
        native_lifecycle_identities=native,new_native_candidate_accepted=False,source_package=str(source))
    try:
        for n in before:
            if n=='blitz.blend':continue
            dest=stage/n;dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write((source/n).read_bytes())
        resources,main,model=read_donor(rom)
        O.need(derive_profile(resources,main,model)==load_profile(source/'profile.json'),'Actual native profile differs')
        (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model);stage_native_support(rom,donor)
        command=[str(a.blender),'--background','--threads','2','--disable-autoexec',str(source/'blitz.blend'),
            '--python-exit-code','1','--python',str(ROOT/'scripts/blitz/author_tackle_joins_v6.py'),'--',
            '--source-package',str(source),'--stage-package',str(stage),'--donor-dir',str(donor),
            '--ground-lifecycle',str(ground),'--air-lifecycle',str(air),'--air-sha256',a.air_sha256,'--output',str(out/'study')]
        report['command']=command
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
        with (out/'stdout.log').open('w',encoding='utf-8') as stdout,(out/'stderr.log').open('w',encoding='utf-8') as stderr:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
        report['Blender_exit']=result.returncode;O.need(result.returncode==0,'Private94 source/export failed; see retained logs')
        raw=(out/'study/tackle-study.json').read_bytes();study=json.loads(raw)
        O.need(study['schema']=='blitz-private-owned92-plus-two-supported-tackle-join-Actions-study-v6' and study['passed'] is True
               and study['source_Action_count']==94 and study['old_Action_count']==92
               and study['current6_and65other_packets_and_Main_model_uniforms_exact'] is True,
               'Completed actual94 matched source study required')
        payload=O.inventory(stage)
        changed={n for n in before if before[n]!=payload.get(n)}
        O.need(set(payload)==set(before) and changed=={'blitz.blend','animation_sources.json',
                'animations/DSP_GROUND.bin','animations/DSP_AIR.bin'},'Private94 payload scope differs')
        profile=dict(schema=PRIVATE_SCHEMA,parent_owned92_profile_sha256=parent['profile_sha256'],
            parent_payload_RAW=before,current_payload_RAW=payload,source_scene_sha256=study['source_scene_sha256'],
            parent_animation_sources_RAW_base64=base64.b64encode((source/'animation_sources.json').read_bytes()).decode('ascii'),
            source_assets_sha256=O.ASSETS_SHA,original_ROM_sha256=O.ORIGINAL_ROM_SHA,
            old_Action_count=92,Action_count=94,old92_Action_records=study['old92_Action_records'],
            new_Action_records=study['new_Action_records'],active_bindings=study['source_bindings'],
            generated83_SHA256=study['generated83_SHA256'],endpoint_recipe=study['endpoint_recipe'],
            boot_envelope_authoring=study['boot_envelope_authoring'],
            source_and_decoded_boot_envelope_checks=study['source_and_decoded_boot_envelope_checks'],
            provenance=dict(source_study_sha256=O.sha(raw),native_lifecycle_identities=native,
                note='Historical identities only; no ignored artifact path is a routine source dependency'),
            role='Private94; existing movement_source.json is inert parent provenance, not a valid owned92 subject')
        (stage/'tackle_join_source.json').write_bytes(O.canonical(profile)+b'\n')
        complete=O.inventory(stage);O.need(len(complete)==123,'Expected actual private123 regular-file set')
        report.update(passed=True,stage_package=str(stage),private_source_schema=PRIVATE_SCHEMA,
            candidate_inventory=complete,changed_paths=sorted(changed),new_paths=['tackle_join_source.json'],
            study_sha256=O.sha(raw),private_profile_sha256=O.sha((stage/'tackle_join_source.json').read_bytes()),
            original92_history_preserved=True,all83_fresh_matched=True,
            legacy_owned92_guard_intentionally_inapplicable=True)
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(public_source_unchanged=O.inventory(source)==before,
            native_receipts_unchanged=all(O.sha(Path(n).read_bytes())==h for n,h in native.items()),
            helpers_unchanged=all(O.sha((ROOT/n).read_bytes())==h for n,h in helpers.items()),
            original_ROM_unchanged=O.sha(rom.read_bytes())==rom_sha,
            InputDelay_unchanged=all(O.sha(Path(n).read_bytes())==h for n,h in delays.items()))
        report.update(protections=checks,passed=report['passed'] and all(checks.values()))
        (out/'tackle-study.json').write_bytes(O.canonical(report)+b'\n')
        O.need(all(checks.values()),'Protected public/native/helper input changed')


if __name__=='__main__':main()
