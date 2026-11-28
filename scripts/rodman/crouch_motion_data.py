"""Reversible source29 study; no gameplay binding or damage specification.

Own defensive crouch and a low right-hand check, authored from photographic
V5 Idle. Durations retain the measured native clock opportunities, not the
inherited crouch poses. Hand window is a source-review marker only.
"""
SOURCE25 = '44f5d18c26fd5f190da9428ea5e95136e30888b894e14909c6b6ce2753d0b39b'
BASE = 'artifacts/rodman/tilts-20261128/source-v5'
AUTHOR25 = 'd946dfad5dd31ce9b9b280385e0e8e5013fe5506355e5232ca9e8b2ef957a7e7'
AUDIT524 = 'fb30f8bb66bbc61b0f03310af475db6ded619ad5b565615cd482e13cee65f77c'
CONTRACT = '13e057971a4292443b625122ccb8057ae7b16d5518721ab0b8ee55400a4b98ad'
DEPTH_FRACTION = .10
TAKES = {
    'CROUCH_DOWN': dict(action='RODMAN_CROUCH_DOWN_OWN_V1', duration=8, loop=False, markers={'LOWER_BEGIN':0,'LOWER_END':8}),
    'CROUCH_WAIT': dict(action='RODMAN_CROUCH_WAIT_OWN_V1', duration=160, loop=True, markers={'LOOP_BEGIN':0,'LOOP_END':160}),
    'CROUCH_UP': dict(action='RODMAN_CROUCH_UP_OWN_V1', duration=10, loop=False, markers={'RISE_BEGIN':0,'RISE_END':10}),
    'DOWN_TILT': dict(action='RODMAN_DOWN_TILT_CROUCH_OWN_V1', duration=31, loop=False, markers={'HAND_ON':10,'HAND_OFF':14,'RECOVERED':30}),
}
LEG_DOMAIN = {'pelvis', *(n+'.'+s for n in ('thigh','shin','foot') for s in ('L','R'))}


def changed(slot):
    return LEG_DOMAIN | ({'upper_arm.R','forearm.R'} if slot == 'DOWN_TILT' else set())


def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)


def crouch_weight(slot,t):
    if slot=='CROUCH_DOWN':return smooth(t/8)
    if slot=='CROUCH_UP':return 1-smooth(t/10)
    return 1.


def hand_weight(t):
    if t<=1 or t>=30:return 0.
    if t<10:return smooth((t-1)/9)
    if t<=14:return 1.
    return 1-smooth((t-14)/16)


def contacts(row):
    if 'HAND_ON'in row['markers']:return [0,1,10,12,14,30,31]
    d=row['duration'];return sorted({0,1,d/4,d/2,3*d/4,d-1,d})


JOINS = [
    (('IDLE',0),('CROUCH_DOWN',0)),
    (('CROUCH_DOWN',8),('CROUCH_WAIT',0)),
    (('CROUCH_WAIT',0),('CROUCH_WAIT',160)),
    (('CROUCH_WAIT',0),('CROUCH_UP',0)),
    (('CROUCH_UP',10),('IDLE',0)),
    (('CROUCH_WAIT',0),('DOWN_TILT',0)),
    (('CROUCH_WAIT',1),('DOWN_TILT',1)),
    (('CROUCH_WAIT',159),('DOWN_TILT',30)),
    (('CROUCH_WAIT',0),('DOWN_TILT',31)),
]
