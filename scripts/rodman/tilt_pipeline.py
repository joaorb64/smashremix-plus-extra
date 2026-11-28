"""Matched69 branch of the existing Rodman pipeline; no new launcher.

First stage, reports and complete63 backup stay outside canonical69. Routine
exports must use the actual installed scene and freshly extracted locked donor.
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
from scripts.rodman import tilt_contract as C

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Rodman'
EXPORT_HELPER='bffaf8ec1907609399e89c92516c211d35538a7677d853db61d3eccbd7cc4024'
FIRST_STAGE_REPORT=None


def ignored(path):
    path=Path(path).resolve()
    if not path.is_relative_to((ROOT/'artifacts/rodman').resolve()):raise ValueError('Rodman receipts/stages/backups stay in owned ignored artifacts')
    return path


def backup63(path,proof,create=False):
    if path is None:raise ValueError('Explicit complete original63 backup required')
    path=ignored(path)
    if not path.exists():
        if not create or C.inventory(PACKAGE)!=proof['predecessor63_RAW']:raise ValueError('Actual full original63 must exist before matched69 transition')
        shutil.copytree(PACKAGE,path)
    if C.inventory(path)!=proof['predecessor63_RAW']:raise ValueError('Complete original63 backup must retain every RAW scene/image/support input')
    return path


def install_complete(stage,folder,proof,report):
    stage=Path(stage);_,wanted=C.guard(stage);before=C.inventory(PACKAGE)
    if before not in(proof['predecessor63_RAW'],wanted):raise ValueError('Refuse replacing unrelated or modified canonical Rodman inputs')
    ready=folder/'atomic-install-inputs';shutil.copytree(stage,ready)
    external=dict(report,files={n:dict(bytes=(stage/n).stat().st_size,sha256=h)for n,h in wanted.items()})
    (ready/'report.json').write_bytes(C.encode(external))
    originals={n:(PACKAGE/n).read_bytes()if(PACKAGE/n).is_file()else None for n in wanted}
    try:
        install_outputs(ready,PACKAGE,tuple(wanted));C.guard(PACKAGE)
        if C.inventory(PACKAGE)!=wanted:raise ValueError('Installed complete69 differs RAW')
    except BaseException:
        for name,data in originals.items():
            target=PACKAGE/name
            if data is None:target.unlink(missing_ok=True)
            else:target.write_bytes(data)
        if C.inventory(PACKAGE)!=before:raise RuntimeError('Rodman69 rollback failed to restore exact prior inputs')
        raise
    if C.inventory(stage)!=wanted:raise ValueError('Existing installer mutated immutable first69 stage')


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing coordinator sole lease required; no nested wrapper')
    if any(getattr(args,n,False)for n in('create','author_signatures'))or any(getattr(args,n,None)is not None for n in('kit_study','kit_native_proof')):
        raise ValueError('Matched69 rejects old author/study/proof overrides')
    result_output=ignored(args.result_output)if getattr(args,'result_output',None)else None
    if result_output is not None and result_output.exists():raise FileExistsError('Preserve previous pipeline result')
    folder=ROOT/'artifacts/rodman/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True,exist_ok=False)
    if args.tilt_install_staged:
        if args.stage_only:raise ValueError('Choose first reviewed-stage install or routine stage-only export')
        stage=ignored(args.tilt_install_staged);proof,wanted=C.guard(stage);external=stage.with_name(stage.name+'-stage-report.json')
        if FIRST_STAGE_REPORT is None or not external.is_file()or C.sha(external)!=FIRST_STAGE_REPORT:
            raise ValueError('Actual externally recorded first complete69 stage must be pinned before adoption')
        prior=C.read(external)
        if not prior['pass_all']or prior['all69_RAW']!=wanted or prior['original63_RAW']!=proof['predecessor63_RAW']:
            raise ValueError('Actual first69 stage/current63 provenance differs')
        old_backup=backup63(args.tilt_backup63,proof,create=True)
        report=dict(pass_all=True,schema='rodman-reviewed69-first-install-v1',routine_canonical_only=False,
                    physical_inputs=69,source_Actions=25,native_clips=16,stage=str(stage),source_sha256=C.SOURCE,
                    original63_backup=str(old_backup),all69_RAW=wanted,first_stage_report_sha256=C.sha(external),installed=False)
        install_complete(stage,folder,proof,report);report['installed']=True
    else:
        proof,before=C.guard(PACKAGE);old_backup=backup63(args.tilt_backup63,proof)
        if not Path(args.blender).is_file():raise FileNotFoundError(args.blender)
        resources,main,model=read_donor(args.rom)
        if derive_profile(resources,main,model)!=C.read(PACKAGE/'profile.json'):raise ValueError('Actual native Rodman26 profile changed')
        helper=ROOT/'scripts/rodman/export_tilt_kit.py'
        if C.sha(helper)!=EXPORT_HELPER:raise ValueError('Frozen source25/native16 exporter changed')
        donor=folder/'donor';donor.mkdir();(donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
        exported=folder/'actual-canonical-source-export'
        command=[str(args.blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1','--python',str(helper),'--',
                 '--package',str(PACKAGE),'--donor',str(donor),'--output',str(exported),'--canonical']
        env=dict(os.environ,PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
        with(folder/'source-export.stdout.log').open('w')as stdout,(folder/'source-export.stderr.log').open('w')as stderr:
            child=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,env=env,timeout=600,
                                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
        if child.returncode:raise RuntimeError('Actual canonical69 source export failed; preserve '+str(folder))
        actual=C.read(exported/'tilt-export.json');stage=exported/'package'
        if (C.sha(helper)!=EXPORT_HELPER or not actual['pass_all']or not actual['canonical_only']or not actual['full69_RAW_repeat_exact']
                or(actual['source_Actions'],actual['native_clips'])!=(25,16)or actual['source_sha256']!=C.SOURCE
                or C.inventory(stage)!=before or C.inventory(PACKAGE)!=before):
            raise ValueError('Actual installed source25 must reproduce every69 input/16 native clips')
        C.guard(stage)
        report=dict(pass_all=True,schema='rodman-current69-canonical-source-stage-v1',routine_canonical_only=True,
                    source_authority=str((PACKAGE/'rodman.blend').resolve()),source_sha256=C.SOURCE,physical_inputs=69,source_Actions=25,native_clips=16,
                    stage=str(stage.resolve()),all69_RAW=before,original63_backup=str(old_backup),actual_source_reexport=str((exported/'tilt-export.json').resolve()),
                    actual_source_reexport_sha256=C.sha(exported/'tilt-export.json'),actual_export_helper_sha256=EXPORT_HELPER,
                    actual_export_command=command,actual_export_exit_code=child.returncode,installed=False,source_saved=False)
        if not args.stage_only:install_complete(stage,folder,proof,report);report['installed']=True
    path=folder/'stage-report.json';report.update(stage_report=str(path.resolve()),new_compiled_qualification_pending=True,live_gameplay_verified=False)
    path.write_bytes(C.encode(report))
    if result_output is not None:
        result_output.parent.mkdir(parents=True,exist_ok=True);result_output.write_bytes(C.encode(report))
    print(json.dumps(dict(pass_all=True,physical_inputs=69,source_Actions=25,native_clips=16,stage=str(stage),stage_report=str(path),installed=report['installed'])),flush=True)
    return report
