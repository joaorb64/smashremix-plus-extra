"""Measured RUN-only sprint study; no native speed, clock or horizontal carry edits."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.scorpion.pose import apply_pose


RUN_MARKERS=dict(START=0,LEFT_CONTACT=0,LEFT_TOE_OFF=2,FLIGHT_1_START=3,
                 RIGHT_CONTACT=10,RIGHT_TOE_OFF=12,FLIGHT_2_START=13,LOOP_JOIN=20,END=20)


def interpolate(tick,keys):
    if tick<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y)in zip(keys,keys[1:]):
        if tick<=b:return x+(y-x)*(tick-a)/(b-a)
    return keys[-1][1]


def pose(posing,tick,backstroke_m_per_tick):
    """Two2-tick stance intervals separated by visible airborne foot recovery.

    Source endpoint remains the reviewed neutral, not an additional body-carrier
    translation. The backstroke is derived from the captured native75/tick,
    actual1.05 TopN scale and actual authoring-to-native forward conversion.
    """
    rig=posing.rig;apply_pose(rig,posing.idle);targets={s:posing.feet[s].copy()for s in 'LR'}
    if tick in (0,20):return targets,list('LR'),{s:posing.hands[s].copy()for s in 'LR'},{s:dict(requested=list(posing.hands[s]),fitted=list(posing.hands[s]),correction_m=0.)for s in 'LR'}
    step=backstroke_m_per_tick
    # Contact paths are exactly linear. Lifted recovery is deliberately free
    # to move relative to the ground; no animation-induced SetAir is implied.
    paths={
        'L':[(0,0.,0.),(2,2*step,0.),(3,.52,.12),(5,.60,.42),(7,.28,.51),
             (10,-.06,.40),(13,-.22,.28),(16,-.12,.16),(18,-.05,.065),(20,0.,0.)],
        'R':[(0,0.,0.),(2,.06,.10),(4,.08,.38),(6,-.10,.52),(8,-.40,.22),
             (10,-2*step,0.),(12,0.,0.),(13,.18,.14),(15,.30,.45),
             (17,.14,.35),(18,.06,.20),(20,0.,0.)],
    }
    crouch=interpolate(tick,[(0,0.),(1,.055),(2,.125),(3,.085),(5,-.025),
                             (7,-.015),(9,.070),(10,.105),(12,.105),(13,.065),
                             (15,-.025),(17,-.015),(19,.020),(20,0.)])
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix
    phase=math.tau*tick/20;sine=math.sin(phase);weight=math.sin(math.pi*tick/20)**2
    rig.pose.bones['spine'].rotation_euler.x+=.20*weight
    rig.pose.bones['spine'].rotation_euler.z+=.08*sine;bpy.context.view_layer.update()
    hands={};arm_fit={}
    for side,sign in (('L',1),('R',-1)):
        upper,lower,end=[rig.pose.bones[n+'.'+side]for n in ('upper_arm','forearm','hand')]
        # Move the guarded hand with its actual torso/shoulder frame before
        # adding the counter-swing. A fixed world-space hand during pelvis
        # compression had asked the source arm to span that compression too.
        hand=upper.parent.matrix@posing.run_guard_parent_local[side]
        hand+=Vector((sign*.015*weight,sign*.14*sine,.025*weight-.025*sign*sine))
        requested=hand.copy()
        reach=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length
        delta=hand-upper.head;limit=reach-.020
        # Deliberately construct an anatomical guarded swing before IK; the
        # solver's independent endpoint/reach assertions remain unchanged.
        # This radius fit changes only the desired hand, never a bone length.
        if delta.length>limit:hand=upper.head+delta.normalized()*limit
        correction=(hand-requested).length
        if correction>.080:raise ValueError('Guarded arm target needs more than80mm source refinement: '+str(dict(frame=tick,side=side,requested=list(requested),shoulder=list(upper.head),actual_two_link_reach_m=reach,required_correction_m=correction)))
        arm_fit[side]=dict(requested=list(requested),fitted=list(hand),correction_m=correction,actual_two_link_reach_m=reach,constructed_reach_reserve_m=reach-(hand-upper.head).length)
        hands[side]=hand
        posing.limb(side,hand)
        path=paths[side];targets[side].y+=interpolate(tick,[(k,y)for k,y,z in path]);targets[side].z+=interpolate(tick,[(k,z)for k,y,z in path])
        posing.limb(side,targets[side],foot=True)
    bpy.context.view_layer.update()
    support=['L']if tick<=2 else ['R']if 10<=tick<=12 else []
    return targets,support,hands,arm_fit
