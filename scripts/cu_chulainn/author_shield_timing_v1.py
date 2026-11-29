"""Append two exact 2x-time shield takes in a fresh ignored source31 copy."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as I
from scripts.cu_chulainn import shield_timing_data_v1 as D
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves


def assigned(rig,action,idle,tick):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=idle[b.name]
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
    return {b.name:dict(basis=[list(r) for r in b.matrix_basis],pose=[list(r) for r in b.matrix])
            for b in rig.pose.bones}


def normalized_record(action,reference):
    got=I.action_record(action);expected=I.action_record(reference)
    if got['properties']!={**expected['properties'],'shield_timing_scale':D.TIME_SCALE,
        'shield_timing_reference':reference.name,'shield_timing_unbound_proposal':True}:return False
    got['name']=expected['name'];got['properties']=expected['properties']
    got['frame_range']=[v/D.TIME_SCALE for v in got['frame_range']]
    got['markers']=[[name,t/D.TIME_SCALE]for name,t in got['markers']]
    for curve in got['curves']:
        for key in curve[3]:
            for coordinate in key[:3]:coordinate[0]/=D.TIME_SCALE
    return got==expected


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='cu-shield-exact-normalized-timing-source31-v1',pass_all=False,installed=False,
                no_gameplay_binding_or_physics_choice=True,strict_geometry_or_visual_acceptance=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        parent=D.parent();bpy.ops.wm.open_mainfile(filepath=parent['candidate'],load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;profile=load_profile(D.PACKAGE/'profile.json')
        bindings=D.read(D.PACKAGE/'animation_sources.json');protected={**parent['old27_actions'],**parent['new2_actions']}
        D.need(len(bpy.data.actions)==29 and scene.render.fps==60 and scene.render.fps_base==1.
               and {x.name:I.digest(I.action_record(x))for x in bpy.data.actions}==protected
               and I.digest(I.assets())==parent['source_assets_sha256'],'Actual unchanged source29/60Hz/assets required')
        state=dict(action_name=rig.animation_data.action.name if rig.animation_data.action else None,
                   slot_identifier=rig.animation_data.action_slot.identifier if rig.animation_data.action_slot else None,
                   frame=(scene.frame_current,scene.frame_subframe),basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones})
        flags={kind:{x.name:x.use_fake_user for x in getattr(bpy.data,kind)}
               for kind in('objects','meshes','armatures','materials','images','actions')}
        scene_props={k:I.plain(scene[k])for k in scene.keys()};idle={n:Matrix(m)for n,m in parent['idle_basis'].items()}
        def restore():
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=state['basis'][b.name]
            action=bpy.data.actions[state['action_name']] if state['action_name']is not None else None
            rig.animation_data.action=action
            if action is not None:
                slots=[s for s in action.slots if s.identifier==state['slot_identifier']]
                D.need(len(slots)==1,'Original active Action slot identity changed')
                rig.animation_data.action_slot=slots[0]
            scene.frame_set(state['frame'][0],subframe=state['frame'][1]);bpy.context.view_layer.update()
        def protect_packets():
            for slot,row in bindings.items():
                raw=(D.PACKAGE/'animations'/(slot+'.bin')).read_bytes()
                got,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
                D.need(got==raw and D.sha(D.PACKAGE/'animations'/(slot+'.bin'))==parent['original16_native_SHA256'][slot],
                       'Protected original16 source/BIN changed: '+slot)
            for slot,row in D.ORIGINAL.items():
                raw=(D.PARENT/'animations'/(slot+'.bin')).read_bytes()
                got,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
                D.need(got==raw and D.sha(D.PARENT/'animations'/(slot+'.bin'))==parent['new_animation_reports'][slot]['sha256'],
                       'Preserve both negative36/44 packets and their source: '+slot)
        protect_packets()
        for slot,row in D.STUDY.items():
            D.need(row['action']not in bpy.data.actions,'Never overwrite a source Action')
            ref=bpy.data.actions[row['reference_action']];action=ref.copy();action.name=row['action'];action.use_fake_user=True
            action['shield_timing_scale']=D.TIME_SCALE;action['shield_timing_reference']=ref.name
            action['shield_timing_unbound_proposal']=True
            originals={ (c.data_path,c.array_index):c for c in _curves(ref)}
            for curve in _curves(action):
                reference=originals[curve.data_path,curve.array_index]
                D.need(len(curve.keyframe_points)==len(reference.keyframe_points)
                       and all(k.interpolation=='LINEAR'for k in reference.keyframe_points),
                       'Exact existing LINEAR keys required; no interpolation conversion')
                for key,old in zip(curve.keyframe_points,reference.keyframe_points):
                    key.co=(old.co.x*D.TIME_SCALE,old.co.y)
                    key.handle_left=(old.handle_left.x*D.TIME_SCALE,old.handle_left.y)
                    key.handle_right=(old.handle_right.x*D.TIME_SCALE,old.handle_right.y)
                curve.update()
                # Preserve declared handle coordinates exactly after the curve time update.
                for key,old in zip(curve.keyframe_points,reference.keyframe_points):
                    key.handle_left=(old.handle_left.x*D.TIME_SCALE,old.handle_left.y)
                    key.handle_right=(old.handle_right.x*D.TIME_SCALE,old.handle_right.y)
            for marker in action.pose_markers:marker.frame*=D.TIME_SCALE
            action.update_tag()
            D.need(normalized_record(action,ref),'Exact doubled key/handle/marker correspondence required: '+slot)
        def correspondence(label):
            rows=[]
            for slot,row in D.STUDY.items():
                action=bpy.data.actions[row['action']];ref=bpy.data.actions[row['reference_action']]
                D.need(normalized_record(action,ref),'Normalized curves/markers changed: '+label+'/'+slot)
                for step in range(row['duration']*4+1):
                    tick=step/4
                    before=assigned(rig,ref,idle,tick/D.TIME_SCALE)
                    after=assigned(rig,action,idle,tick)
                    result['active_normalized_pose']=dict(stage=label,slot=slot,tick=tick,reference_tick=tick/D.TIME_SCALE)
                    D.need(before==after,'Exact normalized source basis/global pose correspondence failed: '+str(result['active_normalized_pose']))
                    rows.append(dict(slot=slot,tick=tick,reference_tick=tick/D.TIME_SCALE,all26_basis_and_pose_exact=True,
                                     actual_pose_sha256=I.digest(before)))
            D.need(len(rows)==D.QUARTERS,'Complete642 normalized quarter poses required')
            return rows
        result['normalized_pose_rows_before_reload']=correspondence('before_save')
        reports={}
        for slot,row in D.STUDY.items():
            binary,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(binary)
            D.need(report['source_fps']==60 and report['duration_ticks']==row['duration']and not report['loop'],
                   'Exact finite72/88 at unchanged60Hz required')
            reports[slot]=dict(action=row['action'],report=report,sha256=D.sha(path))
        protect_packets();restore()
        D.need(I.digest(I.assets())==parent['source_assets_sha256']
               and all(I.digest(I.action_record(bpy.data.actions[n]))==h for n,h in protected.items())
               and {k:I.plain(scene[k])for k in scene.keys()}==scene_props,'Original29 Actions/assets/scene props changed')
        scene['cu_unbound_shield_timing2_study']=json.dumps(dict(parent_source=D.PARENT_SOURCE,time_scale=2,
            new_actions=[r['action']for r in D.STUDY.values()],gameplay_timing_chosen=False),sort_keys=True)
        expected_scene_props={k:I.plain(scene[k])for k in scene.keys()}
        candidate=out/'cu-shield-timing2-study.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);saved=D.sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        D.need(len(bpy.data.actions)==31 and scene.render.fps==60 and scene.render.fps_base==1.
               and {k:I.plain(scene[k])for k in scene.keys()}==expected_scene_props
               and I.digest(I.assets())==parent['source_assets_sha256']
               and all(I.digest(I.action_record(bpy.data.actions[n]))==h for n,h in protected.items()),
               'Actual saved31 must preserve every old29 Action and source asset')
        for kind,old in flags.items():D.need(all(getattr(bpy.data,kind)[n].use_fake_user==v for n,v in old.items()),'Original ID retention changed')
        result['normalized_pose_rows_after_reload']=correspondence('after_reload')
        protect_packets()
        for slot,row in D.STUDY.items():
            again,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            D.need(again==(out/'animations'/(slot+'.bin')).read_bytes(),'Saved new take/BIN reexport differs')
        restore();D.parent()
        D.need(D.sha(candidate)==saved and I.digest(I.assets())==parent['source_assets_sha256'],
               'Readback changed saved source/assets')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=saved,helper_sha256=D.sha(__file__),
            parent_source_sha256=D.PARENT_SOURCE,parent_author_sha256=D.PARENT_AUTHOR,
            cause_witness_sha256=D.WITNESS_SHA,cause_root_review_sha256=D.WITNESS_ROOT_SHA,
            time_scale=D.TIME_SCALE,actual_total_source_Action_count=31,protected29_actions=protected,
            old27_actions=parent['old27_actions'],negative2_actions=parent['new2_actions'],
            new2_actions={r['action']:I.digest(I.action_record(bpy.data.actions[r['action']]))for r in D.STUDY.values()},
            original16_native_SHA256=parent['original16_native_SHA256'],
            negative2_packets_SHA256={s:r['sha256']for s,r in parent['new_animation_reports'].items()},
            baseline42_RAW=parent['baseline42_RAW'],source_assets_sha256=parent['source_assets_sha256'],
            idle_basis=parent['idle_basis'],new_animation_reports=reports,
            exact_normalized_curves_markers_before_and_after_reload=True,
            exact_normalized_pose_rows_before_reload=D.QUARTERS,exact_normalized_pose_rows_after_reload=D.QUARTERS,
            maximum_normalized_basis_error=0.,maximum_normalized_pose_matrix_error=0.,
            source_fps=60,source_fps_base=1.,all_original_ID_retention_flags_exact=True,
            boundaries=['Same original normalized arc, exactly doubled key/handle/marker times; slower unbound reversible defaults only',
                        'All29 reference Actions/original16 packets/negative2 packets/current42 exact; no writer/codec/model/rig/UV/pixel changes',
                        'Strict642 geometry and full source/packed movies remain separate pending gates; no gameplay slot/reflector/physics choice'])
        save();print(json.dumps(dict(pass_all=True,source_Actions=31,finite_ticks=[72,88],normalized_poses=D.QUARTERS)),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc();save()
        (out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
