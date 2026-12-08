"""SubZero-only source-derived four-arm native16 CUBIC RUN/DASH/BRAKE exporter.

No file writes/profile changes. The caller owns source/art/context protection.
The caller must reproduce its authenticated current source63 RUN before using
this helper for source65 transitions. No historical packet is assumed here.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix,Euler
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,pack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import finite_rotation_cubic_v1 as F
DURATIONS={'RUN':20,'DASH':29,'RUN_BRAKE':30}


def export(profile,rig,action,slot):
    if slot not in DURATIONS or len(profile['joints'])!=26:raise ValueError('Exact three Sub ground roles/26 sourceprograms required')
    duration=DURATIONS[slot];loop=slot=='RUN';scene=bpy.context.scene
    if tuple(action.frame_range)!=(0.,float(duration))or scene.render.fps/scene.render.fps_base!=60:
        raise ValueError('Actual source clocks/range must remain exact')
    expected={4:('upper_arm.L',3),5:('forearm.L',4),10:('upper_arm.R',9),11:('forearm.R',10)}
    if any((profile['joints'][j]['name'],profile['joints'][j]['parent'])!=value for j,value in expected.items()):raise ValueError('Actual native/source arm-parent contract differs')
    prior_action=rig.animation_data.action if rig.animation_data else None;prior_slot=rig.animation_data.action_slot if rig.animation_data else None
    had_data=rig.animation_data is not None;prior_frame,prior_subframe=scene.frame_current,scene.frame_subframe
    prior_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
    def select(tick):
        rig.animation_data_create();rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
    try:
        reference,linear_report=export_action(profile,rig,action,loop=loop);linear=decode_tracks(reference,26)
        to_runtime=Matrix(profile['authoring_to_runtime']).to_4x4();to_authoring=to_runtime.inverted();bind=runtime_world_matrices(profile)
        rest_i=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
        def native_local():
            wm=[];lm=[]
            for j in profile['joints']:
                i=j['index'];deform=rig.pose.bones[j['name']].matrix@rest_i[i]
                target=to_runtime@deform@to_authoring@bind[i];wm.append(target)
                lm.append(target if j['parent']is None else wm[j['parent']].inverted()@target)
            return lm
        integer=[];prev=[None]*26;endpoint=[]
        for tick in range(duration+1):
            select(tick);lm=native_local();values=[]
            for j in profile['joints']:
                i=j['index'];t,q,s=lm[i].decompose();angles=lm[i].to_euler('XYZ')if prev[i]is None else lm[i].to_euler('XYZ',prev[i])
                prev[i]=angles.copy();v=tuple((*angles,*t,*s));values.append(v);code=pack_pose(v);actual=tuple(linear[i].sample(tick))
                endpoint.append(dict(tick=tick,joint=i,expected=list(code),actual=list(actual),exact=code==actual))
            integer.append(values)
        if not all(r['exact']for r in endpoint):raise ValueError('Actual sourcewriter integer code parity failed')
        desired=np.zeros((4*duration+1,26,9));source_pose=[];recompose=[]
        for step in range(4*duration+1):
            tick=step/4;select(tick);lm=native_local();source_pose.append([np.array(rig.pose.bones[j['name']].matrix,copy=True)for j in profile['joints']])
            for j in profile['joints']:
                i=j['index'];t,q,s=lm[i].decompose()
                if step%4==0:v=integer[step//4][i]
                else:
                    left=step//4;f=tick-left;prior=Euler([a+(b-a)*f for a,b in zip(integer[left][i][:3],integer[left+1][i][:3])],'XYZ')
                    angles=lm[i].to_euler('XYZ',prior);v=tuple((*angles,*t,*s))
                desired[step,i]=v;m=Matrix.LocRotScale(v[3:6],Euler(v[:3],'XYZ').to_quaternion(),v[6:9])
                error=max(abs(m[r][c]-lm[i][r][c])for r in range(4)for c in range(4));recompose.append(dict(tick=tick,joint=i,error=error))
                if error>2e-4:raise ValueError('Actual source nativeTRS reconstruction/shear guard failed')
        if slot=='DASH':
            hold=max(float(np.abs(source_pose[step][j]-source_pose[64][j]).max())for step in range(64,69)for j in range(26))
            if hold>2e-5:raise ValueError('Actual sourceDASH16..17 is not the intended complete constant pose')
            if any(linear[j].sample(16)!=linear[j].sample(17)for j in range(26)):raise ValueError('Native integerDASH hold codes differ')
        scripts={};fits=[]
        for j in R.ARMS:
            endpoints=np.asarray([linear[j].sample(t)[:3]for t in range(duration+1)]);rates=[]
            for interval in range(duration):
                targets=desired[4*interval:4*interval+5,j,:3]
                if slot=='DASH'and interval==16:
                    packed=np.zeros((2,3),int);kind='exact_constant_native_hold'
                else:packed=R.fit_rates(targets,endpoints[interval:interval+2]);kind='one_analytic_two_rate_fit'
                rates.append(packed);fits.append(dict(joint=j,interval=interval,kind=kind,source_native_quarter_rotations=targets.tolist(),
                    fixed_packed_endpoints=endpoints[interval:interval+2].tolist(),packed_start_end_rates=packed.tolist()))
            scripts[j]=(R.encode_arm(linear[j].sample(0),endpoints,np.asarray(rates))if loop else F.encode_arm(slot,linear[j].sample(0),endpoints,np.asarray(rates)))
        packet=R.packet(reference,scripts)if loop else F.packet(slot,reference,scripts)
        parsed=R.sample(packet,reference,step=.25,cycles=2)if loop else F.sample(slot,packet,reference,step=.25,suffix=8)
        parsed_int=R.sample(packet,reference,step=1.,cycles=2)if loop else F.sample(slot,packet,reference,step=1.,suffix=8)
        if not np.array_equal(parsed[::4],parsed_int):raise ValueError('Original integer/quarter scalar reader parity failed')
        return dict(packet=packet,linear_reference=reference,linear_report=linear_report,scalar_quarters=parsed,
            writer_endpoint_rows=endpoint,source_native_samples=desired,fit_rows=fits,recomposition_rows=recompose,
            duration=duration,loop=loop,ordinary_native_DObjs=25,source_programs=26,flags=1,
            actual_native_CPU_or_scene_or_data_accepted=False)
    finally:
        if rig.animation_data is not None:
            rig.animation_data.action=None
            if prior_action is not None:rig.animation_data.action=prior_action;rig.animation_data.action_slot=prior_slot
        scene.frame_set(prior_frame,subframe=prior_subframe)
        for name,m in prior_basis.items():rig.pose.bones[name].matrix_basis=m
        if not had_data:rig.animation_data_clear()
        bpy.context.view_layer.update()
