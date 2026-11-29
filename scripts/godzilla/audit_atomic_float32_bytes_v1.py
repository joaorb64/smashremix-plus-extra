"""Independent actual flags8 bytes versus source578, scalar words and holds.

The encoder is not imported. All source-target geometry and original bounds
remain independent of the unencoded oracle and current16 negative receipts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.godzilla import encode_atomic_coherent_packets_v1 as P
from scripts.godzilla import audit_atomic_codec_bytes_v2 as A
from scripts.godzilla import forecast_atomic_translation_compensation_v1 as C
from scripts.godzilla.motion_samples import sample32


def encoded_subjects(ready):
    P.prerequisites(ready)
    records = {}
    for name in ('encoding_report', 'encoding_root'):
        item = ready['actual_float32_encoded_subjects'][name]
        P.need(isinstance(item, dict) and isinstance(item.get('path'), str) and isinstance(item.get('sha256'), str),
               'Actual new Float32 encoding/root remains held: '+name)
        P.need(P.sha(ROOT/item['path']) == item['sha256'], 'Actual new byte subject changed: '+name)
        records[name] = P.read(ROOT/item['path'])
    encoded, review = records['encoding_report'], records['encoding_root']
    P.need(encoded['schema'] == 'godzilla-source4-half-centroid-float32-encoding-v1' and encoded['encoding_completed']
           and encoded['candidate_flags'] == 8 and encoded['actual_pointer_count'] == 30
           and encoded['logical_duration'] == 72 and encoded['source_fps'] == 60
           and set(encoded['packets']) == {'GROUND', 'AIR'}
           and encoded['actual_source_author_sha256'] == ready['actual_source4_prerequisites']['author']['sha256']
           and encoded['actual_source578_sha256'] == ready['actual_source4_prerequisites']['source578']['sha256']
           and encoded['actual_half_forecast_sha256'] == ready['actual_float32_trial_subjects']['half_forecast']['sha256']
           and encoded['actual_zero_sign_review_sha256'] == ready['actual_float32_trial_subjects']['signed_zero_review']['sha256']
           and encoded['actual_trial_root_sha256'] == ready['actual_float32_trial_subjects']['trial_root']['sha256']
           and encoded['exact_zero_only_canonicalization_in_explicit_programs'],
           'Actual separately encoded flags8 finite72 subject required')
    P.need(review['actual_Float32_encoding_sha256'] == ready['actual_float32_encoded_subjects']['encoding_report']['sha256']
           and review['accepted_for_independent_flags8_byte578_audit_only'],
           'Actual root review permits only independent new-byte578 audit')
    return encoded


def stream_keys(data, start, limit):
    """Bounded exact existing MA full-key grammar; no ignored commands/loops."""
    cursor = start; flags = 0x3F7
    P.need(P.MF.u32(data, cursor) == (11 << 25 | flags << 15), 'Actual Float32 initial STEP-all(0)')
    cursor += 4; keys = [list(struct.unpack_from('>9f', data, cursor))]; cursor += 36
    for tick in range(72):
        P.need(P.MF.u32(data, cursor) == (4 << 25 | flags << 15 | 1), 'Actual Float32 LINEAR-all(1), no changed rate grammar')
        cursor += 4; keys.append(list(struct.unpack_from('>9f', data, cursor))); cursor += 36
        P.need(P.MF.u32(data, cursor) == (2 << 25 | 1), 'Actual one-source-tick WAIT required')
        cursor += 4
    P.need(P.MF.u32(data, cursor) == 0, 'Actual finite END after source72')
    cursor += 4
    P.need(cursor <= limit and limit-cursor <= 3 and not any(data[cursor:limit]), 'No unknown bytes/control after finite END')
    return keys


def decode(data, head, order, joints):
    array, links = P.FT.pointer_array(data, head)
    P.need(len(array) == len(order) == 30 and len(links) == 8
           and set(links) == {4*i for i,p in enumerate(array) if p is not None}
           and all(f % 4 == t % 4 == 0 and 120 <= t < len(data) and max(f,t) <= 0x3FFFC for f,t in links.items()),
           'Real bounded header30/eight pointer fields; no inner jumps or synthetic padding')
    active = [game-4 for game,p in zip(order,array) if p is not None]
    P.need(active == list(C.PROGRAMS), 'Only the eight explicit source program roles may be active')
    rest = np.asarray([[P.JA.rest_values(j)[k] for k in P.JA.EDITABLE] for j in joints])
    poses = np.repeat(rest[None,:,:], 313, axis=0); keys = {}
    boundaries = sorted(p for p in array if p is not None)+[len(data)]
    for game, start in zip(order, array):
        if start is None:
            continue
        limit = boundaries[boundaries.index(start)+1]
        keys[game-4] = stream_keys(data, start, limit)
        quarter, end = sample32(data, links, start, 313, step=.25)
        integer, integer_end = P.MF.simulate_anim(data, links, start, 79)
        P.need((end, integer_end) == (288, 72) and quarter[::4] == integer,
               'Actual native32 quarter/integer readers must agree at all source integers/END')
        for at, row in enumerate(quarter):
            P.need(set(row) == {0,1,2,4,5,6,7,8,9}, 'Every full TRS value required; no TraI or hidden track')
            poses[at,game-4] = [row[P.JA.NAMES.index(k)] for k in P.JA.EDITABLE]
    return poses, keys, array


def measure(ready):
    encoded = encoded_subjects(ready)
    actual = ready['actual_source4_prerequisites']
    with np.load(ROOT/actual['transport_npz']['path'], allow_pickle=False) as archive:
        source = archive['source_world']; target = archive['native_target_world']
    P.need(source.shape == (578,1094,3) and target.shape == (578,28,4,4), 'Original source578 reference shapes required')
    proof = P.read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json')['candidate']
    own = P.MF.load(proof['main'], proof['character'], main_int_head=proof['main_internal_head'],
                    main_ext_head=proof['main_external_head'], char_int_head=proof['character_internal_head'])
    joints = own.details['hi']['joints'][:28]
    payload = P.read(ROOT/'artifacts/godzilla/native-source-v5/source-geometry.json')
    owners, points, q, indices, faces = A.actual_geometry(own, payload)
    rest = np.asarray([[P.JA.rest_values(j)[k] for k in P.JA.EDITABLE] for j in joints])
    source_values, _ = C.typed_source_poses(target, rest, joints)
    half_item = ready['actual_float32_trial_subjects']['half_forecast']
    P.need(P.sha(ROOT/half_item['path']) == half_item['sha256'], 'Actual half-centroid input changed')
    half = P.read(ROOT/half_item['path'])
    candidate = next(c for c in half['candidates'] if c['precision_subject'] == 'source_target_Float32_precision_forecast_only')
    biases = {int(k): np.asarray(v) for k,v in candidate['fixed_compensation_model'].items()}
    P.need(set(biases) == {2,3} and encoded['fixed_half_centroid_model'] == {str(k):v.tolist() for k,v in biases.items()},
           'Actual fixed half-centroid constants, not a new fit')
    order = P.FT.joint_order(own,8)
    P.need(order == P.FT.joint_order(own,0) and len(order) == 30 and 1 not in order, 'Actual own flags8/order30 static contract')
    foot = np.isin(indices, A.D.anatomy()['foot_indices']); P.need(foot.any(), 'Actual source foot vertices')
    rows = []; violations = []; holds = []; packets = []; integer_value_cases = 0; zero_signs = []
    for clip, slot in enumerate(('GROUND','AIR')):
        record = encoded['packets'][slot]; path = ROOT/record['path']; data = path.read_bytes()
        P.need(P.sha(path) == record['sha256'] and len(data) == record['bytes'] <= 0x3FFFC
               and record['flags'] == 8 and record['external_head'] == 0x3FFFC and record['duration'] == 72
               and record['actual_game_joint_order'] == order, 'Exact fresh flags8 packet/cap/clock/NULL order')
        poses, keys, array = decode(data, record['internal_head'], order, joints)
        for tick in range(73):
            expected, _ = C.compensated_pose(source_values[clip*289+tick*4], joints, biases)
            for body in C.PROGRAMS:
                for field in range(9):
                    original = C.word(expected[body,field]); wanted = 0 if expected[body,field] == 0. else original
                    have = C.word(keys[body][tick][field]); sampled = C.word(poses[tick*4,body,field])
                    P.need(have == sampled == wanted, 'Independent encoded integer/source input value-word mismatch')
                    if original != wanted:
                        P.need(original == 0x80000000 and wanted == 0, 'No nonzero input word may change')
                        zero_signs.append(dict(slot=slot,tick=tick,body=body,game_joint=body+4,channel=P.JA.EDITABLE[field]))
                    integer_value_cases += 1
        P.need(all(C.word(poses[at,body,f]) == C.word(rest[body,f]) for body in range(28) if body not in C.PROGRAMS
                   for at in range(313) for f in range(9)),
               'All static/NULL/protected local words retained from actual Main, not synthesized')
        initial = None
        for quarter in range(289):
            at = clip*289+quarter; matrices = np.asarray(A.worlds(poses[quarter], joints)); selected = matrices[owners]
            packed = 2.5*(np.einsum('nij,nj->ni',selected[:,:3,:3],q)+selected[:,:3,3])
            floating = 2.5*(np.einsum('nij,nj->ni',selected[:,:3,:3],points)+selected[:,:3,3])
            expected = source[at,indices]
            if initial is None:
                initial = packed.copy()
            row = dict(slot=slot,tick=quarter/4,TOTAL_world=float(np.linalg.norm(packed-expected,axis=1).max()),
                       float_motion_world=float(np.linalg.norm(floating-expected,axis=1).max()),
                       support_world_drift=float(np.linalg.norm(packed[foot]-initial[foot],axis=1).max()),floor_world=float(packed[:,1].min()))
            local_bad = False
            if quarter % 4 == 0:
                errors = np.zeros(3)
                for body,joint in enumerate(joints):
                    target_local = target[at,body] if joint.parent is None else np.linalg.inv(target[at,joint.parent])@target[at,body]
                    want = P.JA.decompose(target_local); got = poses[quarter,body]
                    errors = np.maximum(errors,[np.abs(P.MF.rot_zyx(*got[:3])-P.MF.rot_zyx(*(want[k] for k in P.JA.ROT))).max(),
                                                np.abs(got[3:6]-target_local[:3,3]).max(),np.abs(got[6:9]-[want[k] for k in ('sx','sy','sz')]).max()])
                row['original_V5_integer_local_R_T_S'] = errors.tolist(); local_bad = bool(errors[0]>.0021 or errors[1]>.131 or errors[2]>.00014)
            neutral_bad = False
            if quarter >= 264:
                neutral_bad = not all(C.word(a)==C.word(b) for a,b in zip(poses[quarter].flat,poses[0].flat))
                row['new_byte_own_initial_held_words_exact'] = not neutral_bad
            rows.append(row)
            if row['TOTAL_world']>2 or row['float_motion_world']>2 or row['support_world_drift']>2 or row['floor_world']< -2 or local_bad or neutral_bad:
                violations.append(row)
        for quarter in range(289,313):
            exact = all(C.word(a)==C.word(b) for a,b in zip(poses[quarter].flat,poses[288].flat))
            P.need(exact, 'Actual new-byte post-END local words changed')
            holds.append(dict(slot=slot,tick=quarter/4,all28_terminal_words_exact=exact))
        packets.append(dict(slot=slot,sha256=record['sha256'],bytes=len(data),flags=8,actual_order30=order,nonNULL_programs=[b+4 for b in keys]))
    P.need(len(rows)==578 and len(holds)==48 and integer_value_cases==2*73*8*9 and faces==600 and set(indices.tolist())==set(range(1094)),
           'Every578 source row/48 separate END holds/10512 integer values/all source600 corners required')
    return dict(schema='godzilla-half-centroid-Float32-new-byte578-audit-v1',measurements_completed=True,pass_all=not violations,
        actual_encoding_sha256=ready['actual_float32_encoded_subjects']['encoding_report']['sha256'],
        actual_half_centroid_forecast_sha256=half_item['sha256'],packets=packets,rows=rows,post_END=holds,violations=violations,
        all_integer_input_value_word_cases=integer_value_cases,only_changed_input_words_are_exact_zero_signs=zero_signs,
        full600_faces_1800_corners_1094_source_vertices=True,actual_corner_queries=578*1800,
        distinct_old16_oracle_and_encoded_subjects=True,encoded_interpolation_compared_to_authored_source_not_oracle_only=True,
        native_parser_LUT_Size_pipeline_cache_File_binding_firing_GPU_or_install_positive=None,
        source_Main_model_original156_old16_and_new_packet_written=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--readiness-sha256',required=True)
    parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
    P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1' and P.sha(args.readiness)==args.readiness_sha256,'Exact root lease/readiness required')
    out=args.output_dir.resolve();P.need(not out.exists() and ROOT/'artifacts' in out.parents,'Fresh external new-byte audit required')
    out.mkdir(parents=True);started=time.monotonic();report=dict(schema='godzilla-half-centroid-Float32-new-byte578-audit-v1',measurements_completed=False)
    try:
        report=measure(P.read(args.readiness));report['helper_sha256']=P.sha(__file__)
        P.need(report['pass_all'],'Actual Float32 byte578 physical/local/held-word bounds failed; preserve complete rows')
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        (out/'Float32-new-byte-source578-audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':
    main()
