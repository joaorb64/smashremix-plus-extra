"""Read-only source-derived33-body-joint/cache/texture plan for Gyarados.

The supplied40-deform-joint soft skin remains the untouched source reference.
Runtime mapping below is a reversible proposal, not an exported native fighter.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gyarados.inspect_supplied import NS, smd_inventory

FOLD = {'FeelerD': 'Tail3', 'FeelerE': 'Tail5', 'FeelerC': 'Spine5',
        'FeelerB': 'Neck', 'LEar': 'Head', 'REar': 'Head',
        'Tongue2': 'Tongue1', 'Teeth': 'UpperBeak'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def arrays(parent):
    result = {}
    for source in parent.findall('c:source', NS):
        accessor = source.find('c:technique_common/c:accessor', NS)
        array = source.find('c:float_array', NS)
        if array is not None:
            result[source.get('id')] = [float(v) for v in array.text.split()]
        else:
            array = source.find('c:Name_array', NS)
            result[source.get('id')] = array.text.split()
    return result


def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve earlier contract proposals')
    source_root = ROOT/'artifacts/giants/supplied-20261127/Gyarados'
    inventory = json.loads((source_root/'inventory.json').read_text()); base = source_root/'original/Pokemon XY/Gyarados'
    by_file = {r['path']: r for r in inventory['files']}
    for name in ('GyaradosM_OpenCollada.DAE', 'GyaradosM.FBX', 'GyaradosM.SMD'):
        if sha(base/name) != by_file['Pokemon XY/Gyarados/'+name]['sha256']:
            raise ValueError('Selected original source changed: '+name)
    root = ET.parse(base/'GyaradosM_OpenCollada.DAE').getroot()
    skin = root.find('c:library_controllers/c:controller/c:skin', NS)
    sa = arrays(skin)
    joint_ref = skin.find('c:joints/c:input[@semantic="JOINT"]', NS).get('source').lstrip('#')
    source_joints = sa[joint_ref]
    scene_names = {n.get('sid'): n.get('name') for n in root.findall('c:library_visual_scenes/c:visual_scene//c:node', NS) if n.get('sid')}
    deform_names = [scene_names[n] for n in source_joints]
    nodes = smd_inventory(base/'GyaradosM.SMD')['nodes']; parent_names = {n['name']: nodes[n['parent']]['name'] if n['parent'] >= 0 else None for n in nodes}
    selected = [n['name'] for n in nodes if n['name'] == 'Waist' or n['name'] in deform_names and n['name'] not in FOLD]
    if len(deform_names) != 40 or len(selected) != 33:
        raise ValueError('Actual original40 and proposed bounded33 source contract required')
    native = {name: i for i, name in enumerate(selected)}
    mapping = {name: native[FOLD.get(name, name)] for name in deform_names}
    native_rows = []
    for name in selected:
        parent = parent_names[name]
        while parent is not None and parent not in native:
            parent = parent_names[parent]
        native_rows.append(dict(index=native[name], engine_joint=native[name]+4, name=name,
                                parent=None if parent is None else native[parent]))
    vw = skin.find('c:vertex_weights', NS); inputs = {i.get('semantic'): i for i in vw.findall('c:input', NS)}
    width = 1+max(int(i.get('offset')) for i in inputs.values()); counts = [int(v) for v in vw.find('c:vcount', NS).text.split()]
    data = [int(v) for v in vw.find('c:v', NS).text.split()]
    weights = sa[inputs['WEIGHT'].get('source').lstrip('#')]; ji, wi = int(inputs['JOINT'].get('offset')), int(inputs['WEIGHT'].get('offset'))
    owner = []; maximum_weight_sum_error = 0.; dominant_weight = []; cursor = 0
    for count in counts:
        grouped = defaultdict(float)
        for _ in range(count):
            row = data[cursor:cursor+width]; cursor += width
            grouped[mapping[deform_names[row[ji]]]] += weights[row[wi]]
        maximum_weight_sum_error = max(maximum_weight_sum_error, abs(sum(grouped.values())-1))
        selected_owner, value = max(grouped.items(), key=lambda pair: (pair[1], -pair[0]))
        owner.append(selected_owner); dominant_weight.append(value)
    if len(owner) != 2940 or cursor != len(data) or maximum_weight_sum_error > .001:
        raise ValueError('Actual original2940 source skin rows must remain bounded/unit weighted')
    mesh = root.find('c:library_geometries/c:geometry/c:mesh', NS)
    shared = defaultdict(set); wedge = set(); owner_count = Counter(); triangle_count = 0; materials = Counter()
    for primitive in mesh.findall('c:triangles', NS):
        pin = {i.get('semantic'): int(i.get('offset')) for i in primitive.findall('c:input', NS)}
        stride = 1+max(pin.values()); pvalues = [int(v) for v in primitive.find('c:p', NS).text.split()]
        corners = [pvalues[i:i+stride] for i in range(0, len(pvalues), stride)]
        material = primitive.get('material')
        for i in range(0, len(corners), 3):
            tri = corners[i:i+3]; owners = {owner[c[pin['VERTEX']]] for c in tri}
            later = max(owners); owner_count[len(owners)] += 1; triangle_count += 1; materials[material] += 1
            for corner in tri:
                vertex = corner[pin['VERTEX']]; key = (owner[vertex], vertex, corner[pin['NORMAL']], corner[pin['TEXCOORD']], material)
                wedge.add(key)
                if owner[vertex] != later:
                    shared[owner[vertex], later].add(key)
    if triangle_count != 5598:
        raise ValueError('All5598 actual source triangles required')
    native_def = ROOT/'artifacts/zangief/research/native/ftdef.h'
    maximum = int(re.search(r'#define FTPARTS_JOINT_NUM_MAX (\d+)', native_def.read_text()).group(1))
    if maximum != 37 or max(r['engine_joint'] for r in native_rows) >= maximum:
        raise ValueError('Actual native37-slot contract was not established')
    report = dict(schema='gyarados-source-derived-native33-plan-v1', planned_only=True,
        source_archive_sha256=inventory['archive_sha256'], source_FBX_sha256=sha(base/'GyaradosM.FBX'),
        source_DAE_sha256=sha(base/'GyaradosM_OpenCollada.DAE'), source_scene_sha256=sha(source_root/'source-views-v1/source-inspection.blend'),
        source_unit=root.find('c:asset/c:unit', NS).attrib,
        native_maximum_total_joints=maximum, reserved_native_roots=4, proposed_body_joints=33,
        native_primary_ftdef_sha256=sha(native_def), native_primary_revision='572a747d8171137718fad472c5d7473dc7309ffd',
        original_weighted_joints=deform_names, original_skin_influence_histogram=dict(Counter(counts)),
        proposed_secondary_bone_folds=FOLD, proposed_joints=native_rows,
        original_weighted_source_unchanged=True, proposed_dominant_owner_histogram=dict(Counter(owner)),
        maximum_original_weight_sum_error=maximum_weight_sum_error,
        minimum_aggregated_dominant_weight=min(dominant_weight),
        proposed_triangle_owner_histogram=dict(owner_count), material_triangles=dict(materials),
        cross_cache_pair_vertices=[dict(earlier=a, later=b, wedges=len(keys)) for (a, b), keys in sorted(shared.items())],
        maximum_pair_shared_wedges=max(map(len, shared.values()), default=0),
        generic_import_cache_may_need_ownership_refinement=any(len(v) > 28 for v in shared.values()),
        generic_native_writer='scripts/ssb64_model/import_fighter.py --max-triangle-joints3',
        all5598_source_faces_and_UVs_preserved=True, unique_complete_source_wedges=len(wedge),
        geometry_lower_bound_bytes=len(wedge)*16+((triangle_count+1)//2)*8+33*44*2,
        full_source_four_RGBA16_atlas_bytes=663552,
        proposed_runtime_diffuse_sizes={'BodyA1':[64,32], 'BodyB1':[64,32], 'Eye1':[32,32], 'Iris1':[32,32]},
        proposed_four_RGBA16_texture_bytes_per_palette=12288,
        resource_limit_bytes=0x3fffc,
        scale_and_native_carrier_not_selected=True, source_attack_motions_supplied=False,
        requirements_before_baseline=['Recover clean editable FBX rig/skin preserving all40 source influences,5598faces,UVs and packed normal/shiny textures',
            'Create separate native33 fit; keep actual full source rig/weights hidden and unchanged',
            'Review rigid-owner transitions and cache pressure; do not claim source multiweight skin is native supported',
            'Select carrier ABI and giant fit from actual native constructor, joint attributes, complete motions/shield/hurt/item attachments',
            'Export actual model/motions/moves as matched set; measure resource budget/heap and inspect fitted source+packed views'],
        native_model_exported=False, installed=False, gameplay_acceptance=False)
    a.output.parent.mkdir(parents=True, exist_ok=True); a.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('proposed_body_joints','proposed_triangle_owner_histogram','maximum_pair_shared_wedges','generic_import_cache_may_need_ownership_refinement','geometry_lower_bound_bytes')}))


if __name__ == '__main__':
    main()
