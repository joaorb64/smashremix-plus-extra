"""Regression for the map bounds, promoted draw node and sphere's support ring."""
from pathlib import Path
import struct
import unittest

import numpy as np

from scripts.bomberman import bomb_floor
from scripts.bomberman.runtime.preview_hero_fireball_v2 import MF, geometry


PACKAGE = Path(__file__).resolve().parents[1] / 'extra_characters' / 'Bomberman'


class BombermanBombFloor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (PACKAGE / 'bomb.bin').read_bytes()
        # The test works from either checked-in version without an external ROM.
        if bomb_floor.sha(raw) == bomb_floor.R10_BOMB:
            old = bytearray(raw)
            struct.pack_into('>4h', old, 0x6a, *bomb_floor.R9_BOUNDS)
            raw = bytes(old)
        cls.r9 = raw
        cls.r10 = bomb_floor.with_ground_bounds(raw)

    def test_new_bounds_are_the_only_resource_change(self):
        self.assertEqual(bomb_floor.sha(self.r9), bomb_floor.R9_BOMB)
        self.assertEqual(bomb_floor.sha(self.r10), bomb_floor.R10_BOMB)
        self.assertEqual(self.r9[:0x6a], self.r10[:0x6a])
        self.assertEqual(self.r9[0x72:], self.r10[0x72:])
        self.assertEqual(struct.unpack_from('>4h',self.r10,0x6a),(168,0,-70,82))
        self.assertEqual(MF.chain(self.r9,0x40),MF.chain(self.r10,0x40))

    def test_visible_bottom_ring_sits_on_ground_at_authored_scale(self):
        ptr = MF.chain(self.r10,0x40)
        parent = ptr[0x40]
        child = parent + 44
        self.assertNotIn(parent + 4,ptr)
        self.assertEqual(struct.unpack_from('>I',self.r10,child)[0],1)
        self.assertEqual(struct.unpack_from('>9f',self.r10,child+8),(0.,)*6+(1.,)*3)
        tris,_ = geometry(self.r10,ptr,ptr[child+4])
        self.assertEqual(len(tris),174)
        vertex = np.unique(np.concatenate([tri[0] for tri in tris]),axis=0)
        ring = vertex[vertex[:,1]==-54]
        self.assertEqual(len(ring),12)
        self.assertEqual(np.min(vertex[:,1]),-60)
        self.assertEqual(np.ptp(vertex[:,0]),116)
        # 0x1B ignores the DObj's stored scale. 0x1C consumes all three axes.
        self.assertEqual(106 + np.min(vertex[:,1]),46)
        self.assertEqual(70 + np.max(ring[:,1])*bomb_floor.GROUND_SCALE,-.875)
        self.assertEqual(np.ptp(ring[:,0])*bomb_floor.GROUND_SCALE,68.25)
        self.assertEqual(np.ptp(vertex[:,0])*bomb_floor.GROUND_SCALE,152.25)
