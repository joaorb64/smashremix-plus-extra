"""Cadence validation and saved-Action agreement without Blender."""
import copy
import unittest

from scripts.boris.firing import (
    GUN_KEYS,GUN_SLOTS,action_ids,slots,declared_schedule,
    action_schedule_for,validate_action_schedules,
)
from scripts.boris.weapons import load_weapons,validate_registry


class FiringTests(unittest.TestCase):
    def setUp(self):
        self.weapons = load_weapons()

    def test_distinct_roles_and_native_action_allocation(self):
        by_key = {w['key']:w for w in self.weapons}
        expected = {'rcp90':([6,8,10],26),'klobb':([4,8,12],22),
                    'pp7':([6],18),'ar33':([11,18,25],48),
                    'kf7':([8,13,18],36),'sniper':([18],56),
                    'moonraker':([5],20),'rocket':([22],68),'golden_gun':([26],80)}
        self.assertEqual(set(expected),set(GUN_KEYS))
        self.assertEqual(len(GUN_SLOTS),18)
        actions = []
        for key,(shots,duration) in expected.items():
            schedule = declared_schedule(by_key[key])
            self.assertEqual([schedule[f'SHOT_{i+1}'] for i in range(len(shots))],shots)
            self.assertEqual(schedule['DURATION'],duration)
            actions.extend(action_ids(key))
        self.assertEqual(actions,[0xE4,0xE5,*range(0xEF,0xFF)])
        self.assertEqual(action_ids('throwing_knife'),(0xE8,0xE9))
        self.assertNotIn('firing',by_key['throwing_knife'])

    def test_rejects_malformed_or_unsafe_cadence(self):
        for firing in (None,{}, {'shots':[4,8,12],'recovery':0},
                       {'shots':[4,8,12],'recovery':True},
                       {'shots':[4,8,12],'recovery':3},
                       {'shots':[4,8,12],'recovery':601},
                       {'shots':[4,4,12],'recovery':10},
                       {'shots':[4,12,8],'recovery':10},
                       {'shots':[4,8],'recovery':10},
                       {'shots':[True,8,12],'recovery':10},
                       {'shots':[4.,8,12],'recovery':10},
                       {'shots':[1,8,12],'recovery':10},
                       {'shots':[4,8,601],'recovery':10},
                       {'shots':[4,8,12],'recovery':10,'rate':2}):
            changed = copy.deepcopy(self.weapons)
            changed[1]['firing'] = firing
            with self.subTest(firing=firing),self.assertRaises(ValueError):
                validate_registry({'weapons':changed})
        changed = copy.deepcopy(self.weapons)
        changed[-1]['firing'] = {'shots':[11],'recovery':23}
        with self.assertRaisesRegex(ValueError,'dedicated throwing'):
            validate_registry({'weapons':changed})

    def test_export_rejects_stale_markers_missing_pairs_and_phase_drift(self):
        schedules = {}
        for weapon in self.weapons[:-1]:
            schedule = declared_schedule(weapon)
            report = dict(source_start=0,source_fps=60,duration_ticks=schedule['DURATION'],loop=False)
            markers = [(k,v) for k,v in schedule.items() if k!='DURATION']
            self.assertEqual(action_schedule_for(weapon,markers,report),schedule)
            for slot in slots(weapon['key']):
                schedules[slot] = schedule.copy()
            stale = [(k,v+1 if k=='SHOT_1' else v) for k,v in markers]
            with self.assertRaises(ValueError):
                action_schedule_for(weapon,stale,report)
        before = copy.deepcopy(schedules)
        self.assertEqual(len(validate_action_schedules(self.weapons,schedules)),9)
        self.assertEqual(schedules,before)
        schedules['NSP_PP7_AIR']['SHOT_1'] += 1
        with self.assertRaisesRegex(ValueError,'saved firing Action'):
            validate_action_schedules(self.weapons,schedules)
        schedules = before
        schedules.pop('NSP_MOONRAKER_GROUND')
        with self.assertRaisesRegex(ValueError,'Every gun'):
            validate_action_schedules(self.weapons,schedules)


if __name__ == '__main__':
    unittest.main()
