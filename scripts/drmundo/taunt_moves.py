"""Measured60-tick ordinary BD body with quiet native release timing.

No custom callback, gameplay effect or authentic voice is introduced. The
existing common main/interrupt/physics/map remain selected by the native row.
"""
import json

CALLBACKS=(0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8)
EVENT_WORDS=(0x0800003C,0x58000001,0x00000000)


def move_data():
    return ('// Original classic-Mundo quiet boast; measured native finite60ticks.\n'
            '// No donor voice, rumble, model change or gameplay effect.\n'
            'scope DrMundoTaunt {\n'
            '    taunt:\n'
            '    Moveset.AFTER(60)\n'
            '    Moveset.SET_FLAG(1)\n'
            '    Moveset.END()\n'
            '}\n'
            'Character.edit_action_parameters(DRMUNDO,0xBD,File.DRMUNDO_ANIM_TAUNT,DrMundoTaunt.taunt,0x00000001)\n').encode('ascii')


def expected_main(prior):
    text=prior.replace('\r\n','\n');anchor='include "./air_motions_data.asm"';new='include "./taunt_data.asm"'
    if text.count(anchor)!=1 or new in text:raise ValueError('Exact qualified250 main required before own taunt')
    return text.replace(anchor,anchor+'\n'+new)


def expected_bindings(prior,action):
    result=json.loads(prior)
    if len(result['bindings'])!=53 or'TAUNT'in result['bindings']:raise ValueError('Exact53 existing owned bindings required')
    result['bindings']['TAUNT']=dict(action=action,loop=False)
    result['gameplay']['custom_action_overrides']['Taunt']='Original quiet classic-Mundo free-left boast/head acknowledgment; finite60ticks, exact ownedIdle endpoints, native callbacks/physics retained; no League animation or authentic voice claim'
    result['gameplay']['mode']='Fifty-four owned clips plus159 calibrated bank/214 routes; original classic acting with all existing mechanics preserved; live acceptance pending.'
    return result
