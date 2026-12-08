"""Lightweight host analysis of saved native catch-rectangle operands."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np


def vector(value):
    return np.array(struct.unpack('>3f', bytes.fromhex(value)), dtype=float)


def interval(point, direction, limits, low, high):
    for value, delta, bound in zip(point, direction, limits):
        if delta == 0:
            if abs(value) > bound:
                return None
        else:
            a, b = sorted(((-bound-value)/delta, (bound-value)/delta))
            low, high = max(low, a), min(high, b)
    return (float(low), float(high)) if low <= high else None


def analyze(path):
    raw = path.read_bytes()
    source = json.loads(raw)
    events = {event['id']: event for event in source['events']}
    if len(events) != len(source['events']):
        raise ValueError('Duplicate actual event identities')
    rows = []
    for event in source['events']:
        if event['kind'] != 'rectangle':
            continue
        parent = events[event['ancestry'][-1]]
        if parent['kind'] != 'geometry' or not parent['returned'] or not event['returned']:
            raise ValueError('Actual closed geometry-to-rectangle ancestry required')
        matrix = np.array(struct.unpack('>16f', bytes.fromhex(event['matrix']))).reshape(4, 4)
        current, previous = vector(event['current_position']), vector(event['previous_position'])
        offset, extent, scale = (vector(event[k]) for k in ('offset', 'extent', 'scale'))
        radius = struct.unpack('>f', int(event['radius_word'], 16).to_bytes(4, 'big'))[0]
        if (not all(np.isfinite(x).all() for x in (matrix, current, previous, offset, extent, scale))
                or not np.all(scale > 0) or not np.isfinite(radius) or radius < 0):
            raise ValueError('Invalid recorded Float32 operands')
        point = (np.r_[current, 1] @ matrix)[:3]-offset
        old = (np.r_[previous, 1] @ matrix)[:3]-offset
        limits = extent+radius/scale
        if event['operation'] == 2:
            predicted = bool(np.all(np.abs(point) <= limits))
        elif event['operation'] == 3:
            predicted = interval(point, old-point, limits, 0., 1.) is not None
        else:
            raise ValueError('Unreviewed native rectangle operation')
        if event['result'] not in (0, 1) or predicted != bool(event['result']) or predicted != bool(parent['result']):
            raise ValueError('Host model differs from the actual native recorded result')
        forward = interval(point, matrix[0, :3]*parent['owner_before']['LR'], limits, 0., float('inf'))
        rows.append(dict(rectangle_event_id=event['id'], geometry_event_id=parent['id'], tick=event['tick'],
            owner_clock=struct.unpack('>f', int(parent['owner_before']['clock'], 16).to_bytes(4, 'big'))[0],
            hurt_joint=int.from_bytes(bytes.fromhex(parent['hurt_bytes'])[4:8], 'big'),
            operation=event['operation'], native_result=event['result'], host_classification=predicted,
            transformed_current_minus_offset=point.tolist(), expanded_limits=limits.tolist(),
            axis_excess=(np.abs(point)-limits).tolist(),
            minimum_forward_X_translation_for_frozen_current_point=forward[0] if forward else None,
            current_equals_previous_RAW=event['current_position'] == event['previous_position'],
            actual_operands={k: event[k] for k in ('matrix', 'offset', 'extent', 'scale',
                                                  'current_position', 'previous_position', 'radius_word')}))
    if not rows:
        raise ValueError('No saved native rectangle queries')
    return dict(receipt_path=str(path.resolve()), receipt_sha256=hashlib.sha256(raw).hexdigest(),
                ROM_sha256=source['rom_sha256'], rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', nargs=2, action='append', metavar=('NAME', 'PATH'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    if a.output.exists() or len({name for name, _ in a.receipt}) != len(a.receipt):
        raise ValueError('Fresh output and distinct subject names required')
    subjects = [dict(name=name, **analyze(Path(path))) for name, path in a.receipt]
    report = dict(schema='bomberman-saved-grab-rectangle-operands-analysis-v1', completed=True,
        subjects=subjects, actual_queries=sum(len(s['rows']) for s in subjects),
        all_actual_query_results_match_declared_host_model=True,
        helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        primary_reference='https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/gm/gmcollision.c',
        scope=['Actual target inverse matrices/offsets/extents/scales were already saved at lower-level calls',
               'Exact Float32 inputs evaluated with host Float64; no fresh native replay or error bound',
               'Radius-expanded local box; forward-X perturbations freeze target/current hurt transforms',
               'This is neither a Euclidean surface gap nor an authored source-extension requirement'],
        original_Mario_control_executed=False, source_fix_chosen=False, GPU_or_gameplay_accepted=False)
    a.output.mkdir(parents=True)
    (a.output/'rectangle-analysis.json').write_bytes((json.dumps(report, indent=2, allow_nan=False)+'\n').encode())
    summary = [dict(name=s['name'], rows=len(s['rows']), native_positive=sum(bool(r['native_result']) for r in s['rows']),
        minimum_frozen_current_point_X=min((r['minimum_forward_X_translation_for_frozen_current_point']
            for r in s['rows'] if r['minimum_forward_X_translation_for_frozen_current_point'] is not None), default=None))
        for s in subjects]
    print(json.dumps(dict(completed=True, subjects=summary)), flush=True)


if __name__ == '__main__':
    main()
