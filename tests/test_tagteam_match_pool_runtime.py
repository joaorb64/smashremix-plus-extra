"""Root-run compiled Tag Team preflight controls; no emulator or fit acceptance.

Set TAGTEAM_TEST_ROM / TAGTEAM_TEST_SYMBOLS to one fresh matching build.
The new search runs real compiled bytes with native delay slots. These controls
do not claim full stock transitions, File DMA, four-heap capacity or rendering.
"""
import os
from pathlib import Path
import struct
import unittest

from tests.blitz_mips import Mips, Rom, STACK, STOP, symbols
from tests.css_native_files import compiled_fighter_count

ROM_PATH = os.environ.get('TAGTEAM_TEST_ROM')
SYMBOL_PATH = os.environ.get('TAGTEAM_TEST_SYMBOLS')
NONE, PLAYER, GOBJ = 0x1C, 0x81400000, 0x81402000


class TagTeamRom(Rom):
    def __init__(self, path):
        super().__init__(path)
        word = struct.unpack_from('>I', self.data, 0x1040)[0]
        if word >> 16 != 0x3C04:
            raise ValueError('Expected actual extra-segment header')
        self.extra_rom = (word & 0xFFFF) << 16

    def offset(self, address):
        if 0x80400000 <= address < 0x80800000:
            return self.extra_rom + address - 0x80400000
        if 0x80000400 <= address < 0x80084800:
            return address - 0x7FFFF400
        return super().offset(address)


