"""Weapon-owned firing schedules and their native action/resource bindings.

weapons.json declares cadence; the saved Actions must carry the same markers.
Export checks that agreement before generating immutable runtime event tables.
"""
from __future__ import annotations

from scripts.humanoid.neutral_special import action_schedule

GUN_KEYS = ('rcp90','klobb','pp7','ar33','kf7','sniper','moonraker','rocket','golden_gun')
EXTRA_GUN_ACTION_START = 0xEF
EXTRA_GUN_ACTION_COUNT = 16


def slots(key):
    prefix = 'NSP' if key == 'rcp90' else 'NSP_'+key.upper()
    return tuple(prefix+'_'+side for side in ('GROUND','AIR'))


GUN_SLOTS = {slot:key for key in GUN_KEYS for slot in slots(key)}


def action_ids(key):
    if key == 'throwing_knife':
        return 0xE8,0xE9
    index = GUN_KEYS.index(key)
    ground = 0xE4 if index == 0 else EXTRA_GUN_ACTION_START+(index-1)*2
    return ground,ground+1


def markers(weapon):
    return ('GUN_SHOW',*(f'SHOT_{i+1}' for i in range(len(weapon['angles_degrees']))),'GUN_HIDE')


def declared_schedule(weapon):
    timing = weapon.get('firing')
    if not isinstance(timing,dict) or set(timing) != {'shots','recovery'}:
        raise ValueError('Gun firing requires shots and recovery')
    shots,recovery = timing['shots'],timing['recovery']
    if (not isinstance(shots,list) or len(shots) != len(weapon['angles_degrees']) or
            not shots or any(type(t) is not int or not 2 <= t <= 600 for t in shots) or
            any(a >= b for a,b in zip(shots,shots[1:]))):
        raise ValueError('Firing shot ticks must increase and match the projectile count')
    if (type(recovery) is not int or not max(weapon['flash_duration'],2)+1 <= recovery <= 600):
        raise ValueError('Firing recovery must leave room for the final flash and idle join')
    return dict(GUN_SHOW=max(1,shots[0]//2),
                **{f'SHOT_{i+1}':tick for i,tick in enumerate(shots)},
                GUN_HIDE=shots[-1]+max(weapon['flash_duration'],2),
                DURATION=shots[-1]+recovery)


def validate_action_schedules(weapons,schedules):
    required = {slot for w in weapons if w['key'] in GUN_KEYS for slot in slots(w['key'])}
    if set(schedules) != required:
        raise ValueError('Every gun requires matching ground and air firing schedules')
    result = {}
    for weapon in weapons:
        if weapon['key'] not in GUN_KEYS:
            continue
        ground,air = slots(weapon['key'])
        expected = declared_schedule(weapon)
        if schedules[ground] != schedules[air] or schedules[ground] != expected:
            raise ValueError(f"{weapon['key']}: saved firing Action markers differ from weapons.json cadence")
        result[weapon['key']] = expected
    return result


def action_schedule_for(weapon,pose_markers,animation_report):
    schedule = action_schedule(pose_markers,animation_report,markers(weapon))
    if schedule != declared_schedule(weapon):
        raise ValueError(f"{weapon['key']}: saved firing Action markers differ from weapons.json cadence")
    return schedule
