"""Light read-only old/new native16 channel comparison for the failed ground take.

This establishes which integer/fractional packed channels changed; it does not
infer the saved-source interpolation, geometry error, or native execution.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.animation import CHANNELS, decode_tracks


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    before = ROOT/'artifacts/skellington/movement-recovery-private-20261209-v1'
    failed = ROOT/'artifacts/skellington/movement-source70-20261209-v2'
    stage = json.loads((before/'movement-recovery-stage.json').read_bytes())
    negative = json.loads((failed/'authoring.json').read_bytes())
    if sha(before/'movement-recovery-stage.json') != '4be2469954bf90df5e7c530bb225cb38b599e19a78a1718a873a0a34eaa51ded' or sha(failed/'authoring.json') != 'fa7c928b8b2633f55845f307627b6d8a981ed91d46315388fa4cb2cc3570e93c':
        raise ValueError('Exact private105 and actual source70 V2 negative required')
    profile = json.loads((before/'package/profile.json').read_bytes())
    old_path, new_path = (before/'package/animations/USP_GROUND.bin', failed/'generated/animations/USP_GROUND.bin')
    readset = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in
        (before/'movement-recovery-stage.json', failed/'authoring.json', before/'package/profile.json', old_path, new_path)}
    frozen_path = ROOT/'artifacts/skellington/ground-fractional-geometry-preparation-20261209-v1/readiness.json'
    if sha(frozen_path) != 'ffd8699fef0d3430f33da40b0166aa9cbb4023a82958574900fc2db7cf09af30':
        raise ValueError('Exact frozen attribution read set required')
    frozen = json.loads(frozen_path.read_bytes())['consumed_RAW']
    if any(frozen[n] != h for n, h in readset.items()):
        raise ValueError('Actual old/new packet/profile subjects changed')
    readset[frozen_path.relative_to(ROOT).as_posix()] = sha(frozen_path)
    if sha(old_path) != stage['private105_RAW']['animations/USP_GROUND.bin'] or negative['source_saved'] is not False:
        raise ValueError('Actual unchanged baseline and unsaved trial required')
    old, new = decode_tracks(old_path.read_bytes(), 26), decode_tracks(new_path.read_bytes(), 26)
    if not set(old) == set(new) == set(range(26)) or any(t.duration != 38 for t in (*old.values(), *new.values())):
        raise ValueError('Exact26×38 ground tracks required')
    rows = []
    for i in range(26):
        changes = []
        for tick in range(39):
            a, b = old[i].sample(tick), new[i].sample(tick)
            for channel, x, y in zip(CHANNELS, a, b):
                if x != y:
                    changes.append(dict(tick=tick, channel=channel, original_code=x, new_code=y))
        a, b = old[i].sample(2.25), new[i].sample(2.25)
        rows.append(dict(joint=i, name=profile['joints'][i]['name'], parent=profile['joints'][i]['parent'],
            integer0to3_changed_fields=[row for row in changes if row['tick'] <= 3],
            integer0to38_changed_field_count=len(changes),
            tick2p25_original_codes=list(a), tick2p25_new_codes=list(b),
            tick2p25_codes_exact=bool(a == b)))
    if any(sha(ROOT/n) != h for n, h in readset.items()):
        raise ValueError('Read-only prefix comparison changed an input')
    out = args.output.absolute()
    if out != ROOT/'artifacts/skellington/ground-prefix-packet-delta-20261209-v1.json' or out.exists():
        raise ValueError('Fresh fixed host report required')
    result = dict(schema='skellington-ground-prefix-native16-channel-delta-v1', diagnostic_completed=True,
        readset_RAW=readset, helper_sha256=sha(__file__), rows=rows,
        integer0to3_all_channels_exact_joints=[r['name'] for r in rows if not r['integer0to3_changed_fields']],
        source_fractional_curve_or_geometry_or_native_acceptance=False)
    out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', newline='\n')
    print(json.dumps(dict(report=str(out), sha256=sha(out),
        changed_prefix_joints=[r['name'] for r in rows if r['integer0to3_changed_fields']])))


if __name__ == '__main__':
    main()
