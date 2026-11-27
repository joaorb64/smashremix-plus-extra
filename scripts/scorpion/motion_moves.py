"""Eight ordinary body-animation bindings; inherited movement scripts/callbacks stay native."""
from scripts.scorpion.motion_data import MOTIONS,action_name


def integration():
    lines=['// Original in-place Scorpion acting on the unchanged native movement clocks.',
           '// command=-1 retains inherited slope/footstep/Turn events; no callback or physics edit.']
    for slot,row in MOTIONS.items():
        lines.append(f'Character.edit_action_parameters(SCORPION,0x{row["action"]:X},File.SCORPION_ANIM_{slot},-1,0x1)')
    return ('\n'.join(lines)+'\n').encode('ascii')


def main_overlay(data):
    anchor=b'include "./ScorpionDash.asm"';addition=b'\ninclude "./ScorpionMotions.asm"'
    if data.count(anchor)!=1 or b'include "./ScorpionMotions.asm"'in data:raise ValueError('Qualified dash main include anchor differs/already has motion overlay')
    return data.replace(anchor,anchor+addition)


def binding_rows():
    return {slot:dict(action=action_name(slot),loop=row['loop'],native_flags=1,native_roles=list(range(4,29)),ordinary_source_entries=26)for slot,row in MOTIONS.items()}
