"""Verify Boris neutral-B in a matching assembled ROM, without an emulator.

Run explicitly after export/build with --rom ROM --symbols matching-symbols.log.
Discovery skips artifact-dependent checks. The bounded MIPS runner executes the
compiled move, weapon constructor and native model-form routines; allocation,
rendering and collision/animation services are explicit call boundaries.
These checks do not establish live rendering, collision feel, or animation QA.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.humanoid.animation import decode_tracks
from scripts.humanoid.profile import chain, target
from scripts.boris.weapons import load_weapons, projectile_config
from test_humanoid_runtime import Rom, symbols

CONFIG = None
PACKAGE = ROOT / "extra_characters/Boris"
GOBJ, PLAYER, HAND, PARTS = 0x81000000, 0x81001000, 0x81003000, 0x81003200
ATTR, MODEL_PARTS, HAND_FORMS = 0x81004000, 0x81005000, 0x81005200
MODEL, STACK, STOP = 0x81200000, 0x81301000, 0x8FFFFFFC
NATIVE_SET_PART, NATIVE_RESET_PARTS = 0x800E8C70, 0x800E8ECC
NATIVE_REMOVE_MATERIALS, NATIVE_ADD_MATERIALS = 0x800091F4, 0x800C8CB8
NATIVE_DETAIL, NATIVE_TEXTURE_INIT = 0x800E9198, 0x800E9598
MARKERS = ("GUN_SHOW", "SHOT_1", "SHOT_2", "SHOT_3", "GUN_HIDE")
BULLET_GOBJ, BULLET, BULLET_DOBJ = 0x81006000, 0x81006200, 0x81006700
BULLET_RESOURCE = 0x81400000


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def float_word(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def word_float(value):
    return struct.unpack(">f", struct.pack(">I", value & 0xFFFFFFFF))[0]


def authored_shot_velocity(weapon, ordinal=0, facing=1):
    """Independent expected direction from weapons.json, not compiled vectors."""
    angle = math.radians(weapon["angles_degrees"][ordinal])
    return facing * weapon["speed"] * math.cos(angle), weapon["speed"] * math.sin(angle)


class BattleRom(Rom):
    @staticmethod
    def offset(address):
        # Weapon code lives in the battle overlay, not the earlier native code
        # segment used by the inherited selector helper. Scope the additional
        # mapping to the constructors/lifetime/blaster functions tested here.
        # Verified by OS.patch_start(0xE2B2C, 0x801680EC) in Reflect.asm.
        if (0x80165558 <= address < 0x80168B00
                or 0x80160280 <= address < 0x80160810):
            return address - 0x800855C0
        return Rom.offset(address)


class MipsMemoryFault(AssertionError):
    def __init__(self, pc, address, operation):
        self.pc, self.address = pc, address
        super().__init__(f"{operation} fault at PC {pc:#010x}, address {address:#010x}")


class Mips:
    """Small fail-closed big-endian interpreter for these compiled callbacks.

    Unsupported instructions, unmapped writes, unaligned accesses, unregistered
    engine calls and excessive steps fail. Delay slots and likely branches are
    real; native services are trapped only where a test explicitly registers one.
    """

    def __init__(self, rom):
        self.rom = rom
        self.r = [0] * 32
        self.f = [0] * 32
        self.condition = False
        self.regions = []
        self.traps = {}
        self.calls = []
        self.reads = []
        self.writes = []
        self.pc = 0
        self.r[29] = STACK
        self.map(STACK - 0x1000, bytes(0x1100))

    def map(self, address, data):
        self.regions.append((address, bytearray(data)))

    def region(self, address, length):
        for start, data in reversed(self.regions):
            offset = address - start
            if 0 <= offset <= len(data) - length:
                return data, offset
        return None

    def read(self, address, size=4, *, instruction=False):
        if address % size:
            raise AssertionError(f"Unaligned {size}-byte read at {address:#x}")
        match = self.region(address, size)
        try:
            data = match[0][match[1]:match[1] + size] if match else self.rom.block(address, size)
        except (ValueError, struct.error) as error:
            raise MipsMemoryFault(self.pc, address, "Read") from error
        if len(data) != size:
            raise MipsMemoryFault(self.pc, address, "Read")
        if not instruction:
            self.reads.append(address)
        return int.from_bytes(data, "big")

    def write(self, address, value, size=4):
        if address % size:
            raise AssertionError(f"Unaligned {size}-byte write at {address:#x}")
        match = self.region(address, size)
        if not match:
            raise AssertionError(f"Write outside fixture memory at {address:#x}")
        data, offset = match
        data[offset:offset + size] = (value & ((1 << (size * 8)) - 1)).to_bytes(size, "big")
        self.writes.append((address, size))

    def float_at(self, address, value=None):
        if value is not None:
            self.write(address, float_word(value))
        return word_float(self.read(address))

    def ordinary(self, pc):
        self.pc = pc
        ins = self.read(pc, instruction=True)
        op, rs, rt = ins >> 26, ins >> 21 & 31, ins >> 16 & 31
        rd, sh, fn, imm = ins >> 11 & 31, ins >> 6 & 31, ins & 63, ins & 0xFFFF
        r = self.r
        if op == 0:
            if fn == 0: r[rd] = r[rt] << sh
            elif fn == 2: r[rd] = r[rt] >> sh
            elif fn == 3: r[rd] = signed(r[rt]) >> sh
            elif fn == 4: r[rd] = r[rt] << (r[rs] & 31)
            elif fn == 6: r[rd] = r[rt] >> (r[rs] & 31)
            elif fn in (32, 33): r[rd] = r[rs] + r[rt]
            elif fn in (34, 35): r[rd] = r[rs] - r[rt]
            elif fn == 36: r[rd] = r[rs] & r[rt]
            elif fn == 37: r[rd] = r[rs] | r[rt]
            elif fn == 38: r[rd] = r[rs] ^ r[rt]
            elif fn == 39: r[rd] = ~(r[rs] | r[rt])
            elif fn == 42: r[rd] = int(signed(r[rs]) < signed(r[rt]))
            elif fn == 43: r[rd] = int(r[rs] < r[rt])
            else: raise AssertionError(f"Unsupported SPECIAL {ins:#010x} at {pc:#x}")
        elif op in (8, 9): r[rt] = r[rs] + signed(imm, 16)
        elif op == 10: r[rt] = int(signed(r[rs]) < signed(imm, 16))
        elif op == 11: r[rt] = int(r[rs] < (signed(imm, 16) & 0xFFFFFFFF))
        elif op == 12: r[rt] = r[rs] & imm
        elif op == 13: r[rt] = r[rs] | imm
        elif op == 14: r[rt] = r[rs] ^ imm
        elif op == 15: r[rt] = imm << 16
        elif op in (32, 33, 35, 36, 37, 40, 41, 43, 49, 57):
            address = (r[rs] + signed(imm, 16)) & 0xFFFFFFFF
            size = {32: 1, 36: 1, 40: 1, 33: 2, 37: 2, 41: 2}.get(op, 4)
            if op in (40, 41, 43): self.write(address, r[rt], size)
            elif op == 57: self.write(address, self.f[rt])
            elif op == 49: self.f[rt] = self.read(address)
            else:
                value = self.read(address, size)
                r[rt] = signed(value, size * 8) if op in (32, 33) else value
        elif op == 17:
            if rs == 0: r[rt] = self.f[rd]
            elif rs == 4: self.f[rd] = r[rt]
            elif rs == 20 and fn == 32: self.f[sh] = float_word(float(signed(self.f[rd])))
            elif rs == 16:
                left, right = word_float(self.f[rd]), word_float(self.f[rt])
                if fn == 0: self.f[sh] = float_word(left + right)
                elif fn == 1: self.f[sh] = float_word(left - right)
                elif fn == 2: self.f[sh] = float_word(left * right)
                elif fn == 3: self.f[sh] = float_word(left / right)
                elif fn == 6: self.f[sh] = self.f[rd]
                elif fn == 7: self.f[sh] = float_word(-left)
                elif fn == 13: self.f[sh] = int(math.trunc(left)) & 0xFFFFFFFF
                elif fn == 50: self.condition = left == right
                elif fn == 60: self.condition = left < right
                elif fn == 62: self.condition = left <= right
                else: raise AssertionError(f"Unsupported COP1 {ins:#010x} at {pc:#x}")
            else: raise AssertionError(f"Unsupported COP1 {ins:#010x} at {pc:#x}")
        else: raise AssertionError(f"Unsupported instruction {ins:#010x} at {pc:#x}")
        self.r = [value & 0xFFFFFFFF for value in r]
        self.r[0] = 0

    def run(self, entry, *, a0=None, limit=12000, stop_at=None):
        if a0 is not None:
            self.r[4] = a0
        self.r[31] = STOP
        pc = entry
        for _ in range(limit):
            self.pc = pc
            if pc == STOP or pc == stop_at:
                return
            if pc in self.traps:
                return_to = self.r[31]
                self.calls.append((pc, tuple(self.r[4:8])))
                self.traps[pc](self)
                pc = return_to
                continue
            ins = self.read(pc, instruction=True)
            op, rs, rt, imm = ins >> 26, ins >> 21 & 31, ins >> 16 & 31, ins & 0xFFFF
            if op in (2, 3) or (op == 0 and ins & 63 in (8, 9)):
                destination = (((pc + 4) & 0xF0000000) | (ins & 0x3FFFFFF) << 2
                               if op in (2, 3) else self.r[rs])
                if op == 3: self.r[31] = pc + 8
                elif op == 0 and ins & 63 == 9: self.r[ins >> 11 & 31] = pc + 8
                self.ordinary(pc + 4)
                pc = destination
            elif op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or op == 17 and rs == 8:
                likely = op in (20, 21, 22, 23)
                if op in (4, 20): taken = self.r[rs] == self.r[rt]
                elif op in (5, 21): taken = self.r[rs] != self.r[rt]
                elif op in (6, 22): taken = signed(self.r[rs]) <= 0
                elif op in (7, 23): taken = signed(self.r[rs]) > 0
                elif op == 1:
                    if rt not in (0, 1, 2, 3):
                        raise AssertionError(f"Unsupported REGIMM {ins:#010x}")
                    taken = signed(self.r[rs]) >= 0 if rt & 1 else signed(self.r[rs]) < 0
                    likely = bool(rt & 2)
                else:
                    taken = self.condition if rt & 1 else not self.condition
                    likely = bool(rt & 2)
                if taken or not likely:
                    self.ordinary(pc + 4)
                pc = pc + 4 + signed(imm, 16) * 4 if taken else pc + 8
            else:
                self.ordinary(pc)
                pc += 4
        raise AssertionError(f"MIPS callback at {entry:#x} exceeded {limit} instructions")


def fighter_fixture(rom, labels, model_data, *, form=0, detail=1):
    cpu = Mips(rom)
    cpu.map(GOBJ, bytes(0x8000))
    cpu.map(MODEL, model_data)
    cpu.write(GOBJ + 0x84, PLAYER)
    cpu.write(GOBJ + 0x2C, 0x800F293C)
    cpu.write(PLAYER + 4, GOBJ)
    cpu.write(PLAYER + 0x928, HAND)
    cpu.write(HAND + 0x84, PARTS)
    cpu.write(PLAYER + 0x9C8, ATTR)
    # FTAttributes.modelparts_container and a known right-hand FTModelPartDesc.
    cpu.write(ATTR + 0x328, MODEL_PARTS)
    cpu.write(MODEL_PARTS + (16 - 4) * 4, HAND_FORMS)
    for index in range(3):
        for lod in range(2):
            pointer = HAND_FORMS + (index * 2 + lod) * 20
            cpu.write(pointer, 0x81800000 + index * 0x100 + lod * 0x10)
            cpu.write(pointer + 16, 0, 1)
    cpu.write(PLAYER + 0x994, form, 1)
    cpu.write(PLAYER + 0x995, form, 1)
    cpu.write(HAND + 0x50, 0x81800000 + form * 0x100 + (detail - 1) * 0x10)
    # Verified in native ftParamSetModelPartID / ftParamResetModelPartAll.
    cpu.write(PLAYER + 0xE, detail, 1)
    cpu.float_at(GOBJ + 0x78, 1.0)
    cpu.write(PLAYER + 0x44, 1)
    if "Character.BORIS_character_struct" in labels:
        slot = rom.word(labels["Character.BORIS_character_struct"] + 0x34)
        cpu.map(slot, MODEL.to_bytes(4, "big"))
    cpu.traps[NATIVE_REMOVE_MATERIALS] = lambda state: state.write(state.r[4] + 0x80, 0)
    cpu.traps[NATIVE_ADD_MATERIALS] = lambda state: None
    cpu.traps[NATIVE_TEXTURE_INIT] = lambda state: None
    return cpu


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledNSPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = BattleRom(CONFIG.rom)
        cls.native = BattleRom(CONFIG.native_rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels["Character.BORIS_character_struct"]
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.profile = json.loads((PACKAGE / "profile.json").read_text())
        cls.model_id = cls.rom.word(cls.own_struct + 0xC)
        cls.model = bytes(cls.table[cls.model_id].extract("data"))
        cls.data = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "nsp_data.asm").read_text())}
        firing = cls.labels['BorisWeaponsData.firing_rcp90']
        cls.events = list(struct.iter_unpack('>II',cls.rom.block(firing+8,cls.rom.word(firing+4)*8)))
        cls.weapons = load_weapons()
        cls.weapon_records = []
        for weapon_id, weapon in enumerate(cls.weapons):
            name = weapon["key"]
            address = cls.labels["BorisWeaponsData.weapons"] + weapon_id * 0x50
            block = cls.rom.block(address, 0x50)
            cls.weapon_records.append(dict(
                name=name, address=address, authored=weapon, config=projectile_config(weapon),
                gun=struct.unpack_from(">I", block)[0],
                flash=struct.unpack_from(">I", block, 4)[0],
                muzzle=struct.unpack_from(">3f", block, 8),
                descriptor=struct.unpack_from(">I", block, 0x14)[0],
                speed=struct.unpack_from(">f", block, 0x18)[0],
                lifetime=struct.unpack_from(">I", block, 0x1C)[0],
                flash_duration=struct.unpack_from(">I", block, 0x20)[0],
                sound=struct.unpack_from(">I", block, 0x24)[0],
                vectors=tuple(struct.iter_unpack(">ff", block[0x28:0x40])),
                shot_count=struct.unpack_from(">I", block, 0x40)[0],
                launch_callback=struct.unpack_from(">I", block, 0x44)[0],
                actions=struct.unpack_from('>2H',block,0x48),
                firing_data=struct.unpack_from('>I',block,0x4C)[0]))

    def label(self, name):
        if name == "projectile_struct":
            # Bass symbols contain labels, not the assembly compatibility alias.
            return self.labels["BorisWeaponsData.projectile_rcp90"]
        return self.labels[f"BorisNSP.{name}"]

    def fixture(self, **kwargs):
        cpu = fighter_fixture(self.rom, self.labels, self.model, **kwargs)
        cpu.write(PLAYER + 8, self.own_id)
        return cpu

    def display_tree(self, root):
        from test_humanoid_textures import display_commands
        relocations = set(chain(self.model, self.table[self.model_id].tbl))
        displays, pending = {}, [root]
        while pending:
            display = pending.pop()
            self.assertNotIn(display, displays, "Repeated or recursive display-list call")
            displays[display] = list(display_commands(self.model, display))
            for address, first, _ in displays[display]:
                if first >> 24 == 0xDE:
                    self.assertIn(address + 4, relocations)
                    pending.append(target(self.model, address + 4))
        return displays

    def status_boundaries(self, cpu):
        """Model only documented status-call boundaries, executing real cleanup.

        The actual native reset and the move's cleanup run as machine code.
        Unrelated animation/file loading, physics and shared status bookkeeping
        are outside this harness, and are not presented as a gameplay test.
        """
        changes = []

        def change_status(state):
            gobj, action, frame, speed = state.r[4:8]
            flags = state.read(state.r[29] + 0x10)
            changes.append((action, frame, speed, flags))
            player = state.read(gobj + 0x84)
            state.write(player + 0x24, action)
            if not flags & 0x20 and state.read(player + 0x18C, 1) & 0x10:
                state.run(NATIVE_RESET_PARTS, a0=gobj)
            callback = state.read(player + 0xA0C)
            if callback:
                state.run(callback, a0=gobj)
                state.write(player + 0xA0C, 0)
            state.write(gobj + 0x78, frame)

        def finish(state):
            state.r[5] = 0xE if state.read(PLAYER + 0x14C) else 0xA
            state.r[6], state.r[7] = 0, float_word(1)
            state.write(state.r[29] + 0x10, 0)
            change_status(state)

        cpu.traps[0x800E6F24] = change_status
        cpu.traps[0x800DEE54] = finish
        cpu.traps[0x800DEE98] = lambda state: state.write(state.r[4] + 0x14C, 0)
        cpu.traps[0x800DEEC8] = lambda state: state.write(state.r[4] + 0x14C, 1)
        return changes

    def test_dispatch_actions_and_exact_exported_animations_replace_falcon_punch(self):
        durations = set()
        for action, slot, entry, collision, physics, native_offset in (
                (0xE4, "NSP_GROUND", "initial_ground_", "ground_collision_", 0x800D8BB4, 0x1036AC),
                (0xE5, "NSP_AIR", "initial_air_", "air_collision_", 0x800D90E0, 0x1034FC)):
            with self.subTest(action=hex(action)):
                table_name = "ground_nsp" if action == 0xE4 else "air_nsp"
                dispatch = self.labels[f"Character.{table_name}.table"]
                self.assertEqual(self.rom.word(dispatch + self.own_id * 4), self.label(entry))
                # Native Captain's B-button dispatch and E4/E5 handlers stay intact.
                native_entry = struct.unpack_from(">I", self.native.data, native_offset + 7 * 4)[0]
                self.assertEqual(self.rom.word(dispatch + 7 * 4), native_entry)
                native_action = 0x8012AD7C + (action - 0xDC) * 20
                self.assertEqual(self.rom.block(native_action, 20), self.native.block(native_action, 20))
                own_action = self.labels["Character.BORIS_action_array"] + (action - 0xDC) * 20
                record = self.rom.block(own_action, 20)
                self.assertEqual(struct.unpack_from(">4I", record, 4),
                                 (self.label("main_"), 0, physics, self.label(collision)))
                index = struct.unpack_from(">H", record)[0] >> 6
                self.assertLess(index, self.rom.word(self.own_struct + 0x6C))
                animation, script, flags = struct.unpack(">III", self.rom.block(
                    self.rom.word(self.own_struct + 0x64) + index * 12, 12))
                expected = (PACKAGE / f"animations/{slot}.bin").read_bytes()
                self.assertEqual(bytes(self.table[animation].extract("data")), expected)
                tracks = decode_tracks(expected, len(self.profile["joints"]))
                self.assertEqual(set(tracks), set(range(len(self.profile["joints"]))))
                self.assertTrue(all(not track.loop for track in tracks.values()))
                durations.update(track.duration for track in tracks.values())
                self.assertEqual(flags, 1)
                self.assertEqual(script, self.label("moveset"))
                self.assertEqual(self.rom.word(script), 0, "Inherited Falcon events remain active")
        self.assertEqual(durations, {self.data["DURATION"]})

    def test_marker_table_matches_generated_schedule_and_endpoints(self):
        self.assertEqual([frame for frame, _ in self.events],
                         [self.data[f"{name}_FRAME"] for name in MARKERS])
        self.assertEqual([callback for _, callback in self.events],
                         [self.label(name) for name in
                          ("show_gun_", "fire_", "fire_", "fire_", "hide_gun_")])
        frames = [0, *(frame for frame, _ in self.events), self.data["DURATION"]]
        self.assertTrue(all(left < right for left, right in zip(frames, frames[1:])))

    def test_gun_is_owned_separate_display_and_uses_actual_native_right_hand(self):
        self.assertEqual(self.model, (PACKAGE / "character.bin").read_bytes())
        hand = self.profile["joints"][12]
        self.assertEqual((hand["name"], hand["engine_id"]), ("hand.R", 16))
        self.assertEqual(self.data["HAND_ENGINE_ID"], 16)
        self.assertEqual(self.data["HAND_STRUCT_OFFSET"], 0x928)
        model_slot = self.rom.word(self.own_struct + 0x34)
        file_table = self.labels["Character.BORIS_file_table"]
        self.assertTrue(file_table <= model_slot < file_table + 32)
        gun = self.data["GUN_DISPLAY_OFFSET"]
        self.assertEqual(gun % 8, 0)
        self.assertGreaterEqual(gun, self.profile["donor"]["character"]["bytes"])
        self.assertLess(gun, len(self.model))
        from test_humanoid_textures import display_commands
        relocations = set(chain(self.model, self.table[self.model_id].tbl))
        commands, pending, visited = [], [gun], set()
        while pending:
            display = pending.pop()
            self.assertNotIn(display, visited, "Gun display contains a recursive or duplicated DL call")
            visited.add(display)
            for command in display_commands(self.model, display):
                commands.append(command)
                if command[1] >> 24 == 0xDE:
                    self.assertIn(command[0] + 4, relocations)
                    pending.append(target(self.model, command[0] + 4))
        self.assertTrue(any(first >> 24 in (0x05, 0x06) for _, first, _ in commands),
                        "Gun display has no triangles")
        self.assertTrue(any(first >> 24 == 0xFD for _, first, _ in commands), "Gun texture loads are absent")
        descriptor = self.profile["descriptor"]
        for lod in ("high_offset", "low_offset"):
            pointer = descriptor[lod] + 12 * descriptor["stride_bytes"] + 4
            self.assertNotEqual(target(self.model, pointer), gun, "Gun is visible in the normal skeleton")
        current_main = bytes(self.table[self.rom.word(self.own_struct)].extract("data"))
        for variant in self.profile["visuals"]["model_variants"]:
            if variant["joint"] == 12:
                self.assertNotEqual(target(current_main, variant["field"]), gun)

    def test_flash_variant_adds_shaped_untextured_geometry_to_hand_and_gun(self):
        gun = self.data["GUN_DISPLAY_OFFSET"]
        flash = self.data["GUN_FLASH_DISPLAY_OFFSET"]
        self.assertNotEqual(flash, gun)
        self.assertEqual(flash % 8, 0)
        self.assertGreaterEqual(flash, self.profile["donor"]["character"]["bytes"])
        self.assertLess(flash, len(self.model))
        normal_graph, flash_graph = self.display_tree(gun), self.display_tree(flash)
        # The flash must add a real silhouette while retaining the same normal
        # hand and weapon geometry; a colored billboard can pass setup tests.
        self.assertTrue(set(normal_graph) - {gun} <= set(flash_graph))
        unique_commands = [command for display in set(flash_graph) - set(normal_graph)
                           for command in flash_graph[display]]
        self.assertFalse(any(first >> 24 == 0xFD for _, first, _ in unique_commands),
                         "Flash silhouette must not depend on an opaque particle texture")
        vertices, colors, triangle_count = set(), set(), 0
        relocations = set(chain(self.model, self.table[self.model_id].tbl))
        for address, first, _ in unique_commands:
            opcode = first >> 24
            if opcode == 0x01:
                self.assertIn(address + 4, relocations)
                start = target(self.model, address + 4)
                count = first >> 12 & 0xFF
                self.assertTrue(3 <= count <= 32)
                self.assertLessEqual(start + count * 16, len(self.model))
                for index in range(count):
                    vertex = struct.unpack_from(">hhhHhhBBBB", self.model, start + index * 16)
                    vertices.add(vertex[:3])
                    colors.add(vertex[-4:])
            elif opcode in (0x05, 0x06):
                triangle_count += 1 if opcode == 0x05 else 2
        self.assertGreaterEqual(triangle_count, 6, "Flash is only a quad or simple triangle")
        self.assertGreaterEqual(len(vertices), 8, "Flash lacks a jagged tapered silhouette")
        self.assertGreaterEqual(len(colors), 2, "Flash should have a pale core and warm edges")
        descriptor = self.profile["descriptor"]
        for lod in ("high_offset", "low_offset"):
            pointer = descriptor[lod] + 12 * descriptor["stride_bytes"] + 4
            self.assertNotEqual(target(self.model, pointer), flash)
        current_main = bytes(self.table[self.rom.word(self.own_struct)].extract("data"))
        for variant in self.profile["visuals"]["model_variants"]:
            if variant["joint"] == 12:
                self.assertNotEqual(target(current_main, variant["field"]), flash)

    def test_show_hide_and_forced_reset_execute_native_form_contract_at_both_lods(self):
        for form in range(3):
            for detail in (1, 2):
                with self.subTest(form=form, detail=detail):
                    cpu = self.fixture(form=form, detail=detail)
                    normal = cpu.read(HAND + 0x50)
                    cpu.run(self.label("show_gun_"), a0=GOBJ)
                    self.assertEqual(cpu.read(HAND + 0x50), MODEL + self.data["GUN_DISPLAY_OFFSET"])
                    self.assertEqual(cpu.read(PLAYER + 0x995, 1), 0xFF)
                    self.assertEqual(cpu.read(PLAYER + 0x184), form)
                    self.assertEqual(cpu.read(PLAYER + 0x180), 1)
                    self.assertTrue(cpu.read(PLAYER + 0x18C, 1) & 0x10)
                    self.assertIn(PLAYER + 0x928, cpu.reads)
                    self.assertNotIn(PLAYER + 0x910, cpu.reads)
                    count = len(cpu.calls)
                    cpu.run(self.label("show_gun_"), a0=GOBJ)
                    self.assertEqual(len(cpu.calls), count, "Repeated show churns native materials")
                    cpu.run(self.label("hide_gun_"), a0=GOBJ)
                    self.assertEqual(cpu.read(HAND + 0x50), normal)
                    self.assertEqual(cpu.read(PLAYER + 0x995, 1), form)
                    self.assertEqual(cpu.read(PLAYER + 0x180), 0)
                    cpu.run(self.label("show_gun_"), a0=GOBJ)
                    cpu.run(self.label("muzzle_flash_"), a0=GOBJ)
                    # Native status changes reset model forms before proc_status.
                    cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
                    self.assertEqual(cpu.read(HAND + 0x50), normal)
                    cpu.run(self.label("cleanup_"), a0=GOBJ)
                    self.assertEqual(cpu.read(HAND + 0x50), normal)
                    self.assertEqual([cpu.read(PLAYER + offset) for offset in (0x17C, 0x180, 0x184, 0x188)],
                                     [0, 0, 0, 0])
                    self.assertEqual(cpu.r[29], STACK)

    def test_detail_changes_keep_gun_then_restore_new_lod_and_preserved_exit_cleans_up(self):
        cpu = self.fixture(form=2)
        cpu.run(self.label("show_gun_"), a0=GOBJ)
        cpu.run(self.label("muzzle_flash_"), a0=GOBJ)
        cpu.r[5] = 2
        cpu.run(NATIVE_DETAIL, a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0xE, 1), 2)
        self.assertEqual(cpu.read(HAND + 0x50), MODEL + self.data["GUN_FLASH_DISPLAY_OFFSET"])
        # proc_status alone must also clean up transitions preserving model forms.
        cpu.write(PLAYER + 0x17C, 3)
        cpu.run(self.label("cleanup_"), a0=GOBJ)
        self.assertEqual(cpu.read(HAND + 0x50), 0x81800210)
        self.assertEqual(cpu.read(PLAYER + 0x995, 1), 2)
        self.assertEqual(cpu.read(PLAYER + 0x17C), 0)
        self.assertEqual(cpu.read(PLAYER + 0x188), 0)

    def test_real_native_status_reset_gate_and_status_callback_remove_gun(self):
        # Execute the exact two native ftMainSetStatus blocks, including both
        # branches of PRESERVE_MODELPART. These are engine-contract checks,
        # independent of the status-call boundary used by transition tests.
        for flags in (0, 0x20):
            with self.subTest(preserve_model=bool(flags)):
                cpu = self.fixture(form=1)
                cpu.run(self.label("show_gun_"), a0=GOBJ)
                cpu.run(self.label("muzzle_flash_"), a0=GOBJ)
                cpu.write(PLAYER + 0x17C, 3)
                cpu.write(PLAYER + 0xA0C, self.label("cleanup_"))
                cpu.r[16], cpu.r[17] = flags, PLAYER
                cpu.write(STACK + 0x90, GOBJ)
                cpu.run(0x800E7040, stop_at=0x800E7068)
                self.assertEqual(cpu.read(HAND + 0x50),
                                 MODEL + self.data["GUN_FLASH_DISPLAY_OFFSET"] if flags else 0x81800100)
                cpu.run(0x800E74B4, stop_at=0x800E74CC)
                self.assertEqual(cpu.read(HAND + 0x50), 0x81800100)
                self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                self.assertEqual(cpu.read(PLAYER + 0x17C), 0)
                self.assertEqual(cpu.read(PLAYER + 0x180), 0)
                self.assertEqual(cpu.read(PLAYER + 0x188), 0)

    def test_hidden_previous_hand_and_next_action_hand_form_are_restored_safely(self):
        cpu = self.fixture()
        cpu.write(PLAYER + 0x994, 0xFF, 1)
        cpu.write(PLAYER + 0x995, 0xFF, 1)
        cpu.write(HAND + 0x50, 0)
        cpu.run(self.label("show_gun_"), a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0x184), 0xFFFFFFFF)
        cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
        cpu.run(self.label("cleanup_"), a0=GOBJ)
        self.assertEqual(cpu.read(HAND + 0x50), 0)
        self.assertEqual(cpu.read(PLAYER + 0x995, 1), 0xFF)
        cpu = self.fixture()
        cpu.run(self.label("show_gun_"), a0=GOBJ)
        cpu.r[5], cpu.r[6] = 16, 2
        cpu.run(NATIVE_SET_PART, a0=GOBJ)
        cpu.run(self.label("cleanup_"), a0=GOBJ)
        self.assertEqual(cpu.read(HAND + 0x50), 0x81800200)
        self.assertEqual(cpu.read(PLAYER + 0x995, 1), 2)

    def test_each_event_runs_once_on_repeated_and_skipped_animation_frames(self):
        for frames in (list(range(1, self.data["DURATION"])),
                       [1, self.data["GUN_HIDE_FRAME"]]):
            with self.subTest(frames="regular" if len(frames) > 2 else "skipped"):
                cpu = self.fixture()
                self.status_boundaries(cpu)
                cpu.run(self.label("initial_ground_"), a0=GOBJ)
                shots = []
                cpu.traps[self.label("fire_")] = lambda state: shots.append(
                    (state.read(PLAYER + 0x17C), state.read(PLAYER + 0x180), state.r[5]))
                for frame in frames:
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.run(self.label("main_"), a0=GOBJ)
                    cpu.run(self.label("main_"), a0=GOBJ)
                self.assertEqual(shots, [(2, 1, 0), (3, 1, 1), (4, 1, 2)])
                self.assertEqual(cpu.read(PLAYER + 0x17C), 5)
                self.assertEqual(cpu.read(PLAYER + 0x180), 0)
                self.assertEqual(cpu.read(HAND + 0x50), 0x81800000)

    def test_ground_air_transitions_preserve_frame_cursor_and_no_duplicate_shots(self):
        cpu = self.fixture()
        changes = self.status_boundaries(cpu)
        cpu.run(self.label("initial_ground_"), a0=GOBJ)
        self.assertEqual(changes[-1][:3], (0xE4, 0, float_word(1)))
        self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label("cleanup_"))
        shots = []

        def fire(state):
            shots.append(state.read(PLAYER + 0x17C))
            state.run(self.label("muzzle_flash_"), a0=GOBJ)

        cpu.traps[self.label("fire_")] = fire
        for event_index, transition, action, kinetic in (
                (1, "air_transition_", 0xE5, 1), (2, "ground_transition_", 0xE4, 0)):
            frame = self.events[event_index][0]
            cpu.float_at(GOBJ + 0x78, frame)
            cpu.run(self.label("main_"), a0=GOBJ)
            cursor = cpu.read(PLAYER + 0x17C)
            expiration = cpu.read(PLAYER + 0x188)
            self.assertEqual(word_float(expiration), frame + 3)
            # Transition partway through the flash; restarting it at the new
            # action would incorrectly extend the deadline by 1.25 ticks.
            transition_frame = frame + 1.25
            cpu.float_at(GOBJ + 0x78, transition_frame)
            cpu.run(self.label("main_"), a0=GOBJ)
            cpu.run(self.label(transition), a0=GOBJ)
            self.assertEqual(changes[-1][:3], (action, float_word(transition_frame), float_word(1)))
            self.assertEqual(cpu.read(PLAYER + 0x14C), kinetic)
            self.assertEqual(cpu.read(PLAYER + 0x17C), cursor)
            self.assertEqual(cpu.read(PLAYER + 0x180), 1)
            self.assertEqual(cpu.read(HAND + 0x50), MODEL + self.data["GUN_FLASH_DISPLAY_OFFSET"])
            self.assertEqual(cpu.read(PLAYER + 0x188), expiration)
            self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label("cleanup_"))
            cpu.run(self.label("main_"), a0=GOBJ)
        cpu.float_at(GOBJ + 0x78, self.data["GUN_HIDE_FRAME"])
        cpu.run(self.label("main_"), a0=GOBJ)
        self.assertEqual(shots, [2, 3, 4])
        cpu.run(self.label("air_transition_"), a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0x17C), 5)
        self.assertEqual(cpu.read(PLAYER + 0x180), 0)
        self.assertEqual(cpu.read(PLAYER + 0x188), 0)
        for frame in (self.data["DURATION"], -1):
            cpu.float_at(GOBJ + 0x78, frame)
            cpu.run(self.label("main_"), a0=GOBJ)
        self.assertEqual(shots, [2, 3, 4])
        self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)

    def test_flash_duration_follows_animation_phase_on_repeated_and_skipped_samples(self):
        for next_frame in (self.data["SHOT_3_FRAME"] + 3,
                           self.data["SHOT_3_FRAME"] + 5.75):
            with self.subTest(expiration_sample=next_frame):
                cpu = self.fixture()
                self.status_boundaries(cpu)
                cpu.write(PLAYER + 0x188, 0xDEADBEEF)
                cpu.run(self.label("initial_ground_"), a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                shots = []

                def fire(state):
                    shots.append(state.float_at(GOBJ + 0x78))
                    state.run(self.label("muzzle_flash_"), a0=GOBJ)

                cpu.traps[self.label("fire_")] = fire
                # Fast bursts overlap their flashes. Each new shot extends
                # the window once; repeated samples do not extend it again.
                shot_ticks = [self.data[f'SHOT_{i}_FRAME'] for i in (1,2,3)]
                for tick in shot_ticks:
                    cpu.float_at(GOBJ + 0x78,tick)
                    cpu.run(self.label('main_'),a0=GOBJ)
                    cpu.run(self.label('main_'),a0=GOBJ)
                    self.assertEqual(cpu.float_at(PLAYER+0x188),tick+3)
                shot = shot_ticks[-1]
                self.assertEqual(cpu.float_at(PLAYER + 0x188), shot + 3)
                for frame in (shot, shot, shot + 1, shot + 2.75):
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.run(self.label("main_"), a0=GOBJ)
                    self.assertEqual(cpu.read(HAND + 0x50), MODEL + self.data["GUN_FLASH_DISPLAY_OFFSET"])
                    self.assertEqual(cpu.float_at(PLAYER + 0x188), shot + 3)
                cpu.float_at(GOBJ + 0x78, next_frame)
                # Isolate expiry from the independent GUN_HIDE model reset.
                cpu.run(self.label("update_flash_"), a0=GOBJ)
                self.assertEqual(cpu.read(HAND + 0x50), MODEL + self.data["GUN_DISPLAY_OFFSET"])
                self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                self.assertEqual(shots,shot_ticks)
                cpu.run(self.label("hide_gun_"), a0=GOBJ)
                normal = cpu.read(HAND + 0x50)
                cpu.run(self.label("muzzle_flash_"), a0=GOBJ)
                self.assertEqual(cpu.read(HAND + 0x50), normal)
                self.assertEqual(cpu.read(PLAYER + 0x188), 0)

    def test_collision_wrappers_dispatch_correct_ground_air_transition(self):
        for wrapper, native, transition in (
                ("ground_collision_", 0x800DDDDC, "air_transition_"),
                ("air_collision_", 0x800DE6E4, "ground_transition_")):
            cpu = self.fixture()
            arguments = []
            cpu.traps[native] = lambda state: arguments.append(tuple(state.r[4:6]))
            cpu.run(self.label(wrapper), a0=GOBJ)
            self.assertEqual(arguments, [(GOBJ, self.label(transition))])

    def test_bullet_resource_flags_callbacks_and_tag_team_preload_are_owned(self):
        bullet_id = self.rom.word(self.own_struct + 0x14)
        self.assertNotIn(bullet_id, (0, 0xD2, self.model_id))
        entry = self.table[bullet_id]
        bullet = bytes(entry.extract("data"))
        self.assertEqual(bullet, (PACKAGE / "bullet.bin").read_bytes())
        self.assertEqual((entry.tbl, entry.res), (0, None))  # SSBtbl decodes native 0xFFFF sentinel.
        self.assertEqual(bytes(entry.idx), b"")
        pointers = chain(bullet, 0)
        attribute_fields = {index * 64 for index in range(len(self.weapons))}
        geometry_displays = {target(bullet, field) for field in attribute_fields}
        self.assertEqual(len(pointers), len(self.weapons) + len(geometry_displays),
                         "Every WPAttributes and each distinct visual's vertices need relocations")
        self.assertTrue(attribute_fields <= set(pointers))
        self.assertEqual(pointers[0], 0)
        for pointer in pointers:
            self.assertLess(target(bullet, pointer), len(bullet))
        size_angle, damage_word, flags, knockback_word = struct.unpack_from(">4I", bullet, 0x24)
        self.assertEqual(size_angle >> 16, 50)
        self.assertEqual((size_angle >> 6) & 0x3FF, 361)
        self.assertEqual((damage_word >> 14) & 255, self.weapons[0]['damage'])
        self.assertEqual((damage_word >> 10) & 15, 0)
        self.assertEqual(flags & 0x3C, 0x14, "Bullet must shield/reflect, not hop/absorb")
        self.assertEqual((flags >> 22) & 3, 1, "One collision volume per bullet")
        self.assertEqual((knockback_word >> 21) & 0x3FF, 10)
        descriptor = struct.unpack(">16I", self.rom.block(self.label("projectile_struct"), 64))
        self.assertEqual(descriptor[2], self.rom.word(self.own_struct + 0x3C))
        slot = descriptor[2]
        own_files = self.labels["Character.BORIS_file_table"]
        self.assertTrue(own_files <= slot < own_files + 32)
        self.assertEqual(descriptor[3], 0)
        self.assertEqual(descriptor[5:11], (self.label("projectile_main_"),
                         self.label("projectile_stage_"), *([self.label("projectile_hit_")] * 4)))
        self.assertEqual(descriptor[11:13], (0x80168A14, 0))
        head = self.rom.word(self.labels["TagTeam.preload_map"] + self.own_id * 4)
        self.assertNotEqual(head, 0)
        preloads = []
        for index in range(16):
            value = int.from_bytes(self.rom.block(head + index * 2, 2), "big")
            if value == 0:
                break
            preloads.append(value)
        else:
            self.fail("Boris preload list has no bounded terminator")
        self.assertEqual(preloads, [self.rom.word(self.own_struct + 4), bullet_id,
                                   self.rom.word(self.own_struct + 0x1C),
                                   self.rom.word(self.own_struct + 0x18)])

    def projectile_fixture(self):
        cpu = self.fixture()
        cpu.write(BULLET_GOBJ + 0x84, BULLET)
        cpu.write(BULLET_GOBJ + 0x74, BULLET_DOBJ)
        cpu.write(BULLET + 8, GOBJ)
        cpu.write(BULLET + 0xC, 1)
        cpu.write(BULLET + 0x18, 1)
        cpu.write(PLAYER + 0x850, 0x81006800)
        cpu.write(0x81006802, 0, 2)
        cpu.traps[0x8001863C] = lambda state: state.f.__setitem__(
            0, float_word(math.atan2(word_float(state.f[12]), word_float(state.f[14]))))
        # The real rocket launch callback executes; native particle allocation
        # is an explicit boundary, independent of weapon-pool allocation.
        cpu.smoke_calls = []
        def smoke(state):
            cpu.smoke_calls.append(tuple(state.float_at(state.r[4] + i * 4) for i in range(3)))
            state.r[2] = 0
        cpu.traps[0x800FF590] = smoke
        return cpu

    def main_dependency_closure(self):
        """The ordinary fighter loader loads main's transitive dependencies.

        Listing a special file ID in FTData or in Tag Team preloads does not
        make it resident in an ordinary match. SetupFilesKind only looks it up.
        """
        pending, loaded = [self.rom.word(self.own_struct)], set()
        while pending:
            file_id = pending.pop()
            if file_id in loaded:
                continue
            loaded.add(file_id)
            if len(loaded) > 1024:
                raise AssertionError("Unbounded fighter resource dependency graph")
            dependencies = bytes(self.table[file_id].idx)
            self.assertEqual(len(dependencies) % 2, 0)
            pending.extend(value for value, in struct.iter_unpack(">H", dependencies))
        return loaded

    def constructor_fixture(self, *, omit_bullet=False):
        """Run native file-slot setup, then leave the real constructor callable.

        Native resource lookup is backed by the compiled main dependency
        closure. Only generic heap/object/render/collision services are trapped;
        WPDesc, WPAttributes, ownership, flag decoding and callback installation
        execute from actual ROM bytes, including Remix's constructor hooks.
        """
        cpu = self.projectile_fixture()
        cpu.map(self.own_struct, self.rom.block(self.own_struct, 0x80))
        file_table = self.labels["Character.BORIS_file_table"]
        cpu.map(file_table, bytes(32))
        bullet_id = self.rom.word(self.own_struct + 0x14)
        reachable = self.main_dependency_closure()
        if omit_bullet:
            reachable.discard(bullet_id)
        resident = {file_id: 0x82000000 + file_id * 0x1000 for file_id in reachable}
        if self.model_id in reachable:
            resident[self.model_id] = MODEL
        if bullet_id in reachable:
            resident[bullet_id] = BULLET_RESOURCE
        entry = self.table[bullet_id]
        raw = bytes(entry.extract("data"))
        relocated = bytearray(raw)
        for pointer in chain(raw, entry.tbl):
            struct.pack_into(">I", relocated, pointer, BULLET_RESOURCE + target(raw, pointer))
        cpu.map(BULLET_RESOURCE, relocated)
        cpu.traps[0x800CD678] = lambda state: state.r.__setitem__(2, resident.get(state.r[4], 0))
        # SetupFilesKind can also initialize character particle scripts. They
        # are unrelated to weapon resource residency, and have their own tests.
        particle_pointer = self.rom.word(self.own_struct + 0x4C)
        if particle_pointer:
            cpu.map(particle_pointer, bytes(4))
        cpu.traps[0x801159B0] = lambda state: state.r.__setitem__(2, 0)
        cpu.run(0x800D7710, a0=self.own_id)
        cpu.resident_files = resident
        cpu.bullet_resource = (BULLET_RESOURCE, BULLET_RESOURCE + len(raw))
        cpu.render_calls = []
        # Native wpManagerGetNextStructAlloc consumes this free-list entry.
        cpu.map(0x8018CFF0, struct.pack(">4I", BULLET, 0, 1, 0))
        cpu.map(0x80131398, bytes(4))
        cpu.write(BULLET, 0)
        cpu.traps[0x80009968] = lambda state: state.r.__setitem__(2, BULLET_GOBJ)
        cpu.traps[0x800EA470] = lambda state: state.f.__setitem__(0, float_word(1))
        cpu.traps[0x800EA5BC] = lambda state: state.r.__setitem__(2, 0)
        cpu.traps[0x800EA74C] = lambda state: state.r.__setitem__(2, 0)

        def add_dobj(state):
            self.assertEqual(state.r[4], BULLET_GOBJ)
            low, high = state.bullet_resource
            self.assertTrue(low <= state.r[5] < high, "Direct display must live in loaded bullet resource")
            self.assertEqual(state.read(state.r[5]) >> 24, 0xE7,
                             "Direct-display constructor received a DObjDesc instead of Gfx")
            state.write(BULLET_GOBJ + 0x74, BULLET_DOBJ)
            state.write(BULLET_DOBJ + 0x50, state.r[5])
            state.r[2] = BULLET_DOBJ
            state.render_calls.append("direct")

        def add_descriptor_dobjs(state):
            self.assertEqual(state.r[4], BULLET_GOBJ)
            low, high = state.bullet_resource
            pointer = state.r[5]
            self.assertTrue(low <= pointer <= high - 48)
            self.assertEqual(state.read(pointer), 0, "DObjDesc must begin with a valid joint ID")
            display = state.read(pointer + 4)
            self.assertTrue(low <= display < high)
            self.assertEqual(state.read(display) >> 24, 0xE7)
            self.assertEqual(state.read(pointer + 44), 18, "DObjDesc array must terminate")
            for index in range(3):
                self.assertEqual(state.float_at(pointer + 32 + index * 4), 1)
            state.write(BULLET_GOBJ + 0x74, BULLET_DOBJ)
            state.write(BULLET_DOBJ + 0x50, display)
            state.render_calls.append("dobjdesc")

        cpu.traps[0x800092D0] = add_dobj
        cpu.traps[0x8000F590] = add_descriptor_dobjs
        cpu.traps[0x800C89BC] = lambda state: None
        cpu.traps[0x80009DF4] = lambda state: None
        cpu.traps[0x80008188] = lambda state: None
        cpu.traps[0x800DF09C] = lambda state: None
        cpu.traps[0x80165F60] = lambda state: None

        def unexpected_materials(state):
            self.fail("Untextured bullet unexpectedly requested material or animation construction")

        cpu.traps[0x8000F8F4] = unexpected_materials
        cpu.traps[0x8000BED8] = unexpected_materials
        return cpu

    def test_firing_transforms_actual_muzzle_and_sets_owned_bounded_bullet_both_facings(self):
        muzzle = self.labels["BorisNSPData.muzzle_offset"]
        expected_offset = struct.unpack(">3f", self.rom.block(muzzle, 12))
        for facing in (-1, 1):
            for exhausted in (False, True):
                with self.subTest(facing=facing, exhausted=exhausted):
                    cpu = self.projectile_fixture()
                    cpu.write(BULLET + 0x18, facing)
                    cpu.write(PLAYER + 0x44, facing)
                    cpu.write(PLAYER + 0x84C, 0x817ABCDE)
                    cpu.write(PLAYER + 0x190, 0x5A, 1)
                    created, flashes, sounds = [], [], []

                    def transform(state):
                        self.assertEqual(state.r[4], HAND)
                        self.assertEqual(tuple(state.float_at(state.r[5] + i * 4) for i in range(3)),
                                         expected_offset)
                        for index, value in enumerate((123.0, 456.0, 789.0)):
                            state.float_at(state.r[5] + index * 4, value)

                    def create(state):
                        created.append(tuple(state.r[4:8]))
                        self.assertEqual([state.float_at(state.r[6] + i * 4) for i in range(3)],
                                         [123.0, 456.0, 0.0])
                        state.r[2] = 0 if exhausted else BULLET_GOBJ

                    cpu.traps[0x800EDF24] = transform
                    cpu.traps[0x801655C8] = create
                    cpu.traps[self.label("muzzle_flash_")] = lambda state: flashes.append(state.r[4])
                    cpu.traps[0x800269C0] = lambda state: sounds.append(state.r[4])
                    cpu.run(self.label("fire_"), a0=GOBJ)
                    self.assertEqual(len(created), 1)
                    self.assertEqual(created[0][:2], (GOBJ, self.label("projectile_struct")))
                    self.assertEqual(created[0][3], 0x80000000)
                    self.assertEqual(flashes, [GOBJ])
                    self.assertEqual(sounds, [0x4C2])
                    self.assertIn(PLAYER + 0x928, cpu.reads)
                    self.assertEqual(cpu.read(PLAYER + 0x84C), 0x817ABCDE)
                    self.assertEqual(cpu.read(PLAYER + 0x190, 1), 0x5A)
                    self.assertEqual(cpu.r[29], STACK)
                    if exhausted:
                        self.assertEqual(cpu.read(BULLET + 0x268), 0)
                    else:
                        self.assertEqual(cpu.read(BULLET + 0x268), 18)
                        vx, vy = authored_shot_velocity(self.weapons[0], facing=facing)
                        self.assertAlmostEqual(cpu.float_at(BULLET + 0x20), vx, places=4)
                        self.assertAlmostEqual(cpu.float_at(BULLET + 0x24), vy, places=4)
                        self.assertEqual(cpu.float_at(BULLET + 0x28), 0)
                        self.assertAlmostEqual(cpu.float_at(BULLET_DOBJ + 0x38),
                                               math.atan2(vy, vx), places=6)

    def call_constructor(self, cpu, weapon_id=0):
        cpu.r[17] = PLAYER  # Native caller context used by the Remix Pika hook.
        cpu.r[4:8] = [GOBJ, self.weapon_records[weapon_id]["descriptor"],
                     GOBJ + 0x7000, 0x80000000]
        for index, value in enumerate((123.0, 456.0, 0.0)):
            cpu.float_at(GOBJ + 0x7000 + index * 4, value)
        cpu.run(0x801655C8)

    def test_real_constructor_uses_main_load_closure_and_installs_valid_direct_weapon(self):
        cpu = self.constructor_fixture()
        self.call_constructor(cpu)
        self.assertEqual(cpu.r[2], BULLET_GOBJ)
        self.assertEqual(cpu.read(self.rom.word(self.own_struct + 0x3C)), BULLET_RESOURCE)
        self.assertEqual(cpu.read(BULLET_GOBJ + 0x84), BULLET)
        self.assertEqual(cpu.read(BULLET + 8), GOBJ)
        self.assertEqual(cpu.read(BULLET + 0x104), self.weapons[0]['damage'])
        self.assertEqual(cpu.render_calls, ["direct"])
        self.assertEqual([cpu.float_at(BULLET_DOBJ + 0x1C + i * 4) for i in range(3)],
                         [123.0, 456.0, 0.0])

    def test_missing_main_dependency_reproduces_reported_constructor_tlb_fault(self):
        cpu = self.constructor_fixture(omit_bullet=True)
        self.assertEqual(cpu.read(self.rom.word(self.own_struct + 0x3C)), 0)
        with self.assertRaises(MipsMemoryFault) as caught:
            self.call_constructor(cpu)
        self.assertEqual((caught.exception.pc, caught.exception.address), (0x801658E8, 0x28))

    def test_full_shot_constructs_bullet_with_hostile_caller_s1_and_restores_it(self):
        cpu = self.constructor_fixture()
        cpu.run(self.label("show_gun_"), a0=GOBJ)
        cpu.float_at(GOBJ + 0x78, 12)
        incoming_s1 = 0xDEAD0040
        cpu.r[17] = incoming_s1

        def transform(state):
            self.assertEqual(state.r[4], HAND)
            for index, value in enumerate((123.0, 456.0, 789.0)):
                state.float_at(state.r[5] + index * 4, value)

        cpu.traps[0x800EDF24] = transform
        cpu.traps[0x800269C0] = lambda state: None
        cpu.r[5] = 0
        cpu.run(self.label("fire_"), a0=GOBJ)
        self.assertEqual(cpu.r[17], incoming_s1, "Shot failed to preserve caller s1")
        self.assertEqual(cpu.r[29], STACK)
        self.assertEqual(cpu.read(BULLET + 8), GOBJ)
        self.assertEqual(cpu.read(BULLET + 0x104), self.weapons[0]['damage'])
        self.assertEqual(cpu.read(BULLET + 0x268), 18)
        vx, vy = authored_shot_velocity(self.weapons[0])
        self.assertAlmostEqual(cpu.float_at(BULLET + 0x20), vx, places=4)
        self.assertAlmostEqual(cpu.float_at(BULLET + 0x24), vy, places=4)
        self.assertEqual(cpu.render_calls, ["direct"])
        self.assertEqual([cpu.float_at(BULLET_DOBJ + 0x1C + i * 4) for i in range(3)],
                         [123.0, 456.0, 0.0])
        self.assertEqual(cpu.read(HAND + 0x50), MODEL + self.data["GUN_FLASH_DISPLAY_OFFSET"])
        self.assertEqual(cpu.float_at(PLAYER + 0x188), 15)

    def test_constructor_display_mode_matches_direct_or_descriptor_resource_shape(self):
        # A native descriptor flag selects a different data shape, not a
        # workaround for missing resource residency. Exercise that branch with
        # valid synthetic DObjDesc data and reject the real direct Gfx as a desc.
        cpu = self.constructor_fixture()
        descriptor_address = self.label("projectile_struct")
        descriptor = bytearray(self.rom.block(descriptor_address, 64))
        descriptor[0] = 1
        cpu.map(descriptor_address, descriptor)
        with self.assertRaisesRegex(AssertionError, "DObjDesc must begin with a valid joint ID"):
            self.call_constructor(cpu)

        cpu = self.constructor_fixture()
        cpu.map(descriptor_address, descriptor)
        low, high = cpu.bullet_resource
        resource, _ = cpu.region(low, high - low)
        resource = bytearray(resource)
        dobj_offset = (len(resource) + 7) & ~7
        resource.extend(bytes(dobj_offset - len(resource)))
        direct_display = cpu.read(low)
        resource.extend(struct.pack(">II9fI", 0, direct_display,
                                    0, 0, 0, 0, 0, 0, 1, 1, 1, 18))
        struct.pack_into(">I", resource, 0, low + dobj_offset)
        cpu.map(low, resource)
        cpu.bullet_resource = (low, low + len(resource))
        self.call_constructor(cpu)
        self.assertEqual(cpu.r[2], BULLET_GOBJ)
        self.assertEqual(cpu.render_calls, ["dobjdesc"])

    def test_compiled_weapon_records_and_independent_attributes_match_tuning(self):
        self.assertEqual([record["name"] for record in self.weapon_records],
                         ["rcp90", "klobb", "pp7", "ar33", "kf7", "sniper", "moonraker", "rocket", "golden_gun", "throwing_knife"])
        for record in self.weapon_records:
            angles = record["authored"]["angles_degrees"]
            self.assertEqual((record["speed"], record["lifetime"], record["flash_duration"], record["sound"]),
                             tuple(record['authored'][field] for field in
                                   ('speed','lifetime','flash_duration','shot_sound')))
            self.assertEqual(record["shot_count"], len(angles))
            for vector, angle in zip(record["vectors"], angles):
                self.assertAlmostEqual(vector[0], math.cos(math.radians(angle)), places=6)
                self.assertAlmostEqual(vector[1], math.sin(math.radians(angle)), places=6)
        bullet_id = self.rom.word(self.own_struct + 0x14)
        self.assertIn(bullet_id, self.main_dependency_closure())
        bullet = bytes(self.table[bullet_id].extract("data"))
        attribute_offsets, gun_displays, flash_displays = set(), set(), set()
        for weapon_id, record in enumerate(self.weapon_records):
            with self.subTest(weapon=record["name"]):
                weapon, config = record["authored"], record["config"]
                kind = config["kind"]
                self.assertEqual(record["descriptor"],
                                 self.labels[f"BorisWeaponsData.projectile_{record['name']}"])
                descriptor = struct.unpack(">16I", self.rom.block(record["descriptor"], 64))
                self.assertEqual(descriptor[2], self.rom.word(self.own_struct + 0x3C))
                main, stage, hit = (self.label(name) for name in
                                    ("projectile_main_", "projectile_stage_", "projectile_hit_"))
                if kind == "laser":
                    stage, hit = (self.labels[f"BorisProjectiles.{name}"] for name in
                                  ("laser_stage_", "laser_hit_"))
                elif kind == "rocket":
                    main, stage, hit = (self.labels[f"BorisProjectiles.{name}"] for name in
                                       ("rocket_main_", "rocket_stage_", "rocket_detonate_"))
                elif kind == "knife":
                    main = self.labels["BorisProjectiles.knife_main_"]
                self.assertEqual(descriptor[5:11], (main, stage, *([hit] * 4)))
                self.assertEqual(descriptor[11:13],
                                 (self.labels["BorisProjectiles.knife_reflect_"] if kind == "knife" else 0x80168A14,
                                  self.label("projectile_hit_") if kind == "laser" else 0))
                self.assertEqual(record["launch_callback"],
                                 self.labels[f"BorisProjectiles.{kind}_launch_"] if kind in ("rocket", "knife") else 0)
                from scripts.boris.firing import action_ids
                self.assertEqual(record['actions'],action_ids(record['name']))
                self.assertEqual(record['firing_data'],0 if kind == 'knife' else
                                 self.labels[f"BorisWeaponsData.firing_{record['name']}"])
                offset = descriptor[3]
                self.assertEqual(offset % 4, 0)
                self.assertLessEqual(offset + 0x34, len(bullet))
                attribute_offsets.add(offset)
                size_angle, damage, flags, knockback = struct.unpack_from(">4I", bullet, offset + 0x24)
                self.assertEqual(size_angle >> 16, config["radius"])
                self.assertEqual((size_angle >> 6) & 0x3FF, config["angle"])
                self.assertEqual((damage >> 22) & 0x3FF, config["knockback_scale"])
                self.assertEqual((damage >> 14) & 255, weapon["damage"])
                self.assertEqual(flags & 0x3C, 0x1C if kind == "laser" else 0x14)
                self.assertEqual((flags >> 22) & 3, 1)
                self.assertEqual((knockback >> 21) & 0x3FF, config["knockback_base"])
                self.assertEqual((record["speed"], record["lifetime"], record["flash_duration"]),
                                 (weapon["speed"], weapon["lifetime"], weapon["flash_duration"]))
                self.assertEqual(record["sound"], weapon["shot_sound"])
                angles = weapon["angles_degrees"]
                self.assertEqual(record["shot_count"], len(angles))
                for vector, angle in zip(record["vectors"], angles):
                    self.assertAlmostEqual(vector[0], math.cos(math.radians(angle)), places=6)
                    self.assertAlmostEqual(vector[1], math.sin(math.radians(angle)), places=6)
                self.assertEqual(record["vectors"][len(angles):], ((0, 0),) * (3 - len(angles)))
                for name, seen in (("gun", gun_displays), ("flash", flash_displays)):
                    self.assertEqual(record[name] % 8, 0)
                    self.assertLess(record[name], len(self.model))
                    self.assertNotIn(record[name], seen)
                    seen.add(record[name])
                if record["flash_duration"]:
                    self.assertNotEqual(record["gun"], record["flash"])
                else:
                    self.assertEqual(record["gun"], record["flash"])
        self.assertEqual(len(attribute_offsets), len(self.weapons))
        self.assertIn(0, attribute_offsets)
        self.assertEqual(gun_displays & flash_displays,
                         {record["gun"] for record in self.weapon_records if not record["flash_duration"]})

    def test_selected_displays_restore_native_forms_at_both_detail_levels(self):
        for weapon_id, record in enumerate(self.weapon_records):
            for form in range(3):
                for detail in (1, 2):
                    with self.subTest(weapon=record["name"], form=form, detail=detail):
                        cpu = self.fixture(form=form, detail=detail)
                        cpu.write(PLAYER + 0xADC, weapon_id)
                        normal = cpu.read(HAND + 0x50)
                        cpu.run(self.label("show_gun_"), a0=GOBJ)
                        self.assertEqual(cpu.read(HAND + 0x50), MODEL + record["gun"])
                        cpu.run(self.label("muzzle_flash_"), a0=GOBJ)
                        self.assertEqual(cpu.read(HAND + 0x50), MODEL + record["flash"])
                        cpu.run(self.label("cleanup_"), a0=GOBJ)
                        self.assertEqual(cpu.read(HAND + 0x50), normal)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), weapon_id)

    def test_each_weapon_executes_actual_native_constructor_and_pool_exhaustion(self):
        for weapon_id, record in enumerate(self.weapon_records):
            for exhausted in (False, True):
                with self.subTest(weapon=record["name"], exhausted=exhausted):
                    cpu = self.constructor_fixture()
                    if exhausted:
                        cpu.write(0x8018CFF0, 0)
                    self.call_constructor(cpu, weapon_id)
                    self.assertEqual(cpu.r[2], 0 if exhausted else BULLET_GOBJ)
                    self.assertEqual(cpu.r[29], STACK)
                    self.assertEqual(cpu.render_calls, [] if exhausted else ["direct"])
                    if not exhausted:
                        self.assertEqual(cpu.read(BULLET + 8), GOBJ)
                        self.assertEqual(cpu.read(BULLET + 0x104), record["authored"]["damage"])
                        self.assertEqual([cpu.float_at(BULLET_DOBJ + 0x1C + i * 4)
                                          for i in range(3)], [123, 456, 0])

    def test_all_weapons_supported_shot_ordinals_facings_and_hostile_s1_execute_full_fire(self):
        for weapon_id, record in enumerate(self.weapon_records):
            for ordinal in range(record["shot_count"]):
                for facing in (-1, 1):
                    with self.subTest(weapon=record["name"], ordinal=ordinal, facing=facing):
                        cpu = self.constructor_fixture()
                        cpu.write(PLAYER + 0xADC, weapon_id)
                        cpu.write(PLAYER + 0x44, facing)
                        cpu.run(self.label("show_gun_"), a0=GOBJ)
                        cpu.float_at(GOBJ + 0x78, self.events[ordinal + 1][0])
                        cpu.r[17] = 0xDEAD0040
                        sounds = []

                        def transform(state):
                            self.assertEqual(state.r[4], HAND)
                            self.assertEqual(tuple(state.float_at(state.r[5] + i * 4)
                                                   for i in range(3)), record["muzzle"])
                            for index, value in enumerate((123, 456, 789)):
                                state.float_at(state.r[5] + index * 4, value)

                        cpu.traps[0x800EDF24] = transform
                        cpu.traps[0x800269C0] = lambda state: sounds.append(state.r[4])
                        cpu.r[5] = ordinal
                        cpu.run(self.label("fire_"), a0=GOBJ)
                        self.assertEqual(cpu.r[17], 0xDEAD0040)
                        self.assertEqual(cpu.r[29], STACK)
                        self.assertEqual(cpu.read(BULLET + 8), GOBJ)
                        self.assertEqual(cpu.read(BULLET + 0x104), record["authored"]["damage"])
                        self.assertEqual(cpu.read(BULLET + 0x268), record["lifetime"])
                        vx, vy = (cpu.float_at(BULLET + offset) for offset in (0x20, 0x24))
                        expected_vx, expected_vy = authored_shot_velocity(record["authored"], ordinal, facing)
                        self.assertAlmostEqual(vx, expected_vx, places=4)
                        self.assertAlmostEqual(vy, expected_vy, places=4)
                        self.assertAlmostEqual(math.hypot(vx, vy), record["authored"]["speed"], places=4)
                        self.assertEqual(cpu.float_at(BULLET + 0x28), 0)
                        self.assertAlmostEqual(cpu.float_at(BULLET_DOBJ + 0x38),
                                               0 if record["config"]["kind"] == "knife" else math.atan2(vy, vx), places=6)
                        self.assertEqual(cpu.read(HAND + 0x50), MODEL + record["flash"])
                        self.assertEqual(sounds, [record["sound"]])
                        self.assertEqual(cpu.float_at(PLAYER + 0x188),
                                         self.events[ordinal + 1][0] + record["flash_duration"] if record["flash_duration"] else 0)
                        self.assertEqual(cpu.smoke_calls,
                                         [(123, 456, 0)] if record["config"]["kind"] == "rocket" else [])
                        self.assertEqual(cpu.render_calls, ["direct"])
                        # A later committed selection cannot mutate the round's
                        # already-installed attributes, lifetime or velocity.
                        before = tuple(cpu.read(BULLET + offset)
                                       for offset in (0x104, 0x268, 0x20, 0x24, 0x28))
                        self.status_boundaries(cpu)
                        cpu.run(self.label("cleanup_"), a0=GOBJ)
                        cpu.run(self.labels["BorisDSP.initial_ground_"], a0=GOBJ)
                        cpu.float_at(GOBJ + 0x78, 6)
                        cpu.run(self.labels["BorisDSP.main_"], a0=GOBJ)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), (weapon_id + 1) % len(self.weapons))
                        self.assertEqual(tuple(cpu.read(BULLET + offset)
                                               for offset in (0x104, 0x268, 0x20, 0x24, 0x28)), before)

    def test_every_weapon_full_fire_handles_native_pool_exhaustion_without_launch(self):
        for selected, record in enumerate(self.weapon_records):
            with self.subTest(weapon=record["name"]):
                cpu = self.constructor_fixture()
                cpu.write(PLAYER + 0xADC, selected)
                cpu.run(self.label("show_gun_"), a0=GOBJ)
                cpu.float_at(GOBJ + 0x78, 12)
                cpu.write(0x8018CFF0, 0)
                cpu.r[17], cpu.r[5] = 0xDEAD0040, 0
                cpu.traps[0x800EDF24] = lambda state: None
                sounds = []
                cpu.traps[0x800269C0] = lambda state: sounds.append(state.r[4])
                before = [cpu.read(BULLET + offset) for offset in range(0, 0x400, 4)]
                cpu.run(self.label("fire_"), a0=GOBJ)
                self.assertEqual(cpu.render_calls, [])
                self.assertEqual(cpu.smoke_calls, [])
                self.assertEqual([cpu.read(BULLET + offset) for offset in range(0, 0x400, 4)], before)
                self.assertEqual(sounds, [record["sound"]])
                self.assertEqual(cpu.read(HAND + 0x50), MODEL + record["flash"])
                self.assertEqual(cpu.float_at(PLAYER + 0x188), 12 + record["flash_duration"] if record["flash_duration"] else 0)
                self.assertEqual(cpu.r[17], 0xDEAD0040)
                self.assertEqual(cpu.r[29], STACK)

    def test_bullet_expires_and_contacts_delete_without_extra_red_blast(self):
        cpu = self.projectile_fixture()
        cpu.write(BULLET + 0x268, 18)
        for elapsed in range(1, 19):
            cpu.run(self.label("projectile_main_"), a0=BULLET_GOBJ)
            self.assertEqual(cpu.read(BULLET + 0x268), 18 - elapsed)
            self.assertEqual(cpu.r[2], int(elapsed == 18))
        for collided in (False, True):
            cpu.traps[0x80167C04] = lambda state: state.r.__setitem__(2, int(collided))
            cpu.run(self.label("projectile_stage_"), a0=BULLET_GOBJ)
            self.assertEqual(cpu.r[2], int(collided))
        cpu.run(self.label("projectile_hit_"), a0=BULLET_GOBJ)
        self.assertEqual(cpu.r[2], 1)
        self.assertEqual([entry for entry, _ in cpu.calls], [0x80167C04, 0x80167C04])

    def test_all_weapons_unused_ordinals_have_no_projectile_flash_sound_or_state_effects(self):
        for selected, record in enumerate(self.weapon_records):
            for ordinal in (*range(record["shot_count"], 4), 0xFFFFFFFF):
                with self.subTest(weapon=record["name"], ordinal=ordinal):
                    cpu = self.projectile_fixture()
                    cpu.write(PLAYER + 0xADC, selected)
                    cpu.run(self.label("show_gun_"), a0=GOBJ)
                    before = bytes(cpu.region(GOBJ, 0x8000)[0])
                    cpu.r[17], cpu.r[5] = 0xDEAD0040, ordinal
                    cpu.f = [float_word(index + 0.5) for index in range(32)]
                    floats = list(cpu.f)
                    calls_before = list(cpu.calls)
                    cpu.run(self.label("fire_"), a0=GOBJ)
                    self.assertEqual(cpu.calls, calls_before,
                                     "Unused shot marker reached an external service")
                    self.assertEqual(bytes(cpu.region(GOBJ, 0x8000)[0]), before)
                    self.assertEqual(cpu.f, floats)
                    self.assertEqual(cpu.r[17], 0xDEAD0040)
                    self.assertEqual(cpu.r[29], STACK)

    def test_real_common_event_dispatch_keeps_every_gun_at_its_declared_shot_count(self):
        for selected, record in enumerate(self.weapon_records):
            # Knife uses E8/E9 and its own two-marker animation; its actual
            # compiled dispatch is exercised in test_boris_knife_motion_runtime.
            if record["config"]["kind"] == "knife":
                continue
            from scripts.boris.firing import declared_schedule
            schedule = declared_schedule(record['authored'])
            for air in (False, True):
                for frames in (list(range(1,schedule['DURATION'])),
                               [1,schedule['GUN_HIDE'],schedule['DURATION']-1],
                               [schedule['SHOT_1'],schedule['GUN_HIDE'],schedule['DURATION']-1]):
                    with self.subTest(weapon=record["name"], air=air, samples=len(frames)):
                        cpu = self.projectile_fixture()
                        self.status_boundaries(cpu)
                        cpu.write(PLAYER + 0xADC, selected)
                        cpu.write(PLAYER + 0x14C, int(air))
                        created, transformed, sounds = [], [], []

                        def transform(state):
                            transformed.append(state.read(PLAYER + 0x17C) - 2)
                            for index, value in enumerate((123, 456, 789)):
                                state.float_at(state.r[5] + index * 4, value)

                        def constructor(state):
                            created.append((state.r[5], state.read(PLAYER + 0x17C) - 2))
                            state.r[2] = BULLET_GOBJ

                        cpu.traps[0x800EDF24] = transform
                        cpu.traps[0x801655C8] = constructor
                        cpu.traps[0x800269C0] = lambda state: sounds.append(state.r[4])
                        cpu.run(self.label("initial_air_" if air else "initial_ground_"), a0=GOBJ)
                        for frame in frames:
                            cpu.float_at(GOBJ + 0x78, frame)
                            cpu.run(self.label("main_"), a0=GOBJ)
                            cpu.run(self.label("main_"), a0=GOBJ)
                        expected = list(range(record["shot_count"]))
                        self.assertEqual(transformed, expected)
                        self.assertEqual(created, [(record["descriptor"], ordinal) for ordinal in expected])
                        self.assertEqual(sounds, [record["sound"]] * len(expected))
                        self.assertEqual(cpu.read(PLAYER + 0x17C), record['shot_count']+2)
                        cpu.float_at(GOBJ + 0x78, schedule['DURATION'])
                        cpu.run(self.label("main_"), a0=GOBJ)
                        self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                        self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                        # A distinct new activation can fire again; repeated
                        # samples during the current press never do so.
                        cpu.run(self.label("initial_air_" if air else "initial_ground_"), a0=GOBJ)
                        cpu.float_at(GOBJ + 0x78, schedule['SHOT_1'])
                        cpu.run(self.label("main_"), a0=GOBJ)
                        cpu.run(self.label("main_"), a0=GOBJ)
                        self.assertEqual(transformed, expected + [0])
                        self.assertEqual(len(sounds), len(expected) + 1)

    def test_pp7_real_constructor_single_shot_survives_transitions_and_pool_exhaustion(self):
        for air in (False, True):
            for exhausted in (False, True):
                for transition_frame in (3, 6.5, 9, 17):
                    with self.subTest(air=air, exhausted=exhausted, transition=transition_frame):
                        cpu = self.constructor_fixture()
                        self.status_boundaries(cpu)
                        cpu.write(PLAYER + 0xADC, 2)
                        cpu.write(PLAYER + 0x14C, int(air))
                        if exhausted:
                            cpu.write(0x8018CFF0, 0)
                        transformed, sounds = [], []

                        def transform(state):
                            transformed.append(state.read(PLAYER + 0x17C) - 2)
                            for index, value in enumerate((123, 456, 789)):
                                state.float_at(state.r[5] + index * 4, value)

                        cpu.traps[0x800EDF24] = transform
                        cpu.traps[0x800269C0] = lambda state: sounds.append(state.r[4])
                        cpu.run(self.label("initial_air_" if air else "initial_ground_"), a0=GOBJ)
                        for frame in (1, 3, 5, 6, 6.5, 9, 12, 17):
                            cpu.float_at(GOBJ + 0x78, frame)
                            cpu.run(self.label("main_"), a0=GOBJ)
                            if frame == transition_frame:
                                for transition in ("air_transition_", "ground_transition_"):
                                    cpu.run(self.label(transition), a0=GOBJ)
                                    cpu.run(self.label("main_"), a0=GOBJ)
                            cpu.run(self.label("main_"), a0=GOBJ)
                            if frame >= 9:
                                self.assertEqual(cpu.read(PLAYER + 0x188), 0,
                                                 "Consumed PP7 markers restarted the flash")
                        self.assertEqual(transformed, [0])
                        self.assertEqual(sounds, [0x4C2])
                        self.assertEqual(cpu.render_calls, [] if exhausted else ["direct"])
                        self.assertEqual(cpu.read(PLAYER + 0x17C), 3)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), 2)
                        if not exhausted:
                            self.assertEqual(cpu.read(BULLET + 0x104), self.weapons[2]['damage'])
                            self.assertEqual(cpu.read(BULLET + 0x268), 18)
                            vx, vy = authored_shot_velocity(self.weapons[2])
                            self.assertAlmostEqual(cpu.float_at(BULLET + 0x20), vx, places=4)
                            self.assertAlmostEqual(cpu.float_at(BULLET + 0x24), vy, places=4)
                        self.assertEqual(cpu.r[29], STACK)

    def test_pp7_interruption_before_and_after_shot_cancels_pending_events_and_flash(self):
        for air in (False, True):
            for frame in (5.5, 6, 9):
                with self.subTest(air=air, interrupted_at=frame):
                    cpu = self.constructor_fixture()
                    self.status_boundaries(cpu)
                    cpu.write(PLAYER + 0xADC, 2)
                    cpu.write(PLAYER + 0x14C, int(air))
                    cpu.traps[0x800EDF24] = lambda state: None
                    sounds = []
                    cpu.traps[0x800269C0] = lambda state: sounds.append(state.r[4])
                    cpu.run(self.label("initial_air_" if air else "initial_ground_"), a0=GOBJ)
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.run(self.label("main_"), a0=GOBJ)
                    cpu.r[5:8] = [0x25, 0, float_word(1)]
                    cpu.write(STACK + 0x10, 0)
                    cpu.run(0x800E6F24, a0=GOBJ)
                    self.assertEqual(cpu.read(PLAYER + 0x24), 0x25)
                    self.assertEqual(cpu.read(PLAYER + 0xADC), 2)
                    self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                    self.assertEqual([cpu.read(PLAYER + offset) for offset in
                                      (0x17C, 0x180, 0x184, 0x188)], [0] * 4)
                    self.assertEqual(cpu.render_calls, ["direct"] if frame >= 6 else [])
                    self.assertEqual(sounds, [0x4C2] if frame >= 6 else [])
                    self.assertEqual(cpu.r[29], STACK)

    def test_native_reflector_preserves_lifetime_and_rotates_velocity_for_new_owner(self):
        # Ownership/team transfer occurs in the native collision manager before
        # this callback. Execute the real compiled callback with that owner set.
        for custom in (False, True):
            for facing, vertical in ((-1, 0), (1, 0), (-1, -21), (1, 21)):
                with self.subTest(custom=custom, facing=facing, vertical=vertical):
                    cpu = self.projectile_fixture()
                    cpu.write(BULLET + 0x268, 7)
                    cpu.write(PLAYER + 0x44, facing)
                    cpu.write(0x81006802, 3 if custom else 0, 2)
                    cpu.float_at(BULLET + 0x20, -facing * 200.0)
                    cpu.float_at(BULLET + 0x24, vertical)
                    cpu.write(BULLET + 0x104, 2)
                    cpu.run(0x80168A14, a0=BULLET_GOBJ)
                    self.assertEqual(cpu.float_at(BULLET + 0x20), facing * 200.0)
                    self.assertEqual(cpu.float_at(BULLET + 0x24), vertical)
                    self.assertAlmostEqual(math.hypot(cpu.float_at(BULLET + 0x20),
                                                     cpu.float_at(BULLET + 0x24)),
                                           math.hypot(200, vertical))
                    self.assertEqual(cpu.read(BULLET + 0x104), 2)
                    self.assertEqual(cpu.read(BULLET + 0x268), 7)
                    self.assertEqual(cpu.read(BULLET + 8), GOBJ)
                    self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x40), 1)
                    self.assertEqual(cpu.r[2], 0)
                    self.assertAlmostEqual(cpu.float_at(BULLET_DOBJ + 0x38),
                                           math.atan2(vertical, facing * 200), places=6)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledNSPTests.__unittest_skip__ = False
    print(f"Compiled-ROM neutral-B checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
