"""Seven parameter-only motion bindings; no gameplay callbacks or events replaced."""
import json
from scripts.drmundo.motion_data import SLOTS


def move_data(clips,author):
    if set(author['motion_tuning'])!=set(SLOTS):raise ValueError('Complete seven-motion source required')
    lines=['// Original heavy classic-Mundo movement, native input/physics/events unchanged.',
        '// -1 keeps the exact original movement/footstep/Turn command pointer.',
        '// Ordinary flag1/native25 body + constant unused source helper29; no TransN.']
    for slot in SLOTS:
        row=author['motion_tuning'][slot];clip=clips[slot];report=clip['report']
        if report['duration_ticks']!=row['duration_ticks']or report['loop']!=row['loop']or report['pointer_count']!=26:
            raise ValueError('Measured source/native movement clock/ordinary tree differs: '+slot)
        if row['flags']!=0 or row['native_command_override']!=-1 or not row['native_callbacks_unchanged']:
            raise ValueError('Do not replace inherited movement scripts/callbacks: '+slot)
        lines.append(f"Character.edit_action_parameters(DRMUNDO,0x{row['action']:02X},File.DRMUNDO_ANIM_{slot},-1,0x00000001)")
    return ('\n'.join(lines)+'\n').encode('ascii')


def expected_main(reference):
    text=reference['main.asm'].replace('\r\n','\n');anchor='include "./dash_data.asm"';new='include "./motions_data.asm"'
    if text.count(anchor)!=1 or new in text:raise ValueError('Exact qualified231file dash main required')
    return text.replace(anchor,anchor+'\n'+new)


def expected_bindings(reference,author):
    result=json.loads(reference['animation_sources.json'])
    if any(slot in result['bindings']for slot in SLOTS):raise ValueError('Do not replace an accepted owned ground-motion clip')
    result['bindings'].update({slot:dict(action=author['motion_tuning'][slot]['action_name'],loop=author['motion_tuning'][slot]['loop'])for slot in SLOTS})
    result['gameplay']['custom_action_overrides']['Major ground movement']='Original heavy classic seven-motion gait; measured native clocks/speeds/callbacks/commands retained; owned idle and all36 prior clips exact; no world carry baked twice'
    result['gameplay']['mode']='Forty-three owned clips/159 calibrated bank/214routes; original classic seven-motion ground acting with preserved physics/events; live acceptance pending.'
    return result
