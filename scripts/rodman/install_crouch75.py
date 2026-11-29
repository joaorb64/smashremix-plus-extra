"""Reversible first75 install after actual full1690 and immutable stage review."""
import argparse
import os
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import crouch75_contract as C
from scripts.blitz_pipeline import install_outputs

FIRST_STAGE_REPORT=None


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--backup63',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    stage,backup,out=map(lambda p:p.resolve(),(a.stage,a.backup63,a.output))
    owned=(ROOT/'artifacts/rodman').resolve()
    if any(not p.is_relative_to(owned)for p in(stage,backup,out))or backup.exists()or out.exists():
        raise ValueError('Fresh owned first-stage backup/install paths required')
    if any(x==y or x.is_relative_to(y)or y.is_relative_to(x)for x,y in((stage,backup),(stage,out),(backup,out))):
        raise ValueError('First stage, backup and install result must have disjoint paths')
    proof,wanted=C.S.guard(stage);before=C.inventory(C.PACKAGE)
    if before!=proof['predecessor63_RAW']:raise ValueError('Actual complete qualified63 required before first75 install')
    external=stage.with_name(stage.name+'-stage-report.json')
    if FIRST_STAGE_REPORT is None or C.sha(external)!=FIRST_STAGE_REPORT:
        raise ValueError('Actual first75 stage report pin unset or changed')
    report=C.read(external);native=C.S.read_raw(proof['native_proof_RAW'])
    if(not report['pass_all']or report['all75_RAW']!=wanted or report['original63_RAW']!=before
            or native['native_row_counts']!=C.FULL_COUNTS or not native['complete_native_gate']
            or not native['physical_victim_contact_complete']or native['phase']!='full'):
        raise ValueError('Actual complete1690 source20 native contact and full75 first-stage subject required')
    shutil.copytree(C.PACKAGE,backup)
    if C.inventory(backup)!=before:raise ValueError('Actual original63 backup failed RAW')
    out.mkdir(parents=True,exist_ok=False);ready=out/'atomic-inputs';shutil.copytree(stage,ready)
    external_report=dict(report,files={n:dict(bytes=(stage/n).stat().st_size,sha256=h)for n,h in wanted.items()})
    (ready/'report.json').write_bytes(C.encode(external_report))
    originals={n:(C.PACKAGE/n).read_bytes()if(C.PACKAGE/n).is_file()else None for n in wanted}
    try:
        install_outputs(ready,C.PACKAGE,tuple(wanted));C.S.guard(C.PACKAGE)
        if C.inventory(C.PACKAGE)!=wanted:raise ValueError('Installed complete75 differs RAW')
    except BaseException:
        for name,data in originals.items():
            path=C.PACKAGE/name
            if data is None:path.unlink(missing_ok=True)
            else:path.write_bytes(data)
        if C.inventory(C.PACKAGE)!=before:raise RuntimeError('Full original63 rollback failed')
        raise
    if C.inventory(stage)!=wanted:raise ValueError('Immutable first75 stage changed')
    result=dict(schema='rodman-reviewed75-first-install-v1',installed=True,all75_RAW=wanted,original63_RAW=before,
        original63_backup=str(backup),first_stage_report_sha256=C.sha(external),source_export_sha256=C.S.SOURCE_EXPORT,
        native_full_sha256=C.S.NATIVE,canonical_source75_repeat_required=True,qualified=False,live_gameplay_verified=False)
    (out/'install.json').write_bytes(C.encode(result));print(C.encode(result).decode(),flush=True)


if __name__=='__main__':main()
