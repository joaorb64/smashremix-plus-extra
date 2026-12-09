"""V3 source-only author provenance over unchanged geometry/camera renderer."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import render_owned_grab_step58_preview_v2 as PREVIEW

PREVIEW_SHA='e1903a618793acec64bc7b56ebc40ff05b852ad57a41125306b4661ac2fd89bc'
AUTHOR_SHA_V3='392a3d1fee4f1ff1f91b105b90c9f8d88f225e44f9efa6805930fb446e2125ec'
SCHEMA='bomberman-private58-source-pose-CPU-and-DK-host-CF-preview-v3'
REPLACEMENTS={
 'scripts/bomberman/author_owned_grab_step58_v2.py':'scripts/bomberman/author_owned_grab_step58_v3.py',
 '3faeb3248c95338b57bf6f84d057679d04bde31b0bc464ba037e22dbe815335b':AUTHOR_SHA_V3,
 'bomberman-owned56-private58-one-leading-foot-step-source-study-v2':'bomberman-owned56-private58-one-leading-foot-step-source-study-v3',
 PREVIEW.SCHEMA:SCHEMA}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def adapted():
    if sha(Path(PREVIEW.__file__).read_bytes())!=PREVIEW_SHA:raise ValueError('Frozen readset adapter V2 required')
    tree,readset=PREVIEW.adapted(PREVIEW.BASE.read_bytes());edits={k:[]for k in REPLACEMENTS}
    class Provenance(ast.NodeTransformer):
        def visit_Constant(self,node):
            if isinstance(node.value,str)and node.value in REPLACEMENTS:
                edits[node.value].append(node.lineno)
                return ast.copy_location(ast.Constant(value=REPLACEMENTS[node.value]),node)
            return node
    tree=ast.fix_missing_locations(Provenance().visit(tree))
    if any(len(v)!=1 for v in edits.values()):raise ValueError('Exactly four source-only provenance bindings required')
    return tree,dict(readset=readset,provenance=edits)


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a,_=p.parse_known_args()
    own=Path(__file__).absolute();paths=(own,Path(PREVIEW.__file__),PREVIEW.BASE,PREVIEW.GRAPH)
    before={path:sha(path.read_bytes())for path in paths}
    if before[PREVIEW.GRAPH]!=PREVIEW.GRAPH_SHA:raise ValueError('Frozen primary graph adapter changed')
    tree,metadata=adapted();module=types.ModuleType('_owned58_source_only_preview_v3');module.__file__=str(own)
    sys.modules[module.__name__]=module;preexisting=a.output.exists();failure=None
    try:exec(compile(tree,str(PREVIEW.BASE),'exec'),module.__dict__);module.main()
    except BaseException as error:failure=repr(error);raise
    finally:
        sys.modules.pop(module.__name__,None);checks={str(path):sha(path.read_bytes())==h for path,h in before.items()}
        receipt=a.output/'source-step58-preview.json'
        if not preexisting and receipt.is_file()and json.loads(receipt.read_bytes()).get('schema')==SCHEMA:
            report=dict(schema='bomberman-step58-source-only-author-preview-adapter-v3',passed=failure is None and all(checks.values()),
                V2_adapter_sha256=PREVIEW_SHA,source_author_V3_sha256=AUTHOR_SHA_V3,
                AST_changes=metadata,geometry_cameras_pose_surface_and_render_math_unchanged=True,
                surface_scope='Triangle surfaces; positive distance is not a closed-volume outside test.',checks=checks,exception=failure)
            (a.output/'preview-source-author-adapter.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        if not all(checks.values()):raise ValueError('Frozen source preview adapter/readset changed')


if __name__=='__main__':main()
