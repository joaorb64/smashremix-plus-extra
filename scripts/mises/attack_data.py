"""Reversible original book-hand normals; no historical fighting-style claim."""

import math

ATTACKS = {
    'JAB_1': dict(duration=24, on=8, off=11, recover=14, damage=3, angle=70, combo=14),
    'JAB_2': dict(duration=30, on=10, off=14, recover=25, damage=4, angle=45),
    'FTILT_HIGH': dict(duration=32, on=11, off=15, recover=29, damage=7, angle=60, height=1.43),
    'FTILT': dict(duration=32, on=11, off=15, recover=29, damage=7, angle=40, height=1.16),
    'FTILT_LOW': dict(duration=32, on=11, off=15, recover=29, damage=7, angle=25, height=.96),
    'UTILT': dict(duration=32, on=10, off=14, recover=29, damage=7, angle=85),
    'DTILT': dict(duration=36, on=12, off=17, recover=32, damage=6, angle=70),
}


def proposal(clips, book):
    """A reviewable native proposal from actual source timing/book surfaces."""
    if set(clips) != set(ATTACKS) or book['native_actual_faces_matched'] != 48 or book['engine_joint'] != 10:
        raise ValueError('Complete seven saved normals and original48 native book faces required')
    center, radius = book['hitbox_center'], book['hitbox_radius']
    if radius != math.ceil(book['radius_local_before_default_size'] * book['actual_default_size']) + 2:
        raise ValueError('Book radius must contain the actual geometry/default size exactly once')
    lines = ['// Proposed original physical book normals; source/packed review and installation pending.',
             '// Reversible fictional game design; no historical attack or fighting-style claim.',
             'scope MisesAttacksData {']
    for slot, row in ATTACKS.items():
        clip = clips[slot]
        if clip['duration_ticks'] != row['duration'] or clip['source_fps'] != 60 or clip['loop'] or clip['markers']['HIT_1_ON'] != row['on'] or clip['markers']['HIT_1_OFF'] != row['off']:
            raise ValueError('Actual saved normal timing differs: ' + slot)
        lines += ['    ' + slot.lower() + ':', '    Moveset.END_HITBOXES()']
        if slot.startswith('JAB_'):
            lines.append('    dw 0x58000000 // native finite-jab input flag')
        lines += ["    Moveset.WAIT(%d)" % row['on'],
                  '    Moveset.HITBOX(10,0,0,%d,%d,%d,%d,1,1,%d,0,0,1,20,0,70,%d,0,1)'
                  % (*center, radius, row['damage'], row['angle']),
                  "    Moveset.WAIT(%d)" % (row['off'] - row['on']),
                  '    Moveset.END_HITBOXES()']
        if 'combo' in row:
            if clip['markers'].get('COMBO') != row['combo'] or row['combo'] != row['recover']:
                raise ValueError('Native jab input opens only at the authored Idle join')
            lines += ["    Moveset.WAIT(%d)" % (row['combo'] - row['off']),
                      '    dw 0x58000001 // ordinary jab1 to jab2 at exact Idle join']
        lines.append('    Moveset.END()')
    lines += ['}', '']
    actions = {'Jab1': 'JAB_1', 'Jab2': 'JAB_2', 'FTiltHigh': 'FTILT_HIGH',
               'FTiltMidHigh': 'FTILT_HIGH', 'FTilt': 'FTILT', 'FTiltMidLow': 'FTILT_LOW',
               'FTiltLow': 'FTILT_LOW', 'UTilt': 'UTILT'}
    binding = ['// Proposed common native input/physics/collision; no added status.',
               'include "./attacks_data.asm"']
    binding += ['Character.edit_action_parameters(MISES, Action.%s, File.MISES_ANIM_%s, MisesAttacksData.%s, 0x1)'
                % (action, slot, slot.lower()) for action, slot in actions.items()]
    binding.append('// DTilt binding WITHHELD: this source study ends at Idle; actual own CrouchWait must be measured and matched first.')
    for table in ('jab_3', 'rapid_jab'):
        binding += ['Character.table_patch_start(%s, Character.id.MISES, 4)' % table,
                    'dw Character.%s.DISABLED' % table, 'OS.patch_end()']
    return ('\n'.join(lines)).encode('ascii'), ('\n'.join(binding) + '\n').encode('ascii')

