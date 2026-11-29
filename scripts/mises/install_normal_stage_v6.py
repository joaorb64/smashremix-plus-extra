"""Reversible full41 install after reviewed first actual source export.

The coordinator supplies literal record/receipt hashes from that first export.
No canonical repeat is required before installation. After install, all41 must
reproduce from canonical source before any fresh build/qualification.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.source_contract import PACKAGE, sha
from scripts.mises.normal_layer import validate_stage, need, BASELINE27, dictionary_sha
from scripts.mises import normal41_receipts_v8 as EVIDENCE


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(Path(folder).rglob('*')) if p.is_file()}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator sole lease required for canonical matched-set mutation')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', type=Path, required=True)
    p.add_argument('--record-sha256', required=True)
    p.add_argument('--source-export-receipt', type=Path, required=True)
    p.add_argument('--source-export-receipt-sha256', required=True)
    p.add_argument('--input-full-proof',type=Path,required=True)
    p.add_argument('--input-full-sha256',required=True)
    p.add_argument('--contact-full-proof',type=Path,required=True)
    p.add_argument('--contact-full-sha256',required=True)
    p.add_argument('--backup-dir', type=Path, required=True)
    p.add_argument('--receipt', type=Path, required=True)
    a = p.parse_args()
    stage, backup, result_path = a.stage.resolve(), a.backup_dir.resolve(), a.receipt.resolve()
    _, record = validate_stage(stage, a.record_sha256)
    need(sha(a.source_export_receipt) == a.source_export_receipt_sha256, 'Literal actual first-source-export receipt required')
    exported = json.loads(a.source_export_receipt.read_text())
    staged_raw = inventory(stage)
    EVIDENCE.verify_source_receipt(a.source_export_receipt,staged_raw)
    EVIDENCE.verify_input_receipt(a.input_full_proof,a.input_full_sha256)
    EVIDENCE.verify_contact_receipt(a.contact_full_proof,a.contact_full_sha256,stage)
    need(exported['schema'] == 'mises-actual-source17-complete41-export-v1' and exported['pass_all'] and
         exported['source_regenerated'] and exported['normal_source_sha256'] == a.record_sha256 and
         exported['source25_sha256'] == record['actual_source25_sha256'] and
         exported['native_clips'] == 17 and exported['registered_resources'] == 19 and
         exported['actual_source_quarter_poses'] == 1267 and exported['geometry_support_body_book_pass'] and
         exported['files41_RAW'] == staged_raw, 'First actual regenerated full41/source/native/physical receipt must match every byte')
    original = inventory(PACKAGE)
    need(original == record['original27_RAW'] and dictionary_sha(original) == BASELINE27,
         'Exact qualified complete27 baseline required before first reversible install')
    need(not backup.exists() and not result_path.exists() and PACKAGE.resolve() not in backup.parents and
         PACKAGE.resolve() not in result_path.parents and stage not in result_path.parents and backup not in result_path.parents and
         backup not in stage.parents and stage not in backup.parents,
         'Fresh separate original27 backup/result paths required')
    backup.mkdir(parents=True)
    for name, expected in original.items():
        target = backup / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PACKAGE / name, target)
        need(sha(target) == expected, 'Full original27 backup failed')
    payloads = {name: (stage / name).read_bytes() for name in staged_raw}
    changed, temporary = [], []
    try:
        for name, data in payloads.items():
            target = PACKAGE / name
            target.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary_name = tempfile.mkstemp(prefix=target.name + '.', suffix='.installing', dir=target.parent)
            temp = Path(temporary_name)
            temporary.append(temp)
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(data)
            os.replace(temp, target)
            changed.append(name)
        validate_stage(PACKAGE, a.record_sha256)
        need(inventory(PACKAGE) == staged_raw, 'Installed complete41 differs from the reviewed regenerated first export')
    except BaseException:
        for name in reversed(changed):
            target = PACKAGE / name
            if name in original:
                target.write_bytes((backup / name).read_bytes())
            else:
                target.unlink(missing_ok=True)
        need(inventory(PACKAGE) == original, 'Original27 rollback did not restore every byte')
        raise
    finally:
        for temp in temporary:
            temp.unlink(missing_ok=True)
    result = dict(schema='mises-reviewed-first-export-reversible41-install-v6-final-css-constructed-tags', installed=True,
        actual_fresh_same_helper_smoke_sha256=EVIDENCE.SMOKE,
        actual_current_import_provenance_sha256=EVIDENCE.IMPORT_PROVENANCE_SHA,
        actual_shared_CSS_transition_sha256=EVIDENCE.CSS_TRANSITION_SHA,
        actual_corrected_lifecycle_input_sha256=a.input_full_sha256,
        actual_corrected_lifecycle_contact_sha256=a.contact_full_sha256,
        normal_source_sha256=a.record_sha256, actual_source_export_receipt_sha256=sha(a.source_export_receipt),
        baseline27_backup=str(backup), original27_RAW=original, installed41_RAW=staged_raw,
        native_clips=17, registered_resources=19, canonical_only_repeat_required_before_build=True,
        build_qualified=False, GPU_or_live_gameplay_verified=False)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(installed=True, physical_files=41, canonical_repeat_required_before_build=True)))


if __name__ == '__main__':
    main()
