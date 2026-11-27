"""Quiet original screen acting; measured native demo clocks are unchanged."""
MENU = {
    'MENU_VICTORY_1': dict(action='SCORPION_MENU_VICTORY_1', slots=[1], duration_ticks=120, loop=False,
                           endpoint='Return to exact owned Idle0 by100; native terminal holds it'),
    'MENU_VICTORY_2': dict(action='SCORPION_MENU_VICTORY_2', slots=[2], duration_ticks=120, loop=False,
                           endpoint='Closed-fist acknowledgment; exact owned Idle0 by108'),
    'MENU_SELECTED': dict(action='SCORPION_MENU_SELECTED', slots=[3, 4], duration_ticks=120, loop=False,
                          endpoint='Compact closed-fist guard by64, held through native terminal'),
    'MENU_LOSE': dict(action='SCORPION_MENU_LOSE', slots=[5], duration_ticks=36, loop=True,
                      endpoint='Small low-head breath loop; source0/36 exact, not an Idle callback'),
}
MARKERS = {
    'MENU_VICTORY_1': dict(START=0, ACKNOWLEDGE=32, NEUTRAL=100, END=120),
    'MENU_VICTORY_2': dict(START=0, ACKNOWLEDGE=38, NEUTRAL=108, END=120),
    'MENU_SELECTED': dict(START=0, GUARD_HOLD=64, END=120),
    'MENU_LOSE': dict(START=0, BREATH=18, LOOP_JOIN=36, END=36),
}
