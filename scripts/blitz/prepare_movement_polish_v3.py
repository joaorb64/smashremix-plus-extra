"""Stage a private Blitz source study and run its matched Blender exporter.

Run via scripts/heavy_resource.py. No shared generated build inputs, package
installation, emulator access, dependency installation, or nested lease.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor, derive_profile, load_profile
from scripts.blitz.native_motion import stage_native_support

ROM_SHA='cf2e1875a9b136975e03799feb1ef38d1c351ec153017ce077e3092c72627846'
AUTHOR=ROOT/'scripts/blitz/author_movement_polish_v3.py'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def inventory(root):
    result={}
    for p in sorted(root.rglob('*')):
        st=p.lstat()
        if p.is_symlink() or getattr(st,'st_file_attributes',0)&0x400:
            raise ValueError('Source reparse point refused: '+str(p))
        if p.is_file():result[p.relative_to(root).as_posix()]=sha(p.read_bytes())
    if len(result)>512:raise ValueError('Unexpected Blitz source inventory growth')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--blender',type=Path,required=True)
    p.add_argument('--prior-study',type=Path,required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    a=p.parse_args();source=a.source_package.absolute();out=a.output.absolute()
    if out.exists() or source==out or source in out.parents or out in source.parents:
        raise ValueError('Fresh output disjoint from source required')
    before=inventory(source)
    prior=a.prior_study.absolute();prior_raw=(prior/'movement-study.json').read_bytes()
    if sha(prior_raw)!='ee3d5636d7f64909e60592641c30737e1e3737e3f4e7ad3cdc0f06deec15a1e3':
        raise ValueError('Actual passed V2 source/export authority required')
    prior_receipt=json.loads(prior_raw)
    if not prior_receipt['passed'] or prior_receipt['source_before']!=before or not all(prior_receipt['protections'].values()):
        raise ValueError('V3 must start from the same protected original86 source package')
    prior_source=inventory(prior/'Blitz')
    if prior_source!=prior_receipt['candidate_inventory']:raise ValueError('Actual V2 private package changed')
    helpers={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in
        [Path(__file__).absolute(),*sorted((ROOT/'scripts/blitz').glob('*.py')),
         *sorted((ROOT/'scripts/blitz_humanoid').glob('*.py')),ROOT/'SSB.py']}
    watched=[ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm']
    inputdelay={str(p):sha(p.read_bytes()) for p in watched}
    romsha=sha(a.rom.read_bytes())
    if romsha!=ROM_SHA:raise ValueError('Locked originalROM differs')
    out.mkdir(parents=True);stage=out/'Blitz';stage.mkdir();donor=out/'donor';donor.mkdir()
    report=dict(schema='blitz-private-movement-study-and-matched-export-v3',passed=False,
        installed=False,source_package=str(source),source_before=before,helpers=helpers,
        original_ROM_sha256=romsha,InputDelay_before=inputdelay,
        native_or_GPU_or_gameplay_acceptance=False)
    try:
        for name in before:
            # Save the new scene once to a fresh path; do not overwrite a staged
            # scene and cause Blender to replace its preserved .blend1 backup.
            if name=='blitz.blend':continue
            dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write((source/name).read_bytes())
        resources,main,model=read_donor(a.rom)
        if derive_profile(resources,main,model)!=load_profile(source/'profile.json'):
            raise ValueError('Source does not match genuine native Falcon profile')
        (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
        stage_native_support(a.rom,donor)
        command=[str(a.blender),'--background','--threads','2','--disable-autoexec',
            str(source/'blitz.blend'),'--python-exit-code','1','--python',str(AUTHOR),'--',
            '--source-package',str(source),'--stage-package',str(stage),
            '--donor-dir',str(donor),'--output',str(out/'study')]
        report['command']=command
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',
            MKL_NUM_THREADS='2',NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
        with (out/'blender.stdout.log').open('w',encoding='utf-8') as stdout,\
             (out/'blender.stderr.log').open('w',encoding='utf-8') as stderr:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
        report['Blender_exit']=result.returncode
        if result.returncode:raise RuntimeError('Private source/export failed; see Blender logs')
        study=json.loads((out/'study/study.json').read_bytes())
        if not study['passed']:raise ValueError('Source study did not pass')
        candidate_inventory=inventory(stage)
        allowed={'blitz.blend','animation_sources.json',
                 *(f'animations/{s}.bin' for s in ('DASH','RUN_BRAKE','FALL','FALL_SPECIAL',
                    'LANDING','LANDING_SPECIAL'))}
        if set(candidate_inventory)!=set(before):raise ValueError('Private complete package domain changed')
        changed={n for n,h in before.items() if candidate_inventory[n]!=h}
        if changed!=allowed:raise ValueError('Unexpected private source/export package deltas: '+repr(changed))
        for slot in ('DASH','RUN_BRAKE'):
            name=f'animations/{slot}.bin'
            if (stage/name).read_bytes()!=(prior/'Blitz'/name).read_bytes():
                raise ValueError('V3 changed the reviewed V2 '+slot+' packet')
        report['reviewed_V2_Dash_Brake_RAW_exact']=True
        report['prior_V2_receipt_sha256']=sha(prior_raw)
        report.update(passed=True,study_sha256=sha((out/'study/study.json').read_bytes()),
            candidate_inventory=candidate_inventory,changed_paths=sorted(changed),stage_package=str(stage))
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(source_unchanged=inventory(source)==before,
            prior_V2_source_unchanged=inventory(prior/'Blitz')==prior_source and (prior/'movement-study.json').read_bytes()==prior_raw,
            helpers_unchanged=all(sha((ROOT/n).read_bytes())==h for n,h in helpers.items()),
            original_ROM_unchanged=sha(a.rom.read_bytes())==romsha,
            InputDelay_unchanged=all(sha(Path(p).read_bytes())==h for p,h in inputdelay.items()))
        report['protections']=checks
        report['passed']=report['passed'] and all(checks.values())
        (out/'movement-study.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        if not all(checks.values()):raise ValueError('Protected inputs changed; evidence preserved')
    print(json.dumps(dict(passed=report['passed'],stage=str(stage),report=str(out/'movement-study.json'))))


if __name__=='__main__':main()
