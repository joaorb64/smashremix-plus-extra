"""Actual private281 ROM readback; no native parser or visual credit.

The private shared-action map is decoded from ROM. Existing shared150/171/177
records and every preceding native File must remain byte-identical. The existing
appender allocates character animations before its final labelled Freeze import;
only that last import may move one ID, with exact contents/dependencies. Relocated
owned code pointers are checked against the matching old/new assembler labels.
"""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import struct
from types import MappingProxyType

from scripts.bomberman import captured_tuck_matched_contract_v2 as OWN
from scripts.bomberman import capture_alignment_compiled_subject_v1 as BASE
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL
from tests.blitz_mips import CompiledRom, symbols
from tests.css_native_files import compiled_file_table

BUILD_SCHEMA = 'bomberman-private-owned56-cubic-capture281-compiled-v1'
SCHEMA = 'bomberman-private-owned56-cubic-capture281-ROM-readback-v1'


@dataclass(frozen=True)
class CapturedTuckSubject:
    capture: Path
    rom_path: Path
    symbols_path: Path
    rom: object
    labels: object
    table: object
    source_files: object
    bindings: object
    heap_expectation: object
    graph_expectation: object
    report: object


def relocated_word(old, new, old_labels, new_labels):
    names = [name for name, value in old_labels.items() if value == old]
    if names:
        return any(new_labels.get(name) == new for name in names)
    # A stale unchanged pointer into relocated EXTRA code cannot earn parity
    # merely because its numerical address stayed the same.
    return old == new and old < 0x80400000


