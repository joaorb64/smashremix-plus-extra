"""Next finite capped visual-dip reduction requests; no source authoring."""
import argparse, math, os, sys, traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief import probe_ground_whole_floor_v1 as W

PREP=ROOT/'artifacts/zangief/ground-boot-raise-plane-study-v4'
PRIOR_UP=ROOT/'artifacts/zangief/ground-boot-raise-plane-study-v3/study-v3'
PRIOR_UP_SHA='3d614c1bdea4c6461480c1efb041be918974216dd0e60191e5aafaaa678dbf90'
PRIOR_UP_REVIEW_SHA='c5cd62f196fcbabf0cd23809db031fa10143bbd72f95559ac3c6074ff25f5a5b'
LOWER_STUDY=ROOT/'artifacts/zangief/ground-boot-lower-plane-study-v2/study-v2'
LOWER_SHA='0e71a01ec8820c265fec28a40d6a2b6a94ca38fdc3efc7dff992ba68f212dc26'
LOWER_ROOT=LOWER_STUDY/'root-lower-plane-negative-review-v2.json'
LOWER_ROOT_SHA='17df0df1f93b943336e7fbacb8c729aae5af02cb85cc03bad50fa49fa9642fa9'
PLANE=ROOT/'artifacts/zangief/ground-boot-plane-study-v1/study-v1'
PLANE_SHA='d0361479a95b9f0f08db1448c0ab2c79672c8ca3cd0c4041285395458469e9cc'
PLANE_ROOT_SHA='578002111a5ff08800460d6397e35e432e803e1d56b8a96c2f080dc3bb4edd90'
WITNESS=ROOT/'artifacts/zangief/ground-whole-floor-diagnosis-v1/witness-v1'
WITNESS_SHA='d4af8fecb7e970f300704cc34b2b58f0675281693593a6d6669bdef21101d551'
REVIEW_SHA='43e124977dff503807afc9a0021d6e2cc251a3af20e4a2267fc71194829e95c3'
SOLVER_SHA='aac94bee0a6b8153c311aa764421867ad8a5a56507edfb054cf660469382fe2f'
POSES=(('GROUND_BRAKE',15),('GROUND_DASH',11),('GROUND_RUN',5),
       ('GROUND_WALK_FAST',15),('GROUND_WALK_MIDDLE',24))
# A finite experiment, not an authored angle or a selected repair rule.
ANGLES=(0.,.10,.20,.30)
UPWARD_FRACTIONS=(0.,.0125,.015,.0175,.02)
TRIALS=tuple((up,angle)for up in UPWARD_FRACTIONS for angle in ANGLES)
MUTABLE={'pelvis','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'}
SOLVER_REJECTIONS={
    'Owned squat exceeds measured source reach','Owned squat has no finite explicit knee plane',
    'Owned squat exceeds bounded source knee flex',
    'Actual owned whole-foot/fixed-link source construction failed'}


def freeze_guard():
    ready=D.read(PREP/'readiness.json')
    for field in('helper_sha256','input_sha256'):
        for name,h in ready[field].items():D.need(D.sha(ROOT/name)==h,'Frozen study input changed: '+name)
    for name,archive in ready['helper_archives'].items():
        D.need(D.sha(ROOT/archive)==ready['helper_sha256'][name],'Frozen helper archive changed: '+name)
    return ready


def basis(rig):return{b.name:b.matrix_basis.copy()for b in rig.pose.bones}


