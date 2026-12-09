"""Real particle-bank allocation/relocation with matching compiled CSS code.

ROM DMA/VPK and GObj registration are boundaries. Particle allocation,
registration, File loading and both native heap allocators execute ROM bytes.
"""
import os
import unittest

from tests.blitz_mips import Mips, symbols
from tests.css_native_files import NativePreviewFiles
from tests.test_css_preview_runtime import CssRom

ROM = os.environ.get('CSS_TEST_ROM')
SYMBOLS = os.environ.get('CSS_TEST_SYMBOLS')


class ObservedAllocator(Mips):
    def ordinary(self, pc):
        super().ordinary(pc)
        # Delay slot of the real native overflow check, before its fatal loop.
        if pc == 0x80006D24 and self.r[1] and self.r[7] != 0x800465E8:
            heap = self.r[7]
            raise AssertionError(
                f'native heap overflow ID={self.read(heap)} request={self.r[5]} '
                f'cursor={self.read(heap+12):08X} ceiling={self.read(heap+8):08X}')


@unittest.skipUnless(ROM and SYMBOLS, 'Supply exact CSS ROM and symbols')
class CssParticleHeapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom, cls.labels = CssRom(ROM), symbols(SYMBOLS)

    def fixture(self, screen=0x12):
        import tests.css_native_files as files
        old = files.Mips
        try:
            files.Mips = ObservedAllocator
            return NativePreviewFiles(self.rom, self.labels, screen,
                                      real_particles=True, status_count=120, force_count=7)
        finally:
            files.Mips = old

    def address(self, name):
        return self.labels['CharacterSelect.' + name]

    def assert_banks_are_scene_owned(self, f):
        q = f.cpu
        count = q.read(0x80131A18)
        self.assertTrue(0 < count <= 7, count)
        arenas = []
        for i in range(6):
            hp = q.read(self.address('dynamic_css.heap_slot_0') + i*16)
            arenas.append((q.read(hp+4), q.read(hp+8)))
        for bank in range(count):
            for table in (0x800D6400, 0x800D6420):
                pointer = q.read(table+bank*4)
                self.assertNotEqual(pointer, 0)
                self.assertFalse(any(lo <= pointer < hi for lo, hi in arenas), hex(pointer))

    def test_01_real_cold_preload_on_every_css_and_vs_mode(self):
        for screen in range(0x10, 0x15):
            for mode in (0, 2):
                with self.subTest(screen=screen, mode=mode):
                    f = self.fixture(screen)
                    q = f.cpu
                    q.write(self.labels['VsRemixMenu.vs_mode_flag'], mode)
                    f.initialize()
                    hp = self.address('dynamic_css.heap_struct_0')
                    self.assertEqual(q.read(hp), 65537)
                    self.assertEqual(q.read(hp+12), q.read(hp+8))
                    self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')), 0)
                    self.assert_banks_are_scene_owned(f)

    def test_02_all_preview_kinds_keep_particle_banks_outside_recycled_slots(self):
        f = self.fixture(0x10)
        f.initialize()
        q = f.cpu
        for kind in range(f.fighter_count):
            if kind in (27, 28):
                continue
            with self.subTest(kind=kind):
                q.write(0x8013BA88+8, 0)  # actor destruction is this fixture's boundary
                self.assertNotEqual(f.load(kind, 0), 0)
                self.assert_banks_are_scene_owned(f)
                self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')), 0)
                q.calls.clear()
                q.writes.clear()

    def test_03_scene_reset_clears_match_only_file_override(self):
        f = self.fixture()
        f.initialize()
        q = f.cpu
        q.write(self.labels['TagTeam.load_all_files_.always_load'], 1)
        q.run(self.address('reset_preview_cache_'), limit=50000)
        self.assertEqual(q.read(self.labels['TagTeam.load_all_files_.always_load']), 0)
        self.assertEqual(q.read(self.address('dynamic_css.alt_heap_pointer')), 0)


if __name__ == '__main__':
    unittest.main()
