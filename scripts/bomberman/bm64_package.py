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
R9_MANIFEST = '280c42326e79fd58938527a60050229c9d3c60390f2f0b54eb1fc0c3344d734a'
R10_MANIFEST = '88f4676a0f21c4db91482ef4da96391d7b77fc920e8f499daa4922523a8f628d'
R11_MANIFEST = 'ec23fa93395b7e296e8c8478a772bc1c8f50aa2955b0fbdddbdc5df6328883fa'
R12_MANIFEST = '3c825d6d04566e97fe8a98baa57d513aa27675abb8067c94d57e74fca923f702'
R13_MANIFEST = 'fdd9eacfc249b34674c329895403d03255753633a4e82aca3126d989abc5fb02'
R14_MANIFEST = 'c0a47cc103772931968ca7c76cf2a5f4fe615663573173239222c3112f2e03e3'
FEEDBACK_FILES = ('BombermanSpecial.asm', 'bomb.bin', 'main.asm', 'moves_data.asm')


def read(path):
    return json.loads(path.read_bytes())


def stage_bomb_tilt(source, output):
    from scripts.bomberman import bomb_tilt

    prior = guard(source)
    if prior['files'][MANIFEST] != R13_MANIFEST or output.exists():
        raise ValueError('Tilt the R13 bomb into a fresh matched package')
    raw, tilt = bomb_tilt.stage((source / 'bomb.bin').read_bytes())
    manifest = prior['manifest']
    bomb = manifest['bomb']
    bomb['tilt'] = tilt
    bomb['wick'] = tilt['wick']
    del bomb['floor_contact']['grounded_support_ring_y']
    bomb['floor_contact']['support'] = tilt['support']
    bomb['sha256'] = bomb['owned_Hero_fireball']['sha256'] = parent.O.sha(raw)
    manifest['files']['bomb.bin'] = bomb['sha256']
    manifest['whole_bomb_revision'] = dict(parent_manifest_sha256=R13_MANIFEST,
                                            parent_bomb_sha256=prior['files']['bomb.bin'])
    shutil.copytree(source, output)
    (output / 'bomb.bin').write_bytes(raw)
    (output / MANIFEST).write_bytes(parent.O.encoded(manifest))
    after = guard(output)['files']
    if {name for name in after if after[name] != prior['files'][name]} != {'bomb.bin', MANIFEST}:
        raise ValueError('The prop revision changed another R13 input')


