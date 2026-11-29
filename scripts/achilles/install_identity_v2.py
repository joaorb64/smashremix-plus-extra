"""Reviewed complete86 install using a separate transactional report transport.

The clean86 package never gains report.json. The existing matched installer
receives a fresh87-file transport with an exact86-file copy list.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.achilles.identity_package import validate_complete, inventory, PACKAGE, sha
from scripts.blitz_pipeline import install_outputs

NATIVE_SHA = 'acbb28c83bda16c6fae4796824a2db66daee66422e233473cc19619864bb8b41'
ROOT_REVIEW_SHA = '75cac3d456e943d61de9cd1813b6eecb2bf27ded3aee900f675a6355fa786279'


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole coordinator lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('package', 'backup83', 'native-proof', 'root-review', 'transport', 'receipt'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args()
    source, backup, transport, receipt = (v.resolve() for v in (a.package, a.backup83, a.transport, a.receipt))
    protected = (source, backup, PACKAGE.resolve())
    if any(transport == q or transport.is_relative_to(q) or q.is_relative_to(transport)
           for q in protected) or any(receipt.is_relative_to(q) for q in (*protected, transport)):
        raise ValueError('Transport and external receipt must stay separate from the protected packages')
    if transport.exists() or receipt.exists():
        raise FileExistsError('Preserve all prior transport/install attempts')
    if sha(a.native_proof) != NATIVE_SHA or sha(a.root_review) != ROOT_REVIEW_SHA:
        raise ValueError('Actual reviewed native302 prerequisite changed')
    native, review = (json.loads(q.read_text()) for q in (a.native_proof, a.root_review))
    if (not native['pass_all'] or len(native['rows']) != 302 or not review['pass_requested_scope']
            or review['actual_receipt_sha256'] != NATIVE_SHA or review['actual_exit'] != 0):
        raise ValueError('Actual complete bounded identity playback review required')
    manifest, complete = validate_complete(source)
    original = manifest['quiet_identity']['original83_RAW']
    before = inventory(PACKAGE)
    if len(before) != 83 or before != original or inventory(backup) != original:
        raise ValueError('Exact complete current83 and preserved83 backup required')
    package_before, backup_before = inventory(source), inventory(backup)
    shutil.copytree(source, transport)
    if inventory(transport) != complete:
        raise ValueError('Fresh report transport differs from the reviewed86')
    report = dict(schema='achilles-complete86-external-install-transport-v1',
                  files={name: dict(sha256=digest, bytes=(transport/name).stat().st_size)
                         for name, digest in complete.items()})
    (transport/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    if len(inventory(transport)) != 87 or len(complete) != 86 or 'report.json' in complete:
        raise ValueError('Report must remain outside the selected86 package files')
    # The existing installer verifies every incoming byte before replacement,
    # retains per-file originals and rolls back all replaced paths on failure.
    installed = install_outputs(transport, PACKAGE, tuple(complete))
    after = inventory(PACKAGE)
    if after != complete or installed != complete:
        raise ValueError('Actual installed86 differs from the reviewed package')
    validate_complete(PACKAGE)
    if inventory(source) != package_before or inventory(backup) != backup_before:
        raise ValueError('Install altered the immutable first86 or original83 backup')
    result = dict(schema='achilles-complete86-identity-install-v2', pass_all=True,
                  source=str(source), transport=str(transport), before83_RAW=before, after86_RAW=after,
                  actual_native302_sha256=NATIVE_SHA, actual_root_review_sha256=ROOT_REVIEW_SHA,
                  source86_and_original83_backup_RAW_unchanged=True,
                  transport_report_copied_into_canonical=False,
                  canonical_only_repeat_still_required=True, build_and_live_gameplay_pending=True)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, complete86_installed=True, canonical_repeat_required=True)), flush=True)


if __name__ == '__main__':
    main()
