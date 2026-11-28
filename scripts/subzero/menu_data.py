"""Unexecuted menu-source study contract from the measured own966f lifecycle.

This declares five unique source resources, not new gameplay action slots.
No scene/menu binding is authored or installed by importing this module.
"""

REFERENCE_SHA256 = '508403eb0a0a4cb0318a0001a188e331828e9cd608efdda909ede255c2356c2c'
TABLE_COUNT = 15
SELECTED_SLOT = 4
BODY_ROLES = tuple(range(4, 29))
MENU = {
    'MENU_WAIT': dict(slots=(0,), original_file=0x5E8, duration=275, loop=True,
        terminal='native loop275 ->1,2,3; packed/source endpoint exact'),
    'MENU_WIN1': dict(slots=(1,), original_file=0x1AD, duration=120, loop=False,
        terminal='NULL proc_update holds final body after clock becomes0'),
    'MENU_WIN2': dict(slots=(2,), original_file=0x1AE, duration=120, loop=False,
        terminal='NULL proc_update holds final body after clock becomes0'),
    'MENU_WIN3': dict(slots=(3, 4), original_file=0x1AF, duration=120, loop=False,
        terminal='same resource/events/flags; selected4 alias of3, no new callback'),
    'MENU_LOSE': dict(slots=(5,), original_file=0x1B0, duration=36, loop=True,
        terminal='native loop36 ->1,2,3; restrained near-hold, no slow-breath claim'),
}
# The receipt's353/354/345 fields are decimal IDs: native0x161/162/159.
DONOR_FGM = {0: (), 1: ((84, 0x161),), 2: ((2, 0x162), (54, 0x159)),
    3: ((2, 0x162), (54, 0x161)), 4: ((2, 0x162), (54, 0x161)), 5: ()}
CONTACTS = {
    'MENU_WAIT': (0, 27, 55, 83, 110, 138, 165, 193, 220, 248, 275),
    'MENU_WIN1': (0, 8, 16, 24, 32, 48, 72, 96, 114, 118, 120),
    'MENU_WIN2': (0, 9, 18, 30, 42, 60, 72, 90, 108, 116, 120),
    'MENU_WIN3': (0, 6, 12, 20, 28, 42, 56, 80, 106, 116, 120),
    'MENU_LOSE': (0, 4, 8, 12, 16, 18, 22, 26, 30, 34, 36),
}


def sample_counts():
    return dict(integer_poses=sum(row['duration'] + 1 for row in MENU.values()),
        quarter_poses=sum(row['duration'] * 4 + 1 for row in MENU.values()),
        contact_poses=sum(len(row) for row in CONTACTS.values()))


def bindings():
    """Prospective editable Actions only; owned native flag/load proof pending."""
    return {slot: dict(action='SUBZERO_' + slot, loop=row['loop'],
        menu_slots=list(row['slots']), source_duration=row['duration'],
        source_roles=list(BODY_ROLES), original_finite_and_NULL_lifecycle=True)
        for slot, row in MENU.items()}


def reference_guard(reference):
    """Read-only measured contract; no native/source/body parity is inferred."""
    if not reference['pass_all'] or reference['actual_menu_count'] != TABLE_COUNT or reference['actual_selected_slot'] != SELECTED_SLOT or not reference['actual_aliased3_and4'] or not reference['actual_complete_unique_resource_clock_banks'] or not reference['actual_slot4_alias_initializer_plus3_updates']:
        raise ValueError('Measured15 rows/selected4/five complete resources/3-and4 bridge required')
    rows = reference['rows']
    if len(rows) != 6:
        raise ValueError('Exactly the measured0..5 roles required')
    for spec in MENU.values():
        for slot in spec['slots']:
            row = rows[slot]
            if (row['slot'], row['native_file'], row['native_flags'], row['actual_parser_frames'], row['actual_parser_loop']) != (slot, spec['original_file'], 0, spec['duration'] + 1, spec['loop']) or row['actual_body_order'] != list(BODY_ROLES) or not row['actual_generic_proc_update_is_NULL']:
                raise ValueError('Actual ordinary25 body/menu clock/flags/NULL contract differs')
            if slot != 4 and row['first_native_clock_zero_update'] != spec['duration']:
                raise ValueError('Measured native resource boundary differs')
    # Native clock0 does not imply initial pose or gameplay Idle. The Win1
    # constructor's final body stays distinct during all observed NULL updates.
    terminal = [row for row in rows[1]['actual_screen_updates'] if row['update'] >= 120]
    if len(terminal) != 4 or any(row['native_clock'] != 0 or row['status'] != 0x10001 or row['proc_update'] != 0 or row['maximum_body_delta_from_initial'] != 48.25 for row in terminal):
        raise ValueError('Actual finite body-held/NULL terminal witness differs')
    return rows
