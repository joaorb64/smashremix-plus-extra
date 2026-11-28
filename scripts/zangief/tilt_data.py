"""Tentative original wrestling tilts; no source-game motion/audio claim.

Clocks/routes come from the own read-only33-file capture. Targets and contact
volumes must be measured from the actual source inspector/geometry, not copied
from another character. No package or native binding is changed by this module.
"""
TILTS={
    'TILT_F_HIGH':dict(action='ZANGIEF_TILT_F_HIGH',native_actions=(0xC1,0xC2),duration=30,reference='IDLE0',markers={'HIT_ON':9,'HIT_OFF':14},design='Rising open-hand/forearm chop toward shoulder height'),
    'TILT_F':dict(action='ZANGIEF_TILT_F',native_actions=(0xC3,),duration=30,reference='IDLE0',markers={'HIT_ON':9,'HIT_OFF':14},design='Broad forearm/palm chest check'),
    'TILT_F_LOW':dict(action='ZANGIEF_TILT_F_LOW',native_actions=(0xC4,0xC5),duration=30,reference='IDLE0',markers={'HIT_ON':9,'HIT_OFF':14},design='Lower forearm/body check; fixed source boots'),
    'TILT_U':dict(action='ZANGIEF_TILT_U',native_actions=(0xC7,),duration=40,reference='IDLE0',markers={'HIT_ON':12,'HIT_OFF':18},design='Upward double-palm shove and guard return'),
    'TILT_D':dict(action='ZANGIEF_TILT_D',native_actions=(0xC9,),duration=31,reference='CROUCH_WAIT0',markers={'HIT_ON':9,'HIT_OFF':14},design='Low forearm/palm check from measured crouch; native finite return to CrouchWait'),
}
# The seed reads source identity from the exact executed inspector contract;
# this proposal never guesses an Action count or substitutes another source.

def validate_reference(reference):
    rows={r['action']:r for r in reference['native_rows']}
    for slot,row in TILTS.items():
        for action in row['native_actions']:
            measured=rows[action]
            if measured['duration_ticks']!=row['duration']or measured['flags']!=0 or measured['loop']:raise ValueError('Own actual measured native tilt clock/format differs: '+slot)
        on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
        if not 0<on<off<row['duration']:raise ValueError('Tentative physical window must be finite and inside its own source clock')
    return True
