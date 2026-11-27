"""Native events for the original free-left-palm grab/shove/back toss.

The source markers and actual native geometry are the authority. Capture and
release use the common native grab protocol; no pre-release melee damage is
added. The right-hand cleaver remains unchanged.
"""
from scripts.drmundo.grab_data import GRABS, markers, PALM_LOCAL_NATIVE

ACTIONS = {0xA6: 'GRAB', 0xA7: 'GRAB_PULL', 0xA9: 'THROW_F', 0xAA: 'THROW_B'}
HELD_ACTION = 0xA8


def move_data(clips, geometry):
    box = geometry['fist_left']
    if (box['engine_joint'], box['actual_native_faces'], tuple(box['center'])) != (10, 261, PALM_LOCAL_NATIVE):
        raise ValueError('Actual measured classic free-left-palm geometry required')
    if geometry['maximum_contact_outside_native'] > 0:
        raise ValueError('Search sphere must cover actual default-size palm geometry')
    lines = ['// Original physical free-left-palm search/shove/toss; right cleaver preserved.',
             'scope DrMundoGrabsData {']
    for slot, row in GRABS.items():
        clip = clips[slot]; report = clip['report']; found = dict(clip['markers'])
        if report['duration_ticks'] != row['duration'] or report['source_fps'] != 60 or report['loop']:
            raise ValueError('Owned source grab timing differs: '+slot)
        if any(found.get(name) != report['source_start']+tick for name, tick in markers(slot).items()):
            raise ValueError('Owned source grab marker differs: '+slot)
        lines.extend((f'    {slot.lower()}:', '    Moveset.END_HITBOXES()'))
        if slot == 'GRAB':
            lines.extend(('    Moveset.THROW_DATA(abort_descriptor)', f"    Moveset.WAIT({row['on']})",
                '    Moveset.HITBOX(10,0,0,%d,%d,%d,%d,1,1,0,0,0,0,0,0,100,281,0,1)' % (*box['center'], box['radius']),
                f"    Moveset.WAIT({row['off']-row['on']})", '    Moveset.END_HITBOXES()'))
        elif slot == 'GRAB_PULL':
            lines.append('    Moveset.THROW_DATA(abort_descriptor)')
        else:
            direction = 1 if slot == 'THROW_F' else 2
            lines.extend((f'    Moveset.THROW_DATA(throw_{slot[-1].lower()}_descriptor)',
                          f"    Moveset.WAIT({row['release']})",
                          f'    dw 0x5C00000{direction} // native release latch; actor-facing flag1 remains clear'))
        lines.append('    Moveset.END()')
    lines.extend(('    abort_descriptor:', '    dw -1,0,361,0,0,20,0', '    dw -1,0,361,0,0,20,0'))
    for slot in ('THROW_F', 'THROW_B'):
        row = GRABS[slot]
        lines.extend((f'    throw_{slot[-1].lower()}_descriptor:',
                      '    dw 0x34,%d,%d,%d,0,%d,0' % (row['damage'], row['angle'], row['kbg'], row['bkb']),
                      '    dw -1,0,361,0,0,20,0 // interrupted native release: no damage'))
    return ('\n'.join((*lines, '}', ''))).encode('ascii')
