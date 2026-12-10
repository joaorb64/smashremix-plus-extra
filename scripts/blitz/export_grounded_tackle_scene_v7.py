"""Closed actual93 scene -> fresh normal83; no historical artifact input."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import grounded_tackle_source_v7 as T
from scripts.blitz import author_movement_polish_v3 as H


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','donor-dir','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--profile-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=O.chain(a.source_package);out=O.chain(a.output)
    subject=T.guard(source,a.profile_sha256);data=subject['profile'];own=Path(__file__).read_bytes()
    O.need(not out.exists() and source not in out.parents and out not in source.parents,'Fresh disjoint93 repeat output required')
    O.need(Path(bpy.data.filepath).absolute()==(source/'blitz.blend').absolute(),'Open actual93 owned scene required')
    O.need(O.sha((ROOT/'scripts/blitz/author_movement_polish_v3.py').read_bytes())==
        '5670ac57363b93062d5b36f2e7341bf94d9108b77226de7a04605774d282e71c','Frozen source record/export primitives differ')
    rig=bpy.data.objects['HumanoidRig'];control=H.context(rig)
    records={x.name:H.action_record(x) for x in bpy.data.actions}
    expected={**data['old92_Action_records'],**data['new_Action_records']}
    O.need(len(records)==93 and H.canonical(records)==H.canonical(expected),'Complete old92 + Ground-only93 records differ')
    O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Full actual93 source assets differ')
    out.mkdir(parents=True)
    report=dict(schema='blitz-private-Ground-only93-closed-fresh83-scene-repeat-v7',passed=False,
        actual_source_role=T.SCHEMA,profile_sha256=subject['profile_sha256'],old92_and_new1_records_exact=True,
        source_saved=False,historical_study_artifacts_read=False,native_or_GPU_or_gameplay_accepted=False)
    try:
        fresh=H.export(source/'profile.json',a.donor_dir,out/'generated');H.restore(rig,control)
        O.need({n:r['sha256'] for n,r in fresh['files'].items()}==data['generated83_SHA256'],'Fresh normal83 outputs differ')
        O.need(H.canonical({x.name:H.action_record(x) for x in bpy.data.actions})==H.canonical(records) and
            O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Fresh export altered actual93 records/assets')
        report.update(passed=True,all83_fresh_RAW_exact=True,current_exporter_report=str(out/'generated/report.json'),
            current_exporter_report_sha256=O.sha((out/'generated/report.json').read_bytes()),current_generated83=fresh['files'])
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        H.restore(rig,control)
        checks=dict(source_unchanged=O.inventory(source)==subject['inventory'],own_helper_unchanged=Path(__file__).read_bytes()==own,
            all93_Action_records_unchanged=H.canonical({x.name:H.action_record(x) for x in bpy.data.actions})==H.canonical(records),
            complete_assets_control_unchanged=O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA)
        report.update(protections=checks,passed=report['passed'] and all(checks.values()))
        (out/'scene-repeat.json').write_bytes(O.canonical(report)+b'\n');O.need(all(checks.values()),'Protected actual93 source/control changed')


if __name__=='__main__':main()
