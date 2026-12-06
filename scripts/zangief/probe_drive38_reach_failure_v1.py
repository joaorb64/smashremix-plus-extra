"""Observe the unmodified source38 V1 reach rejection; never save a scene."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.zangief import ground_drive38_data_v1 as D
from scripts.zangief import ground_drive38_scene_v1 as A


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.output.resolve()
    D.need(not out.exists(), 'Fresh diagnostic output required')
    parent = D.require_parent()
    before = D.inventory(D.PACKAGE)
    S = A.S
    bpy.ops.wm.open_mainfile(filepath=parent['candidate'], load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    _, _, proof = S.D.base()
    actions = S.actions()
    assets = S.I.digest(S.I.assets(rig))
    idle = S.I.sample(rig, bpy.data.actions[proof['animations']['IDLE']['action']], 0)
    guides = S.guide(rig, idle)
    original = S.lower_for_reach
    rows = []

    def observe(rig, targets, slot, tick, length):
        geometry = {}
        required = 0.
        for side, g in targets.items():
            head = rig.pose.bones['thigh.' + side].head.copy()
            target = g['foot_target']
            reach = g['upper_length_m'] + g['lower_length_m']
            horizontal2 = (head.x - target.x)**2 + (head.y - target.y)**2
            D.need(horizontal2 < reach**2, 'Observer requires original vertical-solution domain')
            need = max(0., head.z - target.z - math.sqrt(reach**2 - horizontal2))
            required = max(required, need)
            geometry[side] = dict(thigh_head=list(head), target=list(target),
                                  reach_m=reach, required_vertical_lowering_m=need)
        reserve = min(required, S.D.RESERVE_FRACTION * length * S.D.envelope(slot, tick))
        row = dict(slot=slot, tick=tick, own_leg_m=length, geometry=geometry,
                   required_m=required, reserve_m=reserve, correction_m=required + reserve,
                   original_cap_m=S.D.MAX_LOWERING_FRACTION * length)
        rows.append(row)
        try:
            result = original(rig, targets, slot, tick, length)
        except ValueError as e:
            row.update(original_pass=False, original_exception=str(e))
            raise
        row['original_pass'] = True
        return result

    S.lower_for_reach = observe
    failure = None
    try:
        for slot, row in D.MOTIONS.items():
            for tick in range(row['duration'] + 1):
                A.pose(rig, idle, guides, slot, tick)
    except ValueError as e:
        failure = str(e)
    finally:
        S.lower_for_reach = original
    D.need(failure == 'Declared own visual pelvis lowering bound exceeded' and rows and
           not rows[-1]['original_pass'] and rows[-1]['correction_m'] > rows[-1]['original_cap_m'],
           'The actual unmodified V1 rejection must be reproduced')
    D.need(S.actions() == actions == parent['all35_actions'] and
           S.I.digest(S.I.assets(rig)) == assets == parent['source_asset_sha256'] and
           D.inventory(D.PACKAGE) == before, 'Diagnostic changed protected source/package')
    out.mkdir(parents=True)
    result = dict(schema='zangief-source38-original-reach-failure-witness-v1',
                  measurement_completed=True, original_rejection_reproduced=True,
                  source_saved=False, packet_saved=False, native_executed=False,
                  source35_sha256=parent['candidate_sha256'], canonical43_RAW=before,
                  first_failure=rows[-1], original_reach_calls=rows,
                  all35_Actions_and_assets_unchanged=True,
                  original_solver_bounds_and_results_unchanged=True,
                  helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (out / 'witness.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result['first_failure']))


if __name__ == '__main__':
    main()
