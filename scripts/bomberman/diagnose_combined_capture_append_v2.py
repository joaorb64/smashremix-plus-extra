"""Read sealed54 Action then observe55->56 append; stop before repair/save."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
site = ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
from scripts.bomberman import study_captured_torso_tuck_v1 as H

BASE = ROOT/'scripts/bomberman/author_combined_capture_source56_v2.py'
BASE_SHA = '57130b73d12a961e3589e6670db80d1424f1a713132e9ddaae4f8dd0aef3a191'
AUTHOR_SHA = '4f14ffc45d18ec510e18fc289af9d08ac9dd5a6ab21ec171232cf8ecdd8d799e'
SCENE_SHA = 'f04228f878d9d1af6ea6dd1605312e97d3f689e7d4a5ea1c20d77da645f7ca95'
ACTION_SHA = 'e51e8e4fa59979b2ce7c5a9874ab8e2eec0cacc847af5de8344f778fb9cef743'


class WitnessComplete(Exception):
    pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('captured-study', 'lower-study', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index('--')+1:])
    H.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing root lease required')
    study, lower, out = H.path(args.captured_study), H.path(args.lower_study), H.path(args.output, True)
    H.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own witness output required')
    author_path, lower_path = study/'capture-body-study.json', lower/'source-lunge-study.json'
    author_raw, lower_raw, base_raw = author_path.read_bytes(), lower_path.read_bytes(), BASE.read_bytes()
    H.need(H.sha(author_raw) == AUTHOR_SHA and H.sha(base_raw) == BASE_SHA, 'Exact frozen author/V2 helper required')
    author, lower_report = json.loads(author_raw), json.loads(lower_raw)
    scene, lower_scene = H.path(author['candidate']), H.path(lower_report['candidate'])
    H.need(H.sha(scene.read_bytes()) == SCENE_SHA and author['action_record_sha256'] == ACTION_SHA,
           'Actual sealed54 captured Action required')
    watched = {p: H.sha(p.read_bytes()) for p in (Path(__file__), BASE, author_path, lower_path, scene, lower_scene)}
    bpy.ops.wm.open_mainfile(filepath=str(scene), load_ui=False)
    H.need(len(bpy.data.actions) == 54 and H.ACTION in bpy.data.actions, 'Actual source54 membership differs')
    expected = H.A.record(bpy.data.actions[H.ACTION])
    H.need(H.A.digest(expected) == ACTION_SHA, 'Straight sealed54 Action record differs')
    # Execute the frozen V2 implementation in a private namespace. Only the
    # single failing guard is replaced by observation and an explicit stop.
    spec = importlib.util.spec_from_file_location('_bomberman_append_v2_witness_base', BASE)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    tree = ast.parse(base_raw); function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    hits = []
    class Observe(ast.NodeTransformer):
        def visit_Expr(self, node):
            if isinstance(node.value, ast.Call) and any(isinstance(x, ast.Constant)
                and x.value == 'Exact standalone captured Action did not append' for x in node.value.args):
                hits.append(node.lineno)
                replacement = ast.parse("""
report['append_readback_witness'] = append_observation(action, gs, old, owners)
raise WitnessComplete('Observed exact appended Action before any repair/save')
""").body
                return [ast.copy_location(n, node) for n in replacement]
            return self.generic_visit(node)
    function = ast.fix_missing_locations(Observe().visit(function))
    H.need(len(hits) == 1, 'Exact one V2 append guard must be observed')
    def observe(action, gs, old, owners):
        actual = H.A.record(action) if action is not None else None
        actual_assets = H.A.digest(H.I.asset_records(gs.arm))
        return dict(expected_straight_from_sealed54=expected, expected_digest=ACTION_SHA,
            actual_imported_record=actual, actual_digest=H.A.digest(actual) if actual is not None else None,
            leaf_differences=H.asset_leaf_differences(expected, actual),
            actual_Action_count=len(bpy.data.actions), actual_all_Action_names=sorted(bpy.data.actions.keys()),
            actual_name=action.name if action is not None else None,
            actual_library=action.library.filepath if action is not None and action.library is not None else None,
            actual_fake_user=bool(action.use_fake_user) if action is not None else None,
            existing55_Action_records_exact={n: H.A.digest(H.A.record(bpy.data.actions[n])) for n in old} == old,
            actual_full_asset_digest=actual_assets,
            expected_full_asset_digest=lower_report['assets_sha256'],
            existing_complete_assets_exact=actual_assets == lower_report['assets_sha256'],
            existing_live_material_ownership_exact=H.material_users() == owners,
            no_Action_or_retention_or_curve_or_metadata_repair=True, no_source_saved=True)
    # The V2 guard occurs immediately after append and before changing poses.
    # No pose restoration/correction is introduced into the copied function.
    module.append_observation = observe; module.WitnessComplete = WitnessComplete
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<private V2 append observation only>', 'exec'), module.__dict__)
    stopped = False
    try:
        module.main()
    except WitnessComplete:
        stopped = True
    H.need(stopped, 'Witness must stop at the declared append boundary')
    report_path = out/'combined-source56.json'; report = json.loads(report_path.read_bytes())
    H.need(report['passed'] is False and report['source_saved'] is False
        and report['final_protection']['all_exact'] is True and 'append_readback_witness' in report,
        'Expected source-unqualified protected append observation required')
    checks = {str(p): H.sha(p.read_bytes()) == want for p, want in watched.items()}
    H.need(all(checks.values()), 'Witness input changed')
    witness = dict(schema='bomberman-source56-append-transport-readback-witness-v1', completed=True,
        source56_qualified=False, source_saved=False, parent_author_report_sha256=H.sha(report_path.read_bytes()),
        frozen_V2_helper_sha256=BASE_SHA, expected_action_direct_sealed54=True,
        observation=report['append_readback_witness'], companion_final_protection=report['final_protection'],
        own_final_protection=checks)
    with (out/'append-witness.json').open('x', encoding='utf-8') as f:
        json.dump(witness, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps(dict(completed=True, source56_qualified=False,
        actual_digest=witness['observation']['actual_digest'],
        differences=witness['observation']['leaf_differences'])))


if __name__ == '__main__':
    main()
