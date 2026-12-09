"""Private complete58 export: fresh model/Main/old199 plus two step packets.

First use: owned280 --source-package plus --study and --visual-review. Repeat:
the resulting owned284 --source-package alone. Routine repeat opens its owned
scene/profile, locked original ROM and code, never historical study paths.
This producer never builds, installs or accepts native capture/clearance.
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
from scripts.bomberman import owned_grab_step58_contract_v1 as OWN
from scripts.bomberman import export_owned_captured_source56_v2 as FROZEN
from scripts.bomberman import audit_owned_grab_step58_packets_v1 as AUDIT

HELPERS = tuple(dict.fromkeys((*FROZEN.HELPERS,
    'scripts/bomberman/grab_step58_roles_v1.py',
    'scripts/bomberman/owned_grab_step58_contract_v1.py',
    'scripts/bomberman/moves_grab_step58_v1.py',
    'scripts/bomberman/extract_owned_grab_step58_v1.py',
    'scripts/bomberman/export_owned_grab_step58_base_v1.py',
    'scripts/bomberman/verify_owned_grab_step58_v1.py',
    'scripts/bomberman/audit_owned_grab_step58_packets_v1.py',
    'scripts/bomberman/export_owned_grab_step58_v1.py')))


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--source-package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--study', type=Path)
    p.add_argument('--visual-review', type=Path)
    a = p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole heavy-resource lease required')
    source, out = OWN.chain(a.source_package), OWN.chain(a.output, True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman')
        and not out.is_relative_to(source) and not source.is_relative_to(out), 'Fresh disjoint artifact output required')
    input_before = OWN.SAFE.snapshot(source, 285); evidence = {}
    repeating = OWN.PROFILE in input_before
    if repeating:
        OWN.need(a.study is None and a.visual_review is None, 'Matched284 repeat must use only its owned source')
        checked = OWN.guard_matched(source); parent = dict(checked['parent_files'])
        authority = checked['profile']['authority']; scene = input_before[OWN.SCENE]
    else:
        OWN.need(a.study is not None and a.visual_review is not None, 'First owned280 export needs the sealed study and limited review')
        checked = OWN.PARENT.guard(source); parent = dict(checked['files'])
        study, visual = OWN.chain(a.study), OWN.chain(a.visual_review)
        OWN.need(not out.is_relative_to(study) and not study.is_relative_to(out), 'Output must be disjoint from the sealed study')
        authority, scene = OWN.authority_from_study(parent, study, visual)
        author_path = OWN.chain(study/'source-step58-study.json')
        author = json.loads(author_path.read_bytes())
        evidence = {str(x): x.read_bytes() for x in (author_path, OWN.chain(author['candidate']), visual)}
    OWN.validate_authority(parent, authority)
    original = OWN.chain(ROOT/'smashremix/roms/original.z64'); original_raw = original.read_bytes()
    OWN.need(OWN.sha(original_raw) == OWN.ORIGINAL_ROM_SHA, 'Exact locked original ROM required')
    delay = OWN.chain(ROOT/'src/InputDelay.asm'); delay_raw = delay.read_bytes()
    helpers = {n: OWN.sha(OWN.chain(ROOT/n).read_bytes()) for n in HELPERS}
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-private-actual58-required284-matched-export-v1', passed=False, installed=False,
        source_package=str(source), required_core_files=284, source_Actions=58, historical_packets=199, new_packets=2,
        repeat_from_owned284=repeating, historical_study_reopened=not repeating,
        source_RAW={n: OWN.sha(b) for n,b in input_before.items()}, helpers=helpers,
        author_receipt_sha256=OWN.AUTHOR_SHA, limited_source_visual_review_sha256=OWN.VISUAL_SHA,
        source58_scene_sha256=OWN.SCENE_SHA, original_ROM_sha256=OWN.ORIGINAL_ROM_SHA,
        native_or_compiled_or_GPU_or_contact_or_adoption_accepted=False, phase='actual-parent280-and-source58')
    support_before = None; views = {}
    try:
        # A complete real280 view is materialized and passed to the unchanged
        # guard. The new282/284 subject is never disguised as an old280 path.
        parent_view = OWN.PARENT.materialize(parent, out/'parent280')
        OWN.need(dict(OWN.PARENT.guard(parent_view)['files']) == parent, 'Actual reconstructed280 parent differs')
        prepared = OWN.prepare_files(parent, authority, scene)
        source_view = OWN.materialize(prepared, out/'source58')
        OWN.need(dict(OWN.guard(source_view)['files']) == prepared, 'Explicit prepared282 source differs')
        views = {str(parent_view): parent, str(source_view): prepared}
        report['actual_parent280_guard_passed'] = True
        report['prepared_source58_core_files'] = len(prepared) - int(OWN.BACKUP in prepared)
        report['parent_animation_enumeration'] = os.listdir(parent_view/'animations')
        generated = FROZEN.SUPPORT.generate(out/'support', False)
        OWN.need(generated['passed'] is True and generated['original_ROM_sha256'] == OWN.ORIGINAL_ROM_SHA,
            'Fresh output-local native support failed')
        projection = FROZEN.SUPPORT_READSET.fingerprints(out/'support')
        OWN.need(len(projection) == 77 and OWN.sha(OWN.canonical(projection)) == FROZEN.SUPPORT_PROJECTION_SHA,
            'Actual fresh77 support projection differs')
        support_before = {n: FROZEN.SUPPORT.inventory(out/'support'/n) for n in FROZEN.SUPPORT.OLD}
        report['fresh_required77_support_SHA256'] = projection
        report['phase'] = 'fresh-full58-model-Main-all201-packets'
        argv = [sys.executable, '-B', str(ROOT/'scripts/bomberman/export_owned_grab_step58_base_v1.py'),
            '--source-package', str(source_view), '--support', str(out/'support'),
            '--output', str(out/'fresh-base'), '--bomb-profile', 'hero']
        with (out/'base.stdout.log').open('xb') as stdout, (out/'base.stderr.log').open('xb') as stderr:
            result = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr)
        OWN.need(result.returncode == 0, 'Actual58 fresh base failed; retain its logs')
        receipt_path = out/'fresh-base/export.json'; execution = json.loads(receipt_path.read_bytes())
        stage = OWN.chain(execution['stage'])
        OWN.need(stage == OWN.chain(out/'fresh-base/Bomberman') and execution['installed'] is False
            and execution['source_mode'] == 'owned_step58' and execution['own_clips'] == 58 and execution['files'] == 230,
            'Actual complete58/fresh230 base differs')
        packed_audit = json.loads((out/'fresh-base/source-packed-audit.json').read_bytes())
        contacts = json.loads((out/'fresh-base/pose-contacts.json').read_bytes())
        OWN.need(packed_audit['passed'] is True and packed_audit['own_animations'] == 58 and contacts['passed'] is True,
            'Fresh complete58 integer and unchanged contact-domain checks required')
        context_path = out/'fresh-base/work/source58-sampling-context.json'
        context = json.loads(context_path.read_bytes()); parent_profile = json.loads(parent[OWN.PARENT.PROFILE])
        OWN.need(context['sampling_order'] == parent_profile['sampling_order'] + list(OWN.ROLES.NEW_ACTIONS)
            and context['historical56_order_exact'] is True and context['captured_last_within_historical56'] is True
            and all(x['exact'] is True for x in context['control_checks'])
            and context['fullcontrol_RAW'] == parent_profile['complete_original_control_context'],
            'Original56 order/new2/full original model control context differs')
        manifest = json.loads((stage/'source-manifest.json').read_bytes())
        old_manifest = json.loads(parent['source-manifest.json'])
        layer = {*(f'audio_source/{n}' for n in FROZEN.LAYERS.AUDIO.INPUTS),
            f'sounds/{FROZEN.LAYERS.AUDIO.SOUND}.aifc', FROZEN.LAYERS.PHYSICS.PROFILE, *FROZEN.LAYERS.HURT.NEW_FILES}
        expected_domain = set(old_manifest['files']) - layer - {OWN.PARENT.PROFILE} | set(OWN.NEW_PACKETS)
        OWN.need(set(manifest['files']) == expected_domain, 'Exact230 base-generated domain differs')
        actual = {n: OWN.chain(stage/n).read_bytes() for n in manifest['files']}
        OWN.need(all(OWN.sha(actual[n]) == h for n,h in manifest['files'].items()), 'Actual fresh base payload manifest differs')
        allowed = {'config.yaml', 'BombermanSpecial.asm', 'main.asm', 'animation_sources.json', *OWN.NEW_PACKETS}
        differences = [dict(path=n, expected=OWN.sha(parent[n]), actual=OWN.sha(raw))
            for n,raw in actual.items() if n not in allowed and raw != parent[n]]
        (out/'fresh-protected-payload-differences.json').write_bytes(OWN.encode(dict(differences=differences)))
        OWN.need(not differences, 'Fresh actual58 model/Main/old199 or other protected payload differs')
        old_packets = [n for n in parent if n.startswith('animations/')]
        OWN.need(len(old_packets) == 199 and all(actual[n] == parent[n] for n in old_packets), 'All199 historical packets must regenerate RAW')
        report['phase'] = 'new2-full162-source-packed-quarter-transport'
        new_audit = AUDIT.audit(stage, out/'fresh-base/work', OWN.SCENE_SHA, parent)
        OWN.need(new_audit['passed'] is True, 'New2 quarter audit failed')
        actual['config.yaml'] = FROZEN.LAYERS.replay_configuration(actual['config.yaml'], parent)
        template = OWN.chain(ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes()
        OWN.need(actual['BombermanSpecial.asm'] == template, 'Fresh special runtime template differs')
        actual['BombermanSpecial.asm'] = FROZEN.LAYERS.AUDIO.runtime(template)
        final_files = OWN.compose(parent, authority, scene, actual)
        if repeating: OWN.need(final_files == input_before, 'Whole actual284 repeat differs RAW')
        final = OWN.materialize(final_files, out/'Bomberman'); final_checked = OWN.guard_matched(final)
        OWN.need(dict(final_checked['files']) == final_files, 'Complete emitted284 readback differs')
        report.update(passed=True, phase='complete', stage=str(final), physical_output_files=len(final_files),
            actual58_Actions_extracted=True, actual201_packets_fresh=True, historical199_fresh_RAW_exact=True,
            model_Main_fresh_RAW_exact=True, original56_history_assets_and_source_retained=True,
            R30_events_push72_config_runtime_audio_Jet_suits_exact=True, only_A6_A7_aliases_changed=True,
            required284_RAW={n: OWN.sha(b) for n,b in final_files.items() if n != OWN.BACKUP},
            whole284_repeat_RAW_exact=repeating, managed_files=240,
            new2_quarter_audit_sha256=OWN.sha((out/'fresh-base/step58-quarter-audit.json').read_bytes()),
            fresh_base_export_sha256=OWN.sha(receipt_path.read_bytes()),
            sampling_context_sha256=OWN.sha(context_path.read_bytes()),
            new_animation_enumeration=os.listdir(final/'animations'),
            native_File_ID_order_and_heap_or_AObj_accepted=False)
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        active = sys.exc_info()[1]; checks = {}; errors = []
        for name, fn in (
            ('whole_input_source_RAW_exact', lambda: OWN.SAFE.snapshot(source, 285) == input_before),
            ('original_ROM_RAW_exact', lambda: original.read_bytes() == original_raw),
            ('all_helpers_RAW_exact', lambda: helpers == {n: OWN.sha(OWN.chain(ROOT/n).read_bytes()) for n in HELPERS}),
            ('InputDelay_RAW_exact', lambda: delay.read_bytes() == delay_raw),
            ('actual_parent_and_prepared_views_RAW_exact', lambda: all(OWN.SAFE.snapshot(OWN.chain(n),285) == b for n,b in views.items())),
            ('first_preparation_authority_RAW_exact', lambda: all(OWN.chain(n).read_bytes() == b for n,b in evidence.items())),
            ('fresh_support_RAW_exact', lambda: support_before is None or support_before == {
                n: FROZEN.SUPPORT.inventory(out/'support'/n) for n in FROZEN.SUPPORT.OLD})):
            try: checks[name] = bool(fn())
            except BaseException as error: checks[name] = False; errors.append(name + ': ' + repr(error))
        report['final_protection'] = dict(checks=checks, errors=errors, all_exact=all(checks.values()) and not errors)
        report['passed'] = report['passed'] and report['final_protection']['all_exact']
        with (out/'export.json').open('xb') as stream: stream.write(OWN.encode(report))
        if active is None: OWN.need(report['passed'], 'Private58 final protection failed')
    print(OWN.encode(dict(passed=True, installed=False, required284=284, stage=report['stage'])).decode())


if __name__ == '__main__': main()
