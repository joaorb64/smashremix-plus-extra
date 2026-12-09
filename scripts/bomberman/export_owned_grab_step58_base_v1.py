"""Private actual58 base: the frozen matched recipe with explicit typed roles.

This child neither installs nor accepts native behavior. Its parent authenticates
the prepared282 view and compares all199 historical payloads and fresh model/Main.
"""
import ast
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import grab_step58_roles_v1 as STEP

BASE = 'scripts/bomberman/export_owned_captured_base_v1.py'
BASE_SHA = 'db06108d36d153f31a1bead44da535ec8cb3a995ad6f5aa15ea94d73974ac553'


def namespace():
    path = ROOT/BASE; raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_SHA: raise ValueError('Frozen actual56 base differs')
    tree = ast.parse(raw)
    tree.body = [n for n in tree.body if not (isinstance(n, ast.If) and ast.unparse(n.test) == "__name__ == '__main__'")]
    counts = dict(moves=0, roles=0, contract=0, extractor=0, mode=0, writer=0, filename=0, metadata=0, order=0, verify=0)
    class Actual58(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            table = {'scripts.bomberman.moves_captured_tuck_v1': ('moves', 'scripts.bomberman.moves_grab_step58_v1'),
                'scripts.bomberman.captured_tuck_source_contract_v1': ('roles', 'scripts.bomberman.grab_step58_roles_v1'),
                'scripts.bomberman.verify_captured_source56_v1': ('verify', 'scripts.bomberman.verify_owned_grab_step58_v1')}
            if node.module in table:
                key, node.module = table[node.module]; counts[key] += 1
            if node.module == 'scripts.bomberman':
                for alias in node.names:
                    if alias.name == 'owned_captured_source56_v1':
                        counts['contract'] += 1; alias.name = 'owned_grab_step58_contract_v1'
            return node

        def visit_Constant(self, node):
            if node.value == 'scripts/bomberman/extract_owned_captured_source56_v1.py':
                counts['extractor'] += 1
                return ast.copy_location(ast.Constant('scripts/bomberman/extract_owned_grab_step58_v1.py'), node)
            if node.value == 'captured_tuck56':
                counts['mode'] += 1; return ast.copy_location(ast.Constant('owned_step58'), node)
            return node

        def visit_IfExp(self, node):
            if ast.unparse(node.test) == "slot == 'GRAB_LOWER_REACH_STUDY_V1'":
                counts['writer'] += 1
                node.test = ast.parse("slot in ('GRAB_LOWER_REACH_STUDY_V1','GRAB_STEP_RESEARCH_V1')", mode='eval').body
            return self.generic_visit(node)

        def visit_Assign(self, node):
            if ast.unparse(node) == "filename = slot + '.bin'":
                counts['filename'] += 1; node.value = ast.parse('STEP.filename(slot)', mode='eval').body
            return self.generic_visit(node)

        def visit_For(self, node):
            node = self.generic_visit(node)
            if ast.unparse(node.target) == '(slot, clip)':
                body = []
                for item in node.body:
                    body.append(item)
                    if isinstance(item, ast.Assign) and any(ast.unparse(t) == 'owned[slot]' for t in item.targets):
                        counts['metadata'] += 1
                        body.extend(ast.parse("if slot in STEP.VARIANTS:\n owned[slot].update(file=filename,derived_parent=clip['derived_parent'],source_role=clip['source_role'],native_action=clip['native_action'],native_capture_or_contact_accepted=False)").body)
                node.body = body
            return node

        def visit_FunctionDef(self, node):
            node = self.generic_visit(node)
            if node.name != 'main': return node
            body = []
            for item in node.body:
                body.append(item)
                if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'declared_order' for t in item.targets):
                    counts['order'] += 1; body.extend(ast.parse('declared_order += list(STEP.VARIANTS)').body)
            node.body = body; return node
    tree = Actual58().visit(tree); ast.fix_missing_locations(tree)
    expected = dict(moves=1, roles=1, contract=1, extractor=1, mode=2, writer=1, filename=1, metadata=1, order=1, verify=1)
    if counts != expected: raise ValueError('Exact actual58 base sites differ: ' + repr(counts))
    result = dict(__name__='_bomberman_actual58_private_base', __file__=str(path), STEP=STEP)
    exec(compile(tree, str(path), 'exec'), result)
    return result, counts


if __name__ == '__main__':
    ns, _counts = namespace(); ns['main']()
