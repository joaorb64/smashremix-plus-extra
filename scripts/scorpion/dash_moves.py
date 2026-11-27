"""One finite physical dash; original native C0 callbacks/physics remain installed."""
from scripts.scorpion.dash_layout import DASH,FLAGS


def moves(geometry):
    lines=['// Actual MK4 forearm/palm; same group0, one hit per finite window.','scope ScorpionDashData {','    dash_attack:','    Moveset.END_HITBOXES()',f"    Moveset.WAIT({DASH['on']})",'    Moveset.SFX(0x002B)']
    for index,name in enumerate(('forearm.R','hand.R')):
        box=geometry['physical_bounds'][name];x,y,z=map(int,box['center_local_native'])
        lines.append(f"    Moveset.HITBOX({box['engine_joint']},{index},0,{x},{y},{z},{box['radius_native']},1,1,{DASH['damage']},0,0,1,{DASH['bkb']},0,{DASH['kbg']},{DASH['angle']},0,1)")
    lines.extend((f"    Moveset.WAIT({DASH['off']-DASH['on']})",'    Moveset.END_HITBOXES()','    Moveset.END()','}'))
    return ('\n'.join(lines)+'\n').encode('ascii')


def integration():
    return ('// Keep native C0 update/interrupt/physics/map; add owned mixed TransN tree.\n'
        'include "./dash_data.asm"\n'
        f'Character.edit_action_parameters(SCORPION,0xC0,File.SCORPION_ANIM_DASH_ATTACK,ScorpionDashData.dash_attack,0x{FLAGS:08X})\n').encode('ascii')


def main_overlay(data):
    anchor=b'include "./ScorpionGrabs.asm"';addition=b'\ninclude "./ScorpionDash.asm"'
    if data.count(anchor)!=1:raise ValueError('Accepted grab include anchor differs')
    if b'include "./ScorpionDash.asm"'in data:raise ValueError('Baseline already has dash overlay')
    return data.replace(anchor,anchor+addition)
