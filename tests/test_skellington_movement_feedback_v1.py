"""Matched compiled Skellington callback successor for the movement feedback.

Retains every ordinary runtime case, replacing only three former Up B
expectations. FP fixtures and native status/terrain/particle boundaries remain
explicit. This does not claim a real fighter scheduler, physics trajectory,
GPU rendering, or manual gameplay acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import test_skellington_runtime as OLD

CONFIG = None
GOBJ, FP, TOP = OLD.GOBJ, OLD.PLAYER, OLD.TOP
ORIGIN = 0x184
STAGE = ROOT / 'artifacts/skellington/movement-recovery-private-20261209-v1/movement-recovery-stage.json'
STAGE_SHA = '4be2469954bf90df5e7c530bb225cb38b599e19a78a1718a873a0a34eaa51ded'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@unittest.skipUnless(CONFIG, 'Requires the fresh private movement-feedback capture')
class MovementFeedbackTests(OLD.SkellingtonCompiledTests):
    def start(self, side, *, facing=1, jumps=0):
        cpu = self.fixture(facing=facing)
        changes = self.boundaries(cpu)
        cpu.write(FP + 0x14C, int(side == 'air'))
        cpu.write(FP + 0x148, jumps, 1)
        cpu.float_at(FP + 0x4C, 13.)
        events = dict(flames=[], air_calls=0, falls=[])
        def air(state):
            events['air_calls'] += 1
            state.write(state.r[4] + 0x14C, 1)
        cpu.traps[0x800DEEC8] = air
        cpu.traps[0x800FE9B4] = lambda state: events['flames'].append(
            tuple(state.float_at(state.r[4] + i * 4) for i in range(3)))
        cpu.traps[0x801438F0] = lambda state: events['falls'].append(
            (OLD.word_float(state.r[5]), state.read(state.r[29] + 0x10),
             OLD.word_float(state.read(state.r[29] + 0x14))))
        cpu.run(self.label('USP', 'initial_' + side + '_'), a0=GOBJ)
        return cpu, changes, events

    def frames(self, cpu, clocks):
        for clock in clocks:
            cpu.float_at(GOBJ + 0x78, clock)
            cpu.run(self.label('USP', 'main_'), a0=GOBJ)

    # Same inherited test identity, with the explicitly requested new contract.
    def test_up_special_impulse_fires_once_and_native_flames_follow_timeline(self):
        for side in ('ground', 'air'):
            for facing in (-1, 1):
                with self.subTest(side=side, facing=facing):
                    cpu, _, events = self.start(side, facing=facing)
                    self.frames(cpu, (1, 7, 8, 8, 12, 16, 20, 20, 30))
                    self.assertEqual(cpu.float_at(FP + 0x48), facing * 14. if side == 'air' else 0.)
                    self.assertEqual(cpu.float_at(FP + 0x4C), 85. if side == 'air' else 0.)
                    self.assertEqual(cpu.read(FP + 0x14C), int(side == 'air'))
                    self.assertEqual(events['air_calls'], 0)
                    self.assertEqual(len(events['flames']), 4)
                    self.assertEqual(cpu.read(FP + 0x17C), 4)

    def test_up_special_initial_status_commits_jumps_and_installs_cleanup(self):
        for side, action in (('ground', 0xEB), ('air', 0xEE)):
            for used in (0, 1):
                with self.subTest(side=side, used=used):
                    cpu, changes, _ = self.start(side, jumps=used)
                    self.assertEqual(changes, [(action, 0., 1.)])
                    self.assertEqual(cpu.read(FP + 0x148, 1), 2 if side == 'air' else used)
                    self.assertEqual(cpu.read(FP + ORIGIN), int(side == 'air'))
                    self.assertEqual(cpu.read(FP + 0xA0C), self.label('USP', 'cleanup_'))

    def test_up_special_finishes_helpless_and_lands_with_authored_lag(self):
        for side in ('ground', 'air'):
            cpu, changes, events = self.start(side)
            self.frames(cpu, (38,))
            if side == 'ground':
                self.assertEqual(changes[-1], ('wait/fall',))
                self.assertEqual(events['falls'], [])
            else:
                self.assertEqual(len(events['falls']), 1)
                self.assertAlmostEqual(events['falls'][0][0], .65, places=6)
                self.assertEqual(events['falls'][0][1:], (1, .5))
            cpu.run(self.label('USP', 'land_'), a0=GOBJ)
            self.assertEqual(cpu.read(FP + 0x14C), 0)
            self.assertEqual(changes[-1], (0x3B, 0., .5))

    def test_ground_prelaunch_floor_loss_keeps_origin_and_natural_fall(self):
        for adversarial_action_change in (False, True):
            for facing in (-1, 1):
                with self.subTest(action_change=adversarial_action_change, facing=facing):
                    cpu, changes, events = self.start('ground', facing=facing, jumps=1)
                    self.frames(cpu, (7,))
                    cpu.run(self.label('USP', 'depart_'), a0=GOBJ)
                    self.assertEqual(cpu.read(FP + 0x14C), 1)
                    self.assertEqual(cpu.read(FP + 0x24), 0xEB)
                    # Explicit adversarial control, not a claimed native transition.
                    if adversarial_action_change:
                        cpu.write(FP + 0x24, 0xEE)
                    cpu.float_at(FP + 0x48, -4. * facing)
                    cpu.float_at(FP + 0x4C, -9.)
                    self.frames(cpu, (8, 8, 12, 16, 20, 38))
                    self.assertEqual(cpu.read(FP + ORIGIN), 0)
                    self.assertEqual(cpu.float_at(FP + 0x48), -4. * facing)
                    self.assertEqual(cpu.float_at(FP + 0x4C), -9.)
                    self.assertEqual(cpu.read(FP + 0x148, 1), 1)
                    self.assertEqual(events['air_calls'], 1)  # actual depart_ only
                    self.assertEqual(events['falls'], [])
                    self.assertEqual(changes[-1], ('wait/fall',))

    def test_air_impulse_does_not_repeat_after_velocity_changes(self):
        cpu, _, events = self.start('air')
        self.frames(cpu, (8,))
        self.assertEqual(cpu.float_at(FP + 0x4C), 85.)
        cpu.float_at(FP + 0x4C, 71.)  # declared post-launch-state control
        self.frames(cpu, (8, 12, 16, 20, 30))
        self.assertEqual(cpu.float_at(FP + 0x4C), 71.)
        self.assertEqual(len(events['flames']), 4)

    def test_interruption_clears_only_the_three_owned_motion_flags(self):
        for side in ('ground', 'air'):
            cpu, _, _ = self.start(side, jumps=1)
            self.frames(cpu, (8,))
            cpu.write(FP + 0x180, 7)
            cpu.write(FP + 0x188, 0x6ABC1234)
            used, vx, vy = cpu.read(FP + 0x148, 1), cpu.read(FP + 0x48), cpu.read(FP + 0x4C)
            cpu.run(self.label('USP', 'cleanup_'), a0=GOBJ)
            self.assertEqual([cpu.read(FP + x) for x in (0x17C, 0x180, ORIGIN)], [0, 0, 0])
            self.assertEqual(cpu.read(FP + 0x188), 0x6ABC1234)
            self.assertEqual((cpu.read(FP + 0x148, 1), cpu.read(FP + 0x48), cpu.read(FP + 0x4C)),
                             (used, vx, vy))

    def test_current_kinetics_choose_the_existing_native_physics_services(self):
        cpu, _, _ = self.start('ground')
        calls = []
        cpu.traps[0x800D8BB4] = lambda state: calls.append('ground-friction')
        cpu.traps[0x800D90E0] = lambda state: calls.append('air-drift-gravity')
        cpu.run(self.label('USP', 'physics_'), a0=GOBJ)
        cpu.run(self.label('USP', 'depart_'), a0=GOBJ)
        cpu.run(self.label('USP', 'physics_'), a0=GOBJ)
        self.assertEqual(calls, ['ground-friction', 'air-drift-gravity'])
        self.assertEqual(cpu.read(FP + ORIGIN), 0)

    def test_existing_native_turn_interrupt_preserves_the_origin_latch(self):
        for side in ('ground', 'air'):
            cpu, _, _ = self.start(side)
            # This is the actual unchanged callback bound in both action rows;
            # its normal flag1-zero path must not reinterpret owned flag2.
            self.assertEqual(cpu.read(FP + 0x180), 0)
            cpu.run(0x80160370, a0=GOBJ)
            self.assertEqual(cpu.read(FP + ORIGIN), int(side == 'air'))

    def test_named_compiled_horizontal_attributes_and_unchanged_jump_settings(self):
        main = bytes(self.table[self.rom.word(self.own_struct)].extract('data'))
        at = self.rom.word(self.own_struct + 0x60)
        expected = {0x28: 65., 0x30: 60., 0x50: 25., 0x3C: .9, 0x40: 21.6, 0x58: 3.}
        for offset, value in expected.items():
            self.assertEqual(main[at + offset:at + offset + 4], struct.pack('>f', value))


def main():
    global CONFIG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture = args.capture.resolve()
    if args.output.exists():
        raise FileExistsError('Fresh native feedback report required')
    if sha(STAGE) != STAGE_SHA:
        raise ValueError('Actual private stage authority changed')
    stage = json.loads(STAGE.read_bytes())
    for name, digest in stage['private105_RAW'].items():
        if sha(capture / 'inputs' / name) != digest:
            raise ValueError('Captured feedback input changed: ' + name)
    build = json.loads((capture / 'build.json').read_text(encoding='utf-8-sig'))
    rom, symbols = Path(build['captured_rom']), capture / 'symbols.log'
    if sha(rom).lower() != build['rom_sha256'].lower() or sha(symbols).lower() != build['symbols_sha256'].lower():
        raise ValueError('Actual ROM/symbol identity differs')
    CONFIG = argparse.Namespace(rom=rom, symbols=symbols)
    OLD.CONFIG = CONFIG  # the existing suite's explicit CLI configuration API
    MovementFeedbackTests.__unittest_skip__ = False
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(MovementFeedbackTests)
    planned_ids = [test.id() for test in suite]
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    record = dict(schema='skellington-compiled-movement-feedback-runtime-v1',
        pass_all=bool(result.wasSuccessful() and not result.skipped and result.testsRun == len(planned_ids)),
        tests_run=result.testsRun, actual_planned_ids=planned_ids,
        skipped=[(test.id(), reason) for test, reason in result.skipped],
        failures=[(test.id(), reason) for test, reason in result.failures],
        errors=[(test.id(), reason) for test, reason in result.errors],
        ROM_sha256=sha(rom), symbols_sha256=sha(symbols), actual_private_stage_sha256=STAGE_SHA,
        helper_sha256=sha(Path(__file__)),
        replaced_old_contracts=['ground launch', 'ground jump consumption', 'ground helpless finish'],
        scope='Compiled character callbacks and retained native motion/weapon tests; supplied FP fixtures and explicit status/terrain/particles services',
        true_actor_scheduler_or_terrain_or_GPU_or_gameplay_accepted=False,
        decoded_ground_USP_boot_and_jump_source_visual_review_pending=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + '\n')
    if not record['pass_all']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
