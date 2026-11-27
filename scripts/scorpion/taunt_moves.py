"""One parameter/event block; common Taunt callbacks and physics stay native."""
from scripts.scorpion.taunt_data import ACTION,DURATION,VOICE,CANCEL


def integration():
    return ('// Original closed-fist challenge; preserve measured native60-clock/flag60.\n'
        '// Existing nonloop voice only; no donor hand swap, attack or status hook.\n'
        'scope ScorpionTaunt {\n'
        '    OS.align(4)\n'
        '    taunt:\n'
        '    Moveset.SLOPE_CONTOUR(3)\n'
        f'    Moveset.AFTER({VOICE})\n'
        '    Moveset.VOICE(Scorpion.FGM.GET_OVER_HERE)\n'
        f'    Moveset.AFTER({CANCEL})\n'
        '    Moveset.SET_FLAG(1)\n'
        '    Moveset.END()\n'
        '}\n'
        'Character.edit_action_parameters(SCORPION,0xBD,File.SCORPION_ANIM_TAUNT,ScorpionTaunt.taunt,0x1)\n').encode('ascii')


def main_overlay(data):
    anchor=b'include "./ScorpionAirMotions.asm"';addition=b'\ninclude "./ScorpionTaunt.asm"'
    if data.count(anchor)!=1 or b'include "./ScorpionTaunt.asm"'in data:raise ValueError('Qualified air include differs or already contains taunt')
    return data.replace(anchor,anchor+addition)


def binding():
    return dict(action=ACTION,loop=False,native_actions=[0xBD],native_flags=1,
        native_roles=list(range(4,29)),ordinary_source_entries=26,
        preserved_native_duration=DURATION,preserved_cancel_flag=CANCEL,
        original_source_game_motion=False)
