"""Prepared actual compiled menu resources/player support; no private streams.

Native resource/DObj construction and FTParts graphics-cache refresh remain
explicit services. All File IDs, parameter rows and quiet commands come from
the same fresh capture. Source2+grid/skin and live graphics stay separate.
"""
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
import numpy as np

from scripts.drmundo import probe_menu_lifecycle as B
from scripts.drmundo.menu_contract import outer_guard, sha, SOURCE
from scripts.drmundo.menu_data import MENU
from scripts.drmundo.probe_owned_menus import worlds
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose


class Case(B.Case):
    def fixture(self, index, facing=1):
        cpu = super().fixture(index, facing)
        self.assertEqual(self.rom.word(0x800D7A60), 0x24180037)
        self.assertEqual(self.rom.word(0x800D7A68), 0xAC780034)
        cpu.write(B.R.FP + 0x34, 55)
        def audio(state):
            raise AssertionError('Actual quiet menu command invoked donor audio')
        cpu.traps[0x800269C0] = audio
        return cpu


def configure(capture):
    capture = Path(capture).resolve()
    build = json.loads((capture / 'build.json').read_text(encoding='utf-8-sig'))
    rom, symbols = Path(build['rom']).resolve(), Path(build['symbols']).resolve()
    if rom.parent != capture or symbols.parent != capture:
        raise ValueError('Fresh capture must own its actual ROM and symbols')
    source = capture / 'source-inputs'
    records, prior = outer_guard(source)
    for path, key in ((rom, 'rom_sha256'), (symbols, 'symbols_sha256'),
            (capture / 'File.asm', 'file_definitions_sha256'),
            (source / 'source-manifest.json', 'source_manifest_sha256')):
        if sha(path) != build[key]:
            raise ValueError('Actual fresh menu capture identity differs: ' + key)
    B.M.CONFIG = SimpleNamespace(rom=rom, symbols=symbols)
    B.M.MundoMotionsCompiledTests.setUpClass.__func__(Case)
    case = Case()
    case.rom = B.MenuRom(rom)
    case.assertEqual(case.own_id, int(build['fighter_id'], 16))
    case.assertEqual(case.manifest['blend_sha256'], SOURCE)
    reference = records['native_menu']
    case.assertEqual(len(reference['readonly_screen_code_and_descriptors']), len(B.CODE_DATA))
    for row, (lo, hi, expected) in zip(reference['readonly_screen_code_and_descriptors'], B.CODE_DATA):
        case.assertEqual((row['start'], row['end'], row['sha256']), (lo, hi, expected))
        previous = bytes.fromhex(row['hex_bytes'])
        case.assertEqual(hashlib.sha256(previous).hexdigest(), expected)
        current = bytearray(case.rom.block(lo, hi - lo))
        if lo <= 0x803905DC < hi:
            hook = case.labels['Sonic.handle_select_anim_']
            case.assertEqual(case.rom.word(0x803905DC), 0x08000000 | ((hook >> 2) & 0x3FFFFFF))
            offset = 0x803905DC - lo
            # Only the independently checked current relocation target may
            # move. Every other accepted overlay byte remains exact.
            current[offset:offset + 4] = previous[offset:offset + 4]
        case.assertEqual(bytes(current), previous)
    case.menu_table = case.rom.word(case.struct + 0x68)
    case.assertEqual(case.rom.word(case.rom.word(case.struct + 0x70)), 15)
    case.menu_rows = [dict(slot=index,
        file=case.rom.word(case.menu_table + index * 12),
        command=case.rom.word(case.menu_table + index * 12 + 4),
        flags=case.rom.word(case.menu_table + index * 12 + 8)) for index in range(15)]
    case.specs = {0: dict(duration_ticks=96, loop=True)}
    case.owned_menu_slots = {0: 'IDLE'}
    for name, spec in MENU.items():
        for index in spec['slots']:
            case.specs[index] = spec
            case.owned_menu_slots[index] = name
    case.resource_durations = {index: spec['duration_ticks'] for index, spec in case.specs.items()}
    case.tuning = dict(case.tuning, **{'MENU_' + str(index): dict(action=0x10000 + index) for index in range(6)})
    case.current261_RAW = {name: sha(source / name) for name in (*case.manifest['generated_files'], 'source-manifest.json')}
    case.capture = capture
    return case, records


