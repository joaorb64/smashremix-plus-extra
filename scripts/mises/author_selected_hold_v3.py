"""One unbound scholarly selected-menu gesture; fresh source copy only."""
import argparse
import json
import math
import os
import sys
import traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises.selected_hold_data_v2 import *
from scripts.mises.taunt_scene_v1 import actions,assets
from scripts.mises.selected_hold_scene_v2 import SourceScene
from scripts.mises.taunt_scene_v1 import curves
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def pose_copy(rig):return{b.name:b.matrix_basis.copy()for b in rig.pose.bones}
def apply(rig,pose):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=pose[b.name]
    bpy.context.view_layer.update()
def blend(a,b,t):
    out={}
    for name in a:
        x,q,s=a[name].decompose();y,r,v=b[name].decompose()
        out[name]=Matrix.LocRotScale(x.lerp(y,t),q.slerp(r,t),s.lerp(v,t))
    return out
def smooth(t):return t*t*t*(t*(t*6-15)+10)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-source-only-selected-menu-hold-author-v2',pass_all=False,installed=False,unbound_source_only=True,
        native_gameplay_or_menu_binding=False,historical_fighting_style_claim=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        raw,current,record=baseline();bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE/'mises.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before_assets=assets();old=actions()
        need(len(old)==25 and set(old)==set(record['preserved24_actions'])|{'MISES_DTILT_CROUCH'}
             and ACTION not in old,'Exact normal-source25; selected menu Action must be new')
        need(all(old[n]['curve_fingerprint']==h for n,h in record['preserved24_actions'].items())
            and before_assets['core']==record['preserved_assets'],'Accepted source25 assets/24 references changed')
        need(scene.render.fps==60 and scene.render.fps_base==1.
            and all(b.rotation_mode=='XYZ'for b in rig.pose.bones),'Saved60/1 and original XYZ modes required')
        state=(rig.animation_data.action,rig.animation_data.action_slot,scene.frame_current,scene.frame_subframe,pose_copy(rig))
        subject=SourceScene();protected=subject.reexport17()
        subject.select('MISES_IDLE');scene.frame_set(0);bpy.context.view_layer.update();idle=pose_copy(rig)
        right=(rig.pose.bones['upper_arm.R'].head-rig.pose.bones['upper_arm.L'].head).normalized()
        up=(subject.a.inverted().to_3x3()@Vector((0,1,0))).normalized()
        forward=right.cross(up).normalized()
        guide=dict(source_right=list(right),source_up=list(up),source_forward=list(forward),
            actual_left_book_grip_and_root_unchanged=True,
            authored_choice='Small free-arm acknowledgement, head inclination/book glance, then exact Idle0 hold; no historical performance or martial claim')
        poses=[];knots=[(0,0.),(12,0.),(36,1.),(62,1.),(100,.25),(114,0.),(120,0.)]
        for tick in range(DURATION+1):
            weight=0.
            for (a0,w0),(a1,w1) in zip(knots,knots[1:]):
                if tick<=a1:
                    weight=w0+(w1-w0)*smooth((tick-a0)/(a1-a0));break
            apply(rig,idle)
            # Explicit original body posing in the actor's own measured axes.
            # The closed hand follows the free-arm chain; no finger articulation.
            for name,axis,angle in (('neck',right,.018),('head',right,.040),
                                    ('head',up,-.045),('upper_arm.R',right,-.08),
                                    ('forearm.R',up,-.10)):
                bone=rig.pose.bones[name]
                q=Quaternion(axis,angle*weight)@bone.matrix.to_quaternion()
                bone.matrix=Matrix.LocRotScale(bone.head,q,(1,1,1))
                bone.location=idle[name].to_translation();bpy.context.view_layer.update()
            if tick in(0,DURATION)or tick>=114:apply(rig,idle)
            pose=pose_copy(rig)
            need(max(abs(pose[n][r][c]-idle[n][r][c])for n in idle if n not in ALLOWED for r in range(4)for c in range(4))<=2e-5,
                 'Selected-menu posing changed root/legs/hands/left book basis')
            poses.append(pose)
        action=bpy.data.actions.new(ACTION);action.use_fake_user=True
        action['source_only_original_design']='Original scholarly nod/free-arm acknowledgement; existing hand/book, no historical performance claim'
        action['gameplay_slot_assigned']=False;rig.animation_data.action=action;previous={}
        for tick,pose in enumerate(poses):
            scene.frame_set(tick)
            for j in subject.profile['joints']:
                b=rig.pose.bones[j['name']];loc,q,scale=pose[b.name].decompose()
                e=q.to_euler('XYZ',previous[b.name])if b.name in previous else q.to_euler('XYZ');previous[b.name]=e.copy()
                b.rotation_euler=e;b.scale=scale
                if j['index']in subject.profile['authoring']['translation_joints']:
                    b.location=loc;b.keyframe_insert('location',frame=tick,group=b.name)
                b.keyframe_insert('rotation_euler',frame=tick,group=b.name);b.keyframe_insert('scale',frame=tick,group=b.name)
        for c in curves(action):
            for k in c.keyframe_points:k.interpolation='LINEAR'
        for name,tick in MARKERS.items():action.pose_markers.new(name).frame=tick
        action.update_tag();max_keyed=0.
        for tick,pose in enumerate(poses):
            subject.select(ACTION);scene.frame_set(tick);bpy.context.view_layer.update()
            err=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in pose.items()for r in range(4)for c in range(4))
            max_keyed=max(max_keyed,err);need(err<=2e-5,'Keyed/evaluated selected-menu matrix mismatch')
        binary,report,values,linear=subject.cubic_packet(ACTION)
        need(report['duration_ticks']==DURATION and report['source_fps']==60 and not report['loop'],'Exact finite120/60Hz required')
        idle_tracks=decode_tracks((TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
        for tick in(0,DURATION):
            need(all(np.array_equal(values[tick*4,j],unpack_pose(idle_tracks[j].sample(0)))for j in range(26)),
                 'All26 native-format endpoint channels must equal actual owned Idle0')
        for q in range(114*4,DURATION*4+1):
            need(all(np.array_equal(values[q,j],unpack_pose(idle_tracks[j].sample(0)))for j in range(26)),
                 'All25 final-six-tick quarter poses must hold exact native-format Idle0')
        (out/'animations').mkdir();(out/'animations'/(SLOT+'.bin')).write_bytes(binary)
        apply(rig,state[4]);rig.animation_data.action=state[0];rig.animation_data.action_slot=state[1]
        scene.frame_set(state[2],subframe=state[3]);bpy.context.view_layer.update()
        need(assets()==before_assets and all(actions()[n]==v for n,v in old.items()),'Original25 Actions/assets changed')
        candidate=out/'mises-selected-menu-study.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);saved=sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        need(len(bpy.data.actions)==26 and assets()==before_assets and all(actions()[n]==v for n,v in old.items())
            and scene.render.fps==60 and scene.render.fps_base==1.,'Saved source26 must preserve original25/assets/60Hz')
        again=SourceScene();need(again.reexport17()==protected,'Saved protected17 CUBIC/native clips changed')
        repeated,_,_,_=again.cubic_packet(ACTION);need(repeated==binary,'Saved selected-menu native-format copy differs')
        need(again.last_selected_hold==subject.last_selected_hold,'Saved selected-only source/writer policy changed')
        need(sha(candidate)==saved and baseline()[0]==raw,'Source candidate or protected canonical/prospective inputs changed')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=saved,baseline_source25_sha256=SOURCE_SHA,
            accepted_source_export_sha256=EXPORT_SHA,protected41_RAW=raw,canonical27_RAW=current,
            original_Actions=25,total_Actions=26,preserved25_actions=old,preserved_assets=before_assets,
            new_action=actions()[ACTION],original17_native_SHA256=protected,guide=guide,
            idle_basis={n:[list(r)for r in m]for n,m in idle.items()},maximum_keyed_basis_error=max_keyed,
            animation_report=dict(action=ACTION,duration=DURATION,source_fps=60,loop=False,markers=MARKERS,
                native_format_sha256=sha(out/'animations'/(SLOT+'.bin')),fixed_all_integer_channels=True,
                quarter_recipe='Selected-only verified source Idle0 hold114..120 uses zero endpoint rates; unchanged source17 fitter elsewhere'),
            saved_readback_passed=True,selected_hold_export_policy=subject.last_selected_hold,
            saved_readback_export_policy=again.last_selected_hold,final6tick_held_quarters=25,helper_sha256=sha(__file__),geometry_or_visual_acceptance=False,
            boundaries=['One original unbound quiet gesture, no voice, new prop, attack, physics or historical-style claim',
                'Every25 reference Action and original17 packet remains exact; only source copy gains one editable Action',
                'Original rounded hand/book geometry and left grip retained; no cloth/finger simulation'])
        save();print(json.dumps(dict(pass_all=True,total_Actions=26,unbound_clips=1)),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
