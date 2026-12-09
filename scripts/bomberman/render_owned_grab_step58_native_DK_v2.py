"""Actual native DK pairs, including the observed compiled captured-head part.

V1's negative/default-only guard remains immutable. This private adapter admits
only DK joint8 high variant1, resolved from Main213 and the observed direct DL.
It never changes a pose or substitutes the default geometry for an unknown DL.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_owned_grab_step58_native_DK_v1 as BASE

BASE_SHA = '76d3edde13511641691213710be3c75a2715566de51d22f901a542281f6f8d50'
SCHEMA = 'bomberman-owned58-actual-native-DK-pair-and-selected-part-surfaces-v2'
OLD_LIMIT = 'Only actual post-GC native TRS/default-DL poses are rendered; no source pose, target response or yaw is substituted.'
NEW_LIMIT = 'Only actual post-GC native TRS/observed compiled DL routes are rendered; no source pose, target response or yaw is substituted.'
PRIMARY = {
    'fttypes.h': '1747acfb43c474f8e40dc2e981ef197d4e07f2deb09b733c2e08bb88ac12a67b',
    'ftparam.c': '6ded4a31defcbffe3a3e8943b738ddff3f303013c1613ce8e66ba4ac5c1c9203',
    'ftdisplaymain.c': '2d3d0fd123d42e2cb5855143e6c352444a604b7c2cefdf5b57b405c84fc2c71b',
}


def sha(raw): return hashlib.sha256(raw).hexdigest()
def dump(value): return ast.dump(value, include_attributes=False)


def native_route(actor, fighter, joint, node, expected):
    """Return the exact current route; reject every unrecognized alternative."""
    parts = bytes.fromhex(node['Parts90'])
    BASE.OWN.need(node['Parts'] and len(parts) == 0x90 and parts[0xC] & 0xF == 0,
                  'Observed FTParts must select the primary direct-DL draw path')
    actual = node['directDL50']
    if actual == expected:
        return actual, None
    BASE.OWN.need(actor['kind'] == 2 and actor['model_file_id'] == 317
                  and joint.index == 8 and actor['status'] in (171, 172)
                  and expected == actor['model_base'] + 0x2930,
                  'Unknown alternate/direct DL route remains unsupported')
    variants = fighter.modelparts.get(8, [])
    candidates = [(i, pair[0]) for i, pair in enumerate(variants)
                  if pair[0]['dl'] is not None and actor['model_base'] + pair[0]['dl'] == actual]
    BASE.OWN.need(len(candidates) == 1, 'Observed alternate must resolve to one compiled HIGH record')
    variant, record = candidates[0]
    BASE.OWN.need(variant == 1 and record['field'] == 0xD0 and record['dl'] == 0x8A58
                  and record['flags'] == parts[0xC] == 0
                  and record['mobjsubs'] == 0x85C0 and record['scripts'] == 0x8F24
                  and node['MObj80'] != 0,
                  'Exact compiled DK captured-head record/material attachment required')
    return actual, dict(joint=8, game=12, variant=1, detail='hi', Main_field=0xD0,
        model_relative_DL=0x8A58, observed_directDL=actual, default_directDL=expected,
        compiled_record=record, observed_Parts_flags=parts[0xC], observed_MObj=node['MObj80'],
        native_selector_write_PC_not_observed=True)


def observed_graph():
    graph, info = BASE.VIEW.observed_graph()
    tree, _primary = BASE.VIEW.GRAPH.adapted_tree(BASE.VIEW.GRAPH.BASE.read_bytes(), BASE.VIEW.GRAPH.PRIMARY.read_bytes())
    substitutions = {
        "len(joints) == 25": "len(joints) == _owned_descriptor_counts[actor['model_file_id']]",
    }
    edits = []
    class Count(ast.NodeTransformer):
        def visit_Compare(self, node):
            for old, new in substitutions.items():
                if dump(node) == dump(ast.parse(old, mode='eval').body):
                    edits.append(node.lineno)
                    return ast.copy_location(ast.parse(new, mode='eval').body, node)
            return self.generic_visit(node)
    tree = ast.fix_missing_locations(Count().visit(tree))
    BASE.OWN.need(len(edits) == 1, 'Exact existing descriptor-count adaptation required')
    original = ast.parse(ast.unparse(tree))
    old = ast.parse("need(nodes[at]['directDL50'] == expected, 'Unsupported current alternate/direct DL route at game' + str(game))").body[0]
    new = ast.parse("expected = _native_direct_route(actor, fighter, joint, nodes[at], expected)").body[0]
    changed = []
    class Route(ast.NodeTransformer):
        def visit_Expr(self, node):
            if dump(node) == dump(old):
                changed.append(node.lineno)
                return ast.copy_location(ast.parse(ast.unparse(new)).body[0], node)
            return self.generic_visit(node)
    tree = ast.fix_missing_locations(Route().visit(tree))
    BASE.OWN.need(len(changed) == 1, 'One exact default-only route predicate required')
    class Undo(ast.NodeTransformer):
        def visit_Assign(self, node):
            return ast.copy_location(ast.parse(ast.unparse(old)).body[0], node) if dump(node) == dump(new) else self.generic_visit(node)
    BASE.OWN.need(dump(Undo().visit(ast.parse(ast.unparse(tree)))) == dump(original),
                  'All remaining primary/raw/ancestry/TRS/flags graph checks must stay exact')
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'graph_pose')
    graph.__dict__['_native_direct_route'] = lambda actor, fighter, joint, node, expected: native_route(actor, fighter, joint, node, expected)[0]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), str(BASE.VIEW.GRAPH.BASE), 'exec'), graph.__dict__)
    return graph, dict(info, selected_part_route_predicate=changed,
        all_other_graph_AST_exact=True, compiled_selected_geometry_not_default_fallback=True)


def observed_pose(graph, actor, fighter):
    pose, worlds, info = graph.graph_pose(actor, fighter)
    parts, routes = {}, []
    for joint in fighter.details['hi']['joints']:
        address = actor['joint_slots32'][joint.index + 4]
        if not address: continue
        node = actor['dobjs'][str(address)]
        expected = 0 if joint.dl is None else actor['model_base'] + joint.dl
        _actual, selected = native_route(actor, fighter, joint, node, expected)
        if selected is not None:
            parts[joint.index] = selected['variant']; routes.append(selected)
    info.update(selected_model_parts=parts, selected_compiled_routes=routes)
    return pose, worlds, info


def adapted_tree(raw):
    BASE.OWN.need(sha(raw) == BASE_SHA, 'Immutable executed V1 required')
    mapping = {
        'VIEW.observed_graph()': 'observed_graph()',
        'graph.graph_pose(current, fighter)': 'observed_pose(graph, current, fighter)',
        'model.geometry(pose, 0, {})': "model.geometry(pose, 0, details['selected_model_parts'])",
    }
    edits = {k: [] for k in mapping}
    schema_count, wording_count = [], []
    class Change(ast.NodeTransformer):
        def visit_Call(self, node):
            for old, new in mapping.items():
                if dump(node) == dump(ast.parse(old, mode='eval').body):
                    edits[old].append(node.lineno)
                    return ast.copy_location(ast.parse(new, mode='eval').body, node)
            return self.generic_visit(node)
        def visit_Constant(self, node):
            if node.value == 'bomberman-owned58-actual-native-DK-pair-and-source-reference-surfaces-v1':
                schema_count.append(node.lineno); return ast.copy_location(ast.Constant(SCHEMA), node)
            if node.value == OLD_LIMIT:
                wording_count.append(node.lineno); return ast.copy_location(ast.Constant(NEW_LIMIT), node)
            return node
    tree = ast.fix_missing_locations(Change().visit(ast.parse(raw)))
    BASE.OWN.need(all(len(v) == 1 for v in edits.values()) and len(schema_count) == len(wording_count) == 1, 'Exact three route-use sites, one schema and one report phrase required')
    reverse = {dump(ast.parse(v, mode='eval').body): k for k,v in mapping.items()}
    class Undo(ast.NodeTransformer):
        def visit_Call(self, node):
            if dump(node) in reverse: return ast.copy_location(ast.parse(reverse[dump(node)], mode='eval').body, node)
            return self.generic_visit(node)
        def visit_Constant(self, node):
            if node.value == SCHEMA: return ast.copy_location(ast.Constant('bomberman-owned58-actual-native-DK-pair-and-source-reference-surfaces-v1'), node)
            if node.value == NEW_LIMIT: return ast.copy_location(ast.Constant(OLD_LIMIT), node)
            return node
    BASE.OWN.need(dump(Undo().visit(ast.parse(ast.unparse(tree)))) == dump(ast.parse(raw)), 'Unexpected outer rendering/source/subject/geometry change')
    return tree, dict(edits, report_phrase=wording_count)


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument('--output', type=Path)
    args, _ = parser.parse_known_args()
    own, base = Path(__file__).absolute(), Path(BASE.__file__)
    primary = {ROOT/'artifacts/bomberman/research/native'/n: h for n,h in PRIMARY.items()}
    before = {own:sha(own.read_bytes()), base:BASE_SHA, **primary}
    BASE.OWN.need(all(sha(p.read_bytes()) == h for p,h in before.items()), 'Frozen V1/primary evidence changed')
    tree, changes = adapted_tree(base.read_bytes())
    module = types.ModuleType('_owned58_actual_selected_DK_part_v2')
    module.__file__ = str(own)
    module.__dict__.update(observed_graph=observed_graph, observed_pose=observed_pose)
    failure = None
    output_was_present = args.output is not None and args.output.exists()
    try:
        exec(compile(tree, str(base), 'exec'), module.__dict__)
        module.main()
    except BaseException as error:
        failure = repr(error); raise
    finally:
        checks = {str(p):sha(p.read_bytes()) == h for p,h in before.items()}
        if args.output is not None and not output_was_present and args.output.is_dir():
            receipt = args.output/'native-DK-paired-surfaces.json'
            if receipt.is_file() and json.loads(receipt.read_bytes()).get('schema') == SCHEMA:
                context = dict(schema='bomberman-observed-DK-head-part-renderer-adapter-v2', passed=failure is None and all(checks.values()),
                    immutable_negative_V1_sha256=BASE_SHA, exact_outer_AST_changes=changes,
                    exact_compiled_route=dict(model=317, joint=8, variant=1, detail='hi', Main_field=0xD0, DL=0x8A58, flags=0),
                    primary_files={str(p):h for p,h in primary.items()},
                    primary_lines={'fttypes.h':[129,135,652,674], 'ftparam.c':[748,784], 'ftdisplaymain.c':[763,785]},
                    execution_exception=failure, protections=checks, actual_GPU_or_visual_or_contact_accepted=False,
                    limits=['The current direct DL uniquely resolves to the compiled HIGH model-part record; the selector write PC is not captured.',
                        'Selected-part neutral decoded textures are used; native material animation/RSP publication remains unobserved.',
                        'The source-reference surfaces remain Bom source58 geometry, separate from the observed DK variant.'])
                with (args.output/'selected-part-renderer-context.json').open('xb') as f: f.write(BASE.OWN.encode(context))
        BASE.OWN.need(all(checks.values()), 'Frozen V1/primary/adapter changed during execution')


if __name__ == '__main__': main()
