"""Diagnostic only: record new-RUN comparison, retain original refusal, no stage output.

First call: exact current95 plus explicit actual study. Repeat: only the private
97 package and a fresh donor; no study, artifact overlay or external proof lookup.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero import run_articulated_private_contract_v1 as C
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.author_run_articulated_study_v2 import context_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.dash_data import native_clip as dash_clip


def make_profile(package, study, old, raw):
    paths = {'authoring': study/'candidate/authoring.json', 'prefix': study/'candidate/prefix.json',
        'byte_review': study/'independent-byte-review-v2.json',
        'visual_review': study/'critical-visual-review-v2.json', 'encoding': study/'media/encoding.json'}
    texts = {}
    for name, path in paths.items():
        if C.sha(path) != C.PINS[name]:
            raise ValueError('Exact actual study evidence required: ' + name)
        texts[name] = path.read_text(encoding='utf-8')
    profile = dict(schema=C.PROFILE_SCHEMA, scene=C.SCENE, action=C.ACTION,
        historical_source='subzero.blend', predecessor95_RAW=raw,
        historical_manifest_patch=dict(schema=old['schema'], RUN=old['animations']['RUN'], files=old['files']),
        historical_bindings_RAW=C.safe(package,'animation_sources.json').read_text(encoding='utf-8'),
        historical_RUN_hex=C.safe(package,'animations/RUN.bin').read_bytes().hex(),
        evidence_RAW=texts, native_or_public_accepted=False)
    C.validate_profile(profile)
    author = json.loads(texts['authoring'])
    source = Path(author['candidate']).resolve()
    if not source.is_relative_to(study) or C.sha(source) != C.SOURCE60:
        raise ValueError('Actual study source changed or is outside the explicit study')
    if author['source_external_image_transport']:
        raise ValueError('This exact source60 has no external image dependencies; do not infer portability')
    return profile, source


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy-resource lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=ROOT/'extra_characters/SubZero')
    parser.add_argument('--study-dir', type=Path, help='First95 only; forbidden for a private97 repeat')
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    package, output, report_path = args.package.resolve(), args.output_dir.resolve(), args.report.resolve()
    args.donor_dir = args.donor_dir.resolve()
    if args.study_dir is not None:
        args.study_dir = args.study_dir.resolve()
    read_roots = [package, args.donor_dir] + ([args.study_dir] if args.study_dir else [])
    # This gate precedes any attempt to create a receipt. An invalid report path
    # is reported only to the job log; writing it would violate input ownership.
    if (report_path.exists() or not report_path.is_relative_to((ROOT/'artifacts/subzero').resolve())
            or any(report_path.is_relative_to(root) for root in read_roots)):
        raise ValueError('Report must be fresh and outside every package/source/donor read root')
    source = None
    paths = {'producer': Path(__file__), 'contract': ROOT/'scripts/subzero/run_articulated_private_contract_v1.py',
        'donor_main': args.donor_dir/'main.bin', 'donor_model': args.donor_dir/'character.bin',
        'historical_source59': package/'subzero.blend'}
    def fingerprints():
        result = {}
        for name, path in paths.items():
            try:
                result[name] = dict(path=str(path), bytes=path.stat().st_size, sha256=C.sha(path))
            except (OSError, ValueError) as exc:
                result[name] = dict(path=str(path), unavailable=type(exc).__name__+': '+str(exc))
        return result
    initial = fingerprints()
    report = dict(schema='subzero-run-private-export-comparison-witness-v1', passed=False,
        output=str(output), compiled_native_heap_GPU_public_dispatch_or_install_accepted=False)
    failure = None
    try:
        if (output.exists() or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())
                or report_path.is_relative_to(output)
                or any(output.is_relative_to(root) or root.is_relative_to(output) for root in read_roots)):
            raise ValueError('Fresh output must be disjoint from every input read root and report')
        before = C.inventory(package)
        if C.PROFILE in before:
            if args.study_dir is not None:
                raise ValueError('Private97 repeat reads only owned source/profile, never study folders')
            view = C.guard(package)
            profile, old = view['profile'], view['historical95_manifest']
            source = C.safe(package, C.SCENE)
            mode = 'standalone-owned97-repeat'
        else:
            if args.study_dir is None or len(before) != 95:
                raise ValueError('First trial requires exact95 plus actual explicit study')
            C.LEGACY.outer_guard(package)
            old = C.read(C.safe(package,'export-manifest.json'))
            if C.encode(old) != C.safe(package,'export-manifest.json').read_bytes() or C.sha(package/'export-manifest.json') != C.MANIFEST95:
                raise ValueError('Exact original95 manifest RAW required')
            profile, source = make_profile(package, args.study_dir.resolve(), old, before)
            mode = 'explicit95-to-private97'
        paths['active_source60'] = source
        initial['active_source60'] = fingerprints()['active_source60']
        records = C.validate_profile(profile)
        original_bindings = json.loads(profile['historical_bindings_RAW'])
        original_bindings = {s:r for s,r in original_bindings.items() if isinstance(r,dict) and 'action' in r}
        if len(original_bindings) != 59 or set(original_bindings) != set(old['animations']):
            raise ValueError('Complete original59 slot identity required')
        layout = load_profile(C.safe(package,'profile.json'))

        def open_source(path):
            bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
            scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
            rig.animation_data.action = None
            for b in rig.pose.bones:
                b.matrix_basis = Matrix.Identity(4)
            idle = bpy.data.actions[original_bindings['IDLE']['action']]
            rig.animation_data.action = idle
            rig.animation_data.action_slot = idle.slots[0]
            scene.frame_set(0)
            bpy.context.view_layer.update()
            return scene, rig

        historical_source = C.safe(package,'subzero.blend')
        if C.sha(historical_source) != C.SOURCE59:
            raise ValueError('Keep the real physical historical59 source')
        scene, rig = open_source(historical_source)
        old_snapshot, old_context = snapshot(), context_record()
        if len(old_snapshot['actions']) != 59:
            raise ValueError('The historical source must really contain original59 Actions')
        scene, rig = open_source(source)
        new_snapshot, new_context = snapshot(), context_record()
        if (C.sha(source) != C.SOURCE60 or compare(old_snapshot,new_snapshot)
                or set(new_snapshot['actions']) != set(old_snapshot['actions']) | {C.ACTION}):
            raise ValueError('Source60 changed an original59 Action/art/rig/pixel/property')
        del new_context['actions'][C.ACTION]
        if C.encode(new_context) != C.encode(old_context):
            raise ValueError('Original constraints/modes/modifiers/NLA/Action metadata changed')
        main, model, model_report = export_model(layout, rig,
            (args.donor_dir/'main.bin').read_bytes(), (args.donor_dir/'character.bin').read_bytes())
        main, requests, unused = append_bullet_dependency(layout, main)
        geometry_outputs = {'main.bin':main, 'character.bin':model, 'main_reqlist.txt':requests}
        for name, binary in geometry_outputs.items():
            if binary != C.safe(package,name).read_bytes() or C.digest(binary) != profile['predecessor95_RAW'][name]:
                raise ValueError('Fresh source/model/Main export changed original geometry/resource: ' + name)
        if model_report['triangles'] != 741 or len(model_report['textures']) != 32:
            raise ValueError('Full741 selected mesh and32 diffuse payloads required')
        air_reference = air_record(C.read(C.safe(package,'air-source.json')), 'reference')

        def export_slot(slot, action):
            binary, detail = export_action(layout, rig, action, loop=original_bindings[slot]['loop'])
            if slot == 'DASH_ATTACK':
                dash = old['dash_authoring']
                binary = dash_clip(binary, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
            elif slot in AIR:
                binary = air_clip(slot, binary, air_reference)
            return binary, detail

        active, historical_hashes = {}, {}
        for slot, row in original_bindings.items():
            binary, unused = export_slot(slot, bpy.data.actions[row['action']])
            path = 'animations/' + slot + '.bin'
            expected = (bytes.fromhex(profile['historical_RUN_hex']) if slot == 'RUN'
                        else C.safe(package,path).read_bytes())
            if binary != expected or C.digest(binary) != profile['predecessor95_RAW'][path]:
                raise ValueError('Original59 source-native reexport differs: ' + slot)
            historical_hashes[slot], active[slot] = C.digest(binary), binary
        new_run, new_report = export_slot('RUN', bpy.data.actions[C.ACTION])
        expected_report = records['authoring']['candidate_native']
        keys = sorted(set(new_report) | set(expected_report))
        differences = []
        for key in keys:
            if key not in new_report or key not in expected_report:
                differences.append(dict(key=key, actual_present=key in new_report, expected_present=key in expected_report))
            elif type(new_report[key]) is not type(expected_report[key]) or new_report[key] != expected_report[key]:
                differences.append(dict(key=key, actual_type=type(new_report[key]).__name__,
                    expected_type=type(expected_report[key]).__name__, actual=new_report[key], expected=expected_report[key]))
        report['diagnostic_only_no_package_write'] = True
        report['all59_historical_reexport_sha256'] = historical_hashes
        report['fresh_Main_model_requests_exact'] = {name:C.digest(data) for name,data in geometry_outputs.items()}
        report['candidate_comparison'] = dict(actual_sha256=C.digest(new_run), expected_sha256=C.NEW_RUN,
            actual_bytes=len(new_run), actual_binary_hex=new_run.hex(), actual_report=new_report,
            expected_report=expected_report, actual_key_order=list(new_report), expected_key_order=list(expected_report),
            typed_field_differences=differences, original_ordered_encode_equal=C.encode(new_report)==C.encode(expected_report),
            sorted_typed_encode_equal=json.dumps(new_report,sort_keys=True,allow_nan=False)==json.dumps(expected_report,sort_keys=True,allow_nan=False),
            binary_matches_actual_reviewed_SHA=C.digest(new_run)==C.NEW_RUN)
        if C.digest(new_run) != C.NEW_RUN or C.encode(new_report) != C.encode(records['authoring']['candidate_native']):
            raise ValueError('Actual new RUN source/native differs from reviewed source60')
        raise ValueError('Diagnostic comparison recorded; no package write permitted')
        markers = [[m.name,m.frame] for m in bpy.data.actions[C.ACTION].pose_markers]
        if markers != old['animations']['RUN']['markers']:
            raise ValueError('RUN timing/footstep/loop markers changed')
        active['RUN'] = new_run
        # Export helpers restore their source context; compare in identical Idle0.
        rig.animation_data.action = bpy.data.actions[original_bindings['IDLE']['action']]
        rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        scene.frame_set(0)
        bpy.context.view_layer.update()
        if compare(new_snapshot,snapshot()) or C.sha(source) != C.SOURCE60:
            raise ValueError('Read-only export changed source context/data/bytes')
        output.mkdir(parents=True)
        for name in profile['predecessor95_RAW']:
            if name in C.OVERLAYS:
                continue
            target = output/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(package,name),target)
        for name, binary in geometry_outputs.items():
            (output/name).write_bytes(binary)
        for slot, binary in active.items():
            (output/'animations'/f'{slot}.bin').write_bytes(binary)
        (output/C.SCENE).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,output/C.SCENE)
        (output/C.PROFILE).write_bytes(C.encode(profile))
        (output/'animation_sources.json').write_bytes(C.encode(C.bindings(profile)))
        (output/'export-manifest.json').write_bytes(C.encode(C.manifest(output,profile,old)))
        final = C.guard(output)
        if before != C.inventory(package) or C.sha(historical_source) != C.SOURCE59 or C.sha(source) != C.SOURCE60:
            raise ValueError('Export changed an input package/source')
        report = dict(schema='subzero-run-private-export-comparison-witness-v1', passed=True,
            producer_sha256=C.sha(Path(__file__)), contract_sha256=C.sha(ROOT/'scripts/subzero/run_articulated_private_contract_v1.py'),
            mode=mode, source60_sha256=C.SOURCE60, historical_source59_sha256=C.SOURCE59,
            original95_inputs_RAW=profile['predecessor95_RAW'], actual_input_package_RAW=before,
            active_slots59=list(active), all59_historical_native_exports=historical_hashes,
            all_other58_packets_RAW_exact=True, fresh_source_model_Main_RAW_exact=True,
            generated97_RAW=final['RAW'], new_RUN_report=new_report,
            donor_inputs_RAW={n:C.sha(args.donor_dir/n) for n in ('main.bin','character.bin')},
            output=str(output), compiled_native_heap_GPU_public_dispatch_or_install_accepted=False)
    except BaseException as exc:
        failure = exc
        report.update(passed=False, exception_type=type(exc).__name__, exception=str(exc),
            traceback=''.join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    finally:
        final = fingerprints()
        unchanged = initial == final
        report['readset_before'] = initial
        report['readset_after'] = final
        report['source_helper_donor_readset_unchanged'] = unchanged
        if not unchanged and failure is None:
            failure = ValueError('Source/helper/donor bytes changed during read-only export')
            report.update(passed=False, exception_type=type(failure).__name__, exception=str(failure))
        report_path.parent.mkdir(parents=True,exist_ok=True)
        # Resolve again after creating parents; do not follow a late alias into
        # an input namespace or overwrite an existing receipt.
        if report_path.resolve() != report_path or any(report_path.resolve().is_relative_to(root) for root in read_roots):
            raise ValueError('Report parent resolution changed; no receipt written')
        with report_path.open('xb') as stream:
            stream.write(C.encode(report))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(json.dumps(dict(passed=True, files=len(report['generated97_RAW']), active_slots=len(report['active_slots59']),
        protected_old_paths=92, new_RUN_sha256=C.NEW_RUN, native_or_public_accepted=False)))


if __name__ == '__main__':
    main()
