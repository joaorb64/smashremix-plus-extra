"""Replay all15 sealed R46 rectangle rejections and compare actual contexts.

No radius sweep, native run or source change. Branch descriptions are derived
from primary code and sealed operands; branch instruction execution was not
logged by the passive V5 observer.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as OWN

NEW_ACTOR='aed44f04015142f15c0e1449bfa2d681ce71d89dec6d5b6f92422c9c66a364f1'
OLD_ACTOR='35011ee76ad0ad53d2b7c901bd80a5f18f87b82b7466e5e2bde80c8a95704397'
OLD_CONTROL='bd81cba38e70077df9bff9377e793ba8b48e04093db01c2f980892134d4d82e7'
F=np.float32


def sha(raw):return hashlib.sha256(raw).hexdigest()


def vector(raw):return np.array(struct.unpack('>3f',bytes.fromhex(raw)),dtype=np.float32)


def point(raw,matrix,offset):
    p=vector(raw);out=[]
    for axis in range(3):
        # Primary800ED3C0: separate native MUL.S/ADD.S, left-associated.
        value=F(F(F(F(matrix[0,axis]*p[0])+F(matrix[1,axis]*p[1]))+F(matrix[2,axis]*p[2]))+matrix[3,axis])
        out.append(F(value-offset[axis]))
    return np.array(out,dtype=np.float32)


def outcode_xy(p,b):
    return (int(p[0]<-b[0])|int(p[0]>b[0])<<1|int(p[1]<-b[1])<<2|int(p[1]>b[1])<<3)


def outcode_z(p,b):return int(p[2]<-b[2])|int(p[2]>b[2])<<1


def rows(actor):
    by_id={e['id']:e for e in actor['events']};result=[]
    for e in actor['events']:
        if e['kind']!='rectangle':continue
        geometry=next(by_id[i]for i in reversed(e['ancestry'])if by_id[i]['kind']=='geometry')
        m=np.array(struct.unpack('>16f',bytes.fromhex(e['matrix'])),dtype=np.float32).reshape(4,4)
        off,ext,scale=(vector(e[k])for k in('offset','extent','scale'))
        radius=F(struct.unpack('>f',bytes.fromhex(e['radius_word'][2:]))[0])
        bounds=np.array([F(ext[i]+F(radius/scale[i]))for i in range(3)],dtype=np.float32)
        current,previous=point(e['current_position'],m,off),point(e['previous_position'],m,off)
        fail=[]
        for i,name in enumerate('xyz'):
            if current[i]<-bounds[i]:fail.append(name+'_lower')
            if current[i]>bounds[i]:fail.append(name+'_upper')
        if e['operation']==2:
            derived=not fail;branch='point short-circuit: '+(fail[0]if fail else'all_inside')
        else:
            OWN.need(e['operation']==3,'Unexpected rectangle operation')
            xy=outcode_xy(current,bounds)&outcode_xy(previous,bounds)
            z=outcode_z(current,bounds)&outcode_z(previous,bounds)
            derived=not(xy or z)
            branch=('segment XY common-outcode returnFALSE, primary723..725'if xy else
                'segment Z common-outcode returnFALSE, primary772..774'if z else'all_inside')
            OWN.need(xy or (not(outcode_xy(current,bounds)|outcode_xy(previous,bounds)) and z),
                'This receipt requires clipping; common-outcode replay cannot qualify it')
        OWN.need(int(derived)==e['result']==geometry['result'],'Derived primary path differs from native return')
        excess=(np.abs(current.astype(float))-ext.astype(float))*scale.astype(float)
        result.append(dict(event_id=e['id'],geometry_event_id=geometry['id'],tick=e['tick'],
            owner_clock=struct.unpack('>f',bytes.fromhex(e['owner_before']['clock'][2:]))[0],
            actual_operation=e['operation'],actual_native_radius=float(radius),hurt_joint=int.from_bytes(bytes.fromhex(geometry['hurt_bytes'])[4:8]),
            world_point=vector(e['current_position']).astype(float).tolist(),
            transformed_point=current.astype(float).tolist(),previous_transformed_point=previous.astype(float).tolist(),
            actual_segment_degenerate=bool(np.array_equal(current,previous)) if e['operation']==3 else None,
            extents=ext.astype(float).tolist(),scale=scale.astype(float).tolist(),expanded_bounds=bounds.astype(float).tolist(),
            axis_margins=(bounds-current.__abs__()).astype(float).tolist(),outside_axes=fail,
            actual_return=e['result'],derived_return=int(derived),derived_primary_rejection=branch,
            point_expanded_box_radius_lower_bound=max(0.,float(excess.max())),
            this_is_not_a_mesh_surface_distance_or_next_radius_recommendation=True))
    return result


def context(actor):
    roster=bytes.fromhex(actor['native_two_Man']['roster'])
    target=actor['native_two_Man']['actors'][1]
    frames=actor['frames'];active=next(x for x in frames if x['owner']['clock']=='0x41000000')
    return dict(actual_native_roster_stage_byte=roster[1],native_map_bounds=actor['native_stage']['map_bounds'],
        native_MapSpawn_target_opportunity=actor['native_two_Man']['constructor_opportunity'],
        observed_settling_rows=len(actor['native_settling']),
        constructor_target_descriptor_RAW=target['descriptor'],
        first_active_frame=active,first_active_relative_target_root=(vector(active['target']['position'])-vector(active['owner']['position'])).astype(float).tolist())


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--research',type=Path,required=True);p.add_argument('--old-control',type=Path,required=True)
    p.add_argument('--primary',type=Path,default=ROOT/'artifacts/bomberman/research/native/gmcollision.c')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    research_raw=a.research.read_bytes();research=json.loads(research_raw)
    new_path=a.research.parent/'actor.json';new_raw=new_path.read_bytes();new=json.loads(new_raw)
    old_control_raw=a.old_control.read_bytes();old_control=json.loads(old_control_raw)
    old_path=a.old_control.parent/'actor.json';old_raw=old_path.read_bytes();old=json.loads(old_raw)
    OWN.need(sha(new_raw)==NEW_ACTOR==research['actor_sha256']and research['passed']is False
        and sha(old_raw)==OLD_ACTOR==old_control['actor_sha256']and sha(old_control_raw)==OLD_CONTROL,
        'Exact actual research/prior diagnostic subjects required')
    primary=a.primary.read_bytes();text=primary.decode()
    for evidence in('center.x = size->x + (radius / scale->x);','if (opkind == 2)',
        'if (flags_sp78 & flags_sp6C)','product.x = ((mtx[0][0] * vec->x)'):
        OWN.need(evidence in text,'Cached primary rectangle/affine contract differs')
    current,prior=rows(new),rows(old)
    OWN.need(len(current)==15 and all(x['actual_native_radius']==46 for x in current)
        and len(prior)==15 and all(x['actual_native_radius']==30 for x in prior),'Actual fifteen radius receipts differ')
    OWN.need(all(all(v>0 for v in x['scale']) for x in current)
        and all(x['actual_segment_degenerate'] for x in current if x['actual_operation']==3),
        'Smaller-radius subset argument needs positive scales and degenerate actual segments')
    new_context,old_context=context(new),context(old)
    mismatch={k:dict(old=old_context[k],new=new_context[k])for k in(
        'actual_native_roster_stage_byte','native_map_bounds','native_MapSpawn_target_opportunity','observed_settling_rows')
        if new_context[k]!=old_context[k]}
    result=dict(schema='bomberman-owned46-all15-primary-rectangle-rejection-audit-v1',passed=True,
        actual_R46_native_capture_passed=False,research_sha256=sha(research_raw),new_actor_sha256=NEW_ACTOR,
        old_control_sha256=OLD_CONTROL,old_actor_sha256=OLD_ACTOR,primary_sha256=sha(primary),
        actual_context_mismatches=mismatch,current_context=new_context,prior_context=old_context,
        all15_primary_return_replays_exact=True,R46_rows=current,prior_R30_rows=prior,
        prior_minimum_frozen_point_lower_bound=min(x['point_expanded_box_radius_lower_bound']for x in prior),
        current_minimum_frozen_point_lower_bound=min(x['point_expanded_box_radius_lower_bound']for x in current),
        conclusion='The45.322 proxy belongs to stage0/offset120/settle3. The actual R46 trial uses stage6/offset32/settle64 and different native points/matrices; it consistently rejects.',
        primary_semantics='op2 is exactly an axis-expanded-box point test; op3 is segment clipping. No Euclidean sphere/corner stage in this rectangle function.',
        native_branch_execution_logged=False,branch_labels_are_primary_derived=True,
        current_fixed_operand_R30_rejection_follows_positive_scale_subset=True,
        R30_full_native_control_executed=False,
        source_or_radius_or_native_modified=False,new_radius_or_source_recipe_selected=False,
        helper_sha256=sha(Path(__file__).read_bytes()))
    OWN.need(not a.output.exists(),'Fresh rejection audit required');a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('xb')as stream:stream.write(OWN.encode(result))
    print(json.dumps(dict(passed=True,rows=15,old_context_lower_bound=result['prior_minimum_frozen_point_lower_bound'],
        current_context_lower_bound=result['current_minimum_frozen_point_lower_bound'])))


if __name__=='__main__':main()
