"""UNEXECUTED fresh95 menu File/parameter identity audit support.

The actual95 physical layer must pass before any historical88 metadata is
read. This inspects real captured File definitions and native menu parameters;
it does not run a player, invent body proof, or reuse prototype File IDs.
"""
import hashlib
from pathlib import Path
import re

from scripts.subzero.menu_contract import outer_guard, sha, read, compact_reference_guard
from scripts.subzero.menu_data import MENU, REFERENCE_SHA256


def verify_current_menu_files(capture, rom, labels, table):
    """Return actual fresh records for a separate native player fixture."""
    capture = Path(capture).resolve()
    build = read(capture / 'build.json')
    package = capture / 'source-inputs'
    view = outer_guard(package)
    current, author = view['current95_manifest'], view['records']['authoring']
    if sha(package / 'export-manifest.json') != build['source_manifest_sha256']:
        raise ValueError('Actual captured95 manifest differs')
    if Path(build['captured_rom']).resolve().parent != capture or Path(build['symbols']).resolve().parent != capture:
        raise ValueError('One actual immutable fresh capture required')
    if sha(build['captured_rom']) != build['rom_sha256'] or sha(build['symbols']) != build['symbols_sha256'] or sha(capture / 'File.asm') != build['file_definitions_sha256']:
        raise ValueError('Fresh own ROM/symbol/File hashes differ')
    struct = labels['Character.SUBZERO_character_struct']
    fighter = rom.fighter_id(struct)
    if fighter != int(build['fighter_id'], 16):
        raise ValueError('Read actual current native fighter ID; never reuse old ID')
    definitions = {name.upper(): int(value, 16) for name, value in re.findall(
        r'constant\s+(SUBZERO_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)',
        (capture / 'File.asm').read_text(encoding='utf-8'))}
    expected = {'SUBZERO_MAIN', 'SUBZERO_CHARACTER', 'SUBZERO_FILE_ICE_SHOT'} | {'SUBZERO_ANIM_' + slot for slot in current['animations']}
    if set(definitions) != expected or len(set(definitions.values())) != 62:
        raise ValueError('All59 actual animations plus own Main/model/ICE_SHOT File identities required')
    if (rom.word(struct), rom.word(struct + 0xC)) != (definitions['SUBZERO_MAIN'], definitions['SUBZERO_CHARACTER']):
        raise ValueError('Actual native Main/model File binding differs')
    old_slots = set(view['historical88_manifest']['animations'])
    if len(old_slots) != 54 or set(current['animations']) != old_slots | set(MENU):
        raise ValueError('54 original plus five menu resources required')
    resource_rows = []
    for slot in sorted(current['animations']):
        file_id = definitions['SUBZERO_ANIM_' + slot]
        entry = table[file_id]
        actual = bytes(entry.extract('data'))
        source = (package / 'animations' / (slot + '.bin')).read_bytes()
        if actual != source or entry.tbl != 0 or entry.res is not None:
            raise ValueError('Complete actual File bytes/16-bit pointer contract differs: ' + slot)
        if slot in MENU and hashlib.sha256(actual).hexdigest() != author['actions'][slot]['sha256']:
            raise ValueError('Actual saved new menu resource differs: ' + slot)
        resource_rows.append(dict(slot=slot, actual_file=file_id, sha256=hashlib.sha256(actual).hexdigest(),
            bytes=len(actual), previous54_native_bytes_exact=slot in old_slots,
            actual_fresh_File_resolved=True))
    reference = read_record_reference(view)
    menu = rom.word(struct + 0x68)
    count_pointer = rom.word(struct + 0x70)
    if rom.word(count_pointer) != 15:
        raise ValueError('Preserve actual15 menu rows')
    selected = re.findall(r'^\s*select_pose:\s*(\d+)\s*$', (package / 'config.yaml').read_text(encoding='utf-8'), re.M)
    if selected != ['4']:
        raise ValueError('Actual selected menu slot4 required')
    rows = [dict(slot=index, file=rom.word(menu + index * 12), event=rom.word(menu + index * 12 + 4),
        flags=rom.word(menu + index * 12 + 8)) for index in range(15)]
    quiet = labels['SubZeroMenuData.quiet']
    if rom.word(quiet) != 0:
        raise ValueError('Actual quiet native END required; no donor voice/model events')
    for slot, spec in MENU.items():
        for index in spec['slots']:
            row = rows[index]
            if (row['file'], row['event'], row['flags']) != (definitions['SUBZERO_ANIM_' + slot], quiet, 1):
                raise ValueError('Actual fresh own menu File/quiet pointer/flag1 differs: ' + slot)
    if rows[3] | {'slot': 4} != rows[4]:
        raise ValueError('Actual slot4 must remain complete File/event/flags alias of3')
    if rows[6:] != reference['actual_menu_rows'][6:]:
        raise ValueError('Unrelated nine menu rows changed, including distinct hidden9/A')
    return dict(pass_all=True, actual_fighter_id=fighter, actual_struct=struct,
        actual_resource_count=62, actual_animation_count=59, actual_menu_count=15,
        actual_selected_slot=4, actual_menu_rows=rows, actual_resource_rows=resource_rows,
        actual_six_owned_menu_rows=True, actual_aliased3_and4=True,
        quiet_native_END=quiet, unchanged_nine_menu_rows=True,
        old54_File_bytes_exact=True, source_sha256=current['source_blend_sha256'],
        historical_UI_source_is_not_current_physical=True,
        native_body_clock_or_screen_GPU_acceptance_claimed=False)


def read_record_reference(view):
    """The immutable earlier lifecycle proof is provenance, not a new File."""
    reference = view['records']['native_reference']
    compact_reference_guard(reference)
    return reference
