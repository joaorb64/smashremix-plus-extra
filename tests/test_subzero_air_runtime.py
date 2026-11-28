"""Fresh own53-clip Sub-Zero native bindings, body, phase and cleanup checks."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scripts.subzero.native_air_fixture as fixture
from scripts.subzero.air_data import SLOTS
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.subzero.native_specials import local
from tests.blitz_mips import signed

CONFIG = None
O, FP, TOP, ATTR = fixture.O, fixture.FP, fixture.TOP, fixture.ATTR
NODES, TRS = fixture.NODES, fixture.TRS


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@unittest.skipUnless(CONFIG, 'Requires one fresh own captured --capture')
class SubZeroAirCompiledTests(fixture.AirNativeFixture, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.configure_air(cls, CONFIG.capture)
        cls.load_rows = []
        cls.full_body_rows = []
        cls.explicit_binding_rows = []
        cls.source_sha256 = cls.air['candidate_sha256']

    def setUp(self):
        fixture.verify_new_resident_text(self)
        self.mark = {name: len(getattr(type(self), name)) for name in
            ('load_rows', 'full_body_rows', 'root_rows', 'phase_rows', 'runturn_rows', 'ejection_rows', 'interrupt_rows', 'material_rows', 'sound_rows')}

    def tearDown(self):
        self.case_marks.append(dict(method=self._testMethodName, counts_before=self.mark,
            counts_after={name: len(getattr(type(self), name)) for name in self.mark}))

    def body_check(self, c, slot, tick):
        self.verify_pose(c, slot, tick)
        actual = fixture.actual_body(self, c)
        expected = []
        for joint in self.profile['joints'][:25]:
            matrix = np.asarray(local(unpack_pose(self.body_tracks(slot)[joint['index']].sample(tick))))
            expected.append(matrix if joint['parent'] is None else expected[joint['parent']] @ matrix)
        delta = max(float(np.linalg.norm(
            (points @ actual[i][:3, :3].T + actual[i][:3, 3]) -
            (points @ expected[i][:3, :3].T + expected[i][:3, 3]), axis=1).max()) * self.size
            for i, points in self.clouds.items())
        self.assertLessEqual(delta, .03, 'CPU arithmetic witness; source codec bound remains2')
        row = dict(slot=slot, resource_tick=tick, native_clock=c.float_at(O + 0x78),
                   actual741_packed_FK_error_native=delta)
        self.full_body_rows.append(row)
        return row

    def test_01_actual_eleven_bindings_commands_callbacks_files_and_original43(self):
        if self.manifest.get('own_taunt'):
            from scripts.subzero.taunt_stage import outer_guard
            outer_guard(self.package)
        self.assertEqual((len(self.manifest['files']) + 1, len(self.manifest['animations'])), (95, 59) if self.manifest.get('own_original_menus') else (88, 54) if self.manifest.get('own_source_head_UI') else (87, 54) if self.manifest.get('own_taunt') else (84, 53))
        start = len(self.explicit_binding_rows)
        for slot in SLOTS:
            for action in self.air['motion_tuning'][slot]['native_actions']:
                row = self.binding(slot, action)
                self.explicit_binding_rows.append({k: v for k, v in row.items() if k != 'binary'})
        self.assertEqual(len(self.explicit_binding_rows) - start, 11)
        self.assertEqual(len({r['file'] for r in self.explicit_binding_rows[start:]}), 10)
        for slot, expected in self.air['original_native_clips'].items():
            self.assertEqual(sha(self.package / 'animations' / (slot + '.bin')), expected)
        self.assertEqual(sha(self.package / 'character.bin'), self.air['model_sha256'])

    def test_02_all22_poisoned_initial_loads_actual25_body_and_hidden_topology(self):
        start = len(self.load_rows)
        for slot in SLOTS:
            for action in self.air['motion_tuning'][slot]['native_actions']:
                for facing in (-1, 1):
                    c = self.actor(slot, facing, action)
                    self.body_check(c, slot, 0)
                    hidden = self.ref['routes'][slot]['hidden_roots']
                    parent = self.selected_root(c) if hidden and hidden[0]['engine_joint'] == 2 else TOP
                    self.assertEqual(c.read(NODES + 0x14), parent)
                    self.load_rows.append(dict(slot=slot, action=action, facing=facing,
                        actual_parent=parent, selected_root=self.selected_root(c), actual_body_nodes=25))
        self.assertEqual(len(self.load_rows) - start, 22)

    def test_03_full247_native_body_and106_hidden_root_clocks(self):
        count = 0
        root_start = len(self.root_rows)
        for slot in SLOTS:
            c = self.actor(slot)
            tuning = self.air['motion_tuning'][slot]
            end = tuning['duration_ticks']
            for tick in range(end + 1):
                if tick:
                    self.advance(c)
                self.body_check(c, slot, tick)
                expected = tick % end if tuning['loop'] else tick if tick < end else 0
                self.assertAlmostEqual(c.float_at(O + 0x78), expected, delta=.0001)
                count += 1
        self.assertEqual(count, 247)
        self.assertEqual(len(self.root_rows) - root_start, 106)
        self.assertTrue(any(r['event'] == 'actual_native_SetModelPartID' for r in self.material_rows))
        self.assertTrue(any(r['event'] == 'actual_native_MObj_allocation' for r in self.material_rows))

    def test_04_shared_squat_private4_update_launch_byte_and_both3_4_bridges(self):
        for action, setter in ((0x14, 0x8013F408), (0x15, 0x8013F42C)):
            c = self.actor('JUMP_SQUAT', action=action)
            c.write(FP + 0x1C2, 40, 1); c.write(FP + 0x1C3, 70, 1)
            c.write(FP + 0x14A, 0x5A, 1); c.write(FP + 0x14B, 0xD3, 1)
            c.r[5] = 1; c.run(setter, a0=O, limit=300000)
            self.assertEqual(c.float_at(FP + 0xB1C), 0.)
            for update in range(1, 5):
                self.advance(c)
                clock = c.float_at(O + 0x78)
                c.run(0x8013F2A0, a0=O, limit=300000)
                self.assertEqual(c.read(FP + 0x24), action if update < 4 else 0x16)
                self.phase_rows.append(dict(group='driven_squat_order', action=action,
                    private_update=update, animation_clock_before=clock,
                    status_after=c.read(FP + 0x24), arbitrary_scheduler_cut_not_claimed=True))
            self.assertEqual((c.read(FP + 0x148, 1), c.read(FP + 0x14A, 1), c.read(FP + 0x14B, 1)), (1, 0x5A, 0xD3))
            self.body_check(c, 'JUMP_F', 0)
        for cut in (3, 4):
            for stick, slot in ((40, 'JUMP_F'), (-40, 'JUMP_B')):
                c = self.actor('JUMP_SQUAT')
                for tick in range(cut):
                    self.advance(c)
                before = self.world(c)
                c.write(FP + 0x1C2, stick, 1); c.float_at(FP + 0xB18, 70.)
                c.write(FP + 0xB20, 1); c.write(FP + 0xB24, 0); c.r[5] = 1
                c.run(0x8013F880, a0=O, limit=300000)
                self.assertEqual(c.read(FP + 0x24), self.ref['routes'][slot]['action'])
                after = self.world(c)
                delta = max(float(np.linalg.norm(before[i] - after[i], axis=1).max()) for i in before)
                self.assertLessEqual(delta, .03)
                self.phase_rows.append(dict(group='shared3_4_full741_launch_bridge', source_cut=cut,
                    slot=slot, actual_vertex_delta_native=delta, scheduler_cut_not_claimed=True))

    def test_05_four_jumps_both_facings_real_fall_and_retained_airB_exit_oracle(self):
        start = len(self.ejection_rows)
        for slot in ('JUMP_F', 'JUMP_B', 'AIR_JUMP_F', 'AIR_JUMP_B'):
            for facing in (-1, 1):
                c = self.actor(slot, facing)
                air = slot.startswith('AIR_')
                c.write(FP + 0x14C, int(air)); c.write(FP + 0x148, int(air), 1)
                c.write(FP + 0x14A, 0x5A, 1); c.write(FP + 0x14B, 0xD3, 1)
                c.write(FP + 0x1C2, facing * (40 if slot.endswith('_F') else -40), 1)
                c.float_at(FP + 0xB18, 70.); c.write(FP + 0xB20, 1); c.write(FP + 0xB24, 0)
                c.r[5] = 1; c.run(0x8013FD74 if air else 0x8013F880, a0=O, limit=300000)
                row = self.ref['routes'][slot]; end = self.air['motion_tuning'][slot]['duration_ticks']
                self.assertEqual(c.read(FP + 0x24), row['action'])
                self.assertEqual(c.read(FP + 0x148, 1), c.read(ATTR + 0x64) if air else 1)
                self.assertEqual((c.read(FP + 0x14A, 1), c.read(FP + 0x14B, 1)), (0x5A, 0xD3))
                for tick in range(1, end + 1):
                    self.advance(c)
                    if tick == end:
                        before = self.world(c)
                    c.run(row['callbacks'][0], a0=O, limit=300000)
                    self.assertEqual(c.read(FP + 0x24), row['action'] if tick < end else 0x1B if air else 0x1A)
                self.assertEqual(c.read(FP + 0x8F0), 0)
                self.body_check(c, 'FALL_AERIAL' if air else 'FALL', 0)
                after = self.world(c)
                delta = max(float(np.linalg.norm(before[i] - after[i], axis=1).max()) for i in before)
                expected = self.audit['retained_native_root_terminal_residual']['actual_packed_vertex_native'] if slot == 'AIR_JUMP_B' else next(r['actual_packed_visible_vertex_delta_native'] for r in self.audit['actual_skin_and_composed_mesh_joins'] if r['name'] == slot + '_terminal_actual_mesh_neutral')
                self.assertLessEqual(delta, 2.); self.assertAlmostEqual(delta, expected, delta=.03)
                self.ejection_rows.append(dict(slot=slot, facing=facing, actual741_exit_native=delta,
                    accepted_ejection_oracle_native=expected, unchanged_source_bound=2., CPU_arithmetic_bound=.03,
                    same_retained_root_near_zero_join_is_separate=True, native_requests=c.native_requests.copy()))
        self.assertEqual(len(self.ejection_rows) - start, 8)

    def test_06_actual_full_body_runturn19_flip28_RUN_load_and_native_carrier(self):
        for facing in (-1, 1):
            c = self.actor('RUN_TURN', facing)
            c.run(0x8013F208, a0=O, limit=300000)
            flips = 0
            for tick in range(1, 29):
                self.advance(c)
                flag = c.read(FP + 0x180)
                if tick == 28:
                    before = self.world(c)
                c.run(self.ref['routes']['RUN_TURN']['callbacks'][0], a0=O, limit=300000)
                self.assertEqual(signed(c.read(FP + 0x44)), facing if tick < 19 else -facing)
                if flag:
                    flips += 1; self.assertEqual(tick, 19)
                velocity = None
                if tick < 28:
                    c.run(self.ref['routes']['RUN_TURN']['callbacks'][2], a0=O, limit=300000)
                    velocity = c.float_at(FP + 0x48)
                    oracle = self.root_oracle['RUN_TURN', tick, facing]['actual_velocity_x']
                    self.assertAlmostEqual(velocity, oracle, delta=.004)
                self.runturn_rows.append(dict(facing=facing, tick=tick, flag_before=flag,
                    actual_facing=signed(c.read(FP + 0x44)), actual_velocity_x=velocity,
                    native_physics_executed=tick < 28, nominal_position_not_integrated=True))
            self.assertEqual(flips, 1); self.assertEqual(c.read(FP + 0x24), 0x10)
            self.assertEqual(c.read(FP + 0x8EC), 0)
            self.assertAlmostEqual(c.float_at(TOP + 0x34), -facing * math.pi / 2, delta=1e-6)
            self.body_check(c, 'RUN', 0)
            after = self.world(c)
            delta = max(float(np.linalg.norm(before[i] - after[i], axis=1).max()) for i in before)
            expected = next(r['actual_packed_visible_vertex_delta_native'] for r in self.audit['actual_skin_and_composed_mesh_joins'] if r['name'] == 'RunTurn_terminal_pre_callback_TopN_vs_loaded_RUN0_facing' + str(facing))
            self.assertLessEqual(delta, 2.); self.assertAlmostEqual(delta, expected, delta=.03)
            self.runturn_rows.append(dict(group='full741_RUN_handoff', facing=facing,
                actual741_seam_native=delta, accepted_seam_native=expected, native_run_speed=c.float_at(FP + 0x60)))

    def test_07_real_landing_ground_byte_light12_heavy23_and_idle(self):
        for heavy in (False, True):
            c = self.actor('AIR_JUMP_B')
            c.write(FP + 0x14C, 1); c.write(FP + 0x148, 2, 1)
            c.write(FP + 0x14A, 0x5A, 1); c.write(FP + 0x14B, 0xD3, 1)
            c.write(FP + 0x18C, 0x80000 if heavy else 0)
            c.float_at(FP + 0x4C, -c.float_at(ATTR + 0x60) - 1 if heavy else -1)
            c.run(0x80142D9C, a0=O, limit=300000)
            slot, rate, end = ('LANDING_HEAVY', .5, 22) if heavy else ('LANDING_LIGHT', 1., 11)
            self.assertEqual((c.read(FP + 0x24), c.read(FP + 0x14C), c.read(FP + 0x148, 1)), (0x20 if heavy else 0x1F, 0, 0))
            self.assertEqual((c.read(FP + 0x14A, 1), c.read(FP + 0x14B, 1)), (0x5A, 0xD3))
            self.assertEqual(c.float_at(TOP + 0x78), rate); self.assertEqual(c.read(FP + 0x8F0), 0)
            for game_tick in range(end + 1):
                if game_tick:
                    self.advance(c)
                self.body_check(c, slot, game_tick * rate)
                if game_tick:
                    c.run(0x800D94C4, a0=O, limit=300000)
                self.assertEqual(c.read(FP + 0x24), (0x20 if heavy else 0x1F) if game_tick < end else 0xA)
                self.phase_rows.append(dict(group='real_landing', heavy=heavy,
                    game_tick=game_tick, resource_time=game_tick * rate, native_rate=rate, status_after=c.read(FP + 0x24)))
            self.body_check(c, 'IDLE', 0)

    def test_08_registered_cleanup_real_NEWstatus_order_and_stale_same_kind_main(self):
        # Exact registered old-cast fields are a preparation boundary already
        # established by the preserved lifecycle8 cases; the real native NEW
        # action store and proc_status dispatcher execute here before new air.
        c = self.actor('FALL')
        c.write(FP + 0x24, 0xE5); c.write(FP + 0x17C, 1); c.write(FP + 0x180, 1)
        c.write(FP + 0x184, 0x535A4943); c.write(FP + 0xA0C, self.labels['SubZeroIce.cleanup_'])
        for address, word in ((0x800E6F9C, 0xAE2B0024), (0x800E74B4, 0x8E220A0C), (0x800E74B8, 0x50400005), (0x800E74C0, 0x0040F809), (0x800E74C4, 0x8FA40090), (0x800E74C8, 0xAE200A0C)):
            self.assertEqual(self.rom.word(address), word)
        saved = fixture.snapshot(c)
        try:
            c.r[17] = FP; c.r[11] = 0x19; c.ordinary(0x800E6F9C)
            c.write(c.r[29] + 0x90, O); c.run(0x800E74B4, stop_at=0x800E74D0, limit=300000)
        finally:
            fixture.restore(c, saved)
        self.assertEqual([c.read(FP + off) for off in (0x17C, 0x180, 0x184, 0xA0C)], [0, 0, 0, 0])
        self.load(c, 'AIR_JUMP_B')
        self.body_check(c, 'AIR_JUMP_B', 0)
        for slot in SLOTS:
            c = self.actor(slot)
            before = bytes(c.read(FP + i, 1) for i in range(0xC00))
            for label in ('SubZeroIce.main_', 'SubZeroSpecials.main_'):
                c.run(self.labels[label], a0=O, limit=300000)
                self.assertEqual(bytes(c.read(FP + i, 1) for i in range(0xC00)), before, (slot, label))
            replacement = 0x81600000
            c.map(replacement, before); c.write(O + 0x84, replacement)
            for label in ('SubZeroIce.main_', 'SubZeroSpecials.main_'):
                c.run(self.labels[label], a0=O, limit=300000)
                self.assertEqual(bytes(c.read(replacement + i, 1) for i in range(0xC00)), before)
                self.assertEqual(bytes(c.read(FP + i, 1) for i in range(0xC00)), before)
            self.interrupt_rows.append(dict(slot=slot, same_kind_replacement_and_original_FP_unchanged=True,
                stale_registered_token_not_fabricated_for_late_main=True))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing single resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    global CONFIG
    CONFIG, remaining = parser.parse_known_args()
    if CONFIG.output.exists():
        raise FileExistsError('Preserve each first captured native failure')
    SubZeroAirCompiledTests.__unittest_skip__ = False
    result = unittest.main(argv=[sys.argv[0], *remaining], exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 8 and not result.skipped
    cls = SubZeroAirCompiledTests
    build_path = CONFIG.capture / 'build.json'
    build = json.loads(build_path.read_text(encoding='utf-8-sig')) if build_path.is_file() else {}
    captured_rom = Path(build['captured_rom']) if build.get('captured_rom') else None
    captured_symbols = Path(build['symbols']) if build.get('symbols') else None
    receipt = dict(pass_all=passed, checks=result.testsRun, failures=len(result.failures),
        errors=len(result.errors), skips=len(result.skipped), fixture_sha256=sha(__file__),
        helper_sha256=sha(Path(fixture.__file__)), capture=str(CONFIG.capture),
        source_sha256=getattr(cls, 'source_sha256', None),
        rom_sha256=sha(captured_rom) if captured_rom is not None and captured_rom.is_file() else None,
        symbols_sha256=sha(captured_symbols) if captured_symbols is not None and captured_symbols.is_file() else None,
        bindings=getattr(cls, 'explicit_binding_rows', []), loads=getattr(cls, 'load_rows', []),
        body=getattr(cls, 'full_body_rows', []), roots=getattr(cls, 'root_rows', []),
        phases=getattr(cls, 'phase_rows', []), runturn=getattr(cls, 'runturn_rows', []),
        ejections=getattr(cls, 'ejection_rows', []), interrupts=getattr(cls, 'interrupt_rows', []),
        modelpart_events=getattr(cls, 'material_rows', []), sound_IO=getattr(cls, 'sound_rows', []),
        root_allocations=getattr(cls, 'root_allocation_rows', []), case_marks=getattr(cls, 'case_marks', []),
        explicit_boundaries=['captured actual compiled File/parameter resolution and earlier unrelated status cleanup',
            'bounded DObj/FTParts/XObj creation and graphics cache refresh; real selector/eject/reset/load/player executes',
            'real model-part/Costumes/material parser and initialized bounded native GC pools',
            'exact opcode38 unused result versus separate opcode44 unavailable-voice NULL; real pointer/ID stores, no audible/positive-handle claim',
            'RunTurn native carrier executes; position integration and live terrain not claimed by that scenario',
            'explicitly driven squat/update order, both3/4 bridges; arbitrary scheduler source cut not claimed'],
        live_gameplay_verified=False)
    CONFIG.output.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
