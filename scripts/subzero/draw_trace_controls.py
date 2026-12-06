"""Pure captured-command controls: no ROM, native execution or package edits."""
import struct
import unittest
from scripts.subzero.native_draw_trace import trace_draw


class SubZeroDrawTraceTests(unittest.TestCase):
    def fixture(self, triangle=0x05000204, projection=True, override=None):
        memory = bytearray(0x4000)
        def put(at, words):
            for i, (a, b) in enumerate(words):
                struct.pack_into('>II', memory, at+i*8, a, b)
        # Genuine F3DEX2 macro encodings: LOAD/projection then LOAD/modelview.
        prefix = [(0xDA380007, 0x80003000)] if projection else []
        prefix += [(0xDA380003, 0x80003000)]
        prefix += [(0xDE000000, 0x80002000), (0xDF000000, 0)]
        put(0x1000, prefix)
        put(0x2000, override or [(0x01003006, 0x80002800), (triangle, 0), (0xDF000000, 0)])
        fixed = [65536, 0, 0, 0, 0, 65536, 0, 0, 0, 0, 65536, 0, -16384, 0, 0, 65536]
        struct.pack_into('>32H', memory, 0x3000,
                         *[(v >> 16) & 65535 for v in fixed], *[v & 65535 for v in fixed])
        for i, point in enumerate([(0, 0, 0), (1, 0, 0), (0, 1, 0)]):
            struct.pack_into('>hhhHhhBBBB', memory, 0x2800+i*16, *point, 0, 0, 0, 255, 255, 255, 255)
        def read(at, n):
            at &= 0x1fffffff
            if not 0 <= at <= len(memory)-n:
                raise ValueError('Fixture read extent')
            return bytes(memory[at:at+n])
        return lambda: trace_draw(read, [dict(begin=0x80001000, bytes=len(prefix)*8)],
                                 [dict(dl=0x80002000, joint='head')])

    def test_actual_words_and_cache_load_provenance(self):
        result = self.fixture()()
        self.assertEqual(result['own_triangles'], 1)
        self.assertEqual(result['triangles'][0]['cache_indices'], [0, 1, 2])
        self.assertEqual(result['vertex_loads'][0]['modelview_tokens'], [1])
        self.assertEqual(result['matrices'][0]['flags'], 6)
        self.assertEqual(result['matrices'][1]['flags'], 2)
        self.assertEqual(result['matrices'][1]['native_fixed_values'][12], -.25)
        self.assertFalse(result['RSP_fixed_point_transform_or_GPU_execution'])

    def test_uninitialized_corner_rejected(self):
        with self.assertRaisesRegex(ValueError, 'uninitialized'):
            self.fixture(triangle=0x05000206)()

    def test_missing_camera_not_silently_assumed(self):
        with self.assertRaisesRegex(ValueError, 'camera'):
            self.fixture(projection=False)()

    def test_matrix_pop_underflow_rejected(self):
        with self.assertRaisesRegex(ValueError, 'underflow'):
            self.fixture(override=[(0xD8380002, 64), (0xDF000000, 0)])()

    def test_unsupported_vertex_modification_rejected(self):
        with self.assertRaisesRegex(ValueError, 'stateful'):
            self.fixture(override=[(0x02000000, 0), (0xDF000000, 0)])()


if __name__ == '__main__':
    unittest.main()
