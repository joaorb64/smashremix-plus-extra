"""Bounded real-package route/override controls; no donor, Blender or install."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts import subzero_pipeline as PIPE
from scripts.subzero import ground_compact_public_contract_v1 as P

OVERRIDES=('create_if_missing','source_candidate','install_staged','author_ice_shot','replace_ice_shot','grab_runtime','motion_audit','air_evidence','taunt_evidence','menu_evidence')

def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('public104','public102','public97','private104','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve()
    if out.exists()or not out.is_relative_to(ROOT/'artifacts/subzero'):
        raise ValueError('Fresh own route-control output required')
    packages={n:getattr(args,n).resolve()for n in ('public104','public102','public97','private104')}
    if any(out.is_relative_to(p)or p.is_relative_to(out)for p in packages.values()):
        raise ValueError('Controls must not overlap their real subjects')
    before={n:P.C.inventory(p)for n,p in packages.items()}
    code=Path(PIPE.__file__).read_bytes();baseline=subprocess.check_output(['git','show','1413bf07:scripts/subzero_pipeline.py'],cwd=ROOT)
    old=ast.parse(baseline);current=ast.parse(code)
    functions={n.name:n for n in current.body if isinstance(n,ast.FunctionDef)}
    assert all(ast.dump(n,include_attributes=False)==ast.dump(functions[n.name],include_attributes=False)for n in old.body if isinstance(n,ast.FunctionDef)and n.name!='main')
    out.mkdir(parents=True);rows=[]
    def options(**kw):return SimpleNamespace(**{**dict.fromkeys(OVERRIDES,False),**kw})
    def check(name,fn,want):
        try:got=fn()
        except ValueError as error:
            if want!='refuse':raise
            rows.append(dict(case=name,refused=True,error=str(error)));return
        if want=='refuse' or got is not want:raise AssertionError(name+': '+repr(got))
        rows.append(dict(case=name,result=got))
    check('real_public104',lambda:PIPE.ground_compact_preflight(options(),packages['public104']),True)
    check('real_public102_new_false',lambda:PIPE.ground_compact_preflight(options(),packages['public102']),False)
    check('real_public102_entry_true',lambda:PIPE.entry_low_ready_preflight(options(),packages['public102']),True)
    check('real_public97_new_false',lambda:PIPE.ground_compact_preflight(options(),packages['public97']),False)
    check('real_public97_entry_false',lambda:PIPE.entry_low_ready_preflight(options(),packages['public97']),False)
    prior=PIPE.PACKAGE
    try:
        PIPE.PACKAGE=packages['public97']
        check('real_public97_original_RUN_true',lambda:PIPE.run_articulated_preflight(options()),True)
    finally:PIPE.PACKAGE=prior
    check('real_private104_refused',lambda:PIPE.ground_compact_preflight(options(),packages['private104']),'refuse')
    for field in OVERRIDES:
        check('override_'+field,lambda field=field:PIPE.ground_compact_preflight(options(**{field:True}),packages['public104']),'refuse')
    copy=out/'metadata-negative104';shutil.copytree(packages['public104'],copy)
    manifest=copy/'export-manifest.json';original=manifest.read_bytes();value=json.loads(original)
    for name,change in [('missing_public_marker',lambda v:v.pop(P.MARKER)),('bad_public_marker',lambda v:v.update({P.MARKER:{}})),('stale_compact_review',lambda v:v[P.MARKER].update(root_review_RAW=v[P.MARKER]['root_review_RAW']+' '))]:
        mutated=json.loads(original);change(mutated);manifest.write_bytes(P.C.encode(mutated))
        check(name,lambda:PIPE.ground_compact_preflight(options(),copy),'refuse')
    manifest.write_bytes(original)
    assert all(P.C.inventory(p)==before[n]for n,p in packages.items())
    assert Path(PIPE.__file__).read_bytes()==code
    report=dict(schema='subzero-ground104-real-dispatch-controls-v1',passed=True,cases=rows,
        pipeline_sha256=hashlib.sha256(code).hexdigest(),legacy_function_AST_exact=True,
        input_packages_RAW_exact=True,donor_Blender_export_install_executed=False)
    (out/'controls.json').write_bytes(P.C.encode(report))
    print(json.dumps(dict(passed=True,cases=len(rows),sha256=P.C.sha(out/'controls.json'))))

if __name__=='__main__':main()
