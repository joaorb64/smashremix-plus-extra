"""Read-only source-head socket transfer to the actual flags8 body3 program.

One socket/direction is derived from actual source0 and held for all578 source
quarters. Compensation is the actual encoded group3 placement, not a new fit.
No native pose, packet, callback, effect, weapon or source file is written.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import time
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.godzilla import audit_atomic_float32_bytes_v1 as B

P,A,C=B.P,B.A,B.C


def unit(value):
    length=float(np.linalg.norm(value));P.need(length>0 and math.isfinite(length),'Finite nonzero measured muzzle direction')
    return value/length


def measure(ready):
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for path,h in ready[group].items():P.need(P.sha(ROOT/path)==h,'Frozen muzzle/marker input changed: '+path)
    encoded=B.encoded_subjects(ready);source=ready['actual_source4_prerequisites']
    author=P.read(ROOT/source['author']['path']);audit=P.read(ROOT/source['source578']['path'])
    P.need(author['source_Actions']==4 and author['source_fps']==60 and audit['pass_source_only']
           and len(audit['rows'])==578 and len(audit['joins'])==4 and len(audit['holds'])==50,
           'Actual source4/source578; no inherited reference animation is a muzzle authority')
    muzzle=author['actual_source_muzzle']
    P.need(muzzle['parent']=='Bip01_Head' and (muzzle['upper_lip_vertex'],muzzle['lower_lip_vertex'])==(161,180)
           and muzzle['attached_socket_is_proposal_not_native_effect'],
           'Exact original measured head-local socket; never a donor mouth offset')
    with np.load(ROOT/source['transport_npz']['path'],allow_pickle=False) as archive:
        target=archive['native_target_world']
    P.need(target.shape==(578,28,4,4),'Actual whole-owner source578 target reference')
    proof=P.read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json')['candidate']
    own=P.MF.load(proof['main'],proof['character'],main_int_head=proof['main_internal_head'],
                  main_ext_head=proof['main_external_head'],char_int_head=proof['character_internal_head'])
    joints=own.details['hi']['joints'][:28]
    P.need(joints[3].parent==2 and joints[2].parent==1 and 3 in C.PROGRAMS,'Actual neck/head group3 ancestry/program')
    first=audit['rows'][0];P.need(first['slot']=='GROUND' and first['tick']==0.,'Socket is fixed once from actual GROUND0')
    point=np.asarray(first['muzzle_world'],float)/2.5
    ideal_local=(np.linalg.inv(target[0,3])@[*point,1])[:3]
    direction_local=np.linalg.inv(target[0,3,:3,:3])@unit(np.asarray(first['muzzle_direction_native'],float))
    bias=np.asarray(encoded['fixed_half_centroid_model']['3'],float)
    local=np.asarray(ideal_local-bias,np.float32).astype(float)
    direction=np.asarray(direction_local,np.float32).astype(float)
    P.need(local.shape==direction.shape==(3,) and np.isfinite(local).all() and np.isfinite(direction).all(),
           'Finite source-derived native local Float32 arguments')
    rows=[];violations=[]
    for clip,slot in enumerate(('GROUND','AIR')):
        record=encoded['packets'][slot];path=ROOT/record['path'];P.need(P.sha(path)==record['sha256'],'Actual byte stream changed')
        poses,keys,array=B.decode(path.read_bytes(),record['internal_head'],P.FT.joint_order(own,8),joints)
        for q in range(289):
            at=clip*289+q;source_row=audit['rows'][at]
            P.need(source_row['slot']==slot and source_row['tick']==q/4,'Exact source quarter correspondence')
            matrix=np.asarray(A.worlds(poses[q],joints))[3]
            got=2.5*(matrix[:3,:3]@local+matrix[:3,3]);wanted=np.asarray(source_row['muzzle_world'],float)
            ideal=2.5*(target[at,3,:3,:3]@ideal_local+target[at,3,:3,3])
            got_direction=unit(matrix[:3,:3]@direction)
            wanted_direction=unit(np.asarray(source_row['muzzle_direction_native'],float))
            angular=math.acos(max(-1.,min(1.,float(np.dot(got_direction,wanted_direction)))))
            actual_local=(np.linalg.inv(target[at,3])@[*list(wanted/2.5),1])[:3]
            row=dict(slot=slot,tick=q/4,decoded_muzzle_world=got.tolist(),source_muzzle_world=wanted.tolist(),
                world_position_error=float(np.linalg.norm(got-wanted)),ideal_target_rigid_socket_error=float(np.linalg.norm(ideal-wanted)),
                source_socket_reference_local_variation=float(np.abs(actual_local-ideal_local).max()),
                direction_angle_radians_diagnostic=angular,decoded_direction=got_direction.tolist(),
                source_direction=wanted_direction.tolist(),is_proposed_fire_window=24<=q/4<48)
            rows.append(row)
            if row['world_position_error']>2:violations.append(row)
    P.need(len(rows)==578,'Both complete289-quarter source/body socket domains')
    return dict(schema='godzilla-source4-actual-byte578-muzzle-transfer-measurement-v1',measurements_completed=True,
        pass_existing_world2_position_bound=not violations,rows=rows,violations=violations,
        measured_source_lip_vertices=[161,180],actual_source_parent='Bip01_Head',native_group_body=3,native_game_joint=7,
        render_alias_game34_is_not_a_socket_authority=True,ideal_uncompensated_group3_local=ideal_local.tolist(),
        actual_encoded_group3_half_centroid=bias.tolist(),native_point_argument_Float32=local.tolist(),
        native_direction_argument_Float32=direction.tolist(),
        point_argument_words=[f'{struct.unpack(">I",struct.pack(">f",float(v)))[0]:08X}' for v in local],
        direction_argument_words=[f'{struct.unpack(">I",struct.pack(">f",float(v)))[0]:08X}' for v in direction],
        maximum_position_world=max(r['world_position_error'] for r in rows),
        maximum_ideal_rigid_reference_error=max(r['ideal_target_rigid_socket_error'] for r in rows),
        maximum_direction_angle_radians_diagnostic=max(r['direction_angle_radians_diagnostic'] for r in rows),
        maximum_source_local_socket_variation=max(r['source_socket_reference_local_variation'] for r in rows),
        actual_source_author_sha256=source['author']['sha256'],actual_source578_sha256=source['source578']['sha256'],
        actual_encoding_sha256=ready['actual_float32_encoded_subjects']['encoding_report']['sha256'],
        proposed_fire_ticks=[24,48],finite_end=72,fps=60,
        native_muzzle_Size_facing_parser_callback_projectile_File_or_GPU_accepted=None,
        source_Main_model_profile_old156_packets_or_scene_written=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--readiness-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1' and P.sha(a.readiness)==a.readiness_sha256,'Exact sole root lease/readiness')
    out=a.output_dir.resolve();P.need(not out.exists() and ROOT/'artifacts' in out.parents,'Fresh external measurement output');out.mkdir(parents=True)
    start=time.monotonic();r=dict(schema='godzilla-source4-actual-byte578-muzzle-transfer-measurement-v1',measurements_completed=False)
    try:r=measure(P.read(a.readiness));r['helper_sha256']=P.sha(__file__)
    except BaseException:r['exception']=traceback.format_exc();raise
    finally:
        r['elapsed_seconds']=time.monotonic()-start
        (out/'muzzle-transfer578.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    P.need(r['pass_existing_world2_position_bound'],'Declared fixed source socket fails existing world2; no native adoption')


if __name__=='__main__':main()
