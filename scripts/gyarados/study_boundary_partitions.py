"""Read-only combined source-weight boundary study under unchanged32/MIN9.

Only an offline owner-array proposal changes. Every supplied source position,
face, UV, normal, pixel, original40-weight skin and62-bone reference stays exact.
The actual native writer and posed source-vs-rigid distortion remain gates.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gyarados.plan_native_contract import arrays, NS, sha


def main():
    p = argparse.ArgumentParser(); p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve earlier boundary studies')
    plan = json.loads(a.plan.read_bytes()); names = {r['name']: r['index'] for r in plan['proposed_joints']}
    labels = {i: n for n, i in names.items()}; source = ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
    if sha(source) != plan['source_DAE_sha256']:
        raise ValueError('Exact supplied ordinary male source required')
    root = ET.parse(source).getroot(); mesh = root.find('c:library_geometries/c:geometry/c:mesh', NS)
    skin = root.find('c:library_controllers/c:controller/c:skin', NS); sa = arrays(skin)
    source_names = sa[skin.find('c:joints/c:input[@semantic="JOINT"]', NS).get('source').lstrip('#')]
    scene_names = {n.get('sid'): n.get('name') for n in root.findall('c:library_visual_scenes/c:visual_scene//c:node', NS) if n.get('sid')}
    mapping = [names[plan['proposed_secondary_bone_folds'].get(scene_names[n], scene_names[n])] for n in source_names]
    vw = skin.find('c:vertex_weights', NS); vin = {r.get('semantic'): r for r in vw.findall('c:input', NS)}
    counts = [int(n) for n in vw.find('c:vcount', NS).text.split()]
    stride = 1+max(int(r.get('offset')) for r in vin.values())
    rows = np.asarray([int(n) for n in vw.find('c:v', NS).text.split()]).reshape((-1, stride))
    weights = sa[vin['WEIGHT'].get('source').lstrip('#')]; jo, wo = [int(vin[k].get('offset')) for k in ('JOINT', 'WEIGHT')]
    source_weights = np.zeros((len(counts), 33)); cursor = 0
    for vertex, count in enumerate(counts):
        for row in rows[cursor:cursor+count]:
            source_weights[vertex, mapping[row[jo]]] += weights[row[wo]]
        cursor += count
    owners = source_weights.argmax(axis=1); original = owners.copy(); wedge_ids = {}; corners = []; vertices = []
    for primitive in mesh.findall('c:triangles', NS):
        ins = {r.get('semantic'): int(r.get('offset')) for r in primitive.findall('c:input', NS)}
        stride = 1+max(ins.values()); data = np.asarray([int(n) for n in primitive.find('c:p', NS).text.split()]).reshape((-1, stride))
        for row in data:
            key = (int(row[ins['VERTEX']]), int(row[ins['NORMAL']]), int(row[ins['TEXCOORD']]), primitive.get('material'))
            corners.append(wedge_ids.setdefault(key, len(wedge_ids))); vertices.append(key[0])
    corners = np.asarray(corners); vertices = np.asarray(vertices); triangles = vertices.reshape((-1, 3)); width = len(wedge_ids)
    if source_weights.shape != (2940, 33) or len(triangles) != 5598:
        raise ValueError('All2940 source weights and5598 source faces required')

    def pressure(assignment):
        later = np.repeat(assignment[triangles].max(axis=1), 3); earlier = assignment[vertices]
        different = earlier != later
        encoded = (earlier[different]*33+later[different])*width+corners[different]
        pairs = np.bincount(np.unique(encoded)//width, minlength=33*33).reshape((33, 33))
        reservation = {}; peak = 0; failures = []
        for joint in range(33):
            reservation.pop(joint, None)
            for future in np.flatnonzero(pairs[joint]):
                need = int(pairs[joint, future]); low = min(reservation.values(), default=32)-need
                peak = max(peak, 32-low)
                if low < 9:
                    failures.append(dict(joint=labels[joint], future=labels[int(future)], wedges=need, simultaneous=32-low))
                reservation[int(future)] = min(reservation.get(int(future), 32), low)
        return pairs, peak, failures

    base_pairs, base_peak, base_failures = pressure(original)
    candidate_pairs = [tuple(map(int, pair)) for pair in np.argwhere(base_pairs)]
    thresholds = (.001, .05, .1, .2, .33, .5, .67, .8, .9, .95, .99, .999)
    def objective(assignment, measured):
        pairs, peak, failures = measured
        regret = float((source_weights[np.arange(2940), original]-source_weights[np.arange(2940), assignment]).sum())
        return (len(failures), peak, regret)
    current = pressure(owners); decisions = []; inspections = 0
    for pass_index in range(2):
        changed_pass = False
        # Worst actual seams first, then central branch; each whole pair gets
        # one coherent source-weight level set, rather than per-face pruning.
        for left, right in sorted(candidate_pairs, key=lambda pair: -int(current[0][pair])):
            eligible = ((source_weights[:, left] > 0) & (source_weights[:, right] > 0) & np.isin(owners, (left, right)))
            if not eligible.any():
                continue
            ratio = source_weights[eligible, right]/(source_weights[eligible, left]+source_weights[eligible, right])
            best = (objective(owners, current), None, owners, current)
            for threshold in thresholds:
                trial = owners.copy(); trial[eligible] = np.where(ratio >= threshold, right, left)
                measured = pressure(trial); inspections += 1; key = objective(trial, measured)
                if key < best[0]:
                    best = (key, threshold, trial, measured)
            if best[1] is not None:
                prior = owners; owners = best[2]; current = best[3]; changed_pass = True
                changed = np.flatnonzero(prior != owners)
                decisions.append(dict(pass_index=pass_index, pair=[labels[left], labels[right]], later_source_weight_threshold=best[1],
                    changed_source_vertex_count=len(changed), global_hypothetical_MIN9_failures=len(current[2]),
                    global_hypothetical_peak_retained=current[1], pair_complete_wedges=int(current[0][left, right]),
                    assigned_original_aggregated_weight_min=float(source_weights[changed, owners[changed]].min())))
        if not changed_pass:
            break
    changed = np.flatnonzero(original != owners)
    result = dict(schema='gyarados-combined-coherent-weight-boundary-study-v1', measurement_completed=True,
        acceptance_claimed=False, installed=False, source_DAE_sha256=sha(source), plan_sha256=sha(a.plan), helper_sha256=sha(__file__),
        original5598_faces_2940_positions_UVs_normals_materials_pixels_and40_weighted_skin_unchanged=True,
        unchanged_cache_slots=32, unchanged_MIN_FREE_SLOTS=9,
        original_hypothetical_peak_retained=base_peak, original_MIN9_failures=base_failures,
        combined_hypothetical_peak_retained=current[1], combined_MIN9_failures=current[2],
        coherent_source_weight_decisions=decisions, actual_threshold_evaluations=inspections,
        changed_source_vertex_owners=len(changed), proposed_rigid_owner_indices=owners.tolist(),
        minimum_original_aggregated_assigned_weight=float(source_weights[np.arange(2940), owners].min()),
        source_weight_regret_sum=objective(owners, current)[2],
        native_writer_executed=False, posed_source_vs_rigid_distortion_measured=False,
        notes=['Each accepted study step uses one whole anatomical source-weight level set, never silent wedge welding or triangle deletion',
            'Reservations after the first unchanged MIN9 violation are hypothetical; a real native pack remains mandatory',
            'Low original assigned weights expose potential unacceptable deformation; smaller cache counts do not establish a viable visual fit',
            'Original supplied62-bone/40-influence editable source stays untouched; this is only a separate33-owner proposal'])
    a.output.parent.mkdir(exist_ok=True, parents=True); a.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: result[k] for k in ('measurement_completed', 'actual_threshold_evaluations', 'changed_source_vertex_owners', 'combined_hypothetical_peak_retained', 'combined_MIN9_failures', 'minimum_original_aggregated_assigned_weight', 'posed_source_vs_rigid_distortion_measured')}))


if __name__ == '__main__':
    main()
