"""Reversible original basketball box-out and short physical jab-chain tuning.

These are Smash designs, not extracted NBA Hangtime motions. Source poses and
actual contact clouds must pass review before these defaults are installed.
"""
KIT={
    'BOXOUT_GROUND':dict(action='RODMAN_BOXOUT_GROUND',duration=44,markers={'BALL_SHOW':2,'HIT_ON':11,'HIT_OFF':16,'BALL_HIDE':30}),
    'BOXOUT_AIR':dict(action='RODMAN_BOXOUT_AIR',duration=44,markers={'BALL_SHOW':2,'HIT_ON':11,'HIT_OFF':16,'BALL_HIDE':30}),
    'JAB_1':dict(action='RODMAN_JAB_1',duration=18,markers={'HIT_ON':6,'HIT_OFF':9,'CHAIN_OPEN':9,'CHAIN_CLOSE':17}),
    'JAB_2':dict(action='RODMAN_JAB_2',duration=22,markers={'HIT_ON':7,'HIT_OFF':11,'CHAIN_OPEN':11,'CHAIN_CLOSE':21}),
    'JAB_3':dict(action='RODMAN_JAB_3',duration=30,markers={'HIT_ON':10,'HIT_OFF':14}),
}
OLD_SOURCE='51b0456865d039ae18f7e8780d838feac47f6aa24d0d6b4ed6c2fa318ab58e55'
OLD_MANIFEST='bc965ce7551a20c48d5bc5f3ee8b08f89b63fc5ad92313e73a2516996274a120'
CHANGED_BONES=('spine','head','upper_arm.L','forearm.L','upper_arm.R','forearm.R')
PROPOSED_NATIVE={
    'BOXOUT_GROUND':dict(damage=10,angle=65,group=0,element=0),
    'BOXOUT_AIR':dict(damage=10,angle=65,group=0,element=0),
    'JAB_1':dict(damage=3,angle=70,group=0,element=0),
    'JAB_2':dict(damage=3,angle=60,group=0,element=0),
    'JAB_3':dict(damage=6,angle=40,group=0,element=0),
}
