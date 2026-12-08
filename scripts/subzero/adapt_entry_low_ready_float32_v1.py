"""Private four-role Float32 transport; no binding, native CPU or source write.

Run only through the coordinator's existing heavy lease. Every body channel is
initialized from the authenticated source16 packet, with its segment boundaries
retained. Each exact old Float32 TransN program remains at entry zero.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import SSB
import figatree as FT
import jointanim as JA
import matanim as MA
import model_files as MF
from tests.blitz_mips import CompiledRom, symbols
from scripts.blitz_humanoid.animation import (
    CHANNELS, FACTORS, decode_tracks, serialize_tracks, unpack_pose)
from scripts.subzero import entrance_low_ready_visual_v1 as V

C = V.C
BUILD_SCHEMA = 'subzero-run-articulated-public97-compiled-capture-v1'
ROOT_REVIEW_SHA = 'b86f8126cec6af18f81068dc9677dfbab15025d270c0b20d51da167e2da1ab7d'
INVENTORY_SHA = '748d9f5ecbceb0f7b634ccfa838c6dbc0e1b93175cd9862f22fb8e0b0d1eb5f4'
PLAN_SHA = 'c788c7d33af30bc2bd7988e6850945a210408957a9eb76f67fa09e2fdf74e2b7'
ROM_SHA = 'f694f2f33fa86674ad3071cf6c8e520e83d0099982f1bcbb37279759da4717dd'
SYMBOLS_SHA = '2f2b9e2a4418ba603893ef34cd0c94d4c6a84affaa11777f466e17d9339feebb'
API_SHA = {
    'scripts/ssb64_model/matanim.py': '367f1b5aeab366227d904b8c4fbc96b7c188950c88a12049e2b2dcbf8e8feb68',
    'scripts/ssb64_model/jointanim.py': 'd4c97e1a3512cc907822f58166a958de1263abfbffc60f02810a8fbe3fc0a8d3',
    'scripts/ssb64_model/model_files.py': 'cb5017922806412845cf193afff9bfcc1e73509a66805e4669dbd94fcd38b05d',
    'scripts/ssb64_model/figatree.py': 'db74f8e1e5a3a577ebd4de9e651c4901fa42efaf08e1e0423a1275e375063f80',
    'scripts/blitz_humanoid/animation.py': '626ba50f6b9e4b66ceffd600f3ba919a7b940e6b27f25ce602e0fa8e207d76e2',
    'scripts/subzero/entrance_low_ready_visual_v1.py': '43bc6585947d14b5e92d0701b55ba6359a4b64beea9e208139179d6d0eb25b9c',
}
HOST_CURVE_EPS = 1e-9  # Host Float64 transport check; not a native/RSP bound.
NATIVE_FLAGS = 0x40000008
TRS_FLAGS = 0x3F7
ORDER = [1, *range(4, 29)]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def word(data, offset):
    need(offset % 4 == 0 and 0 <= offset <= len(data) - 4, 'Unbounded word')
    return struct.unpack_from('>I', data, offset)[0]


def asm_value(data, upper, lower):
    a, b = word(data, upper), word(data, lower)
    need(a >> 26 == 15 and b >> 26 in (9, 13)
         and (b >> 21) & 31 == (a >> 16) & 31, 'File-table native LUI/immediate pair changed')
    low = b & 65535
    if b >> 26 == 9 and low & 32768:
        low -= 65536
    return ((a & 65535) << 16) + low


def scan32(data, body=False):
    """Bounded independent command framing; no jump/path/default acceptance."""
    cursor, commands = 0, []
    allowed = {0, 2, 4, 11} if body else set(range(13)) - {1}
    while cursor < len(data):
        at = cursor
        value = word(data, at)
        op, flags, payload = value >> 25, (value >> 15) & 1023, value & 32767
        need(op in allowed and not flags & 8, 'Unsupported command or TraI channel')
        if op == 0:
            need(value == 0 and cursor + 4 == len(data), 'Exact END0 required')
            commands.append(dict(at=at, op=op, flags=flags, payload=payload, values=[]))
            return commands
        count = flags.bit_count()
        size = 4 + count * (8 if op in (5, 6) else 4) if op in (3, 4, 5, 6, 7, 8, 9, 10, 11) else 4
        need(cursor + size <= len(data), 'Truncated Float32 command')
        operands = list(struct.unpack_from('>' + 'f' * ((size - 4) // 4), data, cursor + 4)) if size > 4 else []
        need(all(math.isfinite(v) for v in operands), 'Nonfinite Float32 operand')
        if op == 2:
            need(flags == 0 and payload > 0, 'Positive flagless WAIT required')
        commands.append(dict(at=at, op=op, flags=flags, payload=payload, values=operands))
        cursor += size
    raise ValueError('No explicit Float32 END')


def body_keys(track, duration):
    need(track.duration == duration and not track.loop, 'Finite source90/30 required')
    need(len(track.initial) == 9 and all(v is not None for v in track.initial), 'All nine channels must initialize; no rest defaults')
    at, previous = 0, track.initial
    for segment in track.segments:
        need(segment.start == at and segment.end > at and segment.initial == previous, 'Source segment continuity')
        at, previous = segment.end, segment.target
    need(at == duration and previous == track.final, 'Source terminal/coverage differs')
    times = sorted({0, duration, *(s.start for s in track.segments), *(s.end for s in track.segments)})
    keys = {name: [] for name in CHANNELS}
    for tick in times:
        packed = track.sample(tick)
        need(all(type(v) in (int, float) and math.isfinite(v) and v == int(v)
                 and -32768 <= v <= 32767 for v in packed), 'Exact signed16 boundary operands required')
        values = unpack_pose(packed)
        for name, value in zip(CHANNELS, values):
            value = float(value)  # MA.encode must never treat these as integer color words.
            need(MA.f32r(value) == value, 'Source dyadic value not exact Float32')
            keys[name].append((tick, value, 'LINEAR', 0.0, 0.0))
    return keys, times


def encode_body(track, duration):
    keys, times = body_keys(track, duration)
    need(tuple(CHANNELS) == tuple(JA.EDITABLE), 'Explicit nine-channel order changed')
    data, pointers = MA.encode(keys, duration, False, names=JA.NAMES)
    need(not pointers and len(data) % 4 == 0, 'Finite pointer-free Float32 bodies only')
    commands = scan32(data, body=True)
    clock, pending, intervals = 0, None, []
    for i, command in enumerate(commands):
        op, flags, payload, values = (command[k] for k in ('op', 'flags', 'payload', 'values'))
        if i == 0:
            need((op, flags, payload) == (11, TRS_FLAGS, 0), 'All nine source channels must initialize explicitly')
            need(values == list(unpack_pose(track.initial)), 'Float32 initial words changed')
        elif op == 4:
            need(flags == TRS_FLAGS and payload > 0 and pending is None, 'Explicit common LINEAR interval required')
            need(clock in times and clock + payload == times[times.index(clock) + 1], 'Actual segment boundary changed')
            need(values == list(unpack_pose(track.sample(clock + payload))), 'Float32 target values changed')
            pending = payload
        elif op == 2:
            need(pending == payload, 'WAIT does not match actual source interval')
            intervals.append((clock, clock + payload))
            clock, pending = clock + payload, None
        elif op == 0:
            need(clock == duration and pending is None, 'Premature EOF or unfinished interval')
        else:
            raise ValueError('Unexpected body command beyond initial/linear/wait/end')
    need(intervals == list(zip(times, times[1:])), 'Complete source interval ledger required')
    # Quarter sampling changes only duration fields in a private evaluation copy.
    # Produced bodies contain no RATE/cubic/jump/path operands needing conversion.
    stretched = bytearray(data)
    for command in commands:
        if command['op'] in (2, 4):
            payload = command['payload'] * 4
            need(payload <= 32767, 'Quarter evaluation duration overflow')
            struct.pack_into('>I', stretched, command['at'], (word(data, command['at']) & ~32767) | payload)
    actual, end = MF.simulate_anim(bytes(stretched), {}, 0, duration * 4 + 3)
    need(end == duration * 4, 'Actual Float32 EOF timing differs')
    samples, maximum = [], 0.0
    for quarter, row in enumerate(actual):
        need(set(row) == set((0, 1, 2, 4, 5, 6, 7, 8, 9)), 'Missing channel would require a rest guess')
        values = tuple(row[JA.NAMES.index(name)] for name in CHANNELS)
        target = unpack_pose(track.sample(min(quarter / 4, duration)))
        error = max(abs(a - b) for a, b in zip(values, target))
        need(math.isfinite(error) and error <= HOST_CURVE_EPS, 'Actual quarter/EOF-hold curve differs')
        maximum = max(maximum, error)
        if quarter <= duration * 4:
            samples.append(values)
    return data, np.asarray(samples), dict(bytes=len(data), sha256=C.digest(data),
        boundaries=times, initialized_channels=list(CHANNELS), source_segment_count=len(track.segments),
        actual_quarter_samples=duration * 4 + 1, EOF=duration, EOF_suffix_observations=2,
        max_host_curve_error=maximum, native_CPU_checked=False)


def body_world(values, profile):
    worlds = []
    for index in range(25):
        row = profile['joints'][index]
        need(row['index'] == index and (row['parent'] is None or 0 <= row['parent'] < index), 'Own body parent order differs')
        v = values[index]
        local = np.eye(4)
        local[:3, :3] = MF.rot_zyx(*v[:3]) * np.asarray(v[6:])
        local[:3, 3] = v[3:6]
        worlds.append(local if row['parent'] is None else worlds[row['parent']] @ local)
    return worlds


def body_geometry_transport(tracks, actual, duration, profile, clouds, size):
    maximum = 0.0
    for quarter in range(duration * 4 + 1):
        source = body_world([unpack_pose(tracks[i].sample(quarter / 4)) for i in range(25)], profile)
        target = body_world([actual[i][quarter] for i in range(25)], profile)
        for owner, points in clouds.items():
            a, b = source[owner], target[owner]
            pa = points @ a[:3, :3].T + a[:3, 3]
            pb = points @ b[:3, :3].T + b[:3, 3]
            maximum = max(maximum, float(np.linalg.norm(pa - pb, axis=1).max()) * size)
    need(math.isfinite(maximum), 'Nonfinite same-vertex transport')
    return maximum


def main():
    need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'capture', 'study-dir', 'carrier-inventory', 'root-visual-review', 'output-dir'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    context = V.verify(args.package, args.study_dir, args.study_dir / 'audit-v1/source-native-entrance-audit.json')
    output = V.output_guard(args.output_dir, context, [args.capture.resolve(), args.carrier_inventory.resolve(), args.root_visual_review.resolve()])
    output.mkdir(parents=True)
    result = dict(schema='subzero-source62-four-entry-private-Float32-transport-v1', passed=False,
        native_CPU_or_binding_or_install_or_GPU_or_manual_accepted=False, rows=[], bodies={})
    readset = dict(context['readset_RAW'])

    def keep(path):
        path = Path(path).resolve()
        C.safe(path.parent, path.name)
        readset[str(path)] = C.sha(path)
        return path

    def save():
        (output / 'adaptation.json').write_bytes(C.encode(result))

    try:
        review_path = keep(args.root_visual_review)
        need(C.sha(review_path) == ROOT_REVIEW_SHA, 'Actual complete root visual review required')
        review = C.read(review_path)
        need(review['schema'] == 'root-subzero-low-ready62-complete-critical-review-v1'
             and review['accepted_for_float32_adaptation'] is True
             and review['all24_RAW_decoded_pages_personally_viewed'] is True
             and review['source_sha256'] == V.SOURCE_SHA and review['audit_sha256'] == V.AUDIT_SHA
             and review['native_carrier_binding_or_GPU_or_install_accepted'] is False, 'Root review scope differs')
        inventory_path = keep(args.carrier_inventory)
        need(C.sha(inventory_path) == INVENTORY_SHA, 'Actual four-role static inventory required')
        inventory = C.read(inventory_path)
        plan_path = keep(args.study_dir.parent / 'float32-body-adaptation-plan-v1.json')
        need(C.sha(plan_path) == PLAN_SHA, 'Explicit bounded adaptation plan differs')
        for name, expected in API_SHA.items():
            need(C.sha(keep(ROOT / name)) == expected, 'Frozen reader/encoder changed: ' + name)
        keep(Path(__file__))
        capture = args.capture.resolve()
        build = C.read(keep(capture / 'build.json'))
        need(build['schema'] == BUILD_SCHEMA and build['passed'] is True
             and build['rom_sha256'] == ROM_SHA and build['symbols_sha256'] == SYMBOLS_SHA,
             'Matching public97 compiled capture required')
        need(C.inventory(capture / 'inputs') == context['view']['RAW'] == build['source_inputs_sha256'], 'Complete source97 capture correspondence')
        for name in build['source_inputs_sha256']:
            keep(capture / 'inputs' / name)
        processed = (capture / build['processed_package']).resolve()
        need(processed.is_relative_to(capture), 'Processed package escapes immutable capture')
        for name in ('main.bin', 'character.bin', 'profile.json'):
            need(C.sha(keep(processed / name)) == build['processed_inputs_sha256'][name], 'Processed input differs')
        definitions = keep(capture / 'File.asm')
        need(C.sha(definitions) == build['file_definitions_sha256'], 'Captured File definitions differ')
        rom_path, symbol_path = keep(build['captured_rom']), keep(build['captured_symbols'])
        need(rom_path.is_relative_to(capture) and symbol_path.is_relative_to(capture), 'Captured paths escape read root')
        need(C.sha(rom_path) == ROM_SHA and C.sha(symbol_path) == SYMBOLS_SHA, 'Actual ROM/symbol bytes differ')
        rom, labels = CompiledRom(rom_path), symbols(symbol_path)
        need(type(build['file_table_count']) is int and type(build['file_table_rom_offset']) is int, 'Typed File metadata required')
        pos, count = build['file_table_rom_offset'], build['file_table_count']
        need(pos > 0 and count > 0 and pos + (count + 1) * 12 <= len(rom.data)
             and word(rom.data, 0x41F08) == pos
             and asm_value(rom.data, 0x527E4, 0x527F4) == pos
             and asm_value(rom.data, 0x527E8, 0x527F8) == count, 'Actual File table bounds/pointer/count differ')
        table = SSB.SSBtbl.fromROM(SSB.N64(rom.data), pos=pos, num=count)
        struct_address = labels['Character.SUBZERO_character_struct']
        actual_kind = rom.fighter_id(struct_address)
        expected_kind = int(build['fighter_id'], 16) if type(build['fighter_id']) is str else build['fighter_id']
        need(actual_kind == expected_kind, 'Actual fighter identity differs')
        array, primary_count = rom.word(struct_address + 0x64), rom.word(struct_address + 0x6C)
        need(0 < primary_count <= 512 and primary_count == inventory['inline_primary_count'], 'Inline primary count differs')
        main_entry, model_entry = table[rom.word(struct_address)], table[rom.word(struct_address + 12)]
        need(bytes(main_entry.extract('data')) == (processed / 'main.bin').read_bytes()
             and bytes(model_entry.extract('data')) == (processed / 'character.bin').read_bytes(), 'Actual native Main/model payload differs')
        native_f = MF.load(processed / 'main.bin', processed / 'character.bin', main_int_head=main_entry.tbl,
            main_ext_head=main_entry.res, char_int_head=model_entry.tbl)
        need(FT.joint_order(native_f, NATIVE_FLAGS) == ORDER, 'Native TransN/body domain changed')
        package = context['package']
        profile = C.read(package / 'profile.json')
        raw_f = MF.load(package / 'main.bin', package / 'character.bin',
            main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'],
            char_int_head=profile['donor']['character']['table_head'])
        detail = raw_f.details['hi']
        geometry, _ = MF.decode_model(raw_f, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
        need(len(geometry.tris) == 741, 'Actual source audit geometry domain differs')
        clouds = {}
        for triangle in geometry.tris:
            for corner in triangle.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        need(set(clouds) <= set(range(25)), 'A rendered owner is outside the explicit body domain')
        clouds = {i: np.asarray(sorted(points), float) for i, points in clouds.items()}
        size = struct.unpack_from('>f', raw_f.main, profile['engine']['attribute_offset'])[0]
        bodies, body_reports = {}, {}
        for slot, spec in V.ENTRY.items():
            binary = C.safe(args.study_dir, 'animations/' + slot + '.bin').read_bytes()
            tracks = decode_tracks(binary, 26)
            need(set(tracks) == set(range(26)), 'Complete source26 programs required')
            need(all(t.duration == spec['duration'] and not t.loop for t in tracks.values()), 'Source finite clocks differ')
            scripts, samples, rows = [], [], []
            for index in range(25):
                data, values, row = encode_body(tracks[index], spec['duration'])
                scripts.append(data); samples.append(values); rows.append(dict(index=index, game=index + 4, **row))
            delta = body_geometry_transport(tracks, samples, spec['duration'], profile, clouds, size)
            need(context['audit']['maxima']['motion'] + delta <= 2
                 and context['audit']['maxima']['evaluated'] + delta <= 2, 'Original source motion2 AND total2 would be exceeded')
            bodies[slot] = scripts
            body_reports[slot] = dict(programs=rows, unused_source_compatibility_index=25,
                body_quarter_poses=spec['duration'] * 4 + 1, max_same_vertex_host_transport_native=delta,
                original_source_audit_not_rerun=True, source_audit_sha256=V.AUDIT_SHA,
                source_motion_upper_bound=context['audit']['maxima']['motion'] + delta,
                evaluated_total_upper_bound=context['audit']['maxima']['evaluated'] + delta)
        need([r['action'] for r in inventory['rows']] == list(range(0xE0, 0xE4)), 'Four ordered carrier roles required')
        outputs = {}
        for old in inventory['rows']:
            action = old['action']
            at = labels['Character.SUBZERO_action_array'] + (action - 0xDC) * 20
            words = [rom.word(at + 4 * i) for i in range(5)]
            need(words == old['descriptor_words'], 'Actual entry callback/descriptor changed')
            index = words[0] >> 22
            need(index < primary_count, 'Actual parameter index out of bounds')
            params = [rom.word(array + index * 12 + 4 * i) for i in range(3)]
            need(params == [old['file'], old['command'], NATIVE_FLAGS], 'Actual four role parameter changed')
            entry = table[params[0]]; binary = bytes(entry.extract('data'))
            need(C.digest(binary) == old['resource_sha256'] and (entry.tbl, entry.res) == (0, None), 'Actual carrier File differs')
            pointers, _ = FT.pointer_array(binary, entry.tbl)
            carrier_row = old['carrier']['program']; low, high = carrier_row['storage_span']
            need(len(pointers) == 26 and pointers[0] == low == 104, 'Exact old carrier array required')
            carrier = binary[low:high]
            need(C.digest(carrier) == carrier_row['storage_sha256'] and not carrier_row['relocations'], 'Exact pointer-free carrier required')
            scan32(carrier)
            slot = 'ENTRY_START' if action < 0xE2 else 'ENTRY_END'
            duration = V.ENTRY[slot]['duration']
            wrapped = serialize_tracks({0: carrier, **{i + 1: data for i, data in enumerate(bodies[slot])}}, 26)
            arr, chain = FT.pointer_array(wrapped, 0)
            need(len(arr) == 26 and arr[0] == 104 and set(chain) == set(range(0, 104, 4)), 'Exact new26 pointer-only relocation chain required')
            starts = arr + [len(wrapped)]
            need(wrapped[starts[0]:starts[1]] == carrier, 'TransN changed after serialization')
            for i in range(25):
                need(wrapped[starts[i + 1]:starts[i + 2]] == bodies[slot][i], 'Serialized body differs')
            decoded = FT.load(native_f, wrapped, 0, NATIVE_FLAGS)
            need((decoded['entries'], decoded['frames'], decoded['note']) == (26, duration + 1, None)
                 and decoded['names'] == ['TransN', *['joint_%02d' % i for i in range(25)]], 'Uniform Float32 tree/header/clock differs')
            name = 'ENTRY_%02X.bin' % action
            outputs[name] = wrapped
            result['rows'].append(dict(action=action, role=old['role'], source_slot=slot,
                flags=NATIVE_FLAGS, entries=26, program_game_order=ORDER,
                body_games=list(range(4, 29)), bytes=len(wrapped), sha256=C.digest(wrapped),
                output=name, carrier_sha256=C.digest(carrier), carrier_bytes=len(carrier),
                old_NULL_array_indices=[i for i, pointer in enumerate(pointers) if pointer is None],
                unused_source_compatibility_not_copied=True, header_host_frames=decoded['frames'],
                old_event_command=old['command'], old_callbacks=old['callbacks'],
                compiled_File_or_native_playback_accepted=False))
        need(V.unchanged(context) and all(C.sha(Path(p)) == h for p, h in readset.items()), 'Read set changed')
        for name, binary in outputs.items():
            with (output / name).open('xb') as stream:
                stream.write(binary)
        need(V.unchanged(context) and all(C.sha(Path(p)) == h for p, h in readset.items()), 'Output writing changed an input')
        result.update(passed=True, source62_sha256=V.SOURCE_SHA, source_author_sha256=V.AUTHOR_SHA,
            fresh_source_audit_sha256=V.AUDIT_SHA, root_visual_review_sha256=ROOT_REVIEW_SHA,
            source_audit_482_not_rerun=True, current97_RAW=context['view']['RAW'],
            ROM_sha256=ROM_SHA, symbols_sha256=SYMBOLS_SHA, actual_kind=actual_kind,
            carrier_inventory_sha256=INVENTORY_SHA, plan_sha256=PLAN_SHA, bodies=body_reports,
            actual_body_quarter_rows=482, actual_body_joint_quarter_samples=12050,
            actual_four_roles=4, exact_TransN_preserved=True,
            uniform_body_format='AObjEvent32', own_source_format='AObjEvent16', source_compatibility_unused=True,
            host_curve_tolerance=HOST_CURVE_EPS, readset_RAW=readset, helper_sha256=C.sha(__file__),
            root_event_C4_semantics_unresolved_and_unchanged=True,
            source_hurt_floor_foot_bounds_are_original_audit_not_rerun=True,
            geometry_comparison='Body-relative same current sourceRaw741 points; no stationary world-feet claim during native carrier',
            GIF_container_loop0_is_not_native_animation_loop_evidence=True)
        save()
        print(json.dumps(dict(passed=True, roles=4, body_quarters=482,
            maximum_geometry_transport=max(r['max_same_vertex_host_transport_native'] for r in body_reports.values()),
            native_CPU=False)), flush=True)
    except BaseException as error:
        result.update(error=dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc()), readset_RAW=readset)
        try:
            result['final_readset_unchanged'] = all(C.sha(Path(p)) == h for p, h in readset.items())
            result['final_current97_unchanged'] = V.P.guard(context['package'])['RAW'] == context['view']['RAW']
        except BaseException as final_error:
            result['protection_error'] = str(final_error)
        save()
        raise


if __name__ == '__main__':
    main()
