"""Five-tilt seed gated on fully reviewed OWNED crouch, never inherited fit.

No CLI, source save or new Action. The three crouch Actions/native files must
stay exact when a later author adds five tilts. Full timed source+packed review
is a required exact coordinator-supplied receipt, not inferred from geometry.
"""
import hashlib,json
from pathlib import Path
import bpy
from mathutils import Matrix
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.crouch_data import CROUCH
from scripts.zangief.tilt_data import TILTS,validate_reference
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
SOURCE='3aac51be7171af036a0f77e1a82da84a7e1d0d0ed7842c10c59a17fb1a577af7'
AUTHOR='9eff4389f445a65888e975f91e2ea50f8155f3b7b2ee3e674fa9d9941f1a030e'
AUDIT='f2895ea51b969becabfa091fadbf57bb9d16aaa43b2431133216060585cdbcbf'
INSPECTION='566f084c1b7aa870bbd69437e1a15c4542e3375ab514d0dddb10d48e8f607ff8'
FULL_VISUAL_REVIEW='d44b42494fc1674ba4a7150de849c8e86938e1c711590c93b4bd0d8fd9448074'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def load_owned_crouch_seed(study,inspection_dir,reference,full_visual_review,full_visual_review_sha256):
    study=Path(study);inspection=Path(inspection_dir)/'source-inspection.json';review_path=Path(full_visual_review);author=read(study/'authoring.json');audit_path=study/'audit-v1/source-native-crouch-audit.json';audit=read(audit_path);measured=read(inspection)
    encoding_path=study/'encoded-v1/encoding.json';encoding=read(encoding_path);encoding_sha256=sha(encoding_path);review_text=json.dumps(read(review_path))
    if not encoding['pass_all']or encoding['source_sha256']!=SOURCE or encoding['movie_count']!=6 or len(encoding['movies'])!=6 or encoding['raw_main_frame_count']!=377:raise ValueError('Actual complete six source/packed movies are required before tilt endpoint consumption')
    if full_visual_review_sha256!=FULL_VISUAL_REVIEW or not read(review_path)['accepted_for_tilt_source_endpoint']or sha(review_path)!=full_visual_review_sha256 or SOURCE not in review_text or encoding_sha256 not in review_text:raise ValueError('Exact coordinator full timed source+packed review must bind this source and actual six-movie encoding proof, never only contacts')
    for row in encoding['movies']:
        if sha(row['GIF'])!=row['GIF_sha256']or sha(row['RAW_sheet'])!=row['RAW_sheet_sha256']or sha(row['actual_decoded_sheet'])!=row['actual_decoded_sheet_sha256']:raise ValueError('Actual reviewed six GIFs/RAW/decoded boards must remain exact')
    if sha(study/'authoring.json')!=AUTHOR or sha(author['candidate'])!=SOURCE or sha(audit_path)!=AUDIT or sha(inspection)!=INSPECTION or not author['pass_all']or not audit['pass_all']or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(715,7865,6)or audit['maximum_actual_source_native_default']>2 or audit['maximum_motion_codec_default']>2:raise ValueError('Actual owned12-Action source/full strict715/BOTH2 is required; no failed inherited endpoint')
    if any(sha(inspect.PACKAGE/n)!=h for n,h in author['canonical33_RAW'].items()):raise ValueError('All33 selected canonical inputs must remain RAW exact')
    validate_reference(reference);bpy.ops.wm.open_mainfile(filepath=str(author['candidate']),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(inspect.PACKAGE/'profile.json');current={a.name:inspect.digest(inspect.action_record(a))for a in bpy.data.actions};expected={**author['preserved_actions'],**author['new_actions']}
    if current!=expected or len(current)!=author['actual_new_Action_count']or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(row['action']in current for row in TILTS.values()):raise ValueError('Exact actual saved old9+owned3 Actions/assets required; no overwrite')
    preserved_native={}
    for slot,row in measured['all9_source_reexports'].items():
        binary,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['report']['loop'])
        if binary!=(inspect.PACKAGE/'animations'/(slot+'.bin')).read_bytes()or hashlib.sha256(binary).hexdigest()!=author['preserved9_native'][slot]:raise ValueError('An original nine-clip source export changed')
        preserved_native[slot]=dict(action=row['action'],loop=row['report']['loop'],path=str(inspect.PACKAGE/'animations'/(slot+'.bin')),sha256=hashlib.sha256(binary).hexdigest())
    for slot,row in CROUCH.items():
        binary,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);path=study/'animations'/(slot+'.bin')
        if binary!=path.read_bytes()or sha(path)!=author['new_animation_reports'][slot]['sha256']or sha(path)!=audit['native_binary_sha256'][slot]:raise ValueError('An accepted owned crouch source/native file changed')
        preserved_native[slot]=dict(action=row['action'],loop=row['loop'],path=str(path),sha256=sha(path))
    references={'IDLE0':{n:Matrix(m)for n,m in measured['source_Idle_samples']['0']['basis'].items()},'CROUCH_WAIT0':inspect.sample(rig,bpy.data.actions[CROUCH['CROUCH_WAIT']['action']],0)};expected_wait={n:Matrix(m)for n,m in author['owned_crouch_endpoint_basis'].items()}
    if max(abs(references['CROUCH_WAIT0'][n][r][c]-m[r][c])for n,m in expected_wait.items()for r in range(4)for c in range(4))>2e-5:raise ValueError('Actual saved owned CrouchWait0 does not equal reviewed endpoint')
    guides={}
    for label,values in references.items():
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=values[b.name]
        bpy.context.view_layer.update();guides[label]={}
        for side in('L','R'):
            u,l,h=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')];a,b,c=u.head.copy(),l.head.copy(),h.head.copy();axis=(c-a).normalized();pole=b-a-axis*(b-a).dot(axis)
            guides[label][side]=dict(shoulder=a,elbow=b,wrist=c,upper_length_m=(b-a).length,lower_length_m=(c-b).length,source_pole=pole,source_pole_magnitude_m=pole.length,source_pole_degenerate=pole.length<1e-5,upper_basis=u.matrix.copy(),lower_basis=l.matrix.copy(),hand_basis=h.matrix.copy(),authored_fallback_pole_used=False)
            if min(guides[label][side]['upper_length_m'],guides[label][side]['lower_length_m'])<=1e-5:raise ValueError('Actual source arm has no finite measured links')
    return dict(rig=rig,profile=profile,references=references,guides=guides,old_actions=current,old_native=preserved_native,old_Action_count=len(current),expected_new_Action_count=len(current)+len(TILTS),asset_sha256=author['all_old_source_assets_sha256'],source_proof=measured,owned_crouch_authoring_sha256=AUTHOR,owned_crouch_audit_sha256=AUDIT,owned_crouch_source_sha256=SOURCE,full_source_packed_visual_review_sha256=full_visual_review_sha256,full_six_movie_encoding_sha256=encoding_sha256,inherited_crouch_used=False)

def assert_preserved(seed):
    if inspect.digest(inspect.assets(seed['rig']))!=seed['asset_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in seed['old_actions'].items()):raise ValueError('Selected body/four skins/rig or any old9+owned3 Action changed')
    if any(sha(inspect.PACKAGE/n)!=h for n,h in seed['source_proof']['canonical33_RAW'].items()):raise ValueError('Canonical33 selected source set changed during the ignored study')
    for slot,row in seed['old_native'].items():
        binary,_=export_action(seed['profile'],seed['rig'],bpy.data.actions[row['action']],loop=row['loop'])
        if hashlib.sha256(binary).hexdigest()!=row['sha256']or binary!=Path(row['path']).read_bytes():raise ValueError('Preserve all actual twelve earlier source/native clips: '+slot)
    return True
