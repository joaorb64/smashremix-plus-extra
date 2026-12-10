"""Owned107 capture authority for the unchanged typed33 semantic test class.

No old private-study guard, LIN decoder replacement, test body change or skip.
The current report and donor must be in this capture; no external report path
or historical package/report.json fallback can supply the current subject.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'tests')]
import test_skellington_movement_source70_v1 as SEM
from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington import movement_owned107_donor_v1 as D


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args()
    cap,output = C.safe(a.capture),C.safe(a.output)
    subject = Q.guard(cap/'inputs')
    C.need(not output.exists() and '..' not in output.parts
           and output.is_relative_to(ROOT/'artifacts/skellington')
           and not output.is_relative_to(cap) and not cap.is_relative_to(output),
           'Fresh ignored report must be disjoint from the entire captured input tree')
    build = json.loads((cap/'build.json').read_text(encoding='utf-8-sig'))
    ledger = build['package_sha256']
    C.need(type(ledger) is dict and all(type(n) is str and type(v) is str
           and re.fullmatch('[0-9a-fA-F]{64}',v) for n,v in ledger.items())
           and {n:v.lower()for n,v in ledger.items()} == subject['RAW'],
           'Default capture must include all107 physical inputs; only digest letter case is normalized')
    rom = Path(build['captured_rom'])
    if not rom.is_absolute():rom = cap/rom
    rom,symbols = C.safe(rom),C.safe(cap/'symbols.log')
    C.need(rom.parent == cap and C.sha(rom) == build['rom_sha256'].lower()
           and C.sha(symbols) == build['symbols_sha256'].lower(),
           'Actual capture-local matching ROM/symbols required')
    report_path = C.safe(cap/'export-report.json')
    current = json.loads(report_path.read_bytes())
    C.need(current['schema'] == 'skellington-owned-movement107-fresh-export-v1'
           and current['passed'] is True and current['source107_RAW'] == subject['RAW']
           and current['exported107_RAW'] == subject['RAW']
           and set(current['animations']) == set(subject['bindings'])|{'ENTRY_HILL'},
           'Capture needs the actual external current64-animation report, not its historical source report')
    profile = json.loads((cap/'inputs/profile.json').read_bytes())
    donor = D.verify_donor(cap/'donor',profile)
    controls = {str(path):C.sha(path)for path in
        (rom,symbols,cap/'build.json',report_path,Path(__file__),Path(SEM.__file__),
         Path(SEM.BASE.__file__),Path(SEM.OLD.__file__),Path(SEM.CODEC.__file__),Path(Q.__file__))}
    SEM.OLD.CONFIG = argparse.Namespace(rom=rom,symbols=symbols)  # Existing explicit test CLI API.
    SEM.MovementSource70Tests.__unittest_skip__ = False
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SEM.MovementSource70Tests)
    ids = [test.id()for test in suite]
    C.need(len(ids) == len(set(ids)) == 33,'Exact unchanged typed33 case domain required')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    unchanged = (Q.guard(cap/'inputs')['RAW'] == subject['RAW']
        and D.verify_donor(cap/'donor',profile) == donor
        and all(C.sha(Path(n)) == v for n,v in controls.items()))
    value = dict(schema='skellington-owned107-current-capture-typed33-v1',
        passed=bool(result.wasSuccessful()and not result.skipped and result.testsRun == 33 and unchanged),
        tests_run=result.testsRun,actual_planned_ids=ids,
        skipped=[(t.id(),s)for t,s in result.skipped],failures=[(t.id(),s)for t,s in result.failures],
        errors=[(t.id(),s)for t,s in result.errors],helpers_and_capture_RAW=controls,
        source107_RAW=subject['RAW'],source_author_sha256=Q.AUTHOR_SHA,
        root_review_sha256=Q.ROOT_REVIEW_SHA,ROM_sha256=C.sha(rom),symbols_sha256=C.sha(symbols),
        unchanged33_semantic_bodies=True,exact_declared_six_rotation_reader=SEM.CODEC.ROTATIONS,
        all_readsets_unchanged=unchanged,Man_full_scene8Mi_GPU_manual_accepted=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb')as stream:stream.write(Q.encode(value))
    if not value['passed']:raise SystemExit(1)


if __name__ == '__main__':
    main()
