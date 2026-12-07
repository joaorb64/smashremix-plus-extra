"""Observe the original grab author's preservation refusal without changing it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import author_grabs_v6 as A


def differences(left, right, path='', limit=80):
    rows = []
    if type(left) is not type(right):
        return [dict(path=path, before=left, after=right)]
    if isinstance(left, dict):
        for key in sorted(left.keys() | right.keys()):
            if key not in left or key not in right:
                rows.append(dict(path=path + '/' + key, before=left.get(key), after=right.get(key)))
            else:
                rows.extend(differences(left[key], right[key], path + '/' + key, limit))
            if len(rows) >= limit:
                break
    elif isinstance(left, list):
        if len(left) != len(right):
            return [dict(path=path, before_length=len(left), after_length=len(right))]
        for i, (a, b) in enumerate(zip(left, right)):
            rows.extend(differences(a, b, path + '/' + str(i), limit))
            if len(rows) >= limit:
                break
    elif left != right:
        rows.append(dict(path=path, before=left, after=right))
    return rows[:limit]


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole resource lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--diagnostic-output', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    diag = args.diagnostic_output.resolve()
    if diag.exists():
        raise ValueError('Fresh preservation diagnostic required')
    diag.mkdir(parents=True)
    result = dict(schema='bomberman-original-grab-author-preservation-observer-v1',
                  observer_only=True, author_guard_or_return_values_changed=False,
                  asset_observations=[], changed_original_Actions=[], author_completed=False)
    original_assets, original_record = A.assets, A.record
    baseline_assets = None
    baseline_records = {}
    owned = json.loads((A.PACKAGE / 'animation_sources.json').read_bytes())['owned']
    old_names = {r['action'] for r in owned.values()}

    def save():
        (diag / 'preservation.json').write_text(json.dumps(A.plain(result), indent=2) + '\n', encoding='utf-8')

    def observe_assets(rig):
        nonlocal baseline_assets
        actual = original_assets(rig)
        plain = A.plain(actual)
        caller = sys._getframe(1)
        main_frame = caller.f_back if caller.f_code.co_name == 'preserved' else caller
        slot = rig.animation_data.action_slot
        row = dict(phase=caller.f_locals.get('phase', 'initial'),
                   frame=A.bpy.context.scene.frame_current,
                   subframe=A.bpy.context.scene.frame_subframe,
                   active_Action=rig.animation_data.action.name if rig.animation_data.action else None,
                   action_slot=dict(identifier=getattr(slot, 'identifier', None),
                                    handle=getattr(slot, 'handle', None)) if slot else None)
        if baseline_assets is None:
            baseline_assets = plain
        row['actual_asset_differences'] = differences(baseline_assets, plain)
        row['actual_asset_digests'] = dict(before=A.digest(baseline_assets), after=A.digest(plain))
        old_modes = main_frame.f_locals.get('modes')
        if old_modes:
            row['rotation_mode_differences'] = [dict(bone=b.name, before=old_modes[b.name], after=b.rotation_mode)
                                               for b in rig.pose.bones if old_modes[b.name] != b.rotation_mode]
        # The original guard short-circuits. Observe all old Action operands
        # independently even when its asset or mode operand refuses first.
        actual_records = {name: original_record(A.bpy.data.actions[name]) for name in sorted(old_names)}
        expected_digests = main_frame.f_locals.get('old', {})
        row['all_old_Action_operands'] = [
            dict(name=name, expected_sha256=expected_digests.get(name), actual_sha256=A.digest(record),
                 differences=differences(baseline_records[name], A.plain(record)))
            for name, record in actual_records.items()]
        row['guard_operands'] = dict(
            assets_exact=not row['actual_asset_differences'],
            rotation_modes_exact=not row.get('rotation_mode_differences', []),
            original_Action_digests_exact=all(r['expected_sha256'] == r['actual_sha256']
                                             for r in row['all_old_Action_operands']))
        joins = main_frame.f_locals.get('source_joins')
        if joins is not None:
            row['actual_source_joins_before_refusal'] = joins
        result['asset_observations'].append(row)
        save()
        return actual

    def observe_record(action):
        actual = original_record(action)
        if action.name in old_names:
            plain = A.plain(actual)
            if action.name not in baseline_records:
                baseline_records[action.name] = plain
            elif plain != baseline_records[action.name]:
                result['changed_original_Actions'].append(
                    dict(name=action.name, differences=differences(baseline_records[action.name], plain)))
                save()
        return actual

    A.assets, A.record = observe_assets, observe_record
    sys.argv = [str(A.__file__), '--', '--readiness', str(args.readiness), '--output', str(args.output)]
    try:
        A.main()
        result['author_completed'] = True
    except BaseException as error:
        result['original_exception'] = dict(type=type(error).__name__, message=str(error))
        raise
    finally:
        A.assets, A.record = original_assets, original_record
        result['original_author_sha256'] = hashlib.sha256(Path(A.__file__).read_bytes()).hexdigest()
        result['observer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        save()


if __name__ == '__main__':
    main()
