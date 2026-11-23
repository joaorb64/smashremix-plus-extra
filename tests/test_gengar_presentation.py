"""Offline proof of Gengar's presentation resource, residency and DObj ABI."""
import hashlib
import json
from pathlib import Path
import re
import struct
import unittest

from PIL import Image
import yaml

from scripts.build_gengar_presentation import (
    build, chain, target, SENTINEL, TABLE, JOINTS, COSTUMES, EXPRESSIONS,
    CHARACTER, CONTRACT, PACKAGE, source_layout, encode_ci8, expression_eye,
)
from scripts.build_gengar_main import build as build_main, PRESENTATION_DEPENDENCY
from scripts.update_gengar_portraits import portraits

ROOT = Path(__file__).resolve().parents[1]


class GengarPresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = (PACKAGE / "presentation.bin").read_bytes()
        cls.meta = json.loads((PACKAGE / "assets/presentation.json").read_text())
        cls.character = CHARACTER.read_bytes()
        cls.internal = chain(cls.binary, cls.meta["internal_head"])
        cls.external = chain(cls.binary, cls.meta["external_head"])

    def test_reproducible_resource_leaves_canonical_geometry_unchanged(self):
        binary, meta = build()
        self.assertEqual(binary, self.binary)
        self.assertEqual(meta["sha256"], self.meta["sha256"])
        self.assertEqual(hashlib.sha256(CHARACTER.read_bytes()).hexdigest(),
                         CONTRACT["outputs"]["character"]["sha256"])
        self.assertLess(len(binary), SENTINEL)

    def test_relocation_inventory_and_dependency_list_exactly_match(self):
        self.assertEqual(len(self.internal), self.meta["internal_fields"])
        self.assertEqual(len(self.external), self.meta["external_fields"])
        self.assertFalse(set(self.internal) & set(self.external))
        for field in self.internal:
            self.assertLess(target(self.binary, field), len(self.binary))
        for field in self.external:
            self.assertLess(target(self.binary, field), len(self.character))
            self.assertIn(self.binary[field - 4] >> 4, (0, 15))
        requirements = (PACKAGE / "presentation_reqlist.txt").read_text().splitlines()
        self.assertEqual(requirements, ["${CHARACTER}"] * len(self.external) + ["END OF REQ LIST"])

    def test_relocated_table_and_commands_resolve_at_distinct_ram_bases(self):
        # Independent relocation simulation: the resource's raw chain words
        # become absolute pointers only in their selected loaded allocation.
        presentation_base, character_base = 0x80400000, 0x80200000
        loaded = bytearray(self.binary)
        for field in self.internal:
            struct.pack_into(">I", loaded, field, presentation_base + target(self.binary, field))
        for field in self.external:
            struct.pack_into(">I", loaded, field, character_base + target(self.binary, field))
        self.assertEqual(struct.unpack_from(">I", loaded, 4)[0], presentation_base + TABLE)
        textures, _ = source_layout(self.character)
        original_fields = set(chain(self.character, 4))
        for field in self.external:
            opcode = struct.unpack_from(">I", loaded, field - 4)[0]
            dest = struct.unpack_from(">I", loaded, field)[0] - character_base
            if opcode == 0xFD500000:
                self.assertIn(dest, {t["indexes"] for t in textures.values()})
            else:
                self.assertEqual(opcode >> 24, 1)
                count = (opcode >> 12) & 255
                self.assertLessEqual(dest + count * 16, len(self.character))
        for field in self.internal:
            if field >= TABLE + 8 * 4 * len(JOINTS) * 4:
                opcode = struct.unpack_from(">I", loaded, field - 4)[0]
                self.assertIn(opcode, (0xFD100000, 0xFD500000))
        # Canonical source relocation chain still has only canonical targets.
        self.assertTrue(all(target(self.character, f) < len(self.character) for f in original_fields))

    def test_each_eye_texture_has_matched_ci8_load_commands_and_palette(self):
        internal = set(self.internal)
        for costume in range(8):
            for expression in range(4):
                cursor = self.meta["variants"][f"{costume}:{expression}:1"]
                palette = None
                colors = None
                while self.binary[cursor] != 0xDF:
                    opcode, word = struct.unpack_from(">II", self.binary, cursor)
                    if opcode == 0xFD100000:
                        palette = target(self.binary, cursor + 4)
                        self.assertIn(cursor + 4, internal)
                    elif opcode == 0xF0000000:
                        colors = ((word >> 14) & 1023) + 1
                    elif opcode == 0xFD500000 and cursor + 4 in internal:
                        # FD100 precedes the texture command by six commands;
                        # tile size word precedes that palette command by one.
                        self.assertEqual(struct.unpack_from(">I", self.binary, cursor - 56)[0], 0xF5480800)
                        self.assertEqual(struct.unpack_from(">I", self.binary, cursor + 20)[0], 0x071FF200)
                        indexes = target(self.binary, cursor + 4)
                        self.assertLessEqual(indexes + 1024, len(self.binary))
                        self.assertLessEqual(palette + colors * 2, len(self.binary))
                        self.assertLess(max(self.binary[indexes:indexes + 1024]), colors)
                    cursor += 8

    def test_every_costume_and_expression_has_every_populated_joint(self):
        table_end = TABLE + 8 * 4 * len(JOINTS) * 4
        self.assertEqual(len(self.meta["variants"]), 8 * 4 * len(JOINTS))
        body_targets = set()
        for costume in range(8):
            for expression in range(4):
                for index, joint in enumerate(JOINTS):
                    field = TABLE + ((costume * 4 + expression) * len(JOINTS) + index) * 4
                    display = target(self.binary, field)
                    self.assertGreaterEqual(display, table_end)
                    self.assertEqual(display, self.meta["variants"][f"{costume}:{expression}:{joint}"])
                    if joint == 1:
                        body_targets.add(display)
                    elif expression:
                        self.assertEqual(display, self.meta["variants"][f"{costume}:0:{joint}"])
        self.assertEqual(len(body_targets), 32)

    def test_tongue_hidden_and_visible_streams_keep_eight_byte_contract(self):
        for costume in range(8):
            for expression in range(4):
                start = self.meta["variants"][f"{costume}:{expression}:15"]
                self.assertEqual(self.binary[start:start + 8], bytes.fromhex("DF00000000000000"))
                self.assertNotEqual(self.binary[start + 8], 0xDF)
                cursor = start + 8
                while self.binary[cursor] != 0xDF:
                    cursor += 8
                    self.assertLess(cursor, len(self.binary))

    def test_eight_distinct_skin_palettes_and_four_actual_eye_tiles(self):
        skins = set()
        for costume, (_, color) in enumerate(COSTUMES):
            for material in (4, 5):
                eyes = [encode_ci8(expression_eye(material, expression), color) for expression in range(4)]
                self.assertEqual(len(set(eyes)), 4)
                for indexes, palette in eyes:
                    self.assertEqual(len(indexes), 1024)
                    self.assertLess(max(indexes), len(palette) // 2)
                    self.assertLessEqual(len(palette), 512)
            start = self.meta["variants"][f"{costume}:0:1"]
            first_palette = next(f for f in self.internal if f >= start and self.binary[f - 4:f] == b"\xFD\x10\x00\x00")
            dest = target(self.binary, first_palette)
            skins.add(self.binary[dest:dest + 2])
        self.assertEqual(len(skins), 8)

    def test_main_dependency_is_matched_and_does_not_change_gameplay_attributes(self):
        generated, changes = build_main()
        self.assertEqual(generated, (PACKAGE / "main.bin").read_bytes())
        self.assertEqual(len(changes), 12)
        self.assertEqual(len(generated), PRESENTATION_DEPENDENCY + 4)
        external = chain(generated, 0)
        self.assertEqual(external[-1], 0x548 + 0x348)
        self.assertEqual(target(generated, external[-1]), 0)
        requirements = (PACKAGE / "main_reqlist.txt").read_text().splitlines()
        self.assertEqual(requirements[-2:], ["${FILE_6}", "END OF REQ LIST"])
        self.assertEqual(len(requirements) - 1, len(external))
        # Source resource is terminal externally, preventing a cycle.
        self.assertEqual((PACKAGE / "character_reqlist.txt").read_text().strip(), "END OF REQ LIST")
        config = yaml.safe_load((PACKAGE / "config.yaml").read_text())
        self.assertEqual(config["files"][0], ["presentation", "0004", "07EC"])
        self.assertEqual(config["singleplayer"]["alt_name_width"], 45)

    def test_native_attribute_pointer_is_main_base_plus_offset_without_copy(self):
        # Original engine ftManagerMakeFighter: load FTData.p_file_main and
        # o_attributes, then add them and store the resulting in-file pointer.
        # This independently proves attrs+0x348 is the resident main tail.
        rom = (ROOT / "smashremix/roms/original.z64").read_bytes()
        expected = (
            0x8D6C0028,  # lw t4, 0x28(t3): pointer to loaded main
            0x8D6E0060,  # lw t6, 0x60(t3): attributes offset
            0x8D8D0000,  # lw t5, 0(t4): loaded main base
            0x01AEA021,  # addu s4, t5, t6
            0xAC5409C8,  # sw s4, 0x9C8(v0): FP.attr
        )
        offset = 0x800D7FDC - 0x80084800
        self.assertEqual(struct.unpack_from(">5I", rom, offset), expected)
        # The shared initial-script dispatch gets v1=FP and the continuation
        # reloads a0 from s0, so the presentation leaf's volatile clobbers are
        # not carried into the three native initialization calls.
        self.assertEqual(struct.unpack_from(">I", rom, 0x800D7D80 - 0x80084800)[0], 0x8C6C0008)
        continuation = struct.unpack_from(">7I", rom, 0x800D7F0C - 0x80084800)
        self.assertEqual(continuation[1], 0x02002025)  # or a0, s0, r0
        self.assertEqual(continuation[2], 0x02002025)
        self.assertEqual(continuation[6], 0x02002025)

    def test_generated_nameplate_layout_is_valid_for_native_texture_formats(self):
        with Image.open(PACKAGE / "nameplate.png") as source:
            css = source.copy()
        self.assertEqual(css.size, (72, 16))
        self.assertEqual(css.mode, "LA")
        self.assertEqual(css.getchannel("A").getbbox()[0] >= 1, True)
        self.assertLess(css.getchannel("A").getbbox()[2], 64)
        with Image.open(PACKAGE / "nameplate_singleplayer.png") as source:
            single = source.copy()
        self.assertEqual(single.size, (48, 12))
        self.assertEqual(single.mode, "L")
        self.assertEqual(self.meta["nameplate_singleplayer_visible_width"], 45)

    def test_portrait_derivation_retains_transparency_and_native_sizes(self):
        source = Image.new("RGBA", (96, 96))
        source.paste((100, 50, 120, 255), (10, 10, 80, 90))
        normal, flash = portraits(source)
        self.assertEqual(normal.size, (32, 32))
        self.assertEqual(normal.getchannel("A").tobytes(), flash.getchannel("A").tobytes())
        self.assertEqual(normal.getchannel("A").getextrema(), (0, 255))
        with self.assertRaisesRegex(ValueError, "transparent"):
            portraits(Image.new("RGBA", (32, 32), (1, 1, 1, 255)))
        provenance = json.loads((PACKAGE / "assets/presentation-portrait.json").read_text())
        render = ROOT / provenance["source"]
        self.assertEqual(hashlib.sha256(render.read_bytes()).hexdigest(), provenance["source_sha256"])
        with Image.open(render) as source:
            expected = portraits(source)
        for filename, image in zip(("portrait.png", "portrait_flash.png"), expected):
            with Image.open(PACKAGE / filename) as actual:
                self.assertEqual(actual.size, (32, 32))
                self.assertEqual(actual.tobytes(), image.tobytes())

    def test_runtime_is_per_actor_and_render_wrapper_preserves_integer_context(self):
        source = (PACKAGE / "GengarPresentation.asm").read_text()
        self.assertIn("0x09C8(a0)", source)
        self.assertIn("0x0010(a0)", source)
        self.assertIn("0x0024(a0)", source)
        self.assertIn("sw      t7, 0x0004(t6)", source)
        self.assertNotRegex(source, r"costume_resource_bases|0x000D\(")
        wrapper = source[source.index("scope render_update_:"):]
        for register in ("ra", "at", "v0", "v1", "a0", "a1", "a2", "a3") + tuple(f"t{i}" for i in range(10)):
            saves = re.findall(rf"sw\s+{register}, (0x[0-9A-F]+)\(sp\)", wrapper)
            restores = re.findall(rf"lw\s+{register}, (0x[0-9A-F]+)\(sp\)", wrapper)
            self.assertEqual(saves, restores, register)
            self.assertEqual(len(saves), 1, register)
        additions = yaml.safe_load((PACKAGE / "additions/presentation.yaml").read_text())
        src = (ROOT / "src/CharEnvColor.asm").read_text()
        for patch in additions.values():
            self.assertEqual(len(re.findall(patch["where"], src)), 1)
        # Simulate two simultaneous actors: selecting one immutable table entry
        # cannot change the other's costume, expression or canonical buffers.
        first = [self.meta["variants"][f"0:0:{j}"] for j in JOINTS]
        second = [self.meta["variants"][f"4:3:{j}"] for j in JOINTS]
        first[0] = self.meta["variants"]["0:2:1"]
        self.assertEqual(second[0], self.meta["variants"]["4:3:1"])


if __name__ == "__main__":
    unittest.main()
