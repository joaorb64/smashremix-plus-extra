"""Task root versus embedded reset-list control; no native/ROM execution."""
import struct
import unittest
from scripts.subzero.native_draw_trace import trace_draw


class SubZeroActualTaskRootTests(unittest.TestCase):
    def test_task_wrapper_reaches_geometry_which_reset_sublist_does_not(self):
        memory = bytearray(0x6000)
        def put(at, commands):
            for i, words in enumerate(commands):
                struct.pack_into('>II', memory, at+i*8, *words)
        # syTaskman's actual wrapper shape: call reset, tail-branch draw chain.
        put(0x1000, [(0xDE000000, 0x80001100), (0xDE010000, 0x80001200)])
        put(0x1100, [(0xDF000000, 0)])
        put(0x1200, [(0xDA380007, 0x80005000), (0xDA380003, 0x80005000),
                     (0xDE000000, 0x80002000), (0xDF000000, 0)])
        put(0x2000, [(0x01003006, 0x80004000), (0x05000204, 0), (0xDF000000, 0)])
        fixed = [65536 if i in (0, 5, 10, 15) else 0 for i in range(16)]
        struct.pack_into('>32H', memory, 0x5000,
                         *[(v >> 16) & 65535 for v in fixed], *[v & 65535 for v in fixed])
        def read(at, length):
            at &= 0x1fffffff
            if not 0 <= at <= len(memory)-length:
                raise ValueError('Fixture extent')
            return bytes(memory[at:at+length])
        nodes = [dict(dl=0x80002000, joint='head')]
        wrong = trace_draw(read, [dict(begin=0x80001100, bytes=8)], nodes)
        actual = trace_draw(read, [dict(begin=0x80001000, bytes=16)], nodes)
        self.assertEqual(wrong['own_triangles'], 0)
        self.assertEqual(actual['own_triangles'], 1)
        self.assertEqual(actual['triangles'][0]['cache_indices'], [0, 1, 2])
        self.assertEqual(actual['vertex_loads'][0]['modelview_tokens'], [1])


if __name__ == '__main__':
    unittest.main()
