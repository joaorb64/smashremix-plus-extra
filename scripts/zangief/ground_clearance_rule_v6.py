"""V6 exact channel restores; unchanged finite rule, solver and bounds."""
import hashlib,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief import probe_ground_boot_raise_plane_v4 as PRIOR
from scripts.zangief import ground_clearance_restore_v6 as RESTORE

ACTUAL=PRIOR.PREP/'study-v4/boot-plane-study.json'
ACTUAL_SHA='fe1518c880cae55b2ba30da68846d43d0cc8cbec26152d3d5d7ca2c6da8ac09e'
ROOT_REVIEW=PRIOR.PREP/'study-v4/root-upward100-study-review-v4.json'
ROOT_REVIEW_SHA='77e69501574091b5395883790dee9b2b9d0305d1986eaaab0655cb777551bb05'
FRACTIONS=(0.,.0025,.005,.01,.0125,.015,.0175,.02)
PLANES=(0.,.10,.20,.30)
CHANGED_SLOTS=('GROUND_WALK_MIDDLE','GROUND_WALK_FAST','GROUND_DASH','GROUND_RUN','GROUND_BRAKE')
MUTABLE={'pelvis','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'}
SOURCE_FLOOR_BOUND_WORLD=-2.
PACKING_RESERVE_WORLD=.5
RIGID_BOUND_WORLD=.003


def matrix_error(a,b):return max(abs(a[i][j]-b[i][j])for i in range(4)for j in range(4))


def causal_guard():
    D.need(isinstance(ACTUAL_SHA,str)and len(ACTUAL_SHA)==64 and D.sha(ACTUAL)==ACTUAL_SHA and
           D.sha(ROOT_REVIEW)==ROOT_REVIEW_SHA,'Actual100 capped-upward trial/root literal pins required')
    r=D.read(ACTUAL);review=D.read(ROOT_REVIEW)
    D.need(r['diagnostic_completed']and r['poses']==5 and r['trials_per_pose']==20 and
           not r['source_repair_chosen']and review['schema']=='zangief-root-capped-upward100-study-review-v4'and
           review['actual_study_sha256']==ACTUAL_SHA and review['all100_trials_original_solver_checked']and
           review['whole_facecorner_points']==12279 and review['limited_five_pose_domain_only']and
           review['no_per_frame_rule_or_source35_authored']and review['full1347_packed_visual_native_positive']is None,
           'Actual finite100 trial is not source35 authoring')
    return r,review


