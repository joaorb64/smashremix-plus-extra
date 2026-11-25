"""Execute Gengar's real assembled presentation functions against synthetic RAM.

These tests validate actor isolation, relocated table indexing, visibility and
the renderer's register ABI. They exercise no emulator or complete ROM build;
display-list execution and visual quality remain separate gameplay checks.
"""
import json
import os
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_gengar_flight import (
    Mips, ROOT, PACKAGE, FIGHTER, ATTR, STACK, RETURN, GENGAR_ID,
)


CODE = 0x80400000
UPDATE, RENDER, COSTUME = CODE, CODE + 8, CODE + 16
HEADER, TABLE, DISPLAYS = 0x80600000, 0x80600040, 0x80610000
JOINTS = (1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27)
TONGUE = JOINTS.index(15)
ACTOR2, ATTR2 = 0x80704000, 0x80706000


def display(costume, expression, index):
    return DISPLAYS + ((costume * 4 + expression) * len(JOINTS) + index) * 0x20


class WatchedMips(Mips):
    def __init__(self, patch):
        self.writes, self.reads = [], []
        super().__init__(b"", patch)

    def get(self, address, size=4):
        self.reads.append((address, size))
        return super().get(address, size)

    def put(self, address, value, size=4):
        self.writes.append((address, value & ((1 << (size * 8)) - 1), size))
        super().put(address, value, size)


class GengarPresentationRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Resolve the actual engine constants rather than a second hand-coded
        # action map. Their symbolic scope is reproduced by the tiny fixture.
        actions = (ROOT / "smashremix/src/Action.asm").read_text()
        names = ("Taunt", "DamageHigh1", "Tumble", "ShieldStun", "ShieldBreak", "Sleep", "Jab1", "AttackAirF", "Idle")
        cls.actions = {name: int(re.search(rf"constant {name}\((0x[0-9A-Fa-f]+)\)", actions)[1], 16) for name in names}
        constants = "\n".join(f" constant {name}({value})" for name, value in cls.actions.items())
        with tempfile.TemporaryDirectory(prefix="gengar-presentation-runtime-") as directory:
            directory = Path(directory)
            registers = Path(os.path.relpath(ROOT / "smashremix/assembler/N64.inc", directory)).as_posix()
            presentation = Path(os.path.relpath(PACKAGE / "GengarPresentation.asm", directory)).as_posix()
            fixture = directory / "fixture.asm"
            fixture.write_text(f'''arch n64.cpu
endian msb
include "{registers}"
scope OS {{
 macro align(size) {{
  while (pc() % {{size}}) {{
   db 0
  }}
 }}
}}
scope Character {{
 scope id {{
  constant GENGAR({GENGAR_ID})
 }}
}}
scope Action {{
{constants}
}}
origin 0xC0000
base {CODE}
j Gengar.Presentation.update_
nop
j Gengar.Presentation.render_update_
nop
j Gengar.Presentation.costume_update_
nop
// This is the real CharEnvColor continuation's two-instruction ABI.
scope CharEnvColor {{
 scope override_env_color_ {{
  _return:
  jr t1
  nop
 }}
}}
scope Gengar {{
 include "{presentation}"
}}
''')
            output = directory / "fixture.bin"
            result = subprocess.run([str(ROOT / "smashremix/assembler/bass.exe"), "-o", str(output), str(fixture)], capture_output=True, text=True, timeout=15)
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.patch = output.read_bytes()

    def machine(self):
        m = WatchedMips(self.patch)
        m.put(HEADER, 0x47505231)  # GPR1, matching the actual resource header
        m.put(HEADER + 4, TABLE)
        m.put(HEADER + 8, 1)       # version
        m.put(HEADER + 12, 8)      # costume count
        m.put(HEADER + 16, 4)      # expression count
        m.put(HEADER + 20, 14)     # populated joint count
        m.put(HEADER + 24, 0x14000)  # declared resource size covers all streams
        for costume in range(8):
            for expression in range(4):
                for index in range(len(JOINTS)):
                    field = TABLE + ((costume * 4 + expression) * len(JOINTS) + index) * 4
                    pointer = display(costume, expression, index)
                    m.put(field, pointer)
                    m.put(pointer, 0xDF000000 if index == TONGUE else 0xE7000000)
                    m.put(pointer + 8, 0xE7000000)
        self.actor(m, FIGHTER, ATTR, 0x80500000)
        self.actor(m, ACTOR2, ATTR2, 0x80510000)
        m.writes.clear()
        return m

    def actor(self, m, fighter, attributes, objects):
        m.put(fighter + 8, GENGAR_ID)
        m.put(fighter + 0x10, 0, 1)
        m.put(fighter + 0x24, self.actions["Idle"])
        m.put(fighter + 4, objects + 0x2000)  # owner GObj, animation frame at+78
        m.put(fighter + 0x9C8, attributes)
        m.put(attributes + 0x348, HEADER)
        for index, joint in enumerate(JOINTS):
            dobj, link = objects + index * 0x100, objects + index * 0x100 + 0x80
            m.put(fighter + 0x8E8 + (joint + 4) * 4, dobj)
            m.put(dobj + 0x50, link)
            m.put(link + 4, display(0, 0, index))

    def link(self, m, fighter, index):
        dobj = m.get(fighter + 0x8E8 + (JOINTS[index] + 4) * 4)
        return m.get(dobj + 0x50)

    def installed(self, m, fighter):
        return [m.get(self.link(m, fighter, i) + 4) for i in range(len(JOINTS))]

    def update(self, m, fighter=FIGHTER, costume=None, action=None):
        if costume is not None:
            m.put(fighter + 0x10, costume, 1)
        if action is not None:
            m.put(fighter + 0x24, action)
        m.regs[4], m.regs[31] = fighter, RETURN
        m.writes.clear()
        m.reads.clear()
        m.run(UPDATE)

    def expected(self, costume, expression, tongue_visible=False):
        return [display(costume, expression, i) + (8 if i == TONGUE and tongue_visible else 0) for i in range(len(JOINTS))]

    def test_every_costume_expression_combination_indexes_relocated_table(self):
        for costume in range(8):
            for expression, action in enumerate((self.actions["Idle"], self.actions["Jab1"], self.actions["Taunt"], self.actions["DamageHigh1"])):
                with self.subTest(costume=costume, expression=expression):
                    m = self.machine()
                    self.update(m, costume=costume, action=action)
                    self.assertEqual(self.installed(m, FIGHTER), self.expected(costume, expression))
                    self.assertEqual({address for address, _, _ in m.writes}, {self.link(m, FIGHTER, i) + 4 for i in range(len(JOINTS))})
                    self.assertEqual(len(m.writes), len(JOINTS))

    def test_two_actors_keep_independent_costumes_expressions_and_links(self):
        m = self.machine()
        shared_before = bytes(m.byte(i) for i in range(HEADER, DISPLAYS + 448 * 0x20))
        self.update(m, FIGHTER, 3, self.actions["Taunt"])
        first = self.installed(m, FIGHTER)
        self.assertEqual(first, self.expected(3, 2))
        self.assertEqual(self.installed(m, ACTOR2), self.expected(0, 0))
        self.update(m, ACTOR2, 6, self.actions["DamageHigh1"])
        second = self.installed(m, ACTOR2)
        self.assertEqual(second, self.expected(6, 3))
        self.assertEqual(self.installed(m, FIGHTER), first)
        self.update(m, FIGHTER, 1, self.actions["Idle"])
        self.assertEqual(self.installed(m, FIGHTER), self.expected(1, 0))
        self.assertEqual(self.installed(m, ACTOR2), second)
        self.assertEqual(bytes(m.byte(i) for i in range(HEADER, DISPLAYS + 448 * 0x20)), shared_before)

    def test_missing_or_invalid_resource_and_unrelated_fighters_do_no_writes(self):
        for case in ("null_fighter", "other_character", "null_attributes", "null_header", "header_below_ram", "header_above_ram", "header_negative", "wrong_magic", "unaligned_header", "header_too_near_ram_end"):
            with self.subTest(case=case):
                m = self.machine()
                fighter = FIGHTER
                if case == "null_fighter": fighter = 0
                elif case == "other_character": m.put(FIGHTER + 8, GENGAR_ID + 1)
                elif case == "null_attributes": m.put(FIGHTER + 0x9C8, 0)
                elif case == "null_header": m.put(ATTR + 0x348, 0)
                elif case == "header_below_ram": m.put(ATTR + 0x348, 0x7FFFFFFC)
                elif case == "header_above_ram": m.put(ATTR + 0x348, 0x80800000)
                elif case == "header_negative": m.put(ATTR + 0x348, 0xFFFFFFFF)
                elif case == "wrong_magic": m.put(HEADER, 0x12345678)
                elif case == "unaligned_header": m.put(ATTR + 0x348, HEADER + 1)
                elif case == "header_too_near_ram_end": m.put(ATTR + 0x348, 0x807FFFE4)
                before = self.installed(m, FIGHTER)
                self.update(m, fighter)
                self.assertEqual(m.writes, [])
                # A range guard must avoid even reading the rejected header;
                # silent zero-filled unmapped test RAM must not mask a bad load.
                forbidden = {"null_fighter": 0, "null_attributes": 0x348,
                             "null_header": 0, "header_below_ram": 0x7FFFFFFC,
                             "header_above_ram": 0x80800000,
                             "header_negative": 0xFFFFFFFF,
                             "unaligned_header": HEADER + 1,
                             "header_too_near_ram_end": 0x807FFFE4}.get(case)
                if forbidden is not None:
                    self.assertFalse(any(forbidden <= address < forbidden + 32 for address, _ in m.reads))
                self.assertEqual(self.installed(m, FIGHTER), before)

    def test_declared_resource_cannot_extend_past_rdram(self):
        m = self.machine()
        header = 0x807FFF80
        for offset, value in ((0, 0x47505231), (4, header + 0x40), (8, 1),
                              (12, 8), (16, 4), (20, 14), (24, 0x740)):
            m.put(header + offset, value)
        m.put(ATTR + 0x348, header)
        before = self.installed(m, FIGHTER)
        self.update(m)
        self.assertEqual(m.writes, [])
        self.assertEqual(self.installed(m, FIGHTER), before)

    def test_corrupt_header_version_counts_table_and_size_do_no_actor_writes(self):
        corruptions = ((8, 0), (8, 2), (12, 7), (12, 9), (16, 0), (16, 5),
                       (20, 0), (20, 13), (20, 15), (4, 0), (4, TABLE + 4),
                       (4, TABLE + 1), (24, 0), (24, 0x73F), (24, 0x3FFFC),
                       (24, 0xFFFFFFFF))
        for field, value in corruptions:
            with self.subTest(field=hex(field), value=hex(value)):
                m = self.machine()
                m.put(HEADER + field, value)
                before = self.installed(m, FIGHTER)
                self.update(m)
                self.assertEqual(m.writes, [])
                self.assertEqual(self.installed(m, FIGHTER), before)

    def test_costume_out_of_bounds_falls_back_to_standard(self):
        for costume in (8, 9, 255):
            with self.subTest(costume=costume):
                m = self.machine()
                self.update(m, costume=costume, action=self.actions["Taunt"])
                self.assertEqual(self.installed(m, FIGHTER), self.expected(0, 2))
                self.assertEqual(m.get(FIGHTER + 0x10, 1), costume)

    def test_expression_boundaries_reset_after_hurt_attack_and_flight(self):
        cases = ((0x24, 0), (0x25, 3), (0x39, 3), (0x3A, 0), (0x9A, 0),
                 (0x9B, 3), (0x9D, 0), (0x9E, 3), (0xA5, 3), (0xA6, 0),
                 (0xBC, 0), (0xBD, 2), (0xBE, 1), (0xD2, 1), (0xDB, 1),
                 (0xDC, 0), (0xDD, 0), (0xDE, 1),
                 (0xE6, 1), (0xE7, 1), (0xE9, 1), (0xEA, 1), (0xEF, 1),
                 (0xF0, 0), (0xF4, 0), (0x0A, 0))
        m = self.machine()
        for action, expression in cases:
            with self.subTest(action=hex(action)):
                self.update(m, costume=4, action=action)
                self.assertEqual(self.installed(m, FIGHTER), self.expected(4, expression, action == self.actions["AttackAirF"]))

    def test_fair_reveals_hidden_tongue_and_resets_on_neutral_or_damage(self):
        for next_action, expression in ((0xDE, 1), (0xE1, 1), (0x0A, 0), (0x25, 3)):
            with self.subTest(next_action=hex(next_action)):
                m = self.machine()
                self.assertEqual(self.installed(m, FIGHTER), self.expected(0, 0))
                self.update(m, costume=2, action=self.actions["AttackAirF"])
                self.assertEqual(self.installed(m, FIGHTER), self.expected(2, 1, True))
                # The renderer itself must reveal FAIR. No pre-reveal callback
                # or assumption about a previously installed display is needed.
                link = self.link(m, FIGHTER, TONGUE)
                self.update(m, costume=7, action=self.actions["AttackAirF"])
                self.assertEqual(self.installed(m, FIGHTER), self.expected(7, 1, True))
                self.update(m, action=next_action)
                self.assertEqual(self.installed(m, FIGHTER), self.expected(7, expression))
                self.assertEqual(m.get(m.get(link + 4)), 0xDF000000)

    def test_lick_window_tracks_animation_across_costumes_and_ground_air_states(self):
        m = self.machine()
        obj = m.get(FIGHTER + 4)
        # Include fractional boundaries (hitlag/slowdown) and invalid floats.
        for action in (0xE5, 0xE6):
            for frame in (0, 5.99, 6, 6.25, 12, 19, 25.99, 26, 40, -1, float('inf'), float('nan')):
                with self.subTest(action=hex(action), frame=frame):
                    m.put(obj + 0x78, struct.unpack('>I', struct.pack('>f', frame))[0])
                    self.update(m, costume=3, action=action)
                    self.assertEqual(self.installed(m, FIGHTER), self.expected(3, 1, 6 <= frame < 26))
        m.put(obj + 0x78, 0x41600000)  # frame14
        self.update(m, costume=7, action=0xE5)
        self.assertEqual(self.installed(m, FIGHTER), self.expected(7, 1, True))
        self.update(m, action=0xE6)  # land/takeoff counterpart keeps its window
        self.assertEqual(self.installed(m, FIGHTER), self.expected(7, 1, True))
        self.update(m, action=self.actions['DamageHigh1'])
        self.assertEqual(self.installed(m, FIGHTER), self.expected(7, 3))
        self.update(m, action=0xDE)  # neutral B never reveals a stale lick
        self.assertEqual(self.installed(m, FIGHTER), self.expected(7, 1))

    def test_lick_without_owner_object_stays_hidden(self):
        m = self.machine()
        m.put(FIGHTER + 4, 0)
        self.update(m, action=0xE5)
        self.assertEqual(self.installed(m, FIGHTER), self.expected(0, 1))

    def test_missing_dobjs_links_and_initial_tongue_gfx_are_safe(self):
        m = self.machine()
        first = FIGHTER + 0x8E8 + (JOINTS[0] + 4) * 4
        second = m.get(FIGHTER + 0x8E8 + (JOINTS[1] + 4) * 4)
        m.put(first, 0)
        m.put(second + 0x50, 0)
        m.put(self.link(m, FIGHTER, TONGUE) + 4, 0)
        self.update(m, costume=5, action=self.actions["AttackAirF"])
        self.assertEqual(len(m.writes), len(JOINTS) - 2)
        self.assertEqual(m.get(self.link(m, FIGHTER, TONGUE) + 4), display(5, 1, TONGUE) + 8)
        self.assertTrue(all(address >= 0x80500000 for address, _, _ in m.writes))

    def test_leaf_update_preserves_callee_registers_fpu_hilo_stack_and_ra(self):
        m = self.machine()
        for index in tuple(range(16, 24)) + (28, 30):
            m.regs[index] = 0x54320000 + index
        m.fpu = [0x12340000 + i for i in range(32)]
        m.lo, m.hi = 0x76543210, 0xFEDCBA98
        before, floating = list(m.regs), list(m.fpu)
        self.update(m, costume=7, action=self.actions["Taunt"])
        for index in tuple(range(16, 24)) + (28, 29, 30, 31):
            self.assertEqual(m.regs[index], before[index])
        self.assertEqual(m.fpu, floating)
        self.assertEqual((m.lo, m.hi), (0x76543210, 0xFEDCBA98))

    def test_render_wrapper_restores_full_integer_context_and_real_continuation(self):
        for fighter in (FIGHTER, ACTOR2, 0):
            with self.subTest(fighter=hex(fighter)):
                m = self.machine()
                m.regs = [0] + [0x11110000 + i * 0x101 for i in range(1, 32)]
                m.regs[9], m.regs[29], m.regs[30] = RETURN, STACK, fighter
                m.fpu = [0x98760000 + i for i in range(32)]
                m.lo, m.hi = 0x12345678, 0x87654321
                before, floating = list(m.regs), list(m.fpu)
                m.writes.clear()
                m.run(RENDER)
                self.assertEqual(m.regs, before)
                self.assertEqual(m.fpu, floating)
                self.assertEqual((m.lo, m.hi), (0x12345678, 0x87654321))
                stack_writes = [address for address, _, _ in m.writes if STACK - 0x50 <= address < STACK]
                self.assertEqual(len(stack_writes), 18)
                if fighter:
                    self.assertEqual(self.installed(m, fighter), self.expected(0, 0))
                else:
                    self.assertEqual(len(m.writes), 18)

    def test_costume_tail_wrapper_adapts_v1_to_fighter_pointer(self):
        m = self.machine()
        m.put(ACTOR2 + 0x10, 6, 1)
        m.put(ACTOR2 + 0x24, self.actions["Taunt"])
        m.regs[3], m.regs[4], m.regs[31] = ACTOR2, 2, RETURN
        m.run(COSTUME)
        self.assertEqual(self.installed(m, ACTOR2), self.expected(6, 2))
        self.assertEqual(self.installed(m, FIGHTER), self.expected(0, 0))
        self.assertEqual(m.regs[29], STACK)
        self.assertEqual(m.regs[31], RETURN)

    def test_actual_relocated_resource_drives_every_variant_and_tongue_cleanup(self):
        raw = (PACKAGE / "presentation.bin").read_bytes()
        metadata = json.loads((PACKAGE / "assets/presentation.json").read_text())
        loaded = bytearray(raw)
        # Reconstruct both standard N64 resource relocation chains independently
        # of the asset generator. Internal pointers refer to the selected file6
        # allocation; external geometry pointers refer to canonical character.
        for head, base in ((metadata["internal_head"], HEADER), (metadata["external_head"], 0x80200000)):
            field, visited = head, set()
            while field != 0x3FFFC:
                self.assertNotIn(field, visited)
                visited.add(field)
                word = struct.unpack_from(">I", raw, field)[0]
                next_field, target = (word >> 16) * 4, (word & 0xFFFF) * 4
                struct.pack_into(">I", loaded, field, base + target)
                field = next_field
        m = self.machine()
        m.mem.update({HEADER + i: byte for i, byte in enumerate(loaded)})
        for costume in range(8):
            for expression, action in enumerate((self.actions["Idle"], self.actions["Jab1"], self.actions["Taunt"], self.actions["DamageHigh1"])):
                with self.subTest(costume=costume, expression=expression):
                    self.update(m, costume=costume, action=action)
                    expected = [HEADER + metadata["variants"][f"{costume}:{expression}:{joint}"] for joint in JOINTS]
                    self.assertEqual(self.installed(m, FIGHTER), expected)
        self.update(m, costume=1, action=self.actions["AttackAirF"])
        link = self.link(m, FIGHTER, TONGUE)
        self.assertEqual(m.get(link + 4), HEADER + metadata["variants"]["1:1:15"] + 8)
        self.update(m, costume=7, action=self.actions["AttackAirF"])
        self.assertEqual(m.get(link + 4), HEADER + metadata["variants"]["7:1:15"] + 8)
        self.update(m, action=0xDE)
        self.assertEqual(m.get(link + 4), HEADER + metadata["variants"]["7:1:15"])
        self.assertEqual(m.get(m.get(link + 4)), 0xDF000000)


if __name__ == "__main__":
    unittest.main()
