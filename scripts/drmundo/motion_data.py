"""Original classic-Mundo acting choices atop measured, unchanged native clocks."""
import math

SLOTS=('WALK_SLOW','WALK_MEDIUM','WALK_FAST','DASH','RUN','RUN_BRAKE','TURN')


def configuration(reference,playback):
    if not reference.get('pass_all') or set(reference['routes'])!=set(SLOTS):
        raise ValueError('The actual seven-route native reference must pass first')
    if not playback.get('pass_all')or set(playback['clips'])!={'WALK_SLOW','WALK_MEDIUM','WALK_FAST','RUN'}:
        raise ValueError('Actual complete native playback/sole-beat proof required')
    for clip in playback['clips'].values():
        if any(abs(f['actual_topn_rate']-1)>1e-6 or any(abs(r-1)>1e-6 for r in f['actual_body_rates'])for f in clip['frames']):
            raise ValueError('Actual native playback rate needs a new design calculation')
    speeds={row['action']:row for row in reference['native_speed_rows']if row['facing']==1}
    size=reference['actual_attribute_floats']['0x0']
    # This is the selected calibrated profile's actual conversion, checked by
    # the author. No native movement value is changed or baked into TopN.
    scale=1000/3
    result={}
    for slot in SLOTS:
        native=reference['routes'][slot];action=native['action'];row=dict(native)
        row.update(action_name='DRMUNDO_'+slot,original_adaptation=True,
            default_actor_size=size,source_to_native_scale=scale,
            native_command_override=-1,native_callbacks_unchanged=True,
            physics_root_forward_carry_baked=False,
            source_dip_policy='actual fixed-link excursion requirement plus1mm reserve; shallow centered plants',
            source_maximum_dip_m=.055,source_maximum_shin_angle_degrees=65.,
            source_hip_sway_gain=.6,source_hip_sway_bound_m=.075,source_tangent_ticks=.1,
            source_hip_center_offset_m=.01,
            body_sway_policy='bounded periodic model-local pelvis acting; native root0/TransN/TopN unchanged; no net loop carry')
        if action in speeds:
            trace=speeds[action];row['measured_speed_trace']=trace['frames'];row['representative_stick']=trace['stick']
            row['representative_speed_native']=trace['frames'][0]['ground_speed']
        if slot.startswith('WALK'):
            speed=row['representative_speed_native'];rate=speed/(scale*size)
            # A physical plant remains within the true short-legged reach.
            # Input varies continuously within each native tier: this nominal
            # plant is labeled for the measured representative stick only.
            # All three tiers share three source beat pairs per native loop,
            # preserving normalized foot phase at native phase transfers.
            # The inherited loops each contain only one pair; this quicker
            # short-legged shuffle is an explicit original acting choice.
            period=row['duration_ticks']/3
            stance=min(period*.4,.20/rate)
            row.update(period=period,source_beat_pairs=3,plant_phase=0.,stance=stance,
                backstroke_per_tick=rate,lift=.035,crouch=.034,
                plant_policy='measured representative-stick plant; variable-input slip remains native')
        elif slot in ('RUN','DASH','RUN_BRAKE'):
            run=reference['routes']['RUN'];speed=speeds[run['action']]['frames'][0]['ground_speed']
            rate=speed/(scale*size)
            preview=bytes.fromhex(run['command_preview_hex'])
            if preview[:12]!=bytes.fromhex('bc000003040000043800006a')or bytes.fromhex('0400000a3800006a')not in preview:
                raise ValueError('Actual native Run footstep command phase changed')
            first_step=int.from_bytes(preview[4:8],'big')&0x3ffffff
            row.update(period=run['duration_ticks'],source_beat_pairs=1,plant_phase=first_step+.5,stance=1.,
                backstroke_per_tick=rate,lift=.04,crouch=.039,
                plant_policy='brief actual-speed stance and explicitly lifted recovery; no SetAir')
        result[slot]=row
    result['DASH']['run_transition_tick']=reference['actual_attribute_floats']['0x70']
    return result


def markers(slot,row):
    end=row['duration_ticks']
    if slot.startswith('WALK')or slot=='RUN':
        return dict(LEFT_PLANT=round(row['plant_phase']),RIGHT_PLANT=round(row['plant_phase']+row['period']/2),LOOP=end)
    if slot=='DASH':return dict(START=0,NATIVE_RUN_WINDOW=round(row['run_transition_tick']),END=end)
    if slot=='RUN_BRAKE':return dict(BRAKE=0,SETTLE=20,END=end)
    if slot=='TURN':return dict(START=0,NATIVE_FACING_FLAG=4,END=end)
    raise ValueError(slot)
