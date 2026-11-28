"""Fresh compiled quiet-taunt resource resolver; never a prototype fallback.

Only the captured File/BD/event selection differs from the executed prototype
methods. An unused prospective scratch stream is poisoned, so accidentally
selecting it fails. Real common setters/hooks, parser and body player remain.
"""
import hashlib
import json
import math
from pathlib import Path

from scripts.subzero import native_air_fixture as A
from scripts.subzero import probe_taunt_quiet as Q
from scripts.subzero.taunt_data import NATIVE, SOURCE, WORDS
from scripts.subzero.taunt_stage import outer_guard


class TauntNativeFixture(Q.Case):
    def actor(self, slot, facing=None, action=None):
        if facing is None:
            facing = getattr(self, 'taunt_initial_facing', 1)
        return A.AirNativeFixture.actor(self, slot, facing, action)

    def binding(self, slot, action=None):
        if slot != 'TAUNT':
            return A.AirNativeFixture.binding(self, slot, action)
        self.assertIn(action, (None, 0xBD))
        record = [self.rom.word(self.record(0xBD) + i * 4) for i in range(5)]
        index = record[0] >> 22
        array = self.rom.word(self.struct + 0x64)
        file, command, flags = [self.rom.word(array + index * 12 + i * 4) for i in range(3)]
        self.assertEqual((index, file, command, flags),
            (0xA4, self.files['TAUNT'], self.labels['SubZeroTauntData.taunt'], 1))
        self.assertEqual(record[1:], [0x800D94C4, 0x8014E6A0, 0x800D8BB4, 0x800DDEE8])
        actual_words = [self.rom.word(command + i * 4) for i in range(4)]
        self.assertEqual(actual_words, list(WORDS))
        self.assertNotEqual(command, Q.QUIET)
        binary = bytes(self.table[file].extract('data'))
        self.assertEqual(binary, (self.package / 'animations/TAUNT.bin').read_bytes())
        self.assertEqual(hashlib.sha256(binary).hexdigest(), NATIVE)
        self.assertEqual((self.table[file].tbl, self.table[file].res), (0, None))
        self.binding_rows.append(dict(slot='TAUNT', action=0xBD, index=index,
            file=file, actual_compiled_command=command, native_words=actual_words,
            flags=flags, callbacks=record[1:], actual_captured_File_definition=True,
            native_payload_sha256=NATIVE, prototype_parameter_substitution=False))
        # The qualified loader uses MOTION+command for both native main-file
        # offsets and absolute owned event programs; retain its actual algorithm.
        return dict(slot=slot, action=0xBD, index=index, file=file,
            command=command - A.MOTION, flags=flags, binary=binary,
            actual_compiled_resource_only=True)

    def actor_taunt(self, facing=1, factor=1.):
        self.assertIn(facing, (-1, 1))
        self.assertIn(factor, (.5, 1., 2.))
        self.taunt_initial_facing = facing
        c = super().actor_taunt()
        if factor != 1.:
            c.actual_top_scale = self.actor_size(c, factor)
        c.taunt_size_factor = factor
        self.assertEqual(c.read(A.FP + 0x44), facing & 0xFFFFFFFF)
        self.assertAlmostEqual(c.float_at(A.TOP + 0x34), facing * math.pi / 2, places=5)
        for scale in c.actual_top_scale:
            self.assertAlmostEqual(scale, self.size * factor, places=5)
        # The base prototype's unused private stream must never be selected by
        # this resolver. Poison it rather than retaining a plausible fallback.
        c.map(Q.QUIET, bytes([0xFF]) * 16)
        stamina = self.labels['Stamina.stamina_shield_prevent']
        for address, word in ((0x800D7A60, 0x24180037), (0x800D7A68, 0xAC780034),
                (0x800D7A6C, 0x240C0037), (0x800D7A70, 0xAC6C0034),
                (0x80148CDC, 0x8C590034),
                (0x80148CE0, 0x08000000 | ((stamina >> 2) & 0x03FFFFFF)),
                (stamina + 0x74, 0x53200005), (stamina + 0x78, 0x00001025)):
            self.assertEqual(self.rom.word(address), word)
        self.assertEqual(c.read(A.FP + 0x34), 0)
        c.write(A.FP + 0x34, 55)  # exact measured fighter-construction boundary
        return c

    def enter(self, c):
        super().enter(c)
        command = self.labels['SubZeroTauntData.taunt']
        self.assertEqual(c.read(A.FP + 0x86C), command + 8)
        self.assertEqual(c.read(command), WORDS[0])
        self.assertEqual(c.read(Q.QUIET), 0xFFFFFFFF)
        self.assertAlmostEqual(c.float_at(A.TOP + 0x34), self.taunt_initial_facing * math.pi / 2, places=5)
        for off in (0x40, 0x44, 0x48):
            self.assertAlmostEqual(c.float_at(A.TOP + off), self.size * c.taunt_size_factor, places=5)


def configure(cls, capture):
    capture = Path(capture).resolve()
    build = json.loads((capture / 'build.json').read_text(encoding='utf-8-sig'))
    package = capture / 'source-inputs'
    manifest = json.loads((package / 'export-manifest.json').read_text(encoding='utf-8'))
    if manifest.get('own_original_menus'):
        from scripts.subzero.menu_subject import historical87_view, require_actual_current_source
        view = historical87_view(package)
        require_actual_current_source(view, package)
        # Only the explicit old taunt subject is54/5ea. Actual source07b and
        # current File resources were independently checked by the95 outer.
        manifest = view['manifest']
    if not manifest.get('own_taunt') or len(manifest['animations']) != 54 or manifest['source_blend_sha256'] != SOURCE:
        raise ValueError('Fresh actual compiled87/54 quiet-taunt capture required')
    outer_guard(package)
    A.configure_air(cls, capture)
    cls.taunt = cls.binding(cls(), 'TAUNT')['binary']
    cls.taunt_tracks = Q.decode_tracks(cls.taunt, 26)
    cls.taunt_rows, cls.input_rows, cls.reset_rows, cls.zero_health_rows = [], [], [], []
    cls.size_initial_rows, cls.natural_end_rows = [], []
    cls.actual_new_captured_ROM = dict(path=build['captured_rom'], sha256=build['rom_sha256'],
        symbols=build['symbols'], symbols_sha256=build['symbols_sha256'],
        fighter_id=build['fighter_id'], source_manifest_sha256=build['source_manifest_sha256'])
