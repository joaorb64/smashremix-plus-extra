"""Static typed subject for the actual private123/93 Blitz tackle capture.

Raw source, processed HUD/model data and compiled File payloads remain separate
authorities. No actor, native allocator, status, animation or GPU executes here.
"""
from __future__ import annotations
import json
from pathlib import Path
import re
import struct

from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import grounded_tackle_source_v7 as T
from tests.blitz_mips import symbols
from tests.css_native_files import compiled_file_table
from tests.test_css_preview_runtime import CssRom

SCHEMA = 'blitz-private-Ground-only123-93-compiled-v7'
PROFILE_SHA = '2a931307b6096ca0a1414c680e5466a65c2fe9eaaa4c403204755b6f883c4750'  # Earned private source/media/repeat only; native qualification pending.
PARENT_ROM_SHA = '043b6562f562003d4d4e001028181feb6e53aab2578bef34a343a1f6f4e7ad62'
PARENT_SYMBOLS_SHA = 'bc2adf9c67e869cb5adce142d0413728172e08cea4b3fdae5f3194ba0b9636b9'
GENERATED = ('File.asm', 'Character.asm', 'CharacterSelect.asm', 'TagTeam.asm', 'FGM.asm', 'InputDelay.asm')
PROTECTION = {'shared_restored:smashremix/roms/original_extra.z64',
              'shared_restored:smashremix/roms/filename_overrides_extra.txt',
              'canonical122_unchanged', 'actual_private123_source_unchanged',
              'private_workspace_source_unchanged', 'actual_study_and_repeat_unchanged',
              'parent_inputs_and_ROM_symbols_unchanged', 'declared_helpers_unchanged',
              'both_InputDelay_unchanged', 'locked_original_ROM_unchanged'}


def require_profile_pin():
    """Deny compile/readback/native use until the actual Ground93 identity is earned."""
    if type(PROFILE_SHA) is not str or re.fullmatch(r'[0-9a-f]{64}', PROFILE_SHA) is None:
        raise ValueError('Ground93 profile acceptance pin is not earned; source/media/repeat must pass first')


def aliases(path):
    rows = re.findall(r'^\s*constant\s+(BLITZ_\w+)\(0x([0-9A-Fa-f]+)\)',
                      Path(path).read_text(encoding='utf-8'), re.M)
    result = {n: int(v, 16) for n, v in rows}
    O.need(rows and len(rows) == len(result), 'Unique actual generated Blitz aliases required')
    return result


def resource_path(name):
    short = name.removeprefix('BLITZ_')
    if short.startswith('ANIM_'):
        return 'animations/' + short.removeprefix('ANIM_') + '.bin'
    return {'MAIN': 'main.bin', 'CHARACTER': 'character.bin',
            'FILE_UNIFORMS': 'uniforms.bin', 'SHIELD_POSE': 'shield_pose.bin'}[short]


def table_record(i, entry):
    return dict(file_id=i, stored_bytes=len(entry.data), stored_sha256=O.sha(entry.data),
                dependencies_hex=entry.idx.hex(), internal_head=entry.tbl, external_head=entry.res)


