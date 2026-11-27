"""Unexecuted original classic acting defaults; native menu probe comes first."""

MENU = {
    'MENU_VICTORY_1': dict(action='DRMUNDO_MENU_VICTORY_1', slots=[1],
        duration_ticks=120, loop=False, neutral_from=100,
        gesture='Free-left boast and small proud nod; held cleaver stays low'),
    'MENU_VICTORY_2': dict(action='DRMUNDO_MENU_VICTORY_2', slots=[2],
        duration_ticks=120, loop=False, neutral_from=108,
        gesture='Relaxed free-left acknowledgment and head tilt'),
    'MENU_SELECTED': dict(action='DRMUNDO_MENU_SELECTED', slots=[3, 4],
        duration_ticks=120, loop=False, held_from=64,
        gesture='Compact free-left flex; steady head and low cleaver at terminal'),
    'MENU_LOSE': dict(action='DRMUNDO_MENU_LOSE', slots=[5],
        duration_ticks=36, loop=True,
        gesture='Small slumped-head breath loop; no automatic Idle transition'),
}

MARKERS = {
    'MENU_VICTORY_1': dict(START=0, BOAST=32, NEUTRAL=100, END=120),
    'MENU_VICTORY_2': dict(START=0, ACKNOWLEDGE=38, NEUTRAL=108, END=120),
    'MENU_SELECTED': dict(START=0, FLEX_HOLD=64, END=120),
    'MENU_LOSE': dict(START=0, BREATH=18, LOOP_JOIN=36, END=36),
}

CHANGED = ('spine', 'head', 'upper_arm.L', 'forearm.L')

