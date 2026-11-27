"""Eleven native parameter rows; no executable callback, input or physics edits."""
from scripts.scorpion.air_data import AIR_MOTIONS,action_name


def integration():
    lines=['// Original Scorpion air/turn body acting; native inputs, events and callbacks stay unchanged.',
           '// command=-1 retains EACH native event offset, including both shared jump-squat routes.',
           '// Mixed hidden-root trees are measured [1or2,4..28]; original programs are copied RAW.']
    for slot,row in AIR_MOTIONS.items():
        for action in row['actions']:lines.append(f'Character.edit_action_parameters(SCORPION,0x{action:X},File.SCORPION_ANIM_{slot},-1,0x{row["flags"]:08X})')
    return ('\n'.join(lines)+'\n').encode('ascii')


def main_overlay(data):
    anchor=b'include "./ScorpionMotions.asm"';addition=b'\ninclude "./ScorpionAirMotions.asm"'
    if data.count(anchor)!=1 or b'include "./ScorpionAirMotions.asm"'in data:raise ValueError('Qualified ground-motion include differs/already contains air overlay')
    return data.replace(anchor,anchor+addition)


def binding_rows():
    return {slot:dict(action=action_name(slot),loop=row['loop'],native_actions=row['actions'],native_flags=row['flags'],native_roles=[1 if row['root']=='TransN'else 2,*range(4,29)]if row['root']else list(range(4,29)),ordinary_source_entries=26,original_hidden_root=row['root'],original_hidden_root_external=bool(row['root']),original_root_rotation_external=row['root']=='XRotN',moving_pivot_translation_compensation=slot=='AIR_JUMP_B')for slot,row in AIR_MOTIONS.items()}
