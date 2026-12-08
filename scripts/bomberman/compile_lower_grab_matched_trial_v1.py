"""Compile only an actual positive private source55/matched277 stage; never install."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import traceback
import uuid

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import lower_grab_matched_contract_v1 as OWN
from scripts.bomberman import export_lower_grab_matched_v1 as PRODUCER
from tests.blitz_mips import CompiledRom, symbols
from tests.css_native_files import compiled_file_table
from scripts.bomberman.runtime.verify_native_heap import relocation_size

SCHEMA = 'bomberman-private-lower55-matched277-compiled-trial-v1'
GENERATED = ('File.asm', 'Character.asm', 'CharacterSelect.asm', 'TagTeam.asm', 'FGM.asm', 'InputDelay.asm')
SHARED = ('smashremix/roms/original_extra.z64', 'smashremix/roms/filename_overrides_extra.txt')
HELPERS = tuple(dict.fromkeys((*PRODUCER.HELPERS,
    'scripts/bomberman/compile_lower_grab_matched_trial_v1.py', 'character_appender.py',
    'patch_extra.bat', 'smashremix_extra/constants.py', 'smashremix_extra/character/processor.py',
    'smashremix_extra/file_manager.py', 'smashremix_extra/injector/__init__.py',
    'smashremix_extra/injector/injector.py', 'smashremix_extra/injector/vpk0.py',
    'smashremix_extra/injector/file_appender.py',
    'tests/blitz_mips.py', 'tests/css_native_files.py', 'scripts/bomberman/runtime/verify_native_heap.py')))
ROLE_NAMES = ('HERO_NORMAL_EXPLOSION_29', 'HERO_HURT_0')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    return digest(OWN.chain(path).read_bytes())


def write_new(path, raw):
    OWN.chain(path, True)
    path.parent.mkdir(parents=True, exist_ok=True)
    OWN.chain(path.parent)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    OWN.need(path.read_bytes() == raw, 'New capture write differs: ' + str(path))


def save(path, value):
    raw = OWN.encode(value)
    temporary = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
    write_new(temporary, raw)
    OWN.chain(path.parent)
    if path.exists():
        OWN.chain(path)
    os.replace(temporary, path)
    OWN.need(path.read_bytes() == raw, 'Capture journal publication differs')


def copy_bytes(files, destination):
    OWN.need(not destination.exists(), 'Fresh capture directory required')
    OWN.chain(destination, True)
    destination.mkdir(parents=True)
    for name, raw in files.items():
        write_new(destination.joinpath(*OWN.PREDECESSOR.relative(name)), raw)
    OWN.need(OWN.PREDECESSOR.snapshot(destination, max(1, len(files))) == files, 'Captured tree differs RAW')


def aliases(path):
    rows = re.findall(r'^\s*constant\s+(BOMBERMAN_\w+)\(0x([0-9A-Fa-f]+)\)',
                      path.read_text(encoding='utf-8'), re.M)
    result = {name: int(value, 16) for name, value in rows}
    OWN.need(rows and len(result) == len(rows), 'Unique actual generated own File aliases required')
    return result


def audio_aliases(path):
    text = path.read_text(encoding='utf-8')
    result = {}
    for name in ROLE_NAMES:
        found = re.findall(r'constant\s+' + name + r'\((0x[0-9A-Fa-f]+)\)', text)
        OWN.need(len(found) == 1, 'Unique actual generated FGM role required: ' + name)
        result[name] = int(found[0], 16)
    OWN.need(len(set(result.values())) == len(result), 'Distinct hurt/explosion roles required')
    return result


def table_record(index, entry):
    return dict(file_id=index, stored_bytes=len(entry.data), stored_sha256=digest(entry.data),
                dependencies_hex=entry.idx.hex(), internal_head=entry.tbl, external_head=entry.res)


def inspect_compiled(capture, baseline, source_files, old_files):
    """Static actual-ROM readback; no native function, allocator or actor executes."""
    old_rom, rom = (CompiledRom(folder / 'ssb64asm_extra.z64') for folder in (baseline, capture))
    old_labels, labels = (symbols(folder / 'symbols.log') for folder in (baseline, capture))
    old_table, table = compiled_file_table(old_rom), compiled_file_table(rom)
    old_alias, current_alias = aliases(baseline / 'File.asm'), aliases(capture / 'File.asm')
    added_alias = {'BOMBERMAN_ANIM_' + slot for slot in OWN.NEW}
    OWN.need(set(current_alias) == set(old_alias) | added_alias, 'Exactly two new animation File aliases required')
    added_ids = {current_alias[name] for name in added_alias}
    OWN.need(len(added_ids) == 2 and len(table) == len(old_table) + 2
             and all(0 <= value < len(table) for value in current_alias.values()), 'Actual two-File insertion domain differs')
    surviving = [i for i in range(len(table)) if i not in added_ids]
    correspondence = dict(enumerate(surviving))
    OWN.need(all(correspondence[old_id] == current_alias[name] for name, old_id in old_alias.items()),
             'Actual File order is not the original table plus the two declared insertions')
    differences = []
    for old_id, new_id in correspondence.items():
        a, b = old_table[old_id], table[new_id]
        OWN.need(len(a.idx) % 2 == 0 and len(b.idx) % 2 == 0, 'Odd native File dependency list')
        old_dependencies = [value[0] for value in struct.iter_unpack('>H', a.idx)]
        OWN.need(all(value in correspondence for value in old_dependencies), 'Baseline dependency outside its actual File table')
        translated = b''.join(struct.pack('>H', correspondence[value]) for value in old_dependencies)
        if (a.data, translated, a.tbl, a.res) != (b.data, b.idx, b.tbl, b.res):
            differences.append(dict(old_id=old_id, new_id=new_id, old=table_record(old_id, a), new=table_record(new_id, b)))
    save(capture / 'all-File-correspondence.json', dict(schema='bomberman-two-stream-File-insertion-readback-v1',
        old_count=len(old_table), new_count=len(table), inserted_ids=sorted(added_ids),
        old_to_new=correspondence, differences=differences,
        actual_new_table=[table_record(i, entry) for i, entry in enumerate(table)]))
    OWN.need(not differences, 'Protected compiled File payloads/dependencies differ; retain File correspondence')

    resources = []
    for name, fid in current_alias.items():
        short = name.removeprefix('BOMBERMAN_')
        relative = ('animations/' + short.removeprefix('ANIM_') + '.bin' if short.startswith('ANIM_') else
                    {'MAIN': 'main.bin', 'CHARACTER': 'character.bin', 'SHIELD_POSE': 'shield_pose.bin',
                     'FILE_BOMB': 'bomb.bin', 'FILE_SPRITES': 'sprites.bin'}[short])
        raw = bytes(table[fid].extract('data'))
        OWN.need(raw == (capture / 'package' / relative).read_bytes(), 'Actual compiled resource differs from processed package: ' + name)
        # Character/Main pass through the existing HUD/attribute processor.
        # Their actual processed/compiled identities are checked separately;
        # the independent source277 guard remains their raw-source authority.
        if relative.startswith('animations/') or relative in ('bomb.bin', 'sprites.bin', 'shield_pose.bin'):
            OWN.need(raw == source_files[relative], 'Compiled protected raw resource differs from actual source277: ' + relative)
        resources.append(dict(alias=name, file_id=fid, path=relative, bytes=len(raw), sha256=digest(raw)))

    st, old_st = labels['Character.BOMBERMAN_character_struct'], old_labels['Character.BOMBERMAN_character_struct']
    fighter, old_fighter = rom.fighter_id(st), old_rom.fighter_id(old_st)
    OWN.need(fighter == old_fighter, 'Scoped one-character fighter ID unexpectedly changed')
    motion, count = rom.word(st + 0x64), rom.word(st + 0x6C)
    old_motion, old_count = old_rom.word(old_st + 0x64), old_rom.word(old_st + 0x6C)
    OWN.need(0 < count <= 512 and count == old_count, 'Actual unchanged native descriptor domain required')
    old_rows = [struct.unpack('>3I', old_rom.block(old_motion + i * 12, 12)) for i in range(count)]
    rows = [struct.unpack('>3I', rom.block(motion + i * 12, 12)) for i in range(count)]
    binding_rows = []
    changed_indices = {}
    for action, slot in zip((0xA6, 0xA7), OWN.NEW):
        status = struct.unpack('>5I', rom.block(0x80128DD8 + action * 20, 20))
        previous_status = struct.unpack('>5I', old_rom.block(0x80128DD8 + action * 20, 20))
        index = status[0] >> 22
        OWN.need(status == previous_status and index < count, 'Native common status/descriptor selector changed')
        fid, command, flags = rows[index]
        event = 'Bomberman.BombermanGrabsData.' + ('grab_native_v1' if action == 0xA6 else 'grab_pull_native_v1')
        old_slot = 'GRAB_NATIVE_V1' if action == 0xA6 else 'GRAB_PULL_NATIVE_V1'
        OWN.need(fid == current_alias['BOMBERMAN_ANIM_' + slot] and command == labels[event]
                 and flags == 0x10000001, 'Actual A6/A7 does not use its new stream with unchanged event/flags')
        OWN.need(old_rows[index] == (old_alias['BOMBERMAN_ANIM_' + old_slot], old_labels[event], flags),
                 'Actual baseline A6/A7 role differs')
        changed_indices[index] = fid
        binding_rows.append(dict(action=action, actual_descriptor=index, status_words=list(status),
            file_id=fid, alias='BOMBERMAN_ANIM_' + slot, flags=flags, command=command, command_symbol=event))
    for index, (before, after) in enumerate(zip(old_rows, rows)):
        OWN.need(before[2] == after[2], 'An unrelated native descriptor flag changed')
        if index not in changed_indices:
            expected = correspondence[before[0]] if before[0] in correspondence and not before[2] & 2 else before[0]
            OWN.need(after[0] == expected, 'An unrelated native descriptor resource changed')
    a8 = rom.word(0x80128DD8 + 0xA8 * 20)
    OWN.need(a8 == old_rom.word(0x80128DD8 + 0xA8 * 20) and a8 >> 22 == 0x3FE,
             'Descriptorless native A8 -2 hold must remain exact')
    grab_event = labels['Bomberman.BombermanGrabsData.grab_native_v1']
    old_grab_event = old_labels['Bomberman.BombermanGrabsData.grab_native_v1']
    OWN.need(rom.block(grab_event + 0x18, 2) == old_rom.block(old_grab_event + 0x18, 2) == b'\x00\x3c',
             'Compiled actual source R30 catch halfword differs')
    main_id, char_id = rom.word(st), rom.word(st + 0xC)
    OWN.need(main_id == current_alias['BOMBERMAN_MAIN'] and char_id == current_alias['BOMBERMAN_CHARACTER'],
             'Actual fighter Main/model fields do not resolve their generated aliases')
    OWN.need(rom.word(st + 0x14) == current_alias['BOMBERMAN_FILE_BOMB']
             and rom.word(st + 0x18) == current_alias['BOMBERMAN_FILE_SPRITES'], 'Actual auxiliary File6/7 roles differ')
    main = bytes(table[main_id].extract('data'))
    old_main = bytes(old_table[old_rom.word(old_st)].extract('data'))
    model = bytes(table[char_id].extract('data'))
    old_model = bytes(old_table[old_rom.word(old_st + 0xC)].extract('data'))
    attr = rom.word(st + 0x60)
    OWN.need(attr == old_rom.word(old_st + 0x60) and main == old_main, 'Actual processed/compiled Main must remain RAW exact')
    OWN.need(model == old_model == (baseline / 'package/character.bin').read_bytes()
             and model == (capture / 'package/character.bin').read_bytes(),
             'Actual compiled model must equal both matching processed packages')
    OWN.need(source_files['character.bin'] == old_files['character.bin']
             and source_files['main.bin'] == old_files['main.bin'], 'Independent raw-source Main/model authority differs')
    fgm, old_fgm = audio_aliases(capture / 'package/main.asm'), audio_aliases(baseline / 'package/main.asm')
    OWN.need(fgm == old_fgm and int.from_bytes(main[attr + 0xBA:attr + 0xBC], 'big') == fgm['HERO_HURT_0'],
             'Unchanged generated audio roles/actual Main hurt field differ')
    OWN.need(struct.unpack_from('>f', main, attr + 0x80)[0] == 72.0, 'Actual push range must remain72')
    closure, visiting = [], set()
    def visit(fid):
        OWN.need(0 <= fid < len(table) and fid not in visiting, 'Invalid/cyclic actual Main dependency graph')
        if fid in closure:
            return
        visiting.add(fid)
        OWN.need(len(table[fid].idx) % 2 == 0, 'Odd actual Main dependency list')
        for (child,) in struct.iter_unpack('>H', table[fid].idx):
            visit(child)
        visiting.remove(fid)
        closure.append(fid)
    visit(main_id)
    OWN.need({current_alias['BOMBERMAN_FILE_BOMB'], current_alias['BOMBERMAN_FILE_SPRITES']} <= set(closure),
             'Cold Main closure must retain both owned auxiliary resources')
    result = dict(fighter_id=hex(fighter), character_struct=hex(st), actual_File_aliases=current_alias,
        actual_generated_FGM_roles=fgm, native_File_count=len(table), protected_old_File_count=len(old_table),
        all_old_File_payloads_and_dependency_identity_exact=True, only_two_added_File_ids=sorted(added_ids),
        compiled_resources=resources, compiled_bindings=binding_rows,
        compiled_Main=dict(file_id=main_id, bytes=len(main), sha256=digest(main), attribute_offset=attr,
            push_range_width=72.0, damaged_fgm=fgm['HERO_HURT_0'], RAW_exact_baseline=True,
            source_bytes=len(source_files['main.bin']), source_sha256=digest(source_files['main.bin']),
            source_RAW_equals_processed=source_files['main.bin'] == main),
        compiled_model=dict(file_id=char_id, bytes=len(model), sha256=digest(model),
            processed_baseline_RAW_exact=True, source_bytes=len(source_files['character.bin']),
            source_sha256=digest(source_files['character.bin']),
            source_RAW_equals_processed=source_files['character.bin'] == model),
        raw_source_Main_model_and_processed_compiled_roles_are_distinct=True,
        native_motion_count=count, motion_rows=[dict(index=i,file_id=a,command=b,flags=c) for i,(a,b,c) in enumerate(rows)],
        A8_signed10_descriptor=-2, compiled_catch_radius_halfword=rom.block(grab_event + 0x18, 2).hex(),
        forward_closure_ids=[hex(i) for i in closure], aligned_closure_bytes=relocation_size(table, main_id),
        native_parser_heap_actor_or_GPU_executed=False)
    save(capture / 'compiled-readback.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('matched-export', 'predecessor-source', 'study', 'packets', 'baseline-capture', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole outer heavy lease required')
    matched, predecessor, study, packets, baseline = map(OWN.chain,
        (a.matched_export, a.predecessor_source, a.study, a.packets, a.baseline_capture))
    canonical = OWN.chain(ROOT / 'extra_characters/Bomberman')
    OWN.need(predecessor == canonical, 'This bounded trial preserves the actual canonical275 predecessor')
    out = OWN.chain(a.output, True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own private output required')
    for path in (matched, predecessor, study, packets, baseline):
        OWN.need(not (out == path or out.is_relative_to(path) or path.is_relative_to(out)), 'Private build output overlaps input')
    execution_path = OWN.chain(matched / 'export.json')
    execution_raw = execution_path.read_bytes()
    execution = json.loads(execution_raw)
    OWN.need(execution['schema'] == 'bomberman-private-two-subject-source55-matched277-export-v1'
             and execution['passed'] is True and execution['installed'] is False
             and execution['phase'] == 'complete-private277' and execution['full277_RAW_exact'] is True
             and execution['fresh_model_and_Main_RAW_exact'] is True
             and execution['old196_packets_regenerated_RAW_exact'] is True
             and execution['new2_packets_fresh_P5_RAW_exact'] is True,
             'Actual positive fresh matched277 producer receipt required')
    protection = execution['final_protection']
    OWN.need(not protection['errors'] and len(protection['checks']) == 6 and all(protection['checks'].values()),
             'Actual matched producer input closure is not preserved')
    source = OWN.chain(execution['stage'])
    OWN.need(source == OWN.chain(matched / 'Bomberman'), 'Actual matched277 stage path differs')
    checked = OWN.guard(source, predecessor, study, packets)
    files, parent = checked['files'], checked['predecessor_files']
    OWN.need(execution['proposed277_RAW'] == {n:digest(raw) for n,raw in files.items()}
             and execution['predecessor275_RAW'] == {n:digest(raw) for n,raw in parent.items()}, 'Actual producer source maps differ')
    OWN.need(set(execution['helpers']) == set(PRODUCER.HELPERS)
             and all(file_sha(ROOT / n) == h for n,h in execution['helpers'].items()), 'Actual producer helper context changed')
    OWN.need(files['grabs_data.asm'] == parent['grabs_data.asm'], 'Use authenticated original R30 events, never private R110')
    OWN.need(dict(OWN.PREDECESSOR.guard_v2(baseline / 'inputs').source_files) == parent,
             'Baseline capture must contain its actual original53 full275 source')
    baseline_raw = (baseline / 'build.json').read_bytes()
    baseline_build = json.loads(baseline_raw)
    OWN.need(baseline_build.get('passed') is True
             and file_sha(baseline / 'ssb64asm_extra.z64') == baseline_build['rom_sha256']
             and file_sha(baseline / 'symbols.log') == baseline_build['symbols_sha256'], 'Actual positive matching baseline ROM/symbol capture required')
    baseline_package = OWN.PREDECESSOR.snapshot(baseline / 'package', 2048)
    delays = {name:file_sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    OWN.need(len(set(delays.values())) == 1, 'Canonical InputDelay mismatch')
    helpers = {name:file_sha(ROOT / name) for name in HELPERS}
    shared_before = {name:(OWN.chain(ROOT / name).read_bytes() if (ROOT / name).exists() else None) for name in SHARED}
    original_rom_sha = file_sha(ROOT / 'smashremix/roms/original.z64')
    out.mkdir(parents=True)
    cap, space = out / 'capture', out / 'workspace'
    cap.mkdir(); space.mkdir()
    report = dict(schema=SCHEMA, passed=False, installed=False, phase='prepare-private-source277',
        matched_export_sha256=digest(execution_raw), baseline_build_sha256=digest(baseline_raw),
        canonical_predecessor275_RAW={n:digest(raw) for n,raw in parent.items()},
        source_inputs_RAW={n:digest(raw) for n,raw in files.items()}, helpers=helpers,
        native_actor_heap_capture_contact_GPU_or_gameplay_accepted=False, public_producer_or_install_accepted=False,
        source_scene55_sha256=OWN.SCENE_SHA, original_R30_events_sha256=digest(files['grabs_data.asm']), steps=[])
    package = space / 'extra_characters/Bomberman'
    shared_written = False
    try:
        copy_bytes(files, package)
        OWN.guard(package, predecessor, study, packets)
        copy_bytes(files, cap / 'inputs')
        write_new(cap / 'source-inputs.json', OWN.encode(report['source_inputs_RAW']))
        write_new(cap / 'matched-export.json', execution_raw)
        write_new(cap / 'baseline-build.json', baseline_raw)
        for name, raw in shared_before.items():
            if raw is not None:
                write_new(out / 'shared-backup' / Path(name).name, raw)
        save(out / 'shared-journal.json', dict(phase='backups-complete-before-append',
            files={n:dict(existed=b is not None,sha256=digest(b) if b is not None else None) for n,b in shared_before.items()}))
        for name in ('smashremix', 'extra_resources', 'extra_imports', 'extra_graphics', 'extra_music', 'extra_toggles', 'extra_stages'):
            subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(space / name),str(ROOT / name)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
        started = datetime.now(timezone.utc)
        for name, argv in (
            ('append', [sys.executable,'-B',str(ROOT / 'character_appender.py'),'--single_character','Bomberman']),
            ('assemble', ['cmd.exe','/d','/c',str(ROOT / 'patch_extra.bat')])):
            report['phase'] = name
            save(cap / 'build.json', report)
            shared_written = True  # Includes a child that fails during its first shared write.
            with (cap / (name + '.stdout.log')).open('xb') as stdout, (cap / (name + '.stderr.log')).open('xb') as stderr:
                result = subprocess.run(argv, cwd=space, stdout=stdout, stderr=stderr, check=True,
                    env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(step=name, exit_code=result.returncode))
        report['phase'] = 'capture-actual-compiled-outputs'
        for name, destination in (('ssb64asm_extra.z64','ssb64asm_extra.z64'), ('logfile.log','symbols.log'), ('output.log','output.log')):
            path = OWN.chain(space / name)
            OWN.need(datetime.fromtimestamp(path.stat().st_mtime,timezone.utc) >= started, 'Stale private build output')
            write_new(cap / destination, path.read_bytes())
        generated = OWN.PREDECESSOR.snapshot(space / 'src', 12000)
        copy_bytes(generated, cap / 'generated-src')
        write_new(cap / 'generated-main.asm', (space / 'main.asm').read_bytes())
        for name in GENERATED:
            write_new(cap / name, generated[name])
        processed = OWN.PREDECESSOR.snapshot(space / 'build/extra_characters/Bomberman', 2048)
        copy_bytes(processed, cap / 'package')
        save(cap / 'processed-inputs.json', {n:digest(raw) for n,raw in processed.items()})
        OWN.need(set(processed) == set(baseline_package) | OWN.NEW_FILES, 'Processed package path domain differs beyond the two new packets')
        for name in baseline_package:
            if name not in OWN.CHANGED:
                OWN.need(processed[name] == baseline_package[name], 'Protected processed payload differs: ' + name)
        OWN.need(processed['main.asm'] == OWN.bind_main(baseline_package['main.asm']), 'Processed A6/A7 aliases changed beyond the two new streams')
        for name in OWN.NEW_FILES:
            OWN.need(processed[name] == files[name], 'Processed new packet differs from actual P5')
        log = (cap / 'output.log').read_text(errors='replace')
        found = re.findall(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)', log, re.M)
        OWN.need(len(found) == 1 and re.search(r'Added Character:\s*BOMBERMAN\b',log), 'Fresh scoped fighter registration missing')
        readback = inspect_compiled(cap, baseline, files, parent)
        OWN.need(int(found[0],16) == int(readback['fighter_id'],16), 'Printed/actual native fighter ID differs')
        OWN.need(generated['InputDelay.asm'] == (ROOT / 'src/InputDelay.asm').read_bytes(), 'Generated InputDelay differs from canonical')
        report.update(passed=True, phase='complete-private-compiled277', **readback,
            rom=str(cap / 'ssb64asm_extra.z64'), rom_sha256=file_sha(cap / 'ssb64asm_extra.z64'),
            symbols=str(cap / 'symbols.log'), symbols_sha256=file_sha(cap / 'symbols.log'),
            source_inputs_sha256=file_sha(cap / 'source-inputs.json'), source_manifest_sha256=file_sha(cap / 'inputs/source-manifest.json'),
            generated_src_RAW={n:digest(raw) for n,raw in generated.items()},
            processed_package_RAW={n:digest(raw) for n,raw in processed.items()}, compiled_readback_sha256=file_sha(cap / 'compiled-readback.json'),
            old196_source_and_processed_packets_RAW_exact=True, original_R30_events_used=True,
            actual_lower_A6_A7_bindings=True, fresh_native_heap_or_actor_execution=False)
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        primary, errors, checks = sys.exc_info()[1], [], {}
        # The sole build lease owns these two generated shared paths. Preserve
        # their post-child bytes before restoring their exact prior state.
        for name, raw in shared_before.items():
            try:
                path = OWN.chain(ROOT / name, True)
                current = path.read_bytes() if path.exists() else None
                if shared_written and current is not None:
                    write_new(out / 'shared-after-build' / Path(name).name, current)
                if current != raw:
                    OWN.need(shared_written, 'Shared input changed before our child ran')
                    if raw is None:
                        path.unlink()
                    else:
                        temporary = path.with_name('.lower-grab-restore-' + uuid.uuid4().hex + '.tmp')
                        write_new(temporary, raw)
                        os.replace(temporary, path)
                checks['shared_restored:' + name] = (path.read_bytes() if path.exists() else None) == raw
            except Exception as error:
                errors.append('shared restore ' + name + ': ' + repr(error))
        for name, function in (
            ('canonical275_RAW_exact', lambda: dict(OWN.PREDECESSOR.guard_v2(canonical).source_files) == parent),
            ('actual_matched277_RAW_exact', lambda: OWN.PREDECESSOR.snapshot(source,277) == files),
            ('private_source277_RAW_exact', lambda: not package.exists() or OWN.PREDECESSOR.snapshot(package,277) == files),
            ('actual_export_receipt_RAW_exact', lambda: execution_path.read_bytes() == execution_raw),
            ('actual_proof_subjects_RAW_exact', lambda: all(file_sha(Path(p)) == h for p,h in checked['consumed'].items())),
            ('baseline_capture_ROM_symbols_exact', lambda: (baseline / 'build.json').read_bytes() == baseline_raw
                and file_sha(baseline / 'ssb64asm_extra.z64') == baseline_build['rom_sha256']
                and file_sha(baseline / 'symbols.log') == baseline_build['symbols_sha256']),
            ('declared_helpers_RAW_exact', lambda: {n:file_sha(ROOT / n) for n in HELPERS} == helpers),
            ('canonical_InputDelay_RAW_exact', lambda: {n:file_sha(ROOT / n) for n in delays} == delays),
            ('original_ROM_RAW_exact', lambda: file_sha(ROOT / 'smashremix/roms/original.z64') == original_rom_sha)):
            try:
                checks[name] = function()
            except Exception as error:
                errors.append(name + ': ' + repr(error))
        report['final_protection'] = dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):
            report['passed'] = False
        save(cap / 'build.json', report)
        save(out / 'shared-journal.json', dict(phase='restored' if all(checks.get('shared_restored:' + n,False) for n in SHARED) else 'recovery-required',
            actual_checks=checks,errors=errors,child_may_have_written=shared_written,
            hard_process_termination_requires_backup_journal_recovery=True))
        if primary is None and not report['passed']:
            raise ValueError('Private277 compile protection failed; retain journals')
    print(json.dumps(dict(passed=True, fighter_id=report['fighter_id'], rom_sha256=report['rom_sha256'],
                         native_or_GPU_accepted=False, installed=False)),flush=True)


if __name__ == '__main__':
    main()
