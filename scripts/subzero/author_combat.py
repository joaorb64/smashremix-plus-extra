"""Fifteen original combat Actions on the exact reviewed blue MK4-derived source."""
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
from scripts.subzero.attack_data import artifact_digest
from scripts.subzero.combat_data import COMBAT,AERIALS,markers
from scripts.subzero.author_attacks import solve


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pulse(tick,on,off,wind,end):
    return scalar(tick,[(0,0),(wind,0),(on,1),(off,1),(end,0)])


def pose(rig,slot,tick,boots):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();r=COMBAT[slot];duration=r['duration'];landing=slot.startswith('LANDING_');air=slot in AERIALS
    if landing:weight=scalar(tick,[(0,0),(3,1),(duration,0)]);hit=0.;first=second=0.
    else:
        on,off=r['windows'][0];last=r['windows'][-1][1];gather=r.get('charge',max(1,on-2));weight=scalar(tick,[(0,0),(gather,1),(last,1),(duration,0)])
        hit=pulse(tick,on,last,gather,duration);first=second=0.
        if slot=='DSMASH':first=pulse(tick,12,17,8,21);second=pulse(tick,24,29,20,36)
    if weight<1e-10:return {}
    rest={b.name:b.head_local.copy()for b in rig.data.bones};crouch=(.07 if landing else .20 if slot=='DSMASH'else .12*(1-.65*hit)if slot=='USMASH'else .04 if air else .07)*weight
    yaw=(.14*hit if slot.startswith('FSMASH')else -.12*first+.12*second if slot=='DSMASH'else .08*hit)
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];rotation=Matrix.Rotation(-.06*hit if slot in ('USMASH','UAIR')else .075*hit,4,'X')@Matrix.Rotation(yaw,4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        gather=Vector((sign*.25,-.12,1.35-crouch));strike=gather
        if slot.startswith('FSMASH'):
            gather=Vector((sign*.24,.08,1.48-crouch));height={'FSMASH_HIGH':.25,'FSMASH':0,'FSMASH_LOW':-.25}[slot];strike=Vector((sign*.12,-.61,1.40+height))
        elif slot=='USMASH':gather=Vector((sign*.23,-.04,1.15-crouch));strike=Vector((sign*.18,-.30,2.0))
        target=rest['hand.'+side].lerp(gather,weight).lerp(strike,hit);solve(rig,side,target,'arm')
    targets={};supports='LR'
    for side in ('L','R'):
        foot=rig.data.bones['foot.'+side];target=rest[foot.name].copy();rotation=foot.matrix_local.to_quaternion();lift=0.;kick_target=None;aim=Matrix.Identity(4).to_quaternion()
        if slot=='DSMASH':
            lift=first if side=='R'else second;kick_target=Vector((-.10 if side=='R'else .10,-.74 if side=='R'else .74,.30))
            aim=Matrix.Rotation(math.pi*lift if side=='L'else 0,4,'Z').to_quaternion()
            if lift>1e-7:supports='L'if side=='R'else'R'
        elif air:
            target.z+=.13*weight;target.y+=.025*weight
            if side==('L'if slot=='BAIR'else'R'):
                lift=hit;kick_target=Vector({'NAIR':(-.25,-.52,1.10),'FAIR':(-.12,-.80,1.25),'BAIR':(.12,.75,1.25),'UAIR':(-.16,-.26,1.97),'DAIR':(-.14,-.12,.38)}[slot])
                if slot=='BAIR':aim=Matrix.Rotation(math.pi*hit,4,'Z').to_quaternion()
                elif slot=='UAIR':aim=Matrix.Rotation(-.75*hit,4,'X').to_quaternion()
                elif slot=='DAIR':aim=Matrix.Rotation(math.pi/2*hit,4,'X').to_quaternion()
        if kick_target is not None:target=target.lerp(kick_target,lift)
        if not air and (kick_target is None or lift<1e-7):
            baseline=min((foot.matrix_local@p).z for p in boots[side]);drop=min((rotation@p).z+rest[foot.name].z for p in boots[side]);target.z+=baseline-drop+.004*math.sin(math.pi*weight/2)
        rotation=aim@rotation;targets[side]=target;solve(rig,side,target,'leg');end=rig.pose.bones[foot.name];end.matrix=Matrix.LocRotScale(end.head,rotation,(1,1,1));end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()
    if air:return {}
    targets['_supports']=supports;return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath).resolve();package=ROOT/'extra_characters/SubZero';manifest=json.loads((package/'export-manifest.json').read_text())
    if sha(source)!=manifest['source_blend_sha256']or not manifest.get('own_specials')or not manifest.get('own_attacks')or len(manifest['animations'])!=16:raise ValueError('Exact reviewed nine-clip source required')
    if a.output.exists():raise ValueError('Use fresh ignored A candidate')
    baseline={p.relative_to(package).as_posix():artifact_digest(p.name,p.read_bytes())for p in package.rglob('*')if p.is_file()}
    if len(baseline)!=39:raise ValueError('Expected complete39file source package')
    for name,row in manifest['files'].items():
        if sha(package/name)!=row['sha256']:raise ValueError('Current reviewed export differs: '+name)
    profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before=snapshot();retained=retain_original_ids();old_markers={ac.name:[(m.name,m.frame)for m in ac.pose_markers]for ac in bpy.data.actions};old_native={}
    if len(before['actions'])!=16:raise ValueError('Expected sixteen preserved source Actions')
    bindings={s:v for s,v in json.loads((package/'animation_sources.json').read_text()).items()if isinstance(v,dict)and'action'in v}
    for slot,row in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Existing reviewed native clip differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=None;boots=foot_clouds(rig);scene.render.fps=60;reports={};guides=[];endpoints=[]
    for slot,r in COMBAT.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(r['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick,boots);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            if targets:
                supports=targets.pop('_supports');errors={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in supports};guides.append(dict(slot=slot,tick=tick,support_sides=list(supports),support_target_error_m=errors))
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
    if differences:raise ValueError('Original sixteen source Actions/body/pixels/rest changed: '+json.dumps(differences))
    report=dict(source_sha256=sha(source),profile_sha256=sha(package/'profile.json'),model_sha256=sha(package/'character.bin'),baseline39_files=baseline,original_native_clips=old_native,original_pose_markers=old_markers,
        original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,actions=reports,support_guides=guides,rest_and_combo_boundaries=endpoints,
        adaptation='Original physical Smash smashes/aerials/landings; no recovered motion/timing or extra ice/freeze claim')
    scene['subzero_combat_authoring']=json.dumps(report);scene['subzero_combat_original_source_contract']=json.dumps(before);rig.animation_data.action=None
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
    (a.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(new_actions=15,preserved_actions=16,preserved_native_clips=16,baseline_files=39,candidate_sha256=report['candidate_sha256'])))


if __name__=='__main__':main()
