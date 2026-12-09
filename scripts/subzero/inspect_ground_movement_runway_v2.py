"""Additive Sector Z native-map opportunity check; no CPU execution."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.inspect_ground_movement_runway_v1 import C, P, CompiledRom, LogicalFiles, stage_record, table_metadata


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--capture', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    if a.output.exists():
        raise ValueError('Fresh read-only opportunity report required')
    cap = a.capture.resolve()
    P.require_public_compile(cap, cap/'inputs')
    build = C.read(cap/'build.json')
    rom = CompiledRom(Path(build['captured_rom']))
    _, _, table = table_metadata(rom, build)
    logical = LogicalFiles(table)
    stage = stage_record(rom, logical, 1)
    floor = next(f for g in stage['collision_groups'] for f in g['floors'] if f['line'] == 1)
    points = floor['points']
    if not all(points[i][0] < points[i+1][0] for i in range(len(points)-1)):
        raise ValueError('Sector Z main floor must be a continuous increasing-X polyline')
    lo, hi = points[0][0], points[-1][0]
    cases = []
    for facing, spawn in ((1, 0), (-1, 3)):
        matches = [row for row in stage['map_objects_stride6'] if row[0] == spawn]
        if len(matches) != 1:
            raise ValueError('Native declared MapSpawn is absent or duplicated')
        x, y = matches[0][1:]
        distance = hi-x if facing == 1 else x-lo
        if distance < 6000:
            raise ValueError('Native Sector Z MapSpawn does not contain the declared6000-unit conservative travel')
        cases.append(dict(facing=facing, native_MapSpawn_argument=spawn,
            native_mapobj_position=[x, y, 0], continuous_floor_line=1,
            floor_X_extent=[lo, hi], available_horizontal_extent=distance,
            conservative_required_horizontal_extent=6000))
    report = dict(schema='subzero-public104-native-SectorZ-runway-opportunity-v1', passed=True,
        helper_sha256=C.sha(Path(__file__)), parent_inspector_sha256=C.sha(Path(__file__).with_name('inspect_ground_movement_runway_v1.py')),
        build_sha256=C.sha(cap/'build.json'), ROM_sha256=P.ROM_SHA,
        stage=stage, declared_cases=cases,
        required_native_checks=['Actual MP/GR publication must match these File-backed arrays.',
            'Main-floor collision DObj world carrier must stay static/identity.',
            'The real actor must remain on continuous main-floor line1 without damage, jostle or edge interference.'],
        scope='Source-backed sloped-surface movement diagnostic, not a flat-floor aesthetic test.',
        native_CPU_or_runtime_floor_contact_accepted=False)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('xb') as stream:
        stream.write(C.encode(report))
    print(json.dumps(dict(passed=True, report=str(a.output), sha256=C.sha(a.output), cases=cases)))


if __name__ == '__main__':
    main()
