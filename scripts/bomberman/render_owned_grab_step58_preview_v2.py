"""V2 adds the immutable V1 and invoked primary-graph module to the read set."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/bomberman/render_owned_grab_step58_preview_v1.py'
BASE_SHA='39fbf5c20d0f27779ed98800992cd9c68d2c3b9bfeeb29b7152b0d3841993a49'
GRAPH=ROOT/'scripts/bomberman/render_native_capture_pair_v3.py'
GRAPH_SHA='fe148906a10e53d69b2919d6bf791e81d266a4673702178fd341a4e4d7a2210a'
OLD_SCHEMA='bomberman-private58-source-pose-CPU-and-DK-host-CF-preview-v1'
SCHEMA='bomberman-private58-source-pose-CPU-and-DK-host-CF-preview-v2'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def adapted(raw):
    if sha(raw)!=BASE_SHA:raise ValueError('Frozen source58 preview V1 required')
    edits=dict(helper_tuple=[],schema=[])
    class AddReadSet(ast.NodeTransformer):
        def visit_DictComp(self,node):
            self.generic_visit(node)
            if(len(node.generators)==1 and isinstance(node.generators[0].target,ast.Name)
                and node.generators[0].target.id=='path'and isinstance(node.generators[0].iter,ast.Tuple)):
                value=node.generators[0].iter
                if ast.dump(value.elts[0],include_attributes=False)==ast.dump(ast.parse('Path(__file__)',mode='eval').body,include_attributes=False):
                    value.elts.extend((ast.Constant(str(BASE)),ast.Constant(str(GRAPH))));edits['helper_tuple'].append(node.lineno)
            return node
        def visit_Constant(self,node):
            if node.value==OLD_SCHEMA:
                edits['schema'].append(node.lineno);return ast.copy_location(ast.Constant(value=SCHEMA),node)
            return node
    tree=ast.fix_missing_locations(AddReadSet().visit(ast.parse(raw)))
    if len(edits['helper_tuple'])!=1 or len(edits['schema'])!=1:raise ValueError('Exactly one helper tuple and schema required')
    return tree,edits


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a,_=p.parse_known_args()
    own=Path(__file__).absolute();watched={path:sha(path.read_bytes())for path in(BASE,GRAPH,own)}
    if watched[BASE]!=BASE_SHA or watched[GRAPH]!=GRAPH_SHA:raise ValueError('Frozen source preview/graph inputs differ')
    tree,edits=adapted(BASE.read_bytes());module=types.ModuleType('_owned_step58_source_preview_v2')
    module.__file__=str(own);sys.modules[module.__name__]=module;preexisting=a.output.exists();failure=None
    try:
        exec(compile(tree,str(BASE),'exec'),module.__dict__);module.main()
    except BaseException as error:failure=repr(error);raise
    finally:
        sys.modules.pop(module.__name__,None)
        checks={str(path):sha(path.read_bytes())==h for path,h in watched.items()};receipt=a.output/'source-step58-preview.json'
        if not preexisting and receipt.is_file()and json.loads(receipt.read_bytes()).get('schema')==SCHEMA:
            report=dict(schema='bomberman-step58-preview-graph-readset-adapter-v2',passed=failure is None and all(checks.values()),
                base_sha256=BASE_SHA,graph_sha256=GRAPH_SHA,AST_changes=edits,
                math_pose_camera_surface_and_rendering_unchanged=True,
                surface_scope='Triangle surfaces only; positive distance does not prove outside a closed solid volume.',
                checks=checks,exception=failure)
            (a.output/'preview-readset-adapter.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        if not all(checks.values()):raise ValueError('Frozen source preview/readset adapter changed')


if __name__=='__main__':main()
