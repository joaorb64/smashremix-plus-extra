"""Small host math controls; not a source/actor/native qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import render_owned_grab_step58_preview_v1 as R
from scripts.bomberman import analyze_owned_grab46_visible_surface_v1 as D


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    paths=(Path(__file__),Path(R.__file__),Path(D.__file__));before={str(p):p.read_bytes()for p in paths};rows=[]
    origin=np.arange(286,dtype=float)[:,None,None]*np.array([[[10.,0.,0.]]])
    tri=origin+np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]]);owners=np.arange(286)%25
    exact=R.correspondence(tri,owners,tri[:,[2,0,1]],owners)
    assert exact['full286_triangle_bijection']is True and exact['max_vertex_transport']==0
    rows.append(dict(control='all286 triangle winding/order permutations',passed=True))
    offset=np.array([.1,-.2,.3]);shifted=R.correspondence(tri+offset,owners,tri,owners)
    assert abs(shifted['max_vertex_transport']-float(np.linalg.norm(offset)))<1e-10
    rows.append(dict(control='known full286 rigid translation distance',passed=True))
    for name,source,so,native,no in(
        ('out_of_bound_vertex',tri+np.array([0.,0.,3.]),owners,tri,owners),
        ('wrong_owner_domain',tri,owners,tri,np.where(np.arange(286)==0,24,owners))):
        try:R.correspondence(source,so,native,no)
        except ValueError:rows.append(dict(control=name,passed=True))
        else:raise AssertionError('Negative rigid-geometry control accepted: '+name)
    triangle=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
    for point,expected,distance in((np.array([.25,.25,2.]),np.array([.25,.25,0.]),2.),
        (np.array([2.,2.,0.]),np.array([.5,.5,0.]),float(np.sqrt(4.5)))):
        actual,d=D.closest_triangle(point,triangle);assert np.max(abs(actual-expected))<1e-12 and abs(d-distance)<1e-12
        rows.append(dict(control='independent known point/triangle solution',passed=True))
    assert all(Path(p).read_bytes()==raw for p,raw in before.items())and not a.output.exists()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    report=dict(schema='bomberman-step58-preview-host-math-controls-v1',passed=True,controls=rows,
        helper_SHA256={p:hashlib.sha256(raw).hexdigest()for p,raw in before.items()},
        source_or_native_or_actor_qualified=False)
    with a.output.open('xb')as f:f.write(R.OWN.encode(report))
    print(json.dumps(dict(passed=True,controls=len(rows))))


if __name__=='__main__':main()
