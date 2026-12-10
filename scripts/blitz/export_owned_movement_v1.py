"""Routine fresh matched export of portable owned92 Blitz; never installs.

Only owned source, the locked original ROM and locked repository code are read.
Donor/support generation is output-local. No private-study artifact is required.
"""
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
from scripts.blitz_humanoid.profile import read_donor,derive_profile,load_profile
from scripts.blitz.native_motion import stage_native_support


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','output','blender'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    a=p.parse_args();source=O.chain(a.source_package);out=O.chain(a.output)
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole heavy lease required')
    O.need(not out.exists() and source!=out and source not in out.parents and out not in source.parents,
           'Fresh disjoint output required')
    subject=O.guard(source);before=subject['inventory'];original=O.chain(a.rom)
    rom_sha=O.sha(original.read_bytes());O.need(rom_sha==O.ORIGINAL_ROM_SHA,'Locked original ROM differs')
    helpers={str(p.relative_to(ROOT)).replace('\\','/'):O.sha(p.read_bytes()) for p in
        [Path(__file__).absolute(),*sorted((ROOT/'scripts/blitz').glob('*.py')),
         *sorted((ROOT/'scripts/blitz_humanoid').glob('*.py')),ROOT/'SSB.py']}
    delays={str(p):O.sha(p.read_bytes()) for p in (ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm')}
    out.mkdir(parents=True);donor=out/'donor';donor.mkdir()
    report=dict(schema='blitz-owned92-routine-complete-matched-export-v1',passed=False,installed=False,
        source_profile_sha256=subject['profile_sha256'],source_before=before,helpers=helpers,
        required_source_files=len(subject['required_inventory']),native_or_GPU_or_gameplay_accepted=False,
        original_ROM_sha256=rom_sha,historical_artifacts_read=False)
    try:
        resources,main,model=read_donor(original)
        O.need(derive_profile(resources,main,model)==load_profile(source/'profile.json'),
               'Actual source native rig profile differs from locked Falcon donor')
        (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
        stage_native_support(original,donor)
        command=[str(a.blender),'--background','--threads','2','--disable-autoexec',str(source/'blitz.blend'),
            '--python-exit-code','1','--python',str(ROOT/'scripts/blitz/export_owned_movement_scene_v1.py'),
            '--','--source-package',str(source),'--donor-dir',str(donor),'--output',str(out/'fresh')]
        report['command']=command
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',
                 NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
        with (out/'stdout.log').open('w',encoding='utf-8') as stdout,(out/'stderr.log').open('w',encoding='utf-8') as stderr:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
        report['Blender_exit']=result.returncode
        O.need(result.returncode==0,'Fresh owned Blender export failed; see retained logs')
        fresh=json.loads((out/'fresh/scene-export.json').read_bytes())
        O.need(fresh['passed'] is True and fresh['all83_fresh_RAW_exact'] is True,'Whole fresh83 export proof required')
        package=out/'Blitz';package.mkdir()
        for n in before:
            dest=package/n;dest.parent.mkdir(parents=True,exist_ok=True)
            payload=(out/'fresh/generated'/n) if n in subject['profile']['generated83_RAW_sha256'] else source/n
            with dest.open('xb') as f:f.write(payload.read_bytes())
        after=O.guard(package)
        O.need(after['inventory']==before,'Complete source/export package RAW parity failed')
        report.update(passed=True,all83_fresh_RAW_exact=True,full_source_and_export_RAW_exact=True,
            output_package=str(package),candidate_inventory=after['inventory'],
            scene_export_sha256=O.sha((out/'fresh/scene-export.json').read_bytes()))
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(source_unchanged=O.inventory(source)==before,
            helpers_unchanged=all(O.sha((ROOT/n).read_bytes())==v for n,v in helpers.items()),
            original_ROM_unchanged=O.sha(original.read_bytes())==rom_sha,
            InputDelay_unchanged=all(O.sha(Path(n).read_bytes())==v for n,v in delays.items()))
        report.update(protections=checks,passed=report['passed'] and all(checks.values()))
        (out/'owned-export.json').write_bytes(O.canonical(report)+b'\n')
        O.need(all(checks.values()),'Protected owned-export input changed')


if __name__=='__main__':main()
