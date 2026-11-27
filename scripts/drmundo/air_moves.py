"""Ten resource/eleven parameter overrides; no new callbacks, commands or inputs."""
import json
from scripts.drmundo.air_data import SLOTS
from scripts.drmundo.air_layout import hidden_record


def move_data(clips,author,reference):
    if set(author['motion_tuning'])!=set(SLOTS):raise ValueError('All ten reviewed source air clips required')
    lines=['// Original classic-Mundo air acting; original native physics/input/events.',
           '// -1 retains each native command pointer, including both squat routes.',
           '// Actual copied TransN/Root2 programs and their pointer trees remain separate.']
    routed=[]
    for slot in SLOTS:
        row=author['motion_tuning'][slot];native=reference['routes'][slot];report=clips[slot]['report'];root=hidden_record(slot,reference)
        if report['duration_ticks']!=native['duration_ticks']or report['loop']!=native['loop']or report['pointer_count']!=26 or row['duration_ticks']!=native['duration_ticks']or row['loop']!=native['loop']:raise ValueError('Measured source/native clocks/tree differ: '+slot)
        if row['native_flags']!=(native['flags']|1)or row['original_native_flags']!=native['flags']or not row['original_native_commands_unchanged']or not row['original_native_callbacks_unchanged']or row['body_world_carry_baked']:raise ValueError('Air acting may not replace native inputs/physics/commands/root motion')
        actions=[native['action']]+([reference['routes']['SHIELD_JUMP_SQUAT']['action']]if slot=='JUMP_SQUAT'else[])
        if row['native_actions']!=actions:raise ValueError('Exact measured native air routes and squat alias required')
        if root is None and row['native_flags']!=1:raise ValueError('Ordinary body may not acquire a fabricated hidden root')
        for action in actions:
            if action in routed:raise ValueError('Duplicate air action override')
            routed.append(action);lines.append(f"Character.edit_action_parameters(DRMUNDO,0x{action:02X},File.DRMUNDO_ANIM_{slot},-1,0x{row['native_flags']:08X})")
    if len(routed)!=11:raise ValueError('Exactly eleven existing native routes required')
    return ('\n'.join(lines)+'\n').encode('ascii')


def expected_main(reference):
    text=reference['main.asm'].replace('\r\n','\n');anchor='include "./motions_data.asm"';new='include "./air_motions_data.asm"'
    if text.count(anchor)!=1 or new in text:raise ValueError('Exact qualified239-file ground-motion main required')
    return text.replace(anchor,anchor+'\n'+new)


def expected_bindings(reference,author):
    result=json.loads(reference['animation_sources.json'])
    if len(result['bindings'])!=43 or any(s in result['bindings']for s in SLOTS):raise ValueError('Preserve all43 owned bindings before the new air group')
    result['bindings'].update({s:dict(action=author['motion_tuning'][s]['action_name'],loop=author['motion_tuning'][s]['loop'])for s in SLOTS})
    result['gameplay']['custom_action_overrides']['Major air movement']='Original chunky classic-Mundo ten-clip air acting on eleven measured native routes; shared normal/shield squat; copied TransN/Root2; native callbacks, commands, inputs and physics retained; heavy landing keeps half animation rate'
    result['gameplay']['mode']='Fifty-three owned clips plus159 calibrated bank/214 routes; original classic movement acting with preserved gameplay and separate helpless family; live acceptance pending.'
    return result
