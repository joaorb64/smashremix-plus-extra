"""Verify Boris's installed mesh and texture resources in the compiled ROM.

Run explicitly with --rom ROM --symbols matching-symbols.log after a build.
Discovery skips these artifact-dependent checks. This validates compiled
resources and native references; it does not claim live rendering or gameplay.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.humanoid.profile import chain, load_profile, target
from scripts.boris.weapons import load_weapons
from test_humanoid_runtime import Rom, symbols
from test_humanoid_textures import display_commands
from test_boris_walk_runtime import (
    MOVEMENT_ATTRIBUTE_FORMATS, MOVEMENT_END, MOVEMENT_START, configured_movement_bytes,
)

CONFIG = None
PACKAGE = ROOT / "extra_characters/Boris"


def slapper_displays():
    generated = (PACKAGE / "melee_data.asm").read_text(encoding="ascii")
    entries = re.findall(r"constant ((?:LEFT|RIGHT)_[24]X_DISPLAY)\(0x([0-9A-Fa-f]+)\)", generated)
    if len(entries) != 4 or len({name for name, _ in entries}) != 4:
        raise AssertionError("Missing generated Slapper display references")
    return {int(value, 16) for _, value in entries}


def expected_dependencies(path, model_id, bullet_id):
    """Resolve the package's declared native IDs and its model/bullet tokens."""
    result = []
    tokens = {"${CHARACTER}": model_id, "${FILE_6}": bullet_id}
    for line in path.read_text().splitlines():
        words = line.split()
        if not words or line.startswith("END OF"):
            continue
        result.append(tokens[words[0]] if words[0] in tokens else int(words[0], 16))
    return b"".join(struct.pack(">H", value) for value in result)


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = Rom(CONFIG.rom)
        cls.native = Rom(CONFIG.native_rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels["Character.BORIS_character_struct"]
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.native_table = SSBtbl.fromROM(N64(cls.native.data))
        cls.file_ids = {"main": cls.rom.word(cls.own_struct),
                        "character": cls.rom.word(cls.own_struct + 0x0C)}
        cls.bullet_id = cls.rom.word(cls.own_struct + 0x14)
        cls.profile = load_profile()
        cls.entries = {name: cls.table[file_id] for name, file_id in cls.file_ids.items()}
        cls.compiled = {name: bytes(entry.extract("data")) for name, entry in cls.entries.items()}
        cls.installed = {name: (PACKAGE / f"{name}.bin").read_bytes() for name in cls.entries}

    def test_main_and_model_match_export_with_only_declared_movement_overrides(self):
        self.assertNotEqual(self.file_ids["main"], self.file_ids["character"])
        # Blender exports native movement values. The package processor applies
        # exactly the declared tuning when appending the main resource.
        tuning = configured_movement_bytes(PACKAGE)
        attribute_offset = self.rom.word(self.own_struct + 0x60)
        self.assertEqual(attribute_offset, self.profile["engine"]["attribute_offset"])
        donor = self.profile["donor"]["main"]
        native_main = bytes(self.native_table[donor["file_id"]].extract("data"))
        self.assertEqual(hashlib.sha256(native_main).hexdigest(), donor["sha256"])
        native_struct = struct.unpack_from(">I", self.native.data, 0x92610 + 7 * 4)[0]
        native_attribute_offset = self.native.word(native_struct + 0x60)
        self.assertEqual(self.installed["main"][attribute_offset + MOVEMENT_START:
                                                attribute_offset + MOVEMENT_END],
                         native_main[native_attribute_offset + MOVEMENT_START:
                                     native_attribute_offset + MOVEMENT_END],
                         "Exported movement baseline differs from the original donor")
        for name, expected in self.installed.items():
            with self.subTest(resource=name, file_id=hex(self.file_ids[name])):
                actual = self.compiled[name]
                self.assertEqual(len(actual), len(expected))
                if name == "main":
                    configured = bytearray(expected)
                    for field, encoded in tuning.items():
                        offset, _ = MOVEMENT_ATTRIBUTE_FORMATS[field]
                        position = attribute_offset + offset
                        with self.subTest(attribute=field):
                            self.assertEqual(actual[position:position + 4], encoded)
                        configured[position:position + 4] = encoded
                    expected = bytes(configured)
                # Compare the entire configured resource. No bytes elsewhere
                # in main, or anywhere in character.bin, are normalized away.
                self.assertEqual(hashlib.sha256(actual).hexdigest(), hashlib.sha256(expected).hexdigest(),
                                 f"Compiled {name} differs from the exact configured Blender export")
                self.assertNotEqual(self.file_ids[name], self.profile["donor"][name]["file_id"])

    def test_dependency_file_ids_and_both_relocation_heads_match_the_package(self):
        # SSB's dependency IDs are in entry.idx, separate from the decompressed
        # pointer words. Their relocation chains need no normalization.
        for name, entry in self.entries.items():
            with self.subTest(resource=name):
                contract = self.profile["donor"][name]
                self.assertEqual(entry.tbl, contract["table_head"])
                self.assertEqual(entry.res, contract["resource_head"])
                expected = expected_dependencies(PACKAGE / f"{name}_reqlist.txt", self.file_ids["character"], self.bullet_id)
                self.assertEqual(bytes(entry.idx), expected)
                for head in (entry.tbl, entry.res):
                    self.assertEqual(chain(self.compiled[name], head), chain(self.installed[name], head))
                self.assertEqual(len(chain(self.compiled[name], entry.res)) * 2, len(expected))

    def test_both_lods_and_visual_variants_use_generated_owner_displays_and_profile_bind(self):
        model = self.compiled["character"]
        descriptor = self.profile["descriptor"]
        fields = set(chain(model, self.entries["character"].tbl))
        owners = {}
        for joint in self.profile["joints"]:
            index = joint["index"]
            references = []
            for detail in ("high_offset", "low_offset"):
                offset = descriptor[detail] + index * descriptor["stride_bytes"]
                bind = joint["bind_local"]
                self.assertEqual(model[offset + 8:offset + 44], struct.pack(
                    ">9f", *bind["translation"], *bind["rotation_radians"], *bind["scale"]))
                pointer = offset + 4
                destination = target(model, pointer) if pointer in fields else 0
                references.append(destination)
                if destination:
                    self.assertGreaterEqual(destination, self.profile["donor"]["character"]["bytes"])
                    self.assertLess(destination, len(model))
            self.assertEqual(references[0], references[1], f"LOD owner differs on {joint['name']}")
            owners[index] = references[0]
        self.assertTrue(any(owners.values()), "Compiled Boris has no generated owner displays")
        for visual in (self.profile["visuals"]["model_variants"] +
                       self.profile["visuals"]["electric_skeleton_displays"]):
            destination = target(self.compiled["main"], visual["field"])
            owner_display = owners[visual["joint"]]
            if owner_display:
                self.assertEqual(destination, owner_display)
            else:
                self.assertEqual(model[destination:destination + 8], bytes.fromhex("df00000000000000"))

    def test_reachable_texture_loads_relocate_to_the_exact_exported_rgba16_pixels(self):
        model = self.compiled["character"]
        installed = self.installed["character"]
        relocations = set(chain(model, self.entries["character"].tbl))
        descriptor = self.profile["descriptor"]
        displays = {target(model, descriptor["high_offset"] + joint["index"] * descriptor["stride_bytes"] + 4)
                    for joint in self.profile["joints"]
                    if descriptor["high_offset"] + joint["index"] * descriptor["stride_bytes"] + 4 in relocations}
        displays.update(slapper_displays())
        # Walk every selected gun/flash wrapper as well as the default skeleton;
        # a texture absent from idle must still satisfy TMEM and relocation.
        records = self.labels['BorisWeaponsData.weapons']
        for weapon in load_weapons():
            record = records + weapon['id'] * 0x50
            for field in (0, 4):
                wrapper = self.rom.word(record + field)
                for address, first, _ in display_commands(model, wrapper):
                    if first == 0xDE000000:
                        self.assertIn(address + 4, relocations)
                        displays.add(target(model, address + 4))
        found = set()
        for display in displays:
            commands = list(display_commands(model, display))
            for position, (offset, first, _) in enumerate(commands):
                if first >> 24 != 0xFD:
                    continue
                self.assertEqual(first, 0xFD100000)
                self.assertIn(offset + 4, relocations, "Texture operand is absent from the native pointer chain")
                texture_offset = target(model, offset + 4)
                self.assertEqual(texture_offset, target(installed, offset + 4))
                self.assertEqual(texture_offset % 8, 0)
                self.assertGreaterEqual(texture_offset, self.profile["donor"]["character"]["bytes"])
                render_size = None
                for _, next_first, next_second in commands[position + 1:]:
                    if next_first >> 24 == 0xFD:
                        break
                    if next_first >> 24 == 0xF2 and (next_second >> 24) & 7 == 0:
                        render_size = next_second
                        break
                self.assertIsNotNone(render_size, "Texture image has no tile-0 size")
                width = ((render_size >> 12) & 0xfff) // 4 + 1
                height = (render_size & 0xfff) // 4 + 1
                length = width * height * 2
                self.assertLessEqual(length, 4096)
                self.assertLessEqual(texture_offset + length, len(model))
                self.assertEqual(model[texture_offset:texture_offset + length],
                                 installed[texture_offset:texture_offset + length])
                found.add((texture_offset, width, height))
        self.assertTrue(found, "No generated Boris textures are reachable from the compiled skeleton")

    def test_all_model_geometry_has_valid_cache_indices_and_quantized_triangles(self):
        model = self.compiled['character']
        self.assertLessEqual(len(model), 256000)
        relocations = set(chain(model, self.entries['character'].tbl))
        for field in relocations:
            self.assertLess(target(model, field), len(model))
        records = self.labels['BorisWeaponsData.weapons']
        displays = slapper_displays()
        for weapon in load_weapons():
            for field in (0, 4):
                wrapper = self.rom.word(records + weapon['id'] * 0x50 + field)
                for address, first, _ in display_commands(model, wrapper):
                    if first == 0xDE000000:
                        displays.add(target(model, address + 4))
        descriptor = self.profile['descriptor']
        for joint in self.profile['joints']:
            field = descriptor['high_offset'] + joint['index'] * descriptor['stride_bytes'] + 4
            if field in relocations:
                displays.add(target(model, field))
        count = 0
        for display in displays:
            cache = []
            for address, first, second in display_commands(model, display):
                if first >> 24 == 1:
                    size = (first >> 12) & 255
                    self.assertTrue(0 < size <= 30)
                    self.assertEqual(first & 255, size * 2)
                    self.assertIn(address + 4, relocations)
                    start = target(model, address + 4)
                    self.assertLessEqual(start + size * 16, len(model))
                    cache = [struct.unpack_from('>hhh', model, start + index * 16) for index in range(size)]
                elif first >> 24 == 5:
                    raw = [(first >> shift) & 255 for shift in (16, 8, 0)]
                    self.assertTrue(all(index % 2 == 0 and index // 2 < len(cache) for index in raw))
                    a, b, c = [cache[index // 2] for index in raw]
                    u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
                    self.assertTrue(any((u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])))
                    count += 1
        self.assertGreater(count, 1651, 'The full arsenal must add geometry to the accepted baseline')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledModelTests.__unittest_skip__ = False
    print(f"Compiled-ROM model checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
