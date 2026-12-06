"""Float64 diagnostic of saved native Q16 matrices and actual VTX/TRI data.

No native calls or RSP/GPU equivalence. N64 row-vector layout follows native
matrix.c syMatrixF2L/syMatrixTraF; child matrices pre-multiply the current
row-vector matrix. Preserve every recorded token/order, including camera.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compose(matrices, tokens):
    result = np.eye(4, dtype=np.float64)
    for token in tokens:
        raw = bytes.fromhex(matrices[token]['raw_hex'])
        halves = struct.unpack('>32H', raw)
        values = [(((hi << 16) | lo) - (0x100000000 if hi & 0x8000 else 0)) / 65536
                  for hi, lo in zip(halves[:16], halves[16:])]
        if values != matrices[token]['native_fixed_values']:
            raise ValueError('Saved native matrix words/decoded values differ')
        result = np.asarray(values, dtype=np.float64).reshape(4, 4) @ result
    return result


def analyze(trace):
    loads = trace['vertex_loads']
    transformed = {}
    groups = defaultdict(list)
    alpha = defaultdict(list)
    cull = defaultdict(Counter)
    for triangle in trace['triangles']:
        joint = triangle['joint']
        points = []
        for load_id, index in triangle['corners']:
            key = load_id, index
            row = loads[load_id]
            if row['joint'] != joint or not 0 <= index < row['count']:
                raise ValueError('Saved own cache corner attribution differs')
            raw = bytes.fromhex(row['raw_hex'])
            vertex = struct.unpack_from('>hhhHhhBBBB', raw, index*16)
            alpha[joint].append(vertex[-1])
            if key not in transformed:
                model = compose(trace['matrices'], row['modelview_tokens'])
                projection = compose(trace['matrices'], row['projection_tokens'])
                transformed[key] = np.asarray([*vertex[:3], 1.], dtype=np.float64) @ model @ projection
            points.append(transformed[key])
        groups[joint].append(points)
        cull[joint][hex(triangle['geometry'] & 0x600)] += 1
    result = {}
    for joint, values in groups.items():
        clip = np.asarray(values, dtype=np.float64)
        if not np.isfinite(clip).all() or np.any(clip[:, :, 3] == 0):
            raise ValueError('Nonfinite/zero-W projected native diagnostic: ' + joint)
        ndc = clip[:, :, :3] / clip[:, :, 3:4]
        xy = ndc[:, :, :2]
        v, w = xy[:, 1]-xy[:, 0], xy[:, 2]-xy[:, 0]
        area = v[:, 0]*w[:, 1]-v[:, 1]*w[:, 0]
        planes = np.concatenate((clip[:, :, 3:4]+clip[:, :, :3], clip[:, :, 3:4]-clip[:, :, :3]), axis=2)
        outside = np.any(np.all(planes < 0, axis=1), axis=1)
        result[joint] = dict(triangles=len(clip), actual_cull_bits=dict(cull[joint]),
            clip_W_min=float(clip[:, :, 3].min()), clip_W_max=float(clip[:, :, 3].max()),
            ndc_min=ndc.min(axis=(0, 1)).tolist(), ndc_max=ndc.max(axis=(0, 1)).tolist(),
            nonpositive_W_corners=int((clip[:, :, 3] <= 0).sum()),
            trivially_outside_clip_volume=int(outside.sum()),
            signed_area_positive=int((area > 1e-12).sum()),
            signed_area_negative=int((area < -1e-12).sum()),
            projected_zero_area=int((np.abs(area) <= 1e-12).sum()),
            maximum_absolute_projected_area=float(np.abs(area).max()),
            vertex_alpha_min=min(alpha[joint]), vertex_alpha_max=max(alpha[joint]))
    return dict(joints=result, triangles=sum(len(v) for v in groups.values()),
                unique_load_vertex_pairs=len(transformed),
                derivation='Float64 composition of exact captured native Q16 matrices and actual cache indices; no RSP fixed-point multiply/clip/viewport/cull emulation',
                GPU_or_runtime_appearance_accepted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture = json.loads(args.capture.read_text())
    if capture['phase'] != 'complete' or not capture['all_body_DL_triangle_counts_match'] or not capture['package_unchanged']:
        raise ValueError('Require actual completed true-task-root part-count observation')
    if args.output.exists():
        raise ValueError('Fresh diagnostic output only')
    rows = []
    for row in capture['rows']:
        entry = row.get('GBI_provenance')
        path = Path(entry['path']) if entry else args.capture.parent / row['provenance_file']
        expected = entry['sha256'] if entry else row['provenance_sha256']
        if sha(path) != expected:
            raise ValueError('Actual native provenance hash differs')
        trace = json.loads(path.read_text())
        rows.append(dict(selected=row['selected'], context=row['context'], provenance_sha256=expected,
                         **analyze(trace)))
    result = dict(schema='subzero-saved-native-projection-diagnostic-v1',
                  actual_capture=str(args.capture.resolve()), actual_capture_sha256=sha(args.capture),
                  source_or_native_state_modified=False, rows=rows,
                  no_RSP_GPU_or_gameplay_acceptance=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(rows=len(rows), triangles_per_row=[r['triangles'] for r in rows], output=str(args.output))))


if __name__ == '__main__':
    main()
