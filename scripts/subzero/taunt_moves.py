"""One scoped BD parameter/event overlay, retaining common callbacks/input."""
from scripts.subzero.taunt_data import DURATION


def move_data():
    return ('// Original quiet Sub-Zero challenge; native60 duration/cancel retained.\n'
            '// No donor VOICE151/hand20,50 swaps, recording, attack or new ice.\n'
            'scope SubZeroTauntData {\n'
            '    OS.align(4)\n'
            '    taunt:\n'
            '    Moveset.SLOPE_CONTOUR(3)\n'
            f'    Moveset.AFTER({DURATION})\n'
            '    Moveset.SET_FLAG(1)\n'
            '    Moveset.END()\n'
            '}\n'
            'Character.edit_action_parameters(SUBZERO,0xBD,File.SUBZERO_ANIM_TAUNT,SubZeroTauntData.taunt,0x1)\n').encode('ascii')


def main_overlay(raw):
    anchor, added = b'include "./air_data.asm"', b'\ninclude "./taunt_data.asm"'
    if raw.count(anchor) != 1 or b'include "./taunt_data.asm"' in raw:
        raise ValueError('Exact qualified84 main required for declared taunt overlay')
    return raw.replace(anchor, anchor + added)