def construct(rig,profile,author,proof,pose,skin,rigid,q64,size,progress):
    """Prototype integer poses; old Slow/Turn and every old Action stay exact."""
    RESTORE.require_runtime_proof();RESTORE.EVENTS.clear()
    causal_guard();old_actions=S.actions();old_assets=S.I.digest(S.I.assets(rig))
    idle=S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);guides=S.guide(rig,idle)
    idle_pelvis_z=float(rig.pose.bones['pelvis'].matrix.translation.z)
    length=min(g['leg_length_m']for g in guides.values())
    construction={(r['slot'],r['tick']):r for r in author['source_integer_construction']}
    D.need(len(construction)==D.EXPECTED_INTEGERS==342,'All original342 integer recipe rows required, never five-pose lookup')
    conversion=np.asarray(profile['authoring_to_runtime'],float)
    D.need(size>0 and math.isfinite(size)and conversion[1,2]>0 and np.array_equal(conversion[1,:2],np.zeros(2)),
           'Actual source-Z to native-Y height map and Size are required for typed floor units')
    height_scale=float(conversion[1,2]);goal_world=SOURCE_FLOOR_BOUND_WORLD+PACKING_RESERVE_WORLD
    goal_native=goal_world/size;rigid_native=RIGID_BOUND_WORLD/size
    units=dict(Size_applied_once=size,height_native_units_per_source_m=height_scale,
        original_floor_bound_world=SOURCE_FLOOR_BOUND_WORLD,trial_packing_reserve_world=PACKING_RESERVE_WORLD,
        trial_goal_world=goal_world,trial_goal_native_before_Size=goal_native,
        trial_packing_reserve_native_before_Size=PACKING_RESERVE_WORLD/size,
        trial_packing_reserve_source_m=PACKING_RESERVE_WORLD/(size*height_scale),
        trial_goal_source_m=goal_world/(size*height_scale),original_rigid_bound_world=RIGID_BOUND_WORLD)
    conv=np.eye(4);conv[:3,:3]=conversion;ci=np.linalg.inv(conv)
    # Use the same runtime bind implementation as the unchanged strict audit.
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
    rest=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
    def current_world():
        return[conv@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest[j['index']]@ci@bind[j['index']]
               for j in profile['joints']]
    motions={k:dict(v)for k,v in D.MOTIONS.items()};packets={};reports={};rows=[];maximum_key=0.
    for slot,old_row in D.MOTIONS.items():
        original=(PRIOR.W.STUDY/'animations'/(slot+'.bin')).read_bytes()
        repeated,report=S.export_action(profile,rig,bpy.data.actions[old_row['action']],loop=old_row['loop'])
        D.need(repeated==original,'Every original seven packet must still source-reproduce')
        if slot not in CHANGED_SLOTS:
            packets[slot]=original;reports[slot]=report;continue
        action_name=old_row['action']+'_CLEARANCE_TRIAL_V5'
        D.need(action_name not in bpy.data.actions,'Never replace a prior source Action')
        poses=[]
        for tick in range(old_row['duration']+1):
            pose(old_row['action'],tick);baseline={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
            baseline_exact=RESTORE.capture(rig)
            baseline_skin=skin();baseline_floor=float(baseline_skin[:,1].min())
            feet={side:rig.pose.bones['foot.'+side].matrix.copy()for side in 'LR'}
            detail=construction[slot,tick]
            row=dict(slot=slot,tick=tick,original_floor_world=baseline_floor*size,
                trial_goal_world=goal_world,trials=[],selected=None)
            rows.append(row);progress(units,rows)
            if baseline_floor>=goal_native:
                row.update(selected=dict(requested_fraction=0.,actual_upward_source_m=0.,plane_radians=0.,cost=0.,
                    source_floor_world=baseline_floor*size,route='already_clear_exact_original_pose'),
                    source_integer_wholefoot_matrix_errors={'L':0.,'R':0.},other_local_basis_change=0.)
                poses.append(baseline);progress(units,rows);continue
            original_pelvis=rig.pose.bones['pelvis'].matrix.copy();targets={}
            reach_allowance=float('inf');reach_rows={}
            for side in 'LR':
                g=dict(guides[side]);g['foot_target']=rig.pose.bones['foot.'+side].head.copy()
                g['foot_q']=feet[side].to_quaternion();targets[side]=g
                head=rig.pose.bones['thigh.'+side].head.copy();target=g['foot_target'];reach=g['upper_length_m']+g['lower_length_m']
                horizontal=(head.x-target.x)**2+(head.y-target.y)**2
                D.need(horizontal<reach*reach,'No exact two-leg horizontal reach geometry')
                allowance=math.sqrt(reach*reach-horizontal)-(head.z-target.z);reach_allowance=min(reach_allowance,allowance)
                reach_rows[side]=dict(actual_head_source_m=list(head),actual_foot_target_source_m=list(target),exact_upward_allowance_m=allowance)
            remaining_dip=max(0.,-detail['original_pelvis_pose_offset_m'][2])
            idle_gap=max(0.,idle_pelvis_z-float(original_pelvis.translation.z))
            reserve=max(detail['reserve_source_m'],D.RESERVE_FRACTION*length*D.envelope(slot,tick))
            reach_cap=max(0.,reach_allowance-reserve);cap=min(remaining_dip,idle_gap,reach_cap)
            row['caps']=dict(remaining_authored_dip_source_m=remaining_dip,actual_Idle_height_gap_source_m=idle_gap,
                exact_both_reach_allowance_source_m=reach_allowance,original_reserve_source_m=reserve,
                reach_minus_reserve_source_m=reach_cap,actual_upward_cap_source_m=cap,both_leg_geometry=reach_rows)
            candidates=[]
            for fraction in FRACTIONS:
                up=min(fraction*length,cap)
                for angle in PLANES:
                    cost=(up/(.02*length))**2+(angle/.30)**2
                    candidates.append((cost,up,angle,fraction))
            chosen=None
            for cost,up,angle,fraction in sorted(candidates):
                RESTORE.restore(rig,baseline_exact,str((slot,tick,fraction,angle,'candidate')));trial=dict(requested_fraction=fraction,actual_upward_source_m=up,
                    plane_radians=angle,cost=cost,clipped=up<fraction*length,passed_original_solver=False)
                pelvis=rig.pose.bones['pelvis'];rotation=pelvis.rotation_euler.copy();scale=pelvis.scale.copy()
                if up:
                    pelvis.matrix=Matrix.Translation((0,0,up))@pelvis.matrix
                    pelvis.rotation_euler=rotation;pelvis.scale=scale;bpy.context.view_layer.update()
                D.need(tuple(pelvis.rotation_euler)==tuple(rotation)and tuple(pelvis.scale)==tuple(scale)and
                       matrix_error(pelvis.matrix,Matrix.Translation((0,0,up))@original_pelvis)<=2e-5 and
                       pelvis.matrix.translation.z<=idle_pelvis_z+2e-5,'Visual pelvis-only capped translation guard failed')
                try:
                    legs=[]
                    for side in 'LR':
                        g=dict(targets[side]);axis=(g['foot_target']-rig.pose.bones['thigh.'+side].head).normalized()
                        transported=g['axis'].rotation_difference(axis)@g['pole'];transported-=axis*transported.dot(axis)
                        D.need(transported.length>=1e-6,'No original finite transported knee plane');transported.normalize()
                        g['goal_pole']=Quaternion(axis,angle if side=='R'else 0.)@transported
                        legs.append(S.solve_leg(rig,side,g,1.))
                    trial['original_solver_results']=legs
                except ValueError as error:
                    if str(error)not in PRIOR.SOLVER_REJECTIONS:raise
                    trial['original_solver_rejection']=str(error);row['trials'].append(trial);continue
                other=max(matrix_error(b.matrix_basis,baseline[b.name])for b in rig.pose.bones if b.name not in MUTABLE)
                foot_errors={side:matrix_error(rig.pose.bones['foot.'+side].matrix,feet[side])for side in 'LR'}
                D.need(other==0. and max(foot_errors.values())<=2e-5,'Original other-local/both-wholefoot source guard failed')
                predicted=rigid(current_world(),q64);predicted_floor=float(predicted[:,1].min())
                trial.update(passed_original_solver=True,rigid_predicted_floor_world=predicted_floor*size,
                    both_original_foot_matrix_errors=foot_errors,other_local_basis_change=other)
                if predicted_floor>=goal_native+rigid_native:
                    actual=skin();rigid_error=float(np.linalg.norm(actual-predicted,axis=1).max())*size
                    trial.update(actual_source_floor_world=float(actual[:,1].min())*size,actual_rigid_skin_world=rigid_error)
                    D.need(rigid_error<=RIGID_BOUND_WORLD,'Original whole-cloud rigid bound failed during rule selection')
                    if float(actual[:,1].min())>=goal_native and chosen is None:
                        chosen=dict(basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones},trial=dict(trial),exact_pose=RESTORE.capture(rig))
                row['trials'].append(trial)
            if chosen is None:row['no_feasible_candidate']=True
            progress(units,rows)
            D.need(chosen is not None,'No finite capped geometry candidate clears the proposed reserve: '+str((slot,tick)))
            RESTORE.restore(rig,chosen['exact_pose'],str((slot,tick,'chosen')));row['selected']=chosen['trial']
            row['source_integer_wholefoot_matrix_errors']=chosen['trial']['both_original_foot_matrix_errors']
            poses.append(chosen['basis']);progress(units,rows)
        action=bpy.data.actions.new(action_name);action.use_fake_user=True
        action['unadopted_clearance_trial_only']=True;action['no_source_scene_saved']=True
        maximum_key=max(maximum_key,S.key(rig,action,poses,profile))
        motions[slot]['action']=action_name;binary,report=S.export_action(profile,rig,action,loop=old_row['loop'])
        packets[slot]=binary;reports[slot]=report
        for tick in range(old_row['duration']+1):
            pose(old_row['action'],tick);old_feet={side:rig.pose.bones['foot.'+side].matrix.copy()for side in 'LR'}
            pose(action_name,tick)
            D.need(max(matrix_error(rig.pose.bones['foot.'+side].matrix,old_feet[side])for side in 'LR')<=2e-5,
                   'Keyed temporary Action changed an original authored integer whole-foot matrix')
    D.need(len(rows)==243 and len(S.actions())==35 and all(S.actions().get(n)==h for n,h in old_actions.items())and
           S.I.digest(S.I.assets(rig))==old_assets,'Unadopted rule changed original30 Actions/assets or five trial count')
    return motions,packets,reports,dict(units=units,integer_rows=rows,maximum_keyed_basis_error=maximum_key,
        finite_cost='(actual_up/(.02*ownleg))^2+(plane/.30)^2; deterministic tie by actual_up,plane,requested_fraction',
        no_optimality_or_source35_authoring_claim=True,original30_actions=old_actions,temporary35_actions=S.actions(),
        original_asset_sha256=old_assets,source_scene_saved=False)
