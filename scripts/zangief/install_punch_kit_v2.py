"""Held reversible43→51 transaction after actual current-context full proofs.

The complete43 backup and receipt stay outside the package. No exported report
is inserted into the51-file source set; no native/build acceptance is granted.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import punch_contract_v2 as C


def install(stage,package,backup,receipt):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    stage,package,backup,receipt=(Path(p).resolve()for p in(stage,package,backup,receipt))
    if package!=ROOT/'extra_characters/Zangief':raise ValueError('Only explicit own canonical package')
    if any(p==package or package in p.parents or p==stage or stage in p.parents for p in(backup,receipt)):
        raise ValueError('Complete43 backup/receipt must stay outside source and stage')
    if backup.exists()or receipt.exists():raise FileExistsError('Preserve every backup/install attempt')
    proof,raw=C.guard(stage);before=C.inventory(package)
    if before!=proof['predecessor43_RAW']or len(before)!=43:raise ValueError('Exact complete43 qualified predecessor required')
    backup.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(package,backup)
    if C.inventory(backup)!=before or C.inventory(package)!=before:raise ValueError('Actual complete43 backup differs')
    changed=[name for name,digest in raw.items()if before.get(name)!=digest]
    if set(changed)!=(C.OVERLAYS|C.ADDITIONS):raise ValueError('Only declared4 overlays/8 additions may change')
    receipt.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.Zangief51-',dir=package.parent)as tmp:
        tmp=Path(tmp)
        for name in changed:
            dest=tmp/'next'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/name,dest)
            if C.sha(dest)!=raw[name]:raise ValueError('Exact prepared replacement differs')
        if C.inventory(package)!=before:raise ValueError('Canonical43 changed before transaction')
        try:
            for name in changed:
                dest=package/name;dest.parent.mkdir(parents=True,exist_ok=True);os.replace(tmp/'next'/name,dest)
            C.guard(package)
            if C.inventory(package)!=raw:raise ValueError('Installed complete51 RAW differs')
            result=dict(schema='zangief-actual-A0C-stale24-reversible51-install-v2',pass_all=True,installed=True,
                full51_RAW=raw,original43_RAW=before,protected39_RAW_exact=True,backup_path=str(backup),
                source_stage=str(stage),source_proof_sha256=C.sha(stage/'jab-source.json'),
                actual_source_export_sha256=C.SOURCE_EXPORT,actual_full_contact_sha256=C.NATIVE,
                current_context_short_sha256=C.E.SHORT,current_execution_ready_sha256=C.E.READY_SHA,
                canonical_only_full51_repeat_required=True,actual_compiled51_verified=False,
                GPU_or_live_gameplay_verified=False,helper_sha256=C.sha(__file__))
            with receipt.open('xb')as f:f.write(C.encode(result))
        except BaseException:
            for name in changed:
                if name in before:
                    restore=tmp/'restore'/name;restore.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(backup/name,restore);os.replace(restore,package/name)
                elif(package/name).exists():(package/name).unlink()
            if C.inventory(package)!=before:raise RuntimeError('Original43 rollback did not reproduce every RAW byte')
            raise
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--package',type=Path,default=ROOT/'extra_characters/Zangief')
    p.add_argument('--backup',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args();r=install(a.stage,a.package,a.backup,a.receipt)
    print(C.encode(dict(installed=r['installed'],physical_inputs=len(r['full51_RAW']),canonical_repeat_still_required=True)).decode())
