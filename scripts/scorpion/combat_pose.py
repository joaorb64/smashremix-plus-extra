"""New combat-only constant-link posing, retaining inherited air pose twist."""
import math
import bpy
from mathutils import Matrix,Vector,Euler
from scripts.scorpion.pose import Posing,copy_pose,apply_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.scorpion.combat_data import COMBAT,AERIALS
from scripts.scorpion.author_attacks import scalar


def chain(rig,upper_name,lower_name,end_name,target,pole):
    upper,lower,end=[rig.pose.bones[n]for n in (upper_name,lower_name,end_name)];bpy.context.view_layer.update()
    refs=[lower.bone.head_local-upper.bone.head_local,end.bone.head_local-lower.bone.head_local];a,b=[v.length for v in refs]
    origin=upper.head.copy();delta=Vector(target)-origin;direction=delta.normalized();distance=min(a+b-1e-7,max(abs(a-b)+1e-7,delta.length))
    along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0,a*a-along*along));bend=Vector(pole)-direction*Vector(pole).dot(direction)
    if bend.length<1e-6:bend=direction.cross(Vector((1,0,0)))
    elbow=origin+direction*along+bend.normalized()*height;actual_target=origin+direction*distance
    for bone,tip,ref in zip((upper,lower),(elbow,actual_target),refs):
        bpy.context.view_layer.update();current=bone.matrix.to_quaternion();local=bone.bone.matrix_local.to_quaternion().inverted()@ref.normalized()
        rotation=(current@local).rotation_difference((tip-bone.head).normalized())@current
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update()
    if (end.head-actual_target).length>5e-5:raise ValueError('Combat actual fixed-link endpoint differs')


def air_pose(rig,profile,reference):
    """One ordinary Fall angular reference; keep immutable/fixed-link ABI."""
    sample=reference['samples'][-1];source=[];local=[]
    for j,values in zip(profile['joints'],sample['local_trs']):
        m=Matrix.Translation(values[3:6])@Euler(values[:3],'XYZ').to_matrix().to_4x4();source.append(m if j['parent']is None else source[j['parent']]@m)
        bind=j['bind_local'];v=(*bind['rotation_radians'],*bind['translation'],*bind['scale'])
        rot=v[:3] if j['index']in profile['authoring']['immutable_joints'] else values[:3]
        local.append(Matrix.Translation(v[3:6])@Euler(rot,'XYZ').to_matrix().to_4x4())
    # Carry the inherited body origin through the one permitted translation
    # joint, preserving fixed root/item helpers and all actual limb lengths.
    local[1]=local[0].inverted()@source[1]
    A=Matrix(profile['authoring_to_runtime']).to_4x4();Ai=A.inverted();bind=runtime_world_matrices(profile)
    rest=[rig.data.bones[j['name']].matrix_local.copy()for j in profile['joints']];world=[];desired=[]
    for j,m in zip(profile['joints'],local):
        i=j['index'];p=j['parent'];world.append(m if p is None else world[p]@m);desired.append(Ai@world[i]@bind[i].inverted()@A@rest[i])
    rig.animation_data.action=None
    for j in profile['joints']:
        i=j['index'];p=j['parent'];rig.pose.bones[j['name']].matrix_basis=rest[i].inverted()@desired[i] if p is None else (rest[p].inverted()@rest[i]).inverted()@desired[p].inverted()@desired[i]
    bpy.context.view_layer.update()
    return copy_pose(rig)


