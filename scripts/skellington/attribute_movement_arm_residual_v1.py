"""One cached ancestor-field attribution for the22 residual V4 jump rows.

No pose, packet or codec writes. The six-hand ideal proxy is retained, then
each ancestor rotation is substituted alone at the same actual worst corner.
"""
import argparse
import json
from pathlib import Path
import sys
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington import analyze_movement_hand_proxy_v1 as P


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prior_path = ROOT/'artifacts/skellington/movement-V4-six-hand-proxy-20261209-v1.json'
    P.need(P.sha(prior_path) == '98780a0fc32476ef68601fc7ce6a222bc5a055f16634558d1b92151f6be61fd6',
           'Actual complete797 six-hand counterfactual required')
    previous = json.loads(prior_path.read_bytes())
    P.need(P.sha(P.STUDY/'authoring.json') == P.REPORT_SHA
           and P.sha(P.STUDY/'observed797.npz') == P.ARCHIVE_SHA, 'Exact V4 negative/cache required')
    profile_path = ROOT/'artifacts/skellington/movement-recovery-private-20261209-v1/package/profile.json'
    P.need(P.sha(profile_path) == '1ab900b6d35774f0093397f865258220f903fddede22909da2ad7e89d2a690af', 'Actual rig profile required')
    profile = json.loads(profile_path.read_bytes())
    with np.load(P.STUDY/'observed797.npz', allow_pickle=False) as z:
        a = {k: z[k].copy() for k in z.files}
    main_path = P.STUDY/'generated/main.bin'
    size = struct.unpack_from('>f', main_path.read_bytes(), profile['engine']['attribute_offset'])[0]
    parents = [j['parent'] for j in profile['joints']]
    def locals_(world):
        return [world[i].copy() if p is None else np.linalg.inv(world[p])@world[i] for i, p in enumerate(parents)]
    def world_(local):
        result = []
        for i, p in enumerate(parents):
            result.append(local[i] if p is None else result[p]@local[i])
        return np.asarray(result)
    def replace(local, source, joint):
        local[joint][:3, :3] = P.proper_rotation(source[joint])@np.diag(np.linalg.norm(local[joint][:3, :3], axis=0))
    rows = []
    for index, row in enumerate(previous['rows']):
        ideal = row['proxies']['ideal_source_rotation_only']
        if ideal['pass_original2']:
            continue
        slot, tick, corner = row['slot'], row['tick'], ideal['worst_corner']
        owner = int(a['corner_owners'][corner])
        source_local, native_local = locals_(a['source_worlds'][index]), locals_(a['native_worlds'][index])
        hand_proxy = [m.copy() for m in native_local]
        for joint in P.HANDS[slot]:
            replace(hand_proxy, source_local, joint)
        source_point = (a['source_worlds'][index, owner, :3, :3]@a['source_points'][corner]
            +a['source_worlds'][index, owner, :3, 3])*size
        point = a['native_vertices'][corner]
        def error(local):
            world = world_(local)
            actual = (world[owner, :3, :3]@point+world[owner, :3, 3])*size
            return float(np.linalg.norm(actual-source_point))
        before = error(hand_proxy)
        P.need(abs(before-ideal['maximum_geometry']) <= 1e-6, 'Exact actual hand-proxy residual not reproduced')
        ancestor, substitutions = owner, []
        while ancestor is not None:
            if ancestor not in P.HANDS[slot]:
                local = [m.copy() for m in hand_proxy]
                replace(local, source_local, ancestor)
                after = error(local)
                substitutions.append(dict(joint=ancestor, name=profile['joints'][ancestor]['name'],
                    source_rotation_only_error=after, reduction=before-after))
            ancestor = parents[ancestor]
        rows.append(dict(slot=slot, tick=tick, worst_corner=corner, owner=owner,
            owner_name=profile['joints'][owner]['name'], actual_hand_proxy_error=before,
            ancestor_rotation_substitutions=sorted(substitutions, key=lambda r: r['reduction'], reverse=True)))
    counts = {s: sum(r['slot']==s for r in rows) for s in P.SLOTS}
    P.need(counts == {'USP_GROUND':0, 'JUMP':13, 'JUMP_BACK':9, 'JUMP_AERIAL':0, 'JUMP_AERIAL_BACK':0},
           'Exact22 remaining jump rows required')
    paths = [prior_path, P.STUDY/'authoring.json', P.STUDY/'observed797.npz', profile_path,
        main_path, Path(P.__file__)]
    readset = {p.relative_to(ROOT).as_posix(): P.sha(p) for p in paths}
    out = args.output.absolute()
    P.need(out == ROOT/'artifacts/skellington/movement-V4-ancestor-rotation-attribution-20261209-v1.json'
           and not out.exists(), 'Fresh fixed host report required')
    result = dict(schema='skellington-V4-twenty-two-remaining-rows-ancestor-rotation-attribution-v1',
        diagnostic_completed=True, packet_source_native_or_visual_accepted=False,
        readset_RAW=readset, helper_sha256=P.sha(__file__), rows=rows, counts=counts,
        best_ancestor_counts={s: {name:sum(r['slot']==s and r['ancestor_rotation_substitutions'][0]['name']==name for r in rows)
            for name in sorted({r['ancestor_rotation_substitutions'][0]['name'] for r in rows if r['slot']==s})}
            for s in ('JUMP','JUMP_BACK')})
    out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', newline='\n')
    print(json.dumps(dict(sha256=P.sha(out), counts=counts, best_ancestor_counts=result['best_ancestor_counts'],
        rows=[dict(slot=r['slot'], tick=r['tick'], before=r['actual_hand_proxy_error'],
            best=r['ancestor_rotation_substitutions'][0]) for r in rows])))


if __name__ == '__main__':
    main()
