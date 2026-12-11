"""Constant-scale successor to the preserved measured-start V1 study.

Keeps LANDING5 tuck translation/rotation direction, but retains HOVER_JUMP's
unit body scale. Incoming residuals are measurements, never exact-L5 claims.
All existing fluid-leg tests execute unchanged on the honest private source.
"""
import ast
import hashlib
import importlib.util
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).absolute().parents[2]
V1 = Path(__file__).with_name('author_jump_startup_v1.py')
V1_SHA = '9481ac1639690c7e7a65360ae296fefdbec9e417384c47122147f1089739fd5a'
TEST = ROOT/'tests/test_gengar_fluid_legs.py'
SCHEMA = 'gengar-private-unit-scale-KneeBend5-jump-startup-Action-v2'
ACTION = 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V2'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def start_contract(landing, candidate, visible, report):
    need(all(landing['values'][j][:6] == candidate['values'][j][:6] for j in visible),
         'V2 must retain measured LANDING5 visible native local translation/rotation')
    need(all(candidate['values'][j][6:] == (1., 1., 1.) for j in visible),
         'V2 visible native local scales must retain HOVER_JUMP unit scale')
    report.update(measured_L5_visible_local_translation_rotation_exact=True,
        inherited_L5_body_squash_deliberately_not_transferred=True,
        constant_unit_body_scale=True,
        exact_L5_world_matrix_or_zero_incoming_distance_claim=False)


def native_contract_and_tests(stage, old, candidate, character, report):
    from scripts import gengar_action_contract as AC
    from scripts import gengar_figatree_runtime as FR
    from scripts import gengar_runtime_layout as L
    from scripts.godzilla.motion_samples import sample16
    need(L.PACKAGE == stage and L.CHARACTER == stage/'character.bin',
         'Unchanged tests must consume actual private512 source inputs')
    integers = 0
    for frame in range(37):
        before = FR.simulate(old, character, frame, 1)['values']
        after = FR.simulate(candidate, character, frame, 1)['values']
        for joint, (a, b) in enumerate(zip(before, after)):
            need(a[6:] == b[6:], 'Any of actual32 native local scales changed')
            need(all(a[axis] == b[axis] for axis in range(3)
                     if not (joint == 1 and axis == 1 and frame < 4)),
                 'Native local translation changed outside visual bodyY startup')
            integers += 1
    old_p, _ = AC.directory(old)
    new_p, _ = AC.directory(candidate)
    quarters = 0
    for joint in range(32):
        slot = AC.model_slots(1)[joint]
        a, _ = sample16(old, old_p[slot], 145, step=.25)
        b, _ = sample16(candidate, new_p[slot], 145, step=.25)
        for index, (x, y) in enumerate(zip(a, b)):
            for track in (4, 5, 6, 7, 8, 9):
                if joint == 1 and track == 5 and index < 16:
                    continue
                need(x.get(track) == y.get(track),
                     'Actual32 native quarter T/S changed outside visual bodyY startup')
            quarters += 1
    # No test source, assertion, class, method or tolerance is replaced. Only
    # its normal imported package constants refer to the real private copy.
    spec = importlib.util.spec_from_file_location('_gengar_unchanged_fluid_leg_tests_on_actual_private_v2', TEST)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    need(module.PACKAGE == stage and module.CHARACTER == stage/'character.bin',
         'Unmodified fluid-leg tests are not bound to actual private package')
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    text = io.StringIO()
    result = unittest.TextTestRunner(stream=text, verbosity=2).run(suite)
    report['unchanged_fluid_leg_tests'] = dict(source=str(TEST), SHA256=sha(TEST),
        tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        skipped=len(result.skipped), successful=result.wasSuccessful(), output=text.getvalue())
    need(result.testsRun == 4 and result.wasSuccessful() and not result.skipped,
         'Every unchanged Gengar fluid-leg test must pass; no assertion/threshold relaxation')
    report.update(actual32_local_translation_scale_integer_rows=integers,
        actual32_local_translation_scale_quarter_rows=quarters,
        allowed_native_local_TS_change='Only body1 visual translationY before4; all32 scale channels and all other translations exact',
        no_limb_local_scale_translation_or_physics_change=True)


class UnitScale(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema=0, action=0, pose=0, start_contract=0, exact_wording=0, tests=0)

    def visit_Constant(self, n):
        if n.value == 'gengar-private-measured-KneeBend5-jump-startup-Action-v1':
            self.hits['schema'] += 1
            n.value = SCHEMA
        elif n.value == 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V1':
            self.hits['action'] += 1
            n.value = ACTION
        return n

    def visit_Assign(self, n):
        if (len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'p0'):
            expected = ast.parse("p0=G.pose_for_frame('LANDING',landing['family'],[(v['frame'],v['pose']) for v in landing['key_poses']],5,landing['duration'],art)").body[0]
            need(ast.dump(n) == ast.dump(expected), 'Exact measured first-control construction required')
            self.hits['pose'] += 1
            return [n, *ast.parse('p0=dict(p0,scale=1.0)').body]
        return self.generic_visit(n)

    def visit_Expr(self, n):
        expected = ast.parse("need(all(old_landing['world'][j]==new_start['world'][j] for j in G.VISIBLE),'New start must reproduce all measured LANDING5 visible-chain matrices')").body[0]
        if ast.dump(n) == ast.dump(expected):
            self.hits['start_contract'] += 1
            return ast.parse('_v2_start_contract(old_landing,new_start,G.VISIBLE,report)').body[0]
        expected_write = ast.parse("(stage/'ghost-pose-book.json').write_text(json.dumps(book,indent=2)+'\\n',encoding='utf-8')").body[0]
        if ast.dump(n) == ast.dump(expected_write):
            self.hits['tests'] += 1
            return [n, *ast.parse('_v2_native_contract_and_tests(stage,old_raw,candidate,character,report)').body]
        return self.generic_visit(n)

    def visit_keyword(self, n):
        if n.arg == 'measured_start_visible_chain_matrices_exact':
            need(isinstance(n.value, ast.Constant) and n.value.value is True, 'Exact V1 world-match wording boundary required')
            self.hits['exact_wording'] += 1
            n.value = ast.Constant(False)
        return self.generic_visit(n)


def main():
    need(sha(V1) == V1_SHA, 'Preserved actual V1 author differs')
    test_before = sha(TEST)
    adapter = UnitScale()
    tree = adapter.visit(ast.parse(V1.read_bytes()))
    need(adapter.hits == dict(schema=1, action=1, pose=1, start_contract=1, exact_wording=1, tests=1),
         'Exact V2 unit-scale/source-role/test boundary differs: '+repr(adapter.hits))
    ns = dict(__name__='_gengar_private_unit_scale_startup_v2', __file__=str(Path(__file__).absolute()),
              _v2_start_contract=start_contract, _v2_native_contract_and_tests=native_contract_and_tests)
    exec(compile(ast.fix_missing_locations(tree), str(V1)+'::<constant-unit-scale-only-source-successor>', 'exec'), ns)
    try:
        ns['main']()
    finally:
        need(sha(V1) == V1_SHA and sha(TEST) == test_before,
             'Preserved V1 author or unchanged fluid-leg test source changed')


if __name__ == '__main__':
    main()
