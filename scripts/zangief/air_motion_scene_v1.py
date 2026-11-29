"""Original measured-leg wrestler airborne poses, separate from physics carry."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.zangief import air_motion_data_v1 as D
from scripts.zangief import inspect_tilt_source as I
from scripts.zangief.crouch_pose import apply,solve_leg
from scripts.zangief.ground_motion_scene_v1 import actions,protected23,guide,key
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def smooth(x):return x*x*(3-2*x)
def construct(rig,idle,guides,*,dip=0.,lift=0.,lean=0.,arms=0.,counter=0.):
    apply(rig,idle);length=min(g['leg_length_m']for g in guides.values())
    pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy();matrix.translation.z-=dip*length;pelvis.matrix=matrix
    bpy.context.view_layer.update();details=[]
    for side,sign in(('L',1),('R',-1)):
        g=dict(guides[side]);g['foot_target']=g['foot_target']+Vector((0,sign*counter*length,lift*length))
        detail=solve_leg(rig,side,g,0.);details.append(dict(**detail,target_source_m=list(g['foot_target'])))
    rig.pose.bones['spine'].rotation_euler.x+=lean
    rig.pose.bones['head'].rotation_euler.x-=.3*lean
    for side,sign in(('L',1),('R',-1)):
        rig.pose.bones['upper_arm.'+side].rotation_euler.x+=sign*arms
        rig.pose.bones['forearm.'+side].rotation_euler.x+=sign*.25*arms
    bpy.context.view_layer.update()
    for b in rig.pose.bones:
        if b.name not in D.CHANGED:
            D.need(max(abs(b.matrix_basis[r][c]-idle[b.name][r][c])for r in range(4)for c in range(4))<=2e-5,
                'Air acting changed undeclared root/compatibility/hand basis: '+b.name)
    return dict(legs=details,pelvis_dip_fraction=dip,foot_lift_fraction=lift,torso_lean_radians=lean,
        arm_counter_radians=arms,foot_foreaft_counter_fraction=counter,measured_leg_length_m=length,
        source_body_pelvis1_game5_not_native_TransN1=True)


def reference(rig,idle,guides,name):
    if name=='IDLE':apply(rig,idle)
    elif name=='LAUNCH':construct(rig,idle,guides,dip=.07,lean=.045,arms=.10)
    elif name=='FALL':construct(rig,idle,guides,dip=.025,lean=.015,arms=.10)
    else:raise ValueError('Unknown source join reference')
    return{b.name:b.matrix_basis.copy()for b in rig.pose.bones}


def pose(rig,idle,guides,slot,animation_tick):
    row=D.MOTIONS[slot];p=animation_tick/row['native_duration'];env=math.sin(math.pi*p)**2
    if animation_tick in(0,row['native_duration']):
        name=row['start']if animation_tick==0 else row['end'];reference(rig,idle,guides,name)
        return dict(exact_reference=name,legs=[])
    if slot=='AIR_SQUAT':
        w=smooth(p);return construct(rig,idle,guides,dip=.07*w,lean=.045*w,arms=.10*w)
    if slot.startswith('AIR_LAND_'):
        release=smooth(p);depth=.075 if slot.endswith('HEAVY')else.04
        return construct(rig,idle,guides,dip=.025*(1-release)+depth*env,
            lean=.015*(1-release)+(.055 if slot.endswith('HEAVY')else.025)*env,arms=.10*(1-release)+.035*env)
    if slot in('AIR_FALL','AIR_FALL_AERIAL'):
        return construct(rig,idle,guides,dip=.025+.003*env,lean=.015+.006*env,arms=.10+.012*env)
    aerial='AERIAL'in slot;back=slot.endswith('_B');release=smooth(p)
    dip=(.025 if aerial else.07*(1-release)+.025*release)
    return construct(rig,idle,guides,dip=dip,lift=(.15 if aerial else.105)*env,
        lean=(.015 if aerial else.045*(1-release)+.015*release)+(-.075 if back else.075)*env,
        arms=.10+(.13 if aerial else.10)*env,counter=(-.015 if back else.015)*env)
