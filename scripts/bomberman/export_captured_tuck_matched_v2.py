"""Fresh genuine278 replay plus actual56 model/all199 matched private281.

No canonical install, shared-input publication or native execution. The old
source55 subject remains explicit; the new56 role is never passed to its guard.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import captured_tuck_matched_contract_v2 as OWN
from scripts.bomberman import export_lower_grab_matched_v1 as OLD
from scripts.bomberman import capture_alignment_source_v1 as ALIGN

HELPERS = tuple(dict.fromkeys((*OLD.HELPERS,
    'scripts/bomberman/export_captured_tuck_matched_v1.py',
    'scripts/bomberman/export_captured_tuck_matched_v2.py',
    'scripts/bomberman/prepare_captured_tuck_source_v2.py',
    'scripts/bomberman/captured_tuck_matched_contract_v2.py',
    'scripts/bomberman/export_captured_tuck_base_v2.py',
    'scripts/bomberman/prepare_captured_tuck_source_v1.py',
    'scripts/bomberman/captured_tuck_matched_contract_v1.py',
    'scripts/bomberman/captured_tuck_source_contract_v1.py',
    'scripts/bomberman/export_captured_tuck_base_v1.py',
    'scripts/bomberman/extract_captured_source56_v1.py',
    'scripts/bomberman/extract_captured_source56_normals_v1.py',
    'scripts/bomberman/moves_captured_tuck_v1.py',
    'scripts/bomberman/verify_captured_source56_v1.py',
    'scripts/bomberman/author_combined_capture_source56_v3.py',
    'scripts/bomberman/study_captured_cubic16_feasibility_v2.py',
    'scripts/bomberman/study_captured_cubic16_feasibility_v1.py',
    'scripts/bomberman/study_captured_codec_precision_v1.py',
    'scripts/bomberman/capture_alignment_source_v1.py',
    'scripts/bomberman/capture_alignment_compiled_subject_v1.py',
    'scripts/bomberman/runtime/capture_wait_alignment_v1.asm',
    'scripts/mises/cubic_interval.py', 'scripts/godzilla/motion_samples.py')))


def run(argv, out, name):
    with (out/(name+'.stdout.log')).open('xb') as stdout, (out/(name+'.stderr.log')).open('xb') as stderr:
        subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for n in ('parent-capture', 'predecessor-source', 'study', 'packets', 'merged-study', 'cubic-study', 'output'):
        p.add_argument('--'+n, type=Path, required=True)
    a = p.parse_args(); OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    capture, predecessor, study, packets, merged, cubic = (OWN.chain(getattr(a, n)) for n in
        ('parent_capture', 'predecessor_source', 'study', 'packets', 'merged_study', 'cubic_study'))
    out = OWN.chain(a.output, True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own private output required')
    for protected in (capture, predecessor, study, packets, merged, cubic):
        OWN.need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)), 'Output overlaps inputs')
    checked = OWN.proposal(capture, predecessor, study, packets, merged, cubic)
    canonical = OWN.SAFE.snapshot(predecessor, 275)
    helpers = {n: OWN.sha(OWN.chain(ROOT/n).read_bytes()) for n in HELPERS}
    support = {n: OWN.SAFE.snapshot(OWN.chain(ROOT/n), 8192) for n in OLD.SUPPORT}
    rom = OWN.chain(ROOT/'smashremix/roms/original.z64'); rom_sha = OWN.sha(rom.read_bytes())
    delay = OWN.chain(ROOT/'src/InputDelay.asm'); delay_raw = delay.read_bytes()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-private-parent278-owned56-cubic-matched281-export-v2', passed=False,
        installed=False, public_producer_qualified=False, native_or_GPU_or_gameplay_qualified=False,
        parent_capture=str(capture), predecessor_source=str(predecessor),
        actual_parent278_RAW={n: OWN.sha(b) for n, b in checked['parent_files'].items()},
        proposed281_RAW={n: OWN.sha(b) for n, b in checked['files'].items()},
        consumed_actual_inputs=checked['consumed'], helpers=helpers,
        external_texture_availability_independence_qualified=False, phase='materialize-full281')
    proposed = None
    try:
        proposed = OWN.materialize(checked['files'], out/'proposed-source/Bomberman')
        OWN.guard(proposed, capture, predecessor, study, packets, merged, cubic)
        report['phase'] = 'fresh-distinct-genuine275-and55-parent277'
        run([sys.executable, '-B', str(ROOT/'scripts/bomberman/export_lower_grab_matched_v1.py'),
            '--predecessor-source', str(predecessor), '--study', str(study), '--packets', str(packets),
            '--output', str(out/'fresh-parent277')], out, 'parent277')
        parent_receipt_path = out/'fresh-parent277/export.json'; parent_execution = json.loads(parent_receipt_path.read_bytes())
        parent_stage = OWN.chain(parent_execution['stage'])
        OWN.need(parent_execution['passed'] is True and parent_execution['installed'] is False
            and parent_stage == OWN.chain(out/'fresh-parent277/Bomberman'), 'Actual positive fresh277 execution required')
        fresh277 = OWN.SAFE.snapshot(parent_stage, 277)
        fresh278 = dict(ALIGN.proposal(fresh277, (ROOT/'scripts/bomberman/runtime/capture_wait_alignment_v1.asm').read_bytes()))
        OWN.need(fresh278 == dict(checked['parent_files']), 'Fresh real277 plus exactruntime overlay must reproduce whole278 RAW')
        ALIGN.materialize(fresh278, out/'fresh-parent278/Bomberman')
        report['fresh_parent277_export_sha256'] = OWN.sha(parent_receipt_path.read_bytes())
        report['fresh_actual278_replay_RAW_exact'] = True
        report['phase'] = 'fresh-selected-owned56-model-all56-roles-all199-packets'
        run([sys.executable, '-B', str(ROOT/'scripts/bomberman/export_captured_tuck_base_v2.py'),
            '--source-package', str(proposed), '--parent-capture', str(capture),
            '--predecessor-source', str(predecessor), '--study', str(study), '--packets', str(packets),
            '--merged-study', str(merged), '--cubic-study', str(cubic),
            '--output', str(out/'fresh56-base'), '--bomb-profile', 'hero'], out, 'owned56-base')
        execution_path = out/'fresh56-base/export.json'; execution = json.loads(execution_path.read_bytes())
        stage = OWN.chain(execution['stage'])
        OWN.need(execution['installed'] is False and execution['source_mode'] == 'captured_tuck56'
            and execution['own_clips'] == 56 and execution['files'] == 228
            and stage == OWN.chain(out/'fresh56-base/Bomberman'), 'Actual full56/228 freshbase execution differs')
        source_audit_path, contact_path = out/'fresh56-base/source-packed-audit.json', out/'fresh56-base/pose-contacts.json'
        source_audit, contact = json.loads(source_audit_path.read_bytes()), json.loads(contact_path.read_bytes())
        OWN.need(source_audit['passed'] is True and source_audit['own_animations'] == 56
            and contact['passed'] is True, 'Fresh all56 typedinteger and unchangedcontact-domain audit required')
        context_path = out/'fresh56-base/work/source56-sampling-context.json'; context = json.loads(context_path.read_bytes())
        OWN.need(context['sampling_order'] == checked['profile']['sampling_order']
            and context['retained55_order_exact'] is True and context['captured_last'] is True
            and all(r['exact'] is True for r in context['control_checks'])
            and context['fullcontrol_RAW'] == checked['profile']['complete_original_control_context'],
            'Actual old55order/capturedLAST/fullcontrol context must be recorded and exact')
        base_manifest = json.loads((stage/'source-manifest.json').read_bytes())
        layer = {*(f'audio_source/{n}' for n in OLD.AUDIO.INPUTS), f'sounds/{OLD.AUDIO.SOUND}.aifc',
            OLD.PHYSICS.PROFILE, *OLD.HURT.NEW_FILES}
        old_managed = json.loads(fresh278['source-manifest.json'])['files']
        OWN.need(set(base_manifest['files']) == (set(old_managed)-layer)|{OWN.PACKET}, 'Actual fresh228 generated domain differs')
        actual = {n: OWN.chain(stage/n).read_bytes() for n in base_manifest['files']}
        allowed = {'config.yaml', 'BombermanSpecial.asm', 'main.asm', 'animation_sources.json', OWN.PACKET}
        differences = [dict(path=n, old=OWN.sha(fresh278[n]), new=OWN.sha(b))
            for n, b in actual.items() if n not in allowed and b != fresh278[n]]
        for n in ('main.asm', 'animation_sources.json', OWN.PACKET):
            if actual[n] != checked['files'][n]: differences.append(dict(path=n, expected=OWN.sha(checked['files'][n]), new=OWN.sha(actual[n])))
        (out/'fresh-payload-differences.json').write_bytes(OWN.encode(dict(differences=differences)))
        OWN.need(not differences, 'Fresh56 output differs from protectedpayloads or exactnewroles; retain evidence')
        old_packets = [n for n in fresh278 if n.startswith('animations/')]
        OWN.need(len(old_packets) == 198 and all(actual[n] == fresh278[n] for n in old_packets), 'All198 old packets must regenerate RAWexact from actual56')
        OWN.need(actual['main.bin'] == fresh278['main.bin'] and actual['character.bin'] == fresh278['character.bin'], 'Fresh56 model/Main sourceRAW must matchparent exactly')
        files = dict(checked['files']); files.update(actual)
        files['config.yaml'] = OLD.replay_configuration(actual['config.yaml'], fresh278)
        template = (ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes()
        OWN.need(actual['BombermanSpecial.asm'] == template, 'Freshruntime template differs')
        files['BombermanSpecial.asm'] = OLD.AUDIO.runtime(template)
        for n in layer: files[n] = fresh278[n]
        files['source-manifest.json'] = checked['files']['source-manifest.json']
        OWN.need(files == dict(checked['files']), 'Actual fresh full281 composition differsRAW')
        final = OWN.materialize(files, out/'Bomberman'); OWN.guard(final, capture, predecessor, study, packets, merged, cubic)
        report.update(passed=True, phase='complete-private281', stage=str(final), source_physical_inputs=281,
            managed_inputs=237, actual_fresh56_base_managed_inputs=228, all56_roles_extracted=True,
            old198_packets_fresh_from_actual56_RAW_exact=True, new_cubic_fresh_from_actual56_RAW_exact=True,
            fresh_model_and_Main_source_RAW_exact=True, full281_RAW_exact=True,
            fresh56_export_sha256=OWN.sha(execution_path.read_bytes()),
            fresh56_integer_audit_sha256=OWN.sha(source_audit_path.read_bytes()),
            unchanged_contact_domain_audit_sha256=OWN.sha(contact_path.read_bytes()),
            actual56_sampling_context_sha256=OWN.sha(context_path.read_bytes()),
            own_code_relocation_and_old150_177_preservation_require_actual_compile=True,
            source55_and56_are_distinct_actual_roles_no_oldguard_projection=True)
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        primary = sys.exc_info()[1]; checks = {}; errors = []
        for name, fn in (
            ('actual_predecessor275_RAW_exact', lambda: OWN.SAFE.snapshot(predecessor, 275) == canonical),
            ('actual_parent278_RAW_exact', lambda: OWN.SAFE.snapshot(capture/'inputs', 278) == dict(checked['parent_files'])),
            ('actual_proofs_RAW_exact', lambda: all(OWN.sha(OWN.chain(n).read_bytes()) == h for n, h in checked['consumed'].items())),
            ('proposed281_RAW_exact', lambda: proposed is None or OWN.SAFE.snapshot(proposed, 281) == dict(checked['files'])),
            ('all_declared_helpers_RAW_exact', lambda: helpers == {n: OWN.sha(OWN.chain(ROOT/n).read_bytes()) for n in HELPERS}),
            ('existing_support_RAW_exact', lambda: support == {n: OWN.SAFE.snapshot(OWN.chain(ROOT/n), 8192) for n in OLD.SUPPORT}),
            ('original_ROM_RAW_exact', lambda: OWN.sha(rom.read_bytes()) == rom_sha),
            ('canonical_InputDelay_RAW_exact', lambda: delay.read_bytes() == delay_raw)):
            try: checks[name] = bool(fn())
            except BaseException as e: checks[name] = False; errors.append(name+': '+repr(e))
        report['final_protection'] = dict(checks=checks, errors=errors, all_exact=all(checks.values()) and not errors)
        report['passed'] = report['passed'] and report['final_protection']['all_exact']
        with (out/'export.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False); stream.write('\n')
        if primary is None: OWN.need(report['passed'], 'Private281 input protection failed')
    print(json.dumps(dict(passed=True, installed=False, full281_RAW_exact=True, stage=report['stage'])))


if __name__ == '__main__':
    main()
