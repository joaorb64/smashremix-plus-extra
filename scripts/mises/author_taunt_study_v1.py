"""One original quiet lapel-smoothing take; fresh unbound source copy only."""
import argparse
import json
import math
import os
import sys
import traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises.taunt_study_data_v1 import *
from scripts.mises.taunt_scene_v1 import SourceScene,actions,assets,curves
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


def lapel_guide(rig):
    body=bpy.data.objects['MisesOriginalSuitedFigure'];graph=bpy.context.evaluated_depsgraph_get()
    obj=body.evaluated_get(graph);mesh=obj.to_mesh();sign=1 if rig.pose.bones['upper_arm.R'].head.x>0 else -1
    try:
        ids=sorted({i for p in mesh.polygons if body.data.materials[p.material_index].name=='Lapels'
                    and sum(mesh.vertices[i].co.x for i in p.vertices)/len(p.vertices)*sign>0 for i in p.vertices})
        need(bool(ids),'Actual right-lapel source vertices are required, not an invented mesh target')
        center=sum((obj.matrix_world@mesh.vertices[i].co for i in ids),Vector())/len(ids)
    finally:obj.to_mesh_clear()
    return center,dict(source_object=body.name,source_lapel_vertex_ids=ids,source_evaluated_lapel_center_m=list(center),
        authored_front_clearance_m=.075,authored_brush_distance_m=.045,
        control_pole='Outward anatomical shoulder axis; original reversible posing choice, not a measured Idle elbow pole',
        left_book_and_fingers_not_reauthored=True)


