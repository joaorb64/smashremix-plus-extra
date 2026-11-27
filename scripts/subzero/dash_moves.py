"""Finite physical shoulder/forearm events; keep all four native C0 callbacks."""
from scripts.subzero.dash_data import DASH, markers


def move_data(clip, geometry, reference):
    report = clip['report']; found = dict(clip['markers'])
    if report['loop'] or report['duration_ticks'] != DASH['duration'] or report['source_fps'] != 60:
        raise ValueError('Original dash must remain finite40ticks/60fps')
    if any(found.get(name) != report['source_start']+tick for name, tick in markers().items()):
        raise ValueError('Dash phase markers differ')
    if reference['callbacks'] != [0x800D94C4, 0, 0x800D8C14, 0x800DDF44] or reference['owned_flags'] != 0x40000001:
        raise ValueError('Actual own C0 callback/TransN flags contract differs')
    lines = ['// Original physical shoulder/forearm check; no ice/freeze/armor.',
             '// Two actual limb volumes share group0 and one finite hit window.',
             'scope SubZeroDashData {', '    dash_attack:', '    Moveset.END_HITBOXES()',
             f"    Moveset.WAIT({DASH['on']})"]
    for index, name in enumerate(('upper_arm.R', 'forearm.R')):
        box = geometry['physical_bounds'][name]; x, y, z = map(int, box['center_local_native'])
        lines.append(f"    Moveset.HITBOX({box['engine_joint']},{index},0,{x},{y},{z},{box['radius_native']},1,1,{DASH['damage']},0,0,1,{DASH['bkb']},0,{DASH['kbg']},{DASH['angle']},0,1)")
    lines.extend((f"    Moveset.WAIT({DASH['off']-DASH['on']})", '    Moveset.END_HITBOXES()',
                  '    Moveset.END()', '}',
                  '// Parameter-only edit: native C0 main/interrupt/physics/map stay exact.',
                  'Character.edit_action_parameters(SUBZERO,0xC0,File.SUBZERO_ANIM_DASH_ATTACK,SubZeroDashData.dash_attack,0x40000001)'))
    return ('\n'.join(lines)+'\n').encode('ascii')


def expected_main(reference):
    text = reference['main.asm'].replace('\r\n', '\n')
    anchor = 'include "./SubZeroGrabs.asm"'
    if text.count(anchor) != 1 or 'include "./dash_data.asm"' in text:
        raise ValueError('Exact35clip baseline grab include required')
    return text.replace(anchor, anchor+'\ninclude "./dash_data.asm"')


def expected_bindings(reference):
    import json
    data = json.loads(reference['animation_sources.json'])
    if 'DASH_ATTACK' in data:
        raise ValueError('Do not replace accepted dash binding')
    data['DASH_ATTACK'] = dict(action='SUBZERO_DASH_ATTACK', loop=False)
    data['_status'] = 'Thirty-five prior clips/kit preserved; original physical shoulder/forearm dash; original native TransN/physics retained, live acceptance pending.'
    return data
