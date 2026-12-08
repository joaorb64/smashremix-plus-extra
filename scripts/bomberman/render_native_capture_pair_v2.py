"""V5 snapshot producer binding for the immutable paired CPU renderer V1.

Only two producer filename constants change. Snapshot layout/schema, subject,
graph, visibility, material, rendering and protection gates remain unchanged.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'scripts/bomberman/render_native_capture_pair_v1.py'
BASE_SHA256 = 'd592a4f4090400b48ef26de34d6ae57e4852d6fc1918942dd15b04b84c9b3c0c'
OLD = 'scripts/bomberman/probe_native_lower_grab_control_v4.py'
NEW = 'scripts/bomberman/probe_native_lower_grab_control_v5.py'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def adapted_tree(raw):
    if sha(raw) != BASE_SHA256:
        raise ValueError('Exact frozen V1 renderer required')
    tree = ast.parse(raw.decode('utf-8'))
    changes = []
    class BindProducer(ast.NodeTransformer):
        def visit_Constant(self, node):
            if node.value == OLD:
                changes.append(node.lineno)
                return ast.copy_location(ast.Constant(value=NEW), node)
            return node
    tree = ast.fix_missing_locations(BindProducer().visit(tree))
    if len(changes) != 2:
        raise ValueError('Exactly two producer filename bindings required')
    # Reverse the literal substitution: the entire AST must be identical.
    reverse = ast.parse(ast.unparse(tree))
    class Undo(ast.NodeTransformer):
        def visit_Constant(self, node):
            return ast.copy_location(ast.Constant(value=OLD),node) if node.value == NEW else node
    if ast.dump(Undo().visit(reverse),include_attributes=False) != ast.dump(ast.parse(raw),include_attributes=False):
        raise ValueError('Unexpected graph/render/subject change')
    return tree, changes


def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--output', type=Path)
    args, _unused = p.parse_known_args()
    own = Path(__file__).absolute()
    before = {str(BASE):sha(BASE.read_bytes()),str(own):sha(own.read_bytes())}
    tree, lines = adapted_tree(BASE.read_bytes())
    module = types.ModuleType('_bomberman_paired_renderer_v2')
    module.__file__ = str(BASE)
    sys.modules[module.__name__] = module
    output_was_present = args.output is not None and args.output.exists()
    failure = None
    try:
        exec(compile(tree,str(BASE),'exec'),module.__dict__)
        module.main()
    except BaseException as error:
        failure = repr(error)
        raise
    finally:
        sys.modules.pop(module.__name__,None)
        unchanged = {name:sha(Path(name).read_bytes()) == digest for name,digest in before.items()}
        # Write only into the fresh output actually established by V1 itself.
        if args.output is not None and not output_was_present:
            receipt = args.output / 'paired-preview.json'
            if receipt.is_file() and json.loads(receipt.read_bytes()).get('schema') == module.SCHEMA:
                context = dict(schema='bomberman-paired-renderer-V5-producer-binding-v2',
                    passed=failure is None and all(unchanged.values()),base_sha256=BASE_SHA256,
                    producer_filename=NEW,substituted_literal_lines=lines,
                    entire_AST_exact_after_reversing_two_literals=True,
                    inputs_unchanged=unchanged,exception=failure,
                    native_or_GPU_or_gameplay_accepted=False)
                with (args.output/'renderer-adapter-context.json').open('xb') as f:
                    f.write((json.dumps(context,indent=2)+'\n').encode('utf-8'))
        if not all(unchanged.values()):
            raise ValueError('Frozen renderer/adapter changed during execution')


if __name__ == '__main__':
    main()
