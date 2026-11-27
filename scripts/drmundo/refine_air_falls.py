"""Two original eight-tick fall studies; other52 Actions/51 clips stay exact.

Use only after the preceding exact-source full audit and fitted contacts were
accepted. This helper never edits the canonical package or native physics.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Euler

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.air_layout import native_clip
from scripts.drmundo.dash_data import native_clip as dash_clip

PACKAGE=ROOT/'extra_characters/DrMundo'
FALLS=('FALL','FALL_AERIAL')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--accepted-audit',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);prior=a.study_dir.resolve();folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve every prior source attempt')
    report=json.loads((prior/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);audit=json.loads(a.accepted_audit.read_text(encoding='utf-8'));reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'))
    if not audit['pass_all']or audit['source_sha256']!=sha(source)or sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline239_files'].items())or sha(a.reference_dir/'reference.json')!=report['reference_sha256']:raise ValueError('Passing exact-source audit/reference/239 baseline required')
    if not report['placeholder_Fall_holds']or any(report['motion_tuning'][s]['duration_ticks']!=8 for s in FALLS):raise ValueError('Only the two measured eight-tick placeholders may change')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=snapshot();markers={v.name:[[m.name,m.frame]for m in v.pose_markers]for v in bpy.data.actions};profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    if len(before['actions'])!=54 or len(bindings)!=43:raise ValueError('Exact44 baseline plus10 new source/43 old native required')
    all_bindings=dict(bindings,**{s:dict(action=r['action_name'],loop=r['loop'])for s,r in report['motion_tuning'].items()})
    def exported(slot):
        row=all_bindings[slot];body,details=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);data=body
        if slot in report['motion_tuning']:data=native_clip(slot,body,reference)
        elif slot=='DASH_ATTACK':d=manifest['dash_authoring'];data=dash_clip(body,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        return body,data,details
    expected={s:(prior/'animations'/f'{s}.bin').read_bytes()if s in report['motion_tuning']else(PACKAGE/'animations'/f'{s}.bin').read_bytes()for s in all_bindings}
    for slot,data in expected.items():
        if exported(slot)[1]!=data:raise ValueError('Prior source/native mismatch: '+slot)
    def sample(action,t):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(t);bpy.context.view_layer.update();return{b.name:b.matrix_basis.copy()for b in rig.pose.bones}
    neutral=sample(bpy.data.actions['DRMUNDO_IDLE'],0);allowed_bones=('upper_arm.L','upper_arm.R','head','hand.R');acting=[]
    for slot in FALLS:
        action=bpy.data.actions[report['motion_tuning'][slot]['action_name']];curves={(c.data_path,c.array_index):c for c in _curves(action)};handles={key:[(list(k.handle_left),list(k.handle_right))for k in curve.keyframe_points]for key,curve in curves.items()};loop=slot=='FALL_AERIAL';shoulder=.004 if loop else .012;head=.002 if loop else .008;wrist=.002 if loop else .004
        for tick in range(9):
            phase=tick/8;weight=0. if tick in(0,8)else math.sin(math.pi*phase)**2;head_weight=0. if tick in(0,8)else math.sin(math.pi*phase**1.25)**2;wrist_weight=0. if tick in(0,8)else math.sin(math.pi*phase**1.1)**2
            deltas={'upper_arm.L':(shoulder*weight,0,0),'upper_arm.R':(-shoulder*weight,0,0),'head':(head*head_weight,0,0),'hand.R':(wrist*wrist_weight,0,0)}
            for bone in allowed_bones:
                original=neutral[bone].to_euler('XYZ');target=Euler(tuple(original[i]+deltas[bone][i]for i in range(3)),'XYZ');path=f'pose.bones["{bone}"].rotation_euler'
                for axis in range(3):
                    curve=curves[path,axis];keys=[k for k in curve.keyframe_points if k.co.x==tick]
                    if len(keys)!=1 or keys[0].interpolation!='LINEAR':raise ValueError('Exact authored linear keys0..8 required')
                    if tick not in(0,8):keys[0].co.y=target[axis]
            acting.append(dict(slot=slot,tick=tick,weight=weight,head_lag_weight=head_weight,wrist_lag_weight=wrist_weight,source_rotation_offsets=deltas))
        for key,curve in curves.items():
            if key[0]not in{f'pose.bones["{b}"].rotation_euler'for b in allowed_bones}:continue
            curve.update()
            for point,(left,right)in zip(curve.keyframe_points,handles[key]):point.handle_left=left;point.handle_right=right
        for marker in list(action.pose_markers):action.pose_markers.remove(marker)
        for label,tick in {'ORDINARY_AIR_NEUTRAL':0,'SMALL_HOLD'if loop else'WEIGHT_LAG':4,'LOOP_NEUTRAL'if loop else'FALL_NEUTRAL':8}.items():action.pose_markers.new(label).frame=tick
        action.update_tag()
    scene.frame_set(-1);bpy.context.view_layer.update();bodies={};payloads={};details={}
    for slot in report['motion_tuning']:bodies[slot],payloads[slot],details[slot]=exported(slot)
    def guard():
        after=snapshot();protected=copy.deepcopy(before)
        for slot in FALLS:
            name=report['motion_tuning'][slot]['action_name'];old=before['actions'][name];new=after['actions'][name]
            if len(old)!=len(new):raise ValueError('Fall source curve inventory changed')
            for first,last in zip(old,new):
                if first==last:continue
                if first['path']not in{f'pose.bones["{b}"].rotation_euler'for b in allowed_bones}or(first['path'],first['index'])!=(last['path'],last['index'])or len(first['keys'])!=len(last['keys']):raise ValueError('A nonacting Fall bone or channel changed')
                for x,y in zip(first['keys'],last['keys']):
                    if x[0][0]!=y[0][0]or x[1:]!=y[1:]or(x[0][0]in(0,8)and x[0]!=y[0]):raise ValueError('Fall endpoint/timing/interpolation/unused LINEAR handles changed')
            protected['actions'][name]=new
        if compare(protected,after):raise ValueError('Other52 source Actions or actual art/rig/pixels/IDs changed')
        for name,rows in markers.items():
            if name not in{report['motion_tuning'][s]['action_name']for s in FALLS}and rows!=[[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]:raise ValueError('Unrelated markers changed')
        for slot in all_bindings:
            data=exported(slot)[1]
            if data!=(payloads[slot]if slot in FALLS else expected[slot]):raise ValueError('Unrelated51 native clips or ordinary new output changed: '+slot)
        for slot in FALLS:
            action=bpy.data.actions[report['motion_tuning'][slot]['action_name']]
            for tick in(0,8):
                bases=sample(action,tick)
                if max(abs(bases[n][r][c]-neutral[n][r][c])for n in neutral for r in range(4)for c in range(4))>2e-6:raise ValueError('Full source neutral endpoint changed')
    guard();refinement=dict(reference_candidate_sha256=sha(source),accepted_audit_sha256=sha(a.accepted_audit),only_two_fall_actions_changed=True,other52_actions_and51_native_clips_exact=True,acting=acting,native_durations_unchanged_8=True,native_loop_rate_hz=7.5,repeated_cycle_visual_buzz_review_required=True,no_slow_breathing_claim=True,original_physics_input_commands_unchanged=True)
    for slot in FALLS:report['actions'][slot].update(report=details[slot],body_sha256=hashlib.sha256(bodies[slot]).hexdigest(),sha256=hashlib.sha256(payloads[slot]).hexdigest(),markers={m.name:m.frame for m in bpy.data.actions[report['motion_tuning'][slot]['action_name']].pose_markers})
    report.update(placeholder_Fall_holds=False,fall_acting_refinement=refinement);scene['drmundo_air_authoring']=json.dumps(report);rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=neutral[b.name]
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'body-animations').mkdir();target=folder/'drmundo-air-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];guard()
    for slot in report['motion_tuning']:(folder/'animations'/f'{slot}.bin').write_bytes(payloads[slot]);(folder/'body-animations'/f'{slot}.bin').write_bytes(bodies[slot])
    if sha(source)!=audit['source_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline239_files'].items()):raise ValueError('Prior source/canonical changed')
    report.update(candidate=str(target),candidate_sha256=sha(target),saved_readback_passed=True);(folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate_sha256=sha(target),only_two_falls_changed=True)))


if __name__=='__main__':main()
