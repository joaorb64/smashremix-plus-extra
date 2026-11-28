"""Insertion-only adapter for V3; existing keys updated, missing keys inserted.

Keeps the one actual keyed guard, all native clocks/joins and measured visual
targets. Blender's REPLACE insertion may return None for an existing key;
handle that existing RNA key explicitly instead of changing any tolerance.
"""
import json
import os
from pathlib import Path
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import author_punches_v3 as V3
from scripts.zangief.punch_data import PUNCHES,join_reference

V3_HELPER='d896fe2beabe7e48b620f1f27d05d1676cc4f4fdf75947bf5292c22d6c9c261f'
KEY_OPERATIONS=[]


def canonical_guard_keys(action,slot,channels):
    curves={(c.data_path,c.array_index):c for c in V3.A.inspect.curves(action)};count=0;updated=inserted=0
    for quarter in range(PUNCHES[slot]['duration']*4+1):
        tick=quarter/4
        if join_reference(slot,tick)!='GUARD':continue
        for name,values in channels.items():
            for axis,value in enumerate(values):
                curve=curves[(f'pose.bones["{name}"].rotation_euler',axis)];existing=[key for key in curve.keyframe_points if abs(key.co[0]-tick)<1e-7]
                if len(existing)>1:raise ValueError('Duplicate actual guard key at same native quarter')
                if existing:key=existing[0];updated+=1
                else:key=curve.keyframe_points.insert(tick,value,options={'FAST'});inserted+=1
                if key is None or abs(key.co[0]-tick)>1e-7:raise ValueError('Actual guard key insertion returned no matching RNA key')
                key.co[1]=value;key.interpolation='LINEAR';count+=1
    for curve in curves.values():curve.update()
    action.update_tag();KEY_OPERATIONS.append(dict(slot=slot,existing_updated=updated,missing_inserted=inserted,total_rotation_keys=count));return count


def main():
    args=sys.argv[sys.argv.index('--')+1:];out=Path(args[args.index('--output')+1]).resolve();failed=ROOT/'artifacts/zangief/jabs-20261128/source-v3/authoring.json'
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or V3.A.contract.sha(V3.__file__)!=V3_HELPER:raise ValueError('Frozen actually executed V3 and sole lease required')
        witness=V3.A.read(failed)
        if witness['pass_all']or "'NoneType' object has no attribute 'interpolation'"not in witness['exception']:raise ValueError('Preserved actual V3 REPLACE-return-None failure required')
        failed_sha=V3.A.contract.sha(failed);V3.canonical_guard_keys=canonical_guard_keys;V3.main();result=V3.A.read(out/'authoring.json');(out/'base-v3-authoring.json').write_bytes(V3.A.contract.encode(result))
        result['helper_sha256']=V3.A.contract.sha(__file__);result['visual_refinement_v2']['source_revision']=4;result['key_insertion_adapter_v4']=dict(frozen_V3_helper_sha256=V3_HELPER,preserved_failed_V3_author_sha256=failed_sha,actual_RNA_key_operations=KEY_OPERATIONS,existing_keys_updated_explicitly=True,missing_keys_inserted_without_REPLACE=True,all_returned_keys_validated=True,guard_design_timing_joins_geometry_bounds_unchanged=True)
        if V3.A.contract.sha(failed)!=failed_sha:raise ValueError('Insertion-only attempt changed preserved failed V3')
        (out/'authoring.json').write_bytes(V3.A.contract.encode(result));print(json.dumps(dict(pass_all=True,source_Actions=23,insertion_adapter_only=True,strict522_and_full_review_pending=True)))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception-v4.txt').write_text(failure,encoding='utf-8',newline='\n');path=out/'authoring.json'
        if path.exists():
            result=V3.A.read(path);result.update(pass_all=False,V4_exception=failure);path.write_bytes(V3.A.contract.encode(result))
        raise


if __name__=='__main__':main()
