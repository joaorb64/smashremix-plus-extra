"""Canonical-only complete41 adapter to the existing frozen Mises exporter.

The existing sole lease is inherited. No new launcher, installer, fallback
scene or reduced output package is provided.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts.mises import normal41_contract as C
from scripts.mises import normal_owned_export_v1 as OWN
from scripts.mises import normal41_completion_v1 as AUTH


def run(args):
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole lease required')
    record, before = C.guard(C.PACKAGE)
    C.need(not args.create_if_missing and not args.refresh_identity and not args.correct_reviewed_nose and
           Path(args.blend).resolve() == (C.PACKAGE / 'mises.blend').resolve() and
           Path(args.bindings).resolve() == (C.PACKAGE / 'animation_sources.json').resolve(),
           'Matched41 routine export must use installed canonical25 source; no creation/identity/study override')
    first = C.read(C.PREREQUISITES)['files']['source_export']['path']
    first_stage = Path(first).resolve().parent / 'staged'
    C.need(C.inventory(first_stage) == before, 'Actual regenerated first complete41 package required')
    AUTH.require_export_process(Path(OWN.__file__))
    run_dir = C.ROOT / 'artifacts/mises/production41-exports' / datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    run_dir.mkdir(parents=True, exist_ok=False)
    command = [sys.executable, '-u', str(C.ROOT / 'scripts/mises/normal_pipeline_v2.py'), '--rom', str(args.rom),
        '--blender', str(args.blender), '--blend', str(C.PACKAGE / 'mises.blend'), '--template', str(C.PACKAGE),
        '--record-sha256', C.RECORD, '--assert-match-to', str(first_stage), '--timeout', str(args.timeout)]
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)
    with (run_dir / 'export.stdout.log').open('w') as stdout, (run_dir / 'export.stderr.log').open('w') as stderr:
        result = OWN.run_owned_export(command, cwd=C.ROOT, stdout=stdout, stderr=stderr, timeout=args.timeout + 60, creationflags=flags, ledger=run_dir / 'export-owned-process.json')
    C.need(result.returncode == 0, 'Actual canonical41 source export failed; retain ' + str(run_dir))
    lines = (run_dir / 'export.stdout.log').read_text().splitlines()
    C.need(bool(lines), 'Actual canonical export returned no result')
    actual = json.loads(lines[-1])
    stage, receipt = Path(actual['stage']), Path(actual['source_export_receipt'])
    C.need(actual['pass_all'] and actual['canonical_only_repeat_passed'] and C.sha(receipt) == actual['source_export_receipt_sha256'],
           'Actual installed-source canonical repeat did not pass')
    C.verify_source_receipt(receipt, before)
    C.need(C.inventory(stage) == before == C.inventory(C.PACKAGE), 'Actual fresh complete41/current RAW differs')
    repeated = receipt.parent / 'canonical-repeat.json'
    C.need(C.read(repeated)['pass_all41_RAW'], 'Actual frozen exporter canonical-repeat result missing')
    report = dict(schema='mises-normal41-current-canonical-source-repeat-v1', pass_all=True,
        routine_canonical_only=True, source_authority=str((C.PACKAGE / 'mises.blend').resolve()),
        source_sha256=C.SOURCE, source_Actions=25, native_clips=17, all41_RAW=before,
        actual_export_command=command, actual_export_exit_code=result.returncode,
        actual_export_helper_sha256=C.sha(C.ROOT / 'scripts/mises/export_normal_source.py'),
        actual_source_receipt=str(receipt.resolve()), actual_source_receipt_sha256=C.sha(receipt),
        actual_canonical_repeat=str(repeated.resolve()), actual_canonical_repeat_sha256=C.sha(repeated),
        stage=str(stage.resolve()), installed=False, package_replaced=False)
    path = run_dir / 'canonical-source-repeat.json'
    path.write_bytes(C.encode(report))
    print(C.encode(dict(pass_all=True, stage=str(stage), stage_report=str(path), native_clips=17, resources=19, installed=False)).decode())
    return dict(report, stage_report=str(path.resolve()))
