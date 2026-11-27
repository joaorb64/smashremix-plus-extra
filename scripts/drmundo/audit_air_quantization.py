"""Read-only bounded source-cell fit for the single measured RunTurn hand key.

The source curve is changed only in memory for this diagnostic. Native bytes,
including the entire inherited TransN span, must remain exact for a candidate.
"""
import argparse
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,pack_pose
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.air_layout import native_clip
from scripts.drmundo.native_recovery import local

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def transform(q,m):return q@m[:3,:3].T+m[:3,3]


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--failed-audit',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();output=args.output.resolve()
    if output.exists():raise FileExistsError('Preserve every diagnostic attempt')
    report=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);audit=json.loads(args.failed_audit.read_text(encoding='utf-8'));reference=json.loads((args.reference_dir/'reference.json').read_text(encoding='utf-8'))
    expected=[dict(kind='source_native_vertex',slot='RUN_TURN',tick=25.,error=2.045048659465213,worst=dict(joint=12,point=[32.,-371.,-167.]))]
    if audit['violations']!=expected or audit['source_sha256']!=sha(source)or sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline239_files'].items()):raise ValueError('Exact single measured source failure and239 baseline required')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=5295:raise ValueError('Actual classic5295 faces required')
    clouds={}
    for tri in geometry.tris:
        for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
    clouds={i:np.asarray(sorted(q),float)for i,q in clouds.items()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;action=bpy.data.actions['DRMUNDO_RUN_TURN'];path='pose.bones["hand.R"].rotation_euler';curves={c.array_index:c for c in _curves(action)if c.data_path==path};keys={}
    if set(curves)!={0,1,2}:raise ValueError('Exact three hand source curves required')
    for axis,curve in curves.items():
        matches=[k for k in curve.keyframe_points if k.co.x==25]
        if len(matches)!=1 or matches[0].interpolation!='LINEAR':raise ValueError('Exact linear source key25 required')
        keys[axis]=matches[0]
    initial_euler=Euler(tuple(keys[i].co.y for i in range(3)),'XYZ')
    C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();bind=runtime_world_matrices(profile);rest=[b.matrix_local.inverted()for b in rig.data.bones]
    def pose(t):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(t);scene.frame_set(whole,subframe=t-whole);bpy.context.view_layer.update()
    def world(i):
        bone=rig.pose.bones[profile['joints'][i]['name']]
        return C@rig.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@Ci@bind[i]
    original_body=(folder/'body-animations/RUN_TURN.bin').read_bytes();original_native=(folder/'animations/RUN_TURN.bin').read_bytes();tracks=decode_tracks(original_body,26)
    def native(t):
        result=[]
        for j in profile['joints']:
            m=np.asarray(local(unpack_pose(tracks[j['index']].sample(t))));result.append(m if j['parent']is None else result[j['parent']]@m)
        return result
    def row(t):
        pose(t);matrices=native(t);error=0.;worst=None
        for i,q in clouds.items():
            values=np.linalg.norm(transform(q,np.asarray(world(i)))-transform(q,matrices[i]),axis=1)*size;n=int(values.argmax())
            if float(values[n])>error:error=float(values[n]);worst=dict(joint=i,point=q[n].tolist())
        return dict(tick=t,error_native=error,worst=worst)
    times=[24+i/4 for i in range(9)]
    result=dict(source_sha256=sha(source),failed_audit_sha256=sha(args.failed_audit),source_saved=False,actual_native_faces=5295,slot='RUN_TURN',tick=25,bone='hand.R',joint=12,original_body_sha256=sha(folder/'body-animations/RUN_TURN.bin'),original_native_sha256=sha(folder/'animations/RUN_TURN.bin'),unchanged_native_cell_required=True,maximum_source_rotation_delta_degrees=.2,candidates=[])
    try:
        original_rows=[row(t)for t in times];pose(25);bone=rig.pose.bones['hand.R'];initial_basis=bone.matrix_basis.copy();bases={b.name:b.matrix_basis.copy()for b in rig.pose.bones};rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=bases[b.name]
        bpy.context.view_layer.update();parent=world(11);initial=world(12);translation,rotation,scale=(parent.inverted()@initial).decompose();packed=tuple(round(v)for v in tracks[12].sample(25));values=unpack_pose(packed);native_reference=Euler(values[:3],'XYZ');result.update(original_source_euler=list(initial_euler),original_source_bone_basis=[list(r)for r in initial_basis],original_rows=original_rows,native_local_packed=list(packed))
        targets=[]
        for delta in itertools.product((-.49/512,0,.49/512),repeat=3):
            angles=Euler(tuple(v+d for v,d in zip(values[:3],delta)),'XYZ');desired=parent@Matrix.LocRotScale(translation,angles.to_quaternion(),scale);bone.matrix=rig.matrix_world.inverted()@Ci@desired@bind[12].inverted()@C@bone.bone.matrix_local;bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update();actual_local=parent.inverted()@world(12);t,q,s=actual_local.decompose();angles=actual_local.to_euler('XYZ',native_reference)
            if tuple(pack_pose((*angles,*t,*s)))!=packed:continue
            change=float(initial_basis.to_quaternion().rotation_difference(bone.matrix_basis.to_quaternion()).angle*180/math.pi)
            if change>.2:continue
            targets.append((delta,bone.matrix_basis.copy(),change))
        for delta,basis,change in targets:
            target=basis.to_euler('XYZ',initial_euler)
            for i,k in keys.items():k.co.y=target[i];curves[i].update()
            rows=[row(t)for t in times];body,unused=export_action(profile,rig,action,loop=False);same_body=body==original_body;same_native=native_clip('RUN_TURN',body,reference)==original_native
            result['candidates'].append(dict(native_cell_offsets=list(delta),source_bone_basis=[list(r)for r in basis],source_euler=list(target),source_rotation_delta_degrees=change,rows=rows,maximum_neighborhood_vertex_error_native=max(r['error_native']for r in rows),all_body_bytes_exact=same_body,all_native_bytes_and_root_span_exact=same_native))
        valid=[r for r in result['candidates']if r['all_body_bytes_exact']and r['all_native_bytes_and_root_span_exact']and r['maximum_neighborhood_vertex_error_native']<=1.95]
        if not valid:raise ValueError('No bounded source key candidate meets unchanged2native bound with .05 reserve and exact native bytes')
        best=min(valid,key=lambda r:r['source_rotation_delta_degrees']);result.update(pass_all=True,best=best,only_proposal_not_saved=True,full_unchanged_audit_required_after_saved_derivative=True)
    except BaseException as exc:
        result.update(pass_all=False,error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()));raise
    finally:
        if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline239_files'].items()):raise ValueError('Read-only diagnostic changed canonical/source')
        output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pass_all=True,source_delta_degrees=result['best']['source_rotation_delta_degrees'],maximum_neighborhood_vertex_error_native=result['best']['maximum_neighborhood_vertex_error_native'],native_exact=True)))


if __name__=='__main__':main()
