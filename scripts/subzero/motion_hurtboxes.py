"""Inherited eleven-box exposure envelope, not a claim that all skin is covered.

Native ftParamResetFighterDamageCollsAll (800E8B00) halves the three descriptor
size components before gmCollisionTestRectangle (800EE300). Placement/grabbability
are classification fields; they are preserved rather than used as scales.
Primary source: VetriTheRetri/ssb-decomp-re src/ft/ftparam.c and gm/gmcollision.c.
"""
import hashlib
import math
import struct
import numpy as np
from scripts.subzero.native_specials import local

REGIONS = {5: (5,), 6: (6,), 12: (11, 12), 14: (14,), 8: (8,),
           15: (15, 16), 9: (9, 10), 25: (25,), 20: (20,),
           26: (26, 28), 21: (21, 23)}
CHANNELS = ('rx', 'ry', 'rz', 'tx', 'ty', 'tz', 'sx', 'sy', 'sz')


def descriptors(main, profile):
    start = profile['engine']['attribute_offset'] + 0x104
    raw = main[start:start + 11 * 36]
    boxes = []
    for i in range(11):
        joint, placement, grab, *v = struct.unpack_from('>3i6f', raw, i * 36)
        if joint not in REGIONS:
            raise ValueError('Measure new actual hurt descriptor ownership before auditing')
        boxes.append(dict(engine_joint=joint, placement=placement, grabbable=grab,
                          offset=v[:3], native_half_size=[x / 2 for x in v[3:]]))
    return raw, boxes


def exposure(box, matrices, clouds):
    joint = box['engine_joint'] - 4
    inverse = np.linalg.inv(matrices[joint])
    worst = -math.inf
    for engine in REGIONS[box['engine_joint']]:
        i = engine - 4
        if i not in clouds or not len(clouds[i]):
            continue
        transform = inverse @ matrices[i]
        points = clouds[i] @ transform[:3, :3].T + transform[:3, 3]
        worst = max(worst, float((np.abs(points - box['offset']) - box['native_half_size']).max()))
    return worst


def inherited_envelope(profile, fighter, reference_dir, reference, clouds, boxes):
    import figatree as FT
    maxima = {b['engine_joint']: -math.inf for b in boxes}
    rows = []
    for slot, row in reference['routes'].items():
        data = (reference_dir / (slot + '.bin')).read_bytes()
        if hashlib.sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Qualified inherited reference resource changed')
        decoded = FT.load(fighter, data, 0, row['flags'])
        if decoded['note'] or decoded['frames'] != row['duration_ticks'] + 1:
            raise ValueError('Actual inherited native animation tree/clock differs')
        for tick in range(decoded['frames']):
            matrices = []
            for j in profile['joints']:
                bind = j['bind_local']
                defaults = (*bind['rotation_radians'], *bind['translation'], *bind['scale'])
                values = decoded['values'].get('joint_' + f"{j['index']:02d}", {})
                pose = [values[k][tick] if k in values else d for k, d in zip(CHANNELS, defaults)]
                m = np.asarray(local(pose))
                matrices.append(m if j['parent'] is None else matrices[j['parent']] @ m)
            values = {b['engine_joint']: exposure(b, matrices, clouds) for b in boxes}
            rows.append(dict(slot=slot, frame=tick, signed_joint_local_exposure_native=values))
            maxima = {joint: max(value, values[joint]) for joint, value in maxima.items()}
    return dict(actual_inherited_integer_poses=len(rows), rows=rows,
                maximum_signed_joint_local_exposure_native=maxima,
                metric='Per-region local AABB skin exposure, not union coverage or damage simulation; positive inherited uncovered skin is retained and reported')


def compare_new(box, source, native, clouds, baseline_maximum):
    source_value, native_value = exposure(box, source, clouds), exposure(box, native, clouds)
    h = box['engine_joint'] - 4
    si, ni = np.linalg.inv(source[h]), np.linalg.inv(native[h])
    bound = actual = 0.
    for engine in REGIONS[box['engine_joint']]:
        i = engine - 4
        if i not in clouds or not len(clouds[i]):
            continue
        a, b = si @ source[i], ni @ native[i]
        radius = float(np.linalg.norm(clouds[i], axis=1).max())
        bound = max(bound, float(np.linalg.norm(a[:3, :3] - b[:3, :3], 2)) * radius + float(np.linalg.norm(a[:3, 3] - b[:3, 3])))
        pa = clouds[i] @ a[:3, :3].T + a[:3, 3]
        pb = clouds[i] @ b[:3, :3].T + b[:3, 3]
        actual = max(actual, float(np.linalg.norm(pa - pb, axis=1).max()))
    row = dict(engine_joint=box['engine_joint'], inherited_maximum_outside_native=baseline_maximum,
               new_source_outside_native=source_value, new_packed_outside_native=native_value,
               actual_source_packed_local_point_delta_native=actual,
               derived_source_packed_local_operator_bound_native=bound)
    if actual > bound + 1e-6:
        raise ValueError('Actual local point error exceeds its composed operator bound: ' + str(row))
    if source_value > baseline_maximum + 1e-6 or native_value > baseline_maximum + bound + 1e-6:
        raise ValueError('New acting increases inherited region exposure beyond its derived codec bound: ' + str(row))
    return row
