"""Saved source53 versus actual capture25 packets at every one of565 quarters."""
import argparse
import ast
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import sys
import textwrap

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import blend_gamespace as BG
import model_files as MF
import jointanim as JA
from scripts.bomberman.prepare import PACKAGE, REFERENCE
from scripts.bomberman.grab_author_pair_v1 import load_folder
from scripts.bomberman.grab_data import TAKES, FLAGS, JOINS
from scripts.bomberman.grab_fractional_decoder_v1 import quarter_values
from scripts.bomberman import author_grabs_v8 as AUTHOR


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fractional_sampler():
    original = ast.parse(textwrap.dedent(inspect.getsource(BG._GameSpace.sample)))
    tree = ast.parse(ast.unparse(original))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == 'bpy.context.scene.frame_set':
            if ast.unparse(node) != 'bpy.context.scene.frame_set(fr)':
                raise ValueError('Original sampler frame_set changed')
            found.append(node)
            node.args = [ast.parse('math.floor(fr)', mode='eval').body]
            node.keywords = [ast.keyword(arg='subframe', value=ast.parse('fr - math.floor(fr)', mode='eval').body)]
    if len(found) != 1:
        raise ValueError('One frame_set replacement required')
    # No export-axis, hierarchy, scale or correction logic is replaced.
    test = ast.parse(ast.unparse(tree))
    for node in ast.walk(test):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == 'bpy.context.scene.frame_set':
            node.args = [ast.Name(id='fr', ctx=ast.Load())]
            node.keywords = []
    if ast.dump(test, include_attributes=False) != ast.dump(original, include_attributes=False):
        raise ValueError('Sampler differs outside fractional frame selection')
    env = dict(BG.__dict__, math=math)
    exec(compile(ast.fix_missing_locations(tree), '<private fractional GameSpace sampler>', 'exec'), env)
    return env['sample']


def source_worlds(fighter, local):
    result = []
    for joint in fighter.details['hi']['joints']:
        matrix = local[f'joint_{joint.index:02d}']
        result.append(matrix if joint.parent is None else result[joint.parent] @ matrix)
    return result


