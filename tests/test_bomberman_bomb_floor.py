"""Regression for the map bounds, promoted draw node and sphere's support ring."""
from pathlib import Path
import struct
import unittest

import numpy as np

from scripts.bomberman import bomb_floor, bomb_tilt, bomb_wick
from scripts.bomberman.runtime.preview_hero_fireball_v2 import MF, geometry


PACKAGE = Path(__file__).resolve().parents[1] / 'extra_characters' / 'Bomberman'


class BombermanBombFloor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (PACKAGE / 'bomb.bin').read_bytes()
        if bomb_floor.sha(raw) == bomb_tilt.R14_BOMB:
            raw = bomb_tilt.prior(raw)
        if bomb_floor.sha(raw) == bomb_wick.R12_BOMB:
            raw = bomb_wick.prior(raw)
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

    def test_r12_reuses_the_grounded_sphere_and_tapers_the_wick_tip(self):
        raw, metadata = bomb_wick.stage(self.r10)
        self.assertEqual(bomb_wick.prior(raw), self.r10)
        self.assertEqual(raw[:bomb_wick.WICK], self.r10[:bomb_wick.WICK])
        self.assertEqual(raw[bomb_wick.END:], self.r10[bomb_wick.END:])
        ptrs = MF.chain(raw, 0x40)
        self.assertEqual(ptrs, MF.chain(self.r10, 0x40))
        mesh, _ = geometry(raw, ptrs, ptrs[ptrs[0x40] + 48])
        self.assertEqual(len(mesh), 174)
        shaft = np.unique(np.concatenate([tri[0] for tri in mesh[144:156]]), axis=0)
        rings = [shaft[shaft[:,1] == y] for y in (56, 76)]
        for ring in rings:
            self.assertEqual(len(ring), 6)
            self.assertEqual(np.ptp(ring[:,0]), 6)
        np.testing.assert_array_equal(rings[1].mean(axis=0)-rings[0].mean(axis=0), [7,20,0])
        self.assertAlmostEqual(metadata['shaft_tilt_degrees'], 20, delta=1)
        flame = np.unique(np.concatenate([tri[0] for tri in mesh[156:]]), axis=0)
        np.testing.assert_array_equal(np.unique(flame[:,1]), [76,82,91])
        self.assertEqual(np.ptp(flame[flame[:,1] == 82,0]),10)
        np.testing.assert_array_equal(flame[flame[:,1] == 91],[[12,91,-1]])
        for tri in mesh[144:]:
            p = tri[0]
            self.assertGreater(np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0])),0)

    def test_r14_rolls_the_shell_shading_and_radial_wick_together(self):
        old,_=bomb_wick.stage(self.r10)
        raw,_=bomb_tilt.stage(old)
        self.assertEqual(bomb_tilt.prior(raw),old)
        self.assertEqual(raw[:bomb_tilt.FIRST_VERTEX],old[:bomb_tilt.FIRST_VERTEX])
        self.assertEqual(raw[bomb_wick.END:],old[bomb_wick.END:])
        for at in range(bomb_tilt.FIRST_VERTEX,bomb_wick.END,16):
            self.assertEqual(raw[at+6:at+16],old[at+6:at+16])
        pre,post=bomb_tilt.axes(old,old),bomb_tilt.axes(raw,old)
        self.assertEqual(pre['equator_degrees'],0)
        self.assertGreater(pre['wick_normal_error_degrees'],18)
        self.assertAlmostEqual(post['equator_degrees'],-20,delta=.6)
        self.assertAlmostEqual(post['wick_axis_degrees'],post['shell_axis_degrees'],places=6)
        self.assertLess(post['wick_normal_error_degrees'],.6)

    def test_r14_support_is_a_wide_surface_intersection_on_both_slope_directions(self):
        from scripts.bomberman.verify_bomb_floor import footprint
        old,_=bomb_wick.stage(self.r10)
        raw,_=bomb_tilt.stage(old)
        tris,_=geometry(raw,MF.chain(raw,0x40),bomb_wick.END)
        matrix=np.diag([bomb_floor.GROUND_SCALE]*3+[1.])
        matrix[1,3]=70.
        for slope in (0.,.00155682,-.1,.1):
            normal=np.array([slope,1.,0.])
            sample=dict(floor=[0.,0.,0.],normal=normal/np.linalg.norm(normal))
            with self.subTest(slope=slope):
                row=footprint(tris,matrix,sample,rolled=True)
                self.assertEqual(row['shell_surface_samples'],6480)
                self.assertGreater(row['floor_intersection_points'],12)
                self.assertGreater(row['samples_touching_or_below_floor'],350)
                self.assertTrue(-10<row['lowest_triangle_distance']<-7)
                self.assertTrue(60<row['floor_section_width']<71)
                self.assertTrue(63<row['floor_section_depth']<72)
