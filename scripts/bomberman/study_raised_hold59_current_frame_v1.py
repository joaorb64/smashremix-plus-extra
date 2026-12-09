"""Fit one forward delta using source59 and the actual source58 capture frame.

The baseline full C9 orientation/lateral relation is retained. No angle, victim
pose, source, native result or ground-Y edit occurs. Root executes this cached
geometry study under the existing resource lease; any one prototype is host-only.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import traceback
import types

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_raised_hold59_frame_v1 as BASE

BASE_SHA = '0706198ed9a74a7ea8d12a14d0af155acc1e1c8e1faddad0a4dcfa2523041295'
PLAN = Path(__file__).with_name('raised_hold59_current_frame_plan_v1.json')
PLAN_SHA = 'a607249c1f83178f220f1277da154bfddeb4a6116b12413a55e353cd1151b97b'
SCHEMA = 'bomberman-source59-actual-current-frame-common-forward-fit-v1'
OWN, D, S = BASE.OWN, BASE.D, BASE.S


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def dump(node):
    return ast.dump(node, include_attributes=False)


def current_reference(item, old_source, raised, report, replay):
    """Actual source58 frame at held20, not a donor/centred-frame construction."""
    case = item['case']
    snap = item['snapshot']
    raw = bytes.fromhex(snap['matrix_after_actual_C9A38_RAW'])
    frame = D.affine(raw)
    actor = item['states']['target']
    rotation = actor['dobjs'][str(actor['TopN'])]['rotate']
    native = [r for r in replay['baseline_rows'] if r['case'] == case and r['tick'] == BASE.ACTUAL_TICK]
    joins = [r for r in replay['paired_output_joins'] if r['case'] == case and r['tick'] == BASE.ACTUAL_TICK]
    OWN.need(len(native) == len(joins) == 1 and joins[0]['exact_match'] is True
             and joins[0]['native_EDA0C_rotation_RAW'] == rotation
             and native[0]['native']['rotation_RAW'] == rotation
             and native[0]['native']['original_native_math_executed'] is True
             and native[0]['native']['traps_used'] is False,
             'Actual held20 native matrix-to-Euler output must match the frozen postGC carrier')
    OWN.need(np.array_equal(np.array(old_source['world'])[24], np.array(raised['world'])[24]),
             'Source59 must preserve the complete current hidden24 model-space track')
    chain = snap['actual_owner_joint_ancestor_chain']
    heavy, parent = chain[:2]
    h = bytes.fromhex(heavy['DObj_header_RAW'])
    owner = item['states']['owner']
    OWN.need(owner['joint_slots32'][28] == heavy['DObj']
             and int.from_bytes(h[0x14:0x18], 'big') == parent['DObj'],
             'Actual Main capture joint28 and observed parent relationship differ')
    root = item['worlds']['owner'][owner['TopN']]
    root_scale = D.vec(bytes.fromhex(owner['dobjs'][str(owner['TopN'])]['scale']))
    OWN.need(root_scale[0] == root_scale[1] == root_scale[2] > 0.,
             'Measured existing uniform owner TopN scale required')
    unit = root[:3, :3] / root_scale[0]
    OWN.need(np.max(abs(unit.T @ unit - np.eye(3))) < 2e-12,
             'Observed owner basis must be unit orthogonal after its measured scale')
    relative = unit.T @ (frame[:3, 3] - root[:3, 3])
    source_heavy = item['prefix'] @ np.array(old_source['world'])[24]
    baseline = S.alignment_from_actual_matrix(raw, bytes.fromhex(snap['victim_neighbor_RAW']),
                                             bytes.fromhex(snap['victim_TopN_RAW']))
    replay_root = np.array(baseline['transformed_point'])
    actual_root = item['old_root'][:3, 3]
    OWN.need(np.array_equal(replay_root[[0, 2]], actual_root[[0, 2]]),
             'Zero forward delta must reproduce actual held20 X/Z exactly')
    reference = dict(actual_C9_RAW=raw.hex(), actual_frame=frame.tolist(),
        native_target_rotation_RAW=rotation, current_heavy28=heavy['DObj'],
        current_parent=parent['DObj'], current_heavy_local_TRS_RAW=[h[a:a+12].hex() for a in (0x1C, 0x30, 0x40)],
        source_hidden24_world_exactly_preserved=True, source_heavy_model_world=np.array(old_source['world'])[24].tolist(),
        source_heavy_associated_world=source_heavy.tolist(),
        source_to_actual_C9_translation_delta=(frame[:3, 3]-source_heavy[:3, 3]).tolist(),
        source_to_actual_C9_translation_norm=float(np.linalg.norm(frame[:3, 3]-source_heavy[:3, 3])),
        actual_frame_relative_owner_unit_coordinates=relative.tolist(),
        actual_frame_linear_in_owner_unit_coordinates=(unit.T @ frame[:3, :3]).tolist(),
        measured_owner_TopN_scale=root_scale.tolist(),
        actual_ground_Y_preserved=float(actual_root[1]), zero_delta_exact_XZ=True,
        zero_delta_native_position_replay=baseline,
        variable='one common world-unit translation along the measured owner forward axis; all-real domain',
        orientation_lateral_and_Y_from_actual_C9_not_palm_midpoint=True,
        native_Euler_authority='Already executed matching baseline replay and exact recorded postGC join; translation changes no linear words')
    references = report.setdefault('actual_current_frame_references', {})
    if references:
        first = next(iter(references.values()))
        OWN.need(first['current_heavy_local_TRS_RAW'] == reference['current_heavy_local_TRS_RAW']
                 and first['actual_C9_RAW'][:0x60] == raw[:0x30].hex(),
                 'The same authored hidden frame local track and actual full linear basis are required across victims')
    references[case] = reference
    item.update(native_template=raw, native_rotation=rotation, point0=frame[:3, 3].copy(),
                current_frame_reference=reference)


def target_at(item, offset, _rotation_unused, _template_unused):
    raw = BASE.M.raw_frame(item['native_template'], item['point0'] + offset * item['forward'])
    OWN.need(raw[:0x30] == item['native_template'][:0x30], 'Forward fit changed the actual C9 linear frame')
    snap, target = item['snapshot'], item['states']['target']
    output = S.alignment_from_actual_matrix(raw, bytes.fromhex(snap['victim_neighbor_RAW']),
                                          bytes.fromhex(snap['victim_TopN_RAW']))
    position = np.array(output['transformed_point'])
    position[1] = item['old_root'][1, 3]
    node = target['dobjs'][str(target['TopN'])]
    root = D.local(position, D.vec(bytes.fromhex(item['native_rotation'])), D.vec(bytes.fromhex(node['scale'])))
    pose, transport = BASE.M.TRANSPORT.transport_pose(item['poses']['target'], item['old_root'], root)
    geometry, triangles, features = S.solid(item['models']['target'][0], pose,
                                           item['details']['target']['selected_model_parts'])
    return raw, position, pose, geometry, triangles, features, transport


def adapted_tree(raw):
    tree = ast.parse(raw)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    start = next(i for i,n in enumerate(main.body) if isinstance(n, ast.Assign) and
                 any(isinstance(t, ast.Name) and t.id == 'stock' for t in n.targets))
    # Exact nine-statement stock-template authority block; no reference CPU or
    # transport replay is repeated. The completed control is a pinned receipt.
    stop = next(i for i,n in enumerate(main.body[start:], start) if isinstance(n, ast.Expr) and
                isinstance(n.value, ast.Call) and any(isinstance(a, ast.Constant) and
                a.value == 'Actual native stock upright output differs' for a in n.value.args))
    removed = main.body[start:stop+1]
    OWN.need(len(removed) == 9, 'Exact stock authority block shape differs')
    main.body[start:stop+1] = ast.parse('template=rotation=None').body
    seed = dump(ast.parse('[[0.,math.inf]]', mode='eval').body)
    counts = dict(stock_authority_block=1, all_real_seeds=0, reference=0,
                  target_function=0, schema=0, authority=0, prototype_rotation=0, case_reference=0, limit=0)
    class Current(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name == 'target_at':
                counts['target_function'] += 1
                return ast.parse('def target_at(item,offset,rotation,template):\n return _TARGET(item,offset,rotation,template)').body[0]
            return self.generic_visit(node)
        def visit_Assign(self, node):
            changed = self.generic_visit(node)
            if any(isinstance(t, ast.Name) and t.id == 'item' for t in node.targets):
                counts['reference'] += 1
                return [changed, *ast.parse('_REFERENCE(item,old,raised,report,_REPLAY)').body]
            return changed
        def visit_List(self, node):
            if dump(node) == seed:
                counts['all_real_seeds'] += 1
                return ast.copy_location(ast.parse('[[-math.inf,math.inf]]', mode='eval').body, node)
            return self.generic_visit(node)
        def visit_keyword(self, node):
            node = self.generic_visit(node)
            if node.arg == 'native_rotation_authority':
                counts['authority'] += 1
                node.value = ast.parse("dict(actual_current_C9_and_native_postGC_rotation=True,new_native_CPU_execution=False,exact_F32_XZ_equation=True,reference_details='actual_current_frame_references')", mode='eval').body
            elif node.arg == 'rotation_RAW':
                counts['prototype_rotation'] += 1
                node.value = ast.parse("item['native_rotation']", mode='eval').body
            elif node.arg == 'source59_palm_reference_midpoint':
                counts['case_reference'] += 1
                return [node, ast.keyword(arg='actual_current_capture_frame_reference', value=ast.parse("item['current_frame_reference']", mode='eval').body)]
            return node
        def visit_Constant(self, node):
            if node.value == 'bomberman-actual-source59-one-shared-held-frame-host-fit-v1':
                counts['schema'] += 1
                return ast.copy_location(ast.Constant(SCHEMA), node)
            if node.value == 'The stock-supported opposed unit basis implies native target rotation; groundY and all target non-TopN local poses/scales stay actual. This is a host prediction, not new CPU execution or manual yaw selection.':
                counts['limit'] += 1
                return ast.copy_location(ast.Constant('The actual current source58 heavy frame linear basis, lateral/Y relation and its already-proven native target Euler are preserved. Only a common forward delta is fitted; all target groundY/nonTopN poses/scales remain actual. No host-selected yaw, source edit or new native publication occurs.'), node)
            return node
    tree = ast.fix_missing_locations(Current().visit(tree))
    OWN.need(counts == dict(stock_authority_block=1,all_real_seeds=5,reference=1,target_function=1,
                           schema=1,authority=1,prototype_rotation=1,case_reference=1,limit=1),
             'Exact actual-frame/all-real adapter shape differs')
    return tree, counts


def main():
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument('--output', type=Path, required=True)
    a, _ = p.parse_known_args()
    raw = Path(BASE.__file__).read_bytes()
    OWN.need(sha(raw) == BASE_SHA, 'Frozen three-endpoint fit required')
    plan_raw = PLAN.read_bytes()
    OWN.need(sha(plan_raw) == PLAN_SHA, 'Exact current-frame plan required')
    plan = json.loads(plan_raw)
    watched = {ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes()) == h for f,h in watched.items()), 'Frozen actual pose/reference/math readset changed')
    prior = json.loads((ROOT/plan['completed_transport_receipt']).read_bytes())
    OWN.need(prior['passed'] is True and prior['stock_DK_transport_control']['passed'] is True,
             'Already-completed exact stock/current transport control required; it is not rerun')
    replay = json.loads((ROOT/plan['native_frame_rotation_receipt']).read_bytes())
    OWN.need(replay['passed'] is True and replay['final_protection']['all_exact'] is True
             and len(replay['baseline_rows']) == 46, 'Complete matching native Euler authority required')
    tree, counts = adapted_tree(raw)
    module = types.ModuleType('_bomberman_source59_current_frame_fit_v1')
    module.__dict__.update(BASE.__dict__)
    module.__name__ = '_bomberman_source59_current_frame_fit_v1'
    module.__file__ = BASE.__file__
    module._TARGET, module._REFERENCE, module._REPLAY = target_at, current_reference, replay
    sys.modules[module.__name__] = module
    preexisting, failure = a.output.exists(), None
    try:
        exec(compile(tree, str(BASE.__file__), 'exec'), module.__dict__)
        module.main()
    except BaseException:
        failure = traceback.format_exc()
        raise
    finally:
        sys.modules.pop(module.__name__, None)
        checks, errors = {}, {}
        for f,h in watched.items():
            try: checks[str(f)] = sha(f.read_bytes()) == h
            except BaseException: checks[str(f)] = False; errors[str(f)] = traceback.format_exc()
        path = a.output/'raised59-held-frame-study.json'
        if not preexisting and path.is_file():
            report = json.loads(path.read_bytes())
            if report.get('schema') == SCHEMA:
                report['current_frame_adapter'] = dict(base_SHA256=BASE_SHA, AST_changes=counts,
                    checks=checks, errors=errors, exception=failure,
                    completed_transport_receipt=plan['completed_transport_receipt'], transport_control_rerun=False,
                    reference_is_current_source58_C9_not_stock_donor_or_centred_palm=True,
                    source59_acting_unchanged=True, all_real_common_forward_delta=True)
                report['passed'] = report['passed'] and failure is None and all(checks.values()) and not errors
                report.setdefault('limits', []).append('The single interval-centre prototype, if feasible, is only a host endpoint test. Smooth Pull/hidden-frame trajectory, captured-A5 ordering, throws, map and actual encoded/native controls remain pending. A negative graphics-root offset is not excluded as a native invariant.')
                path.write_bytes(OWN.encode(report))
        if failure is None: OWN.need(all(checks.values()) and not errors, 'Current-frame study inputs changed')


if __name__ == '__main__':
    main()
