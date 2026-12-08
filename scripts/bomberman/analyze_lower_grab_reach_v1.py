"""Bounded saved-evidence lower/forward grab planning; no Blender or source writes."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman import render_preview as R
from scripts.bomberman.prepare import load_folder

COMPACT_SHA = 'b946464be70b14b4e1fde909fc8bfbfdb6fbd852c069e8b319a8a9a046d92b7a'
AUTHOR_SHA = '12b1bf6df98668e211da8ad5280f504f93f1774f628b9272d52a71ef58b8eb7d'
ASSET_SHA = '1af11add8d39c68608dc20883a553ed0b31facf23617026e5fce9caff3ead8aa'
SCENE_SHA = 'e00e592a0409f496e5bcca516283490ba9ef2580b78e61bbde30af067aa188de'
HEAD = ('hi_j08_piece001', 'hi_j08_piece002')
GLOVE = 'hi_j12_piece006'
HELPERS = ('scripts/bomberman/analyze_lower_grab_reach_v1.py',
           'scripts/bomberman/render_preview.py', 'scripts/bomberman/prepare.py',
           'scripts/bomberman/hurt_audio_contract_v1.py', 'scripts/bomberman/hurt_audio_contract_v2.py',
           'scripts/ssb64_model/model_files.py', 'scripts/ssb64_model/export_model.py',
           'scripts/ssb64_model/preview.py', 'scripts/ssb64_model/figatree.py',
           'scripts/ssb64_model/jointanim.py', 'scripts/ssb64_model/matanim.py',
           'scripts/ssb64_model/motions.py', 'SSB.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def path(value, missing=False):
    value = Path(value)
    return V2.chain(value if value.is_absolute() else Path.cwd() / value, missing=missing)


def clip(poly, axis, bound, sign):
    result = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        inside_p = sign * (p[axis] - bound) >= 0
        inside_q = sign * (q[axis] - bound) >= 0
        if inside_p:
            result.append(p)
        if inside_p != inside_q:
            result.append(p + (q - p) * ((bound - p[axis]) / (q[axis] - p[axis])))
    return result


def overlap(triangles, center, axes, half):
    low, high = center[list(axes)] - half, center[list(axes)] + half
    area, count = 0., 0
    for triangle in triangles:
        polygon = [v.copy() for v in triangle[:, axes]]
        for axis, bound, sign in ((0, low[0], 1), (0, high[0], -1),
                                  (1, low[1], 1), (1, high[1], -1)):
            if polygon:
                polygon = clip(polygon, axis, bound, sign)
        if len(polygon) >= 3:
            p = np.array(polygon)
            value = abs(np.dot(p[:, 0], np.roll(p[:, 1], 1))
                        - np.dot(p[:, 1], np.roll(p[:, 0], 1))) / 2
            area += float(value)
            count += int(value > 1e-8)  # Reporting roundoff only, not a visibility acceptance bound.
    return dict(projected_triangle_overlap_area_sum=area, intersecting_projected_triangles=count,
                expanded_billboard_half_extent=half.tolist(),
                no_occlusion_or_depth_acceptance=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package', 'compact', 'assets', 'study', 'samples', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    source, compact_path, assets_path, study, samples_path, out = (
        path(args.source_package), path(args.compact), path(args.assets), path(args.study),
        path(args.samples), path(args.output, True))
    need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own analysis output required')
    for protected in (source, study, compact_path.parent, assets_path.parent, samples_path.parent):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
             'Output overlaps preserved evidence')
    inputs = {'compact': compact_path, 'assets': assets_path,
              'author': path(study / 'source-lunge-study.json'), 'samples': samples_path}
    raw = {name: p.read_bytes() for name, p in inputs.items()}
    need(sha(raw['compact']) == COMPACT_SHA and sha(raw['author']) == AUTHOR_SHA, 'Exact saved evidence differs')
    compact, assets, author, samples = (json.loads(raw[n]) for n in ('compact', 'assets', 'author', 'samples'))
    need(sha(json.dumps(assets, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()) == ASSET_SHA,
         'Actual original full source asset records differ')
    need(compact['passed'] is True and author['passed'] is True and samples['passed'] is True
         and compact['source_scene_sha256'] == SCENE_SHA
         and samples['author_receipt_sha256'] == AUTHOR_SHA, 'Actual source/evidence linkage differs')
    before = V2.snapshot(source, 276)
    need({n: sha(b) for n, b in before.items()} == author['source276_RAW'], 'Private original source276 differs')
    helper_raw = Path(__file__).read_bytes()
    helpers = {name: sha(path(ROOT / name).read_bytes()) for name in HELPERS}
    idle = next(p for p in compact['poses'] if p['slot'] == 'IDLE' and p['source_tick'] == 0)
    old_peak = next(p for p in compact['poses'] if p['slot'] == 'GRAB_NATIVE_V1' and p['source_tick'] == 8)
    peak_row = next(p for p in samples['rows'] if p['slot'] == 'GRAB_LUNGE_STUDY_V1' and p['tick'] == 8)
    peak = np.array(peak_row['world'])
    idle_world = {int(k): np.array(v) for k, v in idle['body_world_without_common_prefix'].items()}
    old_world = {int(k): np.array(v) for k, v in old_peak['body_world_without_common_prefix'].items()}
    arm = np.array(compact['armature_world'])
    ai = np.linalg.inv(np.array(compact['conversion_A']))
    rest = {b['name']: np.array(b['matrix_local']) for b in compact['bones']}
    objects = {o['name']: o for o in assets['objects']}
    local, validation, triangles = {}, [], []
    for name, owner in ((*[(name, 8) for name in HEAD], (GLOVE, 12))):
        obj = objects[name]
        mesh = obj['mesh']
        need(all(len(v) == 1 and v[0][0] == f'joint_{owner:02d}' and v[0][1] == 1.
                 for v in mesh['weights']), 'This source reconstruction requires actual rigid source weights')
        need(len(mesh['modifiers']) == 1 and mesh['modifiers'][0][1:] == ['ARMATURE', 'fighter'],
             'Unsupported additional selected-mesh modifiers')
        vertices = np.c_[mesh['vertices'], np.ones(len(mesh['vertices']))].T
        bone = f'joint_{owner:02d}'
        game = (ai @ arm @ np.array(idle['bones'][bone]['pose_armature_matrix'])
                @ np.linalg.inv(rest[bone]) @ np.linalg.inv(arm) @ np.array(obj['matrix']) @ vertices)
        local[name] = np.linalg.inv(idle_world[owner]) @ game
        actual = (old_world[owner] @ local[name])[:3]
        expected = next(m for m in old_peak['meshes'] if m['name'] == name)['game_model_bounds']
        validation.append(dict(name=name,vertices=len(mesh['vertices']),triangles=len(mesh['faces']),
            source_F64_rigid_FK_vs_actual_prior_Blender_F32_bounds_error=float(max(
                np.max(np.abs(actual.min(1) - expected['min'])),
                np.max(np.abs(actual.max(1) - expected['max']))))))
        if owner == 8:
            points = (peak[owner] @ local[name])[:3].T
            for face in mesh['faces']:
                need(len(face['vertices']) == 3, 'Actual source triangle faces required')
                triangles.append(points[face['vertices']])
    helmet_points = np.concatenate(triangles)
    minimum, maximum = helmet_points.min(0), helmet_points.max(0)
    shoulder = peak[10][:3, 3]
    source_center = local[GLOVE][:3].mean(1)
    fighter = load_folder(source)
    sprite = next(v for v in R.AttachedSprites(source, fighter).parts if v[0] == 12)
    sprite_center = sprite[1]
    quad = np.concatenate([piece[0] for piece in sprite[2]])
    half = np.maximum(abs(quad.min(0)), abs(quad.max(0)))[:2] * float(peak_row['cumulative_x_scale'][12])
    physical = next(p for p in author['integer_rows'] if p['slot'] == 'GRAB_LUNGE_STUDY_V1' and p['tick'] == 8)
    chains = {tuple(row['chain']): row for row in physical['guard_details']['physical_fixed_chain_rows']}
    first = float(chains[10, 11]['after'])
    # These direct rest/basis matrices are already in corrected model coordinates.
    second = float(np.linalg.norm((np.array(chains[11, 12]['after_matrix']) @ np.r_[source_center, 1.])[:3]))
    reach = first + second
    margin = 2.  # Explicit reversible source-silhouette trial spacing, not a relaxed engine/geometry cap.
    candidates = []
    for name, height in (('A_full_below', minimum[1] - half[1] - margin),
                         ('B_half_below', minimum[1] - half[1] / 2),
                         ('C_center_at_lower_edge', minimum[1])):
        lateral = shoulder[0] - half[0] / 2
        distance = reach * .99  # Declared authoring reserve, not an IK limit change.
        forward2 = distance ** 2 - (lateral - shoulder[0]) ** 2 - (height - shoulder[1]) ** 2
        need(forward2 > 0, 'Explicit candidate is outside the actual fixed-chain reach sphere')
        target = np.array([lateral, height, shoulder[2] + math.sqrt(forward2)])
        candidates.append(dict(name=name,model_visual_glove_centroid_target=target.tolist(),
            shoulder_to_target=float(np.linalg.norm(target-shoulder)),fixed_chain_reach=reach,
            radial_reserve=reach-distance,source_visual_centroid_local=source_center.tolist(),
            native_sprite_centroid_local=sprite_center.tolist(),
            centroid_local_source_vs_native_max_difference=float(np.max(np.abs(source_center-sprite_center))),
            front=overlap(triangles,target,(0,1),half+margin),
            side=overlap(triangles,target,(2,1),half+margin),
            actual_new_IK_or_source_or_contact_or_native_or_GPU_pass=False))
    report = dict(schema='bomberman-lower-forward-source-grab-feasibility-v1',passed=True,
        source_or_Action_saved=False,render_or_export_or_native_executed=False,
        source_recipe_selected=False,inputs={n:dict(path=str(inputs[n]),sha256=sha(v)) for n,v in raw.items()},
        helper_sha256=sha(helper_raw),helpers=helpers,source_F64_reconstruction_validation=validation,
        source_helmet_triangles=len(triangles),heldV5_peak_helmet_bounds=[minimum.tolist(),maximum.tolist()],
        heldV5_peak_shoulder=shoulder.tolist(),actual_native_sprite_quad_bounds=[quad.min(0).tolist(),quad.max(0).tolist()],
        direct_fixed_lengths=dict(upper=first,elbow_to_actual_visual_centroid=second,total=reach),
        heldV5_body_and_leg_channels_reused_for_planning=True,
        whole_foot_feasibility='Prior V5 exact integer/quarter proof applies only to unchanged body/legs; a new source study must recheck every original guard.',
        candidates=candidates,limits=[
            'One-pose source/model-space geometry only; no universal native transform prefix.',
            'Expanded projected triangle overlap is a conservative silhouette check, not visible-pixel depth or mesh intersection proof.',
            'Source rigid reconstruction Float64 vs prior actual Blender Float32 bounds is reported without changing any source guard.',
            'Original catch local point3,2,1/cosmetic30 and source/profile/assets unchanged; future gameplay envelope remains separate.',
            'No original53/new55 acceptance union; heldV5 is a body/foot feasibility reference, not selected acting.'])
    need(V2.snapshot(source,276)==before and helper_raw==Path(__file__).read_bytes()
         and helpers=={name:sha(path(ROOT/name).read_bytes())for name in HELPERS}
         and all(p.read_bytes()==raw[n] for n,p in inputs.items()),'Planning input protection failed')
    out.mkdir(parents=True,exist_ok=False)
    with (out/'feasibility.json').open('x',encoding='utf-8') as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print(json.dumps(dict(passed=True,candidates=candidates),indent=2))


if __name__=='__main__':
    main()
