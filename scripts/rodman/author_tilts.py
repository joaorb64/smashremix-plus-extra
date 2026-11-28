"""Draft four original tilt takes on qualified photographic63; source only.

All21 old Actions/12 native clips, native rig/profile, photographic geometry,
UVs/pixels and ball stay exact. Only new arm curves are authored. Corrected
Idle legs/body/hand bases and0/1/end joins are retained. No package write.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
REFERENCE='ae1b86b7ae634f58aa7123830d5c5bcb79e3ac00ca626ebf323028da280df33e'
QUALIFICATION='591fb47a13e12d0608ca34c6db33c5a6752c20627d8773a9e569d2c7e914fe75'
PLAN='37b9e45d67c507986cf1a5a2e9a3caceb191e8d88040e6ce3f547c5409acbcc9'
ATTEMPT_OUTPUT=None


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);capture,out=a.capture.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False);ATTEMPT_OUTPUT=out
    import bpy
    from mathutils import Matrix,Vector,Quaternion,Euler
    from scripts.rodman import visual_contract as V
    from scripts.rodman.author_kit import assets,action_record,digest,curves,sample
    from scripts.rodman.kit_pose import apply,solve
    from scripts.rodman.kit_pose_v3 import guide_from_idle
    from scripts.rodman.tilt_data import TILTS,changed,weight
    from scripts.blitz_humanoid.profile import load_profile
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    from scripts.blitz_humanoid.export_animation import export_action
    result=dict(pass_all=False,installed=False,source_only=True)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        package=ROOT/'extra_characters/Rodman';visual,_=V.guard(package);before=V.inventory(package)
        reference=read(a.reference);qualified=read(capture/'visual-qualification.json');build=read(capture/'build.json');plan=read(a.plan)
        if sha(a.plan)!=PLAN or plan['source_sha256']!=V.SOURCE or plan['tilt_data_sha256']!=sha(ROOT/'scripts/rodman/tilt_data.py')or plan['native_metadata_sha256']!=REFERENCE:raise ValueError('Exact qualified63 original four-tilt source design plan required')
        if sha(a.reference)!=REFERENCE or not reference['pass_all']or reference['CPU_executed']or reference['all63_RAW']!=before or reference['source_sha256']!=V.SOURCE:raise ValueError('Actual current63 native metadata contract required; it is not CPU dispatch evidence')
        if sha(capture/'visual-qualification.json')!=QUALIFICATION or not qualified['all_gates_passed']or before!=qualified['raw_captured_inputs']or before!=V.inventory(capture/'source-inputs')or before!=build['source63_RAW']:raise ValueError('Exact qualified photographic63 subject required')
        if (sha(build['rom']),sha(build['symbols']))!=(qualified['rom_sha256'],qualified['symbols_sha256']):raise ValueError('Actual qualified capture bytes changed')
        profile=load_profile(package/'profile.json');source=package/'rodman.blend';bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];old={x.name:digest(action_record(x))for x in bpy.data.actions};before_assets=digest(assets(rig))
        if len(old)!=21 or old!=reference['all21_reference_Actions']or before_assets!=visual['evidence']['source_asset_sha256']:raise ValueError('Actual21 reference Actions and qualified photographic assets required')
        bindings=read(package/'animation_sources.json')['bindings']
        def preserved():
            if digest(assets(rig))!=before_assets or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('Old21 Action/source mesh/UV/skin/pixels/rig changed')
            for slot,row in bindings.items():
                data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
                if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('An original12 native source clip changed: '+slot)
        preserved();idle_name=bindings['IDLE']['action'];idle=sample(rig,bpy.data.actions[idle_name],0);guide=guide_from_idle(rig,idle,profile)
        names={j['name']:j['index']for j in profile['joints']};reports={};construction=[]
        def pose(slot,tick):
            apply(rig,idle);row=TILTS[slot];w=weight(slot,tick);details=[]
            if w:
                for side in row['sides']:
                    upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in ('upper_arm','forearm','hand')]
                    a=(lower.bone.head_local-upper.bone.head_local).length;b=(hand.bone.head_local-lower.bone.head_local).length
                    direction=Vector(row['aim'])
                    if side=='L':direction.x=-direction.x
                    desired=direction.normalized()*(a+b)*.88
                    target=upper.head+guide['arms'][side]['offset'].lerp(desired,w)
                    details.append(solve(rig,side,target,Quaternion(),guide['arms'][side]))
            if any(max(abs(b.matrix_basis[r][c]-idle[b.name][r][c])for r in range(4)for c in range(4))>2e-5 for b in rig.pose.bones if b.name not in changed(slot)):raise ValueError('New source tilt moved corrected Idle feet/body/hand/compatibility bases')
            return details
        def refine(action,slot,binary):
            row=TILTS[slot];domain=changed(slot);C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();joints=profile['joints'];bind=runtime_world_matrices(profile)
            rest=[rig.data.bones[j['name']].matrix_local.copy()for j in joints];inverse=[m.inverted()for m in rest]
            def world(i):return C@rig.pose.bones[joints[i]['name']].matrix@inverse[i]@Ci@bind[i]
            integers={t:sample(rig,action,t)for t in range(row['duration']+1)};angles={n:[]for n in domain}
            for tick in integers:
                sample(rig,action,tick)
                for name in domain:
                    i=names[name];parent=joints[i]['parent'];local=world(parent).inverted()@world(i);previous=angles[name][-1]if angles[name]else None
                    angles[name].append((local.to_euler('XYZ')if previous is None else local.to_euler('XYZ',previous)).copy())
            pending=[]
            for quarter in range(1,row['duration']*4):
                if quarter%4==0:continue
                tick=quarter/4;left=math.floor(tick);f=tick-left;sample(rig,action,tick);desired={};values={}
                for j in joints:
                    i=j['index'];name=j['name'];parent=j['parent']
                    if name in domain:
                        e=[(1-f)*a+f*b for a,b in zip(angles[name][left],angles[name][left+1])]
                        local=Matrix.LocRotScale(j['bind_local']['translation'],Euler(e,'XYZ').to_quaternion(),j['bind_local']['scale']);desired[i]=desired[parent]@local
                        bone=rig.pose.bones[name];bone.matrix=Ci@desired[i]@bind[i].inverted()@C@rest[i];bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
                        values[name]=list(bone.matrix_basis.to_euler('XYZ',integers[left][name].to_euler('XYZ')))
                    else:desired[i]=world(i)
                pending.append((tick,values))
            rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];all_curves={(c.data_path,c.array_index):c for c in curves(action)}
            for tick,values in pending:
                for name,vector in values.items():
                    for axis,value in enumerate(vector):all_curves[(f'pose.bones["{name}"].rotation_euler',axis)].keyframe_points.insert(tick,value,options={'FAST'}).interpolation='LINEAR'
            for curve in all_curves.values():curve.update()
            action.update_tag();maximum=0.
            for tick,expected in integers.items():
                actual=sample(rig,action,tick);maximum=max(maximum,max(abs(actual[n][r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4)))
            if maximum>2e-5 or export_action(profile,rig,action,loop=False)[0]!=binary:raise ValueError('New-arm-only quarter interpolation changed integer poses/native BIN')
            return dict(actual_new_source_joint_domain=sorted(domain),inserted_quarter_poses=len(pending),maximum_integer_basis_error=maximum,new_native_BIN_exact=True,old_reference_Actions_not_touched=True)
        for slot,row in TILTS.items():
            if row['action']in bpy.data.actions:raise ValueError('Never overwrite an existing source take')
            poses=[]
            for tick in range(row['duration']+1):construction.append(dict(slot=slot,tick=tick,arms=pose(slot,tick)));poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True;action['original_design']=row['design'];action['source_basis']='Qualified photographic63 corrected grounded Idle; no extracted game motion'
            rig.animation_data.action=action;previous={}
            for tick,bases in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=bases[b.name]
                for j in profile['joints']:
                    if j['index']in profile['authoring']['immutable_joints']:continue
                    bone=rig.pose.bones[j['name']];bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');previous[bone.name]=bone.rotation_euler.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                    if j['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            for curve in curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for name,tick in row['markers'].items():action.pose_markers.new(name).frame=tick
            binary,report=export_action(profile,rig,action,loop=False);interpolation=refine(action,slot,binary);joins=[]
            for tick in (0,1,row['duration']):
                actual=sample(rig,action,tick);error=max(abs(actual[n][r][c]-m[r][c])for n,m in idle.items()for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('New tilt misses corrected Idle0/1/end join')
                joins.append(dict(tick=tick,maximum_basis_error=error))
            path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(binary)
            reports[slot]=dict(action=action.name,report=report,sha256=sha(path),interpolation=interpolation,corrected_Idle_joins=joins)
        if len(bpy.data.actions)!=25:raise ValueError('Exactly21 original plus4 new editable takes required')
        preserved();candidate=out/'rodman-basketball-tilts.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];preserved()
        for slot,row in reports.items():
            if export_action(profile,rig,bpy.data.actions[row['action']],loop=False)[0]!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved new source/native clip reexport differs')
        if V.inventory(package)!=before or sha(source)!=V.SOURCE:raise ValueError('Source author changed canonical63')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=sha(candidate),qualified63_receipt_sha256=QUALIFICATION,qualified_capture=str(capture),reference_sha256=REFERENCE,plan_sha256=PLAN,
            canonical63_RAW=before,all21_reference_Actions=old,new4_Actions={row['action']:digest(action_record(bpy.data.actions[row['action']]))for row in reports.values()},
            original_source_assets_sha256=before_assets,all12_current_native_BINs_exact=True,new_animation_reports=reports,source_Actions=25,
            source_integer_construction=construction,new_held_ball_or_projectile=False,existing_jab_boxout_rapid_specials_unchanged=True,corrected_Idle_feet_body_hand_bases_preserved=True,
            helper_sha256=sha(__file__),tilt_data_sha256=sha(ROOT/'scripts/rodman/tilt_data.py'),native_metadata_scope='Actual native13 row decode only, not new constructor/dispatch qualification',
            new524_quarter_geometry_soles_shoulders_hurt_full_source_packed_movies_and_native_qualification_pending=True)
        save();print(json.dumps(dict(pass_all=True,source_Actions=25,new_clips=4,canonical63_unchanged=True,installed=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
