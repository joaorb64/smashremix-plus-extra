"""Exercise textured geometry against native display commands and relocations."""
import copy
import struct
import unittest

from scripts.skellington_humanoid.model import build_model
from scripts.skellington_humanoid.profile import ROOT, chain, load_profile, read_donor, target
from skellington_model_display_audit import display_stream


def texture(width=8, height=4, **overrides):
    # Asymmetric, opaque RGBA5551 texels expose accidental row/byte swapping.
    result = {"width": width, "height": height,
              "rgba16": b"".join(struct.pack(">H", (i * 62 + 1) & 0xffff)
                                  for i in range(width * height)),
              "extension": "REPEAT", "filter": "Closest", "alpha": False}
    result.update(overrides)
    return result


def triangle(joint=1, material=None):
    result = {"joint": joint,
              "vertices": [(0, 0, 0), (30, 0, 0), (0, 30, 0)],
              "color": [255, 255, 255, 255]}
    if material is not None:
        result.update(texture=material, uv=[(0, 1), (1, 1), (0, 0)])
    return result


def display_commands(model, offset):
    """Read one direct display list, without misreading texture data as Gfx."""
    for field in range(offset, len(model) - 7, 8):
        word0, word1 = struct.unpack_from(">II", model, field)
        yield field, word0, word1
        if word0 == 0xDF000000:
            return
    raise AssertionError("Generated display list has no end command")


@unittest.skipUnless((ROOT / "smashremix/roms/original.z64").exists(),
                     "Requires the locally owned upstream donor ROM")
class TextureModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.main, cls.model = read_donor(ROOT / "smashremix/roms/original.z64")
        cls.profile = load_profile()

    def build(self, triangles):
        return build_model(self.profile, self.main, self.model, triangles)

    def commands(self, model, report, joint=1):
        return list(display_commands(model, report["display_offsets"][joint]))

    def test_rgba16_data_pointer_is_relocated_and_points_to_exact_texels(self):
        material = texture()
        _, model, report = self.build([triangle(material=material)])
        loads = [(field, w0, w1) for field, w0, w1 in self.commands(model, report)
                 if w0 >> 24 == 0xFD]
        self.assertEqual(len(loads), 1)
        field, word0, _ = loads[0]
        self.assertEqual(word0, 0xFD100000)  # RGBA, 16-bit, load-block image width=1.
        pointer = field + 4
        relocations = chain(model, self.profile["donor"]["character"]["table_head"])
        self.assertIn(pointer, relocations)
        offset = target(model, pointer)
        self.assertGreaterEqual(offset, len(self.model))
        self.assertEqual(offset % 8, 0)
        self.assertEqual(model[offset:offset + len(material["rgba16"])], material["rgba16"])

    def test_dimensions_load_block_stride_wrap_masks_and_both_render_tiles(self):
        # GoldenEye's actual small textures, plus a clamp-only non-power size.
        for width, height, extension in ((32, 64, "REPEAT"), (32, 32, "REPEAT"),
                                         (32, 48, "EXTEND"), (48, 32, "EXTEND"),
                                         (32, 16, "REPEAT"), (12, 3, "EXTEND")):
            with self.subTest(width=width, height=height, extension=extension):
                _, model, report = self.build([triangle(material=texture(
                    width, height, extension=extension))])
                commands = self.commands(model, report)
                load = [(a, b) for _, a, b in commands if a >> 24 == 0xF3]
                self.assertEqual(len(load), 1)
                self.assertEqual((load[0][1] >> 24) & 7, 7)
                self.assertEqual((load[0][1] >> 12) & 0xfff, width * height - 1)
                self.assertEqual(load[0][1] & 0xfff, (2048 + width // 4 - 1) // (width // 4))
                tiles = {(b >> 24) & 7: (a, b) for _, a, b in commands
                         if a >> 24 == 0xF5 and ((b >> 24) & 7) != 7}
                sizes = {(b >> 24) & 7: (a, b) for _, a, b in commands if a >> 24 == 0xF2}
                self.assertEqual(set(tiles), {0, 1})
                self.assertEqual(set(sizes), {0, 1})
                for index in (0, 1):
                    a, b = tiles[index]
                    self.assertEqual((a >> 21) & 7, 0)  # RGBA
                    self.assertEqual((a >> 19) & 3, 2)  # 16-bit
                    self.assertEqual((a >> 9) & 0x1ff, width // 4)
                    self.assertEqual(a & 0x1ff, 0)  # TMEM base
                    self.assertEqual((b >> 8) & 3, 0 if extension == "REPEAT" else 2)
                    self.assertEqual((b >> 18) & 3, 0 if extension == "REPEAT" else 2)
                    self.assertEqual((b >> 4) & 15, width.bit_length() - 1 if extension == "REPEAT" else 0)
                    self.assertEqual((b >> 14) & 15, height.bit_length() - 1 if extension == "REPEAT" else 0)
                    self.assertEqual((sizes[index][1] >> 12) & 0xfff, (width - 1) * 4)
                    self.assertEqual(sizes[index][1] & 0xfff, (height - 1) * 4)

    def test_uvs_use_top_row_origin_and_native_signed_five_fractional_bits(self):
        value = triangle(material=texture())
        value["uv"] = [(0.125, 0.75), (1, 1), (-0.25, 0)]
        _, model, report = self.build([value])
        loads = [field for field, a, _ in self.commands(model, report) if a >> 24 == 1]
        self.assertEqual(len(loads), 1)
        vertices = target(model, loads[0] + 4)
        self.assertEqual([struct.unpack_from(">hh", model, vertices + i * 16 + 8)
                          for i in range(3)], [(32, 32), (256, 0), (-64, 128)])

    def test_packed_cache_reuses_complete_vertices_but_preserves_repeating_uv_seams(self):
        first = triangle(material=texture())
        second = copy.deepcopy(first)
        second["uv"][0] = (-0.25, 1.5)
        _, model, report = self.build([first, second, first])
        relocations = set(chain(model, self.profile["donor"]["character"]["table_head"]))
        images = {item["offset"]: item for item in report["textures"]}
        _, triangles, loads = display_stream(model, report["display_offsets"][1], relocations, images)
        self.assertEqual(loads, [4])
        self.assertEqual(triangles[0], triangles[2])
        self.assertEqual(triangles[0][1:], triangles[1][1:])
        self.assertEqual(triangles[0][0][:8], triangles[1][0][:8])
        self.assertEqual(struct.unpack_from(">hh", triangles[0][0], 8), (0, 0))
        self.assertEqual(struct.unpack_from(">hh", triangles[1][0], 8), (-64, -64))

    def test_identical_texture_pixels_are_stored_once_across_joints(self):
        material = texture()
        _, model, report = self.build([triangle(1, material), triangle(6, copy.deepcopy(material))])
        references = [target(model, field + 4) for joint in (1, 6)
                      for field, a, _ in self.commands(model, report, joint) if a >> 24 == 0xFD]
        self.assertEqual(len(references), 2)
        self.assertEqual(references[0], references[1])

    def test_mixed_materials_set_per_draw_state_and_disable_alpha_on_exit(self):
        cutout = texture(alpha=True)
        cutout["rgba16"] = b"\0\0" + cutout["rgba16"][2:]
        opaque = texture(8, 2)
        flat = triangle()
        flat["color"] = [10, 20, 30, 255]
        values = [triangle(material=cutout), flat, triangle(material=opaque)]
        # Put solid geometry on both sides of the texture sort order. Varying
        # input order alone would still exercise only a leading flat material.
        values[0]["color"] = values[2]["color"] = [100, 110, 120, 255]
        for flat_color, order in (([10, 20, 30, 255], values),
                                 ([200, 210, 220, 255], list(reversed(values)))):
            flat["color"] = flat_color
            with self.subTest(flat_color=flat_color):
                _, model, report = self.build(order)
                commands = self.commands(model, report)
                alpha, enabled, vertices, current_texture = None, None, None, None
                seen = set()
                for field, a, b in commands:
                    if a == 0xE2001E01:
                        alpha = b
                    elif a >> 24 == 0xD7:
                        enabled = bool(a & 2)
                    elif a >> 24 == 0xFD:
                        start = target(model, field + 4)
                        current_texture = model[start:start + 2]
                    elif a >> 24 == 1:
                        vertices = target(model, field + 4)
                    elif a >> 24 == 5:
                        color = tuple(model[vertices + 12:vertices + 16])
                        if color == tuple(flat["color"]):
                            seen.add("flat")
                            self.assertFalse(enabled)
                            self.assertEqual(alpha, 0)
                        else:
                            self.assertTrue(enabled)
                            is_cutout = current_texture == b"\0\0"
                            seen.add("cutout" if is_cutout else "opaque")
                            self.assertEqual(alpha, int(is_cutout))
                    elif a == 0xDF000000:
                        self.assertEqual(alpha, 0, "Alpha threshold leaked into subsequent native geometry")
                self.assertEqual(seen, {"flat", "cutout", "opaque"})
                thresholds = [b & 255 for _, a, b in commands if a == 0xF9000000]
                self.assertIn(128, thresholds)

    def test_filter_selection_and_repeated_builds_are_deterministic(self):
        for interpolation, expected in (("Closest", 0), ("Linear", 0x2000)):
            with self.subTest(interpolation=interpolation):
                values = [triangle(material=texture(filter=interpolation)), triangle(6)]
                before = copy.deepcopy(values)
                first = self.build(values)
                self.assertEqual(first, self.build(values))
                self.assertEqual(values, before, "Serialization mutated authored input")
                settings = [b for _, a, b in self.commands(first[1], first[2]) if a == 0xE3001201]
                self.assertIn(expected, settings)

    def test_invalid_native_texture_dimensions_and_payloads_fail(self):
        invalid = [texture(0, 4), texture(6, 4, extension="EXTEND"),
                   texture(64, 64), texture(2048, 1, extension="EXTEND"),
                   texture(1000, 2, extension="EXTEND"),
                   texture(12, 3), texture(rgba16=b"\0\1"),
                   dict(texture(), width=8.0), texture(extension="MIRROR"),
                   texture(filter="Cubic"), texture(alpha="yes")]
        for material in invalid:
            with self.subTest(material={key: value for key, value in material.items() if key != "rgba16"}):
                with self.assertRaises(ValueError):
                    self.build([triangle(material=material)])

    def test_missing_nonfinite_and_unrepresentable_uvs_fail(self):
        for coordinates in (None, [], [(0, 0)] * 2,
                            [(0, 0), (1, 0), (float("nan"), 1)],
                            [(0, 0), (1, 0), (0, float("inf"))],
                            [(0, 0), (1, 0), (128, 1)],
                            [(0, 0), (1, 0), (0, 0, 1)]):
            value = triangle(material=texture())
            if coordinates is None:
                del value["uv"]
            else:
                value["uv"] = coordinates
            with self.subTest(coordinates=coordinates):
                with self.assertRaises(ValueError):
                    self.build([value])


if __name__ == "__main__":
    unittest.main()
