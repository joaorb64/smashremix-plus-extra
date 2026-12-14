"""Native body/source texture regression; no generated export or GPU required.

Decode actual display-list material associations and all their RGBA16 pixels.
This catches the Shape/Shape.001/Shape.015 name collision even if export/build
succeeds: an all-pink body cannot satisfy original torso/limb texture identity.

Default input is the installed package. BOMBERMAN_MODEL_INPUT may explicitly
name a saved generic decode folder for a negative control; that folder's saved
native pair is read directly, rather than trusting its PNGs or material names.
"""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/ssb64_model'))
import model_files as MF

PACKAGE = ROOT / 'extra_characters/Bomberman'
SOURCE = PACKAGE / 'source/Bomberman (Hero 64)'
SPRITES = {'Shape_IndexedFaceSet.006', 'Shape_IndexedFaceSet.009', 'Shape_IndexedFaceSet.016'}


def load_native(folder):
    """Explicit native input, either package or a saved generic decode pair."""
    if (folder / 'config.yaml').exists():
        cfg = yaml.safe_load((folder / 'config.yaml').read_text())
        mi, me = [int(str(v), 16) for v in cfg['offsets']['main']]
        ci = int(str(cfg['offsets']['character'][0]), 16)
        return MF.load(folder / 'main.bin', folder / 'character.bin', mi, me, ci)
    man = json.loads((folder / 'manifest.json').read_text())
    files = man['fighter_files']
    return MF.load(folder / files['main'], folder / files['char'],
        files['main_int_head'], files['main_ext_head'], files['char_int_head'],
        {int(k): v for k, v in files.get('char_ext', {}).items()})


def source_associations():
    """Read original OBJ faces/MTL maps, with the reviewed normal-shoe fix."""
    maps, current = {}, None
    for line in (SOURCE / 'Bomberman (T-Pose).mtl').read_text().splitlines():
        parts = line.split(maxsplit=1)
        if not parts:
            continue
        if parts[0] == 'newmtl':
            current = parts[1]
        elif parts[0] == 'map_Kd':
            # Both original MTLs point shoes at the blue shocked image. The
            # fitted normal look deliberately uses original root Shoes.png.
            maps[current] = Path(parts[1]).name
    profile = json.loads((PACKAGE / 'profile.json').read_text())
    if profile['schema'] != 'bomberman-mario-25-v1':
        raise ValueError('Unreviewed source joint contract')
    joint_of = profile['object_joint_suffixes']
    expected, obj, material = defaultdict(Counter), None, None
    for line in (SOURCE / 'Bomberman (T-Pose).obj').read_text().splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == 'o':
            obj = parts[1]
        elif parts[0] == 'usemtl':
            material = parts[1]
        elif parts[0] == 'f' and obj not in SPRITES:
            if len(parts) != 4:
                raise ValueError('Expected the original triangulated source')
            joint = joint_of[obj.removeprefix('Shape_IndexedFaceSet')]
            expected[joint][maps[material]] += 1
    return dict(expected)


def rgba16_source(path):
    """Independent source quantization into the body's native row convention."""
    pixels = np.array(Image.open(path).convert('RGBA'), dtype=np.uint16)[::-1]
    r, g, b, a = [pixels[:, :, n] for n in range(4)]
    words = np.where(a >= 128, ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | 1, 0)
    return np.stack((((words >> 11) & 31) * 255 // 31,
                     ((words >> 6) & 31) * 255 // 31,
                     ((words >> 1) & 31) * 255 // 31,
                     (words & 1) * 255), axis=2).astype(np.uint8)


