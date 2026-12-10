"""Materialize reviewable public pipeline/preview proposals without applying them."""
from __future__ import annotations
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.prepare_binding_preview_patch_v1 import proposal as preview_proposal

PIPELINE=ROOT/'scripts/blitz_pipeline.py'
PIPELINE_SHA='58321117b8c06873d884667b999e5974af65291e4c24169df2a2d44a77a83258'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def pipeline_proposal(raw):
    need(sha(raw)==PIPELINE_SHA,'Current public legacy pipeline differs')
    crlf=raw.count(b'\r\n');need(not crlf or crlf==raw.count(b'\n'),'Mixed pipeline newlines')
    text=raw.decode().replace('\r\n','\n')
    old='def export(args: argparse.Namespace) -> dict:\n'
    new=old+'''    if os.path.lexists(PACKAGE / "movement_source.json"):
        from scripts.blitz.public_owned_movement_entry_v1 import export as owned_export
        return owned_export(args, PACKAGE, find_blender)
'''
    need(text.count(old)==1,'Exact public export entry shape required')
    result=text.replace(old,new)
    old_ast=ast.parse(text);new_ast=ast.parse(result)
    fn=next(x for x in new_ast.body if isinstance(x,ast.FunctionDef) and x.name=='export')
    need(isinstance(fn.body[0],ast.If),'Named owned branch absent')
    fn.body=fn.body[1:]
    need(ast.dump(new_ast,include_attributes=False)==ast.dump(old_ast,include_attributes=False),
         'Legacy public pipeline AST changed outside the new branch')
    return result.replace('\n','\r\n').encode() if crlf else result.encode()


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.absolute()
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/blitz'),'Fresh owned artifact output required')
    preview=ROOT/'scripts/blitz/render_preview.py'
    pairs=((PIPELINE,pipeline_proposal(PIPELINE.read_bytes())),(preview,preview_proposal(preview.read_bytes())))
    out.mkdir(parents=True);report=dict(schema='blitz-owned92-public-routing-and-active-preview-proposal-v1',
        passed=True,applied=False,legacy_pipeline_AST_otherwise_exact=True,files={})
    for source,new in pairs:
        old=source.read_bytes();name=source.relative_to(ROOT).as_posix();dest=out/name
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(new)
        patch=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
            fromfile='a/'+name,tofile='b/'+name))
        (out/(source.stem+'.patch')).write_text(patch,encoding='utf-8')
        report['files'][name]=dict(original_sha256=sha(old),proposed_sha256=sha(new))
        need(source.read_bytes()==old,'Public helper changed during proposal')
    (out/'proposal.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))


if __name__=='__main__':main()
