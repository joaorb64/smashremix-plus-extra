"""One original-Kirby->DK control, unchanged current ROM/stage6/32/64.

The Bomberman resource preflight remains separately labelled. Only two declared
actor-kind inputs and passive joint metadata differ from the frozen fixture.
Native Catch/Pull/hold/abort, events, radius, physics and facing are untouched.
"""
import argparse
import ast
import hashlib
import inspect as pyinspect
import json
import os
from pathlib import Path
import sys
import textwrap
import types

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import probe_native_owned_grab_step58_v1 as P
from scripts.bomberman import stock_kirby_grab_reference_v2 as STOCK

P_SHA = '62ca2172ccbb17a63fc861fc7858b335a8fccd4fc021a6d9f77004a247bac8ee'
STOCK_SHA = '6b714c39d0ae28687029de1f3317b70f035621f7e549396311550aa82213cb01'
ROM_SHA = 'dcc606892a0873e3a74df94eb2cc80e9480ea0462b90f8413180ddad7d72e465'
SYMBOLS_SHA = '5771c1cd0b6d879dd97c2b6453c6acf932994c0e1dfc438e0b1ec10bbf270a80'


def sha(raw): return hashlib.sha256(raw).hexdigest()
def dump(node): return ast.dump(node, include_attributes=False)
def need(ok, message):
    if not ok: raise ValueError(message)


def actor_tree(tree):
    """Change declared owner inputs, then read actual native capture/attack joints."""
    counts = dict(loops=0, capture_joint=0, attack_joint=0, state_key=0, report=0)
    old_loop = dump(ast.parse('((0,own),(1,target_kind))', mode='eval').body)
    old_heavy = dump(ast.parse('q.read(fp+0x8E8+28*4)', mode='eval').body)
    old_hand = dump(ast.parse('q.read(ofp+0x8E8+16*4)', mode='eval').body)
    class A(ast.NodeTransformer):
        def visit_For(self, node):
            self.generic_visit(node)
            if dump(node.iter) == old_loop:
                counts['loops'] += 1; node.iter = ast.parse('((0,8),(1,target_kind))', mode='eval').body
            return node
        def visit_Call(self, node):
            if dump(node) == old_heavy:
                counts['capture_joint'] += 1
                return ast.copy_location(ast.parse('q.read(fp+0x8E8+q.read(q.read(fp+0x9C8)+0x334)*4)', mode='eval').body, node)
            if dump(node) == old_hand:
                counts['attack_joint'] += 1
                return ast.copy_location(ast.parse('q.read(q.r[4]+0x14)', mode='eval').body, node)
            self.generic_visit(node)
            for keyword in node.keywords:
                if keyword.arg == 'heavy28': counts['state_key'] += 1; keyword.arg = 'capture_joint_node'
            return node
        def visit_Constant(self, node):
            if isinstance(node.value, str) and 'heavy28' in node.value:
                return ast.copy_location(ast.Constant(node.value.replace('heavy28', 'capture_joint_node')), node)
            if node.value == 'actual_hand16': return ast.copy_location(ast.Constant('actual_native_catch_DObj'), node)
            return node
        def visit_Assign(self, node):
            self.generic_visit(node)
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'report' and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'dict':
                counts['report'] += 1
                node.value.keywords.extend([ast.keyword(arg='control_actor_owner_kind', value=ast.Constant(8)),
                    ast.keyword(arg='BOM_resource_preflight_id', value=ast.Name(id='own', ctx=ast.Load()))])
            return node
    changed = ast.fix_missing_locations(A().visit(tree))
    need(counts == dict(loops=2, capture_joint=1, attack_joint=1, state_key=1, report=1),
         'Exact stock actor/passive metadata adaptation differs: ' + repr(counts))
    return changed


