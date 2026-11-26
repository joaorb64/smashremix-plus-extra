"""Four original recovery Actions on the exact reviewed classic calibrated scene."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector,Quaternion

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.source_contract import snapshot,compare,retain_original_ids
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.recovery_data import RECOVERY,markers,BASELINE_SCENE,BASELINE_PROFILE,BASELINE_MODEL


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scalar(t,knots):
    for (a,x),(b,y)in zip(knots,knots[1:]):
        if a<=t<=b:w=(t-a)/(b-a);w=w*w*(3-2*w);return x+(y-x)*w
    return knots[0][1]if t<knots[0][0]else knots[-1][1]


def two_link(rig,upper_name,lower_name,end_name,target,pole):
    """Use the actual calibrated joint distances, including the short boot cuff."""
    upper,lower,end=(rig.pose.bones[n]for n in (upper_name,lower_name,end_name));start=upper.head.copy()
    a=(lower.bone.head_local-upper.bone.head_local).length;b=(end.bone.head_local-lower.bone.head_local).length
    delta=Vector(target)-start
    if delta.length<1e-6:raise ValueError('Singular recovery target')
    direction=delta.normalized();distance=min((a+b)*.9998,max(abs(a-b)+.0002,delta.length));target=start+direction*distance
    along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0,a*a-along*along));bend=Vector(pole)-direction*Vector(pole).dot(direction)
    if bend.length<1e-6:raise ValueError('Singular recovery bend pole')
    middle=start+direction*along+bend.normalized()*height
    for bone,tip,reference in ((upper,middle,lower.bone.head_local-upper.bone.head_local),(lower,target,end.bone.head_local-lower.bone.head_local)):
        bpy.context.view_layer.update();rotation=reference.normalized().rotation_difference((tip-bone.head).normalized())@bone.bone.matrix_local.to_quaternion()
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update();end.matrix=Matrix.LocRotScale(end.head,end.bone.matrix_local.to_quaternion(),(1,1,1));end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()


def pose(rig,slot,tick):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();rest={b.name:b.head_local.copy()for b in rig.data.bones};duration=RECOVERY[slot]['duration']
    weight=1.;strike=0.;wind=0.
    if slot.startswith('USP_'):
        weight=scalar(tick,[(0,0),(5,1),(duration,1)]);wind=scalar(tick,[(0,0),(5,1),(7,0),(duration,0)])
        strike=scalar(tick,[(0,0),(7,0),(10,1),(17,1),(34,0),(duration,0)])
    elif slot=='LANDING_SPECIAL':weight=scalar(tick,[(0,1),(4,1),(duration,0)]);wind=scalar(tick,[(0,0),(3,1),(duration,0)])*.6
    if weight<1e-10:return {}
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-.015*weight-.008*wind))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];spine.matrix=Matrix.Translation(spine.head)@Matrix.Rotation(-.09*strike,4,'X')@Matrix.Rotation(.035*weight,4,'Z')@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    head=rig.pose.bones['head'];head.rotation_mode='XYZ';head.rotation_euler.x=-.07*strike;bpy.context.view_layer.update()
    for side,sign in (('R',-1),('L',1)):
        original=rest['hand.'+side]
        guard=Vector((sign*.64,-.20,rest['upper_arm.'+side].z-.20))
        target=guard.lerp(Vector((-.49,-.28,rest['head'].z+.30)),strike)if side=='R'else guard
        target=original.lerp(target,weight)
        two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.15,-.25))
    targets={}
    for side,sign in (('R',-1),('L',1)):
        target=rest['foot.'+side].copy();target.z+=(.04 if side=='R'else .025)*strike
        target.y-=.03*strike;targets[side]=target
        two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1))
        if strike:
            # Preserve exact cuff targets while following the calibrated shin
            # during tuck. Fixed-world boots escaped the unchanged shin box.
            foot=rig.pose.bones['foot.'+side];basis=foot.matrix_basis
            rotation=basis.to_quaternion().slerp(Quaternion((1,0,0,0)),math.sin(math.pi*strike/2))
            foot.matrix_basis=Matrix.LocRotScale(basis.translation,rotation,basis.to_scale());bpy.context.view_layer.update()
    return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    ap.add_argument('--reference-candidate',type=Path)
    ap.add_argument('--pose-reference',type=Path,help='Allow only diagnosed foot rotations to differ from this rejected candidate')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);package=ROOT/'extra_characters/DrMundo'
    if sha(source)!=BASELINE_SCENE or sha(package/'profile.json')!=BASELINE_PROFILE or sha(package/'character.bin')!=BASELINE_MODEL:raise ValueError('Exact reviewed classic scene/profile/body required')
    if args.output.exists():raise ValueError('Use fresh ignored candidate')
    manifest=json.loads((package/'source-manifest.json').read_text());baseline=dict(manifest['generated_files']);baseline['source-manifest.json']=artifact_digest('source-manifest.json',(package/'source-manifest.json').read_bytes())
    if len(baseline)!=191:raise ValueError('Expected complete191file classic baseline')
    for name,digest in baseline.items():
        if artifact_digest(name,(package/name).read_bytes())!=digest:raise ValueError('Classic matched baseline differs: '+name)
    if args.reference_candidate and args.pose_reference:raise ValueError('Choose exact retention or bounded foot-pose reference')
    profile=load_profile(package/'profile.json');reference={};reference_path=args.reference_candidate or args.pose_reference
    if reference_path:
        bpy.ops.wm.open_mainfile(filepath=str(reference_path.resolve()),load_ui=False);reference_rig=bpy.data.objects['HumanoidRig'];contents=snapshot()
        for slot,row in RECOVERY.items():
            data,unused=export_action(profile,reference_rig,bpy.data.actions['DRMUNDO_'+slot],loop=row.get('loop',False));reference[slot]=dict(sha256=hashlib.sha256(data).hexdigest(),curves=contents['actions']['DRMUNDO_'+slot],native=data)
        bpy.ops.wm.open_mainfile(filepath=str(source.resolve()),load_ui=False)
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];original=snapshot();retained=retain_original_ids();native={}
    for slot in ('IDLE','BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR'):
        data,unused=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot],loop=slot=='IDLE')
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Original owned native clip changed: '+slot)
        native[slot]=hashlib.sha256(data).hexdigest()
    reports={};poses={};guides=[];scene.render.fps=60
    for slot,row in RECOVERY.items():
        rig.animation_data.action=None;rows=[]
        for tick in range(row['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick);rows.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            if targets and (slot=='LANDING_SPECIAL'or slot=='USP_GROUND'and tick<7):
                error=max((rig.pose.bones['foot.'+side].head-targets[side]).length for side in ('L','R'));guides.append(dict(slot=slot,tick=tick,actual_boot_cuff_target_error_m=error))
                if error>.002:raise ValueError('Calibrated planted boot cuff misses exact target: '+str(guides[-1]))
        poses[slot]=rows;action=bpy.data.actions.new('DRMUNDO_'+slot);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(rows):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ';bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');previous[bone.name]=bone.rotation_euler.copy()
                bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for name,tick in markers(slot).items():action.pose_markers.new(name).frame=tick
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        data,detail=export_action(profile,rig,action,loop=row.get('loop',False));reports[slot]=dict(report=detail,markers=[(m.name,m.frame)for m in action.pose_markers],sha256=hashlib.sha256(data).hexdigest())
    boundaries=[]
    for a,ta,b,tb in [('USP_GROUND',40,'FALL_SPECIAL',0),('USP_AIR',40,'FALL_SPECIAL',0),('FALL_SPECIAL',0,'FALL_SPECIAL',24),('FALL_SPECIAL',0,'LANDING_SPECIAL',0)]:
        error=max(abs(poses[a][ta][n][r][c]-poses[b][tb][n][r][c])for n in poses[a][ta]for r in range(4)for c in range(4));boundaries.append(dict(first=[a,ta],second=[b,tb],maximum_matrix_error=error))
        if error>2e-5:raise ValueError('Owned recovery phase endpoint differs: '+str(boundaries[-1]))
    if max(abs(m[r][c]-float(r==c))for m in poses['LANDING_SPECIAL'][-1].values()for r in range(4)for c in range(4))>2e-5:raise ValueError('Landing does not return to exact rest')
    if compare(original,snapshot()):raise ValueError('Original classic full source/art/Action contract changed')
    for slot,row in reference.items():
        actual=snapshot()['actions']['DRMUNDO_'+slot]
        if args.pose_reference:
            paths={'pose.bones["foot.L"].rotation_euler','pose.bones["foot.R"].rotation_euler'}
            if [c for c in actual if c['path']not in paths]!=[c for c in row['curves']if c['path']not in paths]:raise ValueError('Boot correction changed another new curve: '+slot)
            data,unused=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot],loop=RECOVERY[slot].get('loop',False));old_tracks=decode_tracks(row['native'],26);new_tracks=decode_tracks(data,26)
            for j in range(26):
                if j in (19,24):continue
                for tick in range(RECOVERY[slot]['duration']+1):
                    if unpack_pose(old_tracks[j].sample(tick))!=unpack_pose(new_tracks[j].sample(tick)):raise ValueError('Boot correction changed other native channel: '+str((slot,j,tick)))
        elif reports[slot]['sha256']!=row['sha256']or actual!=row['curves']:raise ValueError('Relocation-only recovery iteration changed new clip: '+slot)
    report=dict(source=str(source),source_sha256=BASELINE_SCENE,profile_sha256=BASELINE_PROFILE,model_sha256=BASELINE_MODEL,baseline191_files=baseline,
        original_actions_and_art_exact=True,original_native_clips=native,retained_zero_user_ids=retained,actions=reports,phase_boundaries=boundaries,ground_guides=guides,
        actual_calibrated_boot_cuff_pivots_preserved=True,source_game_motion_supplied=False,native_world_motion_omitted=True,
        adaptation='Original physical cleaver-leading Smash recovery, not a classic/modern League ability or recovered animation',
        original_source_contract_sha256=hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest(),
        reference_candidate_sha256=sha(reference_path)if reference_path else None,all_four_reference_clips_exact=bool(args.reference_candidate),
        bounded_foot_only_pose_revision=bool(args.pose_reference),all_other_new_curves_and_native_channels_exact=bool(args.pose_reference))
    scene['mundo_recovery_authoring']=json.dumps(report);scene['mundo_recovery_original_source_contract']=json.dumps(original);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True);args.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()));bpy.ops.wm.open_mainfile(filepath=str(args.output.resolve()),load_ui=False)
    reloaded=snapshot();differences=compare(original,reloaded)
    if differences:raise ValueError('Saved/reloaded original classic source changed: '+json.dumps(differences))
    rig=bpy.data.objects['HumanoidRig']
    for slot,row in reports.items():
        data,unused=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot],loop=RECOVERY[slot].get('loop',False))
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Saved/reloaded new native clip changed')
    for slot,digest in native.items():
        data,unused=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot],loop=slot=='IDLE')
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Saved/reloaded original native clip changed')
    if sha(source)!=BASELINE_SCENE:raise ValueError('Canonical source changed')
    image_relocations=[r for name,image in original['images'].items()if (r:=relocation(name,image,reloaded['images'][name]))]
    report.update(saved_reload_full_contract_passed=True,candidate_sha256=sha(args.output),image_path_relocations=image_relocations,
        reference_candidate_sha256=sha(reference_path)if reference_path else None,all_four_reference_clips_exact=bool(args.reference_candidate),
        bounded_foot_only_pose_revision=bool(args.pose_reference),all_other_new_curves_and_native_channels_exact=bool(args.pose_reference))
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(new_actions=4,preserved_files=191,source_exact=True,relocation_only_images=len(image_relocations),candidate_sha256=report['candidate_sha256'])))


if __name__=='__main__':main()
