"""Read-only bounded knee-circle feasibility on five actual source30 failures."""
import argparse, math, os, sys, traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Quaternion, Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief import probe_ground_whole_floor_v1 as W

PREP=ROOT/'artifacts/zangief/ground-boot-plane-study-v1'
WITNESS=ROOT/'artifacts/zangief/ground-whole-floor-diagnosis-v1/witness-v1'
WITNESS_SHA='d4af8fecb7e970f300704cc34b2b58f0675281693593a6d6669bdef21101d551'
REVIEW_SHA='43e124977dff503807afc9a0021d6e2cc251a3af20e4a2267fc71194829e95c3'
SOLVER_SHA='aac94bee0a6b8153c311aa764421867ad8a5a56507edfb054cf660469382fe2f'
POSES=(('GROUND_BRAKE',15),('GROUND_DASH',11),('GROUND_RUN',5),
       ('GROUND_WALK_FAST',15),('GROUND_WALK_MIDDLE',24))
# A finite experiment, not an authored angle or a selected repair rule.
ANGLES=(0.,-.025,.025,-.05,.05,-.10,.10,-.20,.20,-.30,.30)
MUTABLE={'thigh.R','shin.R','foot.R'}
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
    result=dict(schema='zangief-source30-bounded-knee-circle-study-v1',diagnostic_completed=False,rows=[],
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
        author=D.require_study(W.STUDY,W.AUTHOR);before=D.inventory(D.PACKAGE);source_before=D.inventory(W.STUDY)
        profile=D.read(D.PACKAGE/'profile.json');D.require_mapping(profile)
        D.need(D.sha(W.STUDY/'zangief-ground7.blend')==W.SOURCE,'Exact actual saved source30 required')
        bpy.ops.wm.open_mainfile(filepath=str(W.STUDY/'zangief-ground7.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];actions=S.actions();asset=S.I.digest(S.I.assets(rig))
        D.need(actions==author['all30_actions']and asset==author['source_asset_sha256']and
               (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Actual30 Actions/assets/60Hz required')
        unused,unused2,proof=D.base()
        idle=S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);guides=S.guide(rig,idle)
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
            length=min(g['leg_length_m']for g in guides.values());step=D.step(slot,tick,'R')
            target=dict(guides['R']);target['foot_target']=target['foot_target']+Vector((0,length*step['forward'],length*step['lift']))
            target['foot_q']=Quaternion(Vector((0,0,1)),step['yaw'])@target['foot_q']
            original_foot=rig.pose.bones['foot.R'].matrix.copy()
            for angle in ANGLES:
                S.pose(rig,idle,guides,slot,tick)
                g=dict(target);start=rig.pose.bones['thigh.R'].head.copy();axis=(g['foot_target']-start).normalized()
                transported=g['axis'].rotation_difference(axis)@g['pole'];transported-=axis*transported.dot(axis)
                D.need(transported.length>=1e-6,'Original transported knee pole degenerate');transported.normalize()
                g['goal_pole']=Quaternion(axis,angle)@transported
                trial=dict(trial_radians=angle,trial_degrees=math.degrees(angle),passed_original_solver=False,
                    original_foot_target_source_m=list(g['foot_target']),original_whole_foot_quaternion=list(g['foot_q']))
                try:
                    trial['unchanged_solver_result']=S.solve_leg(rig,'R',g,1.)
                except ValueError as error:
                    if str(error)not in SOLVER_REJECTIONS:raise
                    trial['original_solver_rejection']=str(error);baseline['trials'].append(trial);save();continue
                actual=basis(rig);unchanged=max(matrix_error(original[n],m)for n,m in actual.items()if n not in MUTABLE)
                D.need(unchanged==0.,'Trial changed a non-right-leg local source basis')
                foot=rig.pose.bones['foot.R'];foot_error=matrix_error(foot.matrix,original_foot)
                D.need(foot_error<=2e-5,'Trial changed original whole-foot target/orientation')
                posed=cloud();trial.update(passed_original_solver=True,source=describe(posed),
                    unchanged_other_bones_maximum_basis_error=unchanged,original_whole_foot_world_matrix_error=foot_error,
                    full_cloud_change_from_original=float(np.linalg.norm(posed-direct,axis=1).max()))
                if angle==0.:
                    D.need(max(matrix_error(original[n],m)for n,m in actual.items())<=2e-5 and
                           trial['full_cloud_change_from_original']<=.003,'Zero-plane unchanged original-solver control failed')
                arrays[key+'_trial'+str(ANGLES.index(angle))]=posed;baseline['trials'].append(trial);save()
            valid=[t for t in baseline['trials']if t['passed_original_solver']]
            zero=next(t for t in valid if t['trial_radians']==0.)
            clear=[t for t in valid if t['source']['minimum_source_y']>=0.]
            baseline.update(zero_trial_reproduces_original=True,
                greatest_measured_wholebody_clearance=max(t['source']['minimum_source_y']for t in valid),
                any_tested_plane_clears_source_floor_zero=bool(clear),
                smallest_tested_absolute_angle_clearing_source_floor_zero=(min(abs(t['trial_radians'])for t in clear)if clear else None),
                original_source_minimum_y=zero['source']['minimum_source_y'])
            save()
        D.need(S.actions()==actions and S.I.digest(S.I.assets(rig))==asset and
               D.inventory(D.PACKAGE)==before and D.inventory(W.STUDY)==source_before,
               'Read-only study changed Actions/assets/source30/packets/current43')
        freeze_guard();np.savez_compressed(out/'source-clouds.npz',**arrays)
        result.update(diagnostic_completed=True,actual_whole_floor_witness_sha256=WITNESS_SHA,actual_root_review_sha256=REVIEW_SHA,
            source30_sha256=W.SOURCE,author_sha256=W.AUTHOR,original_solver_sha256=SOLVER_SHA,
            original_solver_UNCHANGED=True,source_points_per_cloud=12279,source_faces=4093,Size_applied_once=size,
            poses=len(POSES),trials_per_pose=len(ANGLES),maximum_trial_radians=max(map(abs,ANGLES)),
            trial_rule='Rotate the original transported knee-circle pole; exact same own foot target/quaternion; original solve_leg weight1',
            original_root_TransN_physics_stride_clock_foot_targets_other_Actions_packets_and_all_bounds_unchanged=True,
            no_selected_angle_per_frame_rule_or_saved_source35=True,source_cloud_archive_sha256=D.sha(out/'source-clouds.npz'),
            actual_native_packed_candidate_required_separately=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
