"""Focused quarter-pose boards on the exact passed full-review cameras.

Private AST adapter changes only plot selection/labels and reuses the existing
renderer's whole source/export subject gates, geometry and raster math.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/blitz/render_movement_polish_v2.py'
BASE_SHA='b0e094f1e33ad4fa2db1dca60badec2639368b8398290b7fb05afe1acbd06890'
WINDOWS={'DASH':(3.,4.),'LANDING':(2.,3.),'LANDING_SPECIAL':(2.,3.)}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


class Focus(ast.NodeTransformer):
    def __init__(self):self.hits=dict(bounds=0,bounds_loop=0,render_loop=0,samples=0,comparisons=0,schema=0,count_name=0,duration_name=0)

    def visit_Constant(self,node):
        changes={'blitz-private-source-decoded-movement-review-v2':('blitz-private-source-decoded-focused-quarters-v1','schema'),
                 'integer_pose_tiles':('focused_quarter_pose_tiles','count_name'),
                 'native_duration_ticks':('full_clip_native_duration_ticks','duration_name')}
        if isinstance(node.value,str) and node.value in changes:
            node.value,k=changes[node.value];self.hits[k]+=1
        return node

    def visit_keyword(self,node):
        changes={'integer_pose_tiles':('focused_quarter_pose_tiles','count_name'),
                 'native_duration_ticks':('full_clip_native_duration_ticks','duration_name')}
        if node.arg in changes:
            node.arg,k=changes[node.arg];self.hits[k]+=1
        return self.generic_visit(node)

    def visit_Assign(self,node):
        names=[x.id for x in node.targets if isinstance(x,ast.Name)]
        if names==['bounds']:
            need(isinstance(node.value,ast.Dict) and not node.value.keys,'Unexpected base camera initializer')
            self.hits['bounds']+=1
            return ast.parse("bounds={s:{v:(np.array(a),np.array(b)) for v,(a,b) in views.items()} for s,views in FIXED_REFERENCE['fixed_per_clip_bounds'].items()}").body[0]
        if names==['integer']:
            need(isinstance(node.value,ast.ListComp),'Unexpected base pose selection')
            self.hits['samples']+=1
            return ast.parse("integer=[r for r in rows if WINDOWS[slot][0]<=r['tick']<=WINDOWS[slot][1]]").body[0]
        if names==['ticks']:
            self.hits['comparisons']+=1
            return ast.parse("ticks=[r['tick'] for r in integer]").body[0]
        return self.generic_visit(node)

    def visit_For(self,node):
        if isinstance(node.target,ast.Name) and node.target.id=='slot' and isinstance(node.iter,ast.Name) and node.iter.id=='SLOTS':
            first=node.body[0]
            names=[x.id for x in first.targets if isinstance(x,ast.Name)] if isinstance(first,ast.Assign) else []
            if names==['allrows']:
                self.hits['bounds_loop']+=1;return None
            if names==['rows']:
                self.hits['render_loop']+=1;node.iter=ast.Name(id='WINDOWS',ctx=ast.Load())
        return self.generic_visit(node)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--study-root',type=Path,required=True);p.add_argument('--study-sha256',required=True)
    p.add_argument('--reference-preview',type=Path,required=True);p.add_argument('--reference-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--height',type=int,default=192)
    a=p.parse_args();need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    raw=BASE.read_bytes();need(sha(raw)==BASE_SHA,'Frozen V2 media helper differs')
    refdir=a.reference_preview.absolute().parent;outdir=a.output.absolute()
    need(outdir!=refdir and refdir not in outdir.parents and outdir not in refdir.parents,
         'Fresh focused output must be disjoint from original complete review')
    refraw=a.reference_preview.read_bytes();need(sha(refraw)==a.reference_sha256,'Actual full-review SHA differs')
    ref=json.loads(refraw)
    need(ref['schema']=='blitz-private-source-decoded-movement-review-v2' and ref['passed'] is True
         and all(ref['protections'].values()) and ref['study_sha256']==a.study_sha256,'Matching passed full review required')
    need(a.height==192,'Use the original192px complete-review camera/raster dimensions')
    need(ref['helpers']['scripts/blitz/render_movement_polish_v2.py']==BASE_SHA,'Full review has different renderer')
    own=sha(Path(__file__).read_bytes());tree=ast.parse(raw);adapter=Focus();tree=adapter.visit(tree)
    expected=dict(bounds=1,bounds_loop=1,render_loop=1,samples=1,comparisons=1,schema=1,count_name=2,duration_name=1)
    need(adapter.hits==expected,'Unexpected frozen renderer structure: '+repr(adapter.hits))
    ns=dict(__name__='_blitz_focused_quarter_private',__file__=str(BASE),FIXED_REFERENCE=ref,WINDOWS=WINDOWS)
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<focused-quarter-only>','exec'),ns)
    ns['HELPERS']=(*ns['HELPERS'],Path(__file__).absolute().relative_to(ROOT).as_posix())
    before=sys.argv
    try:
        sys.argv=[str(BASE),'--study-root',str(a.study_root),'--study-sha256',a.study_sha256,
                  '--output',str(a.output),'--height',str(a.height)]
        ns['main']()
    finally:sys.argv=before
    need(BASE.read_bytes()==raw and a.reference_preview.read_bytes()==refraw
         and sha(Path(__file__).read_bytes())==own,'Focused preview inputs changed')
    out=a.output/'preview.json';result=json.loads(out.read_bytes())
    need(result['fixed_per_clip_bounds']==ref['fixed_per_clip_bounds'],'Focused camera changed')
    need(result['focused_quarter_pose_tiles']==60,'Exact15quarter poses/source+decoded/two views required')
    result.update(reference_preview_sha256=a.reference_sha256,quarter_windows=WINDOWS,
        quarter_step_ticks=.25,quarter_review_slowdown=8,full_clip_and_source_unchanged=True,
        adapter_sha256=own,adapter_AST_matches=adapter.hits,
        limits=[*result['limits'],'Five labelled samples per one-tick window; GIF plays samples at30fps (8x slow before endpoint hold).'])
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=result['passed'],focused_quarter_pose_tiles=60,receipt_sha256=sha(out.read_bytes()))))


if __name__=='__main__':main()
