import struct
import unittest

from smashremix_extra import ge_bin
from smashremix_extra.stage import displaylist

DOBJ, DL, VTX = 0x10, 0x100, 0x200
SYNC, END = (0xE7000000, 0), (0xDF000000, 0)
OPAQUE = (0xE200001C, 0x00552078)
CUTOUT = (0xE200001C, 0x00553078)
COMBINE = (0xFC121824, 0xFF33FFFF)
LIGHTING_OFF, LIGHTING_ON = (0xD9FDFFFF, 0), (0xD9FFFFFF, 0x00020000)


def vtx(count, first=0, source=0):
    return (0x01000000 | count << 12 | (first + count) << 1, ("ptr", VTX + 16 * source))


def tri(a, b, c):
    return (0x05000000 | a << 17 | b << 9 | c << 1, 0)


def model(cmds, extra_targets=()):
    """A file with one DObjDesc drawing `cmds`. -> (data, chain head)"""
    d = bytearray(0x600)
    struct.pack_into(">I", d, DOBJ + 0x2C, 0x12)
    nodes = [(DOBJ + 4, DL)]
    for i, (w0, w1) in enumerate(cmds):
        if isinstance(w1, tuple):
            nodes.append((DL + 8 * i + 4, w1[1]))
            w1 = 0
        struct.pack_into(">II", d, DL + 8 * i, w0, w1)
    nodes += [(0x580 + 4 * i, t) for i, t in enumerate(extra_targets)]
    for i, (field, target) in enumerate(nodes):
        nxt = nodes[i + 1][0] // 4 if i + 1 < len(nodes) else 0xFFFF
        struct.pack_into(">HH", d, field, nxt, target // 4)
    return bytes(d), nodes[0][0]


def read(res):
    target = {n.field: n.target for n in ge_bin.walk_chain(res.data, res.head)}
    return [(w0, ("ptr", target[o + 4]) if o + 4 in target else w1)
            for o, w0, w1 in ge_bin.read_dl(res.data, DL)]


def clean(cmds, **kw):
    data, head = model(cmds, **kw)
    res = displaylist.optimize(data, head, [DOBJ])
    assert len(res.data) == len(data)
    return res


class StageDisplayListTests(unittest.TestCase):
    def test_removes_repeated_and_overwritten_state(self):
        res = clean([SYNC, CUTOUT, OPAQUE, COMBINE, vtx(3), tri(0, 1, 2),
                     SYNC, OPAQUE, COMBINE, SYNC, OPAQUE, tri(2, 1, 0), END])
        self.assertEqual(read(res), [SYNC, OPAQUE, COMBINE, vtx(3), tri(0, 1, 2),
                                     SYNC, tri(2, 1, 0), END])

    def test_keeps_the_state_left_at_the_end(self):
        cmds = [SYNC, OPAQUE, vtx(3), tri(0, 1, 2), SYNC, CUTOUT, END]
        self.assertEqual(read(clean(cmds)), cmds)

    def test_keeps_geometry_mode_that_only_vertices_use(self):
        cmds = [LIGHTING_OFF, vtx(3), LIGHTING_ON, tri(0, 1, 2), END]
        self.assertEqual(read(clean(cmds)), cmds)

    def test_keeps_sync_between_a_draw_and_a_change(self):
        cmds = [SYNC, OPAQUE, vtx(3), tri(0, 1, 2), SYNC, CUTOUT, tri(0, 1, 2), END]
        self.assertEqual(read(clean(cmds)), cmds)

    def test_material_call_makes_state_unknown(self):
        call = (0xDE000000, 0x0E000000)
        cmds = [SYNC, OPAQUE, call, OPAQUE, vtx(3), tri(0, 1, 2), END]
        self.assertEqual(read(clean(cmds)), cmds)

    def test_loads_only_used_vertices_into_the_same_slots(self):
        res = clean([vtx(31), tri(10, 11, 12), END])
        self.assertEqual(read(res), [vtx(3, first=10, source=10), tri(10, 11, 12), END])
        self.assertEqual(res.vertices, (31, 3))

    def test_splits_a_load_only_when_there_is_room(self):
        body = [vtx(31), tri(0, 1, 30), END]
        self.assertEqual(clean(body).vertices, (31, 31))
        res = clean([SYNC, SYNC] + body)
        self.assertEqual(read(res), [SYNC, vtx(2), vtx(1, first=30, source=30), tri(0, 1, 30), END])

    def test_leaves_unknown_commands_and_shared_tails_alone(self):
        double = [SYNC, SYNC, vtx(3), tri(0, 1, 2)]
        for cmds, kw in (([(0x03000000, 0)] + double + [END], {}),
                         (double + [END], {"extra_targets": (DL + 0x10,)})):
            data, head = model(cmds, **kw)
            res = displaylist.optimize(data, head, [DOBJ])
            self.assertEqual((res.data, res.skipped), (data, 1))


if __name__ == "__main__":
    unittest.main()
