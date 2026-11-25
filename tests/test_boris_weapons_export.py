"""Weapon registry, shared resource, independent displays and switch timeline."""
import copy
import hashlib
import math
import struct
import unittest

from scripts.boris.weapons import load_weapons, validate_registry, build_weapon_data, projectile_config
from scripts.boris.projectile import build_projectile, attribute_offsets, projectile_geometry
from scripts.humanoid.neutral_special import action_schedule, build_switch_data, SWITCH_MARKERS, SWITCH_SLOTS
from scripts.humanoid.model import build_model
from scripts.humanoid.profile import ROOT, load_profile, read_donor, chain, target
from tests.test_humanoid_model import triangle
from tests.test_humanoid_textures import display_commands


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.weapons = load_weapons()

    def test_stable_ids_and_immutable_tuning(self):
        keys = ['rcp90', 'klobb', 'pp7', 'ar33', 'kf7', 'sniper', 'moonraker', 'rocket', 'golden_gun', 'throwing_knife']
        self.assertEqual([(w['id'], w['key']) for w in self.weapons], list(enumerate(keys)))
        self.assertEqual([w['damage'] for w in self.weapons], [2, 1, 3, 4, 3, 10, 4, 14, 18, 6])
        self.assertEqual([w['angles_degrees'] for w in self.weapons],
                         [[-4, -4, -4], [-22, 14, -10], [-4], [-4, -5.5, -2.5], [-4, -8, 0], [-4], [-4], [-4], [-4], [0]])
        self.assertEqual([w['speed'] for w in self.weapons], [240, 175, 220, 280, 220, 360, 300, 70, 320, 110])
        self.assertEqual([w['lifetime'] for w in self.weapons], [18, 18, 18, 18, 18, 20, 18, 60, 16, 30])
        before = copy.deepcopy(self.weapons)
        self.assertEqual(validate_registry({'weapons': self.weapons}), before)
        self.assertEqual(self.weapons, before)

    def test_rejects_broken_ids_names_and_unsafe_configuration(self):
        edits = [('id', 0), ('id', True), ('key', 'rcp90'), ('key', 'bad name'),
                 ('mesh', 'BorisRCP90'), ('flash_mesh', 'BorisKlobb'), ('damage', 256),
                 ('speed', float('inf')), ('speed', 0), ('lifetime', -1),
                 ('flash_duration', True), ('shot_sound', -1),
                 ('angles_degrees', []), ('angles_degrees', [0, 0, 0, 0]),
                 ('angles_degrees', [0, float('nan'), 0]), ('angles_degrees', [True])]
        for field, value in edits:
            changed = copy.deepcopy(self.weapons)
            changed[1][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                validate_registry({'weapons': changed})
        for document in ({}, {'weapons': []}, {'weapons': self.weapons, 'count': 2}):
            with self.assertRaises(ValueError):
                validate_registry(document)

    def test_additional_entry_uses_same_generator_and_cycle_contract(self):
        weapons = self.weapons + [dict(self.weapons[1], id=len(self.weapons), key='future', mesh='Future', flash_mesh='FutureFlash')]
        validate_registry({'weapons': weapons})
        self.assertEqual(attribute_offsets(weapons), {w['key']: w['id'] * 64 for w in weapons})
        resource = build_projectile(weapons)
        self.assertEqual(chain(resource, 0)[:len(weapons)], list(attribute_offsets(weapons).values()))

    def test_projectile_attributes_share_only_tracer_and_relocate_from_one_head(self):
        resource = build_projectile(self.weapons)
        self.assertEqual(resource, build_projectile(self.weapons))
        offsets = attribute_offsets(self.weapons)
        self.assertLess(len(resource), 4096)
        self.assertEqual(chain(resource, 0)[:len(self.weapons)], list(offsets.values()))
        self.assertEqual(target(resource, 0), target(resource, 64))
        self.assertEqual(target(resource, 0), target(resource, 128))
        for weapon in self.weapons:
            offset = offsets[weapon['key']]
            word = struct.unpack_from('>I', resource, offset + 0x28)[0]
            self.assertEqual((word >> 14) & 255, weapon['damage'])
            # Legacy attributes remain identical except their damage.
            attributes = bytearray(resource[offset:offset + 64])
            attributes[:2] = b'\0\0'
            struct.pack_into('>I', attributes, 0x28, word & ~(255 << 14))
            if weapon['id'] == 0:
                baseline = attributes
            elif weapon['id'] < 3:
                self.assertEqual(attributes, baseline)
        displays = {key: target(resource, offset) for key, offset in offsets.items()}
        self.assertEqual(len(set(displays.values())), 6)
        self.assertEqual(len({displays[key] for key in ('rcp90', 'klobb', 'pp7', 'ar33', 'kf7')}), 1)
        for weapon in self.weapons:
            config = projectile_config(weapon)
            offset = offsets[weapon['key']]
            first, second, flags, final = struct.unpack_from('>4I', resource, offset + 0x24)
            self.assertEqual(first >> 16, config['radius'])
            self.assertEqual((first >> 6) & 1023, config['angle'])
            self.assertEqual(second >> 22, config['knockback_scale'])
            self.assertEqual((final >> 21) & 1023, config['knockback_base'])
            self.assertEqual((flags >> 4) & 1, 1, 'All flights are reflectable')
            self.assertEqual((flags >> 3) & 1, int(config['kind'] == 'laser'))
            self.assertEqual((flags >> 2) & 1, 1, 'All flights are shieldable')

    def test_accepted_three_weapon_resource_reproduces_exact_bytes(self):
        legacy = copy.deepcopy(self.weapons[:3])
        for weapon,damage in zip(legacy,(3,2,2)):
            weapon['damage'] = damage
        self.assertEqual(hashlib.sha256(build_projectile(legacy)).hexdigest(),
                         'a29009b9b4d513baed29d536a9ba5cf5e97be3123caf9089f4cca79ac1b47f78')

    def test_accepted_nine_weapon_resource_reproduces_exact_bytes(self):
        legacy = copy.deepcopy(self.weapons[:9])
        for weapon,damage in zip(legacy,(3,2,2,3,2,8,5,12,12)):
            weapon['damage'] = damage
        self.assertEqual(hashlib.sha256(build_projectile(legacy)).hexdigest(),
                         '0b687e73c7d05f0c14d2104070e64549b3fd069bdae9908b0679bef1086b2e86')

    def test_generated_records_validate_complete_matching_assets(self):
        attachments = {w['key']: {'joint': 12, 'display_offset': 0x1000 + w['id'] * 0x100,
                                 'flash_display_offset': 0x1080 + w['id'] * 0x100,
                                 'muzzle_local': [10, -20, 0]} for w in self.weapons}
        attachments['throwing_knife'].pop('flash_display_offset')
        offsets = attribute_offsets(self.weapons)
        data, report = build_weapon_data(self.weapons, attachments, offsets)
        self.assertIn(f'constant COUNT({len(self.weapons)})'.encode(), data)
        self.assertIn(b'constant RECORD_SIZE(0x50)', data)
        self.assertIn(b'constant SHOT_COUNT(0x40)', data)
        self.assertIn(b'projectile_klobb:', data)
        self.assertIn(b'projectile_pp7:', data)
        self.assertEqual([weapon['shot_count'] for weapon in report], [3, 3, 1, 3, 3, 1, 1, 1, 1, 1])
        self.assertIn(b'dw 1, BorisProjectiles.knife_launch_\n    dh 0x00E8, 0x00E9\n    dw 0', data)
        self.assertIn(b'dw BorisProjectiles.knife_reflect_, 0, 0, 0, 0', data)
        knife_display = attachments['throwing_knife']['display_offset']
        self.assertIn(f'dw 0x{knife_display:08X}, 0x{knife_display:08X}'.encode(), data)
        self.assertIn(b'constant LAUNCH_CALLBACK(0x44)', data)
        self.assertEqual(data.count(b'dw 1, BorisProjectiles.rocket_launch_\n'), 1)
        self.assertIn(b'dw BorisProjectiles.rocket_main_, BorisProjectiles.rocket_stage_', data)
        self.assertIn(b'dw 0x80168A14, BorisNSP.projectile_hit_, 0, 0, 0', data)
        self.assertAlmostEqual(report[2]['shot_vectors'][0][0], math.cos(math.radians(-4)))
        self.assertAlmostEqual(report[2]['shot_vectors'][0][1], math.sin(math.radians(-4)))
        self.assertIn(b'float32 0.997564077, -0.0697564706, 0.0, 0.0, 0.0, 0.0\n    dw 1, 0\n    dh 0x00F1, 0x00F2', data)
        self.assertIn(b'constant ACTIONS(0x48)',data)
        self.assertIn(b'constant FIRING_DATA(0x4C)',data)
        for angle, vector in zip([-22, 14, -10], report[1]['shot_vectors']):
            self.assertAlmostEqual(math.hypot(*vector), 1)
            self.assertAlmostEqual(math.degrees(math.atan2(vector[1], vector[0])), angle)
        for assets, attrs in (({'rcp90': attachments['rcp90']}, offsets),
                              (attachments, {'rcp90': 0}),
                              (dict(attachments, unknown=attachments['rcp90']), offsets)):
            with self.assertRaises(ValueError):
                build_weapon_data(self.weapons, assets, attrs)
        for field, value in (('joint', 6), ('flash_display_offset', None),
                             ('display_offset', 3), ('muzzle_local', [0, 0, float('nan')])):
            changed = copy.deepcopy(attachments)
            changed['klobb'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                build_weapon_data(self.weapons, changed, offsets)

    def test_rejects_unsupported_family_geometry_and_packed_overflow(self):
        for field, value in [('kind', 'grenade'), ('radius', 65536), ('radius', True),
                             ('angle', -1), ('knockback_scale', 1024), ('knockback_base', 1024),
                             ('appearance', {}), ('appearance', None), ('extra', 1)]:
            changed = copy.deepcopy(self.weapons)
            changed[6]['projectile'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                build_projectile(changed)
        for field, value in [('length', float('nan')), ('width', 0), ('width', 3),
                             ('length', 32768), ('core_color', [255, 255, 255]),
                             ('edge_color', [255, 255, 255, 0]), ('core_color', [256, 0, 0, 255]),
                             ('core_color', [True, 0, 0, 255])]:
            changed = copy.deepcopy(self.weapons)
            changed[6]['projectile']['appearance'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_registry({'weapons': changed})
        for blast in (None, {}, {'radius': 181, 'lifetime': 4}, {'radius': 180, 'lifetime': True}):
            changed = copy.deepcopy(self.weapons)
            changed[7]['projectile']['blast'] = blast
            with self.assertRaises(ValueError):
                build_projectile(changed)
        changed = copy.deepcopy(self.weapons)
        changed[7]['projectile'].pop('blast')
        with self.assertRaises(ValueError):
            build_projectile(changed)

    def test_projectile_display_vertices_indices_and_visual_length_are_independent(self):
        resource = build_projectile(self.weapons)
        for weapon in self.weapons:
            config = projectile_config(weapon)
            vertices, triangles = projectile_geometry(config)
            display = target(resource, attribute_offsets(self.weapons)[weapon['key']])
            commands = list(display_commands(resource, display))
            load = next(c for c in commands if c[1] >> 24 == 1)
            count = (load[1] >> 12) & 255
            start = target(resource, load[0] + 4)
            self.assertEqual(count, len(vertices))
            self.assertEqual(resource[start:start + count * 16], b''.join(vertices))
            decoded = []
            for _, first, second in commands:
                if first >> 24 in (5, 6):
                    for word in ([first, second] if first >> 24 == 6 else [first]):
                        indices = tuple(((word >> shift) & 255) // 2 for shift in (16, 8, 0))
                        self.assertTrue(all(0 <= index < count for index in indices))
                        decoded.append(indices)
            self.assertEqual(decoded, triangles)
            xyz = [struct.unpack_from('>hhh', vertex) for vertex in vertices]
            axis = 1 if config['kind'] == 'knife' else 0
            self.assertEqual(max(v[axis] for v in xyz) - min(v[axis] for v in xyz), config['appearance']['length'])
        laser = projectile_geometry(projectile_config(self.weapons[6]))[0]
        colors = {vertex[-4:] for vertex in laser}
        self.assertEqual(colors, {bytes([225,250,255,255]), bytes([45,115,255,255])})

    def test_knife_requires_no_flash_and_has_real_blade_and_handle_geometry(self):
        knife = self.weapons[9]
        self.assertIsNone(knife['flash_mesh'])
        self.assertEqual((knife['flash_duration'], knife['angles_degrees'], knife['shot_sound']), (0, [0], 0x12))
        for mesh, duration in [(None, 1), ('FakeKnifeFlash', 0), ('FakeKnifeFlash', 1)]:
            changed = copy.deepcopy(self.weapons)
            changed[9].update(flash_mesh=mesh, flash_duration=duration)
            with self.assertRaises(ValueError):
                validate_registry({'weapons': changed})
        packed, triangles = projectile_geometry(projectile_config(knife))
        xyz = [struct.unpack_from('>hhh', vertex) for vertex in packed]
        self.assertEqual(max(v[1] for v in xyz), 45)
        self.assertEqual(min(v[1] for v in xyz), -45)
        self.assertLessEqual(max(abs(v[2]) for v in xyz), 2)
        self.assertTrue(any(vertex[-4:] == bytes([40,29,17,255]) for vertex in packed))
        self.assertTrue(any(vertex[-4:] == bytes([175,137,35,255]) for vertex in packed))
        for indices in triangles:
            a,b,c = [xyz[i] for i in indices]
            u,v = [b[i]-a[i] for i in range(3)], [c[i]-a[i] for i in range(3)]
            self.assertTrue(any((u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])))


class SwitchTimelineTests(unittest.TestCase):
    def test_switch_markers_require_no_dummy_shots_and_matching_ground_air(self):
        report = dict(source_start=0, source_fps=60, duration_ticks=20, loop=False)
        markers = [('SWITCH_WEAPON', 6), ('GUN_HIDE', 14)]
        schedule = action_schedule(markers, report, SWITCH_MARKERS)
        schedules = dict.fromkeys(SWITCH_SLOTS, schedule)
        data, result = build_switch_data(schedules)
        self.assertIn(b'constant SWITCH_FRAME(6)', data)
        self.assertEqual(result['schedule'], dict(SWITCH_WEAPON=6, GUN_HIDE=14, DURATION=20))
        for bad in (markers[:-1], markers + markers[:1], [('SWITCH_WEAPON', 15), ('GUN_HIDE', 14)],
                    [('SWITCH_WEAPON', 0), ('GUN_HIDE', 14)], [('SWITCH_WEAPON', 6.1), ('GUN_HIDE', 14)]):
            with self.assertRaises(ValueError):
                action_schedule(bad, report, SWITCH_MARKERS)
        with self.assertRaisesRegex(ValueError, 'must match'):
            build_switch_data(dict(schedules, DSP_AIR=dict(schedule, SWITCH_WEAPON=7)))


@unittest.skipUnless((ROOT / 'smashremix/roms/original.z64').exists(), 'Requires locally owned donor')
class MultiWeaponModelTests(unittest.TestCase):
    def test_each_wrapper_reaches_only_its_gun_and_flash_and_neither_is_default(self):
        _, main, model = read_donor(ROOT / 'smashremix/roms/original.z64')
        profile = load_profile()
        values = [triangle(12)]
        weapons = load_weapons()
        for weapon in weapons:
            roles = ('weapon', 'weapon_flash') if weapon['flash_mesh'] else ('weapon',)
            values.extend(dict(triangle(12), role=role, weapon_id=weapon['key']) for role in roles)
        output_main, output, report = build_model(profile, main, model, values)
        normal = report['display_offsets'][12]
        all_offsets = []
        for attachment in report['attachments'].values():
            if 'flash_display_offset' not in attachment:
                all_offsets.append(attachment['display_offset'])
                self.assertNotIn('flash_geometry_display_offset', attachment)
                continue
            all_offsets.extend((attachment['display_offset'], attachment['flash_display_offset']))
            for field, targets in (('display_offset', [normal, attachment['weapon_display_offset']]),
                                   ('flash_display_offset', [normal, attachment['weapon_display_offset'],
                                                             attachment['flash_geometry_display_offset']])):
                calls = [target(output, offset + 4) for offset, word, _ in display_commands(output, attachment[field])
                         if word == 0xDE000000]
                self.assertEqual(calls, targets)
        self.assertEqual(len(set(all_offsets)), sum(1 + bool(w['flash_mesh']) for w in weapons))
        for detail in ('high_offset', 'low_offset'):
            descriptor = profile['descriptor']
            self.assertEqual(target(output, descriptor[detail] + 12 * descriptor['stride_bytes'] + 4), normal)
        for visual in profile['visuals']['model_variants']:
            self.assertNotIn(target(output_main, visual['field']), all_offsets)
        broken = [triangle(12), dict(triangle(12), role='weapon', weapon_id='rcp90'),
                  dict(triangle(12), role='weapon_flash', weapon_id='klobb')]
        with self.assertRaisesRegex(ValueError, 'requires its separate gun'):
            build_model(profile, main, model, broken)


if __name__ == '__main__':
    unittest.main()
