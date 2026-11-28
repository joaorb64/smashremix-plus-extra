"""Read-only exact saved source/JSON container witness after repair guard failure."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex.rotary_motion_v2 import previous_evidence, OLD_CANDIDATE
from scripts.trex.source_motion import baseline, SourceScene, assets, action_fingerprint, sha, need


def differences(actual, saved, path='$'):
    """Record container representation separately from any value/schema change."""
    types, values = [], []
    if type(actual) is not type(saved):
        types.append(dict(path=path, actual=type(actual).__name__, saved=type(saved).__name__))
    if isinstance(actual, dict) and isinstance(saved, dict):
        if set(actual) != set(saved):
            values.append(dict(path=path, reason='dictionary keys differ'))
        else:
            for key in actual:
                t, v = differences(actual[key], saved[key], path + '/' + key)
                types.extend(t); values.extend(v)
    elif isinstance(actual, (tuple, list)) and isinstance(saved, (tuple, list)):
        if len(actual) != len(saved):
            values.append(dict(path=path, reason='sequence length differs'))
        else:
            for i, (left, right) in enumerate(zip(actual, saved)):
                t, v = differences(left, right, path + '/' + str(i))
                types.extend(t); values.extend(v)
    elif actual != saved:
        values.append(dict(path=path, reason='scalar value differs', actual=repr(actual), saved=repr(saved)))
    return types, values


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole resource lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-repair-saved-source-JSON-guard-witness-v1', diagnosis_completed=False,
        source_saved=False, source_changed=False, repair_or_physical_or_native_accepted=False)
    try:
        import bpy
        old, witness = previous_evidence()
        proof, bench, ledger = baseline(ROOT / 'artifacts/trex/source-rig-v1', ROOT / 'artifacts/trex/native33-feasibility-v2')
        failed = ROOT / 'artifacts/trex/source-motion-v2/authoring.json'
        failed_bytes = failed.read_bytes()
        failed_record = json.loads(failed_bytes)
        need(not failed_record['saved_readback_passed'] and not failed_record['rotary_key_and_handle_signs_only'],
            'Preserve actual failed repair result')
        need(sha(old['candidate']) == OLD_CANDIDATE, 'Original saved source bytes changed')
        bpy.ops.wm.open_mainfile(filepath=str(old['candidate']), load_ui=False)
        scene = SourceScene(proof, bench, ledger)
        actual = assets()
        actual_actions = {a.name: action_fingerprint(a) for a in bpy.data.actions}
        expected_actions = {r['action']: r['sha256'] for r in old['source43_actions'].values()}
        type_rows, value_rows = differences(actual, old['preserved_assets'])
        serialized = json.loads(json.dumps(actual, allow_nan=False))
        result.update(actual_scene_clock=dict(fps=bpy.context.scene.render.fps, fps_base=bpy.context.scene.render.fps_base),
            source43_bones=len(scene.rig.data.bones), positive_skin_roles=len(scene.positive), actual_five_guns=len(scene.muzzles),
            actual_Action_sha256=actual_actions, all_original_two_Action_fingerprints_exact=actual_actions == expected_actions,
            original_literal_asset_equality=actual == old['preserved_assets'],
            all_asset_keys_lengths_and_scalar_values_exact=not value_rows,
            JSON_roundtrip_assets_exact=serialized == old['preserved_assets'],
            representation_differences=type_rows, value_or_schema_differences=value_rows,
            representation_changes_are_tuple_to_JSON_list_only=all(
                row['actual'] == 'tuple' and row['saved'] == 'list' for row in type_rows),
            original_candidate_sha256=sha(old['candidate']), failed_repair_sha256=sha(failed),
            helper_sha256=sha(__file__), source_guard_helper_sha256=sha(ROOT / 'scripts/trex/source_motion.py'),
            actual_assets_JSON_SHA256=__import__('hashlib').sha256(json.dumps(serialized, sort_keys=True).encode()).hexdigest(),
            saved_assets_JSON_SHA256=__import__('hashlib').sha256(json.dumps(old['preserved_assets'], sort_keys=True).encode()).hexdigest())
        need(failed.read_bytes() == failed_bytes and sha(old['candidate']) == OLD_CANDIDATE,
            'Read-only witness changed failed result or original scene')
        result['diagnosis_completed'] = True
    except BaseException:
        result['exception'] = traceback.format_exc()
        raise
    finally:
        (args.output / 'guard-diagnosis.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
