"""Five original finite wrestling tilts, preserving accepted owned crouch12.

Starts from reviewed3aac, never from the failed inherited crouch projection.
This source-only author proves persistence/targets, not geometry or gameplay.
"""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief.tilt_owned_seed import load_owned_crouch_seed,assert_preserved,SOURCE,FULL_VISUAL_REVIEW
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.tilt_data import TILTS
from scripts.zangief.tilt_pose import guide_from_reference,pose,DELTAS
from scripts.blitz_humanoid.export_animation import export_action
REFERENCE='a414aee92a646c988d0ccea8b63bce8ec85d9ec6f8be3bcc9d40e1410578086c'
DAMAGE_PROPOSALS={'TILT_F_HIGH':10,'TILT_F':10,'TILT_F_LOW':10,'TILT_U':12,'TILT_D':9}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def plain(v):
    if isinstance(v,(Vector,Quaternion)):return list(v)
    if isinstance(v,Matrix):return[list(r)for r in v]
    if isinstance(v,dict):return{k:plain(x)for k,x in v.items()}
    if isinstance(v,(list,tuple)):return[plain(x)for x in v]
    return v

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--crouch-study',type=Path,required=True);p.add_argument('--inspection-dir',type=Path,required=True);p.add_argument('--native-reference',type=Path,required=True);p.add_argument('--full-crouch-review',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every original tilt source attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False,strict_geometry_and_visual_acceptance=False,native_contact_or_gameplay_acceptance=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if sha(a.native_reference)!=REFERENCE:raise ValueError('Exact own native30/40/31 clock/callback reference required')
        seed=load_owned_crouch_seed(a.crouch_study,a.inspection_dir,json.loads(a.native_reference.read_text(encoding='utf-8')),a.full_crouch_review,FULL_VISUAL_REVIEW);rig=seed['rig'];profile=seed['profile'];scene=bpy.context.scene;old=seed['old_actions'];guides={name:guide_from_reference(rig,bases,profile)for name,bases in seed['references'].items()};measured=seed['source_proof']
        if len(old)!=12 or len(seed['old_native'])!=12 or any(rig.pose.bones[j['name']].rotation_mode!='XYZ'for j in profile['joints']):raise ValueError('Actual reviewed12 source Actions/clips/unchanged XYZ rig required')
        own_arm_witness=[]
        for side in('L','R'):
            actual=guides['IDLE0']['arms'][side];observed=measured['source_Idle_samples']['0']['arm_guides'][side]
            errors=[abs(actual[k]-observed[k])for k in('upper_length_m','lower_length_m')];pole_error=abs(actual['actual_reference_pole_magnitude_m']-observed['Idle_pole_magnitude_m'])
            if max(errors)>2e-5 or pole_error>2e-5:raise ValueError('Actual Zangief saved source anatomy differs from its own measured guide')
            own_arm_witness.append(dict(side=side,actual_source_sha256=SOURCE,own_source_inspection_sha256=sha(a.inspection_dir/'source-inspection.json'),actual_upper_length_m=actual['upper_length_m'],actual_lower_length_m=actual['lower_length_m'],actual_Idle_pole_magnitude_m=actual['actual_reference_pole_magnitude_m'],own_prior_measured_pole_magnitude_m=observed['Idle_pole_magnitude_m'],pole_used=False,authored_fallback_used=False,actual_native_hinge_axis=actual['actual_native_hinge_axis'],actual_source_hinge_axis=actual['actual_source_hinge_axis'],actual_native_hinge_axis_error_from_principal=actual['actual_native_hinge_axis_error_from_principal'],actual_upper_rest=plain(actual['actual_upper_rest']),actual_lower_rest=plain(actual['actual_lower_rest']),actual_hand_rest=plain(actual['actual_hand_rest'])))
        rows=[];epsilon=[];maximum_keyed=0.;reports={}
        for slot,tuning in TILTS.items():
            bases=seed['references'][tuning['reference']];guide=guides[tuning['reference']]
            for tick in(0.,.0001,tuning['duration']-.0001,float(tuning['duration'])):
                detail=pose(rig,bases,guide,slot,tick);error=max(abs(b.matrix_basis[r][c]-bases[b.name][r][c])for b in rig.pose.bones for r in range(4)for c in range(4));limit=2e-5 if tick in(0,tuning['duration'])else 1e-3
                if error>limit:raise ValueError('Own arm endpoint/epsilon construction has a rest-relative discontinuity: '+str((slot,tick,error)))
                epsilon.append(dict(slot=slot,tick=tick,maximum_reference_basis_error=error,limit=limit,detail=detail))
            action=bpy.data.actions.new(tuning['action']);action.use_fake_user=True;action['original_design']=tuning['design'];poses=[]
            for tick in range(tuning['duration']+1):
                scene.frame_set(tick);detail=pose(rig,bases,guide,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones});rows.append(dict(slot=slot,tick=tick,**detail))
            rig.animation_data.action=action;previous={}
            for tick,values in enumerate(poses):
                scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=values[b.name]
                for j in profile['joints']:
                    if j['index']in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[j['name']];b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ');previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for curve in inspect.curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for name,tick in tuning['markers'].items():action.pose_markers.new(name).frame=tick
            action.update_tag()
            for tick,expected in enumerate(poses):
                actual=inspect.sample(rig,action,tick);error=max(abs(actual[n][r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4));maximum_keyed=max(maximum_keyed,error)
                if error>2e-5:raise ValueError('Actual keyed tilt differs from constructed source: '+str((slot,tick,error)))
            data,report=export_action(profile,rig,action,loop=False);path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(data)
            if report['duration_ticks']!=tuning['duration']or report['loop']or report['source_fps']!=60:raise ValueError('Preserve own finite30/40/31 clocks and60Hz bake')
            reports[slot]=dict(action=action.name,markers=[[m.name,m.frame]for m in action.pose_markers],report=report,sha256=sha(path),proposed_body_flags=1,damage_reversible_proposal=DAMAGE_PROPOSALS[slot],element_proposal=0,contact_volumes_or_damage_not_accepted=True)
        if len({r['sha256']for r in reports.values()})!=5:raise ValueError('All five original tilt native source clips must be distinct')
        joins=[]
        for slot,row in TILTS.items():
            reference=seed['references'][row['reference']]
            for tick in(0,row['duration']):
                actual=inspect.sample(rig,bpy.data.actions[row['action']],tick);error=max(abs(actual[n][r][c]-m[r][c])for n,m in reference.items()for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('Exact owned Idle/crouch source status endpoint failed')
                joins.append(dict(slot=slot,tick=tick,reference=row['reference'],maximum_basis_error=error))
        assert_preserved(seed);destination=out/'zangief-tilts.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(destination),relative_remap=False);saved=sha(destination);bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False);seed['rig']=bpy.data.objects['HumanoidRig'];rig=seed['rig'];assert_preserved(seed)
        if len(bpy.data.actions)!=seed['expected_new_Action_count']or len(bpy.data.actions)!=17:raise ValueError('Saved actual12+5 source Action count changed')
        for slot,row in reports.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            if data!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved new tilt Action/native reexport changed')
        if sha(destination)!=saved:raise ValueError('Readback/export changed the saved study')
        result.update(pass_all=True,schema='zangief-original-five-tilts-author-v1',candidate=str(destination),candidate_sha256=saved,source_lineage_sha256=SOURCE,owned_crouch_authoring_sha256=seed['owned_crouch_authoring_sha256'],owned_crouch_audit_sha256=seed['owned_crouch_audit_sha256'],full_crouch_source_packed_visual_review_sha256=FULL_VISUAL_REVIEW,full_crouch_encoding_sha256=seed['full_six_movie_encoding_sha256'],actual_old_Action_count=len(old),actual_new_Action_count=len(bpy.data.actions),preserved12_actions=old,new5_actions={row['action']:inspect.digest(inspect.action_record(bpy.data.actions[row['action']]))for row in reports.values()},preserved12_native=seed['old_native'],canonical33_RAW=measured['canonical33_RAW'],all_old_source_assets_sha256=seed['asset_sha256'],actual_source_guides=plain(guides),independent_own_Zangief_arm_witnesses=own_arm_witness,epsilon_endpoint_controls=plain(epsilon),source_pose_rows=plain(rows),source_status_joins=joins,new_animation_reports=reports,source_wrist_target_deltas_m=DELTAS,maximum_actual_keyed_basis_error=maximum_keyed,save_reload_all_old12_and_new5_reexports_passed=True,helper_sha256=sha(__file__),damage_values_tentative_and_reversible=True,geometry649_quarters_visual_and_native_acceptance_pending=True,boundaries=['Five original finite wrestling source Actions only; no extracted source-game motion or native gameplay/contact acceptance','All actual12 earlier Actions/9 canonical+3 owned crouch BINs/all33 physical selected assets stay exact','Fixed actual local-X source hinge, measured native-axis mapping and explicit full-chain aim/upper roll; no guessed left pole or source limb scaling','DTilt begins/ends reviewed OWNED CrouchWait0; other moves exact ownedIdle0; native repeat/cancel/clocks unchanged','Tentative contact markers/damage/physical elementNONE require strict source/native geometry, actual surfaces and native parser/bookkeeping before binding']);save();print(json.dumps(dict(pass_all=True,source=saved,old_Actions=len(old),new_total_Actions=len(bpy.data.actions),new_clips=5)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
