"""V3: union overlay and geometry in the same three-dimensional bounds domain."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/bomberman/render_owned_grab46_DK_pair_v2.py'
BASE_SHA='4e63050c6a41f1c65153b6dbe9331a04ab424aa61066c7fb5adf188d62446e5c'
OLD_SCHEMA='bomberman-owned46-negative-actual-Bom-DK-paired-CPU-preview-v2'
SCHEMA='bomberman-owned46-negative-actual-Bom-DK-paired-CPU-preview-v3'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def adapted(raw):
    if sha(raw)!=BASE_SHA:raise ValueError('Frozen V2 renderer required')
    old=ast.parse('overlay_points[:, :2]',mode='eval').body
    dump=lambda node:ast.dump(node,include_attributes=False)
    edits=dict(bounds=[],schema=[])
    class Fix(ast.NodeTransformer):
        def visit_Subscript(self,node):
            if dump(node)==dump(old):
                edits['bounds'].append(node.lineno)
                return ast.copy_location(ast.Name(id='overlay_points',ctx=ast.Load()),node)
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if node.value==OLD_SCHEMA:
                edits['schema'].append(node.lineno)
                return ast.copy_location(ast.Constant(value=SCHEMA),node)
            return node
    tree=ast.fix_missing_locations(Fix().visit(ast.parse(raw)))
    if len(edits['bounds'])!=2 or len(edits['schema'])!=1:raise ValueError('Exactly two XY slices and one schema expected')
    return tree,edits


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True);args,_=p.parse_known_args()
    own=Path(__file__).absolute();watched={path:sha(path.read_bytes())for path in(BASE,own)}
    tree,edits=adapted(BASE.read_bytes());module=types.ModuleType('_owned46_actual_DK_pair_v3')
    module.__file__=str(own);sys.modules[module.__name__]=module
    preexisting=args.output.exists();failure=None
    try:
        exec(compile(tree,str(BASE),'exec'),module.__dict__)
        module.HELPERS=(*module.HELPERS,BASE)
        module.main()
    except BaseException as error:
        failure=repr(error);raise
    finally:
        sys.modules.pop(module.__name__,None)
        checks={str(path):sha(path.read_bytes())==digest for path,digest in watched.items()}
        receipt=args.output/'paired-preview.json'
        if not preexisting and receipt.is_file()and json.loads(receipt.read_bytes()).get('schema')==SCHEMA:
            report=dict(schema='bomberman-owned46-paired-three-dimensional-bounds-adapter-v3',
                passed=failure is None and all(checks.values()),base_sha256=BASE_SHA,AST_changes=edits,
                unchanged_source_pose_models_materials_graph_and_native_inputs=True,
                bounds='One fixed union per view of all actual seven geometry bounds and both three-dimensional overlay points',
                projection='square_bounds/render retain their existing XY projection; Z bounds are preserved in the union',
                final_protection=checks,exception=failure)
            (args.output/'renderer-bounds-adapter.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        if not all(checks.values()):raise ValueError('Frozen bounds adapter/source changed')


if __name__=='__main__':main()
