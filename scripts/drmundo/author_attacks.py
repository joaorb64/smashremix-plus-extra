"""Seven original A Actions on the exact classic recovery/ledger checkpoint."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.drmundo.source_contract import snapshot,compare,retain_original_ids
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.runtime_ledger import select
from scripts.drmundo.author_recovery import scalar,two_link
from scripts.drmundo.attack_data import ATTACKS,markers


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pose(rig,slot,tick):
    row=ATTACKS[slot];finish=row.get('combo',row['duration']);on=row['on'];off=row['off']
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();weight=scalar(tick,[(0,0),(on-3,1),(off,1),(finish,0),(row['duration'],0)])
    if weight<1e-10:return {}
    hit=scalar(tick,[(0,0),(on-3,0),(on,1),(off,1),(finish,0),(row['duration'],0)])
    stroke=scalar(tick,[(0,0),(on,0),(off,1),(row['duration'],1)])
    rest={b.name:b.head_local.copy()for b in rig.data.bones};crouch=.015*weight if slot=='DTILT'else 0
    if crouch:
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];twist=(-.10 if slot=='JAB_1'else .12)*hit
    rotation=Matrix.Rotation((.18 if slot=='DTILT'else .075)*hit,4,'X')@Matrix.Rotation(twist,4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        original=rest['hand.'+side]
        if slot=='JAB_1':
            target=Vector((.73,.08,1.30)).lerp(Vector((.44,-.68,1.43)),hit)if side=='L'else Vector((-.84,-.04,.86))
        elif side=='L':target=Vector((.67,-.12,1.10))
        else:
            gather=Vector((-.77,.14,1.73));strike=Vector((-.56,-.64,1.34)).lerp(Vector((-.35,-.68,1.17)),stroke)
            if slot.startswith('FTILT'):
                height={'FTILT_HIGH':.23,'FTILT':0,'FTILT_LOW':-.23}[slot];strike.z+=height
            elif slot=='UTILT':gather=Vector((-.72,.10,1.30));strike=Vector((-.48,-.20,2.12))
            elif slot=='DTILT':gather=Vector((-.81,.08,.99));strike=Vector((-.55,-.54,.76)).lerp(Vector((-.42,-.59,.72)),stroke)
            target=gather.lerp(strike,hit)
        two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,original.lerp(target,weight),(sign,.18,-.3))
    targets={side:rest['foot.'+side].copy()for side in ('L','R')}
    if crouch:
        for side,sign in (('L',1),('R',-1)):two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,targets[side],(sign*.2,-1,.1))
    return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);package=ROOT/'extra_characters/DrMundo';manifest=json.loads((package/'source-manifest.json').read_text())
    if sha(source)!=manifest['blend_sha256']or len(manifest['generated_files'])+1!=197 or not manifest.get('recovery_runtime_reference'):raise ValueError('Start from exact reviewed197 classic/recovery/runtime-ledger source')
    if a.output.exists():raise ValueError('Use a fresh ignored source candidate')
    select(package);baseline=dict(manifest['generated_files']);baseline['source-manifest.json']=artifact_digest('source-manifest.json',(package/'source-manifest.json').read_bytes())
    for name,digest in baseline.items():
        if artifact_digest(name,(package/name).read_bytes())!=digest:raise ValueError('Current197baseline differs: '+name)
    profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before=snapshot();retained=retain_original_ids();old_native={}
    old_markers={action.name:[(m.name,m.frame)for m in action.pose_markers]for action in bpy.data.actions}
    if len(before['actions'])!=10:raise ValueError('Expected ten preserved source Actions')
    bindings=json.loads((package/'animation_sources.json').read_text())['bindings']
    if len(bindings)!=9:raise ValueError('Expected nine preserved native clips')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Original native clip differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    scene.render.fps=60;reports={};guides=[];endpoints=[]
    for slot,row in ATTACKS.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(row['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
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
    if compare(before,snapshot()):raise ValueError('Existing ten Actions/body/shader/rig contract changed')
    report=dict(source_sha256=sha(source),profile_sha256=manifest['profile_sha256'],model_sha256=manifest['character_sha256'],baseline197_files=baseline,
        original_native_clips=old_native,original_pose_markers=old_markers,original_ten_actions_and_art_exact=True,actions=reports,ground_guides=guides,rest_and_combo_boundaries=endpoints,
        original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,
        adaptation='Original finite classic Mundo heavy-punch/cleaver Smash jabs/tilts; no recovered League motion/timing or passive-buff claim',native_world_motion_omitted=True)
    scene['mundo_attacks_authoring']=json.dumps(report);scene['mundo_attacks_original_source_contract']=json.dumps(before);rig.animation_data.action=None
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
    (a.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(new_actions=7,preserved_actions=10,preserved_native_clips=9,baseline_files=197,candidate_sha256=report['candidate_sha256'])))


if __name__=='__main__':main()
