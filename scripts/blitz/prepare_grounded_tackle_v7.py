"""Prepare one fresh original92 -> Ground-only93 matched private study."""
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
from scripts.blitz import grounded_tackle_source_v7 as T
from scripts.blitz_humanoid.profile import read_donor,derive_profile,load_profile
from scripts.blitz.native_motion import stage_native_support

AUTHOR_SCHEMA='blitz-private-owned92-plus-one-grounded-tackle-Action-study-v7'
PREFLIGHT_CODE_SHA='c831a066dbb949b48fec3b0a176af248d8ebca6b002c024904bdfc6f216e6f6d'
PREFLIGHT_REPORT_SHA='69441cb9efe303bc12d47f9648bf988a31ba97fb4c459e1d04ac3b5a4e4a3c58'


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,default=ROOT/'extra_characters/Blitz')
    for n in ('output','blender','preflight-code','preflight-report','v6-profile','native-audit'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    a=p.parse_args();O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator heavy-resource lease required')
    source=O.chain(a.source_package);out=O.chain(a.output);rom=O.chain(a.rom)
    O.need(not out.exists() and source not in out.parents and out not in source.parents,'Fresh disjoint private study output required')
    parent=O.guard(source);before=parent['inventory'];required=parent['required_inventory']
    O.need(O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA,'Locked original ROM differs')
    O.need(O.sha(a.preflight_code.read_bytes())==PREFLIGHT_CODE_SHA and
           O.sha(a.preflight_report.read_bytes())==PREFLIGHT_REPORT_SHA,'Exact accepted V7V2 source recipe required')
    helpers={q.relative_to(ROOT).as_posix():O.sha(q.read_bytes()) for q in
        [Path(__file__).absolute(),*sorted((ROOT/'scripts/blitz').glob('*.py')),
         *sorted((ROOT/'scripts/blitz_humanoid').glob('*.py')),ROOT/'SSB.py']}
    inputs={str(q.absolute()):O.sha(q.read_bytes()) for q in
            (a.preflight_code,a.preflight_code.with_name('preflight_grounded_recovery_v7.py'),
             a.preflight_report,a.v6_profile,a.native_audit,ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm')}
    native_lifecycle=ROOT/'artifacts/blitz/tackle-join-native-V6-ground-20261210-v1/tackle-lifecycle/native-tackle-lifecycle.json'
    native_context=json.loads(a.native_audit.read_bytes())
    O.need(O.sha(native_lifecycle.read_bytes())==native_context['inputs'][str(native_lifecycle)],
           'Matching native hurt-shape evidence required')
    inputs[str(native_lifecycle)]=O.sha(native_lifecycle.read_bytes())
    out.mkdir(parents=True);stage=out/'Blitz';stage.mkdir();donor=out/'donor';donor.mkdir()
    report=dict(schema='blitz-private-owned93-grounded-tackle-matched-study-v7',passed=False,installed=False,
        original122_before=before,helpers=helpers,protected_inputs=inputs,
        native_or_GPU_or_gameplay_accepted=False,source93_projected_into_owned92=False)
    try:
        for n,h in before.items():
            if n=='blitz.blend':continue
            dest=stage/n;dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write((source/n).read_bytes())
            O.need(O.sha(dest.read_bytes())==h,'Private source copy differs: '+n)
        resources,main,model=read_donor(rom)
        O.need(derive_profile(resources,main,model)==load_profile(source/'profile.json'),'Actual native profile differs')
        (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model);stage_native_support(rom,donor)
        inner=out/'study'
        command=[str(a.blender),'--background','--threads','2','--disable-autoexec',str(source/'blitz.blend'),
            '--python-exit-code','1','--python',str(ROOT/'scripts/blitz/author_grounded_tackle_v7.py'),'--',
            '--source-package',str(source),'--stage-package',str(stage),'--donor-dir',str(donor),'--output',str(inner),
            '--preflight-code',str(a.preflight_code),'--preflight-report',str(a.preflight_report),
            '--v6-profile',str(a.v6_profile),'--native-audit',str(a.native_audit)]
        report['command']=command
        flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',
                 NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        with (out/'stdout.log').open('w',encoding='utf-8') as stdout,(out/'stderr.log').open('w',encoding='utf-8') as stderr:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
        report['Blender_exit']=result.returncode;O.need(result.returncode==0,'Private93 saved/source/decoded study failed; retain stage/logs')
        raw=(inner/'source-study.json').read_bytes();study=json.loads(raw)
        O.need(study['schema']==AUTHOR_SCHEMA and study['passed'] is True and all(study['protections'].values()) and
               study['source_Action_count']==93 and study['current6_AIR_and_other72_motions_and_Main_model_uniforms_exact'] is True,
               'Actual saved/reopened matched93 study required')
        current={n:O.sha((stage/n).read_bytes()) for n in required}
        data=dict(schema=T.SCHEMA,parent_owned92_profile_sha256=parent['profile_sha256'],
            parent_payload_RAW=required,current_payload_RAW=current,
            parent_animation_sources_RAW_base64=base64.b64encode((source/'animation_sources.json').read_bytes()).decode(),
            old_Action_count=92,Action_count=93,old92_Action_records=study['old92_Action_records'],
            new_Action_records=study['new_Action_records'],active_bindings=study['source_bindings'],
            source_scene_sha256=study['source_scene_sha256'],source_assets_sha256=study['source_assets_sha256'],
            original_ROM_sha256=O.ORIGINAL_ROM_SHA,generated83_SHA256=study['generated83_SHA256'],
            source_prefix0_25_and45_46_exact=(study['source_preflight']['prefix0_through25_channel_error']==0 and
                                           study['source_preflight']['endpoints45_46_channel_error']==0),
            source_reload_channel_error=study['source_reload_channel_error'],
            source_and_decoded_contact_checks=study['source_and_decoded_contact_checks'],
            active_decoded_geometry=study['active_decoded_geometry'],
            qualification_identities_inert=dict(positive_source_preflight=PREFLIGHT_REPORT_SHA,
                initial_source_study=O.sha(raw)),native_gameplay_or_GPU_accepted=False)
        (stage/T.PROFILE).write_bytes(O.canonical(data)+b'\n');subject=T.guard(stage)
        O.need(len(subject['required_inventory'])==123,'Actual Ground93 closed123 role required')
        report.update(passed=True,stage_package=str(stage),source_profile_sha256=subject['profile_sha256'],
            candidate_inventory=subject['inventory'],required_source_files=123,source_Action_count=93,
            source_study_sha256=O.sha(raw),all83_fresh_matched=True,
            only_generated_DSP_GROUND_changed=True,original92_and_current6_AIR_other72_preserved=True)
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(canonical122_unchanged=O.inventory(source)==before,
            declared_helpers_unchanged=all(O.sha((ROOT/n).read_bytes())==h for n,h in helpers.items()),
            declared_inputs_and_both_InputDelay_unchanged=all(O.sha(Path(n).read_bytes())==h for n,h in inputs.items()),
            locked_original_ROM_unchanged=O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA)
        report.update(protections=checks,passed=report['passed'] and all(checks.values()))
        (out/'study.json').write_bytes(O.canonical(report)+b'\n');O.need(all(checks.values()),'Protected study inputs changed')


if __name__=='__main__':main()
