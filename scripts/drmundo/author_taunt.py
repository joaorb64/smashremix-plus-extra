"""One original quiet60-tick boast, preserving classic250/54Actions/53clips."""
import argparse,hashlib,json,os,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.drmundo.source_contract import snapshot,compare,retain_original_ids
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.dash_data import native_clip as dash_clip,content_digest
from scripts.drmundo.air_layout import native_clip as air_clip
from scripts.drmundo.air_data import SLOTS as AIR_SLOTS
from scripts.drmundo.taunt_data import ACTION,DURATION,MARKERS,SOURCE,REFERENCE,CHANGED,tuning
from scripts.drmundo.taunt_pose import channels,restore,pose
PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()
def fingerprints(contract):return{kind:{name:digest(value)for name,value in values.items()}for kind,values in contract.items()if isinstance(values,dict)}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing single outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve every source acting attempt')
    reference=args.reference_dir/'reference.json'
    if sha(reference)!=REFERENCE:raise ValueError('Exact own captured60-tick reference required')
    ref=json.loads(reference.read_text(encoding='utf-8'));baseline=ref['canonical250_RAW_sha256'];source=PACKAGE/'drmundo.blend';manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));native=ref['native_taunt']
    if not ref['pass_all']or native['duration_ticks']!=DURATION or native['loop']or native['callbacks']!=tuning()['original_callbacks']or len(baseline)!=250 or sha(source)!=SOURCE or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Qualified classic250 source/native contract differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');before=snapshot();old_markers={a.name:[[m.name,m.frame]for m in a.pose_markers]for a in bpy.data.actions};retained=retain_original_ids();bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    if len(before['actions'])!=54 or len(bindings)!=53 or ACTION in bpy.data.actions or manifest['triangles']!=5295:raise ValueError('Actual classic54/53/5295 source preservation required')
    # Reuse canonical root provenance, never an ignored draft or donor default.
    integration=json.loads((PACKAGE/'classic-integration.json').read_text(encoding='utf-8'));air_reference=integration['air_motion_overlay']['reviewed_evidence']['reference']
    def old_export(slot):
        row=bindings[slot];body,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':d=manifest['dash_authoring'];return dash_clip(body,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        if slot in AIR_SLOTS:return air_clip(slot,body,air_reference)
        return body
    old_native={}
    for slot in bindings:
        data=old_export(slot)
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Original53 source/native mismatch: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=bpy.data.actions[bindings['IDLE']['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0);bpy.context.view_layer.update();idle=channels(rig);rig.animation_data.action=None;poses=[];guides=[];previous={};idle_world={b.name:b.matrix.copy()for b in rig.pose.bones}
    for tick in range(DURATION+1):
        guide=pose(rig,idle,tick,previous);state=channels(rig);previous={b.name:b.rotation_euler.copy()for b in rig.pose.bones};poses.append(state);guides.append(guide)
        for name in('pelvis','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'):
            if max(abs(rig.pose.bones[name].matrix[r][c]-idle_world[name][r][c])for r in range(4)for c in range(4))>2e-6:raise ValueError('Actual lower-body source world matrix moved: '+name)
    if poses[0]!=idle or poses[-1]!=idle:raise ValueError('Exact owned Idle source endpoint channels required')
    action=bpy.data.actions.new(ACTION);action.use_fake_user=True;rig.animation_data.action=action
    for tick,state in enumerate(poses):
        scene.frame_set(tick)
        for j in profile['joints']:
            b=rig.pose.bones[j['name']];row=state[b.name];b.location=row['location'];b.rotation_euler=row['rotation'];b.scale=row['scale']
            if j['index']in profile['authoring']['immutable_joints']:continue
            b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
            if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
    for curve in _curves(action):
        for key in curve.keyframe_points:key.interpolation='LINEAR'
    for name,tick in MARKERS.items():action.pose_markers.new(name).frame=tick
    action.update_tag();body,detail=export_action(profile,rig,action,loop=False)
    if detail['duration_ticks']!=DURATION or detail['loop']:raise ValueError('Measured60-tick finite source export required')
    if compare(before,snapshot()):raise ValueError('Original54 Actions/art/rig/shaders/pixels changed before save')
    restore(rig,idle);report=dict(source_sha256=SOURCE,profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),reference_sha256=sha(reference),baseline250_RAW=baseline,baseline250_content={n:content_digest(n,(PACKAGE/n).read_bytes())for n in baseline},old53_native_reexports=old_native,old54_markers=old_markers,original54_source_fingerprints=fingerprints(before),original_source_IDs=before['ids'],retained_zero_user_IDs=retained,taunt_tuning=tuning(),markers=MARKERS,pose_guides=guides,actual_source_lower_body_world_matrices_fixed=True,unchanged_relative_hand_channels=True,source_game_motion_or_authentic_voice_claimed=False,native_finish_observer_first_probe_target_was_not_Wait=True,native_real_Wait_and_new_body_playback_pending=True,geometry_241_quarters5295faces11hurtboxes104held_faces_pending=True,visual_review_and_install_pending=True,live_gameplay_verified=False)
    scene['drmundo_taunt_authoring']=json.dumps(report);scene.frame_start=0;scene.frame_end=DURATION;scene.render.fps=60;scene.render.fps_base=1.;bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir();path=folder/'animations/TAUNT.bin';path.write_bytes(body);target=folder/'drmundo-taunt.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig'];saved=snapshot();differences=compare(before,saved)
    if differences:raise ValueError('Saved original source changed: '+json.dumps(differences[:3]))
    if old_markers!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in old_markers}:raise ValueError('Saved original54 markers differ')
    for slot,h in old_native.items():
        if hashlib.sha256(old_export(slot)).hexdigest()!=h:raise ValueError('Saved old53 native reexport differs: '+slot)
    fresh,unused=export_action(profile,rig,bpy.data.actions[ACTION],loop=False)
    if fresh!=body or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Saved new source/native or canonical250 bytes differ')
    relocation_rows=[relocation(n,old,saved['images'][n])for n,old in before['images'].items()if old!=saved['images'][n]]
    report.update(candidate=str(target),candidate_sha256=sha(target),native_animation_sha256=sha(path),native_animation_bytes=len(body),source_export=detail,saved_original54_fingerprints={k:{n:v for n,v in values.items()if n in before[k]}for k,values in fingerprints(saved).items()},image_relocation_records=relocation_rows,new_action_curves=saved['actions'][ACTION],saved_reload_passed=True,all250_canonical_RAW_unchanged=True,preserved54_old_Actions_and53_clips=True,prospective_total_actions=55,prospective_owned_clips=54,source_saved_only_to_ignored_candidate=True)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(source_sha256=sha(target),new_actions=1,all_old54_53_250_exact=True,native_bytes=len(body))))


if __name__=='__main__':main()
