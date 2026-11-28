"""Original source crouch support, preserving measured native state clocks."""
CROUCH={
 'CROUCH_DOWN':dict(action='ZANGIEF_CROUCH_DOWN',native_action=0x1C,duration=8,loop=False),
 'CROUCH_WAIT':dict(action='ZANGIEF_CROUCH_WAIT',native_action=0x1D,duration=160,loop=True),
 'CROUCH_UP':dict(action='ZANGIEF_CROUCH_UP',native_action=0x1E,duration=10,loop=False),
}
CHANGED_BONES={'pelvis','spine','head','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'}
# Reversible acting defaults, in the selected source's metres/radians. Actual
# links/targets/roll and geometry are measured; no donor translation imported.
PELVIS_DIP_M=.08
TORSO_LEAN_RADIANS=.055
HEAD_COUNTER_RADIANS=-.025
WAIT_HEAD_BREATH_RADIANS=.007

def validate_reference(reference):
    if not reference['pass_all']or not reference['read_only']or reference['CPU_Blender_export_build_executed']:raise ValueError('Actual own read-only crouch route proof required')
    rows={r['slot']:r for r in reference['rows']}
    if set(rows)!=set(CROUCH):raise ValueError('Exactly three measured crouch routes required')
    for slot,row in CROUCH.items():
        found=rows[slot]
        if(found['action'],found['duration_ticks'],found['loop'],found['flags'])!=(row['native_action'],row['duration'],row['loop'],0):raise ValueError('Own native crouch clock/loop/body contract differs')
    return True
