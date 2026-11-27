"""Quiet physical kit scripts and explicit character-only native bindings.

Event windows come from saved markers. CHAIN_OPEN/CLOSE are interpreted by
the owned interrupt callback as fresh-input QUEUE windows; they never request
an immediate native status. Only the duration event permits an endpoint join.
"""
import math
from scripts.rodman.kit_data import KIT, PROPOSED_NATIVE


def move_data(author, audit):
    if not author['pass_all'] or not audit['pass_all'] or audit['source_sha256'] != author['candidate_sha256']:
        raise ValueError('Same saved source and complete strict kit audit required')
    if (audit['quarter_rows'], audit['hurt_rows_count'], audit['join_rows']) != (637, 7007, 10):
        raise ValueError('Complete unchanged strict quarter/hurt/Idle proof required')
    size = audit['default_size_applied_once']
    if not 1.04999 < size < 1.05001 or audit['maximum_actual_source_native_default'] > 2:
        raise ValueError('Actual Rodman default Size once and strict TOTAL2 required')
    lines = ['// Original quiet physical basketball kit; no Hangtime motion/audio claim.',
             '// CHAIN markers queue input only. 58000001 permits the neutral endpoint handoff.',
             'scope RodmanKitData {']
    spheres = {}
    for slot, row in KIT.items():
        clip = author['new_animation_reports'][slot]
        report = clip['report']
        if (report['duration_ticks'] != row['duration'] or report['loop'] or report['source_fps'] != 60
                or dict(clip['markers']) != row['markers']):
            raise ValueError('Saved finite kit clock/markers changed: ' + slot)
        tuning = PROPOSED_NATIVE[slot]
        if tuning['element'] or tuning['group']:
            raise ValueError('Only ordinary physical element/shared group0 is approved')
        on, off = row['markers']['HIT_ON'], row['markers']['HIT_OFF']
        lines += [f'    {slot.lower()}:', '    Moveset.END_HITBOXES()',
                  '    dw 0x58000000 // clear terminal-ready flag1 at frame0', f'    Moveset.WAIT({on})']
        spheres[slot] = []
        for index, box in enumerate(audit['contacts'][slot]):
            if box['samegroup'] or box['source_and_packed_radial_margin'] < 4:
                raise ValueError('Actual physical cloud sphere/shared group guard changed')
            center = [round(v) for v in box['center_native']]
            center_error = math.dist(center, box['center_native'])
            measured_radius = box['radius_native'] - box['source_and_packed_radial_margin']
            # Native Size powerups scale script radii, while this fighter's
            # authored default model scale must be included exactly once.
            radius = math.ceil((measured_radius + center_error) * size) + 4
            damage, angle = tuning['damage'], tuning['angle']
            base, scaling = (40, 70) if slot.startswith('BOXOUT') else ((30, 75) if slot == 'JAB_3' else (12, 35))
            lines.append(f'    Moveset.HITBOX({box["engine_joint"]},{index},0,{center[0]},{center[1]},{center[2]},{radius},1,1,{damage},0,0,1,{base},0,{scaling},{angle},0,1)')
            spheres[slot].append(dict(engine_joint=box['engine_joint'],center_native=center,radius_native=radius,
                                      measured_unscaled_cloud_radius=measured_radius,center_rounding_bound=center_error,
                                      default_actor_size_applied_once=size,minimum_default_radial_margin=radius-(measured_radius+center_error)*size,
                                      samegroup=0,hitbox_index=index))
        lines += [f'    Moveset.WAIT({off-on})', '    Moveset.END_HITBOXES()',
                  f'    Moveset.WAIT({row["duration"]-off})',
                  '    dw 0x58000001 // exact source neutral endpoint; no early combo branch', '    Moveset.END()']
    lines += ['    inactive:', '    Moveset.END_HITBOXES()', '    Moveset.END()', '}', '']
    return '\n'.join(lines).encode('ascii'), spheres


def integration_source():
    lines = ['// Original finite box-out + delayed queued basketball jabs.',
             '// Existing pass/dunk, movement input and original runtime bytes remain separate.',
             'include "./kit_data.asm"', 'include "./RodmanKit.asm"']
    actions = {'JAB_1': 0xBE, 'JAB_2': 0xBF, 'JAB_3': 0xDC,
               'BOXOUT_GROUND': 0xE6, 'BOXOUT_AIR': 0xE9}
    for slot, action in actions.items():
        lines.append(f'Character.edit_action_parameters(RODMAN,0x{action:X},File.RODMAN_ANIM_{slot},RodmanKitData.{slot.lower()},0x1)')
    # Shared Jab1/2 callbacks are overridden only through the existing per-
    # character post-SetStatus hook, after native function-pointer stores.
    for slot in ('JAB_3','BOXOUT_GROUND','BOXOUT_AIR'):
        action=actions[slot]
        physics,collision=('0x800D8BB4','0x800DDF44') if slot=='JAB_3' else ('RodmanKit.box_physics_','RodmanKit.box_collision_')
        lines.append(f'Character.edit_action(RODMAN,0x{action:X},0x12,RodmanKit.main_,0,{physics},{collision})')
    for action in (0xDD,0xDE,0xDF,0xE7,0xE8,0xEA):
        slot = 'JAB_3' if action < 0xE0 else 'BOXOUT_AIR'
        lines += [f'Character.edit_action_parameters(RODMAN,0x{action:X},File.RODMAN_ANIM_{slot},RodmanKitData.inactive,0x1)',
                  f'Character.edit_action(RODMAN,0x{action:X},0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)']
    for table in ('jab_3','rapid_jab'):
        lines += [f'Character.table_patch_start({table},Character.id.RODMAN,4)',f'dw Character.{table}.DISABLED','OS.patch_end()']
    for table, target in (('on_action_changed','on_action_changed_'),('ground_dsp','box_ground_'),
                          ('air_dsp','box_air_'),('initial_script','initial_script_')):
        lines += [f'Character.table_patch_start({table},Character.id.RODMAN,4)',f'dw RodmanKit.{target}','OS.patch_end()']
    return ('\n'.join(lines)+'\n').encode('ascii')