def prepare():
    need(sha(Path(P.__file__).read_bytes()) == P_SHA, 'Exact current-ROM native fixture adapter required')
    need(sha(Path(STOCK.__file__).read_bytes()) == STOCK_SHA, 'Exact original Kirby static metadata helper required')
    # Expose its already-qualified private AST; the original helper is immutable.
    tree = ast.parse(textwrap.dedent(pyinspect.getsource(P.prepare_namespace)))
    returns = [n for n in tree.body[0].body if isinstance(n, ast.Return)]
    need(len(returns) == 1 and isinstance(returns[0].value, ast.Tuple) and len(returns[0].value.elts) == 2,
         'Exact metadata-only AST exposure boundary differs')
    returns[0].value.elts.append(ast.Name(id='tree', ctx=ast.Load()))
    ns = dict(P.__dict__); exec(compile(ast.fix_missing_locations(tree), '<private actual284 AST exposure>', 'exec'), ns)
    _old, parent_meta, native_tree = ns['prepare_namespace']()
    counts = dict(actor_tree=0, snapshot_ticks=0, radius_word=0, geometry_radius=0, rectangle_radius=0,
                  capture_key=0, capture_presence_report=0, capture_retirement_report=0, schema=0,
                  algorithm_metadata=0)
    class Outer(ast.NodeTransformer):
        def visit_Assign(self, node):
            self.generic_visit(node)
            if dump(node) == dump(ast.parse('tree=ast.fix_missing_locations(Adapt().visit(tree))').body[0]):
                counts['actor_tree'] += 1
                return [node, ast.parse('tree=_STOCK_ACTOR_TREE(tree)').body[0]]
            return node
        def visit_If(self, node):
            self.generic_visit(node)
            if dump(node.test) == dump(ast.parse('tick not in (0,5,6,7,17,18,20)', mode='eval').body):
                counts['snapshot_ticks'] += 1; node.test = ast.parse('tick not in range(45)', mode='eval').body
            return node
        def visit_Constant(self, node):
            if node.value == 0x41F00000:
                counts['radius_word'] += 1; return ast.copy_location(ast.Name(id='_STOCK_RADIUS_WORD', ctx=ast.Load()), node)
            if node.value == '41f00000':
                counts['geometry_radius'] += 1; return ast.copy_location(ast.parse("format(_STOCK_RADIUS_WORD,'08x')", mode='eval').body, node)
            if node.value == '0x41f00000':
                counts['rectangle_radius'] += 1; return ast.copy_location(ast.parse('hex(_STOCK_RADIUS_WORD)', mode='eval').body, node)
            if node.value == 'heavy28':
                counts['capture_key'] += 1; return ast.copy_location(ast.Constant('capture_joint_node'), node)
            if node.value == 'bomberman-private-owned58-R30-native-control-v1':
                counts['schema'] += 1; return ast.copy_location(ast.Constant('bomberman-stock-Kirby-DK-native-frame-reference-v1'), node)
            if isinstance(node.value, str):
                value = node.value.replace('R30', 'ORIGINAL_KIRBY').replace('hidden game-joint28', 'attribute-selected heavy30')
                return ast.copy_location(ast.Constant(value), node)
            return node
        def visit_keyword(self, node):
            self.generic_visit(node)
            if node.arg == 'native_actor_and_runtime_logic_AST_unchanged':
                counts['algorithm_metadata'] += 1
                node.arg = 'native_runtime_algorithms_unchanged_with_declared_stock_actor_and_passive_joint_adaptation'
            if node.arg == 'observed_hidden_joint28_present_during_actual_Grab_Pull_hold':
                counts['capture_presence_report'] += 1; node.arg = 'observed_native_capture_joint_present_during_Grab_Pull_hold'
            if node.arg == 'hidden28_presence_after_native_retirement_not_required':
                counts['capture_retirement_report'] += 1; node.arg = 'capture_joint_presence_after_native_retirement_not_required'
            return node
    changed = ast.fix_missing_locations(Outer().visit(native_tree))
    need(all(n == 1 for n in counts.values()), 'Exact stock control metadata adaptation differs: ' + repr(counts))
    name = '_bomberman_stock_Kirby_native_' + sha(dump(changed).encode())[:16]
    module = types.ModuleType(name); module.__file__ = str(P.PARENT); module._STOCK_ACTOR_TREE = actor_tree
    sys.modules[name] = module; exec(compile(changed, str(P.PARENT), 'exec'), module.__dict__)
    original_subject = module.SUBJECT; sealed = {}
    def read_stock(*args, **kwargs):
        subject = original_subject.read_subject(*args, **kwargs)
        reference_subject, profile = STOCK.inspect(subject)
        sealed.update(profile=profile, source={n:sha(b) for n,b in subject.source_files.items()})
        module._STOCK_RADIUS_WORD = profile['compiled_catch']['radius_word']
        return reference_subject
    module.SUBJECT = types.SimpleNamespace(read_subject=read_stock)
    return module, sealed, dict(historical_parent_metadata=parent_meta, exact_outer_sites=counts,
        adapted_AST_sha256=sha(dump(changed).encode()), actual_owner_kind=8, actual_target_kind=2,
        historical_parent_R30_metadata_is_not_current_stock_radius_contract=True,
        owner_choice_only_in_two_declared_scene_constructor_inputs=True,
        passive_capture_joint_from_native_attributes_and_attack_DObj_from_actual_collision=True,
        all45_possible_postGC_snapshot_ticks_bounded_no_native_call_added=True,
        shared_CPU_fixture_or_source_or_ROM_modified=False)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--capture', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    safety = P.SUBJECT.OWN
    a.capture, a.output = safety.chain(a.capture), safety.chain(a.output, missing=True)
    need(a.output.is_relative_to(ROOT/'artifacts/bomberman') and
         not (a.output == a.capture or a.output.is_relative_to(a.capture) or a.capture.is_relative_to(a.output)),
         'Fresh own artifact output must be disjoint from the captured subject')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1' and not a.output.exists(), 'Existing lease/fresh output required')
    module, sealed, adaptation = prepare(); argv = sys.argv; error = None
    watched = {Path(__file__):sha(Path(__file__).read_bytes()), Path(STOCK.__file__):STOCK_SHA,
               Path(P.__file__):P_SHA, P.PARENT:P.PARENT_SHA,
               a.capture/'ssb64asm_extra.z64':ROM_SHA, a.capture/'symbols.log':SYMBOLS_SHA}
    watched.update({ROOT/'artifacts/bomberman/research/native'/n:h for n,h in STOCK.EFFECT38_PRIMARY.items()})
    need(all(sha(f.read_bytes()) == h for f,h in watched.items()), 'Exact current original native subject required')
    try:
        sys.argv = [argv[0], '--capture', str(a.capture), '--output', str(a.output),
            '--expected-rom-sha256', ROM_SHA, '--expected-symbols-sha256', SYMBOLS_SHA,
            '--expected-outcome', 'capture', '--target-kind', 'DK', '--target-x-offset', '32',
            '--stage', '6', '--settle-updates', '64', '--release-held']
        module.main()
    except BaseException as failure:
        error = failure
    finally:
        sys.argv = argv
    result = dict(schema='bomberman-small-stock-Kirby-captor-DK-native-reference-v2', passed=False,
                  adapter=adaptation, static_reference=sealed.get('profile'), base_exception=repr(error) if error else None,
                  Bomberman_source_or_frame_or_contact_or_GPU_or_adoption_accepted=False)
    if a.output.exists() and (a.output/'actor.json').is_file():
        actor = json.loads((a.output/'actor.json').read_bytes())
        result['actor_SHA256'] = sha((a.output/'actor.json').read_bytes())
        need(actor['control_actor_owner_kind'] == 8 and actor['BOM_resource_preflight_id'] == 77
             and [x['kind'] for x in actor['native_two_Man']['actors']] == [8,2], 'Actual stock actor identity differs')
    if error is None:
        control = json.loads((a.output/'lower-grab-control.json').read_bytes())
        need(control['passed'] is True and actor['passed'] is True, 'Complete genuine stock hold/abort required')
        result.update(passed=True, control_SHA256=sha((a.output/'lower-grab-control.json').read_bytes()),
                      snapshots=len(control['capture_alignment_snapshots']), paired_rows=len(control['paired_pose_snapshots']),
                      native_capture_hold_abort_earned=True,
                      authored_frame_upright_or_pitched_requires_actual_C9_review=True)
    checks = {str(f):sha(f.read_bytes()) == h for f,h in watched.items()}
    if sealed.get('source'):
        checks['complete_actual284_captured_source_RAW'] = sealed['source'] == {
            n:sha(b) for n,b in safety.SAFE.snapshot(a.capture/'inputs',2048).items()}
    result['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
    result['passed'] = result['passed'] and all(checks.values())
    if not a.output.exists(): a.output.mkdir(parents=True)
    (a.output/'stock-Kirby-reference.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    need(all(checks.values()), 'Frozen source/native/helper readset changed')
    if error is not None: raise error.with_traceback(error.__traceback__)
    print(json.dumps(dict(passed=True, actual_owner_kind=8, actual_target_kind=2,
                          native_frame_source_design_or_GPU_accepted=False)))


if __name__ == '__main__': main()
