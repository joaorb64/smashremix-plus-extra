"""Unexecuted prospective menu bodies on the qualified255 engine.

Resource selection/DObj allocation are explicit services. Actual screen setter,
Sonic hook, ordinary25 player and NULL dispatch execute. No new compiled File
binding, native graphics cache, camera, VI/GPU or live acceptance is claimed.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from scripts.drmundo import probe_menu_lifecycle as B
from scripts.drmundo.menu_data import MENU
from scripts.drmundo.native_recovery import local
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
import model_files as MF

SOURCE = 'cff058215f0431c0fed95fdcda064ca08d0d57e942867692bf7983c4678cabcf'
AUDIT = 'f28e87f2f90fdfb89be4c5d02bf076965dba5c77cb9791a6dd46570be405a40a'
QUALIFIED = '1929c691381379967a61b9232fc324aa20ee9fd713eaf1c0e052447f1b8470e5'
FULL_VISUAL_SHA256 = '9c81542e91289e542287d473adae9394110d435f3b6853622410f276c42aca0e'  # Must be the actual completed RAW/decoded review.
QUIET = 0x81750000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def worlds(tracks, tick, profile):
    matrices = []
    for joint in profile['joints']:
        matrix = np.asarray(local(unpack_pose(tracks[joint['index']].sample(tick))))
        matrices.append(matrix if joint['parent'] is None else matrices[joint['parent']] @ matrix)
    return matrices


class Case(B.Case):
    def binding(self, slot):
        index = int(slot[5:])
        binary = self.binaries[index]
        return dict(index=index, file=None, command=QUIET, flags=1, binary=binary)

    def fixture(self, index, facing=1):
        cpu = super().fixture(index, facing)
        # FP34 is shield health, not an animation duration. Supply the actual
        # shared constructor55; the header/player owns every menu clock.
        self.assertEqual(self.rom.word(0x800D7A60), 0x24180037)
        self.assertEqual(self.rom.word(0x800D7A68), 0xAC780034)
        cpu.write(B.R.FP + 0x34, 55)
        cpu.map(QUIET, bytes(4))  # Explicit prospective empty END event program.

        def reject_audio(state):
            raise AssertionError('Quiet prospective menu reached a donor audio event')

        cpu.traps[0x800269C0] = reject_audio
        return cpu


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    if FULL_VISUAL_SHA256 is None:
        raise ValueError('Actual complete source/packed movie review is not pinned')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'study-dir', 'output-dir'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    capture, study, output = args.capture.resolve(), args.study_dir.resolve(), args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(pass_all=False, prototype_only=True, rows=[], initializer_rows=[], source_saved=False)
    cpu = None

    def save():
        (output / 'owned-menu-probe.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        qualification, author = read(capture / 'hud-qualification.json'), read(study / 'authoring.json')
        if sha(capture / 'hud-qualification.json') != QUALIFIED or not qualification['all_gates_passed'] or sha(author['candidate']) != SOURCE or sha(study / 'audit-v1/source-native-menu-audit.json') != AUDIT or sha(study / 'root-full-visual-review-v1.json') != FULL_VISUAL_SHA256:
            raise ValueError('Exact qualified own255 and accepted full menu study required')
        source = capture / 'source-inputs'
        baseline = qualification['raw_captured_input_hashes']
        if len(baseline) != 255 or author['baseline255_RAW'] != baseline or any(sha(source / name) != value for name, value in baseline.items()):
            raise ValueError('Actual qualified255 captured RAW inputs differ')
        rom, symbols = capture / 'DrMundo-bonesaw-dosage.z64', capture / 'symbols.log'
        if sha(rom) != qualification['rom_sha256'] or sha(symbols) != qualification['symbols_sha256']:
            raise ValueError('Immutable qualified255 ROM/symbol identity required')
        B.M.CONFIG = SimpleNamespace(rom=rom, symbols=symbols)
        Case.setUpClass = classmethod(B.M.MundoMotionsCompiledTests.setUpClass.__func__)
        Case.setUpClass()
        case = Case()
        case.rom = B.MenuRom(rom)
        for lo, hi, expected in B.CODE_DATA:
            case.assertEqual(hashlib.sha256(case.rom.block(lo, hi - lo)).hexdigest(), expected)
        table = case.rom.word(case.struct + 0x68)
        old = [dict(slot=index, file=case.rom.word(table + index * 12), command=case.rom.word(table + index * 12 + 4), flags=case.rom.word(table + index * 12 + 8)) for index in range(15)]
        protected = case.rom.block(table, 15 * 12)
        case.menu_rows = old
        case.binaries = {0: (source / 'animations/IDLE.bin').read_bytes()}
        specs = {0: dict(duration_ticks=96, loop=True)}
        for slot, spec in MENU.items():
            binary = (study / 'animations' / (slot + '.bin')).read_bytes()
            case.assertEqual(hashlib.sha256(binary).hexdigest(), author['new_animation_reports'][slot]['report']['sha256'])
            for index in spec['slots']:
                case.binaries[index], specs[index] = binary, spec
        case.assertEqual(case.binaries[3], case.binaries[4])
        case.resource_durations = {index: spec['duration_ticks'] for index, spec in specs.items()}
        case.tuning = dict(case.tuning, **{'MENU_' + str(index): dict(action=0x10000 + index) for index in range(6)})
        tracks = {index: decode_tracks(data, 26) for index, data in case.binaries.items()}
        profile = case.profile
        fighter = MF.load(source / 'main.bin', source / 'character.bin', main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'], char_int_head=profile['donor']['character']['table_head'])
        detail = fighter.details['hi']
        geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(joint.index, joint.dl) for joint in detail['joints']])
        case.assertEqual(len(geometry.tris), 5295)
        clouds = {}
        for triangle in geometry.tris:
            for corner in triangle.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        clouds = {index: np.asarray(sorted(points), float) for index, points in clouds.items()}
        for index in range(6):
            spec = specs[index]
            for facing in (-1, 1):
                cpu = case.fixture(index, facing)
                cpu.r[5] = 0x10000 + index
                cpu.run(0x803905CC, a0=B.R.O, limit=250000)
                case.assertEqual((cpu.read(B.R.FP + 0x24), cpu.read(B.R.FP + 0x9D4)), (0x10000 + index, 0))
                result['initializer_rows'].append(dict(slot=index, facing=facing, native_screen_setter_and_Sonic_hook=True, actual25_body=True, supplied_new_resource_and_parameters=True, fixture_shield_health=55))
                rows = []
                end = 3 if index == 4 else spec['duration_ticks'] + 3
                for update in range(end + 1):
                    if update:
                        cpu.run(0x80390584, a0=B.R.O, limit=250000)
                    tick = update % spec['duration_ticks'] if spec['loop'] else min(update, spec['duration_ticks'])
                    local_error = max(abs(cpu.float_at(B.M.NODES + joint * 0x100 + offset) - value) for joint in range(25) for offset, value in zip(B.M.TRS, unpack_pose(tracks[index][joint].sample(tick))))
                    case.assertLessEqual(local_error, .0001)
                    actual, expected = B.M.actual_world(case, cpu), worlds(tracks[index], tick, profile)
                    error = max(float(np.linalg.norm((points @ actual[joint][:3, :3].T + actual[joint][:3, 3]) - (points @ expected[joint][:3, :3].T + expected[joint][:3, 3]), axis=1).max()) * case.size for joint, points in clouds.items())
                    case.assertLessEqual(error, .03)  # Native arithmetic witness; not source2+grid replacement.
                    case.assertEqual((cpu.read(B.R.FP + 0x24), cpu.read(B.R.FP + 0x9D4)), (0x10000 + index, 0))
                    rows.append(dict(update=update, resource_tick=tick, actual_clock=cpu.float_at(B.R.O + 0x78), native25_TRS_error=local_error, actual5295_FK_error_native=error))
                result['rows'].append(dict(slot=index, facing=facing, full_clock=index != 4, exact3_4_alias_bridge=index == 4, loop=spec['loop'], body_rows=rows))
                save()
        case.assertEqual(case.rom.block(table, 15 * 12), protected)
        if any(sha(source / name) != value for name, value in baseline.items()) or sha(author['candidate']) != SOURCE:
            raise ValueError('Read-only prospective menu probe changed inputs')
        result.update(pass_all=True, source_sha256=SOURCE, audit_sha256=AUDIT, full_visual_sha256=FULL_VISUAL_SHA256,
            rom_sha256=sha(rom), symbols_sha256=sha(symbols), qualification_sha256=QUALIFIED,
            readonly_screen_code_and_descriptors=[dict(start=lo, end=hi,
                hex_bytes=case.rom.block(lo, hi - lo).hex(), sha256=expected)
                for lo, hi, expected in B.CODE_DATA],
            actual_Sonic_hook=case.labels['Sonic.handle_select_anim_'],
            original15_rows=old, protected9_rows=old[6:], actual12_initializers=True,
            actual_compiled_new_File_or_menu_array_claimed=False, original_GPU_camera_world_and_audio_output_verified=False,
            boundaries=['Prospective new resource/parameter/DObj allocation are supplied; actual ordinary25 reset/load/player runs',
                'Actual screen setter/Sonic hook and NULL dispatcher execute; finite terminal poses hold',
                'All5295 actual points compare native player FK with the independent packed oracle; source motion2+grid/skin remains separate',
                'No new compiled File/table/GPU/camera/terrain/audio/live acceptance'])
        save()
        print(json.dumps(dict(pass_all=True, initializers=12, families=len(result['rows']))))
    except BaseException:
        result.update(exception=traceback.format_exc(), error_context=None if cpu is None else dict(pc=hex(cpu.pc), ra=hex(cpu.r[31])))
        save()
        raise


if __name__ == '__main__':
    main()