@unittest.skipUnless(ROM_PATH and SYMBOL_PATH, 'Supply exact fresh Tag Team candidate ROM/symbols')
class TagTeamMatchPoolRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom, cls.labels = TagTeamRom(ROM_PATH), symbols(SYMBOL_PATH)
        cls.fighter_count = compiled_fighter_count(cls.labels)
        if 'TagTeam.find_match_heap_' not in cls.labels:
            raise ValueError('Old ROM has no reviewed bounded preflight')

    def slot(self, i):
        return self.labels['CharacterSelect.dynamic_css.heap_slot_0'] + i * 16

    def main_cell(self, char):
        return 0x81200000 + char * 0x40

    def data(self, char):
        return 0x81100000 + char * 0x80

    def fixture(self):
        c = Mips(self.rom)
        c.map(0x80000400, self.rom.data[0x1000:0x81000])
        heap = self.labels['custom_heap']
        c.map(0x80400000, self.rom.block(0x80400000, heap - 0x80400000))
        c.map(0x800A4000, bytes(0x2000))
        c.map(0x80116E10, bytes(0x1000))
        c.map(0x800D62E0, bytes(0x40))
        c.map(0x81100000, bytes(0x10000))
        c.map(0x81200000, bytes(0x10000))
        c.map(PLAYER, bytes(0x3000))
        for char in range(self.fighter_count):
            c.write(0x80116E10 + char * 4, self.data(char))
            for offset in range(0x28, 0x4C, 4):
                c.write(self.data(char) + offset, 0 if offset == 0x38 else self.main_cell(char) + offset - 0x28)
        for i in range(8):
            hp = c.read(self.slot(i))
            floor = 0x80600000 + i * 0x10000
            for off, value in [(4, floor), (8, floor + 0x10000), (12, floor)]:
                c.write(hp + off, value)
            c.write(self.slot(i) + 4, NONE)
            c.write(self.slot(i) + 8, int.from_bytes(bytes([NONE]) * 4, 'big'))
            c.write(self.slot(i) + 12, 0)
        for port in range(4):
            c.write(0x800A4D28 + port * 0x74 + 3, NONE, 1)
        c.write(GOBJ + 0x84, PLAYER)
        return c

    def assign(self, c, slot, char, *, publish=True):
        c.write(self.slot(slot) + 4, char)
        if publish:
            floor = c.read(c.read(self.slot(slot)) + 4)
            c.write(self.main_cell(char), floor)

    def search(self, c, char=10, port=0):
        before = [(start, bytes(data)) for start, data in c.regions if start != STACK - 0x1000]
        c.hi, c.lo = 0x1234ABCD, 0xFEDC9876
        c.r[5] = port
        c.run(self.labels['TagTeam.find_match_heap_'], a0=char, limit=30000)
        self.assertEqual(before, [(start, bytes(data)) for start, data in c.regions if start != STACK - 0x1000])
        self.assertEqual((c.hi, c.lo), (0x1234ABCD, 0xFEDC9876))
        return c.r[2], c.r[3]

    def test_01_bounded_search_and_existing_owned_primary_or_variant(self):
        for slot in range(4):
            for alias in (False, True):
                with self.subTest(slot=slot, alias=alias):
                    c = self.fixture()
                    self.assign(c, slot, 10 if not alias else 11, publish=not alias)
                    if alias:
                        c.write(self.slot(slot) + 8, 10, 1)
                        c.write(self.main_cell(10), c.read(c.read(self.slot(slot)) + 4))
                    self.assertEqual(self.search(c), (slot, 1))
        c = self.fixture()
        self.assertEqual(self.search(c), (0, 0))

    def test_02_virtual_target_can_release_only_the_replaced_port_heap(self):
        c = self.fixture()
        for port in range(4):
            self.assign(c, port, port + 1)
            c.write(0x800A4D28 + port * 0x74 + 3, port + 1, 1)
        for port in range(4):
            self.assertEqual(self.search(c, 10, port), (port, 0))
        self.assertEqual([c.read(0x800A4D28 + p * 0x74 + 3, 1) for p in range(4)], [1, 2, 3, 4])

    def test_03_no_fit_never_reads_uninitialized_or_css_slots_four_to_seven(self):
        c = self.fixture()
        c.write(0x800A4D28 + 0x74 + 3, 1, 1)
        for i in range(4):
            self.assign(c, i, 1, publish=False)
        c.reads.clear()
        self.assertEqual(self.search(c), (0xFFFFFFFF, 0))
        forbidden = set(range(self.slot(4), self.slot(7) + 16))
        self.assertFalse(any(address in forbidden for address in c.reads))
        for i in range(4, 8):
            d = self.fixture()
            self.assign(d, i, 10)
            self.assertEqual(self.search(d), (0xFFFFFFFF, 0))

    def test_04_all_four_variant_alias_bytes_protect_other_ports(self):
        for alias in range(4):
            c = self.fixture()
            c.write(0x800A4D28 + 0x74 + 3, 1, 1)
            for i in range(4):
                self.assign(c, i, 20 + i, publish=False)
                c.write(self.slot(i) + 8 + alias, 1, 1)
            self.assertEqual(self.search(c), (0xFFFFFFFF, 0))

    def test_05_each_actual_cached_file_root_protects_its_arena(self):
        for offset in range(0x28, 0x4C, 4):
            c = self.fixture()
            c.write(0x800A4D28 + 0x74 + 3, 1, 1)
            floor = c.read(c.read(self.slot(0)) + 4)
            for i in range(1, 4):
                c.write(c.read(self.slot(i)) + 4, 0)
            if offset == 0x38:
                c.write(self.data(1) + offset, floor + 0x80)
            else:
                c.write(self.main_cell(1) + offset - 0x28, floor + 0x80)
            self.assertEqual(self.search(c), (0xFFFFFFFF, 0), hex(offset))

    def test_06_file_reclamation_span_is_validated_before_teardown(self):
        for mode in ('valid', 'missing_floor', 'span_too_long', 'foreign_entry', 'zero_files'):
            c = self.fixture()
            for i in range(1, 4):
                c.write(c.read(self.slot(i)) + 4, 0)
            self.assign(c, 0, 20, publish=False)
            floor = c.read(c.read(self.slot(0)) + 4)
            table = self.labels['file_table']
            c.write(0x800D62E0 + 0x18, 2)
            c.write(table, 100); c.write(table + 4, floor if mode != 'missing_floor' else floor + 16)
            c.write(table + 8, 101); c.write(table + 12, floor + 16 if mode != 'foreign_entry' else 0x81700000)
            c.write(self.slot(0) + 12, 0 if mode == 'zero_files' else 3 if mode == 'span_too_long' else 2)
            expected = (0, 0) if mode in ('valid', 'zero_files') else (0xFFFFFFFF, 0)
            self.assertEqual(self.search(c), expected, mode)

    def test_07_no_fit_load_boundary_keeps_actor_roster_hud_cache_and_heaps(self):
        for port in range(4):
            c = self.fixture()
            other = (port + 1) % 4
            c.write(0x800A4D28 + other * 0x74 + 3, 1, 1)
            for i in range(4):
                self.assign(c, i, 1, publish=False)
            sonic = 0x3B  # original Sonic ID, not a discovered extra-fighter ID
            classic = self.labels['Sonic.classic_table']
            c.write(classic + port, 0, 1)
            c.write(STACK + 0xB0, STOP)
            c.r[4], c.r[5] = GOBJ, PLAYER
            c.r[8], c.r[9], c.r[10], c.r[11], c.r[12] = port, sonic, 0, 0, 1
            before = [(start, bytes(data)) for start, data in c.regions if start != STACK - 0x1000]
            c.run(self.labels['TagTeam.load_next_char_._load'], limit=30000)
            self.assertEqual(before, [(start, bytes(data)) for start, data in c.regions if start != STACK - 0x1000])
            self.assertEqual(c.r[4], GOBJ)
            self.assertEqual(c.r[29], STACK + 0xB8)
            self.assertEqual(c.read(classic + port, 1), 0)
            self.assertFalse(c.calls)

    def test_08_invalid_ports_and_fighters_fail_without_pool_mutation(self):
        for port in (4, 7, 0xFFFFFFFF):
            self.assertEqual(self.search(self.fixture(), 10, port), (0xFFFFFFFF, 0))
        for char in (NONE, 0x1B, 255, 0xFFFFFFFF):
            self.assertEqual(self.search(self.fixture(), char, 0), (0xFFFFFFFF, 0))

    def test_09_invalid_allocator_extent_or_cursor_never_becomes_a_slot(self):
        for floor, ceiling, cursor in [(0, 0x80610000, 0),
              (0x80600000, 0x80600000, 0x80600000),
              (0x7FFFF000, 0x80001000, 0x7FFFF000),
              (0x807F0000, 0x80800010, 0x807F0000),
              (0x80600000, 0x80610000, 0x805FFFF0),
              (0x80600000, 0x80610000, 0x80610010)]:
            c = self.fixture()
            for slot in range(4):
                hp = c.read(self.slot(slot))
                c.write(hp + 4, floor); c.write(hp + 8, ceiling); c.write(hp + 12, cursor)
            self.assertEqual(self.search(c), (0xFFFFFFFF, 0), (floor, ceiling, cursor))

    def test_10_initial_load_selection_rejects_css_slot_four_or_five(self):
        # The real initial-load selection boundary after its four-heap setup.
        # No File load/DMA or whole-scene allocation is substituted or claimed.
        for stale in (4, 5):
            for port in range(4):
                c = self.fixture()
                self.assign(c, stale, 10)
                desc = 0x81404000
                c.map(desc, bytes(0x100))
                c.write(desc + 0x22, 0, 1)  # actual HMN player type
                c.write(desc + 0x23, 10, 1)
                c.write(STACK + 4, STOP)
                c.write(STACK + 0x18, desc)
                c.write(0x800D62E0 + 0x18, 2)
                c.r[16] = port
                old_stale = bytes(c.region(self.slot(stale), 16)[0][
                    c.region(self.slot(stale), 16)[1]:c.region(self.slot(stale), 16)[1] + 16])
                c.run(self.labels['TagTeam.use_character_queues_on_load_._set_heap'], limit=30000)
                self.assertEqual(c.read(self.slot(port) + 4), 10)
                self.assertEqual(c.read(self.labels['CharacterSelect.dynamic_css.alt_heap_pointer']), c.read(self.slot(port)))
                self.assertEqual(c.read(self.slot(port) + 12), 2)
                block, offset = c.region(self.slot(stale), 16)
                self.assertEqual(bytes(block[offset:offset + 16]), old_stale)
                self.assertEqual(c.r[29], STACK + 0x30)


if __name__ == '__main__':
    unittest.main()
