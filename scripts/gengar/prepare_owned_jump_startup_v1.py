"""Materialize two private public-role candidates from qualified source512.

The full private marker stays immutable at its origin. Both new candidates use
one compact owned_source manifest: required506-only and the same506 plus the
six already-existing optional editor backups. No canonical publication.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time
import bpy

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gengar import owned_jump_startup_v1 as O

PRIVATE_PROFILE_SHA = '9c9dc0bcf1a333aab2f22177e9c8cd9e794a8858cd244d59559adf6d578d8d23'
AUTHOR = ROOT/'scripts/gengar/author_jump_startup_v1.py'
AUTHOR_SHA = '9481ac1639690c7e7a65360ae296fefdbec9e417384c47122147f1089739fd5a'


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('source-package', 'qualification', 'runtime-report', 'runtime-report-proof', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    source, qualification, refreshed_report, report_proof, out = map(O.chain,
        (a.source_package, a.qualification, a.runtime_report, a.runtime_report_proof, a.output))
    O.need(not out.exists() and out.is_relative_to(ROOT/'artifacts')
           and not out.is_relative_to(source) and not source.is_relative_to(out), 'Fresh disjoint private output required')
    O.need(O.sha(qualification) == O.QUALIFICATION_SHA
           and O.sha(source/'jump_startup_source.json') == PRIVATE_PROFILE_SHA
           and O.sha(AUTHOR) == AUTHOR_SHA, 'Actual bounded qualification/source utilities required')
    q = json.loads(qualification.read_bytes())
    private = json.loads((source/'jump_startup_source.json').read_bytes())
    O.need(q['passed'] and not q['canonical_installed']
           and not q['GPU_postGC_floor_natural_input_hardware_or_gameplay_accepted']
           and q['source_profile_SHA256'] == PRIVATE_PROFILE_SHA,
           'Exact earned bounded source/media/repeat/compiled/native qualification required')
    before = O.inventory(source)
    O.need(len(before) == 512 and {n: h for n, h in before.items() if n != 'jump_startup_source.json'}
           == private['candidate511_RAW'], 'Exact genuine private512 source required')
    metadata = json.loads((source/'animation-actions.json').read_bytes())
    O.need(Path(bpy.data.filepath).absolute() == source/metadata['derivative_scene'],
           'Actual qualified185 saved scene must be open')
    spec = importlib.util.spec_from_file_location('_gengar_original_full_Action_record_utilities', AUTHOR)
    A = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = A
    spec.loader.exec_module(A)
    identity = O.action_identity(bpy.data.actions, A.action_record, private['original_Action_digests'])
    O.need(identity['historical184_full_record_aggregate_SHA256'] == private['original_Action_aggregate_SHA256']
           and all(identity['per_Action_SHA256'][n] == h for n, h in private['original_Action_digests'].items())
           and identity['per_Action_SHA256'][O.ACTION] == O.digest(private['trial_Action_record']),
           'Exact full historical184 and current trial Action identities required')
    payloads = {n: h for n, h in before.items() if n not in (*O.OPTIONAL_BACKUPS, 'jump_startup_source.json')}
    old = {n: h for n, h in private['original511_RAW'].items() if n not in O.OPTIONAL_BACKUPS}
    O.need(len(payloads) == len(old) == 505 and set(payloads) == set(old)
           and {n for n in old if old[n] != payloads[n]} == set(O.CHANGED)-{'runtime-report.json'},
           'Qualified private source has exactly the four native/source payload changes')
    O.need(O.sha(report_proof) == O.REPORT_REFRESH_SHA,
           'Exact independent static-model/report inventory refresh required')
    refreshed = json.loads(report_proof.read_bytes())
    O.need(refreshed['passed'] and refreshed['all_static_model_contract_geometry_material_output_and_scope_fields_exact']
           and refreshed['canonical_and_qualified_source_untouched']
           and refreshed['old_report_SHA256'] == old['runtime-report.json']
           and refreshed['fresh_report_SHA256'] == O.sha(refreshed_report)
           and len(refreshed['differences']) == 1
           and refreshed['differences'][0][0] == ['package_animations', 'files', 'HOVER_JUMP.bin', 'sha256']
           and refreshed['differences'][0][2] == payloads['animations/HOVER_JUMP.bin'],
           'Only the actual changed animation hash may differ in the regenerated model report')
    payloads['runtime-report.json'] = O.sha(refreshed_report)
    manifest = dict(schema=O.SCHEMA, required_file_count=506, payload_count=505,
        explicit_optional_backups=list(O.OPTIONAL_BACKUPS), payloads_RAW=payloads,
        historical_changed_payload_RAW={n: old[n] for n in O.CHANGED},
        historical505_payload_map_SHA256=O.digest(old), Action_identity=identity,
        native_control_recipe=private['native_control_recipe'],
        baseline_native_HOVER_JUMP_SHA256=private['original511_RAW']['animations/HOVER_JUMP.bin'],
        legacy_recipe_original_module_RAW_SHA256=O.LEGACY_GENERATOR_SHA,
        complete_original_recipe_module_AST_SHA256=O.LEGACY_MODULE_AST_SHA,
        qualification_identity=O.QUALIFICATION_SHA,
        qualification_gate_identities={n: v['SHA256'] for n, v in q['gates'].items()},
        native_scope=q['native_scope'], actual_qualified_ROM_SHA256=q['actual_ROM_SHA256'],
        actual_qualified_symbols_SHA256=q['actual_symbols_SHA256'],
        runtime_report_refresh=dict(independent_report_delta_SHA256=O.REPORT_REFRESH_SHA,
            old_report_SHA256=old['runtime-report.json'], new_report_SHA256=payloads['runtime-report.json'],
            only_changed_field=refreshed['differences'][0][0],
            static_model_contract_geometry_material_output_and_scope_fields_exact=True),
        retained_limits=['DirectAPI startup only, not natural input/postGC/draw/floor/GPU/gameplay',
            'Existing broad side silhouette and wide-arm full jump remain separate debt'],
        routine_export_requires_no_historical_artifacts=True)
    raw_manifest = (json.dumps(manifest, indent=2)+'\n').encode()
    manifest_sha = hashlib.sha256(raw_manifest).hexdigest()
    canonical = ROOT/'extra_characters/Gengar'
    canonical_before = O.inventory(canonical)
    protected = {p: O.sha(p) for p in (Path(__file__).absolute(), Path(O.__file__),
        AUTHOR, qualification, refreshed_report, report_proof,
        ROOT/'src/InputDelay.asm', ROOT/'smashremix/src/InputDelay.asm')}
    out.mkdir(parents=True)
    started = time.monotonic()
    report = dict(schema='gengar-owned506-private-materialization-v1', passed=False,
        canonical_installed=False, actual_native_scope=q['native_scope'],
        source_profile_SHA256=PRIVATE_PROFILE_SHA, source_before_RAW=before,
        public_manifest_SHA256=manifest_sha, public_manifest_bytes=len(raw_manifest), outputs={})
    try:
        for name, optional in (('core506', ()), ('physical512', O.OPTIONAL_BACKUPS)):
            target = out/name/'Gengar'
            target.mkdir(parents=True)
            for n in [*payloads, *optional]:
                dest = target/n
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(refreshed_report if n == 'runtime-report.json' else source/n, dest)
            (target/O.MARKER).write_bytes(raw_manifest)
            current = O.guard(target, manifest_sha)
            O.need(current['required_count'] == 506 and current['physical_count'] == 506+len(optional),
                   'Exact required/optional source domains differ')
            report['outputs'][name] = dict(package=str(target), required_RAW=current['required_RAW'],
                physical_RAW=current['all_RAW'], optional_RAW=current['optional_RAW'])
        O.need(report['outputs']['core506']['required_RAW'] == report['outputs']['physical512']['required_RAW'],
               'Core and optional-backup variants must have identical required506 bytes')
        report['passed'] = True
    except BaseException as e:
        report['error'] = dict(type=type(e).__name__, message=str(e))
        raise
    finally:
        checks = dict(qualified_private512_untouched=O.inventory(source) == before,
            canonical511_untouched=O.inventory(canonical) == canonical_before,
            helpers_qualification_InputDelay_untouched=all(O.sha(p) == h for p, h in protected.items()))
        report.update(protections=checks, passed=report['passed'] and all(checks.values()),
                      elapsed_seconds=time.monotonic()-started)
        (out/'materialization.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        if 'error' not in report:
            O.need(all(checks.values()), 'Protected source/helper/qualification changed')


if __name__ == '__main__':
    main()
