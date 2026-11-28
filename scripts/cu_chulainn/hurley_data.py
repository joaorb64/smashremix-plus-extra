"""Original finite hurley heights/spear-up source proposal, not game motions.

Own capture supplies30/40 clocks and ordinary flags0. Existing three specials,
12 actor clips,23 actual saved Actions and all current35 inputs stay protected.
Down shield sweep waits for an independently accepted owned crouch endpoint.
"""
STUDY={
 'HURLEY_HIGH':dict(action='CUCHULAINN_HURLEY_HIGH',native_actions=(0xC1,0xC2),duration=30,flags=0,markers={'HURLEY_SHOW':3,'HIT_ON':9,'REFLECT_ON':9,'HIT_OFF':14,'REFLECT_OFF':14,'HURLEY_HIDE':27},wrist_strike_from_shoulder=(.02,-.54,-.12),design='Committed high bronze-hurley swing; visible head reflects only during the finite physical strike'),
 'HURLEY_MID':dict(action='CUCHULAINN_HURLEY_MID',native_actions=(0xC3,),duration=30,flags=0,markers={'HURLEY_SHOW':3,'HIT_ON':9,'REFLECT_ON':9,'HIT_OFF':14,'REFLECT_OFF':14,'HURLEY_HIDE':27},wrist_strike_from_shoulder=(.02,-.54,-.25),design='Committed chest-height bronze-hurley swing, shared tip/shaft contact group'),
 'HURLEY_LOW':dict(action='CUCHULAINN_HURLEY_LOW',native_actions=(0xC4,0xC5),duration=30,flags=0,markers={'HURLEY_SHOW':3,'HIT_ON':9,'REFLECT_ON':9,'HIT_OFF':14,'REFLECT_OFF':14,'HURLEY_HIDE':27},wrist_strike_from_shoulder=(.02,-.54,-.38),design='Lower bronze-hurley swing from the same planted stance; no crouch transplant'),
 'SPEAR_UP_TILT':dict(action='CUCHULAINN_SPEAR_UP_TILT',native_actions=(0xC7,),duration=40,flags=0,markers={'HIT_ON':12,'HIT_OFF':18},wrist_strike_from_shoulder=(-.02,-.28,.38),design='Planted upward thrust with the preserved visible long spear; no jump or projectile'),
}
ALLOWED_POSE_BONES={'spine','head','upper_arm.R','forearm.R','hand.R'}
HURLEY_MESH='CuChulainnBronzeHurley'
HURLEY_LENGTH_M=.85
HURLEY_SHOW=3
HURLEY_HIDE=27
INSPECTION_SHA256='97ea8b28af69f6c7c1a0068c9c85504568fc148d99d6c68e482e5e02cd7cac28'
SOURCE_SHA256='a218122e4730e38770f965576856f2ac0dac820b49c33cf6ec6b075662e397d3'
def validate_native_reference(inventory):
    rows={r['action']:r for r in inventory['actual_native_rows']}
    for row in STUDY.values():
        for action in row['native_actions']:
            actual=rows[action]
            if(actual['decoded_duration_ticks'],actual['flags'],actual['loop'])!=(row['duration'],row['flags'],False):raise ValueError('Own actual30/40 ordinary native A clock/flags changed')
        if not 0<row['markers']['HIT_ON']<row['markers']['HIT_OFF']<row['duration']:raise ValueError('Original finite physical window must be inside its own measured source clock')
    return True
