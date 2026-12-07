"""Compile the preserved original-Jet source candidate through existing append/assembly tools."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--resource', type=Path, required=True)
    p.add_argument('--producer-export', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--authoring', type=Path, required=True)
    p.add_argument('--body-audit', type=Path, required=True)
    p.add_argument('--source-audit', type=Path, required=True)
    p.add_argument('--tail-audit', type=Path, required=True)
    p.add_argument('--baseline-capture', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh shader trial required')
    resource = json.loads((a.resource / 'resource.json').read_bytes())
    tail = json.loads(a.tail_audit.read_bytes())
    if not tail['passed'] or tail['candidate_sha256'] != resource['sha256']:
        raise ValueError('Actual serialized six-phase tail preservation audit required')
    author = json.loads(a.authoring.read_bytes())
    audit = json.loads(a.body_audit.read_bytes())
    original = json.loads(a.source_audit.read_bytes())
    prior = json.loads((a.baseline_capture / 'build.json').read_bytes())
    old_manifest = json.loads((a.baseline_capture / 'inputs/source-manifest.json').read_bytes())
    if sha(a.baseline_capture / 'ssb64asm_extra.z64') != prior['rom_sha256']:
        raise ValueError('Exact existing qualified baseline capture required')
    if not author['passed'] or not author['protected_body_base0_rig53Actions_original_images_exact']:
        raise ValueError('Actual shader-only saved source preservation required')
    if author['source_scene_sha256'] != old_manifest['blend_sha256'] or author['candidate_scene_sha256'] != sha(a.package / 'bomberman.blend'):
        raise ValueError('Exact original/new saved-source chain required')
    if not audit['passed'] or not all(not r['blue_texel_shader_correct'] for r in audit['old_rejection']):
        raise ValueError('Actual emitted-body correction and old rejection required')
    if not original['passed'] or original['source_scene_sha256'] != author['candidate_scene_sha256']:
        raise ValueError('Actual source-to-native original Jet proof required')
    if resource['sha256'] != sha(a.resource / 'bomb.bin') or resource['bytes'] != 24976:
        raise ValueError('Exact unchanged qualified fireball resource required')
    baseline = inventory(ROOT / 'extra_characters/Bomberman')
    old_proposal = inventory(a.package)
    delays = [ROOT / 'src/InputDelay.asm', ROOT / 'smashremix/src/InputDelay.asm']
    if len({sha(path) for path in delays}) != 1:
        raise ValueError('Canonical InputDelay mismatch')
    a.output.mkdir(parents=True)
    space, capture = a.output / 'workspace', a.output / 'capture'
    space.mkdir()
    capture.mkdir()
    package = space / 'extra_characters/Bomberman'
    shutil.copytree(a.package, package)
    producer=Path(json.loads((a.producer_export/'export.json').read_bytes())['stage'])
    repeat=json.loads((a.producer_export/'repeat-v1.json').read_bytes())
    if not repeat['passed'] or repeat['source_sha256']!=author['candidate_scene_sha256']:
        raise ValueError('Exact actual repeated source53 producer required')
    manifest=json.loads((producer/'source-manifest.json').read_bytes())
    transport=json.loads((a.producer_export/'work/Jet-corner-normal-transport.json').read_bytes())
    if not transport['passed'] or transport['source_scene_sha256'] != author['candidate_scene_sha256']:
        raise ValueError('Actual saved-corner normal transport required')
    if manifest['blend_sha256']!=author['candidate_scene_sha256']:
        raise ValueError('Same source53 producer subject required')
    if sha(producer / 'character.bin') != original['model_sha256']:
        raise ValueError('Original Jet audit subject differs')
    if sha(producer / 'character.bin') != audit['candidate_model_sha256']:
        raise ValueError('Audited real model subject differs from producer')
    packets = list((ROOT / 'extra_characters/Bomberman/animations').glob('*.bin'))
    if len(packets) != 196 or any(q.read_bytes() != (producer / 'animations' / q.name).read_bytes() for q in packets):
        raise ValueError('Actual196 motion packet identity required')
    for name,digest in manifest['files'].items():
        if sha(producer/name)!=digest:
            raise ValueError('Producer managed bytes changed: '+name)
        destination=package/name;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(producer/name,destination)
    shutil.copyfile(producer/'source-manifest.json',package/'source-manifest.json')
    if (package/'bomb.bin').read_bytes()!=(a.resource/'bomb.bin').read_bytes() or (package/'bomb_fx_layout.asm').read_bytes()!=(a.resource/'bomb_fx_layout.asm').read_bytes():
        raise ValueError('Own producer/resource/layout disagree')
    if (package/'BombermanSpecial.asm').read_bytes()!=(ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes():
        raise ValueError('Qualified NULL-guard runtime required')
    for name in ('smashremix', 'extra_resources', 'extra_imports', 'extra_graphics',
                 'extra_music', 'extra_toggles', 'extra_stages'):
        subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str((space / name).resolve()), str(ROOT / name)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    inputs = inventory(package)
    shutil.copytree(package, capture / 'inputs')
    shutil.copyfile(a.tail_audit, capture / 'six-phase-tail-preservation.json')
    (capture / 'source-inputs.json').write_text(json.dumps(inputs, indent=2) + '\n', encoding='utf-8')
    for src, name in [(a.source_audit, 'original-Jet-native-data.json'), (a.body_audit, 'torso-state-native-data.json'),
                      (a.authoring, 'original-Jet-authoring.json'), (a.producer_export/'work/Jet-corner-normal-transport.json', 'Jet-corner-normal-transport.json')]:
        shutil.copyfile(src, capture / name)
    started = datetime.now(timezone.utc)
    commands = [('append', [sys.executable, '-B', str(ROOT / 'character_appender.py'), '--single_character', 'Bomberman']),
                ('assemble', ['cmd.exe', '/d', '/c', str(ROOT / 'patch_extra.bat')])]
    steps = []
    for name, argv in commands:
        print(json.dumps(dict(step=name, cwd=str(space.resolve()), argv=argv)), flush=True)
        with (capture / (name + '.stdout.log')).open('wb') as out, (capture / (name + '.stderr.log')).open('wb') as err:
            result = subprocess.run(argv, cwd=space, stdout=out, stderr=err, timeout=1200,
                                    env=dict(os.environ, PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1'),
                                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        steps.append(dict(step=name, exit_code=result.returncode))
        if result.returncode:
            raise RuntimeError('Trial ' + name + ' failed; preserve ' + str(capture))
    log = (space / 'output.log').read_text(encoding='utf-8', errors='replace')
    found = re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)', log, re.M)
    if not found or not re.search(r'Added Character:\s*BOMBERMAN\b', log):
        raise ValueError('Fresh Bomberman registration absent')
    for source, destination in [('ssb64asm_extra.z64', 'ssb64asm_extra.z64'),
                                ('logfile.log', 'symbols.log'), ('output.log', 'output.log')]:
        path = space / source
        if datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) < started:
            raise ValueError('Stale trial output')
        shutil.copyfile(path, capture / destination)
    shutil.copytree(space / 'build/extra_characters/Bomberman', capture / 'package')
    for name in ('File.asm', 'Character.asm', 'CharacterSelect.asm', 'TagTeam.asm'):
        shutil.copyfile(space / 'src' / name, capture / name)
    if inventory(package) != inputs or inventory(a.package) != old_proposal or inventory(ROOT / 'extra_characters/Bomberman') != baseline:
        raise ValueError('Canonical or trial inputs changed')
    if sha(space / 'src/InputDelay.asm') != sha(delays[0]) or sha(delays[0]) != sha(delays[1]):
        raise ValueError('Canonical InputDelay changed')
    receipt = dict(schema='bomberman-source53-original-Jet-six-phase-fireball-trial-v1', fighter_id=found[1],
                   rom=str((capture / 'ssb64asm_extra.z64').resolve()), rom_sha256=sha(capture / 'ssb64asm_extra.z64'),
                   symbols=str((capture / 'symbols.log').resolve()), symbols_sha256=sha(capture / 'symbols.log'),
                   baseline_build_sha256=sha(a.baseline_capture / 'build.json'), resource_report_sha256=sha(a.resource / 'resource.json'),
                   source_inputs_sha256=sha(capture/'source-inputs.json'),
                   source_manifest_sha256=sha(capture/'inputs/source-manifest.json'),
                   canonical_input_delay_sha256=sha(delays[0]),
                   producer_repeat_sha256=sha(a.producer_export/'repeat-v1.json'),
                   canonical_package_unchanged=True, all196_packets_RAW_exact=True,
                   inherited565_motion_audit_not_rerun=True,
                   source_authoring_sha256=sha(a.authoring), native_data_regression_sha256=sha(a.body_audit),
                   original_Jet_native_data_sha256=sha(a.source_audit),
                   saved_corner_normal_transport_sha256=sha(a.producer_export/'work/Jet-corner-normal-transport.json'),
                   steps=steps, installed=False,
                   compiled_native_or_render_or_gameplay_accepted=False)
    (capture / 'build.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