def inspect_compiled(capture, parent, source):
    cap = OWN.chain(capture)
    rom = CompiledRom(cap/'ssb64asm_extra.z64')
    labels = symbols(cap/'symbols.log')
    table = compiled_file_table(rom)
    need = OWN.need
    need(len(table) == len(parent.table)+1, 'Exactly one native animation File must be added')
    def freeze_alias(path):
        values = re.findall(r'^\s*constant\s+EXTRA_IMPORT_FREEZE_TEXTURES\(0x([0-9A-Fa-f]+)\)',
                            path.read_text(), re.M)
        need(len(values) == 1, 'Exactly one actual labelled Freeze import required')
        return int(values[0], 16)
    old_freeze, new_freeze = freeze_alias(parent.capture/'File.asm'), freeze_alias(cap/'File.asm')
    need(old_freeze == len(parent.table)-1 and new_freeze == old_freeze+1 == len(table)-1,
         'Only the existing final labelled Freeze import may move one ID')
    records = []
    for i, old in enumerate(parent.table):
        current_id = new_freeze if i == old_freeze else i
        current = table[current_id]
        need((old.data, old.idx, old.tbl, old.res) == (current.data, current.idx, current.tbl, current.res),
             'Existing actual native File identity differs: '+str(i))
    records = [UTIL.table_record(i, entry) for i, entry in enumerate(table)]
    definitions = UTIL.aliases(cap/'File.asm')
    previous_aliases = UTIL.aliases(parent.capture/'File.asm')
    alias = 'BOMBERMAN_ANIM_'+OWN.ROLES.FILE_STEM
    need(set(definitions) == set(previous_aliases)|{alias}
         and all(definitions[n] == v for n, v in previous_aliases.items()),
         'Original native aliases must remain exact, with one new capture alias')
    file_id = definitions[alias]
    need(file_id == old_freeze, 'New capture File must follow all existing character Files, before the final Freeze import')
    raw = bytes(table[file_id].extract('data'))
    need(raw == source[OWN.PACKET] and len(raw) == 4920 and OWN.sha(raw) == OWN.PACKET_SHA,
         'Actual appended CUBIC File differs from fresh owned56 packet')
    processed = OWN.SAFE.snapshot(cap/'package', 2048)
    old_processed = OWN.SAFE.snapshot(parent.capture/'package', 2048)
    need(set(processed) == set(old_processed)|OWN.NEW_FILES, 'Actual processed281 domain differs')
    for name, old in old_processed.items():
        if name not in OWN.CHANGED:
            need(processed[name] == old, 'Protected processed resource differs: '+name)
    need(processed['main.asm'] == OWN.bind_main(old_processed['main.asm']),
         'Processed callback/map differs from the exact existing-API addition')
    for name in ('animation_sources.json', 'source-manifest.json', *OWN.NEW_FILES):
        need(processed[name] == source[name], 'Processed owned56 metadata/packet differs: '+name)
    st = labels['Character.BOMBERMAN_character_struct']
    fighter = rom.fighter_id(st)
    old_st = parent.report['character_struct']
    need(fighter == parent.report['fighter_id'], 'Scoped native fighter identity changed')
    motion, count = rom.word(st+0x64), rom.word(st+0x6C)
    old_motion, old_count = parent.rom.word(old_st+0x64), parent.rom.word(old_st+0x6C)
    need(count == old_count+1 and count <= 512, 'Exactly one native parameter reservation required')
    relocated = []
    for i in range(old_count):
        before = struct.unpack('>3I', parent.rom.block(old_motion+i*12, 12))
        after = struct.unpack('>3I', rom.block(motion+i*12, 12))
        need(before[0] == after[0] and before[2] == after[2]
             and relocated_word(before[1], after[1], parent.labels, labels),
             'Original motion File/flags/command semantics differ: '+str(i))
        if before != after:
            relocated.append(dict(index=i, before=list(before), after=list(after), field='owned labelled command pointer'))
    need(rom.block(motion+150*12, 12) == parent.rom.block(old_motion+150*12, 12)
         == bytes.fromhex('00001598000001b880000001'), 'Old shared150/File5528 changed')
    need(rom.block(0x80128DD8, 220*20) == parent.rom.block(0x80128DD8, 220*20),
         'Native shared status records changed, including original171/177')
    character_text = (cap/'Character.asm').read_text()
    scope = character_text.split('scope action_array_size {', 1)[1].split('}', 1)[0]
    mario = re.findall(r'constant\s+MARIO\(0x([0-9A-Fa-f]+)\)', scope)
    need(len(mario) == 1 and int(mario[0], 16) % 20 == 0, 'Actual original Mario action extent unavailable')
    parent_added = parent.source_files['main.asm'].count(b'Character.add_new_action(BOMBERMAN,')
    need(parent_added == 1, 'Expected genuine parent Kick-only reservation')
    prior_private_count = int(mario[0], 16)//20 + parent_added
    private_action = 0xDC + prior_private_count
    old_actions, actions = parent.labels['Character.BOMBERMAN_action_array'], labels['Character.BOMBERMAN_action_array']
    for i in range(prior_private_count):
        before = struct.unpack('>5I', parent.rom.block(old_actions+i*20, 20))
        after = struct.unpack('>5I', rom.block(actions+i*20, 20))
        need(before[0] == after[0] and all(relocated_word(a, b, parent.labels, labels)
             for a, b in zip(before[1:], after[1:])), 'Existing private action semantics changed: '+str(0xDC+i))
    map_pointer = rom.word(labels['Character.action_replace_map.table']+fighter*4)
    need(map_pointer == labels['Bomberman.capture_tuck_action_replace_map_'], 'Own actual replacement table not selected')
    map_raw = rom.block(map_pointer, 8)
    need(map_raw == struct.pack('>HHI', 171, private_action, 0xFFFFFFFF),
         'Actual replacement map must contain only171 and its derived new private action')
    status = struct.unpack('>5I', rom.block(actions+(private_action-0xDC)*20, 20))
    index = status[0] >> 22
    need(index == old_count and status == (index << 22, 0, 0, 0x8014A6B4, 0x8014A72C),
         'Actual private action callbacks/derived parameter differ')
    descriptor = struct.unpack('>3I', rom.block(motion+index*12, 12))
    need(descriptor == (file_id, 0x1B8, OWN.ROLES.FLAGS), 'Actual selected captured descriptor differs')
    # All native common171/177 records still name their original shared150;
    # only the character-specific lookup redirects171.
    need(all(rom.word(0x80128DD8+a*20) >> 22 == 150 for a in (171, 177)),
         'Original171/177 common descriptor alias changed')
    main_id, model_id = rom.word(st), rom.word(st+0xC)
    need(main_id == parent.report['Main_file_id'] and model_id == parent.report['model_file_id'],
         'Existing Main/model native identities changed')
    main, model = bytes(table[main_id].extract('data')), bytes(table[model_id].extract('data'))
    need(main == processed['main.bin'] and model == processed['character.bin'], 'Actual compiled Main/model differs from processed pair')
    attr = rom.word(st+0x60)
    need(attr == parent.report['Main_attribute_offset'] and attr+0x84 <= len(main), 'Actual Main attribute layout changed')
    push = struct.unpack_from('>f', main, attr+0x80)[0]
    need(push == 72., 'Actual compiled push width72 changed')
    need(UTIL.audio_aliases(cap/'package/main.asm') == parent.report['actual_generated_FGM_roles'],
         'Existing Hero explosion/hurt audio identities changed')
    # The wrapper code is relocated by new array storage. Compare its complete
    # instruction stream allowing only actual J/JAL label relocations.
    hooks = dict(parent.report['capture_alignment_hooks'])
    for name, label in (('on_action_changed', 'Bomberman.action_changed_'),
                        ('alignment_wrapper', 'Bomberman.BombermanCaptureAlignmentV1.action_changed_'),
                        ('main_callback', 'Bomberman.action_changed_'),
                        ('ensure', 'Bomberman.BombermanSprites.ensure_'),
                        ('live_fighter', 'Bomberman.BombermanSprites.live_fighter_')):
        hooks[name] = labels[label]
    need(rom.word(labels['Character.on_action_changed.table']+fighter*4) == hooks['main_callback'],
         'Existing wrapper callback not selected')
    old_start, old_end = parent.report['capture_alignment_hooks']['alignment_wrapper'], parent.report['capture_alignment_hooks']['main_callback']+8
    start, end = hooks['alignment_wrapper'], hooks['main_callback']+8
    need(end-start == old_end-old_start, 'Existing alignment wrapper instruction extent changed')
    for offset in range(0, end-start, 4):
        a, b = parent.rom.word(old_start+offset), rom.word(start+offset)
        if a != b:
            need(a>>26 == b>>26 and a>>26 in (2, 3), 'Non-call/jump alignment instruction changed')
            old_target = ((old_start+offset+4)&0xF0000000)|((a&0x3FFFFFF)<<2)
            new_target = ((start+offset+4)&0xF0000000)|((b&0x3FFFFFF)<<2)
            need(relocated_word(old_target, new_target, parent.labels, labels), 'Alignment jump/call target changed')
    rom_sha, symbols_sha = OWN.sha(rom.data), OWN.sha((cap/'symbols.log').read_bytes())
    heap, graph = OWN.PARENT.OWN.PARENT.derive_resources(rom, labels, table, st,
        rom_sha256=rom_sha, symbols_sha256=symbols_sha)
    capture_binding = dict(action=171, private_lookup_action=private_action, actual_descriptor=index,
        file_id=file_id, flags=OWN.ROLES.FLAGS, event_pointer=0x1B8, packet_sha256=OWN.PACKET_SHA,
        slot=OWN.ROLES.SLOT, native_pointer_entries=25, duration=3, loop=False)
    report = dict(schema=SCHEMA, passed=True, rom_sha256=rom_sha, symbols_sha256=symbols_sha,
        fighter_id=fighter, character_struct=st, Main_file_id=main_id, model_file_id=model_id,
        Main_sha256=OWN.sha(main), model_sha256=OWN.sha(model), Main_attribute_offset=attr,
        push_range_width=push, native_File_count=len(table),
        old_native_File_count=len(parent.table), all_old_Bomberman_File_IDs_exact=True,
        all_old_native_File_payload_dependency_records_exact=True,
        only_native_File_ID_relocation=dict(alias='EXTRA_IMPORT_FREEZE_TEXTURES', old=old_freeze,
            new=new_freeze, data_and_dependency_and_metadata_exact=True,
            reason='existing appender allocates character animations before final import'),
        native_motion_count=count, old_motion_count=old_count, labelled_command_relocations=relocated,
        source56_scene_sha256=OWN.SCENE_SHA, source281_RAW={n:OWN.sha(b) for n,b in source.items()},
        capture_binding=capture_binding, old150_File5528_171_177_RAW_exact=True,
        private_replacement_map_RAW=map_raw.hex(), capture_alignment_hooks=hooks,
        compiled_resources=[*parent.report['compiled_resources'],dict(alias=alias, file_id=file_id,
            path=OWN.PACKET, sha256=OWN.PACKET_SHA)], actual_File_aliases=definitions,
        actual_generated_FGM_roles=UTIL.audio_aliases(cap/'package/main.asm'),
        mathematical_heap_expectation=heap, current_Main_graph=graph,
        native_parser_actor_AObj_8Mi_GPU_or_public_accepted=False)
    bindings = dict(parent.bindings); bindings[171] = MappingProxyType(capture_binding)
    return CapturedTuckSubject(cap, cap/'ssb64asm_extra.z64', cap/'symbols.log', rom,
        MappingProxyType(labels), table, MappingProxyType(dict(source)), MappingProxyType(bindings),
        MappingProxyType(heap), MappingProxyType(graph), MappingProxyType(report)), records