class BombermanNativeBodyMaterials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = Path(os.environ.get('BOMBERMAN_MODEL_INPUT', PACKAGE))
        if not (PACKAGE / 'profile.json').exists():
            raise unittest.SkipTest('Bomberman source profile is not installed')
        cls.f = load_native(folder)
        cls.expected = source_associations()
        cls.images = {name: rgba16_source(SOURCE / name) for name in ('Face.png', 'Buckle.png', 'Shoes.png')}
        cls.image_cache = {}
        cls.geometry = {}
        for detail in ('hi', 'lo'):
            d = cls.f.details[detail]
            if len(d['joints']) != 25:
                raise AssertionError('Native Bomberman body must keep its reviewed 25-descriptor ABI')
            cls.geometry[detail], _ = MF.decode_model(cls.f, d['joints'], d['mobjs'],
                [(j.index, j.dl) for j in d['joints']])

    def material_image(self, key, desc):
        cached = self.image_cache.get(key)
        if cached is not None:
            return cached
        self.assertEqual(desc['tile'], (0, 2), 'Original body textures must retain RGBA16 precision')
        width, height = desc['size']
        image = desc['img']
        palette = desc['pal']
        mobj = desc['mobj']
        if mobj is not None:
            info = MF.mobj_textures(self.f, mobj, (width, height), gaps=True)
            if info['flags'] & 0x11 and info['images']:
                # Neutral material/texture-part index0. Later facial indices
                # are covered by the actual animation preview, not guessed.
                image = info['images'][0]
            if info['flags'] & 4 and info['palettes']:
                palette = info['palettes'][0]
        self.assertIsNotNone(image, 'A drawn source material must resolve a native texture')
        self.assertLessEqual(image + MF.row_bytes(width, 2) * height, len(self.f.char))
        decoded = MF.decode_texture(self.f.char, image, 0, 2, width, height, palette)
        matches = [name for name, expected in self.images.items()
                   if decoded.shape == expected.shape and np.array_equal(decoded, expected)]
        self.assertEqual(len(matches), 1,
            f'Native texture @{image:X} {width}x{height} is not exactly one original body image; '
            f'decoded sha256={hashlib.sha256(decoded.tobytes()).hexdigest()}')
        self.image_cache[key] = matches[0]
        return matches[0]

    def associations(self, geometry, joints):
        actual = defaultdict(Counter)
        for triangle in geometry.tris:
            if triangle.joint in joints:
                name = self.material_image(triangle.material, geometry.materials[triangle.material])
                actual[triangle.joint][name] += 1
        return dict(actual)

    def test_torso_has_original_buckle_pixels_on_every_source_triangle(self):
        # Source torso is42 Buckle-atlas triangles; source arms/legs carry the
        # Face atlas. Neither can silently collapse onto the pink shoe atlas.
        self.assertEqual(self.expected[2], Counter({'Buckle.png': 42}))
        for detail, geometry in self.geometry.items():
            with self.subTest(detail=detail):
                self.assertEqual(self.associations(geometry, {2}), {2: self.expected[2]})

    def test_each_source_limb_has_its_original_face_atlas_pixels(self):
        joints = {j for j, maps in self.expected.items() if maps == Counter({'Face.png': sum(maps.values())}) and j != 8}
        self.assertTrue(joints, 'Actual source limbs must be present')
        for detail, geometry in self.geometry.items():
            with self.subTest(detail=detail):
                self.assertEqual(self.associations(geometry, joints), {j: self.expected[j] for j in joints})

    def test_both_boots_use_exact_normal_shoe_pixels(self):
        self.assertEqual({j for j, maps in self.expected.items() if 'Shoes.png' in maps}, {18, 23})
        for detail, geometry in self.geometry.items():
            with self.subTest(detail=detail):
                self.assertEqual(self.associations(geometry, {18, 23}), {j: self.expected[j] for j in (18, 23)})

    def test_all_body_faces_keep_the_original_per_joint_texture_associations(self):
        for detail, geometry in self.geometry.items():
            with self.subTest(detail=detail):
                actual = self.associations(geometry, set(self.expected))
                self.assertEqual(actual, self.expected)
                self.assertEqual(len(geometry.tris), sum(sum(m.values()) for m in self.expected.values()))

    def test_jet_variants_preserve_original_torso_material_pixels(self):
        joints = self.f.details['hi']['joints']
        variants = self.f.modelparts.get(2, [])
        self.assertEqual(len(variants), 3, 'Packed neutral/jet/jet-burning torso variants must exist')
        for variant, pair in enumerate(variants):
            for detail, part in zip(('hi', 'lo'), pair):
                with self.subTest(variant=variant, detail=detail):
                    self.assertIsNotNone(part['dl'])
                    mobjs = MF.pointer_run(self.f.char_int, part['mobjsubs']) if part['mobjsubs'] is not None else []
                    geometry, _ = MF.decode_model(self.f, joints, {2: mobjs}, [(2, part['dl'])])
                    # Original Jet pods add their own textured surfaces. Keep
                    # the torso's exact Buckle-material triangles distinct.
                    buckle_materials = {key for key, m in geometry.materials.items()
                        if m['tex_on'] and m['img'] is not None and m['size'] == (16, 19)}
                    source = [t for t in geometry.tris if t.material in buckle_materials]
                    self.assertEqual(len(source), sum(self.expected[2].values()))
                    texture_names = Counter(self.material_image(t.material, geometry.materials[t.material]) for t in source)
                    self.assertEqual(texture_names, self.expected[2])


if __name__ == '__main__':
    unittest.main()