def packed_worlds(fighter, values, sample):
    result = []
    for joint in fighter.details['hi']['joints']:
        v = JA.rest_values(joint)
        for key, sequence in values.get(f'joint_{joint.index:02d}', {}).items():
            v[key] = sequence[sample]
        matrix = np.eye(4)
        matrix[:3, :3] = MF.rot_zyx(v['rx'], v['ry'], v['rz']) * [v['sx'], v['sy'], v['sz']]
        matrix[:3, 3] = [v['tx'], v['ty'], v['tz']]
        result.append(matrix if joint.parent is None else result[joint.parent] @ matrix)
    return result


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh output required')
    author = json.loads((args.study / 'authoring.json').read_bytes())
    source = args.package / 'bomberman.blend'
    if sha(source) != author['candidate_sha256'] or not author['pass_all']:
        raise ValueError('Exact saved source53 required')
    manifest = json.loads((args.package / 'source-manifest.json').read_bytes())
    for name, expected in manifest['files'].items():
        if sha(args.package / name) != expected:
            raise ValueError('Matched staged resource changed: ' + name)
    before = {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}
    if before != author['baseline_package_RAW']:
        raise ValueError('Canonical baseline changed')
    f = load_folder(PACKAGE)
    geo, _ = MF.decode_model(f, f.details['hi']['joints'], f.details['hi']['mobjs'],
                            [(j.index, j.dl) for j in f.details['hi']['joints'] if j.dl is not None])
    if len(geo.tris) != 286:
        raise ValueError('Exact solid geometry required')
    grouped = {}
    for tri in geo.tris:
        for owner, point, *_ in tri.corners:
            grouped.setdefault(owner, set()).add(tuple(float(x) for x in point))
    points = {owner: np.column_stack((list(group), np.ones(len(group)))).T for owner, group in grouped.items()}
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), load_ui=False)
    rig = bpy.data.objects['fighter']
    if len(bpy.data.actions) != 53:
        raise ValueError('Saved53 Action domain changed')
    for name, expected in {**author['all48_reference_Actions'], **author['new5_Actions']}.items():
        if AUTHOR.digest(AUTHOR.record(bpy.data.actions[name])) != expected:
            raise ValueError('Saved Action fingerprint changed: ' + name)
    gs = BG._GameSpace.make(str(REFERENCE))
    gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
    gs.sample(0)
    if AUTHOR.digest(AUTHOR.assets(rig)) != author['assets_sha256']:
        raise ValueError('Saved source assets differ at the same Idle0 context')
    sample = fractional_sampler()
    gloves = [o for o in bpy.data.collections['Costume 0'].objects
              if o.type == 'MESH' and o.get('bomberman_sprite')
              and any(g.name == 'joint_12' for g in o.vertex_groups)]
    if len(gloves) != 1:
        raise ValueError('Actual unique high-detail right glove required')
    glove = gloves[0]
    poses, rows, proofs, integer_parity, worst, anchor_worst = {}, [], {}, 0, 0., 0.
    restore = gs.keep()
    try:
        for slot, spec in TAKES.items():
            gs.use(bpy.data.actions[spec['action']])
            raw = (args.package / 'animations' / (slot + '.bin')).read_bytes()
            values, proofs[slot] = quarter_values(f, raw, FLAGS, spec['duration'])
            for tick in range(spec['duration'] + 1):
                exact = gs.sample(tick)
                fractional = sample(gs, float(tick))
                if any(not np.array_equal(exact[k], fractional[k]) for k in exact):
                    raise ValueError('Source fractional sampler integer parity failed')
                integer_parity += 1
            poses[slot] = []
            for quarter in range(spec['duration'] * 4 + 1):
                tick = quarter / 4
                local = sample(gs, tick)
                a, b = source_worlds(f, local), packed_worlds(f, values, quarter)
                error, floor = 0., float('inf')
                for owner, vertices in points.items():
                    error = max(error, float(np.max(np.abs(((a[owner] - b[owner]) @ vertices)[:3]))))
                    floor = min(floor, float(np.min((a[owner] @ vertices)[1])))
                anchor = float(np.max(np.abs(a[24][:3, 3] - b[24][:3, 3])))
                evaluated = glove.evaluated_get(bpy.context.evaluated_depsgraph_get())
                mesh = evaluated.to_mesh()
                try:
                    center = AUTHOR.AI @ (sum((evaluated.matrix_world @ v.co for v in mesh.vertices), Vector()) / len(mesh.vertices))
                finally:
                    evaluated.to_mesh_clear()
                if not all(np.isfinite(m).all() for m in (*a, *b)) or error > 2. or anchor > 2.:
                    raise ValueError(f'Actual source/packed quarter exceeds2: {slot}/{tick}/{error}/{anchor}')
                worst, anchor_worst = max(worst, error), max(anchor_worst, anchor)
                poses[slot].append(a)
                rows.append(dict(slot=slot, tick=tick, solid_max_error=error, heavy_origin_error=anchor,
                                 source_solid_min_y=floor, source_root=[float(x) for x in a[0][:3, 3]],
                                 source_heavy_origin=[float(x) for x in a[24][:3, 3]],
                                 evaluated_right_glove_center=list(center),
                                 heavy_to_glove_distance=float(np.linalg.norm(a[24][:3, 3] - np.array(center)))))
        gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
        idle = source_worlds(f, gs.sample(0))
        joins = []
        for left, right in JOINS:
            def at(key):
                slot, tick = key
                return idle if slot == 'IDLE' else poses[slot][tick * 4]
            error = max(float(np.max(np.abs(a - b))) for a, b in zip(at(left), at(right)))
            if error > 2e-5:
                raise ValueError('Saved source join exceeds2e-5')
            joins.append(dict(left=left, right=right, max_matrix_error=error))
        loop_error = max(float(np.max(np.abs(a - b))) for a, b in
                         zip(poses['GRAB_WAIT_REFERENCE_V1'][0], poses['GRAB_WAIT_REFERENCE_V1'][-1]))
        if loop_error > 1e-5:
            raise ValueError('Held source reference does not close')
    finally:
        restore()
    if len(rows) != 565 or integer_parity != 145 or sha(source) != author['candidate_sha256']:
        raise ValueError('Complete quarter/integer/source identity changed')
    if before != {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}:
        raise ValueError('Canonical package changed')
    report = dict(schema='bomberman-saved53-capture25-full565-quarter-v1', passed=True,
                  source_sha256=sha(source), source_actions=53, quarter_rows=len(rows),
                  exact_source_sampler_integer_poses=integer_parity, decoder_proofs=proofs,
                  solid_triangles=286, attached_source_sprite_triangles=6,
                  max_solid_error=worst, max_heavy_origin_error=anchor_worst,
                  source_joins=joins, held_reference_loop_error=loop_error,
                  native_GrabWait_descriptor_or_full_actor_or_GPU_accepted=False,
                  rows=rows)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('rows', 'decoder_proofs')}), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study', type=Path, required=True)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    run(p.parse_args(sys.argv[sys.argv.index('--') + 1:]))
