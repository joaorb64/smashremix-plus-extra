"""Closed source-only123 Ground93 repeat; actual source, locked code/ROM only."""
from __future__ import annotations
import argparse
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

SCENE=Path(__file__).with_name('export_grounded_tackle_scene_v7.py')
SCENE_SHA='91a8b30fe16bbba1675d34bc0d392550e2a73f387f5ab361674d149672de0d17'


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','output','blender'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--profile-sha256',required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    a=p.parse_args();source=O.chain(a.source_package);out=O.chain(a.output);rom=O.chain(a.rom)
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole heavy-resource lease required')
    O.need(not out.exists() and source!=out and source not in out.parents and out not in source.parents,'Fresh disjoint repeat output required')
    subject=T.guard(source,a.profile_sha256);before=subject['inventory']
    O.need(len(subject['required_inventory'])==123 and O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA,'Actual closed123/locked original ROM required')
    O.need(O.sha(SCENE.read_bytes())==SCENE_SHA,'Owned scene repeat implementation differs')
    paths=[Path(__file__).absolute(),SCENE,*sorted((ROOT/'scripts/blitz').glob('*.py')),
        *sorted((ROOT/'scripts/blitz_humanoid').glob('*.py')),ROOT/'SSB.py']
    helpers={str(p):O.sha(p.read_bytes()) for p in paths}
    delays={str(p):O.sha(p.read_bytes()) for p in (ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm')}
    out.mkdir(parents=True);donor=out/'donor';donor.mkdir()
    report=dict(schema='blitz-private-Ground-only93-owned123-closed-fresh83-repeat-v7',passed=False,installed=False,
        profile_sha256=a.profile_sha256,source_before=before,helpers=helpers,historical_study_or_native_artifacts_read=False,
        actual_source_role=T.SCHEMA,new_native_or_GPU_or_gameplay_accepted=False)
    try:
        resources,main,model=read_donor(rom)
        O.need(derive_profile(resources,main,model)==load_profile(source/'profile.json'),'Actual93 native profile differs')
        (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model);stage_native_support(rom,donor)
        command=[str(a.blender),'--background','--threads','2','--disable-autoexec',str(source/'blitz.blend'),
            '--python-exit-code','1','--python',str(SCENE),'--','--source-package',str(source),
            '--donor-dir',str(donor),'--output',str(out/'fresh'),'--profile-sha256',a.profile_sha256]
        report['command']=command
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
        with (out/'stdout.log').open('w',encoding='utf-8') as stdout,(out/'stderr.log').open('w',encoding='utf-8') as stderr:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
        report['Blender_exit']=result.returncode;O.need(result.returncode==0,'Closed Ground93 repeat failed; preserve log')
        receipt=json.loads((out/'fresh/scene-repeat.json').read_bytes())
        O.need(receipt['passed'] is True and all(receipt['protections'].values()) and receipt['all83_fresh_RAW_exact'] is True,
            'Actual fresh93 normal83 source repeat required')
        package=out/'Blitz';package.mkdir()
        for n in before:
            dest=package/n;dest.parent.mkdir(parents=True,exist_ok=True)
            incoming=out/'fresh/generated'/n if n in subject['profile']['generated83_SHA256'] else source/n
            with dest.open('xb') as f:f.write(incoming.read_bytes())
        repeated=T.guard(package,a.profile_sha256);O.need(repeated['inventory']==before,'Whole123 source repeat differs')
        report.update(passed=True,all83_fresh_RAW_exact=True,whole123_RAW_exact=True,repeated_inventory=repeated['inventory'],
            current_exporter_report=receipt['current_exporter_report'],current_exporter_report_sha256=receipt['current_exporter_report_sha256'],
            current_generated83=receipt['current_generated83'],source93_and_original92_exact=True)
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(source_unchanged=O.inventory(source)==before,
            helpers_unchanged=all(O.sha(Path(n).read_bytes())==h for n,h in helpers.items()),
            locked_ROM_unchanged=O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA,
            both_InputDelay_unchanged=all(O.sha(Path(n).read_bytes())==h for n,h in delays.items()))
        report.update(protections=checks,passed=report['passed'] and all(checks.values()))
        (out/'repeat.json').write_bytes(O.canonical(report)+b'\n');O.need(all(checks.values()),'Protected repeat input changed')


if __name__=='__main__':main()