def actual_tables(case):
    source = case.package
    names = {p.stem for p in (source / 'animations').glob('*.bin')}
    case.assertEqual(set(case.files), names)
    case.assertEqual(len(names), 217)
    registered = []
    bank = json.loads((source / 'native-bank-report.json').read_text(encoding='utf-8'))
    for name, file in case.files.items():
        entry = case.table[file]
        data = bytes(entry.extract('data'))
        case.assertEqual(data, (source / 'animations' / (name + '.bin')).read_bytes(), name)
        head = bank['assets'][name]['table_head'] if name in bank['assets'] else 0
        case.assertEqual((entry.tbl, entry.res), (head, None), name)
        registered.append(dict(name=name, actual_File_id=file, source_sha256=hashlib.sha256(data).hexdigest(), table_head=head))
    quiet = case.labels['DrMundoMenuData.quiet']
    case.assertEqual(case.rom.word(quiet), 0)
    rows = []
    for index, row in enumerate(case.menu_rows):
        if index in case.owned_menu_slots:
            name = case.owned_menu_slots[index]
            case.assertEqual((row['file'], row['command'], row['flags']), (case.files[name], quiet, 1))
        else:
            route = next(r for r in bank['routes'] if r['kind'] == 'menu' and r['index'] == index)
            if not route['valid_animation']:
                case.assertEqual((row['file'], row['command'], row['flags']),
                    (route['resource'], route['command'], route['flags']))
                rows.append(dict(row, source_slot=None, unchanged_native_no_animation=True))
                continue
            name = 'NATIVE_' + format(route['resource'], '04X')
            case.assertEqual((row['file'], row['command'], row['flags']), (case.files[name], route['command'], route['flags']))
        entry = case.table[row['file']]
        payload = bytes(entry.extract('data'))
        case.assertEqual(payload, (source / 'animations' / (name + '.bin')).read_bytes(), ('menu', index))
        rows.append(dict(row, source_slot=name, actual_resource_sha256=hashlib.sha256(payload).hexdigest()))
    case.assertEqual(case.menu_rows[3] | {'slot': 4}, case.menu_rows[4])
    case.assertEqual(len(case.manifest['animations']), 58)
    return dict(actual_registered217=registered, actual15_menu_rows=rows,
        six_owned_rows_exact=True, other9_parameters_and_payloads_exact=True,
        compiled_quiet_END=quiet, actual3_4_alias=True, new_File_binding_verified=True)


def geometry(case):
    import model_files as MF
    p, profile = case.package, case.profile
    fighter = MF.load(p / 'main.bin', p / 'character.bin',
        main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    detail = fighter.details['hi']
    decoded, _ = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(joint.index, joint.dl) for joint in detail['joints']])
    case.assertEqual(len(decoded.tris), 5295)
    clouds = {}
    for triangle in decoded.tris:
        for corner in triangle.corners:
            clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
    return {index: np.asarray(sorted(points), float) for index, points in clouds.items()}


def full_player(case):
    clouds = geometry(case)
    tracks = {index: decode_tracks(case.binding('MENU_' + str(index))['binary'], 26) for index in range(6)}
    rows, initializers = [], []
    before = case.rom.block(case.menu_table, 15 * 12)
    for index, spec in case.specs.items():
        for facing in (-1, 1):
            cpu = case.fixture(index, facing)
            cpu.r[5] = 0x10000 + index
            cpu.run(0x803905CC, a0=B.R.O, limit=250000)
            case.assertEqual((cpu.read(B.R.FP + 0x24), cpu.read(B.R.FP + 0x9D4)), (0x10000 + index, 0))
            initializers.append(dict(slot=index, facing=facing, actual_File_and_quiet_menu_row=True,
                actual_screen_setter_Sonic_hook_and25_player=True, resource_DObj_construction_is_service=True))
            body = []
            for update in range(4 if index == 4 else spec['duration_ticks'] + 4):
                if update:
                    cpu.run(0x80390584, a0=B.R.O, limit=250000)
                tick = update % spec['duration_ticks'] if spec['loop'] else min(update, spec['duration_ticks'])
                local_error = max(abs(cpu.float_at(B.M.NODES + joint * 0x100 + offset) - value)
                    for joint in range(25) for offset, value in zip(B.M.TRS, unpack_pose(tracks[index][joint].sample(tick))))
                case.assertLessEqual(local_error, .0001)
                actual, expected = B.M.actual_world(case, cpu), worlds(tracks[index], tick, case.profile)
                error = max(float(np.linalg.norm(
                    (points @ actual[joint][:3, :3].T + actual[joint][:3, 3]) -
                    (points @ expected[joint][:3, :3].T + expected[joint][:3, 3]), axis=1).max())
                    * case.size for joint, points in clouds.items())
                case.assertLessEqual(error, .03)
                case.assertEqual((cpu.read(B.R.FP + 0x24), cpu.read(B.R.FP + 0x9D4)), (0x10000 + index, 0))
                body.append(dict(update=update, resource_tick=tick, native_clock=cpu.float_at(B.R.O + 0x78),
                    native25_TRS_error=local_error, actual5295_FK_error_native=error))
            rows.append(dict(slot=index, facing=facing, full_clock=index != 4,
                exact3_4_alias_bridge=index == 4, body_rows=body))
    case.assertEqual(case.rom.block(case.menu_table, 15 * 12), before)
    return dict(initializers=initializers, rows=rows, actual25_native_player=True,
        source_mesh_fitting_claimed=False, native_arithmetic_bound=.03, source2_plus_grid_skin_remains_separate=True)


def positive_dispatch(case):
    cpu = case.fixture(0)
    cpu.r[5] = 0x10000
    cpu.run(0x803905CC, a0=B.R.O, limit=250000)
    calls = []
    cpu.write(B.R.FP + 0x9D4, B.CALLBACK)
    def callback(state):
        case.assertEqual((state.r[4], state.r[31]), (B.R.O, 0x803905BC))
        calls.append(dict(actor=state.r[4], native_RA=hex(state.r[31]), clock=state.float_at(B.R.O + 0x78)))
    cpu.traps[B.CALLBACK] = callback
    cpu.run(0x80390584, a0=B.R.O, limit=250000)
    case.assertEqual(len(calls), 1)
    for name, value in case.current261_RAW.items():
        case.assertEqual(sha(case.package / name), value)
    return dict(actual_callback_positive_control=calls, all261_captured_RAW_unchanged=True,
        no_GPU_camera_audio_or_live_acceptance=True)
