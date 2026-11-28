"""Inspect real cache-heavy seams and weight-derived boundary alternatives.

No source, skin, UV, face, material, engine or cache limit is changed. Reports
attribute-identical duplicates separately from actual seam vertices. Proposed
owner boundaries still require posed distortion and native-cache qualification.
"""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from scripts.gyarados.plan_native_contract import arrays, sha, NS


def chunks(values, width):
    return [tuple(values[i:i+width]) for i in range(0, len(values), width)]


def main():
    p = argparse.ArgumentParser(); p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve prior seam measurement')
    plan = json.loads(a.plan.read_text()); names = {r['name']: r['index'] for r in plan['proposed_joints']}
    by_index = {i: n for n, i in names.items()}
    source = ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
    if sha(source) != plan['source_DAE_sha256']:
        raise ValueError('Exact selected source required')
    root = ET.parse(source).getroot(); mesh = root.find('c:library_geometries/c:geometry/c:mesh', NS)
    skin = root.find('c:library_controllers/c:controller/c:skin', NS); sa, ma = arrays(skin), arrays(mesh)
    source_names = sa[skin.find('c:joints/c:input[@semantic="JOINT"]', NS).get('source').lstrip('#')]
    display_names = {n.get('sid'): n.get('name') for n in root.findall('c:library_visual_scenes/c:visual_scene//c:node', NS) if n.get('sid')}
    joint_map = [names[plan['proposed_secondary_bone_folds'].get(display_names[n], display_names[n])] for n in source_names]
    vw = skin.find('c:vertex_weights', NS); vin = {r.get('semantic'): r for r in vw.findall('c:input', NS)}
    counts = [int(n) for n in vw.find('c:vcount', NS).text.split()]
    width = max(int(r.get('offset')) for r in vin.values())+1; values = chunks([int(n) for n in vw.find('c:v', NS).text.split()], width)
    weights = sa[vin['WEIGHT'].get('source').lstrip('#')]; jo, wo = int(vin['JOINT'].get('offset')), int(vin['WEIGHT'].get('offset'))
    source_weights = []; owners = []; cursor = 0
    for count in counts:
        row = defaultdict(float)
        for v in values[cursor:cursor+count]: row[joint_map[v[jo]]] += weights[v[wo]]
        cursor += count; source_weights.append(dict(row)); owners.append(max(row, key=lambda j:(row[j], -j)))
    vertices = {v.get('id'): v for v in mesh.findall('c:vertices', NS)}; triangles = []; attribute = {}
    for primitive in mesh.findall('c:triangles', NS):
        ins = {r.get('semantic'): r for r in primitive.findall('c:input', NS)}; po = int(ins['VERTEX'].get('offset')); no = int(ins['NORMAL'].get('offset')); uo = int(ins['TEXCOORD'].get('offset'))
        position_source = vertices[ins['VERTEX'].get('source').lstrip('#')].find('c:input[@semantic="POSITION"]', NS).get('source').lstrip('#')
        positions = chunks(ma[position_source], 3); normals = chunks(ma[ins['NORMAL'].get('source').lstrip('#')], 3); uv = chunks(ma[ins['TEXCOORD'].get('source').lstrip('#')], 2)
        width = 1+max(int(r.get('offset')) for r in ins.values()); corners = chunks([int(n) for n in primitive.find('c:p', NS).text.split()], width)
        for i in range(0, len(corners), 3):
            keys = []
            for corner in corners[i:i+3]:
                key = (corner[po], corner[no], corner[uo], primitive.get('material'))
                attribute[key] = dict(position=positions[corner[po]], normal=normals[corner[no]], UV=uv[corner[uo]])
                keys.append(key)
            triangles.append(keys)

    def pressure(assignment):
        shared = defaultdict(set)
        for triangle in triangles:
            later = max(assignment[k[0]] for k in triangle)
            for key in triangle:
                earlier = assignment[key[0]]
                if earlier != later: shared[earlier, later].add(key)
        # Mirror the unchanged writer's retained-slot lifetime. MIN_FREE9
        # leaves23slots for simultaneous earlier-joint cache reservations.
        reservations = {}; failures = []; peak = 0
        for joint in range(33):
            reservations.pop(joint, None)
            for (earlier, later), keys in sorted(shared.items()):
                if earlier != joint: continue
                minimum = min((min(v) for v in reservations.values()), default=32)
                v0 = minimum-len(keys); peak = max(peak, 32-v0)
                if v0 < 9: failures.append(dict(at_joint=by_index[joint], future_joint=by_index[later], pair_wedges=len(keys), simultaneously_retained=32-v0, first_new_slot=v0))
                reservations[later] = set(reservations.get(later, set())) | set(range(v0, minimum))
        return shared, failures, peak

    original_shared, original_failures, original_peak = pressure(owners)
    seams = []
    for (earlier, later), keys in sorted(original_shared.items(), key=lambda row:len(row[1]), reverse=True)[:8]:
        data = [attribute[k] for k in keys]
        position_count = len({r['position'] for r in data}); full_identical = len({(r['position'], r['normal'], r['UV'], k[3]) for k, r in zip(keys, data)})
        seams.append(dict(earlier=by_index[earlier], later=by_index[later], complete_source_wedges=len(keys),
            distinct_source_vertex_ids=len({k[0] for k in keys}), distinct_exact_positions=position_count,
            distinct_position_normal_UV_material=full_identical,
            distinct_position_normal_UV_ignoring_material=len({(r['position'],r['normal'],r['UV']) for r in data}),
            material_histogram=dict(Counter(k[3] for k in keys)),
            source_position_bounds=dict(min=[min(r['position'][i] for r in data) for i in range(3)], max=[max(r['position'][i] for r in data) for i in range(3)])))
    trials = []
    for left, right in [('Tail8','Tail9'),('Head','UpperBeak'),('UpperBeak','LowerBeak'),('Neck','Head')]:
        earlier, later = names[left], names[right]
        for threshold in (.05,.1,.2,.25,.33,.4,.5,.6,.67,.75,.8,.9,.95):
            proposal = list(owners)
            for i, row in enumerate(source_weights):
                if owners[i] not in (earlier,later) or row.get(earlier,0) <= 0 or row.get(later,0) <= 0: continue
                proposal[i] = later if row[later]/(row[earlier]+row[later]) >= threshold else earlier
            shared, failures, peak = pressure(proposal); changed = [i for i,(old,new) in enumerate(zip(owners,proposal)) if old != new]
            trials.append(dict(pair=[left,right], later_weight_fraction_threshold=threshold,
                changed_source_vertices=len(changed), resulting_pair_wedges=len(shared.get((earlier,later),set())),
                global_peak_retained_slots=peak, unchanged_MIN9_failures=len(failures),
                minimum_assigned_original_aggregated_weight=min((source_weights[i].get(proposal[i],0) for i in changed), default=1),
                positions_faces_UVs_pixels_changed=False, posed_distortion_not_measured=True))
    result = dict(measurement_completed=True, acceptance_claimed=False, plan_sha256=sha(a.plan), source_sha256=sha(source), helper_sha256=sha(__file__),
        unchanged_vertex_cache_slots=32, unchanged_MIN_FREE_SLOTS=9, original_peak_retained_slots=original_peak,
        original_native_cache_failures=original_failures, top_anatomical_seams=seams, actual_source_weight_threshold_trials=trials,
        original40_weighted_skin_unchanged=True, native_rigid_fit_not_accepted=True,
        notes=['Raw duplicate analysis is attribute exact, not permission to weld different UVs/normals/materials',
            'Pair<=23 alone is insufficient: other pending branch reservations share the same32-slot cache',
            'Boundary alternatives preserve every5598 source face/position/UV/pixel and alter only an uninstalled rigid-owner proposal',
            'Need coherent-ring selection, actual generic writer pack, and representative posed soft-source versus rigid-fit distortion before acceptance'])
    a.output.parent.mkdir(parents=True, exist_ok=True); a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(measurement_completed=True, original_peak_retained_slots=original_peak, unchanged_MIN9_failures=len(original_failures), best_threshold_pair_counts={p:min(r['resulting_pair_wedges'] for r in trials if r['pair']==p) for p in []})))


if __name__ == '__main__': main()
