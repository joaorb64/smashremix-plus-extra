"""Seven original MK4 Sub-Zero ground Actions, retaining owned idle and all prior art."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids
from scripts.subzero.dash_data import native_clip,content_digest
from scripts.subzero.motion_data import SLOTS,configuration,markers
from scripts.subzero.motion_pose import pose
from scripts.subzero.native_specials import local

PACKAGE=ROOT/'extra_characters/SubZero'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing heavy lease')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--playback-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--inventory-dir',type=Path,required=True);p.add_argument('--cuff-fit-reference',type=Path);p.add_argument('--floor-scan',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve previous source candidates')
    correction=None
    if bool(a.cuff_fit_reference)!=bool(a.floor_scan):raise ValueError('Use both explicit correction reference and complete floor scan')
    if a.cuff_fit_reference:
        original_source=Path(bpy.data.filepath).resolve();prior=json.loads((a.cuff_fit_reference/'authoring.json').read_text(encoding='utf-8'));scan=json.loads(a.floor_scan.read_text(encoding='utf-8'))
        if sha(Path(prior['candidate']))!=prior['candidate_sha256'] or not scan['pass_all'] or scan['source_sha256']!=prior['candidate_sha256'] or scan['actual_quarter_poses']!=1347:raise ValueError('Keep complete frozen V1 source/quarter-floor reference')
        bpy.ops.wm.open_mainfile(filepath=prior['candidate'],load_ui=False);old_study=snapshot()
        correction=dict(first_candidate_sha256=prior['candidate_sha256'],floor_scan_sha256=sha(a.floor_scan),baseline_floor=scan['baseline_whole_body_floor_native'],prior=prior,
            preserved_actions={s:old_study['actions']['SUBZERO_'+s] for s in ('WALK_SLOW','TURN')},
            preserved_markers={s:[[m.name,m.frame]for m in bpy.data.actions['SUBZERO_'+s].pose_markers]for s in ('WALK_SLOW','TURN')})
        bpy.ops.wm.open_mainfile(filepath=str(original_source),load_ui=False)
    reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));phase=json.loads((a.playback_dir/'phase.json').read_text(encoding='utf-8'))
    if not phase['pass_all']or phase['reference_sha256']!=sha(a.reference_dir/'reference.json'):raise ValueError('Actual playback/rate/sole measurement required before cadence')
    inventory=json.loads((a.inventory_dir/'inventory.json').read_text(encoding='utf-8'))
    profile=load_profile(PACKAGE/'profile.json')
    specs=configuration(reference,phase,profile)
    if correction:
        for s in ('WALK_MEDIUM','WALK_FAST','DASH','RUN','RUN_BRAKE'):
            specs[s]['source_heel_clearance_m']+=.002
            specs[s]['actual_target_reach_coordination']=True
        for s in ('DASH','RUN','RUN_BRAKE'):
            specs[s].update(source_sprint_path_version=1,stance=2.,plant_phase=5.,lift=.46,
                plant_policy='Original front-to-center whole-foot contacts4..6/14..16 at measured native speed; free airborne recovery, no SetAir')
    source=Path(bpy.data.filepath).resolve();manifest=json.loads((PACKAGE/'export-manifest.json').read_text(encoding='utf-8'))
    names=set(manifest['files'])|{'export-manifest.json'};baseline={name:sha(PACKAGE/name)for name in names}
    if len(baseline)!=64 or baseline!=reference['canonical64_files']or len(manifest['animations'])!=36 or sha(source)!=reference['source_sha256']:raise ValueError('Use the current blue64file/36clip matched source')
    profile=load_profile(PACKAGE/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    if not inventory['pass_all'] or inventory['source_sha256']!=sha(source):raise ValueError('Use the reviewed unchanged saved source/IDLE inventory')
    before=snapshot();retained=retain_original_ids();old_markers={act.name:[(m.name,m.frame)for m in act.pose_markers]for act in bpy.data.actions}
    bindings={s:r for s,r in json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8')).items() if isinstance(r,dict) and 'action' in r}
    if len(bindings)!=36 or len(before['actions'])!=inventory['actual_source_action_count']:raise ValueError('All36 old native clips/36 old Actions must remain')
    old_native={}
    def old_export(slot):
        binding=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':
            old=manifest['dash_authoring'];data=native_clip(data,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
        return data
    for slot in bindings:
        data=old_export(slot)
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Old source/native mismatch: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    if old_native['IDLE']!=reference['owned_idle_sha256']:raise ValueError('Owned idle changed')
    rig.animation_data.action=bpy.data.actions[bindings['IDLE']['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0);bpy.context.view_layer.update()
    if max(abs(b.matrix_basis[r][c]-float(r==c)) for b in rig.pose.bones for r in range(4) for c in range(4))>2e-5:raise ValueError('Current saved IDLE0 is not the measured neutral pose; update this owned pose plan')
    rig.animation_data.action=None
    reports={};payloads={};guides=[];loop_endpoints=[];saved_poses={}
    for slot in SLOTS:
        row=specs[slot];name=row['action_name']
        if name in bpy.data.actions:raise ValueError('Do not overwrite an old Action: '+name)
        poses=[]
        for tick in range(row['duration_ticks']+1):
            rig.animation_data.action=None;scene.frame_set(tick);guide=pose(rig,slot,tick,row)
            errors={s:(rig.pose.bones['foot.'+s].head-v).length for s,v in guide['targets'].items()}
            if max(errors.values(),default=0)>.002:raise ValueError('Actual source boot misses unchanged2mm target: '+str((slot,tick,errors)))
            poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            guides.append(dict(slot=slot,frame=tick,support=guide['support'],source_foot_targets={s:list(v)for s,v in guide['targets'].items()},source_ankle_error_m=errors,
                source_path=guide['path'],source_lift_coordination=guide.get('lift_coordination',{}),source_weight=guide['weight'],source_pelvis_dip_m=guide.get('pelvis_dip_m',0.)))
            guides[-1]['source_pelvis_periodic_sway_m']=guide.get('pelvis_periodic_sway_m',0.)
        if row['loop']:
            error=max(abs(poses[0][n][r][c]-poses[-1][n][r][c])for n in poses[0]for r in range(4)for c in range(4))
            if error>2e-5:raise ValueError('Source loop pose differs: '+slot)
            loop_endpoints.append(dict(slot=slot,source_matrix_error=error))
        saved_poses[slot]=poses
        action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
                angle=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angle;previous[bone.name]=angle.copy()
                bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for label,tick in markers(slot,row).items():action.pose_markers.new(label).frame=tick
        data,detail=export_action(profile,rig,action,loop=row['loop']);payloads[slot]=data
        reports[slot]=dict(report=detail,sha256=hashlib.sha256(data).hexdigest(),markers=list(markers(slot,row).items()))
    cuff=None
    if correction:
        from scripts.subzero.motion_cuff_fit import fit
        folder.mkdir(parents=True);calibration=folder/'calibration-before-cuff';calibration.mkdir()
        for s,data in payloads.items():(calibration/(s+'.bin')).write_bytes(data)
        cuff=fit(rig,profile,PACKAGE,specs,saved_poses,payloads,reports,guides,correction['baseline_floor'],folder/'calf-fit-construction.json')
        fresh=snapshot();bridge={}
        for s in ('WALK_SLOW','TURN'):
            curve_equal=fresh['actions']['SUBZERO_'+s]==correction['preserved_actions'][s]
            marker_equal=[[m.name,m.frame]for m in bpy.data.actions['SUBZERO_'+s].pose_markers]==correction['preserved_markers'][s]
            bin_equal=hashlib.sha256(payloads[s]).hexdigest()==correction['prior']['actions'][s]['sha256']
            if not(curve_equal and marker_equal and bin_equal):raise ValueError('Correction changed protected first-candidate Slow/Turn source/native: '+s)
            bridge[s]=dict(action_curves_exact=True,markers_exact=True,native_sha256=hashlib.sha256(payloads[s]).hexdigest())
        cuff.update(first_candidate_sha256=correction['first_candidate_sha256'],floor_scan_sha256=correction['floor_scan_sha256'],protected_slow_turn=bridge)
    join=[]
    for first,tick,last,other in [('DASH',specs['DASH']['run_transition_tick'],'RUN',0),('RUN',0,'RUN_BRAKE',0)]:
        left=saved_poses[first][int(tick)];right=saved_poses[last][other]
        error=max(abs(left[n][r][c]-right[n][r][c])for n in left for r in range(4)for c in range(4))
        join.append(dict(first=[first,tick],second=[last,other],source_matrix_error=error))
        if error>2e-5:raise ValueError('Measured native status reset lacks exact authored join: '+str(join[-1]))
    for tick in (specs['DASH']['run_transition_tick'],specs['DASH']['run_transition_tick']+1):
        if any(max(abs(saved_poses['DASH'][int(tick)][name][r][c]-saved_poses['RUN'][0][name][r][c])for r in range(4)for c in range(4))>2e-5 for name in saved_poses['RUN'][0]):
            raise ValueError('Whole native fractional Dash-to-Run window must hold Run0')
    differences=compare(before,snapshot())
    if differences:raise ValueError('Old36Actions/art/pixels/native rig changed: '+json.dumps(differences))
    report=dict(source_sha256=sha(source),profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),
        baseline64_files=baseline,baseline64_content_sha256={n:content_digest(n,(PACKAGE/n).read_bytes())for n in baseline},
        reference_sha256=sha(a.reference_dir/'reference.json'),playback_sha256=sha(a.playback_dir/'phase.json'),
        original_native_clips=old_native,original_pose_markers=old_markers,preserved_source_action_count=len(before['actions']),
        original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,
        actions=reports,motion_tuning=specs,source_support_guides=guides,loop_endpoints=loop_endpoints,native_status_pose_joins=join,
        adaptation='Original guarded ninja in-place acting on the selected MK4 Sub-Zero source; measured native physics/input/clocks/events retained, no game-animation import or extra ice effects',
        native_world_travel_omitted=True,body_world_carry_baked=False,owned_idle_byte_exact=True,uninstalled=True)
    if cuff:report['cuff_coordination']=cuff
    scene['subzero_motion_authoring']=json.dumps(report);scene['subzero_motion_original_source_contract']=json.dumps(before)
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_start=0;scene.frame_end=max(r['duration_ticks']for r in specs.values());scene.render.fps=60;scene.frame_set(0)
    bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir()
    for slot,data in payloads.items():(folder/'animations'/f'{slot}.bin').write_bytes(data)
    target=folder/'subzero-ground-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    rig=bpy.data.objects['HumanoidRig'];differences=compare(before,snapshot())
    if differences:raise ValueError('Saved old source changed: '+json.dumps(differences))
    for name,expected in old_markers.items():
        if [(m.name,m.frame)for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Old source marker changed')
    for slot in bindings:
        if hashlib.sha256(old_export(slot)).hexdigest()!=old_native[slot]:raise ValueError('Saved old native clip changed: '+slot)
    for slot,row in specs.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action_name']],loop=row['loop'])
        if data!=payloads[slot]:raise ValueError('Saved source/new native mismatch: '+slot)
        tracks=decode_tracks(data,26)
        if row['loop']:
            # Equivalent XYZ charts are compared as actual local transforms.
            # The complete audit independently checks composed vertex seams.
            left=[local(unpack_pose(tracks[i].sample(0))) for i in range(26)]
            right=[local(unpack_pose(tracks[i].sample(row['duration_ticks']))) for i in range(26)]
            rotation=max(abs(a[r][c]-b[r][c]) for a,b in zip(left,right) for r in range(3) for c in range(3))
            translation=max(abs(a[r][3]-b[r][3]) for a,b in zip(left,right) for r in range(3))
            if rotation>.004 or translation>.25:raise ValueError('Actual local codec loop seam differs: '+slot)
    if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Canonical64 files changed')
    report.update(candidate=str(target),candidate_sha256=sha(target),saved_reload_full_source_guard_passed=True)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=len(before['actions']),old_clips=36,new_clips=list(payloads))))


if __name__=='__main__':main()
