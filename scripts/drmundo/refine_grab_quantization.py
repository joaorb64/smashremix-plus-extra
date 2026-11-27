"""One post-release right-wrist key only; preserve all35native clips and original32source Actions."""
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
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.grab_data import GRABS as COMBAT


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def angle(a,b):
    u,unused,v=np.linalg.svd(np.asarray(a)[:3,:3]);a=u@v;u,unused,v=np.linalg.svd(np.asarray(b)[:3,:3]);r=(u@v)@a.T
    return math.degrees(math.atan2(np.linalg.norm([r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1]])/2,(np.trace(r)-1)/2))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--audit',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve earlier candidates')
    audit=json.loads(args.audit.read_text());source_hash=sha(args.blend)
    if source_hash!=audit['source_sha256']or audit['source_saved']or not audit['all_best_below_2_native']:raise ValueError('Exact read-only source-cell proof required')
    if {(r['slot'],r['tick'])for r in audit['rows']}!={('THROW_B',35)}:raise ValueError('Only diagnosed THROW_B35 recovery key permitted')
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False);profile=json.loads((ROOT/'extra_characters/DrMundo/profile.json').read_text());rig=bpy.data.objects['HumanoidRig'];before=snapshot();old={}
    if len(before['actions'])!=36:raise ValueError('Expected36 source Actions including all32old plus4grabs')
    bindings=json.loads((ROOT/'extra_characters/DrMundo/animation_sources.json').read_text())['bindings'];all_bindings=dict(bindings,**{s:dict(action='DRMUNDO_'+s,loop=False)for s in COMBAT})
    for slot,row in all_bindings.items():old[slot]=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])[0]
    changes=[];allowed={}
    for row in audit['rows']:
        candidates=[c for c in row['candidates']if c['same_native_local_pose']and c['maximum_actual_packed_vertex_delta_native']<=1.9]
        best=min(candidates,key=lambda c:angle(row['original_source_hand_basis'],c['source_hand_basis']));delta=angle(row['original_source_hand_basis'],best['source_hand_basis'])
        if delta>.2:raise ValueError('Source-only wrist correction exceeds bounded.2degree limit')
        action=bpy.data.actions['DRMUNDO_'+row['slot']];curves=[c for c in _curves(action)if c.data_path=='pose.bones["hand.R"].rotation_euler'];points={}
        for curve in curves:
            keys=[k for k in curve.keyframe_points if abs(k.co.x-row['tick'])<1e-6]
            if len(keys)!=1 or keys[0].interpolation!='LINEAR':raise ValueError('Exact linear source wrist key required')
            points[curve.array_index]=(curve,keys[0])
        if set(points)!={0,1,2}:raise ValueError('Complete wrist Euler triplet required')
        previous=Euler(tuple(points[i][1].co.y for i in range(3)),'XYZ');target=Matrix(best['source_hand_basis']).to_euler('XYZ',previous)
        for i,(curve,key)in points.items():
            key.co.y=target[i];curve.update()
        allowed[action.name]=row['tick'];changes.append(dict(slot=row['slot'],tick=row['tick'],bone='hand.R',channels='rotation_euler.xyz',source_angle_delta_degrees=delta,proved_cloud_delta_native=best['maximum_actual_packed_vertex_delta_native'],same_native_local_pose=True))
    def check_contract():
        after=snapshot();expected=copy.deepcopy(before)
        for name,tick in allowed.items():
            original=before['actions'][name];actual=after['actions'][name]
            if len(original)!=len(actual):raise ValueError('Source curve inventory differs')
            for a,b in zip(original,actual):
                if a==b:continue
                if a['path']!='pose.bones["hand.R"].rotation_euler'or(a['path'],a['index'])!=(b['path'],b['index'])or len(a['keys'])!=len(b['keys']):raise ValueError('Changed unrelated source curve')
                for old_key,new_key in zip(a['keys'],b['keys']):
                    if old_key[0][0]!=new_key[0][0]or old_key[3]!=new_key[3]or(old_key[0][0]!=tick and old_key[0]!=new_key[0]):raise ValueError('Changed unrelated source key/timing/interpolation')
            expected['actions'][name]=actual
        differences=compare(expected,after)
        if differences:raise ValueError('Source-only correction changed preserved body/IDs/shaders/old curves: '+json.dumps(differences))
        for slot,row in all_bindings.items():
            if export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])[0]!=old[slot]:raise ValueError('Source correction changed native clip bytes: '+slot)
    check_contract();report=json.loads(bpy.context.scene['mundo_grabs_authoring']);report['same_native_cell_source_wrist_refinement']=dict(reference_candidate_sha256=source_hash,audit_sha256=sha(args.audit),changes=changes,all35_native_clips_exact=True,all_other_source_curves_and_key_values_exact=True)
    bpy.context.scene['mundo_grabs_authoring']=json.dumps(report);rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True);args.evidence_dir.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()));bpy.ops.wm.open_mainfile(filepath=str(args.output.resolve()),load_ui=False);rig=bpy.data.objects['HumanoidRig'];check_contract()
    if sha(args.blend)!=source_hash:raise ValueError('Reference source changed')
    (args.evidence_dir/'animations').mkdir(exist_ok=True)
    for slot in COMBAT:(args.evidence_dir/'animations'/(slot+'.bin')).write_bytes(old[slot])
    report.update(candidate_sha256=sha(args.output),saved_reload_full_source_guard_passed=True);(args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(candidate_sha256=report['candidate_sha256'],all35_native_clips_exact=True,changes=changes)))


if __name__=='__main__':main()
