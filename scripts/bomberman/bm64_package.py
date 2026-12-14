"""Stage and replay the movement scene together with its R8 fighter package."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import owned_finishing80_v1 as parent

PROFILE = 'movement_source/profile.json'
SCENE = 'movement_source/bomberman-bm64.blend'
MANIFEST = 'source-manifest.json'
ANIMATIONS = 'animation_sources.json'


def read(path):
    return json.loads(path.read_bytes())


def stage(source, study, output):
    original = parent.guard(source)
    movement = read(study / 'profile.json')
    if output.exists() or movement['scene'] != SCENE:
        raise ValueError('Expected a fresh destination and the baked BM64 scene')
    shutil.copytree(source, output)
    (output / PROFILE).parent.mkdir()
    shutil.copyfile(study / 'bomberman-bm64.blend', output / SCENE)
    shutil.copyfile(study / 'profile.json', output / PROFILE)
    inventory = read(source / ANIMATIONS)
    manifest = original['manifest']
    for slot in movement['movement_slots']:
        name = f'animations/{slot}.bin'
        shutil.copyfile(study / name, output / name)
        inventory['owned'][slot] = movement['clips'][slot]
        manifest['files'][name] = movement['clips'][slot]['sha256']
    (output / ANIMATIONS).write_bytes(parent.O.encoded(inventory))
    for name in (SCENE, PROFILE, ANIMATIONS):
        manifest['files'][name] = parent.O.sha((output / name).read_bytes())
    manifest.update(active_source_scene=SCENE, blend_sha256=movement['scene_sha256'])
    manifest['bm64_movement'] = dict(profile=PROFILE, base_manifest_sha256=parent.PUBLIC_MANIFEST_SHA)
    (output / MANIFEST).write_bytes(parent.O.encoded(manifest))
    guard(output)


def guard(package):
    package = parent.O.safe(package)
    profile = read(package / parent.PROFILE)
    movement = read(package / PROFILE)
    manifest = read(package / MANIFEST)
    inventory = read(package / ANIMATIONS)
    if parent.O.sha((package / parent.PROFILE).read_bytes()) != parent.PUBLIC_PROFILE_SHA:
        raise ValueError('R8 finishing profile changed')
    slots = movement['movement_slots']
    if (len(slots) != len(set(slots)) or not set(slots) <= set(inventory['owned'])
            or movement['actions'] != 80 + len(slots) or movement['scene'] != SCENE
            or movement['asset_sha256'] != profile['asset_sha256']
            or set(movement['clips']) != set(slots) | set(parent.REPLAY)
            or manifest['bm64_movement'] != dict(profile=PROFILE, base_manifest_sha256=parent.PUBLIC_MANIFEST_SHA)):
        raise ValueError('Movement scene inventory differs')
    expected = dict(profile['required286_payload_SHA256'])
    for slot in slots:
        row = movement['clips'][slot]
        if row != inventory['owned'][slot] or row['action'] != 'BOMBERMAN_64_' + slot:
            raise ValueError('Active action differs: ' + slot)
        expected[f'animations/{slot}.bin'] = row['sha256']
    expected.update({ANIMATIONS: manifest['files'][ANIMATIONS],
                     parent.PROFILE: parent.PUBLIC_PROFILE_SHA, PROFILE: manifest['files'][PROFILE],
                     SCENE: movement['scene_sha256']})
    actual = {p.relative_to(package).as_posix(): parent.O.sha(p.read_bytes())
              for p in package.rglob('*') if p.is_file()}
    for slot, row in movement['clips'].items():
        if inventory['owned'][slot] != row or actual.get(f'animations/{slot}.bin') != row['sha256']:
            raise ValueError('Replayed clip differs from its saved binding: ' + slot)
    if parent.BACKUP in actual:
        expected[parent.BACKUP] = profile['optional_backup_SHA256']
    if (set(actual) != set(expected) | {MANIFEST} or any(actual[n] != h for n, h in expected.items())
            or any(actual.get(n) != h for n, h in manifest['files'].items())
            or manifest['active_source_scene'] != SCENE or manifest['blend_sha256'] != actual[SCENE]):
        raise ValueError('Movement source, native packets or preserved R8 inputs differ')
    return dict(profile=profile, movement=movement, manifest=manifest, physical_files=len(actual), files=actual)


def dispatch(source):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-package', type=Path, default=source)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--bomb-profile', choices=('hero',), default='hero')
    args = parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Use scripts/heavy_resource.py')
    before = guard(source)
    out = (args.output or ROOT / 'artifacts/bomberman/bm64-exports' /
           datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')).resolve()
    if out.is_relative_to(source.resolve()):
        raise ValueError('The export must be outside the source')
    out.mkdir(parents=True, exist_ok=False)
    from scripts.bomberman import prepare_owned_export_support_v1 as support
    generated = support.generate(out / 'support', False)
    if not generated['passed']:
        raise ValueError('Could not regenerate the source reference')
    subprocess.run(['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe',
                    '--background', '--factory-startup', '--threads', '2', '--python-exit-code', '1',
                    '--python', str(ROOT / 'scripts/bomberman/bm64_scene.py'), '--',
                    '--package', str(source), '--reference', str(out / 'support/authoring-reference'),
                    '--output', str(out / 'replay')], check=True)
    if read(out / 'replay/profile.json') != before['movement']:
        raise ValueError('Reopened movement scene did not reproduce its profile')
    target = out / 'Bomberman'
    shutil.copytree(source, target)
    for slot in before['movement']['clips']:
        name = 'animations/' + slot + '.bin'
        shutil.copyfile(out / 'replay' / name, target / name)
    if guard(target)['files'] != before['files'] or guard(source)['files'] != before['files']:
        raise ValueError('Source or completed matched export differs')
    (out / 'export.json').write_bytes(parent.O.encoded(dict(
        passed=True, stage=str(target), actions=before['movement']['actions'],
        replayed_clips=list(before['movement']['clips']), files=len(before['files']))))
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Stage the new movement scene over its original R8 package')
    for name in ('source', 'study', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    stage(args.source, args.study, args.output)
