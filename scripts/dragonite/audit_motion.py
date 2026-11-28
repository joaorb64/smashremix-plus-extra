"""All578 saved-source/native-position quarters at unchanged native2 bounds.

Actual ordinary30 BINs are decoded. Native int16 vertex positions are a fitted
representation study, not emitted cache/model/File or CPU/GPU acceptance.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_support as S
from scripts.dragonite.motion_data import CLIPS,foot_path,DEFAULT_SIZE,STRIDE
from scripts.dragonite.preview_runtime_texture256 import geometry


def transform(points,owners,world):
    out=np.empty_like(points)
    for owner in set(owners):
        indices=np.flatnonzero(owners==owner);m=world[owner];out[indices]=points[indices]@m[:3,:3].T+m[:3,3]
    return out


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study',type=Path,required=True);p.add_argument('--source-sha256',required=True)
    p.add_argument('--author-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study,out=a.study.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,rows=[],loops=[],violations=[],native_model_or_cache_emitted=False,installed=False)
    def save():(out/'source-native-motion-audit.json').write_bytes(S.encode(result))
    try:
        author=json.loads((study/'authoring.json').read_bytes());fit=json.loads(author['fit_RAW'])
        if (S.sha(study/'authoring.json')!=a.author_sha256 or not author['pass_all']or author['candidate_sha256']!=a.source_sha256
                or S.sha(author['candidate'])!=a.source_sha256
                or hashlib_sha(author['fit_RAW'].encode())!=S.FIT):raise ValueError('Actual same-source saved/readback author and immutable own32 fit required')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        actor=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'];rig=bpy.data.objects['DragoniteNativeRig32']
        if S.actions_record(bpy)!=author['all_Actions']or S.digest(geometry(actor,rig))!=author['fitted785_1554_UV_normals24owners_geometry_sha256']:
            raise ValueError('Actual source Actions/785/1554/UV/24-owner fit changed')
        conversion=np.asarray(fit['authoring_to_runtime']);owners=np.asarray(fit['vertex_runtime_owners'],int)
        rest=np.asarray([(conversion@np.r_[np.asarray(actor.matrix_world@v.co),1])[:3]for v in actor.data.vertices])
        local=np.empty_like(rest)
        for owner in set(owners):
            ids=np.flatnonzero(owners==owner);inverse=np.linalg.inv(np.asarray(fit['joints'][owner]['bind_world_native']))
            local[ids]=rest[ids]@inverse[:3,:3].T+inverse[:3,3]
        packed=np.rint(local)
        if np.abs(packed).max()>32767:raise ValueError('Actual own native local vertices exceed signed16')
        sole={}
        for side in('L','R'):
            indices=np.flatnonzero(np.isin(owners,[fit['source_owner_to_runtime'][side+'FootJ'],fit['source_owner_to_runtime'][side+'ToeN']]))
            minimum=rest[indices,1].min();sole[side]=indices[rest[indices,1]<=minimum+.35]
            if not len(sole[side]):raise ValueError('Actual source foot/toe sole cloud missing')
        payload=dict(source_sha256=a.source_sha256,fit_sha256=S.FIT,all785_native_local_float=local.tolist(),all785_native_int16_positions=packed.astype(int).tolist(),
                     all785_runtime_owners=owners.tolist(),all1554_faces=[list(p.vertices)for p in actor.data.polygons],original_UV=[list(v.uv)for v in actor.data.uv_layers['OriginalDiffuseUV'].data],
                     source_corner_normals=[list(n.vector)for n in actor.data.corner_normals],sole_vertex_indices={s:v.tolist()for s,v in sole.items()},default_Size=DEFAULT_SIZE,
                     native_model_cache_material_File_not_emitted=True)
        (out/'fitted-native-position-study.json').write_bytes(S.encode(payload))
        maxima=dict(TOTAL=0.,motion=0.,rigid=0.,grounded_source_absolute_sole=0.,grounded_native_absolute_sole=0.,source_plant=0.,native_plant=0.)
        minimum_source=minimum_native=math.inf
        for slot,clip in CLIPS.items():
            binary=study/'animations'/(slot+'.bin')
            if S.sha(binary)!=author['new_clips'][slot]['sha256']:raise ValueError('Actual saved-source ordinary30 BIN changed')
            tracks=S.decode_clip(binary.read_bytes(),30);anchors={};start_source=start_native=None
            for q in range(clip['duration']*4+1):
                tick=q/4;source_frames=S.frames(bpy,rig,fit,bpy.data.actions[clip['action']],tick)
                obj=actor.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=obj.to_mesh()
                try:source=np.asarray([(conversion@np.r_[np.asarray(obj.matrix_world@v.co),1])[:3]for v in mesh.vertices])
                finally:obj.to_mesh_clear()
                native_frames=S.decoded_worlds(fit,tracks,tick);floating=transform(local,owners,source_frames);native_float=transform(local,owners,native_frames);native=transform(packed,owners,native_frames)
                metrics=dict(TOTAL=float(np.linalg.norm(source-native,axis=1).max())*DEFAULT_SIZE,
                             motion=float(np.linalg.norm(source-native_float,axis=1).max())*DEFAULT_SIZE,
                             rigid=float(np.linalg.norm(source-floating,axis=1).max())*DEFAULT_SIZE)
                minimum_source=min(minimum_source,float(source[:,1].min())*DEFAULT_SIZE);minimum_native=min(minimum_native,float(native[:,1].min())*DEFAULT_SIZE)
                contacts=[];travel=0. if slot=='IDLE'else tick*(2*STRIDE/clip['duration'])
                for side,ids in sole.items():
                    path=foot_path(slot,tick,side)
                    if not path['stance']:continue
                    source_absolute=abs(float(source[ids,1].min()))*DEFAULT_SIZE;native_absolute=abs(float(native[ids,1].min()))*DEFAULT_SIZE
                    source_world=source[ids].copy();native_world=native[ids].copy();source_world[:,2]+=travel;native_world[:,2]+=travel
                    cycle=0 if slot=='IDLE'else math.floor(tick/clip['duration']+(0 if side=='L'else .5));key=(side,cycle)
                    if key not in anchors:anchors[key]=(source_world.copy(),native_world.copy())
                    source_plant=float(np.linalg.norm(source_world-anchors[key][0],axis=1).max())*DEFAULT_SIZE
                    native_plant=float(np.linalg.norm(native_world-anchors[key][1],axis=1).max())*DEFAULT_SIZE
                    metrics['grounded_source_absolute_sole']=max(metrics.get('grounded_source_absolute_sole',0),source_absolute)
                    metrics['grounded_native_absolute_sole']=max(metrics.get('grounded_native_absolute_sole',0),native_absolute)
                    metrics['source_plant']=max(metrics.get('source_plant',0),source_plant);metrics['native_plant']=max(metrics.get('native_plant',0),native_plant)
                    contacts.append(dict(side=side,source_absolute_sole=source_absolute,native_absolute_sole=native_absolute,source_plant=source_plant,native_plant=native_plant))
                for name,value in metrics.items():maxima[name]=max(maxima[name],value)
                failed=[name for name,value in metrics.items()if value>(.003 if name=='rigid'else 2)]
                if float(source[:,1].min())*DEFAULT_SIZE< -2 or float(native[:,1].min())*DEFAULT_SIZE< -2:failed.append('body_floor')
                row=dict(slot=slot,tick=tick,metrics=metrics,grounded_sole_rows=contacts,failed=failed)
                result['rows'].append(row)
                if failed:result['violations'].append(row)
                if q==0:start_source,start_native=source.copy(),native.copy()
                if q==clip['duration']*4:
                    source_error=float(np.linalg.norm(source-start_source,axis=1).max())*DEFAULT_SIZE;native_error=float(np.linalg.norm(native-start_native,axis=1).max())*DEFAULT_SIZE
                    result['loops'].append(dict(slot=slot,source_loop_error=source_error,native_loop_error=native_error))
                    if max(source_error,native_error)>2:result['violations'].append(dict(slot=slot,failed=['loop'],source_error=source_error,native_error=native_error))
            save()
        if len(result['rows'])!=578 or len(result['loops'])!=2:raise ValueError('All578 actual quarters and both full loop endpoints required')
        if (S.actions_record(bpy)!=author['all_Actions']or S.sha(author['candidate'])!=a.source_sha256
                or any(S.sha(n)!=h for n,h in author['original_supplied_and_donor_inputs'].items())):raise ValueError('Read-only full audit changed reference/source inputs')
        result.update(pass_all=not result['violations'],source_sha256=a.source_sha256,author_sha256=a.author_sha256,actual_quarter_rows=578,
                      actual_all1554_fitted_surfaces_covered_by_all785_same_topology_vertices=True,maximum_errors=maxima,minimum_source_body_floor=minimum_source,
                      minimum_native_body_floor=minimum_native,default_actor_Size_applied_once=DEFAULT_SIZE,fitted_position_study_sha256=S.sha(out/'fitted-native-position-study.json'),
                      helper_sha256=S.sha(__file__),boundary='Decoded actual30-entry animation plus native int16 position study; emitted model/cache/File, native player, hardware filter and gameplay remain pending')
        save()
        if not result['pass_all']:raise ValueError('Actual full surface/sole/plant/loop/rigid bound violation; preserve every row, no waiver')
        print(json.dumps(dict(pass_all=True,quarters=578,source_Actions=2,descriptor_frames=32,ordinary_entries=30)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


def hashlib_sha(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


if __name__=='__main__':main()
