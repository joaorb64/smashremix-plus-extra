"""Original ninja acting in body space; inherited hidden roots stay external."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.scorpion.pose import apply_pose,copy_pose,blend
from scripts.scorpion.combat_pose import CombatPosing
from scripts.scorpion.air_data import AIR_MOTIONS


def smooth(t):t=min(1.,max(0.,t));return t*t*(3-2*t)


class AirPosing:
    def __init__(self,rig,profile,ground,air,run):
        self.rig=rig;self.profile=profile;self.ground=ground;self.air=air;self.run=run
        self.ground_pose=CombatPosing(rig,ground,profile);self.air_pose=CombatPosing(rig,air,profile);self.inverse=Matrix(profile['authoring_to_runtime']).inverted()
        # Use the measured perpendicular bend rather than an axial shin
        # vector that can cross Euler charts around a closed knee trajectory.
        for posing in (self.ground_pose,self.air_pose):
            apply_pose(rig,posing.idle)
            posing.parent_hands={s:rig.pose.bones['upper_arm.'+s].parent.matrix.inverted()@rig.pose.bones['hand.'+s].head for s in 'LR'}
            for side in 'LR':
                thigh,shin,foot=[rig.pose.bones[n+'.'+side]for n in ('thigh','shin','foot')];axis=(foot.head-thigh.head).normalized();raw=shin.head-thigh.head;bend=raw-axis*raw.dot(axis)
                if bend.length<1e-5:raise ValueError('Actual baseline leg has no stable perpendicular bend')
                posing.poles[side]=bend
        self.squat(4);self.takeoff=copy_pose(rig)

    def limbs(self,posing,pulse,*,lift=0.,turn=0.,arms=.025):
        rig=self.rig;targets={};hands={}
        for side,sign in (('L',1),('R',-1)):
            upper,lower,end=[rig.pose.bones[n+'.'+side]for n in ('upper_arm','forearm','hand')];target=upper.parent.matrix@posing.parent_hands[side]+Vector((sign*.005*pulse,sign*arms*pulse,.02*pulse));reserve=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length-(target-upper.head).length
            if reserve<.005:raise ValueError('Air acting hand target has less than5mm reach reserve: '+str((side,pulse,reserve)))
            posing.limb(side,target);hands[side]=target.copy();targets[side]=posing.feet[side]+Vector((0,sign*.035*pulse,lift*pulse));posing.limb(side,targets[side],foot=True,yaw=sign*turn*pulse)
        bpy.context.view_layer.update();return targets,hands

    def squat(self,tick,amount=.105):
        # Native private launch counter reaches4 after four updates, which
        # alone does not establish whether the visible source clock is3/4.
        # Hold the exact takeoff across both clocks (and unused later tail).
        p=self.ground_pose;rig=self.rig;w=smooth(tick/3);apply_pose(rig,self.ground)
        if w==0:return {s:p.feet[s].copy()for s in 'LR'},list('LR'),{}
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-amount*w))@pelvis.matrix;rig.pose.bones['spine'].rotation_euler.x+=.10*w;bpy.context.view_layer.update()
        targets,hands=self.limbs(p,w,arms=.012)
        # Ground squat feet remain fixed; limb acting's modest sagittal swing
        # belongs only to air/turn poses, never this launch/contact guide.
        for side in 'LR':targets[side]=p.feet[side].copy();p.limb(side,targets[side],foot=True)
        return targets,list('LR'),hands

    def pose(self,slot,tick,root_values=None):
        row=AIR_MOTIONS[slot];end=row['duration'];rig=self.rig;p=self.ground_pose;support=[];hands={};targets={}
        if slot=='JUMP_SQUAT':return self.squat(min(tick,4))
        if slot.startswith('LANDING_'):
            amount=.075 if slot=='LANDING_LIGHT'else .13;return self.squat(4*(1-smooth(tick/end)),amount)
        if slot=='RUN_TURN':
            apply_pose(rig,self.run);w=math.sin(math.pi*tick/end)**2
            if tick not in(0,end):
                pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-.075*w))@pelvis.matrix;rig.pose.bones['spine'].rotation_euler.x-=.16*w;rig.pose.bones['spine'].rotation_euler.z+=.10*math.sin(math.tau*tick/end);bpy.context.view_layer.update();targets,hands=self.limbs(p,w,lift=.035,turn=.12,arms=.035)
            else:targets={s:p.feet[s].copy()for s in 'LR'}
            # Deliberate tiny step/toe relief. TransN world carry is never
            # duplicated in a pelvis/foot world-position animation.
            support=list('LR')if tick in(0,end)else[]
            # F170 flips logical LR at19 while actual TopN yaw remains old.
            # The next Run setter resets TopN yaw only at28. Turn the body
            # through pi by19 and finish as RUN0 under the opposite TopN;
            # a neutral body endpoint would visibly snap at that native load.
            angle=math.pi*smooth((tick-3)/16);rotation=(self.inverse.to_4x4()@Matrix.Rotation(angle,4,'Y')@self.inverse.inverted().to_4x4());pelvis=rig.pose.bones['pelvis'];pelvis.matrix=rotation@pelvis.matrix;targets={s:rotation@v for s,v in targets.items()};hands={s:rotation@v for s,v in hands.items()};bpy.context.view_layer.update()
        else:
            if slot in('JUMP_F','JUMP_B'):
                apply_pose(rig,blend(self.takeoff,self.air,smooth(tick/6)))
                if tick in(0,):targets={s:p.feet[s].copy()for s in 'LR'}
                else:targets={s:rig.pose.bones['foot.'+s].head.copy()for s in 'LR'}
                # The launch silhouette starts exactly at actual squat tick4,
                # then body-only articulation opens into the approved air pose.
                if tick>=6:
                    w=math.sin(math.pi*(tick-6)/(end-6))**2;p=self.air_pose
                    if w>1e-12:
                        rig.pose.bones['spine'].rotation_euler.x+=(.075 if slot=='JUMP_F'else-.06)*w;bpy.context.view_layer.update();targets,hands=self.limbs(p,w,lift=.07,arms=.025)
            else:
                apply_pose(rig,self.air);p=self.air_pose;w=math.sin(math.pi*tick/end)**2
                if slot in('FALL','FALL_AERIAL'):w*=.12
                if w>1e-12:
                    rig.pose.bones['spine'].rotation_euler.x+=(.03 if slot in('FALL','FALL_AERIAL')else-.055)*w;bpy.context.view_layer.update();targets,hands=self.limbs(p,w,lift=.012 if slot in('FALL','FALL_AERIAL')else .12,arms=.012 if slot in('FALL','FALL_AERIAL')else .045)
                else:targets={s:p.feet[s].copy()for s in 'LR'}
            if slot=='AIR_JUMP_B':
                if root_values is None:raise ValueError('Moving original XRotN pivot must be explicit')
                pivot=Vector(root_values[3:6]);shift=self.inverse@(-pivot);pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation(shift)@pelvis.matrix
                targets={s:v+shift for s,v in targets.items()};hands={s:v+shift for s,v in hands.items()};bpy.context.view_layer.update()
        return targets,support,hands