def stage(source, study, output, feedback_source=None, run_turn=False, smash_source=None, recovery_source=None, aerial_source=None):
    original = guard(source) if any((feedback_source, run_turn, smash_source, recovery_source, aerial_source)) else parent.guard(source)
    movement = read(study / 'profile.json')
    if output.exists() or movement['scene'] != SCENE:
        raise ValueError('Expected a fresh destination and the baked BM64 scene')
    if feedback_source and original['files'][MANIFEST] != R9_MANIFEST:
        raise ValueError('Stage the playtest revision from the delivered R9 package')
    if run_turn and original['files'][MANIFEST] != R10_MANIFEST:
        raise ValueError('The direction-change repair requires the matched R10 package')
    if smash_source and original['files'][MANIFEST] != R11_MANIFEST:
        raise ValueError('The smash revision requires the released R11 package')
    if recovery_source and original['files'][MANIFEST] != R12_MANIFEST:
        raise ValueError('The recovery revision requires the reviewed R12 package')
    if aerial_source and original['files'][MANIFEST] != R14_MANIFEST:
        raise ValueError('The aerial and crouch revision requires the released R14 package')
    shutil.copytree(source, output)
    (output / PROFILE).parent.mkdir(exist_ok=True)
    shutil.copyfile(study / 'bomberman-bm64.blend', output / SCENE)
    shutil.copyfile(study / 'profile.json', output / PROFILE)
    inventory = read(source / ANIMATIONS)
    manifest = original['manifest']
    if aerial_source:
        from scripts.bomberman import bm64_aerials
        shutil.copyfile(aerial_source / 'moves_data.asm', output / 'moves_data.asm')
        manifest['files']['moves_data.asm'] = parent.O.sha((output / 'moves_data.asm').read_bytes())
        manifest['aerial_crouch_revision'] = dict(parent_manifest_sha256=R14_MANIFEST,
                                                  clips=list(bm64_aerials.TICKS))
    if recovery_source:
        from scripts.bomberman import jet_visibility
        raw, jet = jet_visibility.stage((source / 'character.bin').read_bytes())
        (output / 'character.bin').write_bytes(raw)
        manifest['files']['character.bin'] = jet['character_sha256']
        for name in ('main.asm', 'moves_data.asm'):
            shutil.copyfile(recovery_source / name, output / name)
            manifest['files'][name] = parent.O.sha((output / name).read_bytes())
        manifest['recovery_revision'] = dict(parent_manifest_sha256=R12_MANIFEST, jet=jet,
            asset_sha256=movement['asset_sha256'], special_fall='FALL',
            clips=['DASH_ATTACK', 'USP_GROUND', 'USP_AIR'])
    if smash_source:
        from scripts.bomberman import bomb_wick
        raw, wick = bomb_wick.stage((source / 'bomb.bin').read_bytes())
        (output / 'bomb.bin').write_bytes(raw)
        bomb = manifest['bomb']
        bomb['wick'] = wick
        bomb['sha256'] = bomb['owned_Hero_fireball']['sha256'] = parent.O.sha(raw)
        manifest['files']['bomb.bin'] = bomb['sha256']
        for name in ('main.asm', 'moves_data.asm'):
            shutil.copyfile(smash_source / name, output / name)
            manifest['files'][name] = parent.O.sha((output / name).read_bytes())
        manifest['smash_revision'] = dict(parent_manifest_sha256=R11_MANIFEST,
                                           clips=['FSMASH', 'USMASH', 'DSMASH'])
    if run_turn:
        binding = b'Action.TurnRun,File.BOMBERMAN_ANIM_RUN_TURN,BombermanMoves.run_turn,'
        main = (source / 'main.asm').read_bytes()
        if main.count(binding + b'0x1)') != 1 or movement['clips']['RUN_TURN']['flags'] != 0x40000001:
            raise ValueError('Expected one R10 turn-run binding and a matching source carrier')
        (output / 'main.asm').write_bytes(main.replace(binding + b'0x1)', binding + b'0x40000001)'))
        manifest['files']['main.asm'] = parent.O.sha((output / 'main.asm').read_bytes())
        manifest['run_turn_repair'] = dict(parent_manifest_sha256=R10_MANIFEST,
            clip='RUN_TURN', carrier_source='COMPAT_022', pivot_tick=12)
    if feedback_source:
        from tempfile import TemporaryDirectory
        from scripts.bomberman import bomb_floor
        with TemporaryDirectory(dir=output.parent) as temporary:
            item = Path(temporary) / 'item'
            bomb_floor.stage(source, item)
            for name in FEEDBACK_FILES:
                shutil.copyfile((item if (item / name).exists() else feedback_source) / name, output / name)
                manifest['files'][name] = parent.O.sha((output / name).read_bytes())
            manifest['bomb'] = read(item / MANIFEST)['bomb']
        manifest['stage_clear_playtest'] = dict(parent_manifest_sha256=R9_MANIFEST,
            clip='TAUNT', select_pose=4, aerial_landing_slots=['LandingAirN', 'LandingAirD'])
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
    recovery = manifest.get('recovery_revision')
    asset_sha = recovery['asset_sha256'] if recovery else profile['asset_sha256']
    if (len(slots) != len(set(slots)) or not set(slots) <= set(inventory['owned'])
            or movement['actions'] != 80 + len(slots) or movement['scene'] != SCENE
            or movement['asset_sha256'] != asset_sha
            or set(movement['clips']) != set(slots) | set(parent.REPLAY)
            or manifest['bm64_movement'] != dict(profile=PROFILE, base_manifest_sha256=parent.PUBLIC_MANIFEST_SHA)):
        raise ValueError('Movement scene inventory differs')
    expected = dict(profile['required286_payload_SHA256'])
    if 'stage_clear_playtest' in manifest:
        if (manifest['stage_clear_playtest']['parent_manifest_sha256'] != R9_MANIFEST
                or 'TAUNT' not in slots or manifest['bomb']['sha256'] != manifest['files']['bomb.bin']):
            raise ValueError('Incomplete playtest revision')
        expected.update({name: manifest['files'][name] for name in FEEDBACK_FILES})
    if 'run_turn_repair' in manifest:
        if (manifest['run_turn_repair']['parent_manifest_sha256'] != R10_MANIFEST
                or movement['clips']['RUN_TURN']['flags'] != 0x40000001):
            raise ValueError('Reversal source lost its required motion joint')
    if 'smash_revision' in manifest:
        if (manifest['smash_revision']['parent_manifest_sha256'] != R11_MANIFEST
                or not {'FSMASH', 'USMASH', 'DSMASH'} <= set(slots)
                or movement['clips']['FSMASH']['flags'] != 0x40000001):
            raise ValueError('Incomplete smash motion set or forward-step joint')
    if recovery:
        from scripts.bomberman import jet_visibility
        jet_clips = {'DASH_ATTACK', 'USP_GROUND', 'USP_AIR'}
        if (recovery['parent_manifest_sha256'] != R12_MANIFEST or recovery['special_fall'] != 'FALL'
                or set(recovery['clips']) != jet_clips or not jet_clips.issubset(slots)
                or movement['clips']['DASH_ATTACK']['flags'] != 0x40000001
                or recovery['jet']['base_character_sha256'] != jet_visibility.BASE
                or recovery['jet']['character_sha256'] != jet_visibility.R13):
            raise ValueError('Incomplete run, jet or fall revision')
        expected['character.bin'] = recovery['jet']['character_sha256']
    if 'whole_bomb_revision' in manifest:
        from scripts.bomberman import bomb_tilt, bomb_wick
        revision = manifest['whole_bomb_revision']
        bomb = manifest['bomb']
        packed = (package / 'bomb.bin').read_bytes()
        regenerated, orientation = bomb_tilt.stage(bomb_tilt.prior(packed))
        if (revision != dict(parent_manifest_sha256=R13_MANIFEST, parent_bomb_sha256=bomb_wick.R12_BOMB)
                or bomb['sha256'] != bomb_tilt.R14_BOMB
                or bomb['owned_Hero_fireball']['sha256'] != bomb_tilt.R14_BOMB
                or packed != regenerated or bomb['tilt'] != orientation
                or bomb['wick'] != bomb['tilt']['wick']
                or bomb['floor_contact']['support'] != bomb['tilt']['support']):
            raise ValueError('The body tilt or straight wick differs from the matched R14 resource')
    if 'aerial_crouch_revision' in manifest:
        from scripts.bomberman import bm64_aerials
        revision = manifest['aerial_crouch_revision']
        if revision != dict(parent_manifest_sha256=R14_MANIFEST, clips=list(bm64_aerials.TICKS)):
            raise ValueError('Aerial or crouch revision lineage differs')
        for slot, ticks in bm64_aerials.TICKS.items():
            row = movement['clips'][slot]
            if slot not in slots or (row['ticks'], row['loop'], row['flags']) != (ticks, slot == 'CROUCH', 1):
                raise ValueError('Aerial or crouch action timing differs: ' + slot)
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
    for name in ('source', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--study', type=Path, help='Reopened movement scene and clips')
    revision = parser.add_mutually_exclusive_group()
    revision.add_argument('--feedback-source', type=Path, help='R10 action bindings and expression script')
    revision.add_argument('--run-turn', action='store_true', help='Stage the repaired reversal over R10')
    revision.add_argument('--smash-source', type=Path, help='R12 smash events and bindings')
    revision.add_argument('--recovery-source', type=Path, help='R13 dash events and special fall binding')
    revision.add_argument('--tilt-bomb', action='store_true', help='Rotate the complete bomb over the matched R13 source')
    revision.add_argument('--aerial-source', type=Path, help='R15 aerial contact bindings')
    args = parser.parse_args()
    if args.tilt_bomb:
        stage_bomb_tilt(args.source, args.output)
    elif args.study:
        stage(args.source, args.study, args.output, args.feedback_source, args.run_turn, args.smash_source,
              args.recovery_source, args.aerial_source)
    else:
        parser.error('Supply --study for a movement revision or --tilt-bomb for the R14 prop')
