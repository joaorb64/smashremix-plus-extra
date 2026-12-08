"""Matched compiled Hero fireball controls, retaining the original runtime suite.

Factory/GC/stage/render/audio services retain the original fixture boundaries.
These are callback and resource controls, not collision or GPU acceptance.
"""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
spec = importlib.util.spec_from_file_location('bomberman_original_runtime_fixture', ROOT / 'tests/test_bomberman_runtime.py')
BASE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BASE)


class HeroAudioChecks(BASE.BombermanRuntimeTests):
    __unittest_skip__ = False

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        audio=json.loads(BASE.CONFIG.audio_readback.read_bytes())
        if not audio['passed'] or audio['ROM_sha256']!=hashlib.sha256(BASE.CONFIG.rom.read_bytes()).hexdigest() or not audio['allows_full_nominal_sample']:
            raise ValueError('Matching compiled audio chain and native timer required')
        cls.explosion_sound=int(audio['generated_FGM_id'],16)
        raw = cls.table[cls.bomb_id].extract('data')
        if raw != (BASE.CONFIG.layout.parent / 'bomb.bin').read_bytes():
            raise ValueError('Layout must belong to this exact compiled resource')
        cls.layout = {k: int(v, 0) for k, v in re.findall(r'constant (\w+)\((0x[0-9A-Fa-f]+|\d+)\)', BASE.CONFIG.layout.read_text())}
        if cls.layout['RESOURCE_BYTES'] != len(raw):
            raise ValueError('Matched resource length differs')

    def phase_offsets(self):
        return [self.layout[f'PHASE{i}_DL'] for i in range(6)]

    def bytes_at(self, cpu, address, length):
        return bytes(cpu.read(address + i, 1) for i in range(length))

    def test_fuse_180_updates_independent_of_creator_death_and_blast_retires(self):
        # Same fuse/owner/damage test; the approved specification replaces only
        # particle expectation and three-update retirement with owned visual18.
        c = self.fixture()
        obj, it, node = self.item(c, ground=True)
        fx = self.effects(c)
        c.write(BASE.O + 0x84, 0)
        for _ in range(179):
            c.run(self.label('main_', 'BombermanBomb'), a0=obj)
            self.assertEqual(c.read(it + 0x350), 0)
        c.run(self.label('main_', 'BombermanBomb'), a0=obj)
        self.assertEqual(c.read(it + 0x350), 1)
        self.assertEqual(c.read(it + 8), 0)
        self.assertEqual(c.read(it + 0x378), self.label('blast_main_', 'BombermanBomb'))
        self.assertEqual(c.read(it + 0x110), 12)
        self.assertEqual(c.float_at(it + 0x138), 220.)
        self.assertEqual(c.read(it + 0x158, 1), 2)
        self.assertEqual(c.read(it + 0x154, 1), 1)
        self.assertEqual(fx, [('sound', self.explosion_sound)])
        self.assertEqual(c.read(it + 0x2C0), 18)
        for _ in range(3):
            c.run(self.label('explode_', 'BombermanBomb'), a0=obj)
        self.assertEqual(fx, [('sound', self.explosion_sound)])
        outcomes = []
        for _ in range(18):
            c.run(self.label('blast_main_', 'BombermanBomb'), a0=obj)
            outcomes.append(c.r[2])
        self.assertEqual(outcomes, [0] * 17 + [1])

    def test_owned_phase_boundaries_and_three_update_damage_state(self):
        c = self.fixture()
        obj, it, node = self.item(c)
        fx = self.effects(c)
        c.write(node + 0x54, 0xA7, 1)
        before = self.bytes_at(c, BASE.BOMB, len(self.bomb))
        c.run(self.label('explode_', 'BombermanBomb'), a0=obj)
        rows, counts = [], [0] * 6
        offsets = self.phase_offsets()
        params = self.bytes_at(c, it + 0x110, 0x50)
        for remaining in range(18, 0, -1):
            phase = next(i for i,(first,last) in enumerate(((0,2),(3,7),(8,12),(13,15),(16,16),(17,17))) if first <= 18-remaining <= last)
            self.assertEqual(c.read(it + 0x2C0), remaining)
            self.assertEqual(c.read(node + 0x50), BASE.BOMB + offsets[phase])
            self.assertEqual(c.read(node + 0x54, 1), 0xA5)
            self.assertEqual(c.read(it + 0x10C) != 0, remaining > 15)
            self.assertEqual(self.bytes_at(c, it + 0x110, 0x50), params)
            rows.append(dict(remaining=remaining, phase=phase, attack_state=c.read(it + 0x10C)))
            counts[phase] += 1
            c.run(self.label('blast_main_', 'BombermanBomb'), a0=obj)
            self.assertEqual(c.r[2], int(remaining == 1))
        self.assertEqual(counts, [3, 5, 5, 3, 1, 1])
        self.assertEqual(fx, [('sound', self.explosion_sound)])
        self.assertEqual(self.bytes_at(c, BASE.BOMB, len(self.bomb)), before)
        self.__class__.phase_trace = rows

    def test_visual_helper_rejections_have_no_writes(self):
        for failure in ('gobj', 'it', 'resource', 'attributes', 'phase', 'zero', 'negative', 'overflow', 'dobj'):
            with self.subTest(failure=failure):
                c = self.fixture()
                obj, it, node = self.item(c)
                c.write(it + 0x350, 1)
                c.write(it + 0x2C0, 18)
                if failure == 'it': c.write(obj + 0x84, 0)
                if failure == 'resource': c.write(self.file6_ptr, 0)
                if failure == 'attributes': c.write(it + 0x2D4, BASE.BOMB + 0x44)
                if failure == 'phase': c.write(it + 0x350, 0)
                if failure == 'zero': c.write(it + 0x2C0, 0)
                if failure == 'negative': c.write(it + 0x2C0, 0xFFFFFFFF)
                if failure == 'overflow': c.write(it + 0x2C0, 19)
                if failure == 'dobj': c.write(obj + 0x74, 0)
                before = self.bytes_at(c, obj, 0x900), self.bytes_at(c, BASE.BOMB, len(self.bomb))
                c.run(self.label('set_phase_dl_', 'BombermanBomb'), a0=0 if failure == 'gobj' else obj)
                self.assertEqual(c.r[2], 0)
                self.assertEqual((self.bytes_at(c, obj, 0x900), self.bytes_at(c, BASE.BOMB, len(self.bomb))), before)

    def test_visual_helper_preserves_all_other_flag_bits(self):
        for flags in (0, 1, 2, 3, 0x7F, 0x80, 0xFD, 0xFF):
            c = self.fixture()
            obj, it, node = self.item(c)
            c.write(it + 0x350, 1)
            c.write(it + 0x2C0, 18)
            c.write(node + 0x54, flags, 1)
            c.run(self.label('set_phase_dl_', 'BombermanBomb'), a0=obj)
            self.assertEqual(c.r[2], 1)
            self.assertEqual(c.read(node + 0x54, 1), flags & ~2)
            self.assertEqual(c.r[4], obj)

    def test_interleaved_three_objects_share_immutable_resource(self):
        c = self.fixture()
        fx = self.effects(c)
        objects = [self.item(c, index=i, x=100 * i) for i in range(3)]
        before = self.bytes_at(c, BASE.BOMB, len(self.bomb))
        for obj, _, _ in objects:
            c.run(self.label('explode_', 'BombermanBomb'), a0=obj)
        ages = [0, 5, 11]
        for (obj, it, node), age in zip(objects, ages):
            for _ in range(age):
                c.run(self.label('blast_main_', 'BombermanBomb'), a0=obj)
            self.assertEqual(c.read(it + 0x2C0), 18 - age)
        states = [(c.read(it + 0x2C0), c.read(node + 0x50)) for _, it, node in objects]
        c.run(self.label('blast_main_', 'BombermanBomb'), a0=objects[1][0])
        for i in (0, 2):
            _, it, node = objects[i]
            self.assertEqual((c.read(it + 0x2C0), c.read(node + 0x50)), states[i])
        self.assertEqual(self.bytes_at(c, BASE.BOMB, len(self.bomb)), before)
        self.assertEqual(fx, [('sound', self.explosion_sound)] * 3)

    def test_missing_visual_disarms_or_requests_bounded_retirement(self):
        for initial in (True, False):
            c = self.fixture()
            obj, it, _ = self.item(c)
            fx = self.effects(c)
            if not initial:
                c.run(self.label('explode_', 'BombermanBomb'), a0=obj)
            c.write(obj + 0x74, 0)
            c.run(self.label('explode_' if initial else 'blast_main_', 'BombermanBomb'), a0=obj)
            if initial:
                self.assertEqual(c.read(it + 0x10C), 0)
                self.assertEqual(fx, [])
                # Initial missing-DObj returns true before native refresh.
            self.assertEqual(c.r[2], 1)

    def test_missing_model_main_and_explode_retire_before_native_refresh(self):
        for callback, timer in (('main_', 180), ('main_', 0), ('explode_', 180)):
            c = self.fixture()
            obj, it, _ = self.item(c, timer=timer)
            fx = self.effects(c)
            c.write(obj + 0x74, 0)
            c.write(it + 0x10C, 2)
            state = self.bytes_at(c, it + 0x2C0, 0x98)
            # Make unexpected detonation services visible, without supplying
            # a replacement successful refresh/state/owner implementation.
            calls = []
            for address in (0x8017279C, 0x80172EC8, 0x8017275C):
                c.traps[address] = lambda cpu, address=address: calls.append(address)
            c.run(self.label(callback, 'BombermanBomb'), a0=obj)
            self.assertEqual(c.r[2], 1)
            self.assertEqual(c.read(it + 0x10C), 0)
            self.assertEqual(self.bytes_at(c, it + 0x2C0, 0x98), state)
            self.assertEqual(calls, [])
            self.assertEqual(fx, [])

    def test_valid_detonation_returns_zero_even_if_sound_service_returns_nonzero(self):
        for callback in ('main_', 'explode_'):
            c = self.fixture()
            obj, it, _ = self.item(c, timer=0)
            sound = []
            def sound_service(cpu):
                sound.append(cpu.r[4])
                cpu.r[2] = 0x1234
            c.traps[0x800269C0] = sound_service
            c.run(self.label(callback, 'BombermanBomb'), a0=obj)
            self.assertEqual(c.r[2], 0)
            self.assertEqual(sound, [self.explosion_sound])
            self.assertEqual(c.read(it + 0x2C0), 18)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--symbols', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--layout', type=Path, required=True)
    p.add_argument('--audio-readback', type=Path, required=True)
    config = p.parse_args()
    BASE.CONFIG = config
    for name, method in vars(BASE.BombermanEntryChecks).items():
        if name.startswith('test_'):
            setattr(HeroAudioChecks, name, method)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(HeroAudioChecks))
    report = dict(schema='bomberman-compiled-Hero-audio-fireball-controls-v4', tests=result.testsRun,
                  failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                  passed=result.wasSuccessful(), phase_trace=getattr(HeroAudioChecks, 'phase_trace', None),
                  rom_sha256=hashlib.sha256(config.rom.read_bytes()).hexdigest(),
                  symbols_sha256=hashlib.sha256(config.symbols.read_bytes()).hexdigest(),
                  fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  boundaries=['original factory/GC/stage/status/audio service boundaries',
                              'callback timing; separate native contact receipts cover the real collision dispatcher',
                              'no native display submission or GPU/gameplay acceptance'])
    config.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
