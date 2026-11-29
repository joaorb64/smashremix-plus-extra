"""Append two editable, unbound shield proposals to a fresh source copy only."""
import argparse
import json
import math
import os
import sys
import traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as I
from scripts.cu_chulainn.shield_body_data_v1 import *
from scripts.cu_chulainn import shield_body_pose_v1 as BODY
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action, _curves


def smooth(t):
    return t*t*t*(t*(t*6-15)+10)


def angles(row, tick):
    knots = row['knots']
    for a, b in zip(knots, knots[1:]):
        if tick <= b[0]:
            t = smooth((tick-a[0])/(b[0]-a[0]))
            return [x+(y-x)*t for x, y in zip(a[1:], b[1:])]
    return [0., 0., 0.]


def assign(rig, action, idle, tick):
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.matrix_basis = idle[b.name]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick), subframe=tick % 1)
    bpy.context.view_layer.update()


def restore(rig, state):
    rig.animation_data.action = None
    for b in rig.pose.bones:
        b.matrix_basis = Matrix(state['basis'][b.name])
    rig.animation_data.action = state['action']
    if state['action'] is not None:
        rig.animation_data.action_slot = state['slot']
    bpy.context.scene.frame_set(state['frame'][0], subframe=state['frame'][1])
    bpy.context.view_layer.update()


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out = a.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-source-only-supported-shield-body-author-v1', pass_all=False, installed=False,
                  no_gameplay_binding_or_physics_choice=True, source_game_motion_imported=False)
    def save():
        (out/'authoring.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    try:
        references=reference_inventory();raw, old = baseline()
        bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'cu_chulainn.blend'), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']; scene = bpy.context.scene
        profile = load_profile(PACKAGE/'profile.json');require_mapping(profile); bindings = read(PACKAGE/'animation_sources.json')
        need(len(bindings) == 16 and scene.render.fps == 60 and scene.render.fps_base == 1.,
             'Actual native16 and saved60/1 source clock required')
        need(all(rig.pose.bones[j['name']].rotation_mode == 'XYZ' for j in profile['joints']),
             'Preserve actual source XYZ modes; no rotation-mode conversion')
        need({x.name:I.digest(I.action_record(x)) for x in bpy.data.actions} == old,
             'Actual complete27 saved Action records differ')
        need(not any(r['action'] in bpy.data.actions for r in STUDY.values()), 'Never overwrite an existing Action')
        state = dict(action=rig.animation_data.action, slot=rig.animation_data.action_slot,
                     frame=(scene.frame_current, scene.frame_subframe),
                     basis={b.name:[list(r) for r in b.matrix_basis] for b in rig.pose.bones})
        scene_props = {k:I.plain(scene[k]) for k in scene.keys()}
        assets = I.assets(); assets_sha = I.digest(assets)
        old_flags = {kind:{x.name:x.use_fake_user for x in getattr(bpy.data, kind)}
                     for kind in ('objects','meshes','armatures','materials','images','actions')}
        idle_action = bpy.data.actions[bindings['IDLE']['action']]
        rig.animation_data.action = idle_action; rig.animation_data.action_slot = idle_action.slots[0]
        scene.frame_set(0); bpy.context.view_layer.update()
        idle = {b.name:b.matrix_basis.copy() for b in rig.pose.bones};feet=BODY.guide(rig)
        upper = rig.pose.bones['upper_arm.L']; fore = rig.pose.bones['forearm.L']
        upper_q = upper.matrix.to_quaternion(); shield = bpy.data.objects['CuChulainnVisualShield']
        owners = {shield.vertex_groups[g.group].name for v in shield.data.vertices for g in v.groups if g.weight > 1e-6}
        need(owners == {'forearm.L'}, 'Use the existing rigid forearm.L shield without reassignment')
        cloud = np.array([tuple(shield.matrix_world @ v.co) for v in shield.data.vertices])
        _, singular, axes = np.linalg.svd(cloud-cloud.mean(axis=0), full_matrices=False)
        guide = dict(left_heads={n:list(rig.pose.bones[n+'.L'].head) for n in ('upper_arm','forearm','hand')},
                     shield_vertices=len(shield.data.vertices), shield_faces=len(shield.data.polygons),
                     shield_owner='forearm.L', shield_rest_center_m=cloud.mean(axis=0).tolist(),
                     shield_rest_principal_axes=axes.tolist(), shield_rest_singular_values=singular.tolist(),
                     original_left_Idle_pole_not_solved=True, source_world_axes='Z vertical; restrained negative-X lift')
        native_hashes = {}
        def old_native():
            for slot, row in bindings.items():
                data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
                need(data == (PACKAGE/'animations'/(slot+'.bin')).read_bytes(), 'Protected native16 reexport differs: '+slot)
                native_hashes[slot] = sha(PACKAGE/'animations'/(slot+'.bin'))
        old_native()
        reports = {}; max_keyed = 0.; construction = []
        for slot, row in STUDY.items():
            poses = []
            for tick in range(row['duration']+1):
                rig.animation_data.action = None
                for b in rig.pose.bones:b.matrix_basis = idle[b.name]
                scene.frame_set(tick); bpy.context.view_layer.update()
                yaw, lift, bend = angles(row, tick)
                body_pose=BODY.pose(rig,row,tick,idle,feet,(yaw,lift,bend))
                poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
                construction.append(dict(slot=slot,tick=tick,world_yaw=yaw,world_lift=lift,local_forearm_bend=bend,
                                         shield_owner_unchanged=True,left_IK_or_pole_fallback_used=False,
                                         declared_body_pose=body_pose))
            action = bpy.data.actions.new(row['action']); action.use_fake_user = True
            action['source_only_exploration'] = row['design']; action['gameplay_slot_assigned'] = False
            rig.animation_data.action = action; previous = {}
            for tick, bases in enumerate(poses):
                scene.frame_set(tick)
                for j in profile['joints']:
                    b=rig.pose.bones[j['name']]; loc,q,scale=bases[b.name].decompose()
                    e=q.to_euler('XYZ', previous[b.name]) if b.name in previous else q.to_euler('XYZ')
                    previous[b.name]=e.copy(); b.rotation_euler=e; b.scale=scale
                    if j['index'] in profile['authoring']['translation_joints']:
                        b.location=loc; b.keyframe_insert('location',frame=tick,group=b.name)
                    b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    b.keyframe_insert('scale',frame=tick,group=b.name)
            for c in _curves(action):
                for k in c.keyframe_points:k.interpolation='LINEAR'
            for name,tick in row['markers'].items():action.pose_markers.new(name).frame=tick
            action.update_tag()
            for tick,bases in enumerate(poses):
                assign(rig,action,idle,tick)
                error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c]) for n,m in bases.items() for r in range(4) for c in range(4))
                max_keyed=max(max_keyed,error); need(error<=2e-5,'Actual keyed/evaluated construction mismatch: '+str((slot,tick,error)))
            data, report=export_action(profile,rig,action,loop=False)
            target=out/'animations'/(slot+'.bin'); target.parent.mkdir(exist_ok=True); target.write_bytes(data)
            need(report['source_fps']==60 and report['duration_ticks']==row['duration'] and not report['loop'], 'Exact study60Hz finite clock required')
            reports[slot]=dict(action=action.name,report=report,sha256=sha(target),markers=[[m.name,m.frame]for m in action.pose_markers])
        restore(rig,state)
        need(I.digest(I.assets())==assets_sha and all(I.digest(I.action_record(bpy.data.actions[n]))==h for n,h in old.items())
             and {k:I.plain(scene[k])for k in scene.keys()}==scene_props,'Source props/rig/pixels/original27 changed')
        scene['cu_source_only_supported_shield_body_study']=json.dumps(dict(baseline=SOURCE,variants=STUDY,no_gameplay_binding=True),sort_keys=True)
        destination=out/'cu-shield-body-study.blend'; bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(destination),relative_remap=False)
        saved=sha(destination); bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False)
        rig=bpy.data.objects['HumanoidRig']; scene=bpy.context.scene
        need(len(bpy.data.actions)==29 and scene.render.fps==60 and scene.render.fps_base==1.
             and I.digest(I.assets())==assets_sha and all(I.digest(I.action_record(bpy.data.actions[n]))==h for n,h in old.items()),
             'Saved source29 must preserve every original asset/27Actions/60Hz')
        for kind, flags in old_flags.items():
            need(all(getattr(bpy.data,kind)[n].use_fake_user==v for n,v in flags.items()), 'Original ID retention flags changed: '+kind)
        old_native()
        for slot,row in reports.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            need(data==(out/'animations'/(slot+'.bin')).read_bytes(),'Saved study native-format reexport differs')
        need(sha(destination)==saved and baseline()[0]==raw and reference_inventory()==references,'Saved candidate/canonical42/rejected29/31 evidence changed')
        result.update(pass_all=True,candidate=str(destination),candidate_sha256=saved,baseline_source_sha256=SOURCE,
            baseline_repeat_sha256=REPEAT_SHA256,qualified35_sha256=QUALIFIED_SHA256,baseline42_RAW=raw,old27_actions=old,
            new2_actions={r['action']:I.digest(I.action_record(bpy.data.actions[r['action']]))for r in reports.values()},
            source_assets_sha256=assets_sha,actual_old_Action_count=27,actual_total_source_Action_count=29,
            original16_native_SHA256=native_hashes,new_animation_reports=reports,guide=guide,
            idle_basis={n:[list(r)for r in m]for n,m in idle.items()},construction_rows=construction,
            maximum_actual_keyed_basis_error=max_keyed,source_fps=60,source_fps_base=1.,
            save_reload_source_and_reexports_passed=True,helper_sha256=sha(__file__),
            source_geometry_audit_or_visual_acceptance=False,native_gameplay_or_reflection_acceptance=False,
            rejected_reference_RAW=references,cause_visual_review_sha256=VISUAL_SHA,declared_body_pose_choice=BODY_CHOICE,
            additional_body_pose_channels=ADDITIONAL_BODY_CHANNELS,own_fixed_foot_guides=I.plain(feet),
            timing72_88_unbound_comparison_not_gameplay_choice=True,
            boundaries=['Two editable source-only arc/timing proposals, no input/status/event/damage/reflector/physics choice',
                        'Original shield/owner/body/UV/pixels/props/horse/source27/native16/current42 preserved',
                        'Native-format animation copies are geometry-audit inputs only; no Main/model/move/package binding'])
        save(); print(json.dumps(dict(pass_all=True,Actions=29,unbound_study_clips=2)),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc();save()
        (out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
