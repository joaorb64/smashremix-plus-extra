"""Private fresh275 predecessor plus fresh55-source matched277 export; no install."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

import yaml

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import lower_grab_matched_contract_v1 as OWN
from scripts.bomberman import audio_contract_v1 as AUDIO
from scripts.bomberman import physics_contract_v1 as PHYSICS
from scripts.bomberman import hurt_audio_contract_v1 as HURT

HELPERS = (
    'scripts/bomberman/export_lower_grab_matched_v1.py',
    'scripts/bomberman/lower_grab_matched_contract_v1.py',
    'scripts/bomberman/export_lower_grab_base_v1.py',
    'scripts/bomberman/lower_grab_source_contract_v1.py',
    'scripts/bomberman/extract_lower_grab_scene_v1.py',
    'scripts/bomberman/extract_lower_grab_scene_normals_v1.py',
    'scripts/bomberman/moves_lower_grab_v1.py', 'scripts/bomberman/lower_grab_linear_v1.py',
    'scripts/bomberman/export_v10.py', 'scripts/bomberman/export_v11.py',
    'scripts/bomberman/export_v12.py', 'scripts/bomberman/export_v13.py',
    'scripts/bomberman/extract_scene_v3.py', 'scripts/bomberman/extract_scene_v4.py',
    'scripts/bomberman/source_contract_v2.py', 'scripts/bomberman/grab_data.py',
    'scripts/bomberman/prepare.py', 'scripts/bomberman/compatibility.py', 'scripts/bomberman/moves_v3.py',
    'scripts/bomberman/jet_corner_normals_v1.py', 'scripts/bomberman/verify_grab_proposal_v2.py',
    'scripts/bomberman/audio_contract_v1.py', 'scripts/bomberman/physics_contract_v1.py',
    'scripts/bomberman/hurt_audio_contract_v1.py', 'scripts/bomberman/hurt_audio_contract_v2.py',
    'scripts/bomberman/inspect_hurt_source_images_v1.py', 'scripts/bomberman/aux_root_contract_v1.py',
    'scripts/bomberman/runtime/audit_pose_contacts.py', 'scripts/bomberman/runtime/build_bomb.py',
    'scripts/bomberman/runtime/hero_fireball_v8.py', 'scripts/bomberman/sprites/make_resource.py',
    'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm',
    'scripts/bomberman/runtime/BombermanEntrance.asm', 'scripts/bomberman/sprites/BombermanSprites.asm',
    'scripts/ssb64_model/blend_gamespace.py', 'scripts/ssb64_model/import_fighter.py',
    'scripts/ssb64_model/export_model.py', 'scripts/ssb64_model/model_files.py',
    'scripts/ssb64_model/figatree.py', 'scripts/ssb64_model/jointanim.py',
)
SUPPORT = ('artifacts/bomberman/native_fit/Bomberman',
           'artifacts/bomberman/authoring-reference', 'artifacts/bomberman/native-mario')


def run(argv, output, name):
    with (output / (name + '.stdout.log')).open('xb') as stdout, (output / (name + '.stderr.log')).open('xb') as stderr:
        subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, check=True)


def replay_configuration(base, predecessor):
    """Apply unchanged layer operations; their old scene checks run on real275."""
    cfg = yaml.safe_load(base)
    OWN.need(not cfg.get('sounds') and not cfg.get('sounds_special')
             and PHYSICS.ATTRIBUTE not in cfg.get('attributes', {}), 'Fresh base contains unexpected layers')
    cfg['sounds'] = {'7FF0': AUDIO.SOUND}
    cfg['sounds_special'] = {'7FF0': dict(sample_rate=16000, fgm_type='VOICE', reverb=0, length=-1, loop=False)}
    profile=json.loads(predecessor[PHYSICS.PROFILE])
    audio = PHYSICS.yaml_bytes(cfg,profile['config_newline'])
    physics = PHYSICS.configuration(audio,profile)
    result = HURT.configuration(physics)
    OWN.need(result == predecessor['config.yaml'], 'Fresh source55 base does not reproduce the exact existing three config layers')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('predecessor-source', 'study', 'packets', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing root sole heavy lease required')
    predecessor, study, packets, out = (OWN.chain(args.predecessor_source), OWN.chain(args.study),
                                      OWN.chain(args.packets), OWN.chain(args.output, True))
    OWN.need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own private output required')
    for protected in (predecessor, study, packets):
        OWN.need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
                 'Private matched output overlaps an input')
    checked = OWN.proposal(predecessor, study, packets)
    helpers = {name: OWN.sha(OWN.chain(ROOT / name).read_bytes()) for name in HELPERS}
    support = {name: OWN.PREDECESSOR.snapshot(OWN.chain(ROOT / name), 8192) for name in SUPPORT}
    rom_path = OWN.chain(ROOT / 'smashremix/roms/original.z64')
    rom_sha = OWN.sha(rom_path.read_bytes())
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-private-two-subject-source55-matched277-export-v1', passed=False,
        installed=False, canonical_mutated=False, public_producer_qualified=False,
        native_or_GPU_or_gameplay_qualified=False, predecessor_source=str(predecessor),
        predecessor275_RAW={n: OWN.sha(b) for n, b in checked['predecessor_files'].items()},
        proposed277_RAW={n: OWN.sha(b) for n, b in checked['files'].items()},
        consumed_actual_proof_subjects=checked['consumed'], helpers=helpers,
        original_ROM_sha256=rom_sha, external_predecessor_is_required_actual_distinct_subject=True,
        external_texture_availability_independence_qualified=False, phase='materialize-source277')
    proposed = None
    try:
        proposed = OWN.materialize(checked['files'], out / 'proposed-source/Bomberman')
        OWN.guard(proposed, predecessor, study, packets)
        report['phase'] = 'fresh-actual-predecessor275'
        run([sys.executable, '-B', str(ROOT / 'scripts/bomberman/export_v13.py'),
             '--source-package', str(predecessor), '--output', str(out / 'fresh-predecessor')], out, 'predecessor')
        old_report_path = out / 'fresh-predecessor/export.json'
        old_execution = json.loads(old_report_path.read_bytes())
        old_stage = OWN.chain(old_execution['stage'])
        OWN.need(old_execution['passed'] is True and old_execution['installed'] is False
                 and old_stage == OWN.chain(out / 'fresh-predecessor/Bomberman'), 'Actual fresh275 stage differs')
        fresh_old = OWN.PREDECESSOR.snapshot(old_stage, 275)
        OWN.need(fresh_old == checked['predecessor_files'], 'Fresh whole275 predecessor differs RAW')
        report['fresh_predecessor_export_sha256'] = OWN.sha(old_report_path.read_bytes())
        report['phase'] = 'fresh-new55-source-model-and-all55-owned-clips'
        run([sys.executable, '-B', str(ROOT / 'scripts/bomberman/export_lower_grab_base_v1.py'),
             '--source-package', str(proposed), '--predecessor-source', str(predecessor),
             '--study', str(study), '--packets', str(packets), '--output', str(out / 'fresh-lower-base'),
             '--bomb-profile', 'hero'], out, 'lower-base')
        new_report_path = out / 'fresh-lower-base/export.json'
        execution = json.loads(new_report_path.read_bytes())
        stage = OWN.chain(execution['stage'])
        OWN.need(execution['installed'] is False and execution['source_mode'] == 'lower_grabs55'
                 and execution['own_clips'] == 55 and execution['files'] == 226
                 and stage == OWN.chain(out / 'fresh-lower-base/Bomberman'), 'Actual new55 base stage differs')
        source_audit = json.loads((out / 'fresh-lower-base/source-packed-audit.json').read_bytes())
        contact_audit = json.loads((out / 'fresh-lower-base/pose-contacts.json').read_bytes())
        OWN.need(source_audit['passed'] is True and source_audit['own_animations'] == 55
                 and contact_audit['passed'] is True, 'Fresh full source55 audit did not pass')
        base_manifest = json.loads((stage / 'source-manifest.json').read_bytes())
        layer_files = {*(f'audio_source/{n}' for n in AUDIO.INPUTS), f'sounds/{AUDIO.SOUND}.aifc',
                       PHYSICS.PROFILE, *HURT.NEW_FILES}
        old_managed = json.loads(fresh_old['source-manifest.json'])['files']
        OWN.need(set(base_manifest['files']) == (set(old_managed) - layer_files) | OWN.NEW_FILES,
                 'Actual fresh226 base managed paths differ')
        actual = {name: OWN.chain(stage / name).read_bytes() for name in base_manifest['files']}
        differences = []
        special = {'config.yaml', 'BombermanSpecial.asm', 'main.asm', 'animation_sources.json'} | OWN.NEW_FILES
        for name, raw in actual.items():
            if name not in special and raw != fresh_old[name]:
                differences.append(dict(path=name, old=OWN.sha(fresh_old[name]), new=OWN.sha(raw)))
        for name in ('main.asm', 'animation_sources.json', *sorted(OWN.NEW_FILES)):
            if actual[name] != checked['files'][name]:
                differences.append(dict(path=name, expected=OWN.sha(checked['files'][name]), new=OWN.sha(actual[name])))
        (out / 'fresh-payload-differences.json').write_bytes(OWN.encode(dict(differences=differences)))
        OWN.need(not differences, 'Fresh source55 changed protected payloads or qualified new pair; retain all evidence')
        OWN.need(actual['main.bin'] == fresh_old['main.bin'] and actual['character.bin'] == fresh_old['character.bin'],
                 'Actual fresh source55 model/Main differ')
        old_packets = [name for name in fresh_old if name.startswith('animations/')]
        OWN.need(len(old_packets) == 196 and all(actual[n] == fresh_old[n] for n in old_packets), 'All old196 packets must regenerate exactly')
        files = dict(checked['files'])
        files.update(actual)
        files['config.yaml'] = replay_configuration(actual['config.yaml'], fresh_old)
        template = (ROOT / 'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes()
        OWN.need(actual['BombermanSpecial.asm'] == template, 'Fresh model producer runtime template differs')
        files['BombermanSpecial.asm'] = AUDIO.runtime(template)
        OWN.need(files['BombermanSpecial.asm'] == fresh_old['BombermanSpecial.asm'], 'Fresh explosion runtime layer differs')
        for name in layer_files:
            files[name] = fresh_old[name]
        OWN.need(files == checked['files'], 'Actual fresh full277 composition differs RAW')
        final = OWN.materialize(files, out / 'Bomberman')
        OWN.guard(final, predecessor, study, packets)
        report.update(passed=True, phase='complete-private277', stage=str(final),
            source_physical_inputs=277, managed_inputs=234, actual_fresh_lower_base_managed_inputs=226,
            owned55=True, old196_packets_regenerated_RAW_exact=True, new2_packets_fresh_P5_RAW_exact=True,
            fresh_model_and_Main_RAW_exact=True, full277_RAW_exact=True,
            fresh_lower_export_sha256=OWN.sha(new_report_path.read_bytes()),
            fresh_source55_integer_audit_sha256=OWN.sha((out / 'fresh-lower-base/source-packed-audit.json').read_bytes()),
            unchanged_old_contact_domain_audit_sha256=OWN.sha((out / 'fresh-lower-base/pose-contacts.json').read_bytes()),
            original_audio_physics_hurt_profiles_are_actual_predecessor_roles=True,
            no_original_scene_or_whole275_equality_claim_for_new55_subject=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        primary, checks, errors = sys.exc_info()[1], {}, []
        for name, fn in (
            ('actual_predecessor275_RAW_exact', lambda: OWN.PREDECESSOR.snapshot(predecessor, 275) == checked['predecessor_files']),
            ('actual_proof_subjects_RAW_exact', lambda: all(OWN.sha(OWN.chain(p).read_bytes()) == digest for p, digest in checked['consumed'].items())),
            ('proposed277_RAW_exact', lambda: proposed is None or OWN.PREDECESSOR.snapshot(proposed, 277) == checked['files']),
            ('declared_helpers_RAW_exact', lambda: helpers == {n: OWN.sha(OWN.chain(ROOT / n).read_bytes()) for n in HELPERS}),
            ('existing_support_RAW_exact', lambda: support == {n: OWN.PREDECESSOR.snapshot(OWN.chain(ROOT / n), 8192) for n in SUPPORT}),
            ('original_ROM_RAW_exact', lambda: OWN.sha(rom_path.read_bytes()) == rom_sha)):
            try:
                checks[name] = fn()
            except Exception as error:
                errors.append(name + ': ' + repr(error))
        report['final_protection'] = dict(checks=checks, errors=errors)
        if primary is not None or errors or not all(checks.values()):
            report['passed'] = False
        with (out / 'export.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write('\n')
        if primary is None and not report['passed']:
            raise ValueError('Private277 input protection failed')
    print(json.dumps(dict(passed=True, installed=False, stage=report['stage'], full277_RAW_exact=True)))


if __name__ == '__main__':
    main()
