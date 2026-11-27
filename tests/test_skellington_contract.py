"""Reject animation/projectile inputs which would desynchronize native moves."""
import math
from pathlib import Path
import struct
import sys
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.skellington.moves import schedule, taunt_head_schedule
from scripts.skellington.projectile import build_attributes
from scripts.skellington_humanoid.profile import chain, load_profile


class SkellingtonContractTests(unittest.TestCase):
    def test_guard_dependencies_resolve_to_the_generated_shield_resource(self):
        package = ROOT/'extra_characters/Skellington'
        profile = load_profile(package/'profile.json')
        fields = chain((package/'main.bin').read_bytes(),
                       profile['donor']['main']['resource_head'])
        entries = [line.strip() for line in (package/'main_reqlist.txt').read_text().splitlines()
                   if line.strip() and not line.startswith('END OF')]
        extension=yaml.safe_load((package/'config.yaml').read_text()).get('extend_main_reqlist',0)
        self.assertEqual(extension,1 if (package/'entry_sources.json').is_file()else 0)
        if extension:
            self.assertEqual(entries[-1],'${FILE_6}')
            self.assertEqual(entries.count('${FILE_6}'),1)
        self.assertEqual(len(entries), len(fields)+extension)
        shield = {profile['engine']['attribute_offset']+0x2D8+4*i for i in range(9)}
        self.assertEqual({field for field, entry in zip(fields, entries)
                          if entry == '${SHIELD_POSE}'}, shield)

    def test_marker_time_maps_through_exported_range(self):
        report = dict(source_start=20, source_end=100, duration_ticks=40,
                      markers={'HIT_1_ON': 36, 'HIT_1_OFF': 52})
        self.assertEqual(schedule(report, ('HIT_1_ON', 'HIT_1_OFF')),
                         {'DURATION': 40, 'HIT_1_ON': 8, 'HIT_1_OFF': 16})

    def test_missing_nonfinite_fractional_or_endpoint_events_fail(self):
        for frame in (None, math.nan, math.inf, 2.5, 20, -1):
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                schedule(dict(duration_ticks=20, markers={'LAUNCH': frame}), ('LAUNCH',))

    def test_hit_clear_precedes_jab_continuation(self):
        with self.assertRaisesRegex(ValueError, 'continuation'):
            schedule(dict(duration_ticks=20, markers={'HIT_1_ON': 4, 'HIT_1_OFF': 10,
                                                     'CHAIN_OPEN': 9}),
                     ('HIT_1_ON', 'HIT_1_OFF', 'CHAIN_OPEN'))

    def test_aerial_landing_window_must_contain_hit(self):
        with self.assertRaisesRegex(ValueError, 'landing window'):
            schedule(dict(duration_ticks=30, markers={'HIT_1_ON': 4, 'HIT_1_OFF': 10,
                                                     'LANDING_ON': 5, 'LANDING_OFF': 20}),
                     ('HIT_1_ON', 'HIT_1_OFF', 'LANDING_ON', 'LANDING_OFF'))

    def test_projectile_center_and_radius_follow_geometry(self):
        data, pointers = build_attributes(0x12000, {'min': [-20, -10, -30], 'max': [40, 50, 70]})
        self.assertEqual(len(data), 64)
        self.assertEqual(pointers, {0: 0x12000})
        self.assertEqual(struct.unpack_from('>6h', data, 0x10), (10, 20, 20, 10, 20, 20))
        self.assertEqual(struct.unpack_from('>4h', data, 0x1C), (74, 20, -34, 54))
        self.assertEqual(struct.unpack_from('>H', data, 0x24)[0], 108)  # native stores diameter

    def test_projectile_rejects_unusable_display_or_bounds(self):
        for offset in (-8, 3, 0x40000):
            with self.assertRaises(ValueError):
                build_attributes(offset)
        for bounds in ({'min': [0, 0, 0], 'max': [0, 0, math.nan]},
                       {'min': [1, 0, 0], 'max': [0, 0, 0]},
                       {'min': [0, 0, 0], 'max': [0, 0, 100000]}):
            with self.assertRaises(ValueError):
                build_attributes(0x1000, bounds)

    def test_taunt_head_handoff_accepts_equal_release_return_and_optional_absence(self):
        report = dict(duration_ticks=156, markers={'HEAD_TAKE': 20, 'HEAD_RELEASE': 112,
                                                  'HEAD_RETURN': 112, 'GESTURE': 32})
        self.assertEqual(taunt_head_schedule(report),
                         {'DURATION': 156, 'HEAD_TAKE': 20, 'HEAD_RELEASE': 112, 'HEAD_RETURN': 112})
        self.assertEqual(taunt_head_schedule(dict(duration_ticks=90, markers={})),
                         {'DURATION': 90, 'HEAD_TAKE': 0, 'HEAD_RELEASE': 0, 'HEAD_RETURN': 0})

    def test_taunt_partial_or_reversed_head_markers_fail(self):
        for markers in ({'HEAD_TAKE': 20},
                        {'HEAD_TAKE': 30, 'HEAD_RELEASE': 20, 'HEAD_RETURN': 112},
                        {'HEAD_TAKE': 20, 'HEAD_RELEASE': 120, 'HEAD_RETURN': 112}):
            with self.subTest(markers=markers), self.assertRaises(ValueError):
                taunt_head_schedule(dict(duration_ticks=156, markers=markers))

    def test_centred_projectile_bounds_keep_map_and_attack_origin_zero(self):
        data, _ = build_attributes(0x12000, {'min': [-46, -45, -51], 'max': [46, 45, 51]})
        self.assertEqual(struct.unpack_from('>6h', data, 0x10), (0, 0, 0, 0, 0, 0))
        self.assertEqual(struct.unpack_from('>4h', data, 0x1C), (55, 0, -55, 55))
        self.assertEqual(struct.unpack_from('>H', data, 0x24)[0], 110)


if __name__ == '__main__':
    unittest.main(verbosity=2)
