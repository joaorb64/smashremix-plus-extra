"""Check generated visual references against the native relocation structures."""
import struct
import math
import unittest

from scripts.skellington_humanoid.model import build_model, packed_vertex_batches
from scripts.skellington_humanoid.profile import ROOT, chain, load_profile, read_donor, target
from skellington_model_display_audit import display_stream


def triangle(joint=1):
    return {"joint": joint, "vertices": [(0, 0, 0), (30, 0, 0), (0, 30, 0)],
            "color": [80, 160, 220, 255]}


class PackedVertexTests(unittest.TestCase):
    def test_complete_vertex_identity_preserves_uv_color_and_flag_seams(self):
        base = struct.pack(">hhhHhhBBBB", 1, 2, 3, 0, 0, 0, 10, 20, 30, 255)
        variants = [base]
        for offset in (7, 9, 11, 12, 13, 14, 15):
            variant = bytearray(base)
            variant[offset] ^= 1
            variants.append(bytes(variant))
        triangles = [(base, variant, base) for variant in variants]
        [(vertices, indices)] = list(packed_vertex_batches(triangles))
        self.assertEqual(vertices, tuple(variants))
        self.assertEqual([tuple(vertices[index] for index in face) for face in indices], triangles)

    def test_greedy_cache_flushes_before_31st_vertex_in_first_use_order(self):
        vertices = [struct.pack(">I", value) + bytes(12) for value in range(35)]
        triangles = [(vertices[0], vertices[index], vertices[index + 1]) for index in range(1, 34)]
        batches = list(packed_vertex_batches(triangles))
        self.assertEqual([len(cache) for cache, _ in batches], [30, 7])
        self.assertEqual(batches[0][0], tuple(vertices[:30]))
        self.assertEqual(batches[1][0], (vertices[0], *vertices[29:]))
        self.assertEqual([tuple(cache[index] for index in face) for cache, faces in batches for face in faces], triangles)
        self.assertEqual(batches, list(packed_vertex_batches(triangles)))

    def test_shared_vertices_do_not_limit_batches_to_ten_triangles(self):
        triangle = tuple(struct.pack(">I", index) + bytes(12) for index in range(3))
        [(vertices, indices)] = list(packed_vertex_batches([triangle] * 99))
        self.assertEqual(vertices, triangle)
        self.assertEqual(indices, ((0, 1, 2),) * 99)


@unittest.skipUnless((ROOT / "smashremix/roms/original.z64").exists(),
                     "Requires the locally owned upstream donor ROM")
