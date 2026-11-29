"""One measured new-study rotation code; old writer/source/16 packets unchanged.

This is not a new quantizer default. Only compact20 upper_arm.R rz changes
from -18 to -19. Timing, all other integer channels, endpoints and finite
ordinary16 grammar remain exact. Full geometry and native proofs are separate.
"""
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.blitz_humanoid.animation import (
    decode_tracks, pack_pose, unpack_pose)
from scripts.cu_chulainn.native_audit import local

STUDY = ROOT/'artifacts/cu_chulainn/shield-study-20261129/body-source-v1'
WITNESS = ROOT/'artifacts/cu_chulainn/shield-study-20261129/body-codec-diagnosis-v1/witness-v1/point-witness.json'
WITNESS_SHA = '534b307b2e6650580f05654269acfc669382a0519336b906fc80c59426c840fd'
SOURCE_SHA = '56f3530ebc077c393292239243de40c9c982c4404ad48255903c97d2f2bfd670'
AUTHOR_SHA = '423fdba2b77eaf633cd4832d655f6a14c33d03caa63ea430f3e014e254c1f64e'
ROOT_WITNESS_REVIEW_SHA = 'be2e660c1cbab453225edcc97007ffaf6d97b3db9fc09422de2932fba325de79'
ROOT_WITNESS_REVIEW = ROOT/'artifacts/cu_chulainn/root-shield-body-codec-diagnostic-job-v1/root-point-review.json'
COMPACT = 'SHIELD_COMPACT_BODY_STUDY'
WIDE = 'SHIELD_WIDE_BODY_STUDY'
RAW = {
    COMPACT: 'f3e915c81c8061dfc2abddf68a2611f6efb0553b38da0f1c3e8e2589b7bc448c',
    WIDE: '6c05327857a98a46d2e5ac511aba80af902b88e3850010ee12590a2ba7877a22'}
DURATION = {COMPACT: 72, WIDE: 88}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pack_source_pose(values, *, action, joint, tick):
    """Explicit source-sampling rounding policy, before any track is encoded."""
    from scripts.cu_chulainn.shield_body_data_v1 import STUDY as SPEC
    need(action in {row['action'] for row in SPEC.values()},
         'This source quantizer applies only to the two new body-study Actions')
    packed = pack_pose(values)
    if action == SPEC[COMPACT]['action'] and joint == 10 and tick == 20:
        need(packed[2] == -18, 'The actual sampled source must nearest-round to measured rz=-18')
        # Pick the adjacent legal source code explicitly; source values are never changed.
        packed = (*packed[:2], -19, *packed[3:])
    return packed


def verify_changed_words(before, after, slot):
    old, new = decode_tracks(before, 26), decode_tracks(after, 26)
    need(set(old) == set(new) == set(range(26)) and len(after) <= 0x3FFFC,
         'Complete26 stream and original native File cap required')
    for j in range(26):
        need(new[j].duration == old[j].duration == DURATION[slot]
             and not old[j].loop and not new[j].loop,
             'Finite durations/terminal policy changed')
        for step in range(DURATION[slot]*4+1):
            t = step/4
            a, b = old[j].sample(t), new[j].sample(t)
            for c in range(9):
                expected = -max(0., 1.-abs(t-20.)) if slot == COMPACT and j == 10 and c == 2 else 0.
                need(b[c]-a[c] == expected, 'Undeclared integer or quarter channel difference')
        need(old[j].sample(0) == new[j].sample(0)
             and old[j].sample(DURATION[slot]) == new[j].sample(DURATION[slot])
             and new[j].sample(DURATION[slot]+10) == old[j].sample(DURATION[slot]+10),
             'Initial/final Idle joins or finite hold changed')
    need(slot != WIDE or before == after, 'The wide negative-study packet must remain RAW exact')


