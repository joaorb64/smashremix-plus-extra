"""Compare canonical and saved grab-candidate assets in real Idle contexts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import bpy
from scripts.bomberman import author_grabs_v7 as A
from scripts.bomberman.probe_grab_asset_context_v1 import object_state
from scripts.bomberman.probe_grab_preservation_v1 import differences


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--candidate-sha256', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    ready = json.loads(a.readiness.read_bytes())
    for name, expected in {**ready['helper_sha256'], **ready['baseline_RAW']}.items():
        if A.sha(ROOT / name) != expected:
            raise ValueError('Frozen source input changed: ' + name)
    if A.sha(a.candidate) != a.candidate_sha256 or a.output.exists():
        raise ValueError('Exact actual saved candidate and fresh diagnostic required')
    a.output.mkdir(parents=True)
    result = dict(schema='bomberman-source53-reload-context-witness-v2',
                  measurement_completed=False, source_saved=False, snapshots=[],
                  actual_candidate_sha256=a.candidate_sha256)

    def save():
        (a.output / 'reload-context.json').write_text(json.dumps(A.plain(result), indent=2) + '\n', encoding='utf-8')

    def load(path):
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
        rig = bpy.data.objects['fighter']
        gs = A._GameSpace.make(A.REFERENCE)
        if gs is None or gs.arm != rig:
            raise ValueError('Actual own rig required')
        return rig, gs

    rig, gs = load(A.PACKAGE / 'bomberman.blend')
    baseline = A.plain(A.assets(rig))
    old = {x.name: A.digest(A.record(x)) for x in bpy.data.actions}
    modes = {b.name: b.rotation_mode for b in rig.pose.bones}
    target_name = baseline['objects'][3]['name']
    result['baseline_assets_sha256'] = A.digest(baseline)

    def snapshot(label):
        actual = A.plain(A.assets(rig))
        obj = bpy.data.objects[target_name]
        state = object_state(obj)
        for c, record in zip(obj.constraints, state['constraints']):
            if hasattr(c, 'inverse_matrix'):
                record['inverse_matrix'] = [list(r) for r in c.inverse_matrix]
            record['influence'] = c.influence
        result['snapshots'].append(dict(label=label, assets_sha256=A.digest(actual),
            asset_differences=differences(baseline, actual), target=state,
            old_Action_differences=[n for n, h in old.items() if A.digest(A.record(bpy.data.actions[n])) != h],
            rotation_mode_differences=[b.name for b in rig.pose.bones if b.rotation_mode != modes[b.name]],
            actual_Action_count=len(bpy.data.actions)))
        save()

    snapshot('canonical_saved_initial')
    gs.use(bpy.data.actions['BOMBERMAN_IDLE']); gs.sample(0); bpy.context.view_layer.update()
    snapshot('canonical_real_Idle0')
    rig, gs = load(a.candidate)
    snapshot('candidate_saved_initial')
    for i in range(3):
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']); gs.sample(0); bpy.context.view_layer.update()
        snapshot('candidate_real_Idle0_' + str(i))
    gs.sample(120); bpy.context.view_layer.update()
    snapshot('candidate_real_Idle120')
    gs.sample(0); bpy.context.view_layer.update()
    snapshot('candidate_real_Idle0_after120')
    rig, gs = load(A.PACKAGE / 'bomberman.blend')
    gs.use(bpy.data.actions['BOMBERMAN_IDLE']); gs.sample(0); bpy.context.view_layer.update()
    snapshot('canonical_reopened_real_Idle0')
    if any(r['old_Action_differences'] or r['rotation_mode_differences'] for r in result['snapshots']):
        raise ValueError('Actual retained Action/mode mutation measured; preserve diagnosis')
    result.update(measurement_completed=True, helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    save()


if __name__ == '__main__':
    main()
