"""Focused explicit controls; outside public test-discovery count registries."""
import unittest
from tests.css_native_files import compiled_fighter_count


class CompiledRosterMetadataControls(unittest.TestCase):
    def labels(self,count):
        return {'Character.SEGMENT_SIZE_TABLE':0x80580000,
                'Character.SEGMENT_SIZE_TABLE_END':0x80580000+12*count}

    def test_matching_scoped_old_full_and_new_full_rosters(self):
        # A scoped candidate must not clear the old full roster's extra cells;
        # an expanded roster must include its final new fighter.
        for count in (98,125,126):
            with self.subTest(count=count):
                self.assertEqual(compiled_fighter_count(self.labels(count)),count)

    def test_missing_matching_metadata_is_not_a_guessed125(self):
        with self.assertRaisesRegex(ValueError,'metadata'):
            compiled_fighter_count({})

    def test_partial_row_rejected(self):
        data=self.labels(98)
        data['Character.SEGMENT_SIZE_TABLE_END']+=4
        with self.assertRaisesRegex(ValueError,'rows'):
            compiled_fighter_count(data)

    def test_empty_reversed_and_outside_rdram_rejected(self):
        for end in (0x80580000,0x8057FFF4,0x8080000C):
            with self.subTest(end=end), self.assertRaises(ValueError):
                compiled_fighter_count({'Character.SEGMENT_SIZE_TABLE':0x80580000,
                                        'Character.SEGMENT_SIZE_TABLE_END':end})

    def test_byte_kind_domain_overflow_rejected(self):
        with self.assertRaisesRegex(ValueError,'rows'):
            compiled_fighter_count(self.labels(256))


if __name__=='__main__':
    unittest.main()