def target_pose(rig,idle,target):
    apply(rig,idle);u,l,h=[rig.pose.bones[n+'.R']for n in('upper_arm','forearm','hand')]
    start,elbow,wrist=u.head.copy(),l.head.copy(),h.head.copy();a=(elbow-start).length;b=(wrist-elbow).length
    uq,lq,hq=[bone.matrix.to_quaternion()for bone in(u,l,h)]
    upper_direction=(elbow-start).normalized();lower_direction=(wrist-elbow).normalized()
    delta=target-start;distance=delta.length
    need(abs(a-b)+1e-6<distance<a+b-1e-6,'Lapel target exceeds actual source links; no reach clamp')
    axis=delta.normalized();pole=Vector((1 if start.x>0 else -1,0,0));pole-=axis*pole.dot(axis)
    need(pole.length>1e-6,'Declared anatomical pole is degenerate; no fallback')
    along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0.,a*a-along*along))
    elbow_target=start+axis*along+pole.normalized()*height
    for bone,tip,direction,q in((u,elbow_target,upper_direction,uq),(l,target,lower_direction,lq)):
        orientation=direction.rotation_difference((tip-bone.head).normalized())@q
        bone.matrix=Matrix.LocRotScale(bone.head,orientation,(1,1,1));bone.location=idle[bone.name].to_translation()
        bpy.context.view_layer.update()
    h.matrix=Matrix.LocRotScale(h.head,hq,(1,1,1));h.location=idle[h.name].to_translation();bpy.context.view_layer.update()
    need((h.head-target).length<=.00005 and max(abs((l.head-u.head).length-a),abs((h.head-l.head).length-b))<=.00002,
         'Actual hand/rigid-link source construction differs')
    return pose_copy(rig)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-source-only-lapel-author-v1',pass_all=False,installed=False,unbound_source_only=True,
        native_gameplay_or_Taunt_binding=False,historical_fighting_style_claim=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        raw,current,record=baseline();bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE/'mises.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;before_assets=assets();old=actions()
        need(len(old)==25 and set(old)==set(record['preserved24_actions'])|{'MISES_DTILT_CROUCH'}
             and not any('TAUNT'in n.upper()for n in old),'Actual source25 has no existing owned taunt')
        need(all(old[n]['curve_fingerprint']==h for n,h in record['preserved24_actions'].items())
            and before_assets['core']==record['preserved_assets'],'Accepted source25 assets/24 references changed')
        need(scene.render.fps==60 and scene.render.fps_base==1.
            and all(b.rotation_mode=='XYZ'for b in rig.pose.bones),'Saved60/1 and original XYZ modes required')
        state=(rig.animation_data.action,rig.animation_data.action_slot,scene.frame_current,scene.frame_subframe,pose_copy(rig))
        subject=SourceScene();protected=subject.reexport17()
        subject.select('MISES_IDLE');scene.frame_set(0);bpy.context.view_layer.update();idle=pose_copy(rig)
        center,guide=lapel_guide(rig);front=center+Vector((0,-.075,.015))
        near=target_pose(rig,idle,front);lower=target_pose(rig,idle,front+Vector((0,0,-.045)))
        poses=[];knots=[(0,idle),(10,idle),(30,near),(50,lower),(62,near),(90,idle)]
        for tick in range(DURATION+1):
            for(a0,p0),(a1,p1)in zip(knots,knots[1:]):
                if tick<=a1:
                    pose=blend(p0,p1,smooth((tick-a0)/(a1-a0)));break
            if tick in(0,DURATION):pose={n:m.copy()for n,m in idle.items()}
            apply(rig,pose)
            need(max(abs(pose[n][r][c]-idle[n][r][c])for n in idle if n not in ALLOWED for r in range(4)for c in range(4))<=2e-5,
                 'Hands-only taunt changed torso/root/legs/left book chain')
            poses.append(pose_copy(rig))
        action=bpy.data.actions.new(ACTION);action.use_fake_user=True
        action['source_only_original_design']='Quiet coat/lapel smoothing gesture; existing rounded hands, no articulated pinch'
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
            max_keyed=max(max_keyed,err);need(err<=2e-5,'Keyed/evaluated taunt matrix mismatch')
        binary,report,values,linear=subject.cubic_packet(ACTION)
        need(report['duration_ticks']==DURATION and report['source_fps']==60 and not report['loop'],'Exact finite90/60Hz required')
        idle_tracks=decode_tracks((TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
        for tick in(0,DURATION):
            need(all(np.array_equal(values[tick*4,j],unpack_pose(idle_tracks[j].sample(0)))for j in range(26)),
                 'All26 native-format endpoint channels must equal actual owned Idle0')
        (out/'animations').mkdir();(out/'animations'/(SLOT+'.bin')).write_bytes(binary)
        apply(rig,state[4]);rig.animation_data.action=state[0];rig.animation_data.action_slot=state[1]
        scene.frame_set(state[2],subframe=state[3]);bpy.context.view_layer.update()
        need(assets()==before_assets and all(actions()[n]==v for n,v in old.items()),'Original25 Actions/assets changed')
        candidate=out/'mises-lapel-study.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);saved=sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        need(len(bpy.data.actions)==26 and assets()==before_assets and all(actions()[n]==v for n,v in old.items())
            and scene.render.fps==60 and scene.render.fps_base==1.,'Saved source26 must preserve original25/assets/60Hz')
        again=SourceScene();need(again.reexport17()==protected,'Saved protected17 CUBIC/native clips changed')
        repeated,_,_,_=again.cubic_packet(ACTION);need(repeated==binary,'Saved taunt native-format copy differs')
        need(sha(candidate)==saved and baseline()[0]==raw,'Source candidate or protected canonical/prospective inputs changed')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=saved,baseline_source25_sha256=SOURCE_SHA,
            accepted_source_export_sha256=EXPORT_SHA,protected41_RAW=raw,canonical27_RAW=current,
            original_Actions=25,total_Actions=26,preserved25_actions=old,preserved_assets=before_assets,
            new_action=actions()[ACTION],original17_native_SHA256=protected,guide=guide,
            idle_basis={n:[list(r)for r in m]for n,m in idle.items()},maximum_keyed_basis_error=max_keyed,
            animation_report=dict(action=ACTION,duration=DURATION,source_fps=60,loop=False,markers=MARKERS,
                native_format_sha256=sha(out/'animations'/(SLOT+'.bin')),fixed_all_integer_channels=True,
                quarter_recipe='Exact existing source17 per-tick CUBIC fitter; no shared codec change'),
            saved_readback_passed=True,helper_sha256=sha(__file__),geometry_or_visual_acceptance=False,
            boundaries=['One original unbound quiet gesture, no voice, new prop, attack, physics or historical-style claim',
                'Every25 reference Action and original17 packet remains exact; only source copy gains one editable Action',
                'Rounded hand geometry retained; lapel approach is not an articulated cloth/finger simulation'])
        save();print(json.dumps(dict(pass_all=True,total_Actions=26,unbound_clips=1)),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
