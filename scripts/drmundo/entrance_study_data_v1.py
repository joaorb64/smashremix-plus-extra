"""Unbound original arrival/settle takes; timings are reversible study defaults.
No action row, element, physical transition, entry effect or camera is assigned.
"""
MENU={
 'ENTRANCE_ARRIVE':dict(action='DRMUNDO_ENTRANCE_ARRIVE_STUDY',duration_ticks=90,loop=False,neutral_from=70,gesture='Quiet shoulder roll and glance across the stage; cleaver stays low'),
 'ENTRANCE_SETTLE':dict(action='DRMUNDO_ENTRANCE_SETTLE_STUDY',duration_ticks=30,loop=False,neutral_from=24,gesture='Small head nod and relaxed free-left-hand settle into ownedIdle')}
MARKERS={'ENTRANCE_ARRIVE':dict(START=0,LOOK=24,RELEASE=46,NEUTRAL=70,END=90),'ENTRANCE_SETTLE':dict(START=0,SETTLE=10,NEUTRAL=24,END=30)}
CHANGED=('spine','head','upper_arm.L','forearm.L')
