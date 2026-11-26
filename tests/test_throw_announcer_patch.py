"""The generated-source correction must survive appender regeneration."""
from pathlib import Path
import struct
import unittest

from smashremix_extra.smashremix.pokemonannouncer import restore_native_throw_damage

ROOT = Path(__file__).resolve().parents[1]


class ThrowAnnouncerPatchTests(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / 'smashremix/src/PokemonAnnouncer.asm').read_text()

    def test_pinned_hook_restores_the_actual_native_damage_stack_argument(self):
        patched = restore_native_throw_damage(self.source)
        self.assertIn('lw      a2, 0x0050(sp)          // original line 2: stale-adjusted throw damage', patched)
        self.assertEqual(patched.replace('0x0050(sp)          // original line 2: stale-adjusted throw damage',
                                         '0x0010(sp)          // original line 2'), self.source)
        native = ROOT / 'smashremix/roms/ssb.rom'
        if native.exists():
            with native.open('rb') as stream:
                stream.seek(0xC5BE4)
                self.assertEqual(struct.unpack('>II', stream.read(8)), (0x8FA40068, 0x8FA60050))

    def test_already_corrected_hook_is_idempotent(self):
        patched = restore_native_throw_damage(self.source)
        self.assertEqual(restore_native_throw_damage(patched), patched)

    def test_changed_hook_fails_before_silent_runtime_corruption(self):
        changed = self.source.replace('scope throw_hit_announcement_: {', 'scope changed_throw_hook: {')
        with self.assertRaises(ValueError):
            restore_native_throw_damage(changed)


if __name__ == '__main__':
    unittest.main()
