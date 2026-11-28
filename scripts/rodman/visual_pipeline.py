"""Canonical-only63-file visual reexport using the existing coordinator lease."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import visual_contract as contract
from scripts.blitz_humanoid.profile import read_donor, derive_profile
from scripts.blitz_pipeline import install_outputs

PACKAGE = ROOT / 'extra_characters/Rodman'


def run(args):
    # Reject overrides and guard complete physical inputs before donor/export.
    if any(getattr(args, n, False) for n in ('create', 'author_signatures')) or any(getattr(args, n, None) is not None for n in ('kit_study', 'kit_native_proof')):
        raise ValueError('Installed Rodman visual layer rejects old author/study/proof overrides')
    proof, _ = contract.guard(PACKAGE)
    before = contract.inventory(PACKAGE)
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required; no nested wrapper')
    resources, donor_main, donor_model = read_donor(args.rom)
    if derive_profile(resources, donor_main, donor_model) != contract.read(PACKAGE / 'profile.json'):
        raise ValueError('Actual Rodman native26 profile changed')
    folder = ROOT / 'artifacts/rodman/exports' / datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    donor = folder / 'donor'
    donor.mkdir()
    (donor / 'main.bin').write_bytes(donor_main)
    (donor / 'character.bin').write_bytes(donor_model)
    exported = folder / 'actual-visual-source-export'
    argv = [str(args.blender), '--background', '--threads', '2', '--disable-autoexec',
        '--python-exit-code', '1', '--python', str(ROOT / 'scripts/rodman/export_visual_source.py'), '--',
        '--package', str(PACKAGE), '--donor', str(donor), '--output', str(exported)]
    with (folder / 'source-export.stdout.log').open('w', encoding='utf-8') as stdout, (folder / 'source-export.stderr.log').open('w', encoding='utf-8') as stderr:
        completed = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=600,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if completed.returncode:
        raise RuntimeError('Actual visual source export failed; preserve ' + str(folder))
    actual = contract.read(exported / 'visual-reexport.json')
    if (not actual['pass_all'] or actual['source_sha256'] != contract.SOURCE
            or (actual['actual_source_Action_count'], actual['actual_clip_reexports']) != (21, 12)
            or not actual['source_not_saved'] or not actual['actual_model_ball_moves_and_all12_RAW_exact']):
        raise ValueError('Complete actual canonical21/12 model/ball/offset reexport required')
    stage = folder / 'package'
    shutil.copytree(PACKAGE, stage)
    for name, row in actual['files'].items():
        if contract.sha(exported / name) != before[name] or row['sha256'] != before[name]:
            raise ValueError('Actual canonical visual reexport differs RAW: ' + name)
        shutil.copyfile(exported / name, stage / name)
    contract.guard(stage)
    if contract.inventory(stage) != before or contract.inventory(PACKAGE) != before:
        raise ValueError('Canonical-only complete63 reexport must reproduce every physical byte')
    report = dict(pass_all=True, character='Rodman', schema='rodman-photo-visual-stage-v1', installed=False,
        stage=str(stage), stage_only=bool(getattr(args, 'stage_only', False)), routine_canonical_only=True,
        source_authority=str(PACKAGE / 'rodman.blend'), source_sha256=contract.SOURCE,
        actual_source_Action_count=21, owned_clips=12, physical_inputs=63,
        protected52_predecessor_inputs_RAW_exact=True, all12_V7_native_BINs_RAW_exact=True,
        old_kit_proof_pins_unchanged=True, source_reexport_proof_sha256=contract.sha(exported / 'visual-reexport.json'),
        files={n: dict(sha256=h, bytes=(stage/n).stat().st_size) for n,h in before.items()},
        live_gameplay_verified=False)
    (folder / 'stage-report.json').write_bytes(contract.encode(report))
    if not getattr(args, 'stage_only', False):
        ready = folder / 'atomic-install-inputs'
        shutil.copytree(stage, ready)
        (ready / 'report.json').write_bytes(contract.encode(report))
        install_outputs(ready, PACKAGE, tuple(before))
        contract.guard(PACKAGE)
        if contract.inventory(PACKAGE) != before:
            raise ValueError('Matched visual63 repeat installation changed physical inputs')
        report['installed'] = True
        (folder / 'stage-report.json').write_bytes(contract.encode(report))
    print(json.dumps(dict(pass_all=True, stage=str(stage), physical_inputs=63,
        actual_source_Actions=21, actual_native_clips=12, installed=report['installed'])), flush=True)
    return report
