"""Materialize the exact private281 source proposal; no export/build/install."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import captured_tuck_matched_contract_v2 as OWN

HELPERS = ('scripts/bomberman/prepare_captured_tuck_source_v2.py',
    'scripts/bomberman/captured_tuck_matched_contract_v2.py',
    'scripts/bomberman/captured_tuck_source_contract_v1.py',
    'scripts/bomberman/moves_captured_tuck_v1.py',
    'scripts/bomberman/extract_captured_source56_v1.py',
    'scripts/bomberman/extract_captured_source56_normals_v1.py',
    'scripts/bomberman/export_captured_tuck_base_v2.py',
    'scripts/bomberman/verify_captured_source56_v1.py',
    'scripts/bomberman/study_captured_cubic16_feasibility_v2.py')


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('parent-capture', 'predecessor-source', 'study', 'packets', 'merged-study', 'cubic-study', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    capture, predecessor, study, packets, merged, cubic = (OWN.chain(getattr(a, n)) for n in
        ('parent_capture', 'predecessor_source', 'study', 'packets', 'merged_study', 'cubic_study'))
    out = OWN.chain(a.output, True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own preparation output required')
    for protected in (capture, predecessor, study, packets, merged, cubic):
        OWN.need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)), 'Output overlaps input')
    checked = OWN.proposal(capture, predecessor, study, packets, merged, cubic)
    original = OWN.SAFE.snapshot(predecessor, 275)
    helpers = {n: OWN.sha(OWN.chain(ROOT/n).read_bytes()) for n in HELPERS}
    parent_rom = checked['parent'].rom_path.read_bytes(); parent_symbols = checked['parent'].symbols_path.read_bytes()
    delay = OWN.chain(ROOT/'src/InputDelay.asm'); delay_raw = delay.read_bytes()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-private-owned56-cubic-source281-preparation-v2', passed=False,
        installed=False, stage=None, parent_capture=str(capture),
        parent278_RAW={n: OWN.sha(b) for n, b in checked['parent_files'].items()},
        proposed281_RAW={n: OWN.sha(b) for n, b in checked['files'].items()},
        consumed_actual_inputs=checked['consumed'], helpers=helpers,
        fresh_model_or_198_replay_or_native_qualification=False)
    try:
        stage = OWN.materialize(checked['files'], out/'Bomberman')
        OWN.guard(stage, capture, predecessor, study, packets, merged, cubic)
        report.update(passed=True, stage=str(stage), physical_inputs=281, managed_inputs=237,
            selected_source56_scene=OWN.SCENE, selected_source56_scene_sha256=OWN.SCENE_SHA,
            retained_parent55_primary_scene_RAW_exact=True, all_old198_packet_bytes_exact=True,
            new_cubic_packet=dict(path=OWN.PACKET, bytes=4920, sha256=OWN.PACKET_SHA, flags=0x80000001),
            runtime5bed_RAW_exact=True, original150_and177_exact_required_after_compile=True)
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        checks = dict(canonical275_RAW_exact=OWN.SAFE.snapshot(predecessor, 275) == original,
            parent278_source_RAW_exact=OWN.SAFE.snapshot(capture/'inputs', 278) == dict(checked['parent_files']),
            parent_ROM_symbols_RAW_exact=checked['parent'].rom_path.read_bytes() == parent_rom
                and checked['parent'].symbols_path.read_bytes() == parent_symbols,
            consumed_proofs_RAW_exact=all(OWN.sha(OWN.chain(n).read_bytes()) == h for n, h in checked['consumed'].items()),
            declared_helpers_RAW_exact=helpers == {n: OWN.sha(OWN.chain(ROOT/n).read_bytes()) for n in HELPERS},
            canonical_InputDelay_RAW_exact=delay.read_bytes() == delay_raw)
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['passed'] = report['passed'] and all(checks.values())
        with (out/'preparation.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False); stream.write('\n')
        OWN.need(all(checks.values()), 'Private281 preparation input protection failed')
    print(json.dumps(dict(passed=report['passed'], stage=report['stage'], physical_inputs=281, managed_inputs=237)))


if __name__ == '__main__':
    main()
