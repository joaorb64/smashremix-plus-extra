"""Append only the reviewed captured Action to the actual lower-grab source55.

Private source merge, not packet/package export. All55 existing Action records,
the complete selected asset record, and all protected input files must survive.
The captured Action is loaded alone from saved54; no rig/mesh/image is imported.
"""
import argparse
import ast
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import re
import sys
import textwrap
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
site = ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
import numpy as np
from mathutils import Matrix
from scripts.bomberman import study_captured_torso_tuck_v1 as H

SCHEMA = 'bomberman-actual55-plus-reviewed-captured-action-source56-v3'
LOWER_SHA = '9d60c7a6188e3b9703ac9d63b8b5b6870228d69ac32e79b58e1d302aa9891bf7'
LOWER_SCENE_SHA = '1813f5192fe635f9472ed67410233a428f6b73ee116ac88940c211fe64908c6e'
AUTHOR_SHA = '4f14ffc45d18ec510e18fc289af9d08ac9dd5a6ab21ec171232cf8ecdd8d799e'
CAPTURED_SCENE_SHA = 'f04228f878d9d1af6ea6dd1605312e97d3f689e7d4a5ea1c20d77da645f7ca95'
SAMPLES_SHA = '0911746040461b226b49aa90cc2b577d076a303b8720af8fcbe3abb719125c36'
CONTROL_SHA = '28cf64ec0d6bb7269f489206504a57ea683415a48d8dab9562e6caf715f29942'
BUILD_SHA = '7cc569ae2566abff24a3ffa4e3666a01994dc74020b11d800bb15560996715d7'
ACTION_SHA = 'e51e8e4fa59979b2ce7c5a9874ab8e2eec0cacc847af5de8344f778fb9cef743'
HELPERS = ('scripts/bomberman/author_combined_capture_source56_v3.py',
    'scripts/bomberman/author_combined_capture_source56_v2.py',
    'scripts/bomberman/diagnose_combined_capture_append_v1.py',
    'scripts/bomberman/diagnose_combined_capture_append_v2.py',
    'scripts/bomberman/author_combined_capture_source56_v1.py',
    'scripts/bomberman/study_captured_torso_tuck_v1.py',
    'scripts/bomberman/sample_captured_torso_tuck_v1.py',
    'scripts/bomberman/study_grab_lower_reach_v6.py', *H.HELPERS)


