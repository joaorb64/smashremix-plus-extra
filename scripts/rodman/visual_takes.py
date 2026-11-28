"""Read-only selection of original or explicitly declared grounded visual takes."""
import hashlib
import json
from pathlib import Path

CHANGED = {'IDLE', 'PASS_GROUND', 'DUNK_GROUND', 'LANDING_SPECIAL'}


def select(proof, study, package):
    original = json.loads((Path(package)/'animation_sources.json').read_bytes())['bindings']
    bindings = proof.get('active_bindings', original)
    expected = {slot: hashlib.sha256((Path(package)/'animations'/(slot+'.bin')).read_bytes()).hexdigest() for slot in original}
    all_actions = proof.get('all_source_Actions', proof['all13_Actions'])
    report = None
    if 'active_bindings' in proof:
        report_path = Path(study)/'grounding-author.json'; report = json.loads(report_path.read_bytes())
        if not report['pass_all'] or report['candidate_sha256'] != proof['candidate_sha256'] or not report['original13_Actions_and_assets_exact'] or report['new_source_Action_count'] != 17:
            raise ValueError('Actual completed same-source seventeen-Action grounding author required')
        if set(bindings) != set(original) or set(report['active_takes']) != CHANGED or set(report['exported4']) != CHANGED:
            raise ValueError('Exactly four declared grounded takes and eight retained bindings required')
        if len(all_actions) != 17 or len(proof['all13_Actions']) != 13 or any(all_actions.get(n) != h for n, h in proof['all13_Actions'].items()) or report['original13_Actions'] != proof['all13_Actions']:
            raise ValueError('All thirteen original editable references must remain exact')
        for slot, binding in bindings.items():
            if slot not in CHANGED:
                if binding != original[slot]:
                    raise ValueError('Grounding changed one of eight retained bindings')
                continue
            if binding['loop'] != original[slot]['loop'] or binding['action'] != report['active_takes'][slot] or binding['action'] != report['exported4'][slot]['action']:
                raise ValueError('Active grounded source binding/loop differs from its actual author')
            new_hash = report['exported4'][slot]['sha256']
            if new_hash == expected[slot]:
                raise ValueError('Declared changed grounded clip did not change: '+slot)
            expected[slot] = new_hash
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