def inspect(capture, parent):
    """Recompute the full static File/selected-status proof from captured bytes."""
    require_profile_pin()
    cap, old = O.chain(capture), O.chain(parent)
    subject = T.guard(cap / 'inputs', PROFILE_SHA)
    O.need(len(subject['required_inventory']) == 123, 'Whole private123 required source domain differs')
    O.need(O.sha((old / 'ssb64asm_extra.z64').read_bytes()) == PARENT_ROM_SHA
           and O.sha((old / 'symbols.log').read_bytes()) == PARENT_SYMBOLS_SHA,
           'Literal same-scope current92 parent ROM/symbols required')
    for n, h in subject['profile']['parent_payload_RAW'].items():
        if n == O.PROFILE:
            continue  # This inert metadata was added after the same92 scoped ROM.
        O.need(O.sha((old / 'inputs' / n).read_bytes()) == h,
               'Same-scope parent source payload differs: ' + n)
    for n in GENERATED:
        O.need((cap / n).read_bytes() == (cap / 'generated-src' / n).read_bytes(),
               'Selected generated copy differs: ' + n)
    rom, before = CssRom(cap / 'ssb64asm_extra.z64'), CssRom(old / 'ssb64asm_extra.z64')
    labels, old_labels = symbols(cap / 'symbols.log'), symbols(old / 'symbols.log')
    definitions, previous = aliases(cap / 'File.asm'), aliases(old / 'File.asm')
    O.need(definitions == previous, 'All existing Blitz File aliases/IDs must remain exact')
    table, old_table = compiled_file_table(rom), compiled_file_table(before)
    O.need(len(table) == len(old_table), 'Same-scope File table count changed')
    changed = {definitions['BLITZ_ANIM_' + slot] for slot in ('DSP_GROUND',)}
    differences = []
    records = []
    for i, (a, b) in enumerate(zip(old_table, table)):
        O.need((a.idx, a.tbl, a.res) == (b.idx, b.tbl, b.res),
               'Actual File dependency/relocation metadata changed: ' + str(i))
        if a.data != b.data:
            differences.append(i)
        records.append(table_record(i, b))
    O.need(set(differences) == changed, 'Exactly the declared Ground DSP File payload may differ; AIR remains original')
    resources = []
    for name, fid in definitions.items():
        n = resource_path(name)
        O.need(0 <= fid < len(table), 'Actual own File ID out of range')
        raw = bytes(table[fid].extract('data'))
        O.need(raw == (cap / 'processed-Blitz' / n).read_bytes(),
               'Compiled File differs from actual processed package: ' + n)
        if n.startswith('animations/') or n in ('uniforms.bin', 'shield_pose.bin'):
            O.need(raw == (cap / 'inputs' / n).read_bytes(), 'Compiled source resource differs: ' + n)
        if fid not in changed:
            O.need(raw == bytes(old_table[fid].extract('data')), 'Unrelated resource changed: ' + n)
        resources.append(dict(alias=name, file_id=fid, path=n, bytes=len(raw), sha256=O.sha(raw)))
    motions = [r for r in resources if r['path'].startswith('animations/')]
    O.need(len(motions) == 73, 'Actual73 owned motion aliases required')
    st, old_st = (m['Character.BLITZ_character_struct'] for m in (labels, old_labels))
    fighter, old_fighter = rom.fighter_id(st), before.fighter_id(old_st)
    O.need(fighter == old_fighter, 'Actual same-scope fighter ID changed')
    O.need(rom.word(st) == definitions['BLITZ_MAIN']
           and rom.word(st + 0xC) == definitions['BLITZ_CHARACTER'], 'Actual Main/model File binding differs')
    main = bytes(table[rom.word(st)].extract('data'))
    model = bytes(table[rom.word(st + 0xC)].extract('data'))
    O.need(main == (cap / 'processed-Blitz/main.bin').read_bytes()
           and model == (cap / 'processed-Blitz/character.bin').read_bytes(),
           'Processed Main/model authority differs from compiled resources')
    O.need(main == (old / 'processed-Blitz/main.bin').read_bytes()
           and model == (old / 'processed-Blitz/character.bin').read_bytes(),
           'Fresh matched Main/model differs from the preserved current92 pair')
    params, count = rom.word(st + 0x64), rom.word(st + 0x6C)
    O.need(params == labels['Character.BLITZ_param_array']
           and 0 < count <= 512 and count == before.word(old_st + 0x6C), 'Actual descriptor extent differs')
    bindings = []
    for action, slot in ((0xE6, 'DSP_GROUND'), (0xE7, 'DSP_AIR')):
        at = labels['Character.BLITZ_action_array'] + (action - 0xDC) * 20
        old_at = old_labels['Character.BLITZ_action_array'] + (action - 0xDC) * 20
        row = struct.unpack('>5I', rom.block(at, 20)); old_row = struct.unpack('>5I', before.block(old_at, 20))
        parameter = row[0] >> 22
        O.need(row[0] == old_row[0] and parameter < count, 'Native DSP status flags/parameter changed')
        O.need(row[1:] == (labels['BlitzDSP.main_'], 0, labels['BlitzDSP.physics_'], labels['BlitzDSP.collision_']),
               'Native DSP callback binding differs')
        descriptor = struct.unpack('>3I', rom.block(params + parameter * 12, 12))
        O.need(descriptor == (definitions['BLITZ_ANIM_' + slot], labels['BlitzMovesData.DSP_moveset'], 1),
               'Actual selected DSP File/moveset/flags1 differs')
        O.need(bytes(table[descriptor[0]].extract('data')) == (cap / 'inputs/animations' / (slot + '.bin')).read_bytes(),
               'Actual selected DSP payload differs')
        bindings.append(dict(action=action, slot=slot, parameter=parameter, status_words=list(row), descriptor=list(descriptor)))
    # Same-size status/descriptor tables leave these character-owned runtime
    # labels and their complete bounded code/data spans exact. Refuse a concrete
    # relocation counterexample rather than inventing generalized equivalence.
    runtime = {}
    spans = (('BlitzLocomotion.on_action_changed_', 'BlitzSpecial.initial_script_'),
             ('BlitzSpecial.initial_script_', 'BlitzDSP.event_table'),
             ('BlitzDSP.event_table', 'BlitzUSP.event_table'))
    for start_name, end_name in spans:
        start, end = labels[start_name], labels[end_name]
        O.need((start, end) == (old_labels[start_name], old_labels[end_name]) and 0 < end - start < 0x10000,
               'Declared unchanged native runtime extent moved: ' + start_name)
        raw = rom.block(start, end - start)
        O.need(raw == before.block(start, end - start), 'Character-owned native runtime bytes changed: ' + start_name)
        runtime[start_name] = dict(start=start, end=end, sha256=O.sha(raw))
    result = dict(schema='blitz-private123-93-Ground-only-actual-File-and-status-readback-v7', passed=True,
                  captured_source_schema=T.SCHEMA, private93_profile_sha256=PROFILE_SHA,
                  source_inventory=subject['inventory'], source_required_inventory=subject['required_inventory'],
                  ROM_sha256=O.sha(rom.data), symbols_sha256=O.sha((cap / 'symbols.log').read_bytes()),
                  fighter_id=fighter, native_File_count=len(table), actual_File_aliases=definitions,
                  only_changed_File_ids=sorted(changed), actual_resources=resources, selected_DSP_bindings=bindings,
                  raw_source_Main_sha256=subject['inventory']['main.bin'],
                  raw_source_model_sha256=subject['inventory']['character.bin'],
                  processed_Main_sha256=O.sha(main), processed_model_sha256=O.sha(model),
                  native_motion_count=count, native_runtime_spans=runtime,
                  native_CPU_or_GPU_or_gameplay_accepted=False)
    return result, records


