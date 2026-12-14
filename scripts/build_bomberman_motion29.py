"""Build and qualify a Bomberman motion revision against the frozen R8 full roster."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'artifacts/near-completion-full29-20261213-r8-v5'
R8 = '7d1633947d82f897fba51fefabd34bb8afe40af51fea4ebcceaa3afe94ba50c5'
LOCOMOTION = set('IDLE WALK DASH RUN BRAKE TURN RUN_TURN JUMP_SQUAT JUMP JUMP_AERIAL FALL LAND'.split())
REGRESSIONS = (
    'tests.test_css_preview_generation', 'tests.test_css_preview_runtime',
    'tests.test_css_particle_heap_runtime', 'tests.test_tagteam_match_pool',
    'tests.test_tagteam_match_pool_runtime', 'tests.test_sram96_generation',
    'tests.test_sram96_runtime', 'tests.test_sram96_capture_metadata',
    'tests.css_native_file_metadata_controls', 'tests.test_ninja_alpha_edge',
)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def inventory(package):
    return {path.relative_to(package).as_posix(): digest(path)
            for path in sorted(package.rglob('*')) if path.is_file()}


def check_source(package, baseline, slots):
    before = inventory(baseline)
    after = inventory(package)
    old_clips = {name: sha for name, sha in before.items() if name.startswith('animations/')}
    new_clips = {name: sha for name, sha in after.items() if name.startswith('animations/')}
    if len(old_clips) != 199 or old_clips.keys() != new_clips.keys():
        raise ValueError('The candidate must provide all 199 R8 animation filenames')
    changed = {Path(name).stem for name, sha in new_clips.items() if sha != old_clips[name]}
    if not changed or (slots is None and changed - LOCOMOTION) or (slots is not None and changed != set(slots)):
        raise ValueError(f'Unexpected changed motions: {sorted(changed)} (requested {slots})')
    for name in before.keys() | after.keys():
        if before.get(name) == after.get(name) or name in new_clips:
            continue
        # Models, game scripts, attributes, audio and dependencies are frozen.
        if not (name.endswith(('.blend', '.json')) or re.search(r'\.blend\d+$', name)):
            raise ValueError('Non-motion game input changed: ' + name)
    manifest = read(package / 'source-manifest.json')
    if after.get(manifest['active_source_scene']) != manifest['blend_sha256']:
        raise ValueError('Active scene differs from the matched candidate manifest')
    owned = read(package / 'animation_sources.json')['owned']
    for slot in changed:
        if after[f'animations/{slot}.bin'] != owned[slot]['sha256']:
            raise ValueError('Candidate motion differs from its source binding: ' + slot)
    return changed, after


def stage_workspace(source, workspace, package):
    ignore = shutil.ignore_patterns('.git', '__pycache__', '*.pyc')
    workspace.mkdir()
    for directory in ('extra_graphics', 'extra_imports', 'extra_music', 'extra_resources',
                      'extra_stages', 'extra_toggles', 'scripts', 'smashremix', 'smashremix_extra',
                      'smashremix_overwrite', 'src', 'templates', 'tests'):
        shutil.copytree(source / directory, workspace / directory, ignore=ignore)
    (workspace / 'extra_characters').mkdir()
    for fighter in (source / 'extra_characters').iterdir():
        target = workspace / 'extra_characters' / fighter.name
        if fighter.is_dir():
            shutil.copytree(package if fighter.name == 'Bomberman' else fighter, target, ignore=ignore)
        elif fighter.is_file():
            shutil.copy2(fighter, target)
    for filename in ('character_appender.py', 'SSB.py', 'patch_extra.bat', 'version.txt',
                     'ini.txt', 'rdb.txt', 'main.asm', '.gitattributes', '.gitmodules'):
        shutil.copy2(source / filename, workspace / filename)


def run(workspace, out, label, argv, env=None):
    print(f'{time.strftime("%H:%M:%S")} {label}', flush=True)
    log = out / (label + '.log')
    with log.open('xb') as stream:
        result = subprocess.run(argv, cwd=workspace, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{label} exited {result.returncode}, see {log}')


def compare_files(old_rom, rom, symbols, file_asm, package, changed):
    from tests.blitz_mips import symbols as parse_symbols
    from tests.css_native_files import compiled_file_table, compiled_fighter_count
    from tests.test_css_preview_runtime import CssRom

    image = CssRom(rom)
    old_image = CssRom(old_rom)
    old_files = compiled_file_table(old_image)
    files = compiled_file_table(image)
    labels = parse_symbols(symbols)
    if len(files) != 8351 or len(files) != len(old_files) or compiled_fighter_count(labels) != 126:
        raise ValueError('R8 native file or fighter inventory differs')
    aliases = {slot: int(native, 16) for slot, native in re.findall(
        r'^\s*constant BOMBERMAN_ANIM_(\w+)\(0x([\dA-Fa-f]+)\)', file_asm.read_text(), re.M)}
    if len(aliases) != 199 or len(set(aliases.values())) != 199:
        raise ValueError('Bomberman motion aliases differ from the 199-file package')
    for slot, native in aliases.items():
        if files[native].extract('data') != (package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Compiled motion does not match its source: ' + slot)
    actual = set()
    changed_ids = {aliases[slot] for slot in changed}
    for index, (a, b) in enumerate(zip(old_files, files)):
        if (a.idx, a.res) != (b.idx, b.res) or (a.tbl != b.tbl and index not in changed_ids):
            raise ValueError(f'Native relocation metadata changed for File {index}')
        if index in changed_ids:
            # The appender locates the first nonzero node pointer in each new Figatree.
            first_node = next((offset for offset in range(0, len(b.data), 4)
                               if any(b.data[offset:offset + 4])), None)
            if first_node is None or b.tbl != first_node:
                raise ValueError(f'Compiled motion relocation head differs for File {index}')
        if a.data != b.data:
            actual.add(index)
    if actual != changed_ids:
        raise ValueError(f'Unexpected stored native File differences: {sorted(actual)}')
    fighter = labels['Character.BOMBERMAN_character_struct']
    old_fighter = parse_symbols(old_rom.parent / 'symbols.log')['Character.BOMBERMAN_character_struct']
    routes = {name: [] for name in changed}
    # Compare all descriptors, including move-script pointers and transform flags.
    # The different walk speeds, both jumps, turn variants and menu uses share clips.
    for table_name, pointer in [('action', 0x64), ('menu', 0x68)]:
        def descriptors(image_, actor):
            count = (image_.word(actor + 0x6C) if table_name == 'action' else
                     image_.word(image_.word(actor + 0x70)))
            if not 0 < count <= 512:
                raise ValueError('Invalid movement descriptor count')
            return image_.block(image_.word(actor + pointer), count * 12)
        rows = descriptors(image, fighter)
        if rows != descriptors(old_image, old_fighter):
            raise ValueError('R8 movement descriptors changed: ' + table_name)
        names = {aliases[slot]: slot for slot in changed}
        for offset in range(0, len(rows), 12):
            slot = names.get(int.from_bytes(rows[offset:offset + 4], 'big'))
            if slot is not None:
                routes[slot].append([table_name, offset // 12 + (6 if table_name == 'action' else 0)])
    if any(not ids for ids in routes.values()):
        raise ValueError('A reviewed movement clip has no compiled action or menu binding')
    # The motion descriptor array starts at action 6. The menu array starts at zero.
    bindings = {}
    for name, pointer, index in [('Fall', 0x64, 0x1A - 6), ('FallAerial', 0x64, 0x1B - 6),
                                 ('menu 9', 0x68, 9)]:
        row = image.word(fighter + pointer) + 12 * index
        native, flags = image.word(row), image.word(row + 8)
        if native != aliases['FALL'] or flags != 1:
            raise ValueError('Compiled FALL binding differs: ' + name)
        bindings[name] = {'File': native, 'flags': flags}
    return dict(native_File_count=len(files), unchanged_native_Files=len(files) - len(actual),
                changed_motions={slot: aliases[slot] for slot in sorted(changed)},
                FALL_bindings=bindings, movement_bindings=routes, fighter_id=hex(image.fighter_id(fighter)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--package', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--baseline', default=BASELINE, type=Path,
                        help='R8 capture containing workspace/ and candidate/')
    parser.add_argument('--slots', nargs='+', help='Exact set of motion names expected to change')
    args = parser.parse_args()
    source, out, base = (path.resolve() for path in (args.package, args.output, args.baseline))
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Run through scripts/heavy_resource.py')
    if out.exists() or not out.is_relative_to(ROOT / 'artifacts') or any(
            out.is_relative_to(path) for path in (source, base)):
        raise ValueError('Select a fresh artifacts directory outside the package and R8 capture')
    old, frozen = base / 'candidate', base / 'workspace'
    old_rom = old / 'EXTRA29-BOMBERMAN-R8-SRAM96.z64'
    if digest(old_rom) != R8 or read(old / 'qualification.json')['ROM_SHA256'] != R8:
        raise ValueError('Qualified R8 ROM required')
    changed, source_inventory = check_source(source, frozen / 'extra_characters/Bomberman', args.slots)
    workspace, candidate = out / 'workspace', out / 'candidate'
    candidate.mkdir(parents=True)
    write(candidate / 'source-inputs.json', source_inventory)
    print('Copying frozen R8 build inputs', flush=True)
    stage_workspace(frozen, workspace, source)
    staged = workspace / 'extra_characters/Bomberman'
    if inventory(staged) != source_inventory:
        raise ValueError('Candidate package changed during staging')
    for name, sha in read(old / 'package-before.json').items():
        if not name.startswith('extra_characters/Bomberman/') and digest(workspace / name) != sha:
            raise ValueError('Isolated roster input differs from R8: ' + name)
    def check_input_delay():
        if (workspace / 'src/InputDelay.asm').read_bytes() != (workspace / 'smashremix/src/InputDelay.asm').read_bytes():
            raise ValueError('Canonical InputDelay required')
    check_input_delay()
    run(workspace, candidate, 'append', [sys.executable, '-B', '-u', 'character_appender.py', '--sram-profile', 'banked96'])
    run(workspace, candidate, 'assemble', [os.environ['COMSPEC'], '/d', '/c', 'call patch_extra.bat'])
    check_input_delay()
    rom, symbols = candidate / 'ssb64asm_extra.z64', candidate / 'symbols.log'
    for filename, target in [('ssb64asm_extra.z64', rom), ('logfile.log', symbols),
                             ('output.log', candidate / 'output.log'), ('src/File.asm', candidate / 'File.asm'),
                             ('build/sram-layout.json', candidate / 'sram-layout.json')]:
        shutil.copy2(workspace / filename, target)
    log = (candidate / 'output.log').read_text(errors='replace')
    ids = dict(re.findall(r'^([A-Z0-9_]+) ID: (0x[0-9A-Fa-f]+)', log, re.M))
    for name, kind in read(old / 'build-receipt.json')['packages'].items():
        if ids.get(name.upper()) != kind or f'Added Character: {name.upper()}' not in log:
            raise ValueError('Fresh fighter registration differs: ' + name)
    identity = {'rom_sha256': digest(rom), 'symbols_sha256': digest(symbols)}
    write(candidate / 'build.json', identity)
    sys.path[:0] = [str(workspace), str(workspace / 'tests')]
    delta = compare_files(old_rom, rom, symbols, candidate / 'File.asm', staged, changed)
    if int(delta['fighter_id'], 16) != int(ids['BOMBERMAN'], 16):
        raise ValueError('Registered and compiled Bomberman IDs disagree')
    write(candidate / 'native-File-delta.json', delta)
    spec = importlib.util.spec_from_file_location('full_roster_boot_check', old / 'full_roster_boot_check.py')
    boot_check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(boot_check)
    boot_check.ROOT = workspace
    boot = boot_check.audit(rom, symbols)
    write(candidate / 'boot.json', boot)
    boot_check.write_profile(boot, candidate)
    env = os.environ.copy()
    for prefix in ('CSS', 'TAGTEAM', 'SRAM96'):
        env[prefix + '_TEST_ROM'] = str(rom)
        env[prefix + '_TEST_SYMBOLS'] = str(symbols)
    run(workspace, candidate, 'regressions', [sys.executable, '-B', '-m', 'unittest', *REGRESSIONS, '-v'], env)
    regressions = (candidate / 'regressions.log').read_text(errors='replace')
    if not re.search(r'^Ran 79 tests in .*\n\s*OK$', regressions, re.M):
        raise ValueError('Full roster qualification requires 79 passing tests without skips')
    for label, script in [('motion-heap', 'verify_playtest_heap_v1.py'),
                          ('bomberman-callbacks', 'check_playtest_feedback_v1.py'),
                          ('translation-guard', 'check_translation_guard_v1.py')]:
        run(workspace, candidate, label, [sys.executable, '-B', 'scripts/bomberman/runtime/' + script,
            '--rom', rom, '--symbols', symbols, '--output', candidate / (label + '.json')])
    heap = read(candidate / 'motion-heap.json')
    callbacks = read(candidate / 'bomberman-callbacks.json')
    translation = read(candidate / 'translation-guard.json')
    if (heap['native_fighters_scanned'] != 126 or not heap['all_motion_and_menu_bindings_accounted']
            or not heap['capture_identity_verified'] or heap['rom_sha256'] != identity['rom_sha256']
            or not callbacks['passed'] or callbacks['tests'] != 23 or not translation['passed']
            or not all(row['stack_restored'] for row in translation['rows'])):
        raise ValueError('Native sizing, callback or translation evidence differs')
    if inventory(staged) != source_inventory or inventory(source) != source_inventory:
        raise ValueError('Matched source package changed during qualification')
    receipt = dict(passed=True, ROM=str(rom), ROM_SHA256=identity['rom_sha256'],
                   symbols_SHA256=identity['symbols_sha256'], baseline_ROM_SHA256=R8,
                   fighter_id=ids['BOMBERMAN'], save_profile='banked96', package_count=29,
                   source_inventory_SHA256=digest(candidate / 'source-inputs.json'),
                   stability_checks=79, native_fighters_sized=126, bomb_callback_checks=23,
                   motion_heap_bytes=heap['complete_motion_heap_bytes'], null_translation_guard=True,
                   boot_checks_passed=boot['offline_boot_checks_passed'], native_File_delta=delta,
                   hardware_or_live_match_acceptance=False)
    write(candidate / 'qualification.json', receipt)
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == '__main__':
    main()
