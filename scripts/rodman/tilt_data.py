"""Reversible original basketball-melee source pass from photographic63.

Existing jabs, box-out, disabled rapid and all special behavior stay exact.
Native30/40 clocks are measured; proposed10..14/14..20 contact windows are
original first-pass choices, not extracted NBA Hangtime animation/tuning.
"""
TILTS={
    'FTILT_HIGH':dict(action='RODMAN_FTILT_HIGH',native_actions=(0xC1,0xC2),duration=30,markers={'HIT_ON':10,'HIT_OFF':14},sides=('R',),aim=(.13,-.58,.20),design='Higher open-hand/forearm basketball check'),
    'FTILT':dict(action='RODMAN_FTILT',native_actions=(0xC3,),duration=30,markers={'HIT_ON':10,'HIT_OFF':14},sides=('R',),aim=(.13,-.58,-.05),design='Chest-height open-hand/forearm basketball check'),
    'FTILT_LOW':dict(action='RODMAN_FTILT_LOW',native_actions=(0xC4,0xC5),duration=30,markers={'HIT_ON':10,'HIT_OFF':14},sides=('R',),aim=(.13,-.58,-.28),design='Lower basketball reach/check from the same corrected planted Idle'),
    'UP_TILT':dict(action='RODMAN_UP_TILT',native_actions=(0xC7,),duration=40,markers={'HIT_ON':14,'HIT_OFF':20},sides=('L','R'),aim=(.18,-.24,.60),design='Two-palm upward rebound check; no held ball, projectile or jump'),
}


def changed(slot):return {name+'.'+side for name in ('upper_arm','forearm')for side in TILTS[slot]['sides']}


def weight(slot,tick):
    row=TILTS[slot];on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
    def smooth(t):
        t=min(1.,max(0.,t));return t*t*t*(10+t*(-15+6*t))
    if tick<=on:return smooth((tick-1)/(on-1))
    if tick<off:return 1.
    return 1-smooth((tick-off)/(row['duration']-off))
