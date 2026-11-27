"""Finite physical C0 events with unchanged native callbacks and AV clocks."""
import json
from scripts.drmundo.dash_data import DASH,markers


def move_data(clip,geometry,reference):
    report=clip['report'];found=dict(clip['markers'])
    if report['loop']or report['duration_ticks']!=40 or report['source_fps']!=60:raise ValueError('Dash finite40ticks/60fps contract differs')
    if any(found.get(name)!=report['source_start']+tick for name,tick in markers().items()):raise ValueError('Source dash phase marker differs')
    if reference['callbacks']!=[0x800D94C4,0,0x800D8C14,0x800DDF44]or reference['owned_flags']!=0x40000001:raise ValueError('Own native C0 callbacks/TransN contract differs')
    lines=['// Original classic cleaver/shoulder dash; original native C0 callbacks/root stay exact.',
        '// Actual original primaryFileEB+110C non-contact commands retain clocks0/6.',
        'scope DrMundoDashData {','    dash_attack:','    dw 0x50000000 // original attack voice, frame0',
        '    Moveset.END_HITBOXES()','    Moveset.AFTER(6)',
        '    dw 0x98004C00,0,0,0 // exact original native GFX command, frame6',
        '    dw 0x4C000029 // exact original native AV command, frame6',f"    Moveset.WAIT({DASH['on']-6})"]
    for index,name in enumerate(('cleaver','shoulder')):
        box=geometry['physical_bounds'][name];x,y,z=map(int,box['center_local_native']);damage=DASH['damage']if name=='cleaver'else DASH['shoulder_damage']
        if box['engine_joint']!=(16 if name=='cleaver'else 14)or box['actual_native_faces']!=(104 if name=='cleaver'else 285):raise ValueError('Actual classic cleaver/shoulder geometry differs')
        lines.append(f"    Moveset.HITBOX({box['engine_joint']},{index},0,{x},{y},{z},{box['radius_native']},1,1,{damage},0,0,1,{DASH['bkb']},0,{DASH['kbg']},{DASH['angle']},{5 if name=='cleaver'else 0},2)")
    lines.extend((f"    Moveset.WAIT({DASH['off']-DASH['on']})",'    Moveset.END_HITBOXES()','    Moveset.END()','}',
        'Character.edit_action_parameters(DRMUNDO,0xC0,File.DRMUNDO_ANIM_DASH_ATTACK,DrMundoDashData.dash_attack,0x40000001)'))
    return ('\n'.join(lines)+'\n').encode('ascii')


def expected_main(reference):
    text=reference['main.asm'].replace('\r\n','\n');anchor='include "./DrMundoGrabs.asm"'
    if text.count(anchor)!=1 or 'include "./dash_data.asm"'in text:raise ValueError('Exact229 baseline grab include required')
    return text.replace(anchor,anchor+'\ninclude "./dash_data.asm"')


def expected_bindings(reference):
    result=json.loads(reference['animation_sources.json'])
    if 'DASH_ATTACK'in result['bindings']:raise ValueError('Do not replace an accepted dash binding')
    result['bindings']['DASH_ATTACK']=dict(action='DRMUNDO_DASH_ATTACK',loop=False)
    result['gameplay']['custom_action_overrides']['Dash Attack']='Original physical classic cleaver/shoulder dash;40ticks/contact9..16; original native TransN/callbacks/AV clocks retained; no armor/heal/magic/source-game animation claim'
    result['gameplay']['mode']='Thirty-five prior clips/159 calibrated bank/214routes preserved; original physical C0 dash with unchanged native carry; live acceptance pending.'
    return result