class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources, cls.main, cls.model = read_donor(ROOT / "smashremix/roms/original.z64")
        cls.profile = load_profile()

    def build(self, triangles=None):
        return build_model(self.profile, self.main, self.model,
                           triangles if triangles is not None else [triangle()])

    def test_descriptor_points_directly_to_generated_gfx_and_vertex_buffer(self):
        main, model, report = self.build()
        dl = report["display_offsets"][1]
        descriptor = self.profile["descriptor"]
        for detail in ("high_offset", "low_offset"):
            field = descriptor[detail] + descriptor["stride_bytes"] + 4
            self.assertEqual(target(model, field), dl)
        # A wrapper would contain flags/pointer instead of a pipe-sync command.
        self.assertEqual(model[dl:dl + 8], bytes.fromhex("e700000000000000"))
        commands = [struct.unpack_from(">II", model, off)
                    for off in range(dl, len(model), 8)]
        vertex_commands = [(dl + i * 8, words) for i, words in enumerate(commands)
                           if words[0] >> 24 == 1]
        self.assertEqual(len(vertex_commands), 1)
        field = vertex_commands[0][0] + 4
        self.assertIn(field, chain(model, self.profile["donor"]["character"]["table_head"]))
        offset = target(model, field)
        vertices = [struct.unpack_from(">3h", model, offset + i * 16) for i in range(3)]
        self.assertEqual(vertices, [(0, 0, 0), (30, 0, 0), (0, 30, 0)])

    def test_head_variants_are_separate_and_projectile_reuses_normal_geometry(self):
        names = {joint['name']: joint['index'] for joint in self.profile['joints']}
        head, hand = names['head'], names['hand.R']
        triangles = [triangle(head), triangle(hand), dict(triangle(hand), role='held_head'),
                     dict(triangle(head), role='scare_head')]
        main, model, report = self.build(triangles)
        self.assertEqual(report['normal_head_display'], report['display_offsets'][head])
        self.assertNotEqual(report['scare_head_display'], report['normal_head_display'])
        descriptor = self.profile['descriptor']
        for detail in ('high_offset', 'low_offset'):
            self.assertEqual(target(model, descriptor[detail] + head * descriptor['stride_bytes'] + 4), report['normal_head_display'])
        wrapper = report['held_head_display']
        self.assertEqual(target(model, wrapper + 4), report['normal_hand_display'])
        self.assertEqual(target(model, wrapper + 12), report['variants']['held_head']['geometry_display_offset'])
        attributes = report['head_projectile_attributes']
        self.assertIn(attributes, chain(model, self.profile['donor']['character']['table_head']))
        projectile = report['projectile_head_display']
        self.assertEqual(target(model, attributes), projectile)
        self.assertEqual(struct.unpack_from('>I', model, projectile)[0], 0xDA380000)
        self.assertEqual(target(model, projectile + 4), report['projectile_translation_matrix'])
        self.assertEqual(target(model, projectile + 12), report['normal_head_display'])
        self.assertEqual(model[projectile + 16:projectile + 32],
                         bytes.fromhex('d838000200000040df00000000000000'))
        matrix = report['projectile_translation_matrix']
        whole = struct.unpack_from('>16h', model, matrix)
        self.assertEqual(whole[:12], (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0))
        self.assertEqual(whole[12:], (*[-v for v in report['projectile_head_center']], 1))
        self.assertEqual(model[matrix + 32:matrix + 64], bytes(32))
        # Rotating around the wrapper origin keeps the collider/visual centre
        # fixed instead of orbiting the fighter head's neck pivot.
        low, high = report['normal_head_bounds']['min'], report['normal_head_bounds']['max']
        center = report['projectile_head_center']
        for angle in (0, math.pi / 2, math.pi, math.pi * 1.5):
            x, y = center[0] + whole[12], center[1] + whole[13]
            self.assertAlmostEqual(x * math.cos(angle) - y * math.sin(angle), 0)
            self.assertAlmostEqual(x * math.sin(angle) + y * math.cos(angle), 0)
        for side, original in (('min', low), ('max', high)):
            self.assertEqual(report['projectile_head_bounds'][side],
                             [v-c for v, c in zip(original, center)])

    def test_every_hand_variant_and_electric_display_uses_its_owner(self):
        triangles = [triangle(i) for i in (1, 6, 12)]
        main, model, report = self.build(triangles)
        references = (self.profile["visuals"]["model_variants"] +
                      self.profile["visuals"]["electric_skeleton_displays"])
        for visual in references:
            pointer = target(main, visual["field"])
            if visual["joint"] in report["display_offsets"]:
                self.assertEqual(pointer, report["display_offsets"][visual["joint"]])
            else:
                self.assertEqual(model[pointer:pointer + 8], bytes.fromhex("df00000000000000"))
            self.assertGreaterEqual(pointer, len(self.model))

    def test_new_bone_geometry_adds_relocation_and_both_lods_share_bind(self):
        main, model, report = self.build([triangle(0)])
        descriptor = self.profile["descriptor"]
        fields = chain(model, self.profile["donor"]["character"]["table_head"])
        for detail in ("high_offset", "low_offset"):
            self.assertIn(descriptor[detail] + 4, fields)
            self.assertEqual(target(model, descriptor[detail] + 4), report["display_offsets"][0])
            for joint in self.profile["joints"]:
                offset = descriptor[detail] + joint["index"] * descriptor["stride_bytes"] + 8
                bind = joint["bind_local"]
                expected = struct.pack(">9f", *bind["translation"], *bind["rotation_radians"], *bind["scale"])
                self.assertEqual(model[offset:offset + 36], expected)

    def test_dependency_chains_and_native_material_data_remain_valid(self):
        main, model, report = self.build([triangle(6), triangle(12)])
        for name, old, new in (("main", self.main, main), ("character", self.model, model)):
            head = self.profile["donor"][name]["resource_head"]
            self.assertEqual(chain(old, head), chain(new, head))
            self.assertEqual(len(chain(new, head)), len(self.profile["donor"][name]["dependencies"]))
        for variant in self.profile["visuals"]["model_variants"]:
            # Engine MObj/costume-animation references are still live. Only the
            # direct Gfx target changes; generated Gfx overrides color/texture.
            for key in ("material_field", "costume_animation_field", "animation_field"):
                field = variant[key]
                self.assertEqual(main[field:field + 4], self.main[field:field + 4])
        original_main_internal = chain(self.main, self.profile["donor"]["main"]["table_head"])
        self.assertEqual(chain(main, self.profile["donor"]["main"]["table_head"]), original_main_internal)

    def test_identical_inputs_produce_identical_binaries(self):
        self.assertEqual(self.build([triangle(1), triangle(6)])[:2],
                         self.build([triangle(1), triangle(6)])[:2])

    def test_exported_indexed_stream_preserves_triangle_order_winding_and_colors(self):
        values = []
        for index in range(40):
            value = triangle()
            value["vertices"] = [(0, 0, 0), (30, index + 1, 0), (30, index + 2, 0)]
            if index % 2:
                value["vertices"].reverse()
            values.append(value)
        # The separate material must not reuse the prior color's cache entries.
        last = triangle()
        last["color"] = [90, 170, 230, 255]
        values.append(last)
        _, model, report = self.build(values)
        relocations = set(chain(model, self.profile["donor"]["character"]["table_head"]))
        _, triangles, loads = display_stream(model, report["display_offsets"][1], relocations, {})
        expected = [tuple(struct.pack(">hhhHhhBBBB", *xyz, 0, 0, 0, *value["color"])
                          for xyz in value["vertices"]) for value in values]
        self.assertEqual(triangles, expected)
        self.assertEqual(loads, [30, 14, 3])

    def test_rejects_nonfinite_out_of_range_and_collapsed_geometry(self):
        for vertices in ([(0, 0, 0), (float("nan"), 0, 0), (0, 30, 0)],
                         [(0, 0, 0), (40000, 0, 0), (0, 30, 0)],
                         [(0, 0, 0), (.1, 0, 0), (0, .1, 0)]):
            value = triangle()
            value["vertices"] = vertices
            with self.assertRaises(ValueError):
                self.build([value])

    def test_rejects_unmatched_donor(self):
        with self.assertRaisesRegex(ValueError, "donor differs"):
            build_model(self.profile, self.main, self.model + bytes(4), [triangle()])

    def test_rejects_invalid_material_bytes(self):
        value = triangle()
        value["color"][0] = 80.5
        with self.assertRaisesRegex(ValueError, "color|Color"):
            self.build([value])

    def test_rejects_oversized_geometry_before_packing_pointer_halfwords(self):
        with self.assertRaisesRegex(ValueError, "address space|relocation"):
            # Repeated vertices compress, but triangle commands still consume
            # address space and must fail before a relocation word is packed.
            self.build([triangle()] * 40000)


if __name__ == "__main__":
    unittest.main()