def matrix_error(a,b):return max(abs(a[i][j]-b[i][j])for i in range(4)for j in range(4))


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease only')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',required=True,type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='zangief-source30-next-capped-visual-dip-reduction-knee-circle-study-v4',diagnostic_completed=False,rows=[],
        source_repair_chosen=False,source35_authored=False,source_or_packet_saved=False,
        full1347_or_visual_or_native_or_gameplay_accepted=False)
    arrays={}
    def save():(out/'boot-plane-study.json').write_bytes(D.encode(result))
    try:
        freeze_guard()
        D.need(D.sha(WITNESS/'whole-floor-witness.json')==WITNESS_SHA and
               D.sha(WITNESS/'root-whole-floor-review-v1.json')==REVIEW_SHA and
               D.sha(ROOT/'scripts/zangief/crouch_pose.py')==SOLVER_SHA,
               'Actual13 whole-boot attribution/root review and unchanged original solver required')
        witness=D.read(WITNESS/'whole-floor-witness.json');review=D.read(WITNESS/'root-whole-floor-review-v1.json')
        D.need(witness['diagnostic_completed']and witness['source_point_count']==12279 and
               witness['source_faces_paired']==4093 and review['source_pose_floor_failure_not_codec_only']and
               review['accepted_for_scoped_source_solver_pose_repair_preparation_only']and
               not review['full1347_visual_native_File_GPU_or_gameplay_accepted'],
               'Keep actual negative distinct from an unexecuted source repair')
        for name,key in(('point-identity.json','point_identity_sha256'),('boot-regions.json','boot_region_sha256'),
                         ('whole-boot-clouds.npz','cloud_npz_sha256')):
            D.need(D.sha(WITNESS/name)==witness[key],'Actual13 attribution archive changed')
        D.need(D.sha(PLANE/'boot-plane-study.json')==PLANE_SHA and
               D.sha(PLANE/'root-boot-plane-study-review-v1.json')==PLANE_ROOT_SHA,'Actual bounded55 trial and root-review pins required')
        plane=D.read(PLANE/'boot-plane-study.json');plane_root=D.read(PLANE/'root-boot-plane-study-review-v1.json')
        D.need(plane['diagnostic_completed']and not plane['source_repair_chosen']and plane['poses']==5 and
               plane['trials_per_pose']==11 and plane['maximum_trial_radians']==.3 and
               plane_root['schema']=='zangief-root-finite-knee-circle-source-study-review-v1'and
               plane_root['actual_study_sha256']==PLANE_SHA and
               plane_root['accepted_for_bounded_combined_clearance_diagnosis_only']and
               plane_root['tested_knee_plane_only_insufficient_for_all_five']and
               not plane_root['source35_full1347_visual_native_File_GPU_gameplay_accepted'],
               'Old55 trials retain direction-only, no authoring acceptance')
        D.need(isinstance(LOWER_ROOT_SHA,str)and len(LOWER_ROOT_SHA)==64 and LOWER_ROOT is not None,
               'Held until actual prior80 downward-domain root review is pinned')
        D.need(D.sha(LOWER_STUDY/'boot-plane-study.json')==LOWER_SHA and D.sha(LOWER_ROOT)==LOWER_ROOT_SHA,
               'Actual prior80 downward-domain negative/root bytes changed')
        lower=D.read(LOWER_STUDY/'boot-plane-study.json')
        lower_review=D.read(LOWER_ROOT)
        D.need(lower['diagnostic_completed']and lower['poses']==5 and lower['trials_per_pose']==16 and
               not lower['source_repair_chosen']and
               lower_review['schema']=='zangief-root-bounded-lowering-plane-negative-review-v2'and
               lower_review['actual_combined_study_sha256']==LOWER_SHA and
               lower_review['accepted_for_bounded_upward_dip_reduction_diagnosis_only']and
               lower_review['downward_extra_lowering_never_improves_each_pose_best']and lower_review['no_authoring'],
               'Prior80 downward trials remain diagnostic, never source author acceptance')
        D.need(D.sha(PRIOR_UP/'boot-plane-study.json')==PRIOR_UP_SHA and
               D.sha(PRIOR_UP/'root-upward-study-review-v3.json')==PRIOR_UP_REVIEW_SHA,
               'Actual previous80 capped-upward study/root bytes changed')
        prior_up=D.read(PRIOR_UP/'boot-plane-study.json');up_review=D.read(PRIOR_UP/'root-upward-study-review-v3.json')
        D.need(prior_up['diagnostic_completed']and prior_up['poses']==5 and prior_up['trials_per_pose']==16 and
               up_review['schema']=='zangief-root-bounded-upward-dip-study-review-v3'and
               up_review['actual_upward_study_sha256']==PRIOR_UP_SHA and
               up_review['accepted_for_next_geometrically_capped_upward_diagnosis_only']and
               up_review['Run_still_fails_source_minus2']and up_review['no_authoring_rule_selected']and
               up_review['next_upward_request_leg_fractions']==list(UPWARD_FRACTIONS)and
               up_review['unchanged_plane_domain']==list(ANGLES)and
               up_review['all_original_exact_reach_reserve_remainingdip_actualIdleheight_caps_and_source_guards_required']and
               not up_review['source35_full1347_visual_native_File_GPU_gameplay_accepted'],
               'Prior upward study authorizes finite capped requests only, never source authoring')
        author=D.require_study(W.STUDY,W.AUTHOR);before=D.inventory(D.PACKAGE);source_before=D.inventory(W.STUDY)
        profile=D.read(D.PACKAGE/'profile.json');D.require_mapping(profile)
        D.need(D.sha(W.STUDY/'zangief-ground7.blend')==W.SOURCE,'Exact actual saved source30 required')
        bpy.ops.wm.open_mainfile(filepath=str(W.STUDY/'zangief-ground7.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];actions=S.actions();asset=S.I.digest(S.I.assets(rig))
        D.need(actions==author['all30_actions']and asset==author['source_asset_sha256']and
               (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Actual30 Actions/assets/60Hz required')
        unused,unused2,proof=D.base()
        idle=S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);guides=S.guide(rig,idle)
        actual_Idle_pelvis_z=float(rig.pose.bones['pelvis'].matrix.translation.z)
        identity=D.read(WITNESS/'point-identity.json');regions=D.read(WITNESS/'boot-regions.json')
        D.need(len(identity)==12279 and len({(p['object'],p['vertex'])for p in identity})==12279,
               'Full actual source corner identities required')
        objects=[]
        for name in sorted({p['object']for p in identity}):
            ids=[i for i,p in enumerate(identity)if p['object']==name]
            objects.append((bpy.data.objects[name],ids,[identity[i]['vertex']for i in ids]))
        size=witness['Size_applied_once'];conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime']
        boot={side:np.asarray(r['full_lower_leg_and_Idle_below_knee_ids'],int)for side,r in regions.items()}
        D.need(set(boot)=={'L','R'}and all(len(v)>0 and len(set(v.tolist()))==len(v)for v in boot.values()),
               'Actual complete two boot regions required')
        owners=np.asarray([p['owner']for p in identity],int)
        def cloud():
            graph=bpy.context.evaluated_depsgraph_get();points=np.empty((len(identity),3))
            for obj,ids,vertices in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    D.need(len(mesh.vertices)==len(obj.data.vertices),'Source topology changed')
                    m=conv@np.asarray(evaluated.matrix_world)
                    points[ids]=[(m@np.asarray((*mesh.vertices[i].co,1.)))[:3]*size for i in vertices]
                finally:evaluated.to_mesh_clear()
            D.need(np.isfinite(points).all(),'Nonfinite actual source cloud')
            return points
        def describe(points):
            i=int(np.argmin(points[:,1]));return dict(minimum_source_y=float(points[i,1]),minimum_point=dict(**identity[i],world=points[i].tolist()),
                complete_boot_minima={s:float(points[ids,1].min())for s,ids in boot.items()},
                all_owner_minima={str(o):float(points[owners==o,1].min())for o in sorted(set(owners.tolist()))})
        for slot,tick in POSES:
            action=bpy.data.actions[author['new_animation_reports'][slot]['action']]
            S.I.sample(rig,action,tick);saved_basis=basis(rig);saved=cloud()
            old=next(r for r in witness['rows']if(r['slot'],r['tick'])==(slot,tick))
            D.need(abs(float(saved[:,1].min())-old['source_minimum']['source'][1])<=2e-5,
                   'Exact actual saved source floor did not reproduce')
            key=slot+'_'+str(tick);arrays[key+'_saved']=saved
            detail=S.pose(rig,idle,guides,slot,tick);original=basis(rig);direct=cloud()
            keyed_error=max(matrix_error(saved_basis[n],m)for n,m in original.items())
            D.need(keyed_error<=2e-5,'Original saved/keyed source-basis guard failed')
            arrays[key+'_direct']=direct
            baseline=dict(slot=slot,tick=tick,saved_source=describe(saved),direct_original_source=describe(direct),
                saved_vs_direct_basis_error=keyed_error,saved_vs_direct_cloud_max=float(np.linalg.norm(saved-direct,axis=1).max()),
                original_pose_construction=detail,trials=[])
            result['rows'].append(baseline);save()
            length=min(g['leg_length_m']for g in guides.values());targets={}
            for side in 'LR':
                step=D.step(slot,tick,side);target=dict(guides[side])
                target['foot_target']=target['foot_target']+Vector((0,length*step['forward'],length*step['lift']))
                target['foot_q']=Quaternion(Vector((0,0,1)),step['yaw'])@target['foot_q'];targets[side]=target
            original_feet={side:rig.pose.bones['foot.'+side].matrix.copy()for side in 'LR'}
            original_pelvis=rig.pose.bones['pelvis'].matrix.copy()
            reach_rows={};reach_allowance=float('inf')
            for side,g in targets.items():
                head=rig.pose.bones['thigh.'+side].head.copy();target=g['foot_target']
                reach=g['upper_length_m']+g['lower_length_m']
                horizontal=(head.x-target.x)**2+(head.y-target.y)**2
                D.need(horizontal<reach*reach,'No exact own vertical reachable interval')
                allowance=math.sqrt(reach*reach-horizontal)-(head.z-target.z)
                D.need(allowance>=0.,'Original pose has no exact upward reach allowance; do not clamp solver epsilon')
                reach_allowance=min(reach_allowance,allowance)
                reach_rows[side]=dict(actual_thigh_head_source_m=list(head),exact_original_foot_target_source_m=list(target),
                    upper_m=g['upper_length_m'],lower_m=g['lower_length_m'],exact_upward_allowance_m=allowance)
            remaining_dip=max(0.,-detail['original_pelvis_pose_offset_m'][2])
            Idle_height_gap=max(0.,actual_Idle_pelvis_z-float(original_pelvis.translation.z))
            original_reserve=max(detail['reserve_source_m'],D.RESERVE_FRACTION*length*D.envelope(slot,tick))
            reachable_with_reserve=max(0.,reach_allowance-original_reserve)
            bound=min(remaining_dip,Idle_height_gap,reachable_with_reserve)
            baseline['upward_caps']=dict(remaining_original_authored_downward_visual_dip_m=remaining_dip,
                actual_Idle_pelvis_height_gap_m=Idle_height_gap,exact_both_leg_reach_allowance_m=reach_allowance,
                original_proportional_reach_reserve_m=original_reserve,exact_reach_allowance_minus_reserve_m=reachable_with_reserve,
                maximum_admissible_upward_pose_m=bound,actual_Idle_pelvis_z_source_m=actual_Idle_pelvis_z,
                original_reach_lowering_m=detail['lowering_source_m'],both_leg_geometry=reach_rows)
            for upward_fraction,angle in TRIALS:
                S.pose(rig,idle,guides,slot,tick);requested_up=upward_fraction*length;up=min(requested_up,bound)
                D.need(0.<=up<=requested_up and up<=remaining_dip and up<=Idle_height_gap and
                       up<=reachable_with_reserve, 'Upward pose exceeds original dip/Idle height/exact own reach minus reserve cap')
                pelvis=rig.pose.bones['pelvis'];old_rotation=pelvis.rotation_euler.copy();old_scale=pelvis.scale.copy()
                if up:
                    pelvis.matrix=Matrix.Translation((0,0,up))@pelvis.matrix
                    pelvis.rotation_euler=old_rotation;pelvis.scale=old_scale;bpy.context.view_layer.update()
                D.need(tuple(pelvis.rotation_euler)==tuple(old_rotation)and tuple(pelvis.scale)==tuple(old_scale),
                       'Diagnostic visual-dip reduction changed original pelvis rotation/scale')
                actual_shift=pelvis.matrix.translation-original_pelvis.translation
                D.need(max(abs(actual_shift[i]-(0.,0.,up)[i])for i in range(3))<=2e-5 and
                       pelvis.matrix.translation.z<=actual_Idle_pelvis_z+2e-5,
                       'Visual-dip reduction changed horizontal placement/vertical amount or raised above actual Idle body reference')
                trial=dict(trial_radians=angle,trial_degrees=math.degrees(angle),requested_upward_leg_fraction=upward_fraction,
                    requested_upward_source_m=requested_up,actual_upward_source_m=up,
                    clipped_by_exact_geometric_caps=up<requested_up,
                    original_authored_visual_pelvis_offset_source_m=detail['original_pelvis_pose_offset_m'],
                    pelvis_actual_source_shift=list(actual_shift),pelvis_rotation_scale_exact=True,passed_original_solver=False,
                    original_foot_targets_source_m={side:list(g['foot_target'])for side,g in targets.items()},
                    original_whole_foot_quaternions={side:list(g['foot_q'])for side,g in targets.items()})
                try:
                    legs=[]
                    for side in 'LR':
                        g=dict(targets[side]);start=rig.pose.bones['thigh.'+side].head.copy();axis=(g['foot_target']-start).normalized()
                        transported=g['axis'].rotation_difference(axis)@g['pole'];transported-=axis*transported.dot(axis)
                        D.need(transported.length>=1e-6,'Original transported knee pole degenerate');transported.normalize()
                        g['goal_pole']=Quaternion(axis,angle if side=='R'else 0.)@transported
                        legs.append(S.solve_leg(rig,side,g,1.))
                    trial['unchanged_solver_results']=legs
                except ValueError as error:
                    if str(error)not in SOLVER_REJECTIONS:raise
                    trial['original_solver_rejection']=str(error);baseline['trials'].append(trial);save();continue
                actual=basis(rig);unchanged=max(matrix_error(original[n],m)for n,m in actual.items()if n not in MUTABLE)
                D.need(unchanged==0.,'Trial changed an undeclared non-pelvis/nonleg local source basis')
                foot_errors={side:matrix_error(rig.pose.bones['foot.'+side].matrix,original_feet[side])for side in 'LR'}
                D.need(max(foot_errors.values())<=2e-5,'Trial changed either original whole-foot target/orientation')
                posed=cloud();trial.update(passed_original_solver=True,source=describe(posed),
                    unchanged_other_bones_maximum_basis_error=unchanged,original_whole_foot_world_matrix_errors=foot_errors,
                    full_cloud_change_from_original=float(np.linalg.norm(posed-direct,axis=1).max()))
                if angle==0. and upward_fraction==0.:
                    D.need(max(matrix_error(original[n],m)for n,m in actual.items())<=2e-5 and
                           trial['full_cloud_change_from_original']<=.003,'Zero-plane unchanged original-solver control failed')
                arrays[key+'_trial'+str(TRIALS.index((upward_fraction,angle)))]=posed;baseline['trials'].append(trial);save()
            valid=[t for t in baseline['trials']if t['passed_original_solver']]
            zero=next(t for t in valid if t['trial_radians']==0. and t['requested_upward_leg_fraction']==0.)
            clear=[t for t in valid if t['source']['minimum_source_y']>=0.]
            baseline.update(zero_trial_reproduces_original=True,
                greatest_measured_wholebody_clearance=max(t['source']['minimum_source_y']for t in valid),
                any_tested_plane_clears_source_floor_zero=bool(clear),
                source_floor_zero_feasible_tested_pairs=[dict(requested_upward_leg_fraction=t['requested_upward_leg_fraction'],actual_upward_source_m=t['actual_upward_source_m'],
                    right_plane_radians=t['trial_radians'],source_minimum_y=t['source']['minimum_source_y'])for t in clear],
                source_floor_minus2_feasible_tested_pairs=[dict(requested_upward_leg_fraction=t['requested_upward_leg_fraction'],actual_upward_source_m=t['actual_upward_source_m'],
                    right_plane_radians=t['trial_radians'],source_minimum_y=t['source']['minimum_source_y'])
                    for t in valid if t['source']['minimum_source_y']>=-2.],
                original_source_minimum_y=zero['source']['minimum_source_y'])
            save()
        D.need(S.actions()==actions and S.I.digest(S.I.assets(rig))==asset and
               D.inventory(D.PACKAGE)==before and D.inventory(W.STUDY)==source_before,
               'Read-only study changed Actions/assets/source30/packets/current43')
        freeze_guard();np.savez_compressed(out/'source-clouds.npz',**arrays)
        result.update(diagnostic_completed=True,actual_whole_floor_witness_sha256=WITNESS_SHA,actual_root_review_sha256=REVIEW_SHA,
            source30_sha256=W.SOURCE,author_sha256=W.AUTHOR,original_solver_sha256=SOLVER_SHA,
            original_solver_UNCHANGED=True,source_points_per_cloud=12279,source_faces=4093,Size_applied_once=size,
            poses=len(POSES),trials_per_pose=len(TRIALS),maximum_trial_radians=max(map(abs,ANGLES)),
            requested_upward_leg_fractions=list(UPWARD_FRACTIONS),
            actual_prior80_downward_study_sha256=LOWER_SHA,actual_prior80_root_review_sha256=LOWER_ROOT_SHA,
            actual_prior80_upward_study_sha256=PRIOR_UP_SHA,actual_prior80_upward_root_review_sha256=PRIOR_UP_REVIEW_SHA,
            actual_original55_plane_study_sha256=PLANE_SHA,actual_original55_root_review_sha256=PLANE_ROOT_SHA,
            trial_rule='Reduce existing visual downward dip within actual Idle height and exact both-leg reach minus original reserve; unchanged solvers/feet; bounded right plane0..+.30',
            original_root_TransN_physics_stride_clock_foot_targets_other_Actions_packets_and_all_bounds_unchanged=True,
            no_selected_angle_per_frame_rule_or_saved_source35=True,source_cloud_archive_sha256=D.sha(out/'source-clouds.npz'),
            actual_native_packed_candidate_required_separately=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
