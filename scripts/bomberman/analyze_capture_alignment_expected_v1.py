"""Saved-source/P5 attachment expectations and a scalar capture formula; no CPU."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.prepare import load_folder
from scripts.bomberman import hurt_audio_contract_v2 as SAFETY
import figatree as FT
import jointanim as JA
import model_files as MF
import jointattrs as J


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def f32(value):
    return struct.unpack('>f',struct.pack('>f',value))[0]


def alignment_from_actual_matrix(matrix_raw, victim_neighbor_raw, victim_top_raw):
    """Exact finite scalar order at A658..69C/ED3C0; inputs are actual snapshots.

    M is the real C9A38 result, NOT an inferred source/world affine. It uses
    native row-vector layout, translation at raw offsets30/34/38.
    """
    if len(matrix_raw)!=64 or len(victim_neighbor_raw)<0x28 or len(victim_top_raw)<0x4C:
        raise ValueError('Complete actual matrix/neighbor/TopN fields required')
    M = struct.unpack('>16f',matrix_raw)
    T = struct.unpack_from('>3f',victim_neighbor_raw,0x1C)
    S = struct.unpack_from('>3f',victim_top_raw,0x40)
    v = [f32(f32(-t)*s) for t,s in zip(T,S)]
    result = []
    for c in range(3):
        p = [f32(M[4*r+c]*v[r]) for r in range(3)]
        result.append(f32(M[12+c]+f32(f32(p[0]+p[1])+p[2])))
    return dict(negative_scaled_victim_neighbor=v,transformed_point=result)


def local_matrix(values):
    M = np.eye(4)
    M[:3,:3] = MF.rot_zyx(values['rx'],values['ry'],values['rz'])*np.array([values['sx'],values['sy'],values['sz']])
    M[:3,3] = [values['tx'],values['ty'],values['tz']]
    return M


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    a = parser.parse_args()
    out = SAFETY.chain(a.output if a.output.is_absolute() else Path.cwd()/a.output,missing=True)
    if out.exists() or not out.is_relative_to(ROOT/'artifacts/bomberman'):
        raise ValueError('Fresh own analysis output required')
    cap = ROOT/'artifacts/bomberman/lower-grab-matched-build-20261208-v2/capture'
    sample_path = ROOT/'artifacts/bomberman/grab-lower-source-preview-samples-20261208-v2/source-only-preview-poses.json'
    actor_path = ROOT/'artifacts/bomberman/lower-grab-native-Kirby-20261208-v2/actor.json'
    sample_raw,actor_raw = sample_path.read_bytes(),actor_path.read_bytes()
    if sha(sample_raw)!='7f678bea6fc337f1c60011b5a3be98ff0e486cb11181744ba163cd6a99e963f1':
        raise ValueError('Exact actual V6 source samples required')
    samples,actor = json.loads(sample_raw),json.loads(actor_raw)
    if actor['passed'] is not True:
        raise ValueError('Actual completed Kirby source packet observations required')
    owner = actor['native_two_Man']['actors'][0]
    hold = next(e for e in actor['events'] if e['kind']=='SetStatus' and e['args'][:2]==[owner['gobj'],0xA8])
    native_nodes = {row[0]:row for row in hold['local_pose_after']}
    f = load_folder(cap/'inputs');joints = f.details['hi']['joints']
    attrs = J.joint_attrs(f)
    if len(joints)!=25 or attrs['item_heavy']!=28 or [28,4,1,0] not in attrs['hidden'] or joints[24].parent!=0:
        raise ValueError('Actual declared Main/source hidden topology differs')
    visual_center = np.array([3.298386785046631,0.08988468777019983,0.8475605449413889,1.])
    rows,packets = [],{}
    for slot,ticks in (('GRAB_LOWER_REACH_STUDY_V1',(8,)),('GRAB_PULL_LOWER_REACH_STUDY_V1',(0,12))):
        packet_path = cap/'inputs/animations'/f'{slot}.bin'
        packet_raw = packet_path.read_bytes();packets[slot] = sha(packet_raw)
        parsed = FT.load(f,packet_raw,flags=0x10000001)
        if parsed['note']:
            raise ValueError('Actual P5 decoder note: '+parsed['note'])
        for tick in ticks:
            source = next(r for r in samples['rows'] if r['slot']==slot and r['tick']==tick)
            world,local,channels = [],[],[]
            for joint in joints:
                values = JA.rest_values(joint)
                values.update({name:seq[tick] for name,seq in parsed['values'].get(f'joint_{joint.index:02d}',{}).items()})
                M = local_matrix(values);local.append(M);channels.append(values)
                world.append(M if joint.parent is None else world[joint.parent]@M)
            record = dict(slot=slot,tick=tick,source_body_root0_matrix=source['world'][0],
                source_Heavy24_world_matrix=source['world'][24],source_hand12_world_matrix=source['world'][12],
                source_visual_glove_point=(np.array(source['world'][12])@visual_center)[:3].tolist(),
                source_local3_2_1_catch_point=(np.array(source['world'][12])@np.array([3.,2.,1.,1.]))[:3].tolist(),
                P5_body_root0_local_channels=channels[0],P5_Heavy24_local_channels=channels[24],
                P5_body_root0_world_matrix=world[0].tolist(),P5_Heavy24_world_matrix=world[24].tolist(),
                P5_hand12_world_matrix=world[12].tolist(),P5_visual_glove_point=(world[12]@visual_center)[:3].tolist(),
                packet_world_math_is_F64_diagnostic_not_native_cache_replay=True)
            if slot.startswith('GRAB_PULL') and tick==12:
                comparisons = []
                for source_id,game_id in ((0,4),(24,28)):
                    expected = [struct.pack('>3f',*[channels[source_id][n] for n in group]).hex()
                                for group in (('tx','ty','tz'),('rx','ry','rz'),('sx','sy','sz'))]
                    actual = native_nodes[game_id][2:5]
                    comparisons.append(dict(source_joint=source_id,game_joint=game_id,
                        P5_TRS_words=expected,actual_native_A8_TRS_words=actual,exact=expected==actual))
                record['actual_native_A8_local_word_comparison'] = comparisons
            rows.append(record)
    report = dict(schema='bomberman-source-P5-capture-alignment-expectations-v1',passed=True,
        scope='saved source/P5 math and actual A8 local words; no current native matrix replay yet',
        inputs={str(sample_path.relative_to(ROOT)):sha(sample_raw),str(actor_path.relative_to(ROOT)):sha(actor_raw)},
        packets=packets,helper_sha256=sha(Path(__file__).read_bytes()),actual_source_hidden_parts=attrs['hidden'],
        source_heavy_parent_source_joint=0,declared_native_hidden28_parent_game_joint=4,
        actual_native_parent_pointer_and_matrix_cache_still_pending=True,rows=rows,
        formula=dict(negative_scaled_neighbor='v_i = F32((-neighbor.translate_i) * victimTopN.scale_i)',
            point='out_c = F32(M[3,c] + F32(F32(F32(M[0,c]*v0)+F32(M[1,c]*v1))+F32(M[2,c]*v2)))',
            raw_matrix_translation_offsets=['0x30','0x34','0x38'],
            matrix_authority='Actual raw64B after C9A38; no source-to-native1.1 assumption'),
        ABI_findings=['C9A38 distinguishes root parent1 and nonroot; nonroot builds current local and concatenates actual parent Parts.world via EDBA4/ED490.',
            'EDBA4 walks DObj.parent+14 and concatenates ancestor matrices; a direct-local-only consumer is not established.',
            'A5F0 also subtracts actual victim TopN field10 neighbor translation scaled by victim TopN scale before ED3C0.',
            'A held victim TopN root displacement is not its visible mesh/contact displacement.'],
        source_or_profile_or_packet_or_ROM_changed=False,native_CPU_or_GPU_executed=False,
        native_capture_alignment_or_visible_contact_defect_accepted=False)
    out.mkdir(parents=True)
    with (out/'expectations.json').open('x',encoding='utf-8') as stream:
        json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps(dict(passed=True,rows=len(rows),native_A8_local_comparisons=rows[-1]['actual_native_A8_local_word_comparison'])))


if __name__=='__main__':
    main()
