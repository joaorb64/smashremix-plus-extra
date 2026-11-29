"""Source25 -> separate source32/24packets; no ground runtime binding."""
import argparse,json,math,os,sys,traceback
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises.ground_study_data_v1 import *
from scripts.mises.ground_study_scene_v1 import GroundScene,actions,assets,curves
from scripts.mises.ground_study_pose_v1 import measured_guide,pose,trajectory
from scripts.mises.pose import copy_pose,apply_pose
from mathutils import Quaternion

def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease only')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    r=dict(schema='mises-original-ground7-source32-v1',pass_all=False,installed=False,clips={})
    def save():(out/'authoring.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        raw,current,record=baseline();inv=read(INVENTORY)
        need(sha(INVENTORY)==INVENTORY_SHA and inv['source25_has_no_owned_ground7']and inv['source25_has_owned_crouch3']and not inv['native_code_executed'],
             'Actual own ground headers/source ledger; do not duplicate crouch')
        durations={x['slot']:x['parser_duration']for x in inv['rows']}
        need(all(durations[k]==s['duration']for k,s in STUDY.items()),'Original inherited header durations are explicit first-pass source defaults')
        bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE/'mises.blend'),load_ui=False)
        old=actions();before=assets();subject=GroundScene();rig,scene=subject.rig,subject.scene
        need(len(old)==25 and set(old)==set(record['preserved24_actions'])|{'MISES_DTILT_CROUCH'}and
             before['core']==record['preserved_assets']and all(s['action']not in old for s in STUDY.values()),'Exact original source25/assets; append only')
        need(scene.render.fps==60 and scene.render.fps_base==1.,'Actual source60/1, never renderer-only retime')
        state=(rig.animation_data.action,rig.animation_data.action_slot,scene.frame_current,scene.frame_subframe,copy_pose(rig))
        protected=subject.reexport17();subject.select('MISES_IDLE');scene.frame_set(0);bpy.context.view_layer.update()
        idle=copy_pose(rig);idle_channels={b.name:(b.rotation_euler.copy(),b.location.copy(),b.scale.copy())for b in rig.pose.bones}
        guide=measured_guide(subject,idle)
        need((guide['sourceBook_object'],guide['sourceBook_owner'],guide['sourceBook_game'])==('MisesVisualBook',6,10),
             'Actual48-face held book rigid ownership, never assumed hand naming')
        binaries={}
        for slot,spec in STUDY.items():
            rig.animation_data.action=None;poses=[]
            for q in range(spec['duration']*4+1):
                scene.frame_set(q//4,subframe=(q%4)/4);solved,targets=pose(subject,idle,guide,slot,q/4)
                need(max(abs(solved[n][i][j]-idle[n][i][j])for n in idle if n not in ALLOWED for i in range(4)for j in range(4))<=2e-5,
                     'Original root/compatibility/left book chain/nonowned source bases changed')
                poses.append(solved)
            need(all(max(abs(poses[q][n][i][j]-idle[n][i][j])for n in idle for i in range(4)for j in range(4))<=2e-5
                     for q in(0,len(poses)-1)),'Exact first/final source Idle0 joins required')
            action=bpy.data.actions.new(spec['action']);action.use_fake_user=True
            action['original_ground_study_unbound']=True;action['gameplay_velocity_or_facing_change']=False
            rig.animation_data.action=action;previous={}
            for q,solved in enumerate(poses):
                tick=q/4;scene.frame_set(q//4,subframe=(q%4)/4);neutral=trajectory(guide,slot,tick)['neutral']
                for joint in subject.profile['joints']:
                    b=rig.pose.bones[joint['name']];e0,l0,s0=idle_channels[b.name]
                    if neutral or b.name not in ALLOWED:
                        b.rotation_euler=e0;b.location=l0;b.scale=s0
                    else:
                        loc,quat,scale=solved[b.name].decompose()
                        b.rotation_euler=quat.to_euler('XYZ',previous[b.name])if b.name in previous else quat.to_euler('XYZ')
                        b.scale=scale;b.location=loc if joint['index']==1 else l0
                    previous[b.name]=b.rotation_euler.copy()
                    b.keyframe_insert('rotation_euler',frame=tick,group=b.name);b.keyframe_insert('scale',frame=tick,group=b.name)
                    if joint['index']in subject.profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for curve in curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            action.pose_markers.new('SOURCE_START_IDLE').frame=0
            action.pose_markers.new('SOURCE_LOOP'if spec['loop']else'SOURCE_FINITE_IDLE').frame=spec['duration']
            if not spec['loop']:action.pose_markers.new('SOURCE_HELD_IDLE').frame=spec['move_end']
            maximum_target=0.;maximum_rotation=0.
            subject.select(action.name)
            for q in range(len(poses)):
                scene.frame_set(q//4,subframe=(q%4)/4);bpy.context.view_layer.update();target=trajectory(guide,slot,q/4)
                for side in'LR':
                    foot=rig.pose.bones['foot.'+side]
                    maximum_target=max(maximum_target,(foot.head-target['feet'][side]).length)
                    old_rotation=Quaternion(guide['foot_rotations'][side]).to_matrix()
                    maximum_rotation=max(maximum_rotation,max(abs(foot.matrix.to_3x3()[i][j]-old_rotation[i][j])for i in range(3)for j in range(3)))
            need(maximum_target<=2e-5 and maximum_rotation<=2e-5,'Saved-key quarter feet must retain actual targets/orientation')
            binary,report,values,_=subject.ground_packet(action.name);binaries[slot]=binary
            r['clips'][slot]=dict(spec=spec,report=report,new_action=actions()[action.name],packet_sha256=__import__('hashlib').sha256(binary).hexdigest(),
                maximum_source_quarter_foot_target_error=maximum_target,maximum_source_quarter_foot_rotation_error=maximum_rotation)
        apply_pose(rig,state[4]);rig.animation_data.action=state[0];rig.animation_data.action_slot=state[1]
        scene.frame_set(state[2],subframe=state[3]);bpy.context.view_layer.update()
        need(assets()==before and all(actions()[n]==v for n,v in old.items()),'Original25/assets changed')
        (out/'animations').mkdir()
        for slot in protected:(out/'animations'/(slot+'.bin')).write_bytes((TEMPLATE/'animations'/(slot+'.bin')).read_bytes())
        for slot,binary in binaries.items():(out/'animations'/(slot+'.bin')).write_bytes(binary)
        candidate=out/'mises-ground-study.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        need(len(bpy.data.actions)==32 and assets()==before and all(actions()[n]==v for n,v in old.items())and
             bpy.context.scene.render.fps==60 and bpy.context.scene.render.fps_base==1.,'Actual saved source32 preserves all old25/assets/60Hz')
        again=GroundScene();need(again.reexport17()==protected,'All saved source17 old packets exactly reproduce')
        for slot,spec in STUDY.items():
            binary,_,_,_=again.ground_packet(spec['action'])
            need(binary==binaries[slot]and actions()[spec['action']]==r['clips'][slot]['new_action'],'Saved new7 Action/packet readback exact')
        need(baseline()[0]==raw,'Original staged41/current27 changed')
        r.update(pass_all=True,candidate=str(candidate),candidate_sha256=sha(candidate),saved_readback_passed=True,
            original_Actions=25,total_Actions=32,preserved25_actions=old,preserved_assets=before,
            original17_native_SHA256=protected,protected41_RAW=raw,canonical27_RAW=current,
            actual_book=record['actual_book'],inventory_sha256=sha(INVENTORY),guide=guide,
            idle_basis={n:[list(x)for x in m]for n,m in idle.items()},source_fps=60,source_fps_base=1.,
            actor_root_TransN_physics_stats_and_runtime_unmodified=True,
            source32_branch_not_menu29_or_presentation33_merge=True,native_or_visual_or_gameplay_accepted=False,helper_sha256=sha(__file__))
        save();print(json.dumps(dict(pass_all=True,Actions=32,native_packets=24)),flush=True)
    except BaseException:
        r['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(r['exception'],encoding='utf-8');raise

if __name__=='__main__':main()
