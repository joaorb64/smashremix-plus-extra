"""Pure recorded cap geometry for Blender-source diagnostics.

Exact function ASTs copied from authenticated host auditor834add15. This
module has no renderer, PIL, model parser, source-pose or filesystem fallback.
"""
import math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
REFINEMENT = ROOT / 'artifacts/zangief/refinement/combined-v2/leg-refinement.json'
BOOT_NAMES = ('shin.L', 'ankle.L', 'foot.L', 'shin.R', 'ankle.R', 'foot.R')
SOURCE_AUDITOR_SHA256 = '834add15efcf39077aaeec4e881039339cbd456d19006fe8086cd422621664de'

def need(condition, message):
    if not condition:
        raise ValueError(message)

def local_matrix(bind):
    x, y, z = bind['rotation_radians']
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array(((1, 0, 0), (0, cx, -sx), (0, sx, cx)))
    ry = np.array(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)))
    rz = np.array(((cz, -sz, 0), (sz, cz, 0), (0, 0, 1)))
    result = np.eye(4)
    result[:3, :3] = rz @ ry @ rx @ np.diag(bind['scale'])
    result[:3, 3] = bind['translation']
    return result

def closure_faces(profile, refinement):
    """Replay only the recorded rounded-contour construction, not source fitting."""
    worlds = []
    for joint in profile['joints']:
        local = local_matrix(joint['bind_local'])
        worlds.append(local if joint['parent'] is None else worlds[joint['parent']] @ local)
    conversion = np.eye(4)
    conversion[:3, :3] = profile['authoring_to_runtime']
    names = {j['name']: j['index'] for j in profile['joints']}
    rows, removed = [], []
    for cut_name, cut in refinement['cut_contours'].items():
        name, side = cut_name.split('.')
        parent = {'HIP': 'pelvis', 'KNEE': 'thigh.' + side, 'ANKLE': 'shin.' + side}[name]
        child = {'HIP': 'thigh.', 'KNEE': 'shin.', 'ANKLE': 'foot.'}[name] + side
        pivot, axis = np.asarray(cut['pivot']), np.asarray(cut['axis'])
        uv_by_point = {}
        for edge in cut['source_boundary_edges']:
            for point, uv in zip(edge['points'], edge['uvs']):
                uv_by_point.setdefault(tuple(round(v, 5) for v in point), np.asarray(uv, dtype=np.float32))
        for ring in cut['contours']:
            need(ring['mode'] == 'rounded_source_ring_at_native_pivot', 'Unreviewed closure grammar')
            points = np.asarray(ring['points'])
            uvs = [uv_by_point[tuple(round(v, 5) for v in p)] for p in points]
            radial = points - pivot
            radial -= np.outer(radial @ axis, axis)
            for owner, direction in ((parent, 1), (child, -1)):
                height, old, generated = ring['owner_cap_heights'][owner], points, []
                for angle in (math.pi / 6, math.pi / 3):
                    new = pivot + radial * math.cos(angle) + axis * (direction * height * math.sin(angle))
                    for i in range(len(points)):
                        n = (i + 1) % len(points)
                        generated.extend((((old[i], uvs[i]), (old[n], uvs[n]), (new[n], uvs[n])),
                                          ((old[i], uvs[i]), (new[n], uvs[n]), (new[i], uvs[i]))))
                    old = new
                tip = pivot + axis * direction * height
                for i in range(len(points)):
                    n = (i + 1) % len(points)
                    generated.append(((old[i], uvs[i]), (old[n], uvs[n]), (tip, (uvs[i] + uvs[n]) / 2)))
                matrix = np.linalg.inv(worlds[names[owner]]) @ conversion
                for index, triangle in enumerate(generated):
                    raw = np.asarray([(matrix @ np.asarray((*p, 1)))[:3] for p, uv in triangle])
                    q = np.rint(raw).astype(int)
                    corners = tuple(sorted((tuple(v), (round(float(uv[0]) * 64 * 32),
                                                       round((1 - float(uv[1])) * 32 * 32)))
                                           for v, (point, uv) in zip(q, triangle)))
                    n = len(points)
                    material_index = (index % (2 * n)) // 2 if index < 4 * n else index - 4 * n
                    row = dict(cut=cut_name, owner=names[owner], owner_name=owner, local_triangle=index,
                               source_material=ring['materials'][material_index], key=(names[owner], corners))
                    (removed if np.all(np.cross(q[1] - q[0], q[2] - q[0]) == 0) else rows).append(row)
    need(len(rows) == 1094 and len(removed) == 6, 'Authenticated 1100 closures minus six zero-area faces differ')
    return rows, removed
