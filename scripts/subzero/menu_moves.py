"""Unexecuted ordinary-menu parameter proposal, separate from9/A andE0/E1.

Uses the existing Character macro; flag1 owned-file loading still requires the
future native owned-menu proof before any matched install. No callbacks change.
"""
from scripts.subzero.menu_data import MENU


def integration():
    lines = ['// Original quiet Sub-Zero menu acting; native demo lifecycle retained.',
        '// Preserve15 rows, selected4/alias3, NULL callbacks and unrelated6..E.',
        '// No donor FGM0x161/162/159, extra callback or appearance-root rewrite.',
        'scope SubZeroMenuData {', '    OS.align(4)', '    quiet:',
        '    Moveset.END()', '}']
    for slot, row in MENU.items():
        for index in row['slots']:
            lines.append(f'Character.edit_menu_action_parameters(SUBZERO,{index},File.SUBZERO_ANIM_{slot},SubZeroMenuData.quiet,0x1)')
    return ('\n'.join(lines) + '\n').encode('ascii')


def main_overlay(data):
    anchor, addition = b'include "./taunt_data.asm"', b'\ninclude "./menus_data.asm"'
    if data.count(anchor) != 1 or b'include "./menus_data.asm"' in data:
        raise ValueError('Exact qualified taunt include required; menu source is a separate pass')
    return data.replace(anchor, anchor + addition)
