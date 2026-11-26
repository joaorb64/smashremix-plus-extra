"""Independently decode draw geometry to guard the Lick cavity correction."""
from collections import Counter, defaultdict
import hashlib
import json
import struct
import unittest

from scripts.build_gengar_presentation import PACKAGE, CHARACTER, CONTRACT, source_layout
from scripts.build_gengar_articulated_model import target
from scripts.gengar_mesh_partition import load_partition
from scripts.gengar_runtime_layout import SMD


def drawn_triangles(stream, start, vertex_data, material_by_palette=None):
    """Decode F3DEX2 VTX/TRI commands, independent of the resource builder."""
    vertices, material, triangles = {}, None, []
    cursor = start
    while True:
        w0, w1 = struct.unpack_from('>II', stream, cursor)
        opcode = w0 >> 24
        if opcode == 0xDF:
            return triangles
        if opcode == 0xFD and w0 == 0xFD100000 and material_by_palette is not None:
            material = material_by_palette[target(stream, cursor + 4)]
        elif opcode == 0x01:
            count = (w0 >> 12) & 255
            first = ((w0 >> 1) & 127) - count
            pointer = target(stream, cursor + 4)
            for index in range(count):
                vertices[first + index] = vertex_data[pointer + index * 16:pointer + (index + 1) * 16]
        elif opcode in (0x05, 0x06):
            indices = [((w0 >> shift) & 255) // 2 for shift in (16, 8, 0)]
            triangles.append((material, tuple(vertices[index] for index in indices)))
            if opcode == 0x06:
                indices = [((w1 >> shift) & 255) // 2 for shift in (16, 8, 0)]
                triangles.append((material, tuple(vertices[index] for index in indices)))
        cursor += 8
        if cursor >= len(stream):
            raise AssertionError('unterminated display')


class GengarTongueGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.character = CHARACTER.read_bytes()
        cls.presentation = (PACKAGE / 'presentation.bin').read_bytes()
        cls.metadata = json.loads((PACKAGE / 'assets/presentation.json').read_text())
        textures, cls.displays = source_layout(cls.character)
        cls.palette_material = {offset: entry['material'] for offset, entry in textures.items()}

    def test_source_cavity_is_separate_from_the_working_tongue(self):
        triangles, _ = load_partition(SMD)
        tongue = [triangle for triangle in triangles if triangle.owner == 15]
        incidence = defaultdict(set)
        for index, triangle in enumerate(tongue):
            for corner in triangle.corners:
                incidence[tuple(round(v, 6) for v in corner[1:4])].add(index)
        remaining, components = set(range(len(tongue))), []
        while remaining:
            pending, component = [min(remaining)], set()
            while pending:
                index = pending.pop()
                if index in component:
                    continue
                component.add(index)
                for corner in tongue[index].corners:
                    pending.extend(incidence[tuple(round(v, 6) for v in corner[1:4])] - component)
            remaining -= component
            components.append([tongue[index] for index in component])
        self.assertEqual(sorted(map(len, components)), [16, 38])
        cavity = next(component for component in components if len(component) == 16)
        surface = next(component for component in components if len(component) == 38)
        self.assertEqual({triangle.material for triangle in cavity}, {1})
        self.assertEqual(Counter(triangle.material for triangle in surface), {2: 9, 3: 29})
        self.assertEqual(sorted(triangle.source_index for triangle in cavity), list(range(598, 614)))
        self.assertEqual(sorted(triangle.source_index for triangle in surface), list(range(614, 652)))

    def test_every_costume_keeps_exact_main_tongue_and_omits_only_cavity_draws(self):
        source_start, _ = self.displays[15]
        canonical = drawn_triangles(self.character, source_start + 8, self.character, self.palette_material)
        self.assertEqual(Counter(material for material, _ in canonical), {1: 16, 2: 9, 3: 29})
        expected = [vertices for material, vertices in canonical if material in (2, 3)]
        for costume in range(8):
            for expression in range(4):
                with self.subTest(costume=costume, expression=expression):
                    start = self.metadata['variants'][f'{costume}:{expression}:15']
                    actual = drawn_triangles(self.presentation, start + 8, self.character)
                    self.assertEqual([vertices for _, vertices in actual], expected)

    def test_all_other_body_parts_retain_every_exact_drawn_triangle(self):
        for joint, (start, _) in self.displays.items():
            if joint == 15:
                continue
            expected = [vertices for _, vertices in drawn_triangles(self.character, start, self.character)]
            for costume in range(8):
                for expression in range(4):
                    actual_start = self.metadata['variants'][f'{costume}:{expression}:{joint}']
                    actual = drawn_triangles(self.presentation, actual_start, self.character)
                    self.assertEqual([vertices for _, vertices in actual], expected)

    def test_model_abi_and_animation_contract_remain_pinned(self):
        self.assertEqual(hashlib.sha256(self.character).hexdigest(), CONTRACT['outputs']['character']['sha256'])
        info = self.metadata['tongue_surface_filter']
        self.assertEqual((info['omitted_triangles'], info['retained_triangles']), (16, 38))
        self.assertTrue(info['canonical_model_unchanged'])


if __name__ == '__main__':
    unittest.main()
