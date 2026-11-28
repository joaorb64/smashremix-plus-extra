"""Fresh editable original crouch from measured actual Zangief Idle anatomy.

No inherited rejected root/spine translation import. Preserve all actual old
Actions/nine native reexports/33 package files and acquired source assets.
Author persistence/target proof is separate from strict geometry and visuals.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.crouch_data import CROUCH,validate_reference
from scripts.zangief.crouch_pose import guide_from_idle,pose
from scripts.zangief import crouch_pose as construction
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def plain(v):
    if isinstance(v,(Vector,Quaternion)):return list(v)
    if isinstance(v,Matrix):return[list(r)for r in v]
    if isinstance(v,dict):return{k:plain(x)for k,x in v.items()}
    if isinstance(v,(list,tuple)):return[plain(x)for x in v]
    return v

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--inspection-dir',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--selection',type=Path,required=True);p.add_argument('--selection-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh owned-crouch source attempt required')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False,source_game_motion_imported=False,strict_geometry_and_visual_acceptance=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if sha(a.inspection_dir/'source-inspection.json')!='566f084c1b7aa870bbd69437e1a15c4542e3375ab514d0dddb10d48e8f607ff8':raise ValueError('Exact actually passed saved-source inspection required')
        selection=json.loads(a.selection.read_text(encoding='utf-8'))
        if sha(a.selection)!=a.selection_sha256 or len(a.selection_sha256)!=64 or (selection['selected_depth_m'],selection['selected_outward_ratio'])!=(.04,.7)or not selection['source_visual_choice_only']or selection['saved_source_or_native715_acceptance']:raise ValueError('Exact coordinator-reviewed source-only .04/.7 choice required')
        construction.PELVIS_DIP_M=.04
        measured=json.loads((a.inspection_dir/'source-inspection.json').read_text(encoding='utf-8'));reference=json.loads(a.reference.read_text(encoding='utf-8'));validate_reference(reference)
        if not measured['pass_all']or measured['source_sha256']!=inspect.SOURCE or measured['actual_source_Action_count']!=len(measured['all_actual_Actions']):raise ValueError('Actual passed source inspection/Action count required')
        if sha(a.reference)!='3f1ca09faf933edcd1b08365d6ae77ce2671aa8fa186c69b0a0dd47c58891c88':raise ValueError('Exact own8/160/10 native reference required')
        baseline=measured['canonical33_RAW'];package=inspect.PACKAGE
        if any(sha(package/n)!=h for n,h in baseline.items())or sha(package/'zangief.blend')!=inspect.SOURCE:raise ValueError('Preserve all33 selected canonical inputs')
        bpy.ops.wm.open_mainfile(filepath=str(package/'zangief.blend'),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json')
        old={x.name:inspect.digest(inspect.action_record(x))for x in bpy.data.actions};assets=inspect.digest(inspect.assets(rig))
        if old!=measured['all_actual_Actions']or assets!=measured['all_source_assets_sha256']:raise ValueError('Actual selected persistent source/Actions changed')
        if any(row['action']in old for row in CROUCH.values()):raise ValueError('Do not overwrite a source Action')
        original={}
        def reexport_old():
            for slot,row in measured['all9_source_reexports'].items():
                data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['report']['loop'])
                if data!=(package/'animations'/(slot+'.bin')).read_bytes()or hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('An old native source reexport changed: '+slot)
                original[slot]=row['sha256']
        reexport_old();idle=inspect.sample(rig,bpy.data.actions[measured['all9_source_reexports']['IDLE']['action']],0);guide=guide_from_idle(rig,idle)
        for side,sign in(('L',1),('R',-1)):guide[side]['goal_pole']=Vector((sign*.7,-1,0))
        rows=[];new={};maximum_keyed=0.
        for slot,tuning in CROUCH.items():
            action=bpy.data.actions.new(tuning['action']);action.use_fake_user=True;action['original_design']='Original fixed-link wrestling crouch on the selected CadNav body; not extracted source-game animation'
            poses=[]
            for tick in range(tuning['duration']+1):
                bpy.context.scene.frame_set(tick);detail=pose(rig,idle,guide,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones});rows.append(dict(slot=slot,tick=tick,**detail))
            rig.animation_data.action=action;previous={}
            for tick,values in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=values[b.name]
                for j in profile['joints']:
                    if j['index']in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[j['name']];b.rotation_mode='XYZ';b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ');previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for curve in inspect.curves(action):
                for k in curve.keyframe_points:k.interpolation='LINEAR'
            action.update_tag()
            for tick,expected in enumerate(poses):
                actual=inspect.sample(rig,action,tick);err=max(abs(actual[n][r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4));maximum_keyed=max(maximum_keyed,err)
                if err>2e-5:raise ValueError('Actual keyed crouch differs from solved source: '+str((slot,tick,err)))
            data,report=export_action(profile,rig,action,loop=tuning['loop']);target=out/'animations'/(slot+'.bin');target.parent.mkdir(exist_ok=True);target.write_bytes(data)
            if report['duration_ticks']!=tuning['duration']or report['loop']!=tuning['loop']or report['source_fps']!=60:raise ValueError('New crouch source must retain actual8/160/10 clock/loop')
            new[slot]=dict(action=action.name,report=report,markers=[],sha256=sha(target),native_body_flags_proposed=1)
        wait=inspect.sample(rig,bpy.data.actions[CROUCH['CROUCH_WAIT']['action']],0)
        joins=[]
        for slot,tick,reference_basis in(('CROUCH_DOWN',0,idle),('CROUCH_DOWN',8,wait),('CROUCH_WAIT',160,wait),('CROUCH_UP',0,wait),('CROUCH_UP',10,idle)):
            sample=inspect.sample(rig,bpy.data.actions[CROUCH[slot]['action']],tick);error=max(abs(sample[n][r][c]-m[r][c])for n,m in reference_basis.items()for r in range(4)for c in range(4))
            if error>2e-5:raise ValueError('Owned Idle/crouch source endpoint does not join exactly')
            joins.append(dict(slot=slot,tick=tick,basis_error=error))
        if inspect.digest(inspect.assets(rig))!=assets or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('Owned crouch changed old persistent assets/Actions')
        destination=out/'zangief-crouch.blend';bpy.context.preferences.filepaths.save_version=0;bpy.context.scene.render.fps=60;bpy.ops.wm.save_as_mainfile(filepath=str(destination),relative_remap=False)
        saved_sha=sha(destination);bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        if inspect.digest(inspect.assets(rig))!=assets or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('Saved source changed the selected assets or old Actions')
        reexport_old()
        for slot,row in new.items():
            data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=CROUCH[slot]['loop'])
            if data!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved new crouch source/native reexport changed')
        if any(sha(package/n)!=h for n,h in baseline.items())or sha(destination)!=saved_sha:raise ValueError('Source study changed canonical inputs or saved source')
        result.update(pass_all=True,schema='zangief-owned-crouch-author-v2',selected_source_construction_sha256=sha(a.selection),selected_source_depth_m=.04,selected_source_outward_ratio=.7,previous_source_geometry_rejected=True,source_sha256=inspect.SOURCE,candidate=str(destination),candidate_sha256=saved_sha,actual_old_Action_count=len(old),actual_new_Action_count=len(bpy.data.actions),preserved_actions=old,new_actions={row['action']:inspect.digest(inspect.action_record(bpy.data.actions[row['action']]))for row in new.values()},all_old_source_assets_sha256=assets,canonical33_RAW=baseline,preserved9_native=original,new_animation_reports=new,actual_inspection_sha256=sha(a.inspection_dir/'source-inspection.json'),native_reference_sha256=sha(a.reference),guide=plain(guide),source_rows=rows,source_joins=joins,maximum_keyed_matrix_error=maximum_keyed,owned_crouch_endpoint_basis={n:[list(r)for r in m]for n,m in wait.items()},save_reload_and_old9_new3_reexports_passed=True,helper_sha256=sha(__file__),live_gameplay_verified=False,boundaries=['Author persistence/fixed-link target proof only; actual source/native strict715-quarter geometry/whole-floor/hurt and timed visual gates remain','Original selected CadNav mesh/four skins/native rig/profile/all measured old Actions/nine native clips preserved','No rejected inherited crouch root/spine translations, new physics, native gameplay, source-game motion or audio authenticity claim'])
        save();print(json.dumps({k:result[k]for k in('pass_all','candidate_sha256','actual_old_Action_count','actual_new_Action_count','maximum_keyed_matrix_error')}))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