def point_controls(packets):
    """Saved actual source/matrix comparison only; not a whole-cloud re-audit."""
    need(sha(WITNESS) == WITNESS_SHA, 'Exact actual compact20 point witness required')
    witness = read(WITNESS)
    need(witness['diagnostic_completed'] and witness['actual_failed_point_reproduced']
         and len(witness['rows']) == 24, 'Actual complete24-pose attribution required')
    size = witness['actual_default_Size_once']
    q = np.array([246., -15., 40.])
    tracks = {slot: decode_tracks(binary, 26) for slot, binary in packets.items()}
    records = []
    for row in witness['rows']:
        if row['protected_original16_control']:
            continue
        slot, tick = row['slot'], row['tick']
        world, angle = [], 0.
        for j in row['all26_joint_records']:
            m = np.asarray(local(unpack_pose(tracks[slot][j['joint']].sample(tick))), float)
            world.append(m if j['parent'] is None else world[j['parent']] @ m)
            s = np.asarray(j['source_local'])
            angle = max(angle, math.acos(float(np.clip((np.trace(s[:3,:3].T@m[:3,:3])-1)/2, -1, 1))))
        packed = (world[12][:3,:3]@q + world[12][:3,3])*size
        total = float(np.linalg.norm(np.asarray(row['source_point_world'])-packed))
        records.append(dict(slot=slot, tick=tick, same_point_TOTAL=total,
                            maximum_local_rotation=angle, point_only_not_whole_cloud=True))
        need(angle <= .00401, 'Saved measured local angle exceeds unchanged bound')
    target = next(r for r in records if r['slot'] == COMPACT and r['tick'] == 20.)
    need(abs(target['same_point_TOTAL']-1.3159078520958605) <= 1e-10
         and target['same_point_TOTAL'] < 2., 'Measured one-word spear-point remedy did not reproduce')
    return records


def verify_candidate(folder, metadata_sha):
    folder = Path(folder)
    need(len(metadata_sha) == 64 and sha(folder/'codec-candidate.json') == metadata_sha,
         'Actual immutable new codec metadata required')
    r = read(folder/'codec-candidate.json')
    need(sha(ROOT_WITNESS_REVIEW) == ROOT_WITNESS_REVIEW_SHA
         and r['schema'] == 'cu-one-word-shield-body-codec-candidate-v1'
         and r['pass_export_integrity'] and not r['installed']
         and r['source_sha256'] == SOURCE_SHA and r['original_author_sha256'] == AUTHOR_SHA
         and r['actual_point_witness_sha256'] == WITNESS_SHA
         and r['actual_point_root_review_sha256'] == ROOT_WITNESS_REVIEW_SHA
         and r['codec_helper_sha256'] == sha(__file__) and r['native_motion_flags'] == 1,
         'Actual source29/witness/root and same-format one-word contract required')
    for n, h in r['immutable_input_RAW_sha256'].items():
        need(sha(ROOT/n) == h, 'Frozen source/helper/input changed: '+n)
    for slot, expected in r['clips'].items():
        before = (STUDY/'animations'/(slot+'.bin')).read_bytes()
        after = (folder/'animations'/(slot+'.bin')).read_bytes()
        need(hashlib.sha256(before).hexdigest() == RAW[slot]
             and hashlib.sha256(after).hexdigest() == expected['sha256'], 'Original/new packet bytes changed')
        verify_changed_words(before, after, slot)
    return r


def export_adjusted(profile, rig, action, *, loop=False):
    """Sample actual source using the declared policy, then ordinary16 writer."""
    from scripts.cu_chulainn.export_shield_body_words_v1 import export_action_with_word_policy
    from scripts.cu_chulainn.shield_body_data_v1 import STUDY as SPEC
    slots = [slot for slot, row in SPEC.items() if row['action'] == action.name]
    need(len(slots) == 1 and not loop, 'Only the two actual finite body-study Actions may use this export')
    binary, report = export_action_with_word_policy(profile, rig, action, loop=False)
    slot = slots[0]
    before = (STUDY/'animations'/(slot+'.bin')).read_bytes()
    need(hashlib.sha256(before).hexdigest() == RAW[slot], 'Exact unchanged nearest-code reference required')
    verify_changed_words(before, binary, slot)
    return binary, dict(report, explicit_source_rounding_policy=True,
                        original_nearest_packet_sha256=RAW[slot], native_motion_flags=1)
