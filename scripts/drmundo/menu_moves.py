"""Unexecuted six-row screen overlay; native callbacks/gameplay stay separate."""
from scripts.drmundo.menu_data import MENU


def move_data():
    lines = ['// Original quiet classic menu acting; native NULL callbacks remain.',
        '// Slots6..E, hidden resources and gameplay entrances remain separate.',
        'scope DrMundoMenuData {', '    OS.align(4)', '    quiet:',
        '    Moveset.END()', '}',
        'Character.edit_menu_action_parameters(DRMUNDO,0,File.DRMUNDO_ANIM_IDLE,DrMundoMenuData.quiet,0x1)']
    for slot, row in MENU.items():
        for index in row['slots']:
            lines.append(f'Character.edit_menu_action_parameters(DRMUNDO,{index},File.DRMUNDO_ANIM_{slot},DrMundoMenuData.quiet,0x1)')
    return ('\n'.join(lines) + '\n').encode('ascii')


def main_overlay(data):
    anchor = b'include "./taunt_data.asm"'
    if data.count(anchor) != 1 or b'include "./menus_data.asm"' in data:
        raise ValueError('Exact qualified255 taunt include required')
    return data.replace(anchor, anchor + b'\ninclude "./menus_data.asm"')


def binding(slot):
    row = MENU[slot]
    return dict(action=row['action'], loop=row['loop'], menu_slots=row['slots'],
        native_flags=1, native_roles=list(range(4, 29)), ordinary_source_entries=26,
        duration_ticks=row['duration_ticks'], screen_proc_update_is_NULL=True,
        original_quiet_acting=True, source_game_animation_claimed=False)

