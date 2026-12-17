"""Build and qualify the full29 SRAM96 candidate with a Bomberman-only R8 delta.

Clippy joined after R8. With extra_characters/Clippy present the roster is the same 29
packages plus Clippy; without it the original full29 expectations apply unchanged.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
R6 = ROOT/'artifacts/near-completion-full29-20261211-r6'
CLIPPY = 'extra_characters/Clippy/'
CLIPPY_FILES, CLIPPY_MOTIONS = 72, 48
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            result.update(chunk)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or out.exists():
        raise ValueError('Existing lease and fresh full29 output required')
    out.mkdir(parents=True)
    started = time.time()

    def canonical():
        if (ROOT/'src/InputDelay.asm').read_bytes() != (ROOT/'smashremix/src/InputDelay.asm').read_bytes():
            raise ValueError('Canonical InputDelay required')

    def step(name, argv, env=None):
        print('Starting', name, flush=True)
        with (out/(name+'.stdout.log')).open('w') as stdout, (out/(name+'.stderr.log')).open('w') as stderr:
            code = subprocess.call(argv, stdout=stdout, stderr=stderr, env=env)
        print(name, 'exit', code, flush=True)
        if code:
            print((out/(name+'.stdout.log')).read_text(errors='replace')[-2500:])
            print((out/(name+'.stderr.log')).read_text(errors='replace')[-5000:])
            raise SystemExit(code)

    canonical()
    from scripts.bomberman import owned_finishing80_v1 as BOM_GUARD
    from scripts import ninja_alpha_edge as SUB_GUARD
    from scripts.blitz import owned93_compact_source_v1 as BLITZ_GUARD
    from scripts.skellington import movement_owned107_contract_v1 as JACK_GUARD
    from scripts.boris import public_owned130 as BORIS_GUARD
    from scripts.gengar import owned_jump_startup_v1 as GENGAR_GUARD
    bom_subject = BOM_GUARD.guard(ROOT/'extra_characters/Bomberman')
    SUB_GUARD.guard(ROOT/'extra_characters/SubZero')
    SUB_GUARD.guard(ROOT/'extra_characters/Scorpion')
    compact_subject = BLITZ_GUARD.guard(ROOT/'extra_characters/Blitz')
    JACK_GUARD.guard(ROOT/'extra_characters/Skellington')
    boris_marker, boris_inventory = BORIS_GUARD.guard130(ROOT/'extra_characters/Boris')
    GENGAR_MARKER = '40000f504b0ed4922115ea0ae65705efb2fb4d5605806e4799d56073f67a1437'
    gengar_subject = GENGAR_GUARD.guard(ROOT/'extra_characters/Gengar', GENGAR_MARKER)
    if len(compact_subject['required_inventory']) != 122 or len(boris_inventory) != 130 or gengar_subject['required_count'] != 506:
        raise ValueError('Qualified full29 source inventory changed')
    old_candidate = R6/'EXTRA29-FINISHING-R6-SRAM96.z64'
    if digest(old_candidate) != '856ba79a767d440a7fd496e96cf2381ca2b5cc477f748427ce21487bf6d182e7':
        raise ValueError('Exact qualified R6 baseline required')
    boris_review = R6/'Boris-normal-route-Root-review.json'
    review = json.loads(boris_review.read_bytes())
    if not review['passed'] or not review['accepted_for_next_full29_build']:
        raise ValueError('Qualified Boris130 full29 review required')
    source_paths = ['character_appender.py', 'patch_extra.bat', '.gitattributes',
        'smashremix_extra/smashremix/characterselect.py', 'smashremix_extra/smashremix/preview_resources.py',
        'smashremix_extra/smashremix/sram.py', 'scripts/blitz/boot_check.py',
        'scripts/bomberman/runtime/verify_playtest_heap_v1.py',
        'scripts/bomberman/runtime/verify_native_heap.py',
        'scripts/bomberman/probe_native_suit_materials_v9.py',
        str(boris_review.relative_to(ROOT)), str(Path(__file__).relative_to(ROOT))]
    source_paths += [str(p.relative_to(ROOT)).replace('\\', '/')
        for folder in ('smashremix_extra', 'smashremix_overwrite')
        for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ('.py', '.asm')]
    source_paths += [str(p.relative_to(ROOT)).replace('\\', '/')
        for p in (ROOT/'scripts/bomberman').rglob('*.py')]
    source_paths += ['scripts/subzero_pipeline.py', 'scripts/scorpion_pipeline.py',
        'scripts/ninja_alpha_edge.py', 'scripts/ninja_native_frame_capture.py',
        'scripts/blitz_pipeline.py', 'scripts/skellington_pipeline.py',
        'scripts/gengar/owned_jump_startup_v1.py', 'scripts/gengar/prepare_owned_jump_startup_v1.py',
        'scripts/gengar/export_owned_jump_startup_v1.py', 'scripts/gengar/repeat_jump_startup_v2.py']
    source_paths += list(BORIS_GUARD.TRACKED_HELPERS)+list(BORIS_GUARD.FUTURE_OWNED_HELPERS)
    source_paths += [str(p.relative_to(ROOT)).replace('\\', '/')
        for p in (ROOT/'tests').glob('*.py') if p.name.startswith(('test_css', 'test_sram96', 'test_tagteam', 'css_native', 'blitz_mips', 'test_ninja'))]
    source_paths = sorted(set(source_paths))
    source_before = {name: digest(ROOT/name) for name in source_paths}
    (out/'source-before.json').write_text(json.dumps(source_before, indent=2)+'\n')
    packages = sorted(p.name for p in (ROOT/'extra_characters').iterdir() if p.is_dir() and not p.name.startswith('_'))
    with_clippy = 'Clippy' in packages
    package_count, fighter_count = (30, 127) if with_clippy else (29, 126)
    if len(packages) != package_count:
        raise ValueError(f'Full roster of {package_count} packages required, found {len(packages)}')
    tracked = set(subprocess.check_output(['git', 'ls-files', '-z', '--', 'extra_characters', 'extra_stages'], text=True).split('\0'))
    tracked.update(str(p.relative_to(ROOT)).replace('\\', '/') for p in (ROOT/'extra_characters/Bomberman/finishing_source').glob('*') if p.is_file())
    tracked.add('extra_characters/Bomberman/sounds/announcer.aifc')
    before = {p: digest(ROOT/p) for p in sorted(tracked) if p and (ROOT/p).is_file()}
    (out/'package-before.json').write_text(json.dumps(before, indent=2)+'\n')
    old_package_map = json.loads((R6/'package-before.json').read_bytes())
    prefix = 'extra_characters/Bomberman/'
    added = {prefix+'finishing_source/bomberman-finishing80.blend', prefix+'finishing_source/profile.json',
             prefix+'sounds/announcer.aifc'}
    changed = {prefix+n for n in ('BombermanSpecial.asm', 'animation_sources.json', 'bomb.bin', 'config.yaml',
        'grabs_data.asm', 'main.asm', 'animations/BRAKE.bin', 'animations/DASH.bin',
        'animations/DASH_ATTACK.bin', 'animations/FALL.bin', 'animations/IDLE.bin',
        'animations/JUMP.bin', 'animations/JUMP_AERIAL.bin', 'animations/JUMP_SQUAT.bin',
        'animations/LAND.bin', 'animations/RUN.bin', 'animations/RUN_TURN.bin', 'animations/TURN.bin',
        'source-manifest.json')}
    clippy_files = {n for n in before if n.startswith(CLIPPY)}
    if len(clippy_files) != (CLIPPY_FILES if with_clippy else 0):
        raise ValueError('Clippy package file count changed')
    if set(before) != set(old_package_map)|added|clippy_files:
        raise ValueError('Unexpected full29 package census change')
    if any(before[n] != h for n, h in old_package_map.items() if n not in changed):
        raise ValueError('Unrelated package/stage input changed since R6')
    actual_bom = {prefix+n: BOM_GUARD.O.sha(raw) for n, raw in bom_subject['files'].items() if n != BOM_GUARD.BACKUP}
    if {n: h for n, h in before.items() if n.startswith(prefix)} != actual_bom:
        raise ValueError('Installed Bomberman source differs from its exact guard')
    step('append', [sys.executable, '-u', 'character_appender.py', '--sram-profile', 'banked96'])
    step('assemble', [os.environ['COMSPEC'], '/d', '/c', 'call patch_extra.bat'])
    candidate = out/'EXTRA29-BOMBERMAN-R8-SRAM96.z64'
    for src, dst in [('ssb64asm_extra.z64', candidate.name), ('logfile.log', 'symbols.log'), ('output.log', 'output.log'),
        ('main.asm', 'generated-main.asm'), ('src/CharacterSelect.asm', 'CharacterSelect.asm'),
        ('src/ExtraCharacterSelect.asm', 'ExtraCharacterSelect.asm'), ('src/File.asm', 'File.asm'),
        ('src/Character.asm', 'Character.asm'), ('src/TagTeam.asm', 'TagTeam.asm'), ('src/SRAM.asm', 'SRAM.asm'),
        ('src/Bonus.asm', 'Bonus.asm'), ('src/SRAM96.asm', 'SRAM96.asm'), ('src/ExtraSRAM96.asm', 'ExtraSRAM96.asm'),
        ('src/ExtraSRAMLayout.asm', 'ExtraSRAMLayout.asm'), ('src/Boot.asm', 'Boot.asm'),
        ('build/sram-layout.json', 'sram-layout.json')]:
        shutil.copy2(ROOT/src, out/dst)
    shutil.copytree(ROOT/'src', out/'generated-src')
    motion_counts = {'Bomberman': 199, 'SubZero': 61, 'Scorpion': 58, 'Skellington': 64,
                     'Blitz': 73, 'Boris': 82, 'Gengar': 162, 'Zangief': 17}
    if with_clippy:
        motion_counts['Clippy'] = CLIPPY_MOTIONS
    selected = list(motion_counts)
    for package in selected:
        shutil.copytree(ROOT/'build/extra_characters'/package, out/('processed-'+package))
    after = {p: digest(ROOT/p) for p in before}
    (out/'package-after.json').write_text(json.dumps(after, indent=2)+'\n')
    if before != after:
        raise ValueError('Character/stage package changed during build')
    canonical()
    log = (out/'output.log').read_text(errors='replace')
    ids = dict(re.findall(r'^([A-Z0-9_]+) ID: (0x[0-9A-Fa-f]+)', log, re.M))
    if not all(p.upper() in ids and f'Added Character: {p.upper()}' in log for p in packages):
        raise ValueError('Full29 fighter registration failed')
    original_checker = (ROOT/'scripts/blitz/boot_check.py').read_text()
    checker = out/'full_roster_boot_check.py'
    checker.write_text(original_checker.replace('DMA_SOURCE = 0x02C00000', 'DMA_SOURCE = 0x03C00000')
        .replace('0x3C0402C0, 0x3C058040', '0x3C0403C0, 0x3C058040'))
    spec = importlib.util.spec_from_file_location('full_roster_boot_check', checker)
    boot_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(boot_module)
    boot_module.ROOT = ROOT
    boot = boot_module.audit(candidate, out/'symbols.log')
    (out/'boot.json').write_text(json.dumps(boot, indent=2)+'\n')
    boot_module.write_profile(boot, out)
    env = dict(os.environ, CSS_TEST_ROM=str(candidate), CSS_TEST_SYMBOLS=str(out/'symbols.log'),
        TAGTEAM_TEST_ROM=str(candidate), TAGTEAM_TEST_SYMBOLS=str(out/'symbols.log'),
        SRAM96_TEST_ROM=str(candidate), SRAM96_TEST_SYMBOLS=str(out/'symbols.log'))
    step('css-regressions', [sys.executable, '-m', 'unittest', 'tests.test_css_preview_generation',
        'tests.test_css_preview_runtime', 'tests.test_css_particle_heap_runtime', 'tests.test_tagteam_match_pool',
        'tests.test_tagteam_match_pool_runtime', 'tests.test_sram96_generation', 'tests.test_sram96_runtime',
        'tests.test_sram96_capture_metadata', 'tests.css_native_file_metadata_controls', 'tests.test_ninja_alpha_edge', '-v'], env)
    from tests.blitz_mips import symbols
    from tests.test_css_preview_runtime import CssRom as CompiledRom
    from tests.css_native_files import compiled_file_table, compiled_fighter_count
    rom = CompiledRom(candidate)
    labels = symbols(out/'symbols.log')
    table = compiled_file_table(rom)
    if compiled_fighter_count(labels) != fighter_count:
        raise ValueError(f'Native{fighter_count} fighter inventory changed')
    content = []
    file_text = (out/'File.asm').read_text()
    for package, expected in motion_counts.items():
        upper = package.upper()
        pairs = re.findall(r'^\s*constant\s+('+upper+r'_ANIM_\w+)\(0x([0-9A-Fa-f]+)\)', file_text, re.M)
        aliases = {a: int(b, 16) for a, b in pairs}
        if len(aliases) != expected or len(pairs) != expected:
            raise ValueError('Motion alias count changed: '+package)
        sources = {p.stem.upper(): p for p in (ROOT/'extra_characters'/package/'animations').glob('*.bin')}
        if len(sources) != expected:
            raise ValueError('Physical motion count changed: '+package)
        motions = []
        for alias, fid in aliases.items():
            path = sources[alias.removeprefix(upper+'_ANIM_')]
            raw = bytes(table[fid].extract('data'))
            if raw != path.read_bytes():
                raise ValueError('Compiled motion differs: '+alias)
            motions.append(dict(alias=alias, File_id=fid, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        struct_at = labels['Character.'+upper+'_character_struct']
        kind = rom.fighter_id(struct_at)
        main_id, model_id = rom.word(struct_at), rom.word(struct_at+12)
        processed = out/('processed-'+package)
        for fid, path in ((main_id, 'main.bin'), (model_id, 'character.bin')):
            if bytes(table[fid].extract('data')) != (processed/path).read_bytes():
                raise ValueError('Compiled Main/model differs: '+package)
        content.append(dict(package=package, kind=kind, Main_id=main_id, model_id=model_id,
            animation_count=expected, animations=motions, processed_Main_model_exact=True))
    (out/'compiled-current-content.json').write_text(json.dumps(dict(passed=True, fighter_records=fighter_count,
        native_File_count=len(table), packages=content, Bomberman_owned80_included=True,
        native_actor_or_GPU_execution=False), indent=2)+'\n')
    (out/'build.json').write_text(json.dumps(dict(rom_sha256=digest(candidate),
        symbols_sha256=digest(out/'symbols.log')), indent=2)+'\n')
    step('motion-heap', [sys.executable, '-B', '-u', 'scripts/bomberman/runtime/verify_playtest_heap_v1.py',
        '--rom', str(candidate), '--symbols', str(out/'symbols.log'), '--output', str(out/'motion-heap.json')])
    heap = json.loads((out/'motion-heap.json').read_bytes())
    if (heap['rom_sha256'] != digest(candidate) or heap['native_fighters_scanned'] != fighter_count or
            not heap['capture_identity_verified'] or not heap['all_motion_and_menu_bindings_accounted']):
        raise ValueError(f'Native{fighter_count} motion sizing failed')
    for package in selected:
        target = out/('source-snapshot-'+package)
        package_prefix = 'extra_characters/'+package+'/'
        for name in before:
            if name.startswith(package_prefix):
                destination = target/name[len(package_prefix):]
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT/name, destination)
    tests = (out/'css-regressions.stderr.log').read_text()
    match = re.search(r'Ran (\d+) tests', tests)
    if not match or int(match[1]) != 79 or '\nOK\n' not in tests or 'skipped=' in tests:
        raise ValueError('Fresh79 regression qualification failed')
    BOM_GUARD.guard(ROOT/'extra_characters/Bomberman')
    if GENGAR_GUARD.guard(ROOT/'extra_characters/Gengar', GENGAR_MARKER)['all_RAW'] != gengar_subject['all_RAW']:
        raise ValueError('Gengar source changed during build')
    if BORIS_GUARD.guard130(ROOT/'extra_characters/Boris')[1] != boris_inventory:
        raise ValueError('Boris source changed during build')
    source_after = {name: digest(ROOT/name) for name in source_paths}
    (out/'source-after.json').write_text(json.dumps(source_after, indent=2)+'\n')
    if source_before != source_after:
        raise ValueError('Shared build/test source changed during qualification')
    receipt = dict(schema='full29-R8-Bomberman-owned80-build-v1', source_inputs_unchanged=True,
        started_utc=datetime.fromtimestamp(started, timezone.utc).isoformat(),
        completed_utc=datetime.now(timezone.utc).isoformat(), rom=str(candidate), rom_sha256=digest(candidate),
        rom_bytes=candidate.stat().st_size, symbols_sha256=digest(out/'symbols.log'), package_count=package_count,
        packages={p: ids[p.upper()] for p in packages}, tracked_package_files=len(before),
        package_inputs_unchanged=True, canonical_input_delay=True, append_exit=0, assemble_exit=0,
        css_regression_tests=79, css_regression_failures=0, boot=boot, save_profile='banked96',
        actual_fighter_records=fighter_count, native_File_count=len(table), native_get_size_requests=heap['native_get_size_requests'],
        Bomberman_motion_heap_bytes=heap['complete_motion_heap_bytes'], Bomberman_owned80_included=True,
        Bomberman_profile_SHA256=BOM_GUARD.PUBLIC_PROFILE_SHA, Bomberman_manifest_SHA256=BOM_GUARD.PUBLIC_MANIFEST_SHA,
        old_saves_accessed=False, live_or_hardware_acceptance=False)
    (out/'build-receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    (out/'build.json').write_text(json.dumps(dict(rom_sha256=receipt['rom_sha256'], symbols_sha256=receipt['symbols_sha256']), indent=2)+'\n')
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == '__main__':
    main()
