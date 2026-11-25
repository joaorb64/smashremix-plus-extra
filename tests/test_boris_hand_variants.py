"""Hand replacements are independent displays, appended after accepted assets."""
import struct
import unittest

from scripts.humanoid.model import build_model
from scripts.humanoid.profile import ROOT, chain, load_profile, read_donor
from model_display_audit import display_stream


def triangle(joint, **extra):
    return dict(joint=joint, vertices=[(0,0,0), (30,0,0), (0,30,0)],
                color=[180,130,80,255], **extra)


SCALES = {2: 1.25, 4: 2.0}


@unittest.skipUnless((ROOT/'smashremix/roms/original.z64').exists(), 'Requires locally owned donor ROM')
class HandVariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.main, cls.model = read_donor(ROOT/'smashremix/roms/original.z64')
        cls.profile = load_profile()

    def build(self, triangles):
        return build_model(self.profile, self.main, self.model, triangles)

    def test_new_displays_do_not_wrap_old_fists_or_move_weapon_data(self):
        original = [triangle(6), triangle(12), triangle(12, role='weapon', weapon_id='test'),
                    triangle(12, role='weapon_flash', weapon_id='test')]
        original_main, original_model, original_report = self.build(original)
        additions = [triangle(joint, role='hand_variant', hand_variant_id=f'slapper_{size}x_{side}',
                              hand_scale=SCALES[size])
                     for size in (2,4) for side,joint in (('l',6),('r',12))]
        main, model, report = self.build(original+additions)
        self.assertEqual(main, original_main)
        self.assertEqual(report['display_offsets'], original_report['display_offsets'])
        self.assertEqual(report['attachments'], original_report['attachments'])
        relocations = set(chain(model, self.profile['donor']['character']['table_head']))
        original_relocations = set(chain(original_model, self.profile['donor']['character']['table_head']))
        for offset in (*report['display_offsets'].values(),
                       report['attachments']['test']['weapon_display_offset'],
                       report['attachments']['test']['flash_geometry_display_offset']):
            self.assertEqual(display_stream(model, offset, relocations, {})[1],
                             display_stream(original_model, offset, original_relocations, {})[1])
        for key, variant in report['hand_variants'].items():
            offset = variant['display_offset']
            self.assertGreaterEqual(offset, len(original_model))
            _, faces, _ = display_stream(model, offset, relocations, {})
            self.assertEqual(len(faces), 1, 'Replacement must contain neither old fist nor weapon')
            size_class = int(key.split('_')[1][0])
            self.assertEqual(variant['size_class'], size_class)
            self.assertEqual(variant['scale'], SCALES[size_class])
            self.assertEqual(variant['normal_display_offset'], report['display_offsets'][variant['joint']])
            while True:
                opcode = model[offset]
                self.assertNotEqual(opcode, 0xDE, 'Hand replacement cannot wrap another display')
                if opcode == 0xDF:
                    break
                offset += 8

    def test_shared_hand_textures_serialize_only_once_across_four_meshes(self):
        texture = dict(width=4,height=4,rgba16=b'\xff\xff'*16,
                       extension='EXTEND',filter='Closest',alpha=False)
        values = [triangle(6), triangle(12)]
        for size in (2,4):
            for side,joint in (('l',6),('r',12)):
                values.append(triangle(joint,role='hand_variant',hand_variant_id=f'slapper_{size}x_{side}',
                                       hand_scale=SCALES[size],
                                       texture=texture,uv=[(0,0),(1,0),(0,1)]))
        _, _, report = self.build(values)
        self.assertEqual(len(report['textures']), 1)
        self.assertEqual(len(report['hand_variants']), 4)

    def test_rejects_wrong_hand_unknown_size_and_identity_leaks(self):
        for extra in [dict(joint=12,role='hand_variant',hand_variant_id='slapper_2x_l',hand_scale=1.25),
                      dict(joint=12,role='hand_variant',hand_variant_id='slapper_8x_r',hand_scale=1.25),
                      dict(joint=12,role='hand_variant',hand_variant_id='slapper_2x_r',weapon_id='gun',hand_scale=1.25),
                      dict(joint=12,hand_variant_id='slapper_2x_r'), dict(joint=12,hand_scale=1.25)]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.build([triangle(6), triangle(12), triangle(**extra)])

    def test_replacement_requires_normal_hand_to_restore(self):
        with self.assertRaisesRegex(ValueError, 'original body hand'):
            self.build([triangle(12,role='hand_variant',hand_variant_id='slapper_2x_r',hand_scale=1.25)])

    def test_actual_scale_is_required_finite_and_consistent_across_each_class(self):
        for scale in (None, 0, -1, True, '1.25', float('nan'), float('inf'), -float('inf')):
            with self.subTest(scale=scale), self.assertRaisesRegex(ValueError, 'finite positive'):
                self.build([triangle(12), triangle(12, role='hand_variant',
                            hand_variant_id='slapper_2x_r', hand_scale=scale)])
        for side,joint in (('r',12),('l',6)):
            with self.subTest(side=side), self.assertRaisesRegex(ValueError, 'agree on actual hand scale'):
                self.build([triangle(6),triangle(12),
                            triangle(12,role='hand_variant',hand_variant_id='slapper_2x_r',hand_scale=1.25),
                            triangle(joint,role='hand_variant',hand_variant_id=f'slapper_2x_{side}',hand_scale=1.5)])


if __name__ == '__main__':
    unittest.main()
