"""Bounded new-hand source keys only, preserving all43 native clip byte strings."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix,Euler

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.dash_data import native_clip

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def angle(a,b):
    u,unused,v=np.linalg.svd(np.asarray(a)[:3,:3]);a=u@v;u,unused,v=np.linalg.svd(np.asarray(b)[:3,:3]);r=(u@v)@a.T
    return math.degrees(math.atan2(np.linalg.norm([r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1]])/2,(np.trace(r)-1)/2))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing coordinator lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);prior=a.study_dir.resolve();folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve rejected source candidates')
    report=json.loads((prior/'authoring.json').read_text());source=Path(report['candidate']);proof=json.loads(a.audit.read_text())
    if sha(source)!=proof['source_sha256']or proof['source_saved']or not proof['all_best_below_2_native']or not proof['rows']:raise ValueError('Exact read-only same-cell proposals required')
    if any(sha(PACKAGE/n)!=h for n,h in report['baseline231_files'].items()):raise ValueError('Old231 inputs changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];before=snapshot();profile=json.loads((PACKAGE/'profile.json').read_text());manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
    if len(before['actions'])!=44:raise ValueError('Preserve original37 and seven proposed Actions')
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];all_bindings=dict(bindings,**{s:dict(action=r['action_name'],loop=r['loop'])for s,r in report['motion_tuning'].items()})
    native={}
    def exported(slot):
        row=all_bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':
            old=manifest['dash_authoring'];data=native_clip(data,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
        return data
    for slot in all_bindings:
        data=exported(slot);expected=(prior/'animations'/f'{slot}.bin').read_bytes()if slot in report['motion_tuning']else(PACKAGE/'animations'/f'{slot}.bin').read_bytes()
        if data!=expected:raise ValueError('Reference43-clip source/native mismatch: '+slot)
        native[slot]=data
    allowed={};changes=[]
    for row in proof['rows']:
        if not row['handled']or row['joint']not in(6,12)or row['slot']not in report['motion_tuning']:raise ValueError('Only diagnosed new hand cells permitted')
        candidates=[c for c in row['candidates']if c['same_native_local_pose']and c['maximum_actual_packed_vertex_delta_native']<=1.9]
        if not candidates:candidates=[c for c in row['candidates']if c['same_native_local_pose']and c['maximum_actual_packed_vertex_delta_native']<=2]
        chosen=min(candidates,key=lambda c:angle(row['original_source_bone_basis'],c['source_bone_basis']));delta=angle(row['original_source_bone_basis'],chosen['source_bone_basis'])
        if delta>.2:raise ValueError('Source correction exceeds existing.2degree bound')
        action=bpy.data.actions['DRMUNDO_'+row['slot']];bone=row['bone'];path=f'pose.bones["{bone}"].rotation_euler';curves={c.array_index:c for c in _curves(action)if c.data_path==path};keys={}
        if set(curves)!={0,1,2}:raise ValueError('Exact source hand Euler triplet required')
        for axis,curve in curves.items():
            matches=[key for key in curve.keyframe_points if abs(key.co.x-row['tick'])<1e-6]
            if len(matches)!=1 or matches[0].interpolation!='LINEAR':raise ValueError('Exact authored linear hand key required')
            keys[axis]=matches[0]
        previous=Euler(tuple(keys[i].co.y for i in range(3)),'XYZ');target=Matrix(chosen['source_bone_basis']).to_euler('XYZ',previous)
        for i,key in keys.items():key.co.y=target[i];curves[i].update()
        allowed.setdefault(action.name,{}).setdefault(path,set()).add(row['tick'])
        changes.append(dict(slot=row['slot'],tick=row['tick'],bone=bone,source_angle_delta_degrees=delta,proved_cloud_delta_native=chosen['maximum_actual_packed_vertex_delta_native'],native_local_pose_exact=True))
    def check():
        after=snapshot();expected=copy.deepcopy(before)
        for name,paths in allowed.items():
            old=before['actions'][name];new=after['actions'][name]
            if len(old)!=len(new):raise ValueError('New curve inventory changed')
            for first,last in zip(old,new):
                if first==last:continue
                if first['path']not in paths or(first['path'],first['index'])!=(last['path'],last['index'])or len(first['keys'])!=len(last['keys']):raise ValueError('Unrelated curve changed')
                for x,y in zip(first['keys'],last['keys']):
                    if x[0][0]!=y[0][0]or x[3]!=y[3]or(x[0][0]not in paths[first['path']]and x[0]!=y[0]):raise ValueError('Unrelated source key/timing/interpolation changed')
            expected['actions'][name]=new
        differences=compare(expected,after)
        if differences:raise ValueError('Preserved old37Actions/art/rig or another new curve changed: '+json.dumps(differences))
        for slot,expected_bytes in native.items():
            if exported(slot)!=expected_bytes:raise ValueError('Same-cell correction changed native bytes: '+slot)
    check();refinement=dict(reference_candidate_sha256=sha(source),audit_sha256=sha(a.audit),changes=changes,all43_native_clips_exact=True,old37_actions_exact=True,other_new_key_values_and_interpolations_exact=True)
    metadata=json.loads(bpy.context.scene['drmundo_motion_authoring']);metadata['same_native_cell_source_hand_refinement']=refinement;bpy.context.scene['drmundo_motion_authoring']=json.dumps(metadata)
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir()
    target=folder/'drmundo-ground-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig'];check()
    for slot in report['motion_tuning']:(folder/'animations'/f'{slot}.bin').write_bytes(native[slot])
    if sha(source)!=proof['source_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline231_files'].items()):raise ValueError('Reference/canonical changed')
    report.update(candidate=str(target),candidate_sha256=sha(target),same_native_cell_source_hand_refinement=refinement,saved_reload_full_source_guard_passed=True)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate_sha256=sha(target),all43_native_clips_exact=True,changes=changes)))


if __name__=='__main__':main()
