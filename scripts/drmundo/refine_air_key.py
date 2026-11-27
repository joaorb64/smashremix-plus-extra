"""One diagnosed new RunTurn source wrist key; ordinary matched re-export.

All44 baseline Actions, other nine new Actions, all43 baseline native clips,
other nine new clips and inherited hidden programs are exact guard subjects.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.air_layout import native_clip
from scripts.drmundo.dash_data import native_clip as dash_clip

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--fit',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);prior=a.study_dir.resolve();folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve all source attempts')
    report=json.loads((prior/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);proof=json.loads(a.fit.read_text(encoding='utf-8'));reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'))
    if not proof['pass_all']or proof['source_saved']or proof['source_sha256']!=sha(source)or sha(source)!=report['candidate_sha256']or proof['slot']!='RUN_TURN'or proof['tick']!=25 or proof['bone']!='hand.R'or proof['best']['source_rotation_delta_degrees']>.2 or proof['maximum_full_run_turn_vertex_error_native']>2:raise ValueError('Exact bounded one-key successful read-only proof required')
    if any(sha(PACKAGE/n)!=h for n,h in report['baseline239_files'].items())or sha(a.reference_dir/'reference.json')!=report['reference_sha256']:raise ValueError('Qualified239/reference changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=snapshot();markers={v.name:[[m.name,m.frame]for m in v.pose_markers]for v in bpy.data.actions};profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    if len(before['actions'])!=54 or len(bindings)!=43:raise ValueError('All44 original plus10 new source/43 old native required')
    all_bindings=dict(bindings,**{s:dict(action=r['action_name'],loop=r['loop'])for s,r in report['motion_tuning'].items()})
    def exported(slot):
        row=all_bindings[slot];body,details=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);data=body
        if slot in report['motion_tuning']:data=native_clip(slot,body,reference)
        elif slot=='DASH_ATTACK':d=manifest['dash_authoring'];data=dash_clip(body,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        return body,data,details
    expected={}
    for slot in all_bindings:
        expected[slot]=(prior/'animations'/f'{slot}.bin').read_bytes()if slot in report['motion_tuning']else(PACKAGE/'animations'/f'{slot}.bin').read_bytes()
        if exported(slot)[1]!=expected[slot]:raise ValueError('Source reference re-export differs before refinement: '+slot)
    name='DRMUNDO_RUN_TURN';path='pose.bones["hand.R"].rotation_euler';action=bpy.data.actions[name];curves={c.array_index:c for c in _curves(action)if c.data_path==path}
    if set(curves)!={0,1,2}:raise ValueError('Exact source wrist Euler triplet required')
    changes=[]
    for axis,curve in curves.items():
        keys=[k for k in curve.keyframe_points if k.co.x==25]
        if len(keys)!=1 or keys[0].interpolation!='LINEAR':raise ValueError('Exact linear wrist key25 required')
        handles=[(list(k.handle_left),list(k.handle_right))for k in curve.keyframe_points];old=float(keys[0].co.y);new=proof['best']['source_euler'][axis];keys[0].co.y=new;curve.update()
        # Reacquire live RNA keys after update; restore unused LINEAR handles
        # so every nondiagnosed source property is byte-for-byte comparable.
        if len(curve.keyframe_points)!=len(handles):raise ValueError('Curve update changed key count')
        for key,(left,right)in zip(curve.keyframe_points,handles):key.handle_left=left;key.handle_right=right
        changes.append(dict(axis=axis,frame=25,old=old,new=new))
    action.update_tag();scene.frame_set(-1);bpy.context.view_layer.update()
    def actual_key_guard():
        action=bpy.data.actions[name];rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        scene.frame_set(-1);bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(25);bpy.context.view_layer.update();actual=list(rig.pose.bones['hand.R'].rotation_euler);target=proof['best']['source_euler']
        if max(abs(actual[i]-target[i])for i in range(3))>1e-5:raise ValueError('Actual source hand key was not evaluated: '+str((target,actual)))
    actual_key_guard()
    bodies={};payloads={};details={}
    for slot in report['motion_tuning']:
        bodies[slot],payloads[slot],details[slot]=exported(slot)
        if slot!='RUN_TURN'and payloads[slot]!=expected[slot]:raise ValueError('Another new native clip changed: '+slot)
    if hashlib.sha256(bodies['RUN_TURN']).hexdigest()!=proof['best']['ordinary_exported_body_sha256']or hashlib.sha256(payloads['RUN_TURN']).hexdigest()!=proof['best']['ordinary_exported_native_sha256']:raise ValueError('Saved source key does not reproduce proved ordinary native output')
    original=decode_tracks((prior/'body-animations/RUN_TURN.bin').read_bytes(),26);current=decode_tracks(bodies['RUN_TURN'],26);native_changes=[dict(joint=j,tick=t,old=list(original[j].sample(t)),new=list(current[j].sample(t)))for j in range(26)for t in range(29)if original[j].sample(t)!=current[j].sample(t)]
    if native_changes!=proof['best']['changed_native_samples']or any(r['joint']!=12 or r['tick']!=25 for r in native_changes):raise ValueError('Actual native change exceeds diagnosed one-key leaf')
    def guard():
        after=snapshot();allowed=copy.deepcopy(before);old=before['actions'][name];new=after['actions'][name]
        if len(old)!=len(new):raise ValueError('RunTurn curve inventory changed')
        for x,y in zip(old,new):
            if x==y:continue
            if x['path']!=path or(x['path'],x['index'])!=(y['path'],y['index'])or len(x['keys'])!=len(y['keys']):raise ValueError('Unrelated RunTurn curve changed')
            for first,last in zip(x['keys'],y['keys']):
                if first[0][0]!=last[0][0]or first[1:]!=last[1:]or(first[0][0]!=25 and first[0]!=last[0]):raise ValueError('Unrelated key coordinates/timing/interpolation/LINEAR handles changed')
        allowed['actions'][name]=new
        if compare(allowed,after)or markers!={v.name:[[m.name,m.frame]for m in v.pose_markers]for v in bpy.data.actions}:raise ValueError('Old44/other9/rig/material/pixels/source IDs/markers changed')
        for slot in all_bindings:
            if exported(slot)[1]!=(payloads[slot]if slot in payloads else expected[slot]):raise ValueError('Ordinary saved native re-export differs: '+slot)
    actual_key_guard();guard();refinement=dict(reference_candidate_sha256=sha(source),read_only_key_fit_sha256=sha(a.fit),slot='RUN_TURN',bone='hand.R',tick=25,source_rotation_delta_degrees=proof['best']['source_rotation_delta_degrees'],source_key_changes=changes,ordinary_exported_native_samples_changed=native_changes,all44_original_and_other9_new_actions_exact=True,all43_original_and_other9_new_native_clips_exact=True,complete_inherited_hidden_spans_exact=True,all239_inputs_exact=True,unchanged_full_audit_required=True)
    for slot in report['motion_tuning']:
        report['actions'][slot].update(report=details[slot],body_sha256=hashlib.sha256(bodies[slot]).hexdigest(),sha256=hashlib.sha256(payloads[slot]).hexdigest())
    report['bounded_run_turn_source_key_refinement']=refinement;scene['drmundo_air_authoring']=json.dumps(report);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'body-animations').mkdir();target=folder/'drmundo-air-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];actual_key_guard();guard()
    for slot in report['motion_tuning']:(folder/'animations'/f'{slot}.bin').write_bytes(payloads[slot]);(folder/'body-animations'/f'{slot}.bin').write_bytes(bodies[slot])
    if sha(source)!=proof['source_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline239_files'].items()):raise ValueError('Reference/source239 changed')
    report.update(candidate=str(target),candidate_sha256=sha(target),saved_readback_passed=True,all44_original_actions_and43_original_clips_and239_files_exact=True);(folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate_sha256=sha(target),source_key_refinement=refinement)))


if __name__=='__main__':main()
