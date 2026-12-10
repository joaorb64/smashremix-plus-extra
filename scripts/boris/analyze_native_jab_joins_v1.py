"""Light actual-receipt analysis; no extra native run or pose authoring.

Joint origins are ideal float64 actor-local hierarchy reconstructions from the
recorded native DObj local TRS, in unscaled model units. They are not native
gmCollision/F32 world positions, pixels, or an aesthetic acceptance threshold.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import numpy as np
from scripts.boris.inspect_current_pose_joins_v1 import local,sha,inventory


def need(ok,message):
    if not ok:raise ValueError(message)


def origins(state,profile):
    rows=state['body'];need([r['source_joint'] for r in rows]==list(range(25)), 'Exact observed25 body domain required')
    matrices=[]
    for i,row in enumerate(rows):
        m=local(row['TRS']);parent=profile['joints'][i]['parent']
        matrices.append(m if parent is None else matrices[parent]@m)
    return np.array([m[:3,3] for m in matrices])


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('report','package','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();report=json.loads(a.report.read_bytes());before=inventory(a.package)
    need(report['passed'] is True and report['mode']=='chain'
         and report['protections']['all_inputs_unchanged'] is True, 'Actual completed two-facing chained-jab receipt required')
    need(before==report['source129_RAW'],'Actual report source129 differs')
    profile=json.loads((a.package/'profile.json').read_bytes());out=a.output.absolute()
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris')
         and not out.is_relative_to(a.package.absolute()),'Fresh disjoint Boris report path required')
    contexts=report['contexts'];need([(c['facing'],c['scenario']) for c in contexts]==
         [(-1,'single'),(-1,'chain'),(1,'single'),(1,'chain')],'Exact bounded context order required')
    joins=[]
    for c in contexts:
        if c['scenario']!='chain':continue
        need(c['passed'] is True and c['status_order']==[10,0xBE,0xBF,0xDC,10], 'Complete actual chain order required')
        for event in c['events']:
            if event['kind']!='SetStatus' or event['after']['status'] not in (0xBF,0xDC):continue
            need(event['returned'] is True,'Actual matching SetStatus return required')
            x,y=origins(event['before'],profile),origins(event['after'],profile)
            delta=y-x;length=np.linalg.norm(delta,axis=1);worst=int(np.argmax(length))
            comparison=event['after_packet_comparison']
            need(comparison['comparison_available'] is True,'Loaded actual DObj clock comparison unavailable')
            joins.append(dict(facing=c['facing'],iteration=event['iteration'],caller_PC=event['return_pc']-8,
                real_return_PC=event['return_pc'],before_status=event['before']['status'],after_status=event['after']['status'],
                before_native_clock=event['before']['clock'],loaded_native_clock=event['after']['clock'],
                before_DObj_clocks=[r['anim_frame'] for r in event['before']['body']],
                loaded_DObj_clocks=[r['anim_frame'] for r in event['after']['body']],
                actual_loaded_packet_local_TRS_error=comparison['maximum_local_TRS_error'],
                joint_origin_deltas=[list(map(float,row)) for row in delta],
                maximum_joint_origin_delta=float(length[worst]),maximum_joint=profile['joints'][worst]['name'],
                pelvis_vertical_delta=float(delta[1,1]),hands={profile['joints'][i]['name']:float(length[i]) for i in (6,12)},
                original_low_contact_or_timing_change_approved=False))
    need(len(joins)==4,'Both two-transition chains required')
    need(inventory(a.package)==before,'Read-only source inputs changed')
    result=dict(schema='boris-actual-native-jab-join-actor-local-analysis-v1',passed=True,
        native_receipt_sha256=sha(a.report),ROM_sha256=report['ROM_sha256'],symbols_sha256=report['symbols_sha256'],
        helper_sha256=sha(Path(__file__)),hierarchy_math_helper_sha256=sha(ROOT/'scripts/boris/inspect_current_pose_joins_v1.py'),
        units='Ideal actor-local hierarchy from actual native localTRS, unscaled model units; no TopN/world Size applied',
        transitions=joins,new_native_execution_or_source_change=False,
        aesthetic_approval_or_native_worldpoint_or_GPU_claim=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as stream:stream.write((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out),sha256=sha(out),transitions=len(joins))))


if __name__=='__main__':main()