class CombatPosing(Posing):
    def __init__(self,rig,base,profile=None):
        super().__init__(rig,base);self.hands={s:rig.pose.bones['hand.'+s].head.copy()for s in 'LR'};self.hips={s:rig.pose.bones['thigh.'+s].head.copy()for s in 'LR'}
        self.pelvis=rig.pose.bones['pelvis'].head.copy();self.shoulder_z=max(rig.pose.bones['upper_arm.'+s].head.z for s in 'LR')
        self.poles={s:rig.pose.bones['shin.'+s].head-rig.pose.bones['thigh.'+s].head for s in 'LR'}
        self.profile=profile
        if profile is not None:
            self.A=Matrix(profile['authoring_to_runtime']).to_4x4();self.Ai=self.A.inverted();self.bind=runtime_world_matrices(profile)
            self.rest=[rig.data.bones[j['name']].matrix_local.copy()for j in profile['joints']];world=[];self.native_baseline=[]
            for j in profile['joints']:
                i=j['index'];p=j['parent'];world.append(self.A@rig.pose.bones[j['name']].matrix@self.rest[i].inverted()@self.Ai@self.bind[i])
                self.native_baseline.append(world[i]if p is None else world[p].inverted()@world[i])

    def native_joint(self,index,angles):
        joint=self.profile['joints'][index];parent=joint['parent'];translation=joint['bind_local']['translation']
        parent_world=self.A@self.rig.pose.bones[self.profile['joints'][parent]['name']].matrix@self.rest[parent].inverted()@self.Ai@self.bind[parent]
        native=parent_world@Matrix.Translation(translation)@Euler(angles,'XYZ').to_matrix().to_4x4()
        bone=self.rig.pose.bones[joint['name']];bone.matrix=self.Ai@native@self.bind[index].inverted()@self.A@self.rest[index]
        bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()

    def upward_air_fist(self,w,hit):
        # Original FK hook lane solved from the actual native bind/air pose.
        # Runtime upper-arm Y stays between.16 and.43rad (well below pi/2),
        # preventing the gimbal-chart ambiguity proven by the first two studies.
        base=Vector(self.native_baseline[10].to_euler('XYZ'));gather=base+Vector((-.12,-.03,.18))
        contact=Vector((-.615280453,.162572693,3.562117156))
        self.native_joint(10,base.lerp(gather,w).lerp(contact,hit))
        base=Vector(self.native_baseline[11].to_euler('XYZ'));gather=base+Vector((0,0,-.2))
        self.native_joint(11,base.lerp(gather,w).lerp(Vector((0,0,-1.806220273)),hit))
        self.native_joint(12,self.native_baseline[12].to_euler('XYZ'))

    def limb(self,side,target,foot=False,yaw=0.):
        if foot:
            chain(self.rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,self.poles[side]);end=self.rig.pose.bones['foot.'+side];q=Matrix.Rotation(yaw,4,'Z').to_quaternion()@self.foot_rot[side]
        else:
            chain(self.rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(1 if side=='L'else -1,.05,-.4));end=self.rig.pose.bones['hand.'+side];q=self.hand_rot[side]
        end.matrix=Matrix.LocRotScale(end.head,q,(1,1,1));end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()


