"""First original ninja ground motions on the native clocks; no new physics."""
MOTIONS={
    'IDLE':dict(duration=275,loop=True,action=0xA,reference='Idle',stride=0.,lift=0.,lean=.008,crouch=.004,pump=.003),
    'WALK_SLOW':dict(duration=85,loop=True,action=0xB,reference='Walk slow',stride=.055,lift=.025,lean=.025,crouch=.008,pump=.025),
    'WALK_MEDIUM':dict(duration=95,loop=True,action=0xC,reference='Walk medium',stride=.085,lift=.035,lean=.04,crouch=.012,pump=.035),
    'WALK_FAST':dict(duration=64,loop=True,action=0xD,reference='Walk fast',stride=.12,lift=.05,lean=.06,crouch=.016,pump=.045),
    'DASH':dict(duration=29,loop=False,action=0xF,reference='Dash',stride=.09,lift=.04,lean=.14,crouch=.025,pump=.055),
    'RUN':dict(duration=20,loop=True,action=0x10,reference='Run',stride=.15,lift=.08,lean=.12,crouch=.025,pump=.07),
    'RUN_BRAKE':dict(duration=30,loop=False,action=0x11,reference='Run brake',stride=0.,lift=0.,lean=-.10,crouch=.055,pump=.01),
    'TURN':dict(duration=12,loop=False,action=0x12,reference='Turn',stride=0.,lift=0.,lean=.02,crouch=.025,pump=.01),
}


def action_name(slot):return 'SCORPION_MOTION_'+slot


def markers(slot):
    row=MOTIONS[slot];end=row['duration'];result=dict(START=0,END=end)
    if row['stride']:
        result.update(LEFT_SWING=end//4,LEFT_PLANT=end//2,RIGHT_SWING=end*3//4)
    if row['loop']:result['LOOP_JOIN']=end
    else:result['NEUTRAL_JOIN']=end
    return result
