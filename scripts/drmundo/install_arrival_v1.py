"""Held reversible first269 install; canonical repeat is a later separate gate.

Only root may run this through the existing resource lease after reviewing the
actual report-bearing stage. It does not build or qualify the fighter.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo import arrival_package_v1 as K

STAGE_ROOT_SHA256='cd2254a9b35c712a1b42aa5107fc286cd9b03e3a9ba658e6ac047e8de04bef2f'
STAGE_REPORT_SHA256='a1d1f25c7c8676698491d23a48a85d919d61bdd887372ebf57003644763331f3'
SOURCE_EXPORT_SHA256='f74beb2aa6661f31054a9b9b0374d844617c3a9562696714fff233fe2e04fe58'


def install(stage,review_path,backup_root,package):
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole resource lease required')
    K.need(STAGE_ROOT_SHA256 is not None and STAGE_REPORT_SHA256 is not None,
           'Held until actual complete269 stage/root literals are reviewed')
    stage,review_path,backup_root,package=map(lambda p:Path(p).resolve(),(stage,review_path,backup_root,package))
    K.need(package==(K.ROOT/'extra_characters/DrMundo').resolve() and
           stage.is_relative_to((K.ROOT/'artifacts/drmundo/exports').resolve()) and
           backup_root.is_relative_to((K.ROOT/'artifacts/drmundo').resolve()) and
           not backup_root.exists(),'Exact canonical target, actual export stage and fresh own backup required')
    report=K.validate_stage(stage);review=K.read(review_path)
    K.need(K.sha(review_path)==STAGE_ROOT_SHA256 and K.sha(stage/'report.json')==STAGE_REPORT_SHA256 and
        review['schema']=='drmundo-root-actual-source61-matched269-stage-review-v1' and
        review['actual_stage_report_sha256']==STAGE_REPORT_SHA256 and
        review['actual_source_export_sha256']==SOURCE_EXPORT_SHA256 and
        all(review[key] is True for key in ('all269_physical_report_rows_verified',
            'all60_source_packets_and_original58_RAW_verified','exactly_five_overlays_four_additions_and260_protected_RAW',
            'current265_unchanged','accepted_for_reversible_first269_install_only')) and
        review['compiled_File_heap_boot_public_or_GPU_accepted'] is False,
        'Actual first269 review only, no compiled/public claim')
    records,prior,exported=K.outer_guard(stage)
    before=K.inventory(package);expected=records['authoring']['baseline265_RAW']
    K.need(before==expected and len(before)==265 and not(package/'report.json').exists() and len(report['files'])==269 and
           set(report['files'])==set(before)|K.ADDED and set(before)&K.ADDED==set(),
           'First install accepts exact qualified265, never a partial/new canonical set')
    # Backup includes all four support inputs. report.json remains transport only.
    backup_root.mkdir(parents=True);backup=backup_root/'backup265';backup.mkdir()
    for name in before:
        target=backup/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,target)
    K.need(K.inventory(backup)==before,'Complete265 RAW backup must precede any canonical write')
    (backup_root/'backup265.json').write_bytes(K.encode(dict(files=before,physical_inputs=265,
        original_report_absent=not(package/'report.json').exists(),source_sha256=before['drmundo.blend'])))
    receipt=dict(schema='drmundo-reversible-first269-install-v1',stage=str(stage),backup=str(backup),
        stage_report_sha256=STAGE_REPORT_SHA256,stage_root_sha256=STAGE_ROOT_SHA256,
        previous265_RAW=before,expected269_RAW=K.inventory(stage),installed=False,
        actual_canonical_repeat_sha256=None,compiled_File_heap_boot_public_or_GPU_accepted=False)
    try:
        for name in report['files']:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/name,target)
        K.outer_guard(package)
        K.need(K.inventory(package)==K.inventory(stage),'All269 installed physical inputs must match actual stage')
        receipt.update(installed=True,actual269_RAW=K.inventory(package),canonical_only_repeat_required_before_public=True)
    except BaseException as error:
        # Restore only the exact saved265 plus remove the four declared additions.
        for name in before:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(backup/name,target)
        for name in K.ADDED:
            target=(package/name).resolve()
            K.need(target.is_relative_to(package),'Rollback path escaped canonical package')
            if target.exists():target.unlink()
        K.need(K.inventory(package)==before,'Rollback must restore all265 original bytes')
        receipt.update(error=repr(error),rollback265_RAW_exact=True)
        (backup_root/'install.json').write_bytes(K.encode(receipt))
        raise
    (backup_root/'install.json').write_bytes(K.encode(receipt))
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','stage-root-review','backup-dir'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(install(a.stage,a.stage_root_review,a.backup_dir,K.ROOT/'extra_characters/DrMundo'),indent=2))
