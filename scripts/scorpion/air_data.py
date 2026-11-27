"""Original acting for the measured native11-route/10-clip air group.

Only motion files will change. All original action clocks, hidden programs,
event offsets, callbacks, jump inputs and physics remain native.
"""
AIR_MOTIONS={
    'RUN_TURN':dict(actions=[0x13],duration=28,loop=False,flags=0x40000001,root='TransN',start='RUN0',end='RUN0_OPPOSITE_TOP_YAW'),
    'JUMP_SQUAT':dict(actions=[0x14,0x15],duration=11,loop=False,flags=1,root=None,start='GROUND0',end='JUMP0'),
    'JUMP_F':dict(actions=[0x16],duration=35,loop=False,flags=1,root=None,start='JUMP0',end='AIR0'),
    'JUMP_B':dict(actions=[0x17],duration=40,loop=False,flags=0x80000001,root='XRotN',start='JUMP0',end='AIR0'),
    'AIR_JUMP_F':dict(actions=[0x18],duration=50,loop=False,flags=1,root=None,start='AIR0',end='AIR0'),
    'AIR_JUMP_B':dict(actions=[0x19],duration=35,loop=False,flags=0x80000001,root='XRotN',start='AIR0',end='AIR0'),
    'FALL':dict(actions=[0x1A],reference='FALL_START',duration=8,loop=False,flags=1,root=None,start='AIR0',end='AIR0'),
    'FALL_AERIAL':dict(actions=[0x1B],reference='FALL_LOOP',duration=8,loop=True,flags=1,root=None,start='AIR0',end='AIR0'),
    'LANDING_LIGHT':dict(actions=[0x1F],duration=11,loop=False,flags=1,root=None,start='LAND0',end='GROUND0'),
    'LANDING_HEAVY':dict(actions=[0x20],duration=11,loop=False,flags=1,root=None,start='LAND_HEAVY0',end='GROUND0'),
}
ROOT_PROGRAM_SHA={
    'RUN_TURN':'bd289a5883d7c1f66ce01983e23abee538e236492288da856e8c041ca381b926',
    'JUMP_B':'46e3f2c1b6d5f0d3fc8db8998812fa5847eec6151b0faec5d369fa45863ade33',
    'AIR_JUMP_B':'7a3c4b1b0e7478d3eae065561709e0432519c2ee9f7d1363635e91fe36537cee',
}


def action_name(slot):return 'SCORPION_AIR_MOTION_'+slot


def markers(slot):
    end=AIR_MOTIONS[slot]['duration'];result=dict(END=end)
    if slot=='RUN_TURN':result.update(INHERITED_LR_FLIP=19,NATIVE_RUN_NEXT=28)
    elif slot=='JUMP_SQUAT':result.update(NATIVE_KNEE_PRIVATE_LAUNCH=4,UNUSED_NATIVE_KNEE_TAIL=5)
    elif slot.startswith('LANDING_'):result.update(CONTACT=0,NATIVE_INITIALIZER_CONTROLS_RATE=0)
    elif slot=='AIR_JUMP_B':result.update(INHERITED_FLIP_BEGIN=0,INHERITED_FLIP_TUCK=10,INHERITED_FLIP_OPEN=25)
    elif slot in ('FALL','FALL_AERIAL'):result.update(NATIVE_SELECTOR_BY_JUMP_BYTE=0)
    else:result.update(TUCK=8,RECOVER=end-5)
    return result
