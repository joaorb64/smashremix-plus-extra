"""Blender-only complete83 export of the exact owned92 scene, with history guards."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import author_movement_polish_v3 as H
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import RIG_NAME


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','donor-dir','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package=O.chain(a.source_package)
    subject=O.guard(package);data=subject['profile'];out=O.chain(a.output)
    O.need(not out.exists(),'Fresh Blender export output required')
    O.need(O.sha((ROOT/'scripts/blitz/author_movement_polish_v3.py').read_bytes())==
           '5670ac57363b93062d5b36f2e7341bf94d9108b77226de7a04605774d282e71c',
           'Exact Action/asset/control record implementation required')
    O.need(Path(bpy.data.filepath).absolute()==(package/'blitz.blend').absolute()
           and O.sha(Path(bpy.data.filepath).read_bytes())==O.SCENE_SHA,'Open exact owned saved92 scene required')
    rig=bpy.data.objects[RIG_NAME];control=H.context(rig)
    records={x.name:H.action_record(x) for x in bpy.data.actions}
    original=data['original86_Action_records'];new_names={b['action'] for b in data['active_six_bindings'].values()}
    O.need(set(records)==set(original)|new_names and len(records)==92,'Exact original86 plus named six Actions required')
    O.need(all(O.canonical(records[n])==O.canonical(r) for n,r in original.items()),'An original Action changed')
    O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Complete saved source assets differ')
    before=O.inventory(package);out.mkdir(parents=True)
    report=dict(schema='blitz-owned92-fresh83-Blender-export-v1',passed=False,
        source_profile_sha256=subject['profile_sha256'],source_scene_sha256=O.SCENE_SHA,
        original86_exact=True,Action_count=92,source_saved=False)
    try:
        H.export(package/'profile.json',a.donor_dir,out/'generated')
        H.restore(rig,control)
        after={x.name:H.action_record(x) for x in bpy.data.actions}
        O.need(O.canonical(after)==O.canonical(records),'Complete92 Action records changed during export')
        O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Export changed full source assets/control')
        eraw=(out/'generated/report.json').read_bytes();export=json.loads(eraw)
        actual={n:O.sha((out/'generated'/n).read_bytes()) for n in export['files']}
        O.need(actual==data['generated83_RAW_sha256'],'Fresh complete83 differs from authenticated matched set')
        report.update(passed=True,all83_fresh_RAW_exact=True,generated_files=actual,
            actual_export_report_sha256=O.sha(eraw),all92_after_exact=True,source_assets_after_exact=True)
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        report['source_payloads_unchanged']=O.inventory(package)==before
        report['passed']=report['passed'] and report['source_payloads_unchanged']
        (out/'scene-export.json').write_bytes(O.canonical(report)+b'\n')
        O.need(report['source_payloads_unchanged'],'Owned source bytes changed')


if __name__=='__main__':main()
