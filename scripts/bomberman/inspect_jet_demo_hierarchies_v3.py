"""Inspect acquired Jet-demo geometry independently, without fighter adoption.

Uses the existing Hero F3DEX primitive reader, with a component-relative segment2
and a general bounded node span. Neutral geometry is untextured diagnostic data;
source texture decoding, actual demo placement and adaptation remain separate.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / 'artifacts/bomberman/hero-motion-research'
sys.path.insert(0, str(RESEARCH))
from geometry_notes import geometry
from extract_motion_arrays import sections, motion, replay


def local(values, program):
    if len(program) != 6 or set(program[:3]) != {17, 19, 21} or set(program[3:]) != {51, 52, 53}:
        raise ValueError('Unproved source transform program: ' + str(program))
    x, y, z = [math.radians(v) for v in values[3:6]]
    def axis(a, t):
        c, s = math.cos(t), math.sin(t)
        m = np.eye(4)
        if a == 0:
            m[1:3, 1:3] = [[c, -s], [s, c]]
        elif a == 1:
            m[[0, 0, 2, 2], [0, 2, 0, 2]] = [c, s, -s, c]
        else:
            m[:2, :2] = [[c, -s], [s, c]]
        return m
    t = np.eye(4)
    t[:3, 3] = values[:3]
    scale = np.diag([*values[6:9], 1.])
    rotation = np.eye(4)
    for opcode in program[3:]:
        index = opcode - 51
        rotation = rotation @ axis(index, (x, y, z)[index])
    operations = {17: t, 19: rotation, 21: scale}
    result = np.eye(4)
    for opcode in program[:3]:
        result = result @ operations[opcode]
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh ignored geometry inspection required')
    acquisition = json.loads((a.source / 'acquisition.json').read_bytes())
    data = (a.source / 'decoded-source-bank.bin').read_bytes()
    if hashlib.sha256(data).hexdigest() != acquisition['decoded_sha256']:
        raise ValueError('Exact acquired source required')
    a.output.mkdir(parents=True)
    results = []
    for c in acquisition['components']:
        if not c['registered_by_primary_scene_predicate']:
            continue
        base = c['offset']
        component = data[base:]
        entries = sections(component, 0)
        selected = entries[c['type']]
        if selected['kind'] != 1:
            raise ValueError('Selected component is not a hierarchy section')
        start = selected['offset']
        end = min(e['offset'] for e in entries if e['offset'] > start)
        if (end - start) % 48:
            raise ValueError('Non-integral source node span; no inferred padding')
        program_entry = next(e for e in entries if e['kind'] == 7)
        if program_entry['count'] != 4:
            raise ValueError('Unproved source transform-program format')
        program = list(struct.unpack_from('>6I', component, program_entry['offset']))
        nodes = []
        for i in range((end - start) // 48):
            raw = component[start + i * 48:start + (i + 1) * 48]
            ref, *values, sibling, child = struct.unpack('>I9f2I', raw)
            nodes.append(dict(index=i, section_ref=None if ref == 0xFFFFFFFF else ref,
                rest=values, sibling_delta=sibling, child_delta=child, raw_hex=raw.hex(), parent=None, children=[]))
        seen = set()
        worlds = {}
        def walk(index, parent=None):
            if not 0 <= index < len(nodes) or index in seen:
                raise ValueError('Source hierarchy cycle/out-of-bounds')
            seen.add(index)
            node = nodes[index]
            node['parent'] = parent
            m = local(node['rest'], program)
            worlds[index] = m if parent is None else worlds[parent] @ m
            child = index + node['child_delta'] if node['child_delta'] else None
            while child is not None:
                node['children'].append(child)
                walk(child, index)
                delta = nodes[child]['sibling_delta']
                child = child + delta if delta else None
        walk(0)
        if len(seen) != len(nodes):
            raise ValueError('Unvisited source nodes')
        anim = motion(component, 0, nodes)
        frames = replay(anim, nodes)
        np.save(a.output / ('component%d-source-TRS.npy' % c['index']), frames, allow_pickle=False)
        source_ticks = sorted(set([0, len(frames) // 4, len(frames) // 2, 3 * len(frames) // 4, len(frames) - 1]))
        # Retain true hidden startup; choose a later labelled source tick only
        # for independent geometry inspection, never normalize a zero scale.
        visible = []
        frame_worlds = []
        for tick, values in enumerate(frames):
            matrices = []
            for node, value in zip(nodes, values):
                matrix = local(value, program)
                matrices.append(matrix if node['parent'] is None else matrices[node['parent']] @ matrix)
            frame_worlds.append(matrices)
            if any(n['section_ref'] is not None and np.linalg.matrix_rank(m[:3, :3], tol=1e-8) >= 2 for n, m in zip(nodes, matrices)):
                visible.append(tick)
        if not visible:
            raise ValueError('Actual stream never reveals component; inspect external demo updates')
        selected_tick = visible[len(visible) // 2]
        worlds = dict(enumerate(frame_worlds[selected_tick]))
        meshes = []
        for node in nodes:
            ref = node['section_ref']
            if ref is None:
                continue
            entry = entries[ref]
            if entry['kind'] not in (0, 5, 6):
                raise ValueError('Unsupported source geometry section kind')
            triangles = geometry(component, entry['offset'])
            points = np.array([[*v[:3], 1] for tri in triangles for v in tri], dtype=float)
            points = (worlds[node['index']] @ points.T).T[:, :3]
            name = f'component{c["index"]}-node{node["index"]}'
            lines = ['# Original source geometry, untextured; no fighter fit or adoption']
            lines += ['v %.9g %.9g %.9g' % tuple(v) for v in points]
            lines += [f'f {i + 1} {i + 2} {i + 3}' for i in range(0, len(points), 3)]
            (a.output / (name + '.obj')).write_text('\n'.join(lines) + '\n', encoding='utf-8')
            meshes.append(dict(node=node['index'], section=ref, kind=entry['kind'],
                triangles=len(triangles), bounds=[points.min(0).tolist(), points.max(0).tolist()],
                source_vertex_records=triangles, obj=name + '.obj'))
        results.append(dict(component=c['index'], source_base=base, selected_section=c['type'],
            transform_program=program, sections=entries, nodes=nodes, meshes=meshes,
            source_animation_ticks=len(frames), source_animation_header_id=anim['header_animation_id'],
            first_visible_source_tick=visible[0], last_visible_source_tick=visible[-1],
            geometry_inspection_source_tick=selected_tick, scale_defaults_never_replaced=True,
            billboard_orientation_not_reconstructed=True))
    report = dict(schema='bomberman-Jet-demo-animated-geometry-inspection-v3', passed=True,
        decoded_bank_sha256=acquisition['decoded_sha256'], components=results,
        textures_or_original_demo_composition_or_gameplay_form_or_fighter_fit_accepted=False)
    (a.output / 'geometry.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps([dict(component=c['component'], nodes=len(c['nodes']), meshes=len(c['meshes']),
        triangles=sum(m['triangles'] for m in c['meshes'])) for c in results]), flush=True)


if __name__ == '__main__':
    main()
