"""V2 read-only matched277 subject; actual File definitions and size derivation.

No CPU, actor, File publisher or allocator runs here. Actual ROM/symbol pins
are supplied by the coordinator after the private build has completed.
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
from types import MappingProxyType

from scripts.bomberman import lower_grab_matched_contract_v1 as SOURCE
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as BUILD
from tests.blitz_mips import CompiledRom, symbols
from tests.css_native_files import compiled_file_table

SCHEMA = 'bomberman-lower55-matched277-readonly-compiled-subject-v2'
ACTUAL_PRODUCER_SHA256 = '9dd875c61ba775f702da79cf4af3cd6d65aa7fa670a36ef7071ee9c2b84005cb'
SOURCE_PROTECTION = {
    'actual_predecessor275_RAW_exact', 'actual_proof_subjects_RAW_exact', 'proposed277_RAW_exact',
    'declared_helpers_RAW_exact', 'existing_support_RAW_exact', 'original_ROM_RAW_exact',
}
BUILD_PROTECTION = {
    *('shared_restored:' + name for name in BUILD.SHARED),
    'canonical275_RAW_exact', 'actual_matched277_RAW_exact', 'private_source277_RAW_exact',
    'actual_export_receipt_RAW_exact', 'actual_proof_subjects_RAW_exact',
    'baseline_capture_ROM_symbols_exact', 'declared_helpers_RAW_exact',
    'canonical_InputDelay_RAW_exact', 'original_ROM_RAW_exact',
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def protection(value, expected, role):
    require(not value['errors'] and set(value['checks']) == expected
            and all(v is True for v in value['checks'].values()), role + ' final protection differs')


def catch_script(raw, abort_pointer):
    """Exact selected source event, from the existing Moveset.asm bit layout."""
    expected = (struct.pack('>5I', 0x18000000, 0xAC000000, 0x30000000, abort_pointer, 0x04000008)
        + struct.pack('>10H', 0x0C02, 0, 60, 3, 2, 1, 0x4646, 0x4003, 0x20, 0)
        + struct.pack('>3I', 0x04000003, 0x18000000, 0))
    require(raw == expected, 'Actual catch bytecode must preserve joint16/R30/local3,2,1/WAIT8+3 and all event fields')
    return dict(game_joint=16, compiled_radius_halfword=60, radius_model_units=30,
        local_signed_halfwords=list(struct.unpack_from('>3h', raw, 0x1A)),
        search_window=dict(start=8, end_exclusive=11), raw_hex=raw.hex(),
        source_event_execution_or_native_world_contact_accepted=False)


def file_symbols(labels, definitions):
    """Bass normally omits constants. File.asm and actual ROM are authority."""
    present, absent = {}, []
    for name, value in definitions.items():
        key = 'File.' + name
        if key in labels:
            require(labels[key] == value, 'Optional exported File symbol differs: ' + key)
            present[key] = value
        else:
            absent.append(key)
    return dict(exported=present, absent=absent,
                generated_File_asm_and_complete_ROM_table_are_authority=True)


def derive_resources(rom, labels, table, st, *, rom_sha256, symbols_sha256):
    """Current-ROM mathematical expectation; never claim a native heap run."""
    def menu_block(address, length):
        if 0x80390000 <= address < 0x80400000:
            offset = address - 0x80288A20  # Same explicit menu-overlay ABI as verify_native_heap.
            require(0 <= offset <= len(rom.data) - length, 'Actual menu overlay range outside ROM')
            return rom.data[offset:offset + length]
        raw = rom.block(address, length)
        require(len(raw) == length, 'Actual compiled descriptor read truncated')
        return raw

    motion, motion_count = rom.word(st + 0x64), rom.word(st + 0x6C)
    menu, menu_end = rom.word(st + 0x68), rom.word(st + 0x70)
    require(menu_end >= menu and (menu_end - menu) % 12 == 0, 'Actual menu descriptor span differs')
    menu_count = struct.unpack('>I', menu_block(menu_end, 4))[0]
    require(menu_count == (menu_end - menu) // 12 == 15, 'Actual15 allocated menu rows/count word required')
    require(0 < motion_count <= 512, 'Actual motion descriptor extent unbounded')
    sizes, routes, maxima = {}, [], {}
    for kind, array, count in (('motion', motion, motion_count), ('menu', menu, menu_count)):
        maximum = 0
        for index in range(count):
            raw = menu_block(array + index * 12, 12) if kind == 'menu' else rom.block(array + index * 12, 12)
            fid, command, flags = struct.unpack('>3I', raw)
            eligible = bool(fid and not flags & 2)
            allocated = 0
            if eligible:
                require(0 <= fid < len(table), 'Actual eligible descriptor selects absent File')
                if fid not in sizes:
                    sizes[fid] = BUILD.relocation_size(table, fid)
                allocated = sizes[fid]
                maximum = max(maximum, allocated)
            routes.append(dict(kind=kind,index=index,file_id=fid,command=command,flags=flags,
                included_in_native_scan=eligible,allocated_bytes=allocated))
        maxima[kind] = maximum
    main = rom.word(st)
    require(0 <= main < len(table), 'Actual Main File is absent')
    closure, visiting, nodes = [], set(), []
    def visit(fid):
        require(0 <= fid < len(table) and fid not in visiting, 'Invalid/cyclic current Main graph')
        if fid in closure:
            return
        visiting.add(fid)
        require(len(table[fid].idx) % 2 == 0, 'Odd current Main dependency list')
        dependencies = [row[0] for row in struct.iter_unpack('>H', table[fid].idx)]
        for child in dependencies:
            visit(child)
        visiting.remove(fid)
        closure.append(fid)
        raw = table[fid].data
        length = struct.unpack_from('>I',raw,4)[0] if raw[:4] == b'vpk0' else len(raw)
        nodes.append(dict(file_id=fid,dependencies=dependencies,decoded_bytes=length,aligned_own_bytes=(length+15)&~15))
    visit(main)
    main_size = BUILD.relocation_size(table, main)
    require(sum(row['aligned_own_bytes'] for row in nodes) == main_size, 'Current Main closure aligned sum differs')
    heap = dict(schema='bomberman-current-compiled-descriptor-size-expectation-v2',
        mathematical_derivation_validated=True,native_scan_executed=False,
        rom_sha256=rom_sha256,symbols_sha256=symbols_sha256,
        main_with_dependencies=main_size,complete_motion_heap_bytes=maxima['motion'],
        menu_and_motion_heap_bytes=max(maxima['motion'],maxima['menu']),
        native_menu_count=menu_count,native_motion_count=motion_count,animation_routes=routes,
        required_native_row_comparison_entry='0x800D6FE0',native_allocation_or_publication_accepted=False)
    graph = dict(schema='bomberman-current-compiled-Main-graph-expectation-v2',
        passed=True,acceptance_scope='static current Main graph identity and aligned bytes only',
        mathematical_derivation_validated=True,native_publication_executed=False,native_qualification_accepted=False,
        rom_sha256=rom_sha256,symbols_sha256=symbols_sha256,main_file_id=main,
        forward_closure_ids=[hex(fid) for fid in closure],aligned_closure_bytes=main_size,
        new_aligned_closure_bytes=main_size,nodes=nodes)
    return heap, graph


@dataclass(frozen=True)
class LowerGrabSubject:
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


def read_subject(capture, *, predecessor_source, study, packets,
                 expected_rom_sha256, expected_symbols_sha256):
    """Return actual dynamic identities after strict source/build readback.

    The actual original53/275 predecessor remains an explicit distinct input.
    Do not call the old275 guard on capture/inputs: that subject is source55/277.
    """
    capture = SOURCE.chain(capture)
    build_raw = SOURCE.chain(capture / 'build.json').read_bytes()
    build = json.loads(build_raw)
    require(build['schema'] == BUILD.SCHEMA and build['passed'] is True
            and build['phase'] == 'complete-private-compiled277' and build['installed'] is False,
            'Actual positive matched277 compiled trial required')
    protection(build['final_protection'], BUILD_PROTECTION, 'Compiled trial')
    producer_raw = SOURCE.chain(capture / 'matched-export.json').read_bytes()
    require(sha(producer_raw) == build['matched_export_sha256'] == ACTUAL_PRODUCER_SHA256,
            'Exact actual positive source55/full277 producer receipt required')
    producer = json.loads(producer_raw)
    require(producer['schema'] == 'bomberman-private-two-subject-source55-matched277-export-v1'
            and producer['passed'] is True and producer['installed'] is False
            and producer['full277_RAW_exact'] is True and producer['fresh_model_and_Main_RAW_exact'] is True
            and producer['old196_packets_regenerated_RAW_exact'] is True
            and producer['new2_packets_fresh_P5_RAW_exact'] is True,
            'Actual producer did not qualify this private matched277 scope')
    protection(producer['final_protection'], SOURCE_PROTECTION, 'Producer')
    checked = SOURCE.guard(capture / 'inputs', predecessor_source, study, packets)
    source, parent = checked['files'], checked['predecessor_files']
    source_map = {name:sha(raw) for name,raw in source.items()}
    require(source_map == build['source_inputs_RAW'] == producer['proposed277_RAW'], 'Actual whole277 source identities differ')
    require({n:sha(b) for n,b in parent.items()} == build['canonical_predecessor275_RAW'] == producer['predecessor275_RAW'],
            'Actual distinct original275 predecessor identities differ')
    input_ledger = SOURCE.chain(capture / 'source-inputs.json').read_bytes()
    require(sha(input_ledger) == build['source_inputs_sha256'] and json.loads(input_ledger) == source_map,
            'Complete captured277 source ledger differs')
    require(source['grabs_data.asm'] == parent['grabs_data.asm'], 'Authenticated original R30 events required; private R110 is not this subject')
    require(all(SOURCE.sha(SOURCE.chain(SOURCE.ROOT / name).read_bytes()) == digest
                for name,digest in build['helpers'].items()), 'Compiled helper context changed')
    require(set(build['helpers']) == set(BUILD.HELPERS), 'Compiled helper inventory differs')
    processed = SOURCE.PREDECESSOR.snapshot(SOURCE.chain(capture / 'package'), 2048)
    require({n:sha(b) for n,b in processed.items()} == build['processed_package_RAW'], 'Actual processed package changed')
    require(all(processed[n] == raw for n,raw in source.items() if n.startswith('animations/')),
            'Every actual198 animation packet must retain its source bytes')

    rom_path, symbols_path = (SOURCE.chain(capture / name) for name in ('ssb64asm_extra.z64', 'symbols.log'))
    rom = CompiledRom(rom_path)
    rom_sha, symbol_sha = sha(rom.data), sha(symbols_path.read_bytes())
    require(rom_sha == build['rom_sha256'] == expected_rom_sha256
            and symbol_sha == build['symbols_sha256'] == expected_symbols_sha256,
            'Exact current compiled ROM/symbol pair required')
    labels, table = symbols(symbols_path), compiled_file_table(rom)
    definitions = BUILD.aliases(SOURCE.chain(capture / 'File.asm'))
    require(definitions == build['actual_File_aliases'], 'Actual generated File definitions differ')
    for name in BUILD.GENERATED:
        require(sha(SOURCE.chain(capture / name).read_bytes()) == build['generated_src_RAW'][name],
                'Actual captured generated source changed: ' + name)
    readback_raw = SOURCE.chain(capture / 'compiled-readback.json').read_bytes()
    require(sha(readback_raw) == build['compiled_readback_sha256'], 'Actual compiled readback receipt differs')
    readback = json.loads(readback_raw)
    require(readback['actual_File_aliases'] == definitions and readback['native_File_count'] == len(table),
            'Compiled readback belongs to another File domain')
    file_comparison = json.loads(SOURCE.chain(capture / 'all-File-correspondence.json').read_bytes())
    require(not file_comparison['differences'] and file_comparison['new_count'] == len(table)
            and file_comparison['actual_new_table'] == [BUILD.table_record(i,e) for i,e in enumerate(table)],
            'Actual ROM File records differ from complete compiled comparison')
    optional_file_symbols = file_symbols(labels, definitions)
    resource_rows = readback['compiled_resources']
    require(len(resource_rows) == len(definitions)
            and {row['alias'] for row in resource_rows} == set(definitions), 'Complete actual own-resource readback required')
    for row in resource_rows:
        fid, path = row['file_id'], row['path']
        raw = bytes(table[fid].extract('data'))
        require(fid == definitions[row['alias']] and sha(raw) == row['sha256']
                and len(raw) == row['bytes'] and raw == processed[path], 'Actual compiled resource identity differs')
        if path.startswith('animations/') or path in ('bomb.bin','sprites.bin','shield_pose.bin'):
            require(raw == source[path], 'Actual ROM model/stream/auxiliary differs from source277: ' + path)

    st = labels['Character.BOMBERMAN_character_struct']
    fighter = rom.fighter_id(st)
    require(fighter == int(build['fighter_id'],16), 'Actual dynamic fighter identity differs')
    motion, count = rom.word(st + 0x64), rom.word(st + 0x6C)
    require(0 < count <= 512 and count == build['native_motion_count'], 'Actual descriptor extent differs')
    bindings = {}
    for action, slot in zip((0xA6,0xA7), SOURCE.NEW):
        status = struct.unpack('>5I', rom.block(0x80128DD8 + action * 20, 20))
        index = status[0] >> 22
        require(index < count, 'Actual selected action has no valid descriptor')
        fid, event, flags = struct.unpack('>3I', rom.block(motion + index * 12, 12))
        symbol = 'Bomberman.BombermanGrabsData.' + ('grab_native_v1' if action == 0xA6 else 'grab_pull_native_v1')
        require(fid == definitions['BOMBERMAN_ANIM_' + slot] and event == labels[symbol]
                and flags == 0x10000001, 'Actual selected A6/A7 stream/event/25-joint flags differ')
        path = 'animations/' + slot + '.bin'
        raw = bytes(table[fid].extract('data'))
        ticks, expected_packet_sha = SOURCE.NEW[slot]
        require(raw == source[path] and sha(raw) == expected_packet_sha, 'Actual selected new stream differs from P5')
        bindings[action] = dict(action=action, actual_descriptor=index, file_id=fid, flags=flags,
            event_pointer=event, event_symbol=symbol, slot=slot, packet_sha256=sha(raw),
            P5_decoded_frames=ticks + 1, P5_actual_pointer_entries=25, loop=False)
    require(rom.word(0x80128DD8 + 0xA8 * 20) >> 22 == 0x3FE, 'Actual A8 must remain native descriptorless -2')
    abort = labels['Bomberman.BombermanGrabsData.abort_descriptor']
    require(struct.unpack('>14i',rom.block(abort,56)) == tuple([-1,0,361,0,0,20,0] * 2), 'Unchanged native abort descriptor differs')
    event = catch_script(rom.block(bindings[0xA6]['event_pointer'],0x34), abort)
    require(rom.block(bindings[0xA7]['event_pointer'],20) == struct.pack('>5I',0x18000000,0xAC000000,0x30000000,abort,0),
            'Actual Pull events must retain the existing abort descriptor and no invented acting events')
    main_id, model_id = rom.word(st), rom.word(st + 0xC)
    require(main_id == definitions['BOMBERMAN_MAIN'] and model_id == definitions['BOMBERMAN_CHARACTER'],
            'Actual Main/model field identities differ')
    require(rom.word(st + 0x14) == definitions['BOMBERMAN_FILE_BOMB']
            and rom.word(st + 0x18) == definitions['BOMBERMAN_FILE_SPRITES'], 'Actual File6/7 identities differ')
    main, model = bytes(table[main_id].extract('data')), bytes(table[model_id].extract('data'))
    attr = rom.word(st + 0x60)
    require(main == processed['main.bin'] and model == processed['character.bin'],
            'Actual Main/model must match this exact processed package')
    require(source['character.bin'] == parent['character.bin'] and source['main.bin'] == parent['main.bin'],
            'Independent raw-source Main/model authority differs')
    require(sha(model) == build['compiled_model']['sha256']
            and build['compiled_model']['processed_baseline_RAW_exact'] is True
            and sha(source['character.bin']) == build['compiled_model']['source_sha256']
            and (model == source['character.bin']) == build['compiled_model']['source_RAW_equals_processed'],
            'Explicit source versus processed/compiled model record differs')
    require(struct.unpack_from('>f',main,attr + 0x80)[0] == 72.0, 'Actual Main push range must remain72')
    fgm = BUILD.audio_aliases(capture / 'package/main.asm')
    require(fgm == build['actual_generated_FGM_roles']
            and int.from_bytes(main[attr + 0xBA:attr + 0xBC],'big') == fgm['HERO_HURT_0'],
            'Actual generated hurt/explosion role identities differ')
    profile = json.loads(source['profile.json'])
    require(len(profile['joints']) == 25, 'Actual source/native presentation profile must remain25 joints')
    heap, graph = derive_resources(rom,labels,table,st,rom_sha256=rom_sha,symbols_sha256=symbol_sha)
    require(graph['forward_closure_ids'] == build['forward_closure_ids']
            and graph['aligned_closure_bytes'] == build['aligned_closure_bytes'],
            'Fresh mathematical Main graph differs from actual compiler readback')
    report = dict(schema=SCHEMA,passed=True,build_sha256=sha(build_raw),producer_sha256=sha(producer_raw),
        rom_sha256=rom_sha,symbols_sha256=symbol_sha,source277_RAW=source_map,
        fighter_id=fighter,character_struct=st,Main_file_id=main_id,model_file_id=model_id,
        model_sha256=sha(model),Main_sha256=sha(main),Main_attribute_offset=attr,push_range_width=72.0,
        source_model_sha256=sha(source['character.bin']),source_Main_sha256=sha(source['main.bin']),
        source_model_RAW_equals_processed=model == source['character.bin'],
        source_Main_RAW_equals_processed=main == source['main.bin'],
        raw_source_and_processed_compiled_Main_model_are_distinct_roles=True,
        optional_exported_File_constants=optional_file_symbols,
        actual_File6_bomb_id=rom.word(st + 0x14),actual_File7_sprites_id=rom.word(st + 0x18),
        actual_generated_FGM_roles=fgm,bindings={hex(k):v for k,v in bindings.items()},compiled_catch_event=event,
        source55_scene_sha256=SOURCE.SCENE_SHA,P5_receipt_sha256=SOURCE.PACKET_SHA,
        original196_and_new2_source_packets_exact=True,source_joint_count=25,
        hidden_heavy_source_joint=24,hidden_heavy_game_joint=28,
        initial_native_hidden_joint_presence_accepted=False,native_parser_heap_actor_or_contact_executed=False,
        mathematical_heap_expectation=heap,current_Main_graph=graph,
        GPU_or_world_contact_or_gameplay_or_install_accepted=False)
    return LowerGrabSubject(capture,rom_path,symbols_path,rom,MappingProxyType(labels),table,
        MappingProxyType(source),MappingProxyType(bindings),MappingProxyType(heap),MappingProxyType(graph),MappingProxyType(report))
