"""Joint unsupported-lift/boot-pitch fit using actual calf/boot geometry."""
import math
import struct
import bpy
import numpy as np
from mathutils import Matrix,Vector
from scripts.blitz_humanoid.profile import target
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.native_recovery import triangles,worlds,transform
from scripts.drmundo.motion_stride import smooth,reach_limited_lift
from scripts.drmundo.author_recovery import two_link


def limiter(rig,profile,package,*,reserve_native,size):
    if reserve_native<3:raise ValueError('Reserve the measured codec/quarter-source margin')
    model=(package/'character.bin').read_bytes();main=(package/'main.bin').read_bytes();clouds={};baseline={};boxes={};own={}
    base=worlds(profile,(package/'animations/IDLE.bin').read_bytes(),0)
    for side,shin,index,engine in(('L',17,19,21),('R',22,24,26)):
        for part in(shin,index):
            field=profile['descriptor']['high_offset']+part*profile['descriptor']['stride_bytes']+4
            faces=triangles(model,target(model,field),profile['donor']['character']['table_head'])
            if not faces:raise ValueError('Actual classic calf/boot geometry is required')
            clouds[part]=np.asarray(sorted({p for face in faces for p,color in face}),float)
        baseline[side]=min(transform(base[index],point)[1]*size for point in clouds[index])
        for i in range(11):
            joint,placement,grab,*values=struct.unpack_from('>3i6f',main,profile['engine']['attribute_offset']+0x104+i*36)
            if joint==engine:boxes[side]=(np.asarray(values[:3]),np.asarray(values[3:])/2)
        if side not in boxes:raise ValueError('Exact existing calf/boot native box is required')
        center,half=boxes[side];own[side]=float((np.abs(clouds[shin]-center)-half).max())
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted();bind=runtime_world_matrices(profile)
    def world(index,matrix=None):
        bone=rig.pose.bones[profile['joints'][index]['name']]
        return conversion@(bone.matrix if matrix is None else matrix)@bone.bone.matrix_local.inverted()@inverse@bind[index]
    def fit(side,desired,desired_target,*,planted):
        shin,index,engine,pole_sign=(17,19,21,1)if side=='L'else(22,24,26,-1)
        upper,lower,foot=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'))
        rest=foot.bone.matrix_local.to_quaternion().to_matrix().to_4x4();center,half=boxes[side]
        reference=Vector(desired_target);rest_height=foot.bone.head_local.z;wanted=max(0.,reference.z-rest_height)
        a=(lower.bone.head_local-upper.bone.head_local).length;b=(foot.bone.head_local-lower.bone.head_local).length
        theta=math.radians(65.);minimum=b*math.cos(theta)+math.sqrt(a*a-b*b*math.sin(theta)**2)
        zero=reference.copy();zero.z=rest_height
        fallback=reach_limited_lift(hip=upper.head,foot=zero,requested_lift=wanted,minimum_distance=minimum)
        def at_lift(lift):
            point=reference.copy();point.z=rest_height+lift
            two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,point,(pole_sign*.2,-1,.1))
            head=foot.head.copy();shin_inverse=world(shin).inverted()
            def evaluate(angle):
                rotation=Matrix.Rotation(angle,4,'X')@rest
                matrix=Matrix.LocRotScale(head,rotation.to_quaternion(),(1,1,1));native=world(index,matrix)
                relative=np.asarray(shin_inverse@native);global_matrix=np.asarray(native)
                local_points=clouds[index]@relative[:3,:3].T+relative[:3,3]
                outside=max(own[side],float((np.abs(local_points-center)-half).max()))
                sole=float((clouds[index]@global_matrix[:3,:3].T+global_matrix[:3,3])[:,1].min()*size)
                return dict(angle=angle,outside=outside,sole=sole)
            flat=evaluate(0.);clearance=max(0.,flat['sole']-baseline[side]);gate=0. if planted else smooth((clearance-reserve_native)/(reserve_native*1.5))
            angle=desired*gate;minimum_sole=min(flat['sole'],baseline[side]+reserve_native)
            diagnostic=dict(lift=lift,unpitched_outside_native=flat['outside'],unpitched_sole_default_native=flat['sole'],
                gated_desired=evaluate(angle),gate=gate,minimum_sole_default_native=minimum_sole)
            candidates=[evaluate(angle*(1-i/16))for i in range(17)]if angle else[flat]
            admitted=[r for r in candidates if r['outside']<=-1.5 and r['sole']>=minimum_sole-1e-5]
            if not admitted:return None,diagnostic
            chosen=min(admitted,key=lambda r:abs(r['angle']-angle))
            position=candidates.index(chosen)
            if position:
                low,high=abs(chosen['angle']),abs(candidates[position-1]['angle']);pitch_sign=math.copysign(1.,angle)
                for unused in range(12):
                    middle=(low+high)/2;candidate=evaluate(pitch_sign*middle)
                    if candidate['outside']<=-1.5 and candidate['sole']>=minimum_sole-1e-5:low=middle;chosen=candidate
                    else:high=middle
            return dict(target=point,lift=lift,angle=chosen['angle'],outside=chosen['outside'],sole=chosen['sole'],
                gate=gate,minimum_sole=minimum_sole,unpitched_sole=flat['sole'],clearance=clearance),diagnostic
        selected,initial=at_lift(wanted)
        if selected is None:
            if planted:raise ValueError('Planted whole-boot pose leaves its unchanged calf box: '+str((side,initial)))
            selected,lower_diagnostic=at_lift(fallback)
            if selected is None:raise ValueError('Known65degree source shell has no bounded calf/heel solution: '+str((side,initial,lower_diagnostic)))
            low,high=fallback,wanted
            for unused in range(12):
                middle=(low+high)/2;candidate,diagnostic=at_lift(middle)
                if candidate is None:high=middle
                else:low=middle;selected=candidate
        selected,final_diagnostic=at_lift(selected['lift'])
        if selected is None:raise ValueError('Deterministic joint boot fit did not repeat')
        point=selected['target'];angle=selected['angle']
        two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,point,(pole_sign*.2,-1,.1))
        head=foot.head.copy()
        if angle:
            rotation=Matrix.Rotation(angle,4,'X')@rest
            foot.matrix=Matrix.LocRotScale(head,rotation.to_quaternion(),(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1);bpy.context.view_layer.update()
        return point,dict(desired_radians=desired,applied_radians=angle,clearance_gate=selected['gate'],planted=planted,
            actual_boot_points=len(clouds[index]),engine_joint=engine,desired_lift_m=wanted,actual_lift_m=selected['lift'],fallback65_lift_m=fallback,
            original85_unpitched=initial,final=final_diagnostic,actual_box_outside_native=selected['outside'],actual_sole_default_native=selected['sole'],
            minimum_allowed_sole_default_native=selected['minimum_sole'],construction_reserve_native=reserve_native,box_interior_reserve_native=1.5)
    return fit
