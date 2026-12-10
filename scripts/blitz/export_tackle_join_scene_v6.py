"""Blender-only repeat of the true private94 scene and complete83 output set."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import tackle_join_source_v6 as T
from scripts.blitz import author_movement_polish_v3 as H


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','donor-dir','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--profile-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=O.chain(a.source_package)
    subject=T.guard(source,a.profile_sha256);data=subject['profile'];out=O.chain(a.output)
    O.need(not out.exists() and source not in out.parents and out not in source.parents,'Fresh disjoint94 repeat output required')
    O.need(O.sha((ROOT/'scripts/blitz/author_movement_polish_v3.py').read_bytes())==
           '5670ac57363b93062d5b36f2e7341bf94d9108b77226de7a04605774d282e71c','Exact source record/export helpers required')
    O.need(Path(bpy.data.filepath).absolute()==(source/'blitz.blend').absolute(),'Open actual94 scene required')
    rig=bpy.data.objects['HumanoidRig'];control=H.context(rig)
    records={x.name:H.action_record(x) for x in bpy.data.actions}
    expected={**data['old92_Action_records'],**data['new_Action_records']}
    O.need(len(records)==94 and H.canonical(records)==H.canonical(expected),'Complete actual94 Action records differ')
    O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Full private94 source assets differ')
    out.mkdir(parents=True);report=dict(schema='blitz-private94-supported-fresh83-scene-repeat-v6',passed=False,
        actual94_source_role=T.SCHEMA,profile_sha256=subject['profile_sha256'],old92_and_new2_records_exact=True,
        source_saved=False,native_or_GPU_or_gameplay_accepted=False)
    try:
        e=H.export(source/'profile.json',a.donor_dir,out/'generated');H.restore(rig,control)
        O.need({n:r['sha256'] for n,r in e['files'].items()}==data['generated83_SHA256'],'Fresh complete83 differs')
        O.need(H.canonical({x.name:H.action_record(x) for x in bpy.data.actions})==H.canonical(records)
               and O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Export changed actual94 records/assets')
        report.update(passed=True,all83_fresh_RAW_exact=True)
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        report['source_unchanged']=O.inventory(source)==subject['inventory']
        report['passed']=report['passed'] and report['source_unchanged']
        (out/'scene-repeat.json').write_bytes(O.canonical(report)+b'\n')
        O.need(report['source_unchanged'],'Private94 input changed')


if __name__=='__main__':main()