def load(capture, expected_rom_sha256=None, expected_symbols_sha256=None):
    require_profile_pin()
    cap = O.chain(capture)
    raw = (cap / 'build.json').read_bytes(); build = json.loads(raw)
    O.need(build['schema'] == SCHEMA and build['passed'] is True and build['phase'] == 'complete'
           and build['steps'] == [dict(step='append', exit_code=0), dict(step='assemble', exit_code=0)]
           and build['final_protection']['all_exact'] is True
           and set(build['final_protection']['checks']) == PROTECTION
           and all(build['final_protection']['checks'].values()) and not build['final_protection']['errors'],
           'Actual positive private123/93 compile and complete restoration required')
    O.need(O.sha((cap / 'ssb64asm_extra.z64').read_bytes()) == build['rom_sha256']
           and O.sha((cap / 'symbols.log').read_bytes()) == build['symbols_sha256'], 'Captured ROM/symbols differ')
    if expected_rom_sha256:
        O.need(build['rom_sha256'] == expected_rom_sha256, 'Expected actual ROM pin differs')
    if expected_symbols_sha256:
        O.need(build['symbols_sha256'] == expected_symbols_sha256, 'Expected actual symbols pin differs')
    subject = T.guard(cap / 'inputs', PROFILE_SHA)
    O.need(subject['inventory'] == build['package_sha256'], 'Whole actual private123 ledger differs')
    checked, records = inspect(cap, build['parent_capture'])
    O.need((cap / 'compiled-readback.json').read_bytes() == O.canonical(checked) + b'\n',
           'Fresh static native readback differs from the captured proof')
    O.need(O.sha((cap / 'compiled-readback.json').read_bytes()) == build['compiled_readback_sha256'],
           'Compiled readback digest differs')
    O.need((cap / 'actual-File-table.json').read_bytes() == O.canonical(records) + b'\n'
           and O.sha((cap / 'actual-File-table.json').read_bytes()) == build['actual_File_table_sha256'],
           'Complete captured actual File ledger differs')
    for root_name, key in (('generated-src', 'generated_src_RAW'), ('processed-Blitz', 'processed_package_RAW')):
        actual = {}
        for path in sorted((cap / root_name).rglob('*')):
            O.chain(path)
            if path.is_file():
                actual[path.relative_to(cap / root_name).as_posix()] = O.sha(path.read_bytes())
        O.need(actual == build[key], 'Complete captured ' + root_name + ' ledger differs')
    return dict(capture=cap, build=build, build_sha256=O.sha(raw), source=subject,
                report=checked, actual_File_table=records)
