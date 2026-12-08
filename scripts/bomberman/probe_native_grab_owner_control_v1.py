"""Separate original-Mario actor control using the immutable two-Man fixture."""
import argparse
import ast
import hashlib
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'scripts/bomberman/probe_native_capture_hold_v1.py'
BASE_SHA = '875b868bd2b4d9955bcf13ded0e283f93f59267d09c973baa758092b16ad6e8b'
MISS = 'No genuine paired A8 hold; inspect opportunity/geometry before attribution'


def make_adapter():
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise ValueError('Exact independently qualified native capture fixture required')
    tree = ast.parse(raw.decode('utf-8'))
    old_iter = ast.dump(ast.parse('((0,own),(1,target_kind))', mode='eval').body, include_attributes=False)
    counts = dict(parser=0, actor_kind=0, loops=0, report=0)
    class Adapt(ast.NodeTransformer):
        def visit_Assign(self, node):
            self.generic_visit(node)
            if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                return node
            name = node.targets[0].id
            if (name == 'a' and isinstance(node.value, ast.Call) and
                    isinstance(node.value.func, ast.Attribute) and node.value.func.attr == 'parse_args'):
                counts['parser'] += 1
                extra = ast.parse("p.add_argument('--control-owner-kind',choices=('Bomberman','Mario'),default='Bomberman')").body[0]
                return [ast.copy_location(extra, node), node]
            if name == 'target_kind':
                counts['actor_kind'] += 1
                extra = ast.parse("actor_owner_kind=own if a.control_owner_kind=='Bomberman' else 0").body[0]
                return [node, ast.copy_location(extra, node)]
            if name == 'report' and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'dict':
                counts['report'] += 1
                node.value.keywords.extend([
                    ast.keyword(arg='control_actor_owner_kind', value=ast.Name(id='actor_owner_kind', ctx=ast.Load())),
                    ast.keyword(arg='BOM_resource_preflight_id', value=ast.Name(id='own', ctx=ast.Load())),
                    ast.keyword(arg='actor_control_adapter', value=ast.Name(id='_ADAPTER_META', ctx=ast.Load()))])
            return node
        def visit_For(self, node):
            self.generic_visit(node)
            if (isinstance(node.target, ast.Tuple) and
                    [x.id for x in node.target.elts if isinstance(x, ast.Name)] == ['port', 'kind'] and
                    ast.dump(node.iter, include_attributes=False) == old_iter):
                counts['loops'] += 1
                node.iter = ast.parse('((0,actor_owner_kind),(1,target_kind))', mode='eval').body
            return node
    tree = ast.fix_missing_locations(Adapt().visit(tree))
    if counts != dict(parser=1, actor_kind=1, loops=2, report=1):
        raise ValueError('Unexpected actor-control AST changes: '+repr(counts))
    metadata = dict(base_source_sha256=BASE_SHA, edits=counts,
        adapted_AST_sha256=hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest(),
        adapter_helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        shared_base_or_ROM_modified=False)
    module = types.ModuleType('_bomberman_grab_actor_control_'+metadata['adapted_AST_sha256'][:16])
    module.__file__ = str(BASE)
    module.__dict__['_ADAPTER_META'] = metadata
    sys.modules[module.__name__] = module
    exec(compile(tree, str(BASE), 'exec'), module.__dict__)
    return module, metadata


def negative_opportunity(report):
    frames, events = report['frames'], report['events']
    geometry = [e for e in events if e['kind'] == 'geometry']
    if (report['passed'] is not False or len(frames) != 45 or not geometry or
            any(not e['returned'] for e in events) or any(e['result'] != 0 for e in geometry) or
            any(e['kind'] in ('CatchStat', 'Capture') for e in events)):
        raise ValueError('Expected complete negative opportunity was not recorded')
    for frame in frames:
        for actor in (frame['owner'], frame['target']):
            if actor['catch'] or actor['captured_by'] or actor['status'] == 0xA8:
                raise ValueError('Negative opportunity contains a capture linkage/status')
    return dict(saved_frames=45, actual_geometry_queries=len(geometry), all_events_closed=True,
                no_geometry_acceptance_or_capture_links=True)


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--incoming-target', action='store_true')
    selected, _ = parser.parse_known_args()
    module, metadata = make_adapter()
    completed_negative = False
    proof = None
    try:
        module.main()
    except ValueError as error:
        if type(error) is not ValueError or error.args != (MISS,) or selected.incoming_target:
            raise
        path = selected.output/'actor.json'
        report = json.loads(path.read_bytes())
        proof = negative_opportunity(report)
        completed_negative = True
    path = selected.output/'actor.json'
    raw = path.read_bytes()
    report = json.loads(raw)
    if not completed_negative and report['passed'] is not True:
        raise ValueError('Positive opportunity lacks the original complete native hold gate')
    actor_kind = report['control_actor_owner_kind']
    if report['BOM_resource_preflight_id'] != report['fighter_id'] or report['native_two_Man']['actors'][0]['kind'] != actor_kind:
        raise ValueError('Resource-preflight and actual control actor identities differ')
    result = dict(schema='bomberman-native-grab-owner-control-v1', completed_control=True,
        completed_negative_opportunity=completed_negative, native_hold_earned=not completed_negative,
        fighter_ready=False, actual_actor_owner_kind=actor_kind,
        BOM_resource_preflight_id=report['BOM_resource_preflight_id'],
        base_receipt_sha256=hashlib.sha256(raw).hexdigest(), ROM_sha256=report['rom_sha256'],
        adapter=metadata, negative_proof=proof, GPU_or_gameplay_accepted=False)
    with (selected.output/'actor-control.json').open('xb') as stream:
        stream.write((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
