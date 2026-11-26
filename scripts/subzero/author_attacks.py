"""Seven original A Actions on the exact reviewed blue MK4-derived source."""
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
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids
from scripts.subzero.author_specials import scalar,foot_clouds
from scripts.subzero.attack_data import ATTACKS,markers,artifact_digest


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def solve(rig,side,target,kind):
    names=(('thigh','shin','foot')if kind=='leg'else('upper_arm','forearm','hand'));upper,lower,end=(rig.pose.bones[n+'.'+side]for n in names)
    vectors=[lower.bone.head_local-upper.bone.head_local,end.bone.head_local-lower.bone.head_local];a,b=(v.length for v in vectors)
    start=upper.head.copy();delta=Vector(target)-start
    if delta.length<1e-7:raise ValueError('Singular owned A limb')
    direction=delta.normalized();distance=min(a+b-1e-7,max(abs(a-b)+1e-7,delta.length));actual_target=start+direction*distance
    along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0,a*a-along*along));pole=Vector((.2 if side=='L'else -.2,-1,.1)if kind=='leg'else(1 if side=='L'else -1,.1,-.4));bend=pole-direction*pole.dot(direction)
    if bend.length<1e-6:raise ValueError('Singular owned A pole')
    middle=start+direction*along+bend.normalized()*height
    for bone,tip,reference in zip((upper,lower),(middle,actual_target),vectors):
        bpy.context.view_layer.update();rotation=reference.normalized().rotation_difference((tip-bone.head).normalized())@bone.bone.matrix_local.to_quaternion()
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1)
    bpy.context.view_layer.update();end.matrix=Matrix.LocRotScale(end.head,end.bone.matrix_local.to_quaternion(),(1,1,1));end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()
    if (end.head-actual_target).length>5e-5:raise ValueError('New A actual rest-vector solve misses endpoint')


