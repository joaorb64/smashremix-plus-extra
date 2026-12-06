"""Source-generated four-row Mundo entry proposal; no package writes.

The public assembly keeps its fighter ID symbolic. The resulting naked begin
must equal the separately measured prototype at the build's actual own ID.
"""
from scripts.drmundo import arrival_entry_runtime_v1 as V
from scripts.drmundo.entrance_study_data_v1 import MENU

FLAGS = 0x40000001
SLOTS = {'ENTRANCE_ARRIVE':(0xE0,0xE1),'ENTRANCE_SETTLE':(0xE2,0xE3)}


def integration():
    literal = 'ori t1, r0, 255'
    body = V.begin_body(255)
    if body.count(literal)!=1:
        raise ValueError('Exactly one own-ID immediate must become the public symbolic ID')
    body = body.replace(literal,'ori t1, r0, Character.id.DRMUNDO')
    lines = ['// Original classic-Mundo arrival90/settle30; native lifecycle retained.',
             '// Typed16 neutralTransN + unchanged25 own body; no Captain car/audio/effect.',
             'scope DrMundoArrival {','    scope begin_: {',body.rstrip(),'    }',
             '    OS.align(4)','    start_moves:','    Moveset.AFTER(1)',
             '    Moveset.SET_FLAG(2)','    Moveset.END()','    end_moves:','    Moveset.END()','}']
    for slot,actions in SLOTS.items():
        event = 'start_moves' if slot=='ENTRANCE_ARRIVE' else 'end_moves'
        for action in actions:
            lines.append(f'Character.edit_action_parameters(DRMUNDO,0x{action:X},File.DRMUNDO_ANIM_{slot},DrMundoArrival.{event},0x{FLAGS:X})')
    lines += ['Character.table_patch_start(entry_script,Character.id.DRMUNDO,0x4)',
              'dw DrMundoArrival.begin_','OS.patch_end()']
    return ('\n'.join(lines)+'\n').encode('ascii')


def main_overlay(original):
    anchor=b'include "./menus_data.asm"'
    if type(original) is not bytes or original.count(anchor)!=1 or b'arrival_data.asm' in original:
        raise ValueError('Exact current265 menu include and no previous entry overlay required')
    return original.replace(anchor,anchor+b'\ninclude "./arrival_data.asm"')


def binding(slot):
    spec = MENU[slot]
    return dict(action=spec['action'],loop=False,actions=list(SLOTS[slot]),duration_ticks=spec['duration_ticks'],
        native_flags=FLAGS,native_roles=[1,*range(4,29)],ordinary_source_entries=26,
        ordinary_heavy_compatibility25_unconsumed=True,entry_header_neutral_TransN_then25body=True,
        native_body_and_root_codec='typed16',native_callbacks_and_physics_preserved=True,
        new_car_effect_voice_or_gameplay_physics=False)
