"""Four measured entry parameter rows and one naked owned begin script only."""
from scripts.scorpion.entrance_data import ENTRY,NATIVE_FLAGS
from scripts.scorpion.entrance_runtime import begin_body


def integration():
    lines=['// Original quiet90+30 ninja arrival; native lifecycle/physics/map retained.',
           '// flags40000001 select16-bit TransN AND body scripts, all roots neutral.',
           '// No donor car, new teleport effect, sound, persistent cache or callback.',
           'scope ScorpionEntrance {','    scope begin_: {',
           begin_body('Character.id.SCORPION').rstrip(),'    }','    OS.align(4)',
           '    start_moves:','    Moveset.AFTER(1)','    Moveset.SET_FLAG(2)',
           '    Moveset.END()','    end_moves:','    Moveset.END()','}']
    for slot,row in ENTRY.items():
        event='start_moves'if slot=='ENTRY_START'else'end_moves'
        for action in row['slots']:lines.append(f'Character.edit_action_parameters(SCORPION,0x{action:X},File.SCORPION_ANIM_{slot},ScorpionEntrance.{event},0x{NATIVE_FLAGS:X})')
    lines.extend(('Character.table_patch_start(entry_script,Character.id.SCORPION,0x4)',
                  'dw ScorpionEntrance.begin_','OS.patch_end()'))
    return ('\n'.join(lines)+'\n').encode('ascii')


def main_overlay(data):
    anchor=b'include "./menus_data.asm"';addition=b'\ninclude "./ScorpionEntrance.asm"'
    if data.count(anchor)!=1 or b'ScorpionEntrance.asm'in data:raise ValueError('Entry changed protected qualified input main include or was already installed')
    return data.replace(anchor,anchor+addition)


def binding(slot):
    row=ENTRY[slot]
    return dict(action=row['action'],loop=False,actions=row['slots'],native_flags=NATIVE_FLAGS,
                native_roles=[1,*range(4,29)],ordinary_source_entries=26,
                measured_duration_ticks=row['duration_ticks'],native_root_codec='16-bit',
                original_start_end_physics_map_callbacks_unchanged=True,
                shared_right_left_source_Action=True,owned_quiet_event_stream=True,
                original_source_game_motion=False,teleport_FX_or_car_or_audio_claimed=False)