def pose(posing,slot,tick):
    row=COMBAT[slot];duration=row['duration'];rig=posing.rig;landing=slot.startswith('LANDING_');air=slot in AERIALS
    if landing:
        weight=scalar(tick,[(0,1),(max(1,duration//3),.55),(duration,0)])
        if weight<1e-10:apply_pose(rig,posing.idle);return
        crouch=.11*weight;yaw=0.;hit=0.;w=weight;phase=0
    else:
        on,off=row['windows'][0];last=row['windows'][-1][1]-1;wind=row.get('charge',max(1,on-3))
        w=scalar(tick,[(0,0),(wind,1),(last,1),(duration,0)])
        if w<1e-10:apply_pose(rig,posing.idle);return
        if slot=='DSMASH':
            phase=int(tick>=20);on,off=row['windows'][phase];wind=8 if phase==0 else 20
            hit=scalar(tick,[(0,0),(wind,0),(on,1),(off-1,1),(20 if phase==0 else duration,0)])
        else:phase=0;hit=scalar(tick,[(0,0),(wind,0),(on,1),(off-1,1),(duration,0)])
        if slot=='UAIR':
            # Retrace the outgoing gather/strike path instead of closing a
            # different loop around the arm's Euler gimbal chart. This keeps
            # the native quantized start/end representation identical.
            retract=(off-1+duration)//2
            w=scalar(tick,[(0,0),(wind,1),(retract,1),(duration,0)])
            hit=scalar(tick,[(0,0),(wind,0),(on,1),(off-1,1),(retract,0),(duration,0)])
        crouch=(.24 if slot=='DSMASH'else .18*(1-.65*hit)if slot=='USMASH'else .07 if slot=='FSMASH'else 0.)*w
        yaw=scalar(tick,[(0,0),(wind,-.30),(on,.1),(off-1,.60),(duration,0)]) if slot=='FSMASH'else (.50*hit*(1 if phase==0 else -1)if slot=='DSMASH'else .12*w)
    apply_pose(rig,posing.idle);pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix
    center=pelvis.head.copy();pelvis.matrix=Matrix.Translation(center)@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation(-center)@pelvis.matrix
    rig.pose.bones['spine'].rotation_euler.x+=(-.07 if slot in ('USMASH','UAIR')else .045)*hit;bpy.context.view_layer.update()
    for side in 'LR':
        if slot=='UAIR'and side=='R':
            posing.upward_air_fist(w,hit)
            continue
        sign=1 if side=='L'else -1;guard=Vector((posing.pelvis.x+sign*.25,posing.pelvis.y-.12,posing.shoulder_z-.23-crouch))
        target=posing.hands[side].lerp(guard,w)
        if side=='R'and slot in ('USMASH','UAIR'):
            gather=Vector((posing.pelvis.x-.20,posing.pelvis.y-.10,posing.shoulder_z-.45-crouch));strike=Vector((posing.pelvis.x-.16,posing.pelvis.y-.30,posing.shoulder_z+.39))
            target=posing.hands[side].lerp(gather,w).lerp(strike,hit)
        posing.limb(side,target)
    for side in 'LR':
        target=posing.feet[side].copy();turn=.18*yaw if not air else 0.
        if slot=='FSMASH'and side=='R':
            chamber=Vector((posing.pelvis.x-.42,posing.pelvis.y-.12,posing.feet[side].z+.55));contact=Vector((posing.pelvis.x-.08+.20*hit,posing.pelvis.y-.80,posing.hips[side].z+.24))
            target=target.lerp(chamber,w).lerp(contact,hit);turn=yaw+.25*hit
        elif slot=='DSMASH'and side==('R'if phase==0 else 'L'):
            direction=-1 if side=='R'else 1;chamber=Vector((posing.pelvis.x+(-.3 if side=='R'else .3),posing.pelvis.y+direction*.15,posing.feet[side].z+.08))
            contact=Vector((posing.pelvis.x+(-.1 if side=='R'else .1),posing.pelvis.y+direction*.62,posing.feet[side].z+.015))
            target=target.lerp(chamber,hit).lerp(contact,hit);turn=yaw
        elif air:
            tucked=Vector((posing.pelvis.x+(.17 if side=='L'else -.17),posing.pelvis.y+.06,posing.hips[side].z-.35));target=target.lerp(tucked,w)
            if slot=='NAIR':contact=Vector((posing.pelvis.x+(.1 if side=='L'else -.1),posing.pelvis.y+(.46 if side=='L'else -.46),posing.hips[side].z-.05));target=target.lerp(contact,hit)
            elif slot=='FAIR'and side=='R':target=target.lerp(Vector((posing.pelvis.x-.08,posing.pelvis.y-.75,posing.hips[side].z+.05)),hit)
            elif slot=='BAIR'and side=='L':target=target.lerp(Vector((posing.pelvis.x+.08,posing.pelvis.y+.72,posing.hips[side].z-.02)),hit)
            elif slot=='DAIR'and side=='R':target=target.lerp(Vector((posing.pelvis.x-.10,posing.pelvis.y-.12,posing.hips[side].z-.86)),hit)
        posing.limb(side,target,foot=True,yaw=turn)
