"""Matched42 branch of the existing Cu pipeline; canonical scene only.

Reports and the installer's report.json live outside the42 physical inputs.
The first reviewed stage is immutable. Routine exports use the existing8f
source exporter and freshly extracted locked donor, with no study fallback.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from scripts.blitz_humanoid.profile import read_donor,derive_profile
from scripts.blitz_pipeline import install_outputs
from scripts.cu_chulainn import hurley_contract as C

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/CuChulainn'
EXPORT_HELPER='8f2dc52af75f5edbe7530bf678dcdad5f33357378b7111717217ed6a07be7130'
FIRST_STAGE_REPORT='48cdf0d41e833c863be3e7a519e3eb379be230b29522c43aaa058b15da1d92d2'


def ignored(path):
    path=Path(path).resolve()
    if not path.is_relative_to((ROOT/'artifacts/cu_chulainn').resolve()):raise ValueError('Cu receipts/backup/stages must stay in ignored owned artifacts')
    return path


def backup35(path,proof,create=False):
    if path is None:raise ValueError('Explicit complete original35 backup required for matched42')
    path=ignored(path)
    if not path.exists():
        if not create or C.inventory(PACKAGE)!=proof['predecessor35_RAW']:raise ValueError('Actual full original35 backup required before matched42 transition/build')
        shutil.copytree(PACKAGE,path)
    if C.inventory(path)!=proof['predecessor35_RAW']:raise ValueError('Original35 backup must include every RAW input, including PNGs and scene')
    return path


def install_complete(stage,folder,proof,report):
    """External report adapts existing transactional installer; stage unchanged."""
    stage=Path(stage);_,wanted=C.guard(stage);before=C.inventory(PACKAGE)
    if before not in(proof['predecessor35_RAW'],wanted):raise ValueError('Refuse replacement of an unrelated or modified canonical Cu set')
    ready=folder/'atomic-install-inputs';shutil.copytree(stage,ready)
    install_report=dict(report,files={n:dict(bytes=(stage/n).stat().st_size,sha256=h)for n,h in wanted.items()})
    (ready/'report.json').write_bytes(C.encode(install_report))
    originals={n:(PACKAGE/n).read_bytes()if(PACKAGE/n).is_file()else None for n in wanted}
    try:
        install_outputs(ready,PACKAGE,tuple(wanted));C.guard(PACKAGE)
        if C.inventory(PACKAGE)!=wanted:raise ValueError('Installed complete42 RAW differs from reviewed stage')
    except BaseException:
        # Only these already declared42 destinations were touched. Preserve
        # all preexisting bytes and remove only newly added declared files.
        for name,data in originals.items():
            target=PACKAGE/name
            if data is None:target.unlink(missing_ok=True)
            else:target.write_bytes(data)
        if C.inventory(PACKAGE)!=before:raise RuntimeError('Cu matched42 rollback failed to restore exact prior inputs')
        raise
    if C.inventory(stage)!=wanted:raise ValueError('Installer mutated immutable reviewed stage')


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing coordinator sole lease required; no nested wrapper')
    if getattr(args,'create_if_missing',False)or Path(args.source).resolve()!=(PACKAGE/'cu_chulainn.blend').resolve():raise ValueError('Matched42 refuses create/source/study overrides; actual canonical scene is authority')
    output=ignored(args.result_output)if getattr(args,'result_output',None)else None
    if output is not None and output.exists():raise FileExistsError('Preserve prior Cu pipeline result receipt')
    folder=ROOT/'artifacts/cu_chulainn/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True,exist_ok=False)
    if args.install_staged:
        if args.stage_only:raise ValueError('Choose reviewed-stage install or routine stage-only export')
        stage=ignored(args.install_staged);proof,wanted=C.guard(stage);external=stage.with_name(stage.name+'-stage-report.json')
        if not external.is_file()or C.sha(external)!=FIRST_STAGE_REPORT:raise ValueError('Actual external first42 stage report required; never add report.json to canonical42')
        prior=C.read(external)
        if not prior['pass_all']or prior['all42_RAW']!=wanted or prior['original35_RAW']!=proof['predecessor35_RAW']:raise ValueError('Actual stage/current35 provenance differs')
        old_backup=backup35(args.hurley_backup35,proof,create=True)
        report=dict(pass_all=True,schema='cu-reviewed42-first-install-v1',routine_canonical_only=False,physical_inputs=42,source_Actions=27,native_clips=16,stage=str(stage),source_sha256=C.SOURCE,baseline35_backup=str(old_backup),all42_RAW=wanted,first_stage_report_sha256=C.sha(external),installed=False)
        install_complete(stage,folder,proof,report);report['installed']=True
    else:
        proof,before=C.guard(PACKAGE);old_backup=backup35(args.hurley_backup35,proof)
        if not Path(args.blender).is_file():raise FileNotFoundError(args.blender)
        resources,main,model=read_donor(args.rom)
        if derive_profile(resources,main,model)!=C.read(PACKAGE/'profile.json'):raise ValueError('Actual Cu native rig/profile changed')
        helper=ROOT/'scripts/cu_chulainn/export_current_hurley_kit.py'
        if C.sha(helper)!=EXPORT_HELPER:raise ValueError('Frozen actual source27/16 canonical exporter changed')
        donor=folder/'donor';donor.mkdir();(donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
        exported=folder/'actual-canonical-source-export'
        command=[str(args.blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1','--python',str(helper),'--','--package',str(PACKAGE),'--donor-dir',str(donor),'--output',str(exported)]
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',PYTHONUNBUFFERED='1')
        with(folder/'source-export.stdout.log').open('w')as stdout,(folder/'source-export.stderr.log').open('w')as stderr:
            child=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,env=env,timeout=args.timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
        if child.returncode:raise RuntimeError('Cu actual canonical source export failed; preserve '+str(folder))
        actual=C.read(exported/'source-reexport.json');stage=exported/'package'
        if C.sha(helper)!=EXPORT_HELPER or not actual['pass_all']or not actual['canonical_only']or(actual['source_Actions'],actual['native_clips'])!=(27,16)or actual['source_sha256']!=C.SOURCE or actual['all42_RAW']!=before or not actual['all42_RAW_equal_before']or C.inventory(stage)!=before or C.inventory(PACKAGE)!=before:raise ValueError('Actual current scene must reproduce all42 RAW/source27/native16')
        C.guard(stage)
        report=dict(pass_all=True,schema='cu-current42-canonical-source-stage-v1',routine_canonical_only=True,source_authority=str((PACKAGE/'cu_chulainn.blend').resolve()),source_sha256=C.SOURCE,physical_inputs=42,source_Actions=27,native_clips=16,stage=str(stage.resolve()),all42_RAW=before,baseline35_backup=str(old_backup),actual_source_reexport=str((exported/'source-reexport.json').resolve()),actual_source_reexport_sha256=C.sha(exported/'source-reexport.json'),actual_export_helper_sha256=EXPORT_HELPER,actual_export_command=command,actual_export_exit_code=child.returncode,installed=False,source_saved=False)
        if not args.stage_only:install_complete(stage,folder,proof,report);report['installed']=True
    path=folder/'stage-report.json';report.update(stage_report=str(path.resolve()),live_gameplay_verified=False,new_compiled_qualification_pending=True);path.write_bytes(C.encode(report))
    if output is not None:
        output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(C.encode(report))
    print(json.dumps(dict(pass_all=True,physical_inputs=42,source_Actions=27,native_clips=16,stage=str(stage),stage_report=str(path),installed=report['installed'])),flush=True)
    return report