def pose(rig,slot,tick,boots):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();r=ATTACKS[slot];on,off=r['on'],r['off'];finish=r.get('combo',r['duration']);wind=on-3
    weight=scalar(tick,[(0,0),(wind,1),(off,1),(finish,0),(r['duration'],0)])
    if weight<1e-10:return {}
    hit=scalar(tick,[(0,0),(wind,0),(on,1),(off,1),(finish,0),(r['duration'],0)])
    sweep=slot=='DTILT';kick=r['limb']=='foot.R';rest={b.name:b.head_local.copy()for b in rig.data.bones}
    crouch=(.47 if sweep else .14*(1-.6*hit)if slot=='UTILT'else .045 if kick else .025)*weight
    yaw=(scalar(tick,[(0,0),(wind,-.20),(on,.05),(off,.45),(finish,0),(r['duration'],0)])if kick else(.10 if slot=='JAB_1'else -.10)*hit)
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];rotation=Matrix.Rotation(-.055*hit if slot=='UTILT'else .055*hit,4,'X')@Matrix.Rotation(yaw,4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        gather=Vector((sign*.25,-.08,1.36-crouch));contact=gather
        if r['limb']=='hand.'+side:
            if slot=='UTILT':gather=Vector((-.22,-.08,1.10-crouch));contact=Vector((-.18,-.31,1.96))
            else:contact=Vector((sign*.18,-.55 if side=='L'else -.59,1.43 if side=='L'else 1.45))
        target=rest['hand.'+side].lerp(gather,weight).lerp(contact,hit);solve(rig,side,target,'arm')
    targets={}
    for side in ('L','R'):
        foot=rig.data.bones['foot.'+side];target=rest[foot.name].copy();rotation=foot.matrix_local.to_quaternion()
        if kick and side=='R':
            stroke=scalar(tick,[(0,0),(wind,-1),(on,-.25),(off,1),(finish,0),(r['duration'],0)])
            baseline=min((foot.matrix_local@p).z for p in boots[side]);drop=min((rotation@p).z for p in boots[side]);height=baseline-drop+.018 if sweep else r['height']
            chamber=Vector((-.33,-.10,.25 if sweep else .72));contact=Vector((-.06+.19*stroke,-.76 if sweep else -.80,height))
            target=target.lerp(chamber,weight).lerp(contact,hit);rotation=Matrix.Rotation(yaw+.20*hit,4,'Z').to_quaternion()@rotation
        else:
            baseline=min((foot.matrix_local@p).z for p in boots[side]);drop=min((rotation@p).z+rest[foot.name].z for p in boots[side]);target.z+=baseline-drop+.004*math.sin(math.pi*weight/2)
        targets[side]=target;solve(rig,side,target,'leg');end=rig.pose.bones[foot.name];end.matrix=Matrix.LocRotScale(end.head,rotation,(1,1,1));end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()
    return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath).resolve();package=ROOT/'extra_characters/SubZero';manifest=json.loads((package/'export-manifest.json').read_text())
    if sha(source)!=manifest['source_blend_sha256']or not manifest.get('own_specials')or len(manifest['animations'])!=9:raise ValueError('Exact reviewed nine-clip source required')
    if a.output.exists():raise ValueError('Use fresh ignored A candidate')
    baseline={p.relative_to(package).as_posix():artifact_digest(p.name,p.read_bytes())for p in package.rglob('*')if p.is_file()}
    if len(baseline)!=30:raise ValueError('Expected complete30file source package')
    for name,row in manifest['files'].items():
        if sha(package/name)!=row['sha256']:raise ValueError('Current reviewed export differs: '+name)
    profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before=snapshot();retained=retain_original_ids();old_markers={ac.name:[(m.name,m.frame)for m in ac.pose_markers]for ac in bpy.data.actions};old_native={}
    if len(before['actions'])!=9:raise ValueError('Expected nine preserved source Actions')
    bindings={s:v for s,v in json.loads((package/'animation_sources.json').read_text()).items()if isinstance(v,dict)and'action'in v}
    for slot,row in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Existing reviewed native clip differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=None;boots=foot_clouds(rig);scene.render.fps=60;reports={};guides=[];endpoints=[]
    for slot,r in ATTACKS.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(r['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick,boots);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            if targets:
                supports='L'if r['limb']=='foot.R'else'LR';errors={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in supports};guides.append(dict(slot=slot,tick=tick,support_sides=list(supports),support_target_error_m=errors))
                if max(errors.values())>.002:raise ValueError('New A support boot misses exact target: '+str(guides[-1]))
        for tick in {0,r['duration'],r.get('combo',r['duration'])}:
            error=max(abs(m[row][col]-float(row==col))for m in poses[tick].values()for row in range(4)for col in range(4));endpoints.append(dict(slot=slot,tick=tick,maximum_matrix_error=error))
            if error>2e-5:raise ValueError('Source A rest/combo boundary differs: '+str(endpoints[-1]))
        action=bpy.data.actions.new('SUBZERO_'+slot);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ';bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');previous[bone.name]=bone.rotation_euler.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for label,tick in markers(slot).items():action.pose_markers.new(label).frame=tick
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        data,detail=export_action(profile,rig,action);reports[slot]=dict(sha256=hashlib.sha256(data).hexdigest(),report=detail,markers=[(m.name,m.frame)for m in action.pose_markers])
    differences=compare(before,snapshot())
    if differences:raise ValueError('Original nine source Actions/body/pixels/rest changed: '+json.dumps(differences))
    report=dict(source_sha256=sha(source),profile_sha256=sha(package/'profile.json'),model_sha256=sha(package/'character.bin'),baseline30_files=baseline,original_native_clips=old_native,original_pose_markers=old_markers,
        original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,actions=reports,support_guides=guides,rest_and_combo_boundaries=endpoints,
        adaptation='Original finite MK4-inspired physical Smash punches/roundhouse heights/uppercut/sweep; no recovered motion/timing or extra ice/freeze claim')
    scene['subzero_attacks_authoring']=json.dumps(report);scene['subzero_attacks_original_source_contract']=json.dumps(before);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;a.output.parent.mkdir(parents=True,exist_ok=True);a.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()));bpy.ops.wm.open_mainfile(filepath=str(a.output.resolve()),load_ui=False);differences=compare(before,snapshot())
    if differences:raise ValueError('Saved/reloaded original source changed: '+json.dumps(differences))
    rig=bpy.data.objects['HumanoidRig']
    for name,expected in old_markers.items():
        if [(m.name,m.frame)for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Saved original source markers changed: '+name)
    for slot,row in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if hashlib.sha256(data).hexdigest()!=old_native[slot]:raise ValueError('Saved old native clip changed: '+slot)
    for slot,row in reports.items():
        data,unused=export_action(profile,rig,bpy.data.actions['SUBZERO_'+slot])
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Saved new native clip changed: '+slot)
    if any(artifact_digest(n,(package/n).read_bytes())!=h for n,h in baseline.items()):raise ValueError('Canonical package changed')
    report.update(candidate_sha256=sha(a.output),saved_reload_full_source_guard_passed=True)
    (a.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(new_actions=7,preserved_actions=9,preserved_native_clips=9,baseline_files=30,candidate_sha256=report['candidate_sha256'])))


if __name__=='__main__':main()
