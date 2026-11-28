"""Original six-punch clocks/joins from Zangief's actual enabled native routes."""
PASSED_DISPATCH_SHA256 = '34df939d3f2cb5934e942dfe8abc52a248631d44c82cf86c24352df14a7926ae'
PASSED_DISPATCH_HELPER = '40d2620c7e748710ee03a3f2adb7af795a71aa5d639d93c6a6612cd7a02a6a60'
PUNCHES = {
    'JAB_1': dict(action='ZANGIEF_JAB_1', native_action=0xBE, duration=22, loop=False, side='L', windows=((5,9),), ready=9),
    'JAB_2': dict(action='ZANGIEF_JAB_2', native_action=0xBF, duration=20, loop=False, side='R', windows=((4,8),), ready=11),
    'JAB_3': dict(action='ZANGIEF_JAB_3', native_action=0xDC, duration=32, loop=False, side='L', windows=((5,10),), ready=16),
    'RAPID_START': dict(action='ZANGIEF_RAPID_START', native_action=0xDD, duration=6, loop=False, windows=()),
    'RAPID_LOOP': dict(action='ZANGIEF_RAPID_LOOP', native_action=0xDE, duration=40, loop=True, windows=((4,6),(12,14),(20,22),(28,30),(35,37)), sides=('R','L','R','L','R')),
    'RAPID_END': dict(action='ZANGIEF_RAPID_END', native_action=0xDF, duration=9, loop=False, windows=()),
}
ARMS = {n+'.'+s for n in ('upper_arm','forearm') for s in ('L','R')}
# Reversible own-source acting deltas in metres, not source-game motion.
# Inward X and raised Z keep targets inside the actual .685m fixed-link arms.
GUARD = {'L':(-.06,-.20,.32), 'R':(.06,-.20,.32)}
PUNCH = {'L':(-.10,-.42,.40), 'R':(.10,-.42,.40)}


def smooth(t):
    t = min(1., max(0., t)); return t*t*t*(t*(t*6-15)+10)


def acting(slot, tick):
    """Entry0/1 absorbs the real ordinary constructor's extra first playback."""
    row = PUNCHES[slot]; guard = 0.; strikes = {'L':0., 'R':0.}
    if slot == 'RAPID_START':
        guard = smooth((tick-1)/5)
    elif slot == 'RAPID_END':
        guard = 1-smooth((tick-1)/8)
    elif slot == 'RAPID_LOOP':
        guard = 1.
        for i, ((on, off), side) in enumerate(zip(row['windows'], row['sides'])):
            start = 1 if i == 0 else row['windows'][i-1][1]
            if start <= tick <= off:
                strikes[side] = smooth((tick-start)/(on-start)) if tick <= on else 1-smooth((tick-on)/(off-on))
    else:
        on = row['windows'][0][0]; end = row['ready']
        strikes[row['side']] = smooth((tick-1)/(on-1)) if tick <= on else 1-smooth((tick-on)/(end-on))
    return guard, strikes


def join_reference(slot, tick):
    row = PUNCHES[slot]
    if slot.startswith('JAB_'):
        return 'IDLE' if tick <= 1 or tick >= row['ready'] else None
    if slot == 'RAPID_START':
        return 'IDLE' if tick <= 1 else 'GUARD' if tick == row['duration'] else None
    if slot == 'RAPID_END':
        return 'GUARD' if tick <= 1 else 'IDLE' if tick == row['duration'] else None
    return 'GUARD' if tick <= 1 or tick >= 37 or tick in (6,14,22,30) else None


def active_hand(slot, tick):
    row = PUNCHES[slot]
    for i, (on, off) in enumerate(row['windows']):
        if on <= tick < off:
            return row['sides'][i] if 'sides' in row else row['side']
    return None


def validate_dispatch(reference, dispatch):
    if not reference['pass_all'] or not dispatch['pass_all'] or not dispatch['callback_discovery_only'] or (len(dispatch['constructors']),len(dispatch['mains']),len(dispatch['interrupts'])) != (6,144,64):
        raise ValueError('Complete actual own six-constructor/144-main/64-input dispatch proof required')
    control = dispatch['native_non1P_bonus_control']
    if dispatch['helper_sha256'] != PASSED_DISPATCH_HELPER or (control['mapped_pointer_bytes'],control['mapped_header_bytes'],control['supplied_game_type'],control['actual_excluded_1P_game_type']) != (4,1,0,5) or not control['invalid_AFA90010_not_mapped']:
        raise ValueError('Actual passed V4 bounded non1P/input-service scope required')
    rows = {r['slot']:r for r in reference['actual_native_rows']}
    for slot, own in PUNCHES.items():
        row = rows[slot]
        if (row['action'],row['native_duration_ticks'],row['native_loop']) != (own['native_action'],own['duration'],own['loop']):
            raise ValueError('Actual own jab/rapid clock or route differs')
    # Reject real earlier cross-action routes that would invalidate this
    # explicit source join plan; do not silently alter native selectors.
    for row in dispatch['mains']+dispatch['interrupts']:
        if row['slot'].startswith('JAB_') and row.get('clock',5.) > 0 and not row['ready'] and row['actual_status']:
            raise ValueError('Actual native jab can advance before planned ready checkpoint; revise source joins first: '+str(row))
        if row['slot'] == 'RAPID_LOOP' and row.get('clock',5.) > 0 and not row['ready'] and row['actual_status']:
            raise ValueError('Actual rapid can exit away from planned guard checkpoints; revise source joins first: '+str(row))
    return True
