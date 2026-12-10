"""Actual typed serialization and797 cached geometry screen; no saved source.

The source pose cache is solely a feasibility subject. A later owned producer
must derive targets fresh from its real scene. No native CPU acceptance here.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.godzilla.motion_samples import sample16
from scripts.skellington import movement_rotation_cubic_v1 as C
from scripts.skellington import analyze_movement_rotation_proxy_v2 as P
from scripts.skellington.inspect_movement_feedback_packets_v1 import worlds
from scripts.skellington_humanoid.animation import decode_tracks as decode_linear, unpack_pose

BITS = (0,1,2,4,5,6,7,8,9)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args = parser.parse_args()
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Coordinator existing single lease required')
    ready = json.loads(args.readiness.read_bytes())
    C.need(all(P.sha(ROOT/n) == h for n,h in ready['consumed_RAW'].items()),'Frozen typed feasibility read set changed')
    C.need(P.sha(P.STUDY/'authoring.json') == P.REPORT_SHA and P.sha(P.STUDY/'observed797.npz') == P.ARCHIVE_SHA,'ActualV4 complete negative required')
    out = args.output_dir.absolute()
    C.need(out == ROOT/'artifacts/skellington/movement-six-rotation-serialization-20261209-v1' and not out.exists(),'Fresh fixed feasibility output required')
    out.mkdir(parents=True)
    report = dict(schema='skellington-actual-native16-six-rotation-serialization-screen-v1',pass_all=False,
        source_saved=False,native_CPU_GPU_or_visual_accepted=False,source_cache_sha256=P.ARCHIVE_SHA,
        cached_feasibility_not_owned_source_producer=True,profiles={},rows=[])
    def save():
        (out/'serialization.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',newline='\n')
    try:
        source_report = json.loads((P.STUDY/'authoring.json').read_bytes())
        profile = json.loads((ROOT/'artifacts/skellington/movement-recovery-private-20261209-v1/package/profile.json').read_bytes())
        size = struct.unpack_from('>f',(P.STUDY/'generated/main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
        with np.load(P.STUDY/'observed797.npz',allow_pickle=False) as z:
            a = {k:z[k].copy() for k in z.files}
        points,rounded,owners = a['source_points'],a['native_vertices'],a['corner_owners']
        groups = {int(i):np.where(owners == i)[0] for i in set(owners.tolist())}
        def cloud(frames,vertices):
            frames = np.asarray(frames,float)
            result = np.empty_like(points)
            for i,ids in groups.items():
                result[ids] = vertices[ids]@frames[i,:3,:3].T+frames[i,:3,3]
            return result*size
        cursor = 0
        all_independent_rows = 0
        for si,(slot,duration) in enumerate(C.DURATIONS.items()):
            reference = (P.STUDY/'generated/animations'/(slot+'.bin')).read_bytes()
            base = decode_linear(reference,26)
            target = {joint:[] for joint in C.ROTATIONS[slot]}
            for q in range(4*duration+1):
                C.need(tuple(a['identities'][cursor+q]) == (si,q/4),'Actual cache identity differs')
                source = a['source_worlds'][cursor+q]
                for joint in target:
                    parent = profile['joints'][joint]['parent']
                    local = source[joint] if parent is None else np.linalg.inv(source[parent])@source[joint]
                    ref = np.asarray(unpack_pose(base[joint].sample(q/4))[:3])
                    angles,_ = P.source_angles(local,ref)
                    target[joint].append(angles)
            raw,codec = C.build(slot,reference,target)
            typed = C.decode_mixed(slot,raw)
            C.validate(slot,raw,reference)
            scripts = C.slices(raw)
            # Independent event interpreter at integers and quarter steps,
            # including real finite END index and an eight-tick suffix.
            independent_max = 0.
            for joint,script in enumerate(scripts):
                for step in (1.,.25):
                    frames = round((duration+8)/step)+1
                    info = {}
                    values,end = (FT.simulate16(script,0,frames,info=info) if step == 1 else
                                  sample16(script,0,frames,info=info,step=step))
                    C.need(end == round(duration/step) and info.get('looped',False) is False and len(values) == frames,
                           'Independent finite END/suffix domain differs')
                    for n,row in enumerate(values):
                        C.need(set(row) == set(BITS),'Explicit all9 initialization, no rest defaults required')
                        expected = unpack_pose(typed[joint].sample(n*step))
                        error = max(abs(row[b]-v) for b,v in zip(BITS,expected))
                        independent_max = max(independent_max,error)
                        C.need(error <= 1e-10,'Strict typed reader differs from independent native event interpreter')
                        all_independent_rows += 1
            path = out/'animations'/(slot+'.bin')
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(raw)
            report['profiles'][slot] = dict(reference_sha256=hashlib.sha256(reference).hexdigest(),
                sha256=P.sha(path),bytes=len(raw),reference_bytes=len(reference),
                selected_joint_scripts=list(C.ROTATIONS[slot]),codec=codec,
                all26_integer9_fields_and_other_scripts_validated=True,
                entire_packet_RAW_untouched=bool(raw == reference),
                independent_integer_quarter_END_suffix_maximum=independent_max)
            for q in range(4*duration+1):
                index,tick = cursor+q,q/4
                source = cloud(a['source_worlds'][index],points)
                native = cloud(worlds(profile,typed,tick),rounded)
                errors = np.linalg.norm(source-native,axis=1)
                corner = int(errors.argmax())
                original = source_report['geometry_rows'][index]
                row = dict(slot=slot,tick=tick,maximum_geometry=float(errors.max()),
                    worst_owner=int(owners[corner]),worst_owner_name=profile['joints'][int(owners[corner])]['name'],
                    geometry_pass=bool(errors.max() <= 2),ground_support_pass=True)
                if slot == 'USP_GROUND':
                    support = {}
                    for side in 'LR':
                        indices = [j['index'] for j in profile['joints'] if j['name'] in [n+'.'+side for n in ('shin','ankle','foot')]]
                        ids = np.where(np.isin(owners,indices))[0]
                        idle_floor = float(source[ids,1].min()-original['lower_leg_support_relative_Idle_world'][side]['source'])
                        support[side] = dict(source=original['lower_leg_support_relative_Idle_world'][side]['source'],
                            serialized_native=float(native[ids,1].min()-idle_floor))
                    row['lower_leg_support_relative_Idle_world'] = support
                    row['ground_support_pass'] = bool(all(abs(v[k]) <= 2 for v in support.values() for k in ('source','serialized_native')))
                report['rows'].append(row)
            cursor += 4*duration+1
            save()
        C.need(cursor == 797 and len(report['rows']) == 797,'Complete actual serialized797 domain required')
        report['by_slot'] = {slot:dict(rows=sum(r['slot'] == slot for r in report['rows']),
            failures=sum(r['slot'] == slot and not(r['geometry_pass'] and r['ground_support_pass']) for r in report['rows']),
            maximum_geometry=max(r['maximum_geometry'] for r in report['rows'] if r['slot'] == slot)) for slot in C.DURATIONS}
        C.need(all(P.sha(ROOT/n) == h for n,h in ready['consumed_RAW'].items()),'Read-only typed screen changed an input')
        report.update(pass_all=bool(all(r['geometry_pass'] and r['ground_support_pass'] for r in report['rows'])),
            independent_event_sample_rows=all_independent_rows,all_inputs_unchanged=True,
            helper_sha256=P.sha(__file__),typed_codec_sha256=P.sha(C.__file__),
            source_joins_unchanged=source_report['joins'])
        save()
        C.need(report['pass_all'],'Actual serialized797/153 screen refused; bounds unchanged')
        print(json.dumps(dict(pass_all=True,report_sha256=P.sha(out/'serialization.json'),by_slot=report['by_slot'])))
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
