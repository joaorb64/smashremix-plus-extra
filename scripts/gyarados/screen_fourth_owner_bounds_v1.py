"""Necessary pair bounds for the existing 1088 fourth-owner choices only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gyarados import stadium1_fourth_owner_trajectory_v1 as P

READY = 'artifacts/giants/stadium-scout-20261129/fourth-owner-trajectory-preparation-v1/readiness.json'
READY_SHA = '2246eb85512418c885a0acd13b1e8a32ef09f10398c80545340da9e5334b398c'
ACTUAL = 'artifacts/giants/stadium1-gyarados-fourth-owner-trajectories-v1/fourth-owner-trajectories.json'
ACTUAL_SHA = '64bdb96f958e7d6fc14f59556bd91daab8c41535dad04edc155deeca963c0312'
ROUNDING_MARGIN_WORLD = 1e-6


def main():
    P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing shared heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    P.need(not args.output.exists() and args.output.resolve().is_relative_to(ROOT/'artifacts/giants'),
           'Fresh character-local evidence only')
    P.need(P.sha(ROOT/READY) == READY_SHA and P.sha(ROOT/ACTUAL) == ACTUAL_SHA,
           'Exact preparation and actual eight negative candidates')
    ready, actual = P.read(ROOT/READY), P.read(ROOT/ACTUAL)
    P.frozen(ready)
    P.need(actual['measurements_completed'] and len(actual['candidates']) == 8 and
           all(c['excluded_fixed_target_for_at_least_one_position'] for c in actual['candidates']),
           'Eight fixed-target negatives remain negatives')
    report = P.read(ROOT/ready['owner_report'])
    ranks, literal, unused_pairs = P.rank_candidates(report)
    with np.load(ROOT/ready['all7_archive'], allow_pickle=False) as archive:
        draw, truth, owners = [archive[k].copy() for k in ('DSM_draw', 'DSM_surface', 'owners')]
    P.need(draw.shape == (683, 50, 4, 4) and truth.shape == (683, 723, 3) and len(ranks) == 1088,
           'All original seven clips and original ranked family')
    targets = sorted(set(c['target'] for c in ranks))
    cached, records = {}, []
    started = time.perf_counter()
    for target in targets:
        matrices = draw[:, target]
        inverse, valid = P.invert(matrices)
        valid_rows = np.flatnonzero(valid)
        sigma = np.linalg.svd(matrices[valid, :3, :3], compute_uv=False)[:, -1]
        P.need(len(valid_rows) > 1 and np.isfinite(sigma).all() and (sigma > 0).all(),
               'Only genuine finite invertible target rows supply a bound')
        inverse_residual = float(np.abs(inverse[valid]@matrices[valid]-np.eye(4)).max())
        P.need(inverse_residual < 1e-8, 'Ill-conditioned inverses cannot supply an exclusion')
        relevant = [c for c in ranks if c['target'] == target]
        vertex_ids = sorted({int(v) for c in relevant for v in
                             np.flatnonzero(np.isin(owners, c['affected_original_owners']))})
        for vertex in vertex_ids:
            homogeneous = np.c_[truth[valid, vertex], np.ones(len(valid_rows))]
            trajectory = np.einsum('fij,fj->fi', inverse[valid], homogeneous)[:, :3]
            # Six extremal rows are only witness selectors. Each is compared to
            # every valid row. Any pair supplies a necessary lower bound;
            # selecting finitely many pairs cannot prove feasibility.
            anchors = np.unique(np.r_[trajectory.argmin(axis=0), trajectory.argmax(axis=0)])
            delta = trajectory[:, None, :]-trajectory[anchors][None, :, :]
            distance = np.linalg.norm(delta, axis=2)
            lower = distance*P.WORLD_RATIO/(1/sigma[:, None]+1/sigma[anchors][None, :])
            i, a = np.unravel_index(lower.argmax(), lower.shape)
            j = int(anchors[a])
            cached[target, vertex] = dict(
                original_position=vertex, original_owner=int(owners[vertex]), target_owner=target,
                necessary_pair_lower_bound_world=float(lower[i, a]),
                source_rows=[int(valid_rows[i]), int(valid_rows[j])],
                target_local_separation=float(distance[i, a]),
                minimum_singular_values=[float(sigma[i]), float(sigma[j])],
                finite_rows_used=len(valid_rows), singular_rows_omitted=int((~valid).sum()),
                maximum_inverse_residual=inverse_residual,
                selected_anchors=len(anchors))
        for candidate in relevant:
            ids = np.flatnonzero(np.isin(owners, candidate['affected_original_owners']))
            best = max((cached[target, int(v)] for v in ids),
                       key=lambda v: v['necessary_pair_lower_bound_world'])
            records.append(dict(source=candidate['source'], target=target,
                                affected_original_owners=candidate['affected_original_owners'],
                                witness=best,
                                excluded_under_world2=best['necessary_pair_lower_bound_world'] >
                                2+ROUNDING_MARGIN_WORLD))
    P.frozen(ready)
    records.sort(key=lambda v: (v['source'], v['target']))
    P.need(len(records) == 1088 and len({(c['source'], c['target']) for c in records}) == 1088,
           'Every existing ranked choice appears once')
    result = dict(schema='gyarados-fourth-owner-necessary-pair-screen-v1', completed=True,
                  actual_eight_candidate_sha256=ACTUAL_SHA, original_readiness_sha256=READY_SHA,
                  candidate_count=len(records), excluded_count=sum(c['excluded_under_world2'] for c in records),
                  candidates=records, source_rows=683, original_positions=723, world_ratio=P.WORLD_RATIO,
                  Size_separate_unchanged=P.SIZE, rounding_margin_world=ROUNDING_MARGIN_WORLD,
                  bound='norm(q_i-q_j)*world_ratio/(1/sigma_min(A_i)+1/sigma_min(A_j))',
                  only_existing_three_guide_merges_plus_one_fixed_target_family=True,
                  exact_literal_nine_collapses_preserved=True,
                  surviving_choices_are_not_feasibility_or_normal_acceptance=True,
                  arbitrary_33_joint_rig_impossibility_claim=False,
                  source_mesh_UV_normals_animation_scene_or_package_written=False,
                  native_codec_cache_render_capacity_or_GPU_accepted=False,
                  helper_sha256=P.sha(__file__), seconds=time.perf_counter()-started)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    P.write(args.output, result)
    print(json.dumps({k: v for k, v in result.items() if k != 'candidates'}))


if __name__ == '__main__':
    main()
