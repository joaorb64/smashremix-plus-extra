"""Original guarded ninja acting on Sub-Zero's measured, unchanged native routes."""
import math

SLOTS = ('WALK_SLOW', 'WALK_MEDIUM', 'WALK_FAST', 'DASH', 'RUN', 'RUN_BRAKE', 'TURN')


def configuration(reference, playback, profile):
    if not reference.get('pass_all') or set(reference['routes']) != set(SLOTS):
        raise ValueError('Measure the actual own-ROM seven routes first')
    if not playback.get('pass_all') or set(playback['clips']) != {'WALK_SLOW', 'WALK_MEDIUM', 'WALK_FAST', 'RUN'}:
        raise ValueError('Measure the complete actual native clocks/boot beats first')
    for clip in playback['clips'].values():
        for row in clip['frames']:
            if abs(row['actual_topn_rate'] - 1) > 1e-6 or any(abs(rate - 1) > 1e-6 for rate in row['actual_body_rates']):
                raise ValueError('The proposed cadence needs recalculation for this actual native rate')
    conversion = profile['authoring_to_runtime']
    scales = [math.sqrt(sum(conversion[r][c]**2 for r in range(3))) for c in range(3)]
    if max(scales) - min(scales) > 1e-6 or scales[0] <= 0:
        raise ValueError('An isotropic actual source/native conversion is required')
    scale, size = scales[0], reference['actual_attribute_floats']['0x0']
    speeds = {r['action']: r for r in reference['native_speed_rows'] if r['facing'] == 1}
    result = {}
    for slot in SLOTS:
        row = dict(reference['routes'][slot])
        row.update(action_name='SUBZERO_' + slot, source_to_native_scale=scale,
                   default_actor_size=size, native_command_override=-1,
                   native_callbacks_unchanged=True, body_world_carry_baked=False,
                   source_maximum_dip_m=.20, source_heel_clearance_m=.0015,
                   source_tangent_ticks=.35, original_smash_adaptation=True)
        if row['action'] in speeds:
            trace = speeds[row['action']]
            row.update(measured_speed_trace=trace['frames'], representative_stick=trace['stick'],
                       representative_speed_native=trace['frames'][0]['ground_speed'])
        if slot.startswith('WALK'):
            period = row['duration_ticks'] / 2
            rate = row['representative_speed_native'] / (scale * size)
            row.update(period=period, source_beat_pairs=2, plant_phase=0., stance=period * .42,
                       backstroke_per_tick=rate, lift={'WALK_SLOW': .055, 'WALK_MEDIUM': .085, 'WALK_FAST': .11}[slot],
                       forward_lean_radians={'WALK_SLOW': .035, 'WALK_MEDIUM': .06, 'WALK_FAST': .09}[slot],
                       source_balance_m=.035, plant_policy='Actual representative-stick plant; two normalized ninja beat-pairs, variable input retains existing slip')
        elif slot in ('DASH', 'RUN', 'RUN_BRAKE'):
            run = reference['routes']['RUN']
            preview = bytes.fromhex(run['command_preview_hex'])
            if preview[:12] != bytes.fromhex('bc000003040000043800006a') or bytes.fromhex('0400000a3800006a') not in preview:
                raise ValueError('The actual retained Run footstep timing changed')
            step = int.from_bytes(preview[4:8], 'big') & 0x3ffffff
            rate = speeds[run['action']]['frames'][0]['ground_speed'] / (scale * size)
            row.update(period=run['duration_ticks'], source_beat_pairs=1, plant_phase=step + .5,
                       stance=4., backstroke_per_tick=rate, lift=.14, forward_lean_radians=.17,
                       source_balance_m=.065,
                       plant_policy='Run actual-speed stance around retained footsteps; finite Dash/Brake are explicitly blended transition acting')
        result[slot] = row
    result['DASH']['run_transition_tick'] = reference['actual_attribute_floats']['0x70']
    return result


def markers(slot, row):
    end = row['duration_ticks']
    if slot == 'RUN' and row.get('source_sprint_path_version') == 1:
        return dict(LEFT_PLANT=4,LEFT_TOE_OFF=6,RIGHT_PLANT=14,RIGHT_TOE_OFF=16,LOOP=end)
    if row['loop']:
        return dict(LEFT_PLANT=round(row['plant_phase']), RIGHT_PLANT=round(row['plant_phase'] + row['period'] / 2), LOOP=end)
    if slot == 'DASH':
        return dict(START=0, NATIVE_RUN_WINDOW=round(row['run_transition_tick']), END=end)
    if slot == 'RUN_BRAKE':
        return dict(BRAKE=0, SETTLE=20, END=end)
    if slot == 'TURN':
        return dict(START=0, NATIVE_FACING_FLAG=4, END=end)
    raise ValueError(slot)
