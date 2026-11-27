"""Four original grab/toss Actions on the exact reviewed blue MK4-derived source."""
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
from scripts.subzero.grab_data import GRABS,markers
from scripts.subzero.author_attacks import solve


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pose(rig,slot,tick,boots):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();row=GRABS[slot];duration=row['duration'];hit=0.
    if slot=='GRAB':weight=scalar(tick,[(0,0),(7,1),(11,1),(duration,0)]);hold=0.
    elif slot=='GRAB_PULL':weight=1.;hold=scalar(tick,[(0,0),(duration,1)])
    else:
        release=row['release'];weight=scalar(tick,[(0,1),(release+5,1),(duration,0)]);hold=1.;hit=scalar(tick,[(0,0),(6,0),(release,1),(release+5,1),(duration,0)])
    if weight<1e-10:return {}
    rest={b.name:b.head_local.copy()for b in rig.data.bones};crouch=.05*weight;pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];yaw=(-.10*hold+.20*hit if slot!='THROW_B'else -.10*hold-.35*hit)*weight
    rotation=Matrix.Rotation(.055*weight+.04*hit,4,'X')@Matrix.Rotation(yaw,4,'Z');spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        if side=='R':
            target=Vector((-.20,-.58,1.40)).lerp(Vector((-.24,-.19,1.36)),hold)
            if slot=='THROW_F':target=target.lerp(Vector((-.19,-.62,1.43)),hit)
            elif slot=='THROW_B':target=target.lerp(Vector((-.22,.51,1.47)),hit)
        else:target=Vector((.25,-.13,1.36-crouch)).lerp(Vector((.33,.02,1.30)),hit)
        solve(rig,side,rest['hand.'+side].lerp(target,weight),'arm')
    targets={};supports='LR'
    for side in ('L','R'):
        foot=rig.data.bones['foot.'+side];target=rest[foot.name].copy();rotation=foot.matrix_local.to_quaternion();lift=hit*.25 if slot=='THROW_F'and side=='R'else 0.
        if lift>1e-7:target.z+=lift;target.y-=.15*hit;supports='L'
        else:
            baseline=min((foot.matrix_local@p).z for p in boots[side]);drop=min((rotation@p).z+rest[foot.name].z for p in boots[side]);target.z+=baseline-drop+.004*math.sin(math.pi*weight/2)
        targets[side]=target;solve(rig,side,target,'leg');end=rig.pose.bones[foot.name];end.matrix=Matrix.LocRotScale(end.head,rotation,(1,1,1));end.location=(0,0,0);end.scale=(1,1,1);bpy.context.view_layer.update()
    targets['_supports']=supports;return targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath).resolve();package=ROOT/'extra_characters/SubZero';manifest=json.loads((package/'export-manifest.json').read_text())
    if sha(source)!=manifest['source_blend_sha256']or not manifest.get('own_specials')or not manifest.get('own_combat')or len(manifest['animations'])!=31:raise ValueError('Exact reviewed nine-clip source required')
    if args.output.exists():raise ValueError('Use fresh ignored A candidate')
    baseline={p.relative_to(package).as_posix():artifact_digest(p.name,p.read_bytes())for p in package.rglob('*')if p.is_file()}
    if len(baseline)!=56:raise ValueError('Expected complete56file source package')
    for name,row in manifest['files'].items():
        if sha(package/name)!=row['sha256']:raise ValueError('Current reviewed export differs: '+name)
    profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before=snapshot();retained=retain_original_ids();old_markers={ac.name:[(m.name,m.frame)for m in ac.pose_markers]for ac in bpy.data.actions};old_native={}
    if len(before['actions'])!=31:raise ValueError('Expected thirty-one preserved source Actions')
    bindings={s:v for s,v in json.loads((package/'animation_sources.json').read_text()).items()if isinstance(v,dict)and'action'in v}
    for slot,row in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Existing reviewed native clip differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=None;boots=foot_clouds(rig);scene.render.fps=60;reports={};guides=[];endpoints=[];allposes={};encoded={}
    for slot,r in GRABS.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(r['duration']+1):
            scene.frame_set(tick);targets=pose(rig,slot,tick,boots);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            if targets:
                supports=targets.pop('_supports');errors={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in supports};guides.append(dict(slot=slot,tick=tick,support_sides=list(supports),support_target_error_m=errors))
                if max(errors.values())>.002:raise ValueError('New A support boot misses exact target: '+str(guides[-1]))
        allposes[slot]=poses
        for tick in ((0,r['duration'])if slot=='GRAB'else(r['duration'],)if slot.startswith('THROW_')else()):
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
        data,detail=export_action(profile,rig,action);reports[slot]=dict(sha256=hashlib.sha256(data).hexdigest(),report=detail,markers=[(m.name,m.frame)for m in action.pose_markers]);encoded[slot]=data
    from scripts.subzero.native_specials import worlds
    import numpy as np
    joins=[]
    for (left,lt),(right,rt)in ((('GRAB',7),('GRAB_PULL',0)),(('GRAB_PULL',14),('THROW_F',0)),(('GRAB_PULL',14),('THROW_B',0))):
        source_error=max(abs(allposes[left][lt][name][r][c]-allposes[right][rt][name][r][c])for name in allposes[left][lt]for r in range(4)for c in range(4))
        a,b=worlds(profile,encoded[left],lt),worlds(profile,encoded[right],rt);rotation=max(float(np.abs(np.asarray(x)[:3,:3]-np.asarray(y)[:3,:3]).max())for x,y in zip(a,b));translation=max(float(np.abs(np.asarray(x)[:3,3]-np.asarray(y)[:3,3]).max())for x,y in zip(a,b))
        joins.append(dict(left=[left,lt],right=[right,rt],maximum_source_matrix_error=source_error,maximum_native_rotation_error=rotation,maximum_native_translation_error=translation))
        if source_error>2e-5 or rotation>.004 or translation>.25:raise ValueError('Actual search/pull/held/throw source/native join differs: '+str(joins[-1]))
    differences=compare(before,snapshot())
    if differences:raise ValueError('Original thirty-one source Actions/body/pixels/rest changed: '+json.dumps(differences))
    report=dict(source_sha256=sha(source),profile_sha256=sha(package/'profile.json'),model_sha256=sha(package/'character.bin'),baseline56_files=baseline,original_native_clips=old_native,original_pose_markers=old_markers,
        original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,actions=reports,support_guides=guides,rest_boundaries=endpoints,joins=joins,native_hold_sentinel=0x3FE,native_hold_retains_terminal_pull=True,
        adaptation='Original actor-only right-hand native catch/pull/F+B toss; no recovered motion/timing, victim/world simulation or extra ice/freeze claim')
    scene['subzero_grab_authoring']=json.dumps(report);scene['subzero_grab_original_source_contract']=json.dumps(before);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True);args.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()));bpy.ops.wm.open_mainfile(filepath=str(args.output.resolve()),load_ui=False);differences=compare(before,snapshot())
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
    report.update(candidate_sha256=sha(args.output),saved_reload_full_source_guard_passed=True)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(new_actions=4,preserved_actions=31,preserved_native_clips=31,baseline_files=56,candidate_sha256=report['candidate_sha256'])))


if __name__=='__main__':main()
