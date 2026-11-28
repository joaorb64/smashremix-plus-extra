"""Read-only selection of original or explicitly declared grounded visual takes."""
import hashlib
import json
from pathlib import Path

CHANGED = {'IDLE', 'PASS_GROUND', 'DUNK_GROUND', 'LANDING_SPECIAL'}
CODEC_SLOTS = {'PASS_GROUND', 'PASS_AIR', 'DUNK_GROUND', 'DUNK_AIR'}
AUTHORED_CODEC_SOURCE = 'd2a5df5f5b392289a87a533c503fc4dbc09f28c2a78150684c97359367fd1443'
AUTHORED_CODEC_RECEIPT = '5ab4b89d4baabd3782ffc14a649308eb8d72df84ede9aad348794d95c4638a1e'


def codec_receipt(proof, study):
    if 'codec_refinement' not in proof:
        return None
    path = Path(study)/'codec-author.json'; report = json.loads(path.read_bytes())
    layer = proof['codec_refinement']
    if proof['candidate_sha256'] != AUTHORED_CODEC_SOURCE or hashlib.sha256(path.read_bytes()).hexdigest() != AUTHORED_CODEC_RECEIPT:
        raise ValueError('Exact actual V9 authored-source/interpolation receipt required; geometry and visual acceptance remain separate')
    if not report['pass_all'] or not report['source_only'] or report['candidate_sha256'] != proof['candidate_sha256'] or report['all21_Actions'] != proof['all_source_Actions'] or len(report['all21_Actions']) != 21:
        raise ValueError('Actual passed same-source twenty-one-Action interpolation receipt required')
    if report['all17_original_Actions'] != layer['preserved17_reference_Actions'] or len(report['all17_original_Actions']) != 17 or any(report['all21_Actions'].get(n) != h for n,h in report['all17_original_Actions'].items()):
        raise ValueError('Interpolation layer must retain all seventeen V7 references exactly')
    if report['new4_actions'] != layer['new4_active_Actions'] or set(report['new4_actions']) != CODEC_SLOTS or report['new_active_bindings'] != proof['active_bindings'] or report['maximum_integer_matrix_error'] > 2e-5:
        raise ValueError('Only actual declared four source interpolation takes with exact integer poses are supported')
    if not layer['all12_V7_native_BINs_exact'] or not layer['original_integer_matrices_exact'] or not layer['V7_upper_world_zero_claim_applies_only_to_V7'] or not layer['shin_L_refined_only_DUNK_GROUND_fractional7_to8']:
        raise ValueError('Native-byte identity and explicit fractional source deviation scope required')
    if hashlib.sha256((Path(study)/'grounding-author.json').read_bytes()).hexdigest() != report['preserved_grounding_author_sha256']:
        raise ValueError('Original V7 grounding receipt must remain byte exact')
    return report


def select(proof, study, package):
    original = json.loads((Path(package)/'animation_sources.json').read_bytes())['bindings']
    bindings = proof.get('active_bindings', original)
    expected = {slot: hashlib.sha256((Path(package)/'animations'/(slot+'.bin')).read_bytes()).hexdigest() for slot in original}
    all_actions = proof.get('all_source_Actions', proof['all13_Actions'])
    codec = codec_receipt(proof, study)
    report = None
    if 'active_bindings' in proof:
        report_path = Path(study)/'grounding-author.json'; report = json.loads(report_path.read_bytes())
        grounded_source = codec['prior_source_sha256'] if codec else proof['candidate_sha256']
        if not report['pass_all'] or report['candidate_sha256'] != grounded_source or not report['original13_Actions_and_assets_exact'] or report['new_source_Action_count'] != 17:
            raise ValueError('Actual completed same-source seventeen-Action grounding author required')
        if set(bindings) != set(original) or set(report['active_takes']) != CHANGED or set(report['exported4']) != CHANGED:
            raise ValueError('Exactly four declared grounded takes and eight retained bindings required')
        if len(all_actions) != (21 if codec else 17) or len(proof['all13_Actions']) != 13 or any(all_actions.get(n) != h for n, h in proof['all13_Actions'].items()) or report['original13_Actions'] != proof['all13_Actions']:
            raise ValueError('All thirteen original editable references must remain exact')
        desired = {slot:dict(binding) for slot,binding in original.items()}
        for slot in CHANGED:
            if report['active_takes'][slot] != report['exported4'][slot]['action']:
                raise ValueError('Active grounded source binding/loop differs from its actual author')
            desired[slot]['action'] = report['active_takes'][slot]
            new_hash = report['exported4'][slot]['sha256']
            if new_hash == expected[slot]:
                raise ValueError('Declared changed grounded clip did not change: '+slot)
            expected[slot] = new_hash
        if codec:
            if codec['all12_V7_native_BIN_sha256'] != expected or codec['original_assets_sha256'] != report['original_assets_sha256']:
                raise ValueError('Interpolation layer changed V7 geometry or one of its twelve native clips')
            if set(codec['all17_original_Actions']) != set(proof['all13_Actions']) | set(report['active_takes'].values()):
                raise ValueError('Original V7 thirteen-plus-four Action reference set changed')
            for slot,name in codec['new4_actions'].items():
                desired[slot]['action'] = name
        if bindings != desired:
            raise ValueError('Actual source bindings exceed declared grounding/interpolation layer')
    elif len(all_actions) != 13:
        raise ValueError('Original visual study must retain exactly thirteen Actions')
    return bindings, all_actions, expected, report


def check_source(proof, study, package):
    import bpy
    from scripts.rodman.author_kit import assets, action_record, digest
    bindings, actions, clips, report = select(proof, study, package)
    actual = {a.name: digest(action_record(a)) for a in bpy.data.actions}
    if actual != actions:
        raise ValueError('Actual editable visual Actions differ from their saved original/grounded contract')
    if report is not None and digest(assets(bpy.data.objects['HumanoidRig'])) != report['original_assets_sha256']:
        raise ValueError('Grounded source changed V6 geometry/UVs/weights/materials/images/rest rig')
    return bindings, clips, report


def metadata(proof, study):
    codec = codec_receipt(proof, study)
    if codec is None:
        return dict(source_interpolation_layer=False)
    return dict(source_interpolation_layer=True,
        codec_author_sha256=hashlib.sha256((Path(study)/'codec-author.json').read_bytes()).hexdigest(),
        all12_V7_native_BINs_exact=True, original17_reference_Actions_exact=True,
        fractional_source_world_paths_changed=True,
        V7_upper_world_zero_claim_applies_to_current_source=False,
        declared_fractional_source_changed_slots=sorted(CODEC_SLOTS))
