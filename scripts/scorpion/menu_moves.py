"""Only six measured demo parameter rows; no gameplay or screen callbacks."""
from scripts.scorpion.menu_data import MENU


def integration():
    lines=['// Original quiet menu acting; measured NULL screen callbacks stay native.',
        '// Rows6..E and dynamic appearances remain exact. Never write slotF.',
        'scope ScorpionMenuData {','    OS.align(4)','    quiet:','    Moveset.END()','}',
        'Character.edit_menu_action_parameters(SCORPION,0,File.SCORPION_ANIM_IDLE,ScorpionMenuData.quiet,0x1)']
    for slot,row in MENU.items():
        for index in row['slots']:
            lines.append(f'Character.edit_menu_action_parameters(SCORPION,{index},File.SCORPION_ANIM_{slot},ScorpionMenuData.quiet,0x1)')
    return ('\n'.join(lines)+'\n').encode('ascii')


def main_overlay(data):
    anchor=b'include "./ScorpionTaunt.asm"';addition=b'\ninclude "./menus_data.asm"'
    if data.count(anchor)!=1 or b'include "./menus_data.asm"'in data:raise ValueError('Qualified taunt include changed or menu layer already present')
    return data.replace(anchor,anchor+addition)


def binding(slot):
    row=MENU[slot]
    return dict(action=row['action'],loop=row['loop'],menu_slots=row['slots'],native_flags=1,
        native_roles=list(range(4,29)),ordinary_source_entries=26,
        measured_duration_ticks=row['duration_ticks'],screen_proc_update_is_NULL=True,
        original_source_game_motion=False,owned_quiet_event_stream=True)
