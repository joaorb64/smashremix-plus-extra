"""Actual281 paired native operands, rendered with the frozen corrected graph.

Only subject/provenance metadata changes. No source pose, facing adjustment,
extra scale, Action sampling, native call or GPU submission is introduced.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import render_native_capture_pair_v3 as GRAPH

CONTROL_SHA = '9d5ebb5692b8686c4f49d23337e33d9f354fcbf5eec591a496f3d9e7ed160bdd'
PRODUCER = 'scripts/bomberman/probe_native_captured_tuck_control_v2.py'
PRODUCER_SHA = 'c5f0789703c3e0b4cb1ca53770f265c14c884013cbe4e2ff6f486df3dad8416f'
READER = 'scripts/bomberman/captured_tuck_compiled_subject_v2.py'
READER_SHA = '736d21e5594cff2812a343b9ac5438af0a0935bcbf3d9069e5158910fd22f2ef'
GRAPH_SHA = 'fe148906a10e53d69b2919d6bf791e81d266a4673702178fd341a4e4d7a2210a'
SCHEMA = 'bomberman-actual281-captured-native-paired-CPU-preview-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def adapted():
    # GRAPH authenticates its original renderer and the primary u8 flags
    # declaration before applying the reviewed three corrections.
    if sha(GRAPH.__file__) != GRAPH_SHA:
        raise ValueError('Frozen primary-corrected graph adapter changed')
    tree, primary = GRAPH.adapted_tree(GRAPH.BASE.read_bytes(), GRAPH.PRIMARY.read_bytes())
    unchanged_functions = ('vector', 'graph_pose', 'marker', 'shifted', 'annotate')
    original_functions = {n.name:ast.dump(n, include_attributes=False) for n in tree.body
                          if isinstance(n, ast.FunctionDef) and n.name in unchanged_functions}
    edits = dict(subject_import=0, subject_path=0, producer_path=0,
                 native_schema=0, render_schema=0, context_paths=0, subject_context=0)
    paths = ('capture', 'predecessor-source', 'study', 'packets', 'snapshots', 'output')
    class Metadata(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            if node.module == 'scripts.bomberman' and len(node.names) == 1 and node.names[0].name == 'lower_grab_compiled_subject_v2':
                node.names[0].name = 'captured_tuck_compiled_subject_v2'; edits['subject_import'] += 1
            return node
        def visit_Constant(self, node):
            if node.value == 'scripts/bomberman/lower_grab_compiled_subject_v2.py':
                node.value = READER; edits['subject_path'] += 1
            elif node.value == GRAPH.NEW:
                node.value = PRODUCER; edits['producer_path'] += 1
            elif node.value == 'bomberman-matched277-private-R30-native-control-v4':
                node.value = 'bomberman-private281-cubic-captured-tuck-native-control-v1'; edits['native_schema'] += 1
            elif node.value == 'bomberman-observed-paired-native-graph-cpu-contact-preview-v1':
                node.value = SCHEMA; edits['render_schema'] += 1
            return node
        def visit_For(self, node):
            self.generic_visit(node)
            if isinstance(node.iter, ast.Tuple) and all(isinstance(n, ast.Constant) for n in node.iter.elts) and tuple(n.value for n in node.iter.elts) == paths:
                node.iter.elts.extend((ast.Constant('merged-study'), ast.Constant('cubic-study')))
                edits['context_paths'] += 1
            return node
        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == 'SUBJECT' and node.func.attr == 'read_subject':
                node.keywords.extend(ast.keyword(arg=n, value=ast.Attribute(value=ast.Name(id='args', ctx=ast.Load()), attr=n, ctx=ast.Load())) for n in ('merged_study', 'cubic_study'))
                edits['subject_context'] += 1
            return node
    tree = ast.fix_missing_locations(Metadata().visit(tree))
    if edits != dict(subject_import=1, subject_path=1, producer_path=2, native_schema=1,
                     render_schema=1, context_paths=1, subject_context=1):
        raise ValueError('Unexpected actual281 renderer metadata bindings: '+repr(edits))
    actual_functions = {n.name:ast.dump(n, include_attributes=False) for n in tree.body
                        if isinstance(n, ast.FunctionDef) and n.name in unchanged_functions}
    if len(original_functions) != len(unchanged_functions) or actual_functions != original_functions:
        raise ValueError('Frozen graph/marker/projection/render helpers changed')
    return tree, dict(primary_graph_corrections=primary, metadata_edits=edits,
        adapted_AST_sha256=hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest(),
        graph_pose_geometry_and_render_AST_unchanged=True)


def main():
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument('--snapshots', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args, _ = parser.parse_known_args()
    if sha(args.snapshots) != CONTROL_SHA or sha(ROOT/PRODUCER) != PRODUCER_SHA or sha(ROOT/READER) != READER_SHA:
        raise ValueError('Exact completed281 native control and producer/reader required')
    watched = {p:sha(p) for p in (Path(__file__), Path(GRAPH.__file__), GRAPH.BASE, GRAPH.PRIMARY, ROOT/PRODUCER, ROOT/READER)}
    tree, metadata = adapted()
    module = types.ModuleType('_bomberman_actual281_native_pair_renderer')
    module.__file__ = __file__
    sys.modules[module.__name__] = module
    preexisting = args.output.exists()
    failure = None
    try:
        exec(compile(tree, str(GRAPH.BASE), 'exec'), module.__dict__)
        module.main()
    except BaseException as error:
        failure = repr(error)
        raise
    finally:
        sys.modules.pop(module.__name__, None)
        checks = {str(p):sha(p) == h for p,h in watched.items()}
        receipt = args.output/'paired-preview.json'
        if not preexisting and receipt.is_file() and json.loads(receipt.read_bytes()).get('schema') == SCHEMA:
            report = dict(schema='bomberman-actual281-native-paired-renderer-adapter-v1',
                passed=failure is None and all(checks.values()), native_control_sha256=CONTROL_SHA,
                producer_sha256=PRODUCER_SHA, reader_sha256=READER_SHA, **metadata,
                source_counterfactual=False, pose_or_RAM_or_facing_modified=False,
                neutral_C0_face0_materials=True, sprite_orientation_is_diagnostic_camera=True,
                native_GPU_or_live_gameplay_accepted=False, checks=checks, exception=failure)
            (args.output/'renderer-adapter-context.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        if not all(checks.values()):
            raise ValueError('Frozen actual281 renderer inputs changed')


if __name__ == '__main__':
    main()