def read_subject(capture, *, predecessor_source, study, packets, merged_study, cubic_study,
                 expected_rom_sha256, expected_symbols_sha256):
    from scripts.bomberman import compile_captured_tuck_trial_v1 as COMPILER
    cap = OWN.chain(capture); build_raw = (cap/'build.json').read_bytes(); build = json.loads(build_raw)
    OWN.need(build['schema'] == BUILD_SCHEMA and build['passed'] is True
        and build['phase'] == 'complete-private-captured281', 'Actual positive private281 compilation required')
    checks = build['final_protection']
    OWN.need(not checks['errors'] and set(checks['checks']) == COMPILER.PROTECTION
        and all(v is True for v in checks['checks'].values()), 'Actual281 protections failed')
    checked = OWN.guard(cap/'inputs', build['parent_capture'], predecessor_source, study, packets, merged_study, cubic_study)
    files = dict(checked['files'])
    OWN.need({n:OWN.sha(b) for n,b in files.items()} == build['source_inputs_RAW'], 'Actual281 source changed')
    OWN.need(set(build['helpers']) == set(COMPILER.HELPERS)
        and all(OWN.sha((OWN.ROOT/n).read_bytes()) == h for n,h in build['helpers'].items()), 'Compiler helper context changed')
    for directory, key, limit in (('package', 'processed_package_RAW', 2048), ('generated-src', 'generated_src_RAW', 12000)):
        actual = OWN.SAFE.snapshot(cap/directory, limit)
        OWN.need({n:OWN.sha(b) for n,b in actual.items()} == build[key], 'Captured '+directory+' changed')
    OWN.need(all((cap/name).read_bytes() == (cap/'generated-src'/name).read_bytes()
                 for name in UTIL.GENERATED), 'Selected generated source copies differ')
    OWN.need(OWN.sha((cap/'matched-export.json').read_bytes()) == build['matched_export_sha256']
        and (cap/'parent-build.json').read_bytes() == (checked['parent'].capture/'build.json').read_bytes(),
        'Captured actual matched-export/parent provenance changed')
    OWN.need(OWN.sha((cap/'source-inputs.json').read_bytes()) == build['source_inputs_sha256']
        and json.loads((cap/'source-inputs.json').read_bytes()) == build['source_inputs_RAW']
        and OWN.sha(files['source-manifest.json']) == build['source_manifest_sha256'], 'Source ledger changed')
    subject, records = inspect_compiled(cap, checked['parent'], files)
    OWN.need(subject.report['rom_sha256'] == build['rom_sha256'] == expected_rom_sha256
        and subject.report['symbols_sha256'] == build['symbols_sha256'] == expected_symbols_sha256, 'Exact281 ROM/symbol pair required')
    receipt = (cap/'compiled-readback.json').read_bytes()
    OWN.need(OWN.sha(receipt) == build['compiled_readback_sha256'] and json.loads(receipt) == dict(subject.report), 'Typed281 readback changed')
    OWN.need(json.loads((cap/'all-File-correspondence.json').read_bytes())['actual_new_table'] == records,
        'Actual all-File ledger changed')
    return replace(subject, report=MappingProxyType(dict(subject.report, build_sha256=OWN.sha(build_raw))))
