"""Fifteen original combat Actions on the exact classic A checkpoint."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import struct
import bpy
from mathutils import Matrix,Vector,Quaternion

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.source_contract import snapshot,compare,retain_original_ids
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.runtime_ledger import select
from scripts.drmundo.author_recovery import scalar,two_link
from scripts.drmundo.combat_data import COMBAT,AERIALS,markers


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pulse(tick,on,off,wind,end):
    return scalar(tick,[(0,0),(wind,0),(on,1),(off,1),(end,0)])


def pose(rig,slot,tick,wrist_fit=None):
    row=COMBAT[slot];duration=row['duration'];landing=slot.startswith('LANDING_');air=slot in AERIALS
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    if landing:weight=scalar(tick,[(0,0),(3,1),(duration,0)]);hit=first=second=0.
    else:
        on,off=row['windows'][0];last=row['windows'][-1][1];gather=row.get('charge',max(1,on-3))
        weight=scalar(tick,[(0,0),(gather,1),(last,1),(duration,0)]);hit=pulse(tick,on,last,gather,duration);first=second=0.
        if slot=='DSMASH':first=pulse(tick,15,20,10,25);second=pulse(tick,32,37,26,45)
    if weight<1e-10:return {}
    rest={b.name:b.head_local.copy()for b in rig.data.bones};crouch=(.012 if landing else .015 if slot=='DSMASH'else .008 if air else .006)*weight
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];yaw=(-.12*second+.10*first if slot=='DSMASH'else -.13*hit if slot=='BAIR'else .13*hit if slot=='NAIR'else .10*hit)
    rotation=Matrix.Rotation(-.07*hit if slot in ('USMASH','UAIR')else .08*hit,4,'X')@Matrix.Rotation(yaw,4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        original=rest['hand.'+side];gather=Vector((sign*.76,.08,1.35 if side=='L'else 1.70));strike=gather
        if side=='L':
            gather=Vector((.70,-.10,1.15));strike=Vector((.72,-.18,1.35))
            if slot in ('BAIR','DSMASH'):
                amount=second if slot=='DSMASH'else hit;gather=Vector((.74,-.08,1.30));strike=Vector((.43,.65,1.40));target=original.lerp(gather,weight).lerp(strike,amount)
            else:target=original.lerp(gather,weight).lerp(strike,hit)
        else:
            if slot.startswith('FSMASH'):
                height={'FSMASH_HIGH':.24,'FSMASH':0,'FSMASH_LOW':-.24}[slot];strike=Vector((-.47,-.65,1.37+height))
            elif slot=='USMASH':gather=Vector((-.75,.09,1.02));strike=Vector((-.48,-.22,2.16))
            elif slot=='DSMASH':gather=Vector((-.77,.08,1.20));strike=Vector((-.48,-.59,.85))
            elif slot=='NAIR':gather=Vector((-.82,.04,1.19));strike=Vector((-.72,-.25,1.38))
            elif slot=='FAIR':gather=Vector((-.78,.10,1.72));strike=Vector((-.46,-.68,1.45))
            elif slot=='BAIR':gather=strike=Vector((-.84,-.05,.97))
            elif slot=='UAIR':gather=Vector((-.73,.06,1.28));strike=Vector((-.47,-.22,2.12))
            elif slot=='DAIR':gather=Vector((-.79,.10,1.53));strike=Vector((-.59,-.13,1.04))
            elif landing:gather=strike=Vector((-.84,-.04,.90))
            amount=first if slot=='DSMASH'else hit;target=original.lerp(gather,weight).lerp(strike,amount)
        two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.18,-.30))
        if side=='L'and wrist_fit:wrist_fit(slot,tick)
        if side=='R'and slot=='DAIR':
            hand=rig.pose.bones['hand.R'];rotation=Matrix.Rotation(math.pi/2*hit,4,'X').to_quaternion()@hand.bone.matrix_local.to_quaternion()
            hand.matrix=Matrix.LocRotScale(hand.head,rotation,(1,1,1));hand.location=(0,0,0);hand.scale=(1,1,1);bpy.context.view_layer.update()
    targets={}
    for side,sign in (('L',1),('R',-1)):
        target=rest['foot.'+side].copy()
        if air:target.z+=(.025 if side=='R'else .018)*hit;target.y-=.015*hit
        targets[side]=target;two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1))
        if air and hit:
            # Same calibrated-cuff repair as accepted recovery: follow the
            # actual shin during tuck rather than freezing boot world Euler.
            foot=rig.pose.bones['foot.'+side];basis=foot.matrix_basis;rotation=basis.to_quaternion().slerp(Quaternion((1,0,0,0)),math.sin(math.pi*hit/2))
            foot.matrix_basis=Matrix.LocRotScale(basis.translation,rotation,basis.to_scale());bpy.context.view_layer.update()
    return {}if air else targets


def fit_left_wrist(rig,profile,package,records):
    """Minimal wrist-only correction against exact existing native261face cloud.

    The diagnosed fixed-world fist orientation leaves its calibrated forearm
    box on the rear transition. Slerp only that fist's relative rotation toward
    its actual rest orientation; targets/forearm/other curves stay unchanged.
    A stricter1.5native interior margin reserves native rotation quantization.
    """
    from scripts.drmundo.native_recovery import triangles
    from scripts.blitz_humanoid.profile import target
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    model=(package/'character.bin').read_bytes();field=profile['descriptor']['high_offset']+6*profile['descriptor']['stride_bytes']+4
    faces=triangles(model,target(model,field),profile['donor']['character']['table_head'])
    if len(faces)!=261:raise ValueError('Actual calibrated261face left fist required')
    points=[Vector(p)for p in sorted({p for tri in faces for p,c in tri})];main=(package/'main.bin').read_bytes();attrs=profile['engine']['attribute_offset'];boxes=[]
    for index in range(11):
        j,placement,grab,*v=struct.unpack_from('>3i6f',main,attrs+0x104+index*36)
        if j==9:boxes.append((Vector(v[:3]),Vector(tuple(x/2 for x in v[3:]))))
    if len(boxes)!=1:raise ValueError('Exact existing engine9 left forearm box required')
    center,half=boxes[0];conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse_conversion=conversion.inverted();rest=runtime_world_matrices(profile)
    def world(index):
        bone=rig.pose.bones[profile['joints'][index]['name']]
        return conversion@rig.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@inverse_conversion@rest[index]
    def fit(slot,tick):
        if slot.startswith('LANDING_'):return
        hand=rig.pose.bones['hand.L'];initial=hand.matrix_basis.copy();q=initial.to_quaternion();rest_q=Quaternion((1,0,0,0));forearm_inverse=world(5).inverted()
        def measure(amount):
            hand.matrix_basis=Matrix.LocRotScale(initial.translation,q.slerp(rest_q,amount),initial.to_scale());bpy.context.view_layer.update();relative=forearm_inverse@world(6)
            return max(abs((relative@p)[axis]-center[axis])-half[axis]for p in points for axis in range(3))
        before=measure(0)
        if before<=-1.5:return
        low=0.;high=None
        for step in range(1,101):
            candidate=step/100
            if measure(candidate)<=-1.5:high=candidate;break
            low=candidate
        if high is None:raise ValueError('Wrist-only calibrated correction has no source-derived solution: '+str((slot,tick,before)))
        for unused in range(12):
            middle=(low+high)/2
            if measure(middle)<=-1.5:high=middle
            else:low=middle
        after=measure(high);records.append(dict(slot=slot,tick=tick,before_source_outside_native=before,after_source_outside_native=after,slerp_to_relative_rest=high,correction_degrees=math.degrees(q.rotation_difference(q.slerp(rest_q,high)).angle)))
    return fit


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    ap.add_argument('--pose-reference',type=Path,help='Permit only the diagnosed new hand.L rotations to differ from this source')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);package=ROOT/'extra_characters/DrMundo';manifest=json.loads((package/'source-manifest.json').read_text())
    if sha(source)!=manifest['blend_sha256']or len(manifest['generated_files'])+1!=206 or not manifest.get('recovery_runtime_reference'):raise ValueError('Start from exact reviewed206 classic/recovery/runtime-ledger source')
    if a.output.exists():raise ValueError('Use a fresh ignored source candidate')
    select(package);baseline=dict(manifest['generated_files']);baseline['source-manifest.json']=artifact_digest('source-manifest.json',(package/'source-manifest.json').read_bytes())
    for name,digest in baseline.items():
        if artifact_digest(name,(package/name).read_bytes())!=digest:raise ValueError('Current206baseline differs: '+name)
    profile=load_profile(package/'profile.json');reference={}
    if a.pose_reference:
        bpy.ops.wm.open_mainfile(filepath=str(a.pose_reference.resolve()),load_ui=False);contents=snapshot();reference_rig=bpy.data.objects['HumanoidRig']
        for slot in COMBAT:
            data,unused=export_action(profile,reference_rig,bpy.data.actions['DRMUNDO_'+slot]);reference[slot]=dict(curves=contents['actions']['DRMUNDO_'+slot],native=data)
        bpy.ops.wm.open_mainfile(filepath=str(source.resolve()),load_ui=False)
    rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before=snapshot();retained=retain_original_ids();old_native={}
    old_markers={action.name:[(m.name,m.frame)for m in action.pose_markers]for action in bpy.data.actions}
    if len(before['actions'])!=17:raise ValueError('Expected seventeen preserved source Actions')
    bindings=json.loads((package/'animation_sources.json').read_text())['bindings']
    if len(bindings)!=16:raise ValueError('Expected sixteen preserved native clips')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Original native clip differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    scene.render.fps=60;reports={};guides=[];endpoints=[];wrist_records=[];wrist_fit=fit_left_wrist(rig,profile,package,wrist_records)if a.pose_reference else None
    for slot,row in COMBAT.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(row['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick,wrist_fit);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            if targets:
                error=max((rig.pose.bones['foot.'+side].head-targets[side]).length for side in ('L','R'));guides.append(dict(slot=slot,tick=tick,boot_cuff_target_error_m=error))
                if error>.002:raise ValueError('Grounded A boot cuff moves off exact target: '+str(guides[-1]))
        for tick in {0,row['duration'],row.get('combo',row['duration'])}:
            error=max(abs(m[r][c]-float(r==c))for m in poses[tick].values()for r in range(4)for c in range(4));endpoints.append(dict(slot=slot,tick=tick,maximum_matrix_error=error))
            if error>2e-5:raise ValueError('A rest/combo boundary differs: '+str(endpoints[-1]))
        action=bpy.data.actions.new('DRMUNDO_'+slot);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ';bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');previous[bone.name]=bone.rotation_euler.copy()
                bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for label,tick in markers(slot).items():action.pose_markers.new(label).frame=tick
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        data,report=export_action(profile,rig,action);reports[slot]=dict(report=report,markers=[(m.name,m.frame)for m in action.pose_markers],sha256=hashlib.sha256(data).hexdigest())
    if compare(before,snapshot()):raise ValueError('Existing seventeen Actions/body/shader/rig contract changed')
    for slot,row in reference.items():
        actual=snapshot()['actions']['DRMUNDO_'+slot];allowed={'pose.bones["hand.L"].rotation_euler'}if not slot.startswith('LANDING_')else set()
        if [c for c in actual if c['path']not in allowed]!=[c for c in row['curves']if c['path']not in allowed]:raise ValueError('Wrist correction changed another source curve: '+slot)
        data,unused=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot]);old=decode_tracks(row['native'],26);new=decode_tracks(data,26)
        for joint in range(26):
            if joint==6 and allowed:continue
            for tick in range(COMBAT[slot]['duration']+1):
                if unpack_pose(old[joint].sample(tick))!=unpack_pose(new[joint].sample(tick)):raise ValueError('Wrist correction changed another native joint/channel: '+str((slot,joint,tick)))
    report=dict(source_sha256=sha(source),profile_sha256=manifest['profile_sha256'],model_sha256=manifest['character_sha256'],baseline206_files=baseline,
        original_native_clips=old_native,original_pose_markers=old_markers,original_seventeen_actions_and_art_exact=True,actions=reports,ground_guides=guides,rest_and_combo_boundaries=endpoints,
        original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,
        adaptation='Original finite classic cleaver Smash smashes/aerials/landings; no recovered League motion/timing, passive buff, healing or armor',native_world_motion_omitted=True,
        bounded_left_wrist_only_revision=bool(a.pose_reference),reference_candidate_sha256=sha(a.pose_reference)if a.pose_reference else None,all_other_new_source_curves_and_native_joint_channels_exact=bool(a.pose_reference),left_wrist_fit=wrist_records)
    scene['mundo_combat_authoring']=json.dumps(report);scene['mundo_combat_original_source_contract']=json.dumps(before);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;a.output.parent.mkdir(parents=True,exist_ok=True);a.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()));bpy.ops.wm.open_mainfile(filepath=str(a.output.resolve()),load_ui=False);after=snapshot();differences=compare(before,after)
    if differences:raise ValueError('Saved/reloaded original source changed: '+json.dumps(differences))
    rig=bpy.data.objects['HumanoidRig']
    for name,expected in old_markers.items():
        if [(m.name,m.frame)for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Saved original Action markers changed: '+name)
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if hashlib.sha256(data).hexdigest()!=old_native[slot]:raise ValueError('Saved old native clip changed: '+slot)
    for slot,row in reports.items():
        data,unused=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot])
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Saved new native clip changed: '+slot)
    report.update(candidate_sha256=sha(a.output),saved_reload_full_source_guard_passed=True,image_path_relocations=[r for name,image in before['images'].items()if (r:=relocation(name,image,after['images'][name]))])
    if sha(source)!=manifest['blend_sha256']:raise ValueError('Canonical source changed')
    (a.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(new_actions=15,preserved_actions=17,preserved_native_clips=16,baseline_files=206,candidate_sha256=report['candidate_sha256'])))


if __name__=='__main__':main()