def file_hash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fractional_sample():
    """Same one-call frame/subframe adaptation as the passed54 sampler."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(H._GameSpace.sample)))
    before = ast.dump(ast.parse('bpy.context.scene.frame_set(fr)', mode='eval').body, include_attributes=False)
    changes = []
    class Frame(ast.NodeTransformer):
        def visit_Call(self, node):
            if ast.dump(node, include_attributes=False) == before:
                changes.append(node.lineno)
                return ast.copy_location(ast.parse(
                    'bpy.context.scene.frame_set(math.floor(fr),subframe=float(fr-math.floor(fr)))', mode='eval').body, node)
            return self.generic_visit(node)
    tree = ast.fix_missing_locations(Frame().visit(tree))
    H.need(len(changes) == 1, 'Exact one fractional frame adaptation required')
    namespace = dict(H._GameSpace.sample.__globals__, math=math)
    exec(compile(tree, '<private exact56 fractional GS.sample>', 'exec'), namespace)
    return namespace['sample']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('source-package', 'lower-study', 'captured-study', 'captured-samples', 'capture', 'native-control', 'output'):
        p.add_argument('--'+n, type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    H.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    source, lower_dir, captured_dir, samples_dir, capture, native_path = (
        H.path(getattr(args, n)) for n in ('source_package', 'lower_study', 'captured_study',
            'captured_samples', 'capture', 'native_control'))
    out = H.path(args.output, True)
    H.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own source56 output required')
    for protected in (source, lower_dir, captured_dir, samples_dir, capture, native_path.parent):
        H.need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
               'Source56 output overlaps protected inputs')
    evidence = {
        lower_dir/'source-lunge-study.json': LOWER_SHA,
        captured_dir/'capture-body-study.json': AUTHOR_SHA,
        samples_dir/'source-samples.json': SAMPLES_SHA,
        native_path: CONTROL_SHA, capture/'build.json': BUILD_SHA}
    H.need(all(file_hash(path) == want for path, want in evidence.items()), 'Exact completed source/native receipts required')
    lower, author, samples, native, build = (json.loads(path.read_bytes()) for path in evidence)
    transport_path = H.path(ROOT/'artifacts/bomberman/combined-capture-append-witness-20261208-v2/append-witness.json')
    transport_sha = '7ff0725dc2b77f430e45e4eedf95516b5c68dd0e3ec85b5ea937134d087d5334'
    transport_raw = transport_path.read_bytes()
    H.need(H.sha(transport_raw) == transport_sha, 'Exact actual append-only retention witness required')
    transport = json.loads(transport_raw)
    H.need(transport['completed'] is True and transport['source56_qualified'] is False
        and transport['expected_action_direct_sealed54'] is True
        and transport['companion_final_protection']['all_exact'] is True
        and all(transport['own_final_protection'].values()), 'Protected source-unqualified transport witness required')
    evidence[transport_path] = transport_sha

    for receipt in (lower, author):
        H.need(receipt['passed'] is True and receipt['source_saved'] is True
            and not receipt['final_protection']['errors'] and all(receipt['final_protection']['checks'].values()),
            'Protected saved source studies required')
    H.need(lower['source_Actions'] == 55 and lower['candidate_sha256'] == LOWER_SCENE_SHA
        and author['source_Actions'] == 54 and author['candidate_sha256'] == CAPTURED_SCENE_SHA
        and author['action'] == H.ACTION and author['action_record_sha256'] == ACTION_SHA,
        'Exact55 and single-action54 source roles required')
    H.need(lower['original53_Action_sha256'] == author['original53_Action_records']
        and lower['assets_sha256'] == author['assets_sha256'], 'The two actual source roles do not share protected53/assets')
    H.need(samples['passed'] is True and samples['author_sha256'] == AUTHOR_SHA
        and samples['scene_sha256'] == CAPTURED_SCENE_SHA and samples['all13_quarters_finite'] is True
        and samples['all4_integer_readbacks_exact'] is True and samples['held_suffix_exact'] is True
        and samples['final_protection']['all_exact'] is True, 'Actual source54 complete readback required')
    H.need(native['schema'] == 'bomberman-private278-capture-alignment-native-control-v1'
        and native['passed'] is True and native['alignment_transaction']['passed'] is True
        and len(native['alignment_transaction']['one_extra_alignment']) == 1
        and native['alignment_transaction']['all_ensure_once'] is True and native['isolated_guard_controls']['passed'] is True
        and native['subject']['build_sha256'] == BUILD_SHA and native['subject']['new_captured_posture_bound'] is False,
        'Actual runtime-only alignment controls must precede the merged source study')
    H.need(build['schema'] == 'bomberman-private-capture-wait-alignment278-compiled-v1' and build['passed'] is True
        and not build['final_protection']['errors'] and all(build['final_protection']['checks'].values())
        and build['rom_sha256'] == native['subject']['rom_sha256']
        and build['symbols_sha256'] == native['subject']['symbols_sha256'], 'Actual matching protected278 build required')
    protected_source = dict(H.V2.guard_v2(source).source_files)
    H.need({n: H.sha(raw) for n, raw in protected_source.items()} == author['source275_RAW'] == build['canonical275_RAW'],
           'Actual original275 source differs')
    inputs = H.V2.snapshot(capture/'inputs', 278)
    H.need({n: H.sha(raw) for n, raw in inputs.items()} == build['source_inputs_RAW'] == native['subject']['source278_RAW'],
           'Actual full278 source differs')
    lower_scene, captured_scene = H.path(lower['candidate']), H.path(author['candidate'])
    H.need(lower_scene.is_relative_to(lower_dir) and captured_scene.is_relative_to(captured_dir)
        and file_hash(lower_scene) == LOWER_SCENE_SHA and file_hash(captured_scene) == CAPTURED_SCENE_SHA,
        'Actual saved source scenes differ')
    evidence.update({lower_scene: LOWER_SCENE_SHA, captured_scene: CAPTURED_SCENE_SHA})
    helper_paths = {H.path(ROOT/n) for n in set(HELPERS) | set(lower['helpers']) | set(author['helpers']) | set(build['helpers'])}
    helpers = {str(path): file_hash(path) for path in helper_paths}
    H.need(all(file_hash(H.path(ROOT/n)) == want for r in (lower, author, build) for n, want in r['helpers'].items()),
           'Frozen source/native helper context changed')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema=SCHEMA, passed=False, source_saved=False, installed=False,
        packet_or_build_or_native_posture_or_GPU_accepted=False, source_Actions=56,
        actual_lower55_author_sha256=LOWER_SHA, actual_captured54_author_sha256=AUTHOR_SHA,
        native_runtime_alignment_control_sha256=CONTROL_SHA, native_runtime_only_build_sha256=BUILD_SHA,
        source275_RAW={n: H.sha(raw) for n, raw in protected_source.items()},
        source278_RAW={n: H.sha(raw) for n, raw in inputs.items()}, helpers=helpers,
        captured_Action=H.ACTION, captured_Action_record_sha256=ACTION_SHA,
        source_packet_flags_or_bindings_modified=False,
        limits=['Only one Action is appended from actual54 to actual55; no rig/mesh/image/scene is imported.',
            'Source Action metadata stays unchanged; future F32 packet flags and consumer are a separate contract.',
            'Exact13 sampled matrices preserve the reviewed source, not independent curve/packet/native contact acceptance.'])
    try:
        bpy.ops.wm.open_mainfile(filepath=str(lower_scene), load_ui=False)
        rig = bpy.data.objects['fighter']; gs = H._GameSpace.make(H.REFERENCE)
        H.need(gs is not None and gs.arm == rig and len(bpy.data.actions) == 55 and H.ACTION not in bpy.data.actions,
               'Actual55 source scene required')
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']); gs.sample(0); bpy.context.view_layer.update()
        old = {a.name: H.A.digest(H.A.record(a)) for a in bpy.data.actions}
        expected = dict(lower['original53_Action_sha256'])
        expected.update({r['action']: r['record_sha256'] for r in lower['variants'].values()})
        H.need(old == expected and len(expected) == 55, 'Actual all55 Action records differ')
        control = H.capture_control_pose(gs)
        assets = H.I.asset_records(rig); asset_sha = H.A.digest(assets)
        H.need(asset_sha == lower['assets_sha256'], 'Selected55 assets differ at complete original control context')
        owners = H.material_users()
        expected_owners = lower['saved_material_users_readback']
        actual_ownership_digest = H.A.digest(owners)
        expected_ownership_digest = H.A.digest(expected_owners)
        report['historical_source55_material_ownership'] = dict(actual=owners, expected=expected_owners,
            actual_full_canonical_digest=actual_ownership_digest,
            expected_full_canonical_digest=expected_ownership_digest,
            boundary='Only JSON tuple/list representation is canonicalized; all fields/users/fake flags retained')
        H.need(actual_ownership_digest == expected_ownership_digest, 'Original55 material ownership differs')
        def protect(stage):
            H.restore_control_pose(gs, control)
            H.need({n: H.A.digest(H.A.record(bpy.data.actions[n])) for n in old} == old, 'An existing55 Action changed')
            actual = H.I.asset_records(rig)
            if H.A.digest(actual) != asset_sha:
                report.setdefault('asset_differences', {})[stage] = H.asset_leaf_differences(assets, actual)
                raise ValueError('Complete original asset record differs: '+stage)
            H.need(H.material_users() == owners, 'Material ownership or fake-user flags changed')
            report.setdefault('restored_complete_asset_checks', []).append(stage)
        with bpy.data.libraries.load(str(captured_scene), link=False) as (available, loaded):
            H.need(H.ACTION in available.actions, 'The exact captured Action is absent from saved54')
            loaded.actions = [H.ACTION]
        action = loaded.actions[0]
        before_transport = H.A.record(action) if action is not None else None
        H.need(action is not None and action.library is None and action.name == H.ACTION
            and len(bpy.data.actions) == 56 and H.A.digest(before_transport)
            == '4b2edb31fae00153494a73e9d28e5eab638282d7e5ecf7f877c61059450e81ec',
            'Only the witnessed standalone new-Action transport is supported')
        transport_difference = H.asset_leaf_differences(
            transport['observation']['expected_straight_from_sealed54'], json.loads(H.A.canonical(before_transport)))
        H.need(transport_difference == transport['observation']['leaf_differences']
            == dict(total_differing_leaves=1,
                first100_exact_leaves=[dict(path=['fake'], before=True, after=False)]),
            'Transport differs beyond the one proven new-Action retention flag')
        action.use_fake_user = True
        after_transport = H.A.record(action)
        H.need(H.A.digest(after_transport) == ACTION_SHA, 'Full authored Action record must be exact after retention transport')
        report['new_Action_retention_transport'] = dict(authority_sha256=transport_sha,
            before=before_transport, after=after_transport, exact_difference=transport_difference,
            only_new_imported_Action_fake_user_restored=True,
            before_digest=H.A.digest(before_transport), after_digest=H.A.digest(after_transport))

        H.need(action is not None and action.library is None and action.name == H.ACTION
            and len(bpy.data.actions) == 56 and H.A.digest(H.A.record(action)) == ACTION_SHA,
            'Exact standalone captured Action did not append')
        for curve in H.A.curves(action):
            match = re.fullmatch(r'pose\.bones\["([^"]+)"\]\.(location|rotation_quaternion|scale)', curve.data_path)
            H.need(match is not None and match[1] in gs.bones, 'Captured Action has an unsupported external channel')
        protect('after-Action-only-append')
        sample_at = fractional_sample()
        def readback(stage):
            gs.use(bpy.data.actions[H.ACTION]); rows = []
            for expected_row in [*samples['samples'], *samples['held_suffix']]:
                clock = expected_row['clock']
                local = {n: H.I.matrix(Matrix(m.tolist())) for n, m in sample_at(gs, clock).items()}
                H.need(all(np.isfinite(m).all() for m in local.values()), 'Nonfinite merged source pose')
                H.need(local == expected_row['source_local'], 'Merged source matrix differs from actual54 at '+str(clock))
                rows.append(dict(clock=clock, source_local=local))
            report.setdefault('captured_readbacks', {})[stage] = rows
            protect(stage)
        readback('merged-before-save')
        candidate = out/'bomberman-lower-grab-captured-tuck-source56.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        candidate_sha = file_hash(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        rig = bpy.data.objects['fighter']; gs = H._GameSpace.make(H.REFERENCE)
        H.need(gs is not None and gs.arm == rig and len(bpy.data.actions) == 56
            and H.A.digest(H.A.record(bpy.data.actions[H.ACTION])) == ACTION_SHA, 'Saved56 Action readback differs')
        readback('saved56-reload')
        report.update(passed=True, source_saved=True, candidate=str(candidate), candidate_sha256=candidate_sha,
            protected55_Action_records=old, protected53_Action_records=lower['original53_Action_sha256'],
            assets_sha256=asset_sha, material_ownership=owners, complete_original_control_context=control,
            all55_actions_exact=True, captured_Action_exact=True,
            all13_quarters_and_held4_5_8_exact=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        primary = sys.exc_info()[1]; checks = {}; errors = []
        for name, fn in (
            ('original275_RAW_exact', lambda: H.V2.snapshot(source, 275) == protected_source),
            ('actual_runtime_source278_RAW_exact', lambda: H.V2.snapshot(capture/'inputs', 278) == inputs),
            ('all_input_receipts_and_source_scenes_exact', lambda: all(file_hash(path) == want for path, want in evidence.items())),
            ('declared_helpers_exact', lambda: all(file_hash(Path(path)) == want for path, want in helpers.items()))):
            try:
                checks[name] = bool(fn())
            except BaseException as e:
                checks[name] = False; errors.append(name+': '+repr(e))
        report['final_protection'] = dict(checks=checks, errors=errors, all_exact=all(checks.values()) and not errors)
        report['passed'] = report['passed'] and report['final_protection']['all_exact']
        with (out/'combined-source56.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False); stream.write('\n')
        if primary is None:
            H.need(report['passed'], 'Merged source56 protection failed')
    print(json.dumps(dict(passed=True, source_Actions=56, candidate_sha256=candidate_sha)))


if __name__ == '__main__':
    main()
