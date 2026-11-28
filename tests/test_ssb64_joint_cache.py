"""Round-trip real emitted GBI seams through the existing 32-slot decoder."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/ssb64_model'))
import import_fighter as IF
import gbi_writer as GW
import model_files as MF


class FlatMaterial:
    w = h = 1
    lit = cutout = False
    mobj = None
    state = ()

    def uses_mobj(self):
        return False

    def special(self):
        return False

    def state_commands(self):
        return ()

    def block(self, index):
        return b'', []


class FlatMaterials:
    flip_v = False

    def get(self, name):
        return FlatMaterial()

    def has(self, name):
        return True

    def order(self, names):
        return sorted(names)


def fixture(triangles):
    owners = [j for tri in triangles for j in tri]
    positions = np.array([(i * 3, i % 7, i % 5) for i in range(len(owners))], float)
    return dict(name='three-owner-source-seam', pos=positions,
                nrm=np.tile([0., 0., 1.], (len(owners), 1)),
                uv=np.zeros((len(owners), 2)), col=np.ones((len(owners), 4)),
                joint=owners,
                tris=[('flat', (i, i + 1, i + 2)) for i in range(0, len(owners), 3)])


def emit(obj, maximum=2):
    matrices = [np.eye(4) for _ in range(28)]
    for i, matrix in enumerate(matrices):
        matrix[:3, 3] = [i * 10, i * 2, -i * 3]
    blob = GW.Blob(16)
    displays, _ = IF.build_joints([obj], matrices, FlatMaterials(), blob, b'',
                                  lambda data: blob.add(data), max_triangle_joints=maximum)
    fighter = SimpleNamespace(char=bytes(16) + bytes(blob.b), char_int=dict(blob.ptrs))
    geometry, cache = MF.decode_model(fighter, [], {}, sorted(displays.items()))
    return geometry, cache, matrices


class NativeJointCacheTests(unittest.TestCase):
    def test_default_rejects_three_owners(self):
        with self.assertRaisesRegex(SystemExit, 'max two'):
            emit(fixture([(1, 15, 18)]))

    def test_three_real_cached_owners_survive_without_own_triangles(self):
        # Actual Godzilla hip/tail/thigh owner IDs. Neither earlier joint has
        # its own face: its matrix must still load its seam vertex first.
        obj = fixture([(1, 15, 18)])
        model, cache, matrices = emit(obj, 3)
        self.assertEqual(len(model.tris), 1)
        self.assertEqual(len(cache), 32)
        corners = model.tris[0].corners
        self.assertEqual([c[0] for c in corners], [1, 15, 18])
        for source, corner in zip(obj['pos'], corners):
            actual = matrices[corner[0]] @ np.array([*corner[1], 1.])
            np.testing.assert_array_equal(actual[:3], source)

    def test_one_and_two_owner_faces_still_decode_on_default_path(self):
        obj = fixture([(1, 1, 1), (15, 15, 15), (1, 15, 15)])
        model, cache, matrices = emit(obj)
        self.assertEqual(len(model.tris), 3)
        self.assertEqual(len(cache), 32)
        self.assertEqual(sorted(tuple(c[0] for c in t.corners) for t in model.tris),
                         [(1, 1, 1), (1, 15, 15), (15, 15, 15)])

    def test_three_owner_extension_preserves_existing_cache_reserve(self):
        with self.assertRaisesRegex(SystemExit, 'too many shared vertices'):
            emit(fixture([(1, 15, 18)] * 12), 3)


if __name__ == '__main__':
    unittest.main()
