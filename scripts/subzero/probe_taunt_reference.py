"""Own qualified72 TauntBD resource/end and actual catch/guard gate.

Read-only original native body25 playback; no new source or prospective taunt
resource. Audio/controller/model appearance requests are explicit boundaries.
Native event parsing, body clocks, terminal target and input predicates execute.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
from tests import test_subzero_ice as ice
from tests import test_subzero_dash_runtime as dash
from scripts.subzero import native_air_fixture as A

ROM = 'e2809811543a596f7ed87f0214a376391eae1f1f152a2942e75d510363019435'
SYMBOLS = '99f60c3a5bd72e6d10c3c06079b0ecb0629f362c5f186223ed029c653db45066'
MANIFEST = '126d9dc957536d126b1c1fe9af403b62929c19a3fd372e9d8e5c7f694b2cc31c'
RESOURCE = 'ec966597e237900ed8ff1fefe62b18653ee6e9ea2624f47663976889b3193337'
EVENTS = [0xBC000003, 0xC4000006, 0x44000151, 0x08000014,
          0xA0800001, 0x08000032, 0xA0800000, 0x0800003C, 0x58000001, 0]
O, FP, TOP, ATTR = A.O, A.FP, A.TOP, A.ATTR


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Case(unittest.TestCase):
    fixture = dash.SubZeroDashCompiledTests.fixture
    actor_size = dash.SubZeroDashCompiledTests.actor_size


def presentation_services(case, c, services, group):
    # Exact original VOICE151 request, not the air-jump VOICE161 boundary.
    for address, word in ((0x800E8104, 0x0C009A70), (0x800E8108, 0x30A4FFFF),
                          (0x800E8110, 0x10400004), (0x800E8114, 0xACC20A18),
                          (0x800E8124, 0xA4C00A1C)):
        case.assertEqual(case.rom.word(address), word)
    pending = [None]
    ordinary = c.ordinary

    def observe(pc):
        if pc in (0x800E8114, 0x800E8124):
            row = pending[0]
            case.assertIsNotNone(row)
            case.assertEqual((c.r[6], c.r[2]), (FP, 0))
            value = ordinary(pc)
            if pc == 0x800E8114:
                case.assertEqual(c.read(FP + 0xA18), 0)
                row['native_voice_pointer_store'] = True
            else:
                case.assertTrue(row['native_voice_pointer_store'])
                case.assertEqual(c.read(FP + 0xA1C, 2), 0)
                row['native_unavailable_voice_ID_clear'] = True
                pending[0] = None
            return value
        return ordinary(pc)

    c.ordinary = observe

    def voice(cpu):
        case.assertEqual((cpu.r[31], cpu.r[4], cpu.read(FP + 0x24)), (0x800E810C, 0x151, 0xBD))
        cursor = cpu.read(FP + 0x86C)
        case.assertEqual(cpu.read(cursor - 4), 0x44000151)
        case.assertIsNone(pending[0])
        row = dict(group=group, kind='unavailable_voice_NULL', clock=cpu.float_at(O + 0x78),
                   fgm=cpu.r[4], caller_RA=cpu.r[31], raw_event=0x44000151,
                   native_voice_pointer_store=False, native_unavailable_voice_ID_clear=False)
        services.append(row)
        pending[0] = row
        cpu.r[2] = 0

    def rumble(cpu):
        case.assertEqual(cpu.r[4], FP)
        services.append(dict(group=group, kind='rumble', clock=cpu.float_at(O + 0x78),
                             id=cpu.r[5], length=cpu.r[6]))

    def model(cpu):
        case.assertEqual(cpu.r[4], O)
        services.append(dict(group=group, kind='model_appearance_request', clock=cpu.float_at(O + 0x78),
                             engine_joint=cpu.r[5], variant=cpu.r[6]))

    c.traps[0x800269C0] = voice
    c.traps[0x800E806C] = rumble
    c.traps[0x800E8C70] = model


def body_clock(case, row, binary, services, rows, requests):
    c = A.body_actor(case, row, dict(native_flags=0), binary, 1)
    c.map(A.MOTION, case.motion)
    presentation_services(case, c, services, 'body_clock')

    def next_status(cpu):
        case.assertEqual((cpu.r[4], cpu.r[5]), (O, 0xA))
        saved = A.snapshot(cpu)
        try:
            cpu.r[17] = FP
            cpu.r[11] = cpu.r[5]
            case.assertEqual(case.rom.word(0x800E6F9C), 0xAE2B0024)
            cpu.ordinary(0x800E6F9C)
        finally:
            A.restore(cpu, saved)
        requests.append(dict(status=cpu.read(FP + 0x24), next_Idle_resource_is_boundary=True))

    c.traps[0x800E6F24] = next_status
    # Same actual body25 reset/load/player entry as the air witness. Start
    # the inherited F64 events BEFORE frame0; no duplicated frame0 playback.
    saved = A.snapshot(c)
    try:
        c.r[29] -= 0x100
        c.r[17] = FP
        c.r[16] = 0
        c.write(c.r[29] + 0x84, ATTR)
        c.write(c.r[29] + 0x90, O)
        c.write(c.r[29] + 0x98, 0)
        c.float_at(c.r[29] + 0x9C, 1.)
        c.run(0x800E766C, stop_at=0x800E780C, limit=200000)
        c.traps.pop(0x800E0830, None)
        c.write(FP + 0x86C, A.MOTION + row['command'])
        c.float_at(FP + 0x868, 1.)
        c.run(0x800E0830, a0=O, limit=300000)
    finally:
        A.restore(c, saved)
    for update in range(241):
        if update:
            c.run(0x800E0830, a0=O, limit=300000)
        clock = c.float_at(O + 0x78)
        case.assertTrue(all(math.isfinite(c.float_at(A.NODES + i * 0x100 + off)) for i in range(25) for off in A.TRS))
        flag = c.read(FP + 0x180)
        if update:
            c.run(row['callbacks'][0], a0=O, limit=300000)
        status = c.read(FP + 0x24)
        rows.append(dict(update=update, native_body_clock=clock, flag1=flag, status_after=status,
                         actual_body_nodes=25))
        if status != 0xBD:
            case.assertEqual((status, clock), (0xA, 0.))
            break
        case.assertEqual(clock, float(update))
    else:
        raise AssertionError('Actual inherited finite taunt did not finish within240 updates')
    case.assertEqual(len(requests), 1)
    return rows, requests


def cancel_gate(case, row, natural_end, services, rows):
    c = case.fixture()
    c.map(A.MOTION, case.motion)
    presentation_services(case, c, services, 'cancel_gate')
    for address, word in ((0x8014E6AC, 0x8C4E0180), (0x8014E6B0, 0x51C00008),
                          (0x8014E6B8, 0x0C052738), (0x8014E6C8, 0x0C052343)):
        case.assertEqual(case.rom.word(address), word)
    c.write(FP + 0x24, 0xBD)
    c.write(FP + 0x28, row['index'])
    c.write(FP + 0x180, 0)
    c.write(FP + 0x86C, A.MOTION + row['command'])
    c.float_at(FP + 0x868, 1.)
    c.float_at(TOP + 0x78, 1.)
    c.write(FP + 0x34, natural_end)
    c.write(FP + 0x1B4, 0x8000, 2)
    c.write(FP + 0x1B8, 0x2000, 2)
    requested = []

    def catch(cpu):
        case.assertEqual(cpu.r[4], O)
        requested.append('catch')

    def guard(cpu):
        case.assertEqual((cpu.r[4], cpu.r[5]), (O, 0))
        requested.append('guard')

    c.traps[0x80149BA8] = catch
    c.traps[0x80148BFC] = guard
    flag_time = EVENTS[7] & 0xFFFF
    for tick in range(natural_end + 2):
        c.float_at(O + 0x78, float(tick))
        c.run(0x800E02A8, a0=O, limit=100000)
        flag = c.read(FP + 0x180)
        case.assertEqual(flag, int(tick >= flag_time))
        for name, held, tap, expected in (('none', 0, 0, []), ('guard', 0x2000, 0, ['guard']), ('catch', 0x2000, 0x8000, ['catch'])):
            requested.clear()
            c.write(FP + 0x1BC, held, 2)
            c.write(FP + 0x1BE, tap, 2)
            c.run(row['callbacks'][1], a0=O, limit=100000)
            case.assertEqual(requested, expected if flag else [], (tick, name))
            case.assertEqual(c.read(FP + 0x24), 0xBD)
            rows.append(dict(event_clock=tick, flag1=flag, input=name, requested_status=requested.copy(),
                             successful_status_construction_is_boundary=True))
    return rows


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing sole shared lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve each first own taunt reference attempt')
    capture = args.capture.resolve()
    build = json.loads((capture / 'build.json').read_text(encoding='utf-8-sig'))
    rom, symbols = Path(build['captured_rom']), Path(build['symbols'])
    if rom.parent.resolve() != capture or symbols.parent.resolve() != capture or sha(rom) != ROM or sha(symbols) != SYMBOLS:
        raise ValueError('Requires exact qualified112639 own72 ROM/symbols')
    current = ROOT / 'extra_characters/SubZero/export-manifest.json'
    current_before = sha(current)
    ice.ROM, ice.SYMBOLS = str(rom), str(symbols)
    dash.SubZeroDashCompiledTests.setUpClass.__func__(Case)
    case = Case()
    case.rom = A.FullAirRom(rom)
    case.assertEqual(sha(case.package / 'export-manifest.json'), MANIFEST)
    case.assertEqual((len(case.manifest['files']) + 1, len(case.manifest['animations'])), (72, 43))
    case.assertEqual(case.own_id, int(build['fighter_id'], 16))
    A.verify_new_resident_text(case)
    table = SSBtbl.fromROM(N64(case.rom.data))
    st = case.labels['Character.SUBZERO_character_struct']
    case.motion = bytes(table[case.rom.word(st + 4)].extract('data'))
    words = [case.rom.word(0x80128DD8 + 0xBD * 20 + i * 4) for i in range(5)]
    index = words[0] >> 22
    file, event, flags = [case.rom.word(case.rom.word(st + 0x64) + index * 12 + i * 4) for i in range(3)]
    row = dict(action=0xBD, index=index, file=file, command=event, flags=flags,
               callbacks=words[1:], hidden_roots=[])
    case.assertEqual((index, file, event, flags), (0xA4, 0x630, 0xF64, 0))
    case.assertEqual(row['callbacks'], [0x800D94C4, 0x8014E6A0, 0x800D8BB4, 0x800DDEE8])
    case.assertEqual([int.from_bytes(case.motion[event + i:event + i + 4], 'big') for i in range(0, 40, 4)], EVENTS)
    binary = bytes(table[file].extract('data'))
    case.assertEqual(hashlib.sha256(binary).hexdigest(), RESOURCE)
    clocks, inputs, services, requests, error = [], [], [], [], None
    try:
        body_clock(case, row, binary, services, clocks, requests)
        natural_end = clocks[-1]['update']
        case.assertEqual(natural_end, 60)
        cancel_gate(case, row, natural_end, services, inputs)
        case.assertEqual((len(clocks), len(inputs)), (61, 186))
        for group in ('body_clock', 'cancel_gate'):
            voices = [v for v in services if v['group'] == group and v['kind'] == 'unavailable_voice_NULL']
            models = [v for v in services if v['group'] == group and v['kind'] == 'model_appearance_request']
            case.assertEqual([(v['clock'], v['fgm']) for v in voices], [(0., 0x151)])
            case.assertTrue(all(v['native_voice_pointer_store'] and v['native_unavailable_voice_ID_clear'] for v in voices))
            case.assertEqual([(v['clock'], v['engine_joint'], v['variant']) for v in models], [(20., 16, 1), (50., 16, 0)])
    except Exception as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
    result = dict(schema='subzero-own72-read-only-taunt-reference-v1', pass_all=error is None,
        helper_sha256=sha(__file__), native_fixture_sha256=sha(A.__file__), rom_sha256=ROM,
        symbols_sha256=SYMBOLS, capture=str(capture), fighter_id=build['fighter_id'],
        qualified72_manifest_sha256=MANIFEST, actual_resource_sha256=RESOURCE,
        original_route=row, original_first40_event_words=EVENTS, clock_rows=clocks,
        input_rows=inputs, services=services, terminal_requests=requests,
        natural_end_update=clocks[-1]['update'] if clocks else None, error=error,
        current_manifest_before=current_before, current_manifest_after=sha(current),
        source_saved=False, production_changed=False, live_gameplay_verified=False,
        explicit_boundaries=['own qualified112639 native resource/body25 descriptor fixture; no source authoring',
            'audio unavailable-voice NULL, rumble and model appearance requests; no audible/positive-handle claim',
            'earlier SetStatus bookkeeping and next Idle resource playback; real NEW action store executes',
            'successful catch/guard status constructors; native predicates and event parser execute',
            'source/native geometry, terrain, whole-game scheduling and presentation visual quality not claimed'])
    if sha(current) != current_before:
        result['pass_all'] = False
        result['current_manifest_mutated'] = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=result['pass_all'], clocks=len(clocks), inputs=len(inputs), error=error)))
    raise SystemExit(0 if result['pass_all'] else 1)


if __name__ == '__main__':
    main()
