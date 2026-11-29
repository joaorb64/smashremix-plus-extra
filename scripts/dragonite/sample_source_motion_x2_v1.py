"""Independent evaluated source578 clouds, feet/floor/rigid/loop guards.

No native-pose substitution. Lossless Float64 clouds retain the actual saved
Blender evaluation for the separately executed ordinary native player audit.
"""
import argparse
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_x2_support as X
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.preview_runtime_texture256 import geometry


def rigid(points,owners,worlds):
    result=np.empty_like(points)
    for owner in set(owners):
        ids=np.flatnonzero(owners==owner);matrix=worlds[owner]
        result[ids]=points[ids]@matrix[:3,:3].T+matrix[:3,3]
    return result


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Coordinator existing sole resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('study','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-x2-independent-evaluated-source578-v1',pass_all=False,rows=[],violations=[],loops=[],native_executed=False)
    try:
        X.require_frozen(a.readiness);author,fit=X.require_author(a.study)
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        actor,rig=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'],bpy.data.objects['DragoniteNativeRig32']
        D.need(S.actions_record(bpy)==author['all_Actions'] and
            S.digest(geometry(actor,rig))==author['fitted785_1554_UV_normals24owners_geometry_sha256'],
            'Actual source Actions/geometry/rig/weights/UV/normals changed')
        conversion=np.asarray(fit['authoring_to_runtime']);owners=np.asarray(fit['vertex_runtime_owners'],int)
        rest=np.asarray([(conversion@np.r_[np.asarray(actor.matrix_world@v.co),1])[:3]for v in actor.data.vertices])
        local=np.empty_like(rest)
        for owner in set(owners):
            ids=np.flatnonzero(owners==owner);inverse=np.linalg.inv(fit['joints'][owner]['bind_world_native'])
            local[ids]=rest[ids]@inverse[:3,:3].T+inverse[:3,3]
        sole={}
        for side in ('L','R'):
            ids=np.flatnonzero(np.isin(owners,[fit['source_owner_to_runtime'][side+'FootJ'],fit['source_owner_to_runtime'][side+'ToeN']]))
            sole[side]=ids[rest[ids,1]<=rest[ids,1].min()+.70]
            D.need(len(sole[side])>0,'Own source foot/toe sole cloud required')
        clouds,frames,slot_ids,ticks=[],[],[],[]
        maximum=dict(rigid=0.,source_absolute_sole=0.,source_plant=0.)
        floor=math.inf
        for slot_id,(slot,clip)in enumerate(X.CLIPS.items()):
            D.need(D.sha(a.study/'animations'/(slot+'.bin'))==author['new_clips'][slot]['sha256'],'Actual source-exported ordinary30 BIN changed')
            anchors={};start=None
            for q in range(clip['duration']*4+1):
                tick=q/4;world=S.frames(bpy,rig,fit,bpy.data.actions[clip['action']],tick)
                evaluated=actor.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
                try:source=np.asarray([(conversion@np.r_[np.asarray(evaluated.matrix_world@v.co),1])[:3]for v in mesh.vertices],dtype=np.float64)
                finally:evaluated.to_mesh_clear()
                D.need(source.shape==(785,3) and np.isfinite(source).all(),'All785 actual evaluated source vertices required')
                metrics=dict(rigid=float(np.linalg.norm(source-rigid(local,owners,world),axis=1).max())*X.DEFAULT_SIZE)
                floor=min(floor,float(source[:,1].min())*X.DEFAULT_SIZE)
                contacts=[];travel=0. if slot=='IDLE'else tick*(2*X.STRIDE/clip['duration'])
                for side,ids in sole.items():
                    path=X.foot_path(slot,tick,side)
                    if not path['stance']:continue
                    absolute=abs(float(source[ids,1].min()))*X.DEFAULT_SIZE
                    source_world=source[ids].copy();source_world[:,2]+=travel
                    cycle=0 if slot=='IDLE'else math.floor(tick/clip['duration']+(0 if side=='L'else .5))
                    key=side,cycle
                    if key not in anchors:anchors[key]=source_world.copy()
                    plant=float(np.linalg.norm(source_world-anchors[key],axis=1).max())*X.DEFAULT_SIZE
                    metrics['source_absolute_sole']=max(metrics.get('source_absolute_sole',0),absolute)
                    metrics['source_plant']=max(metrics.get('source_plant',0),plant)
                    contacts.append(dict(side=side,absolute_sole=absolute,plant=plant))
                failed=[name for name,value in metrics.items()if value>(.003 if name=='rigid'else 2.)]
                if float(source[:,1].min())*X.DEFAULT_SIZE < -2.:failed.append('body_floor')
                row=dict(slot=slot,tick=tick,metrics=metrics,contacts=contacts,failed=failed)
                result['rows'].append(row)
                if failed:result['violations'].append(row)
                for name,value in metrics.items():maximum[name]=max(maximum[name],value)
                if start is None:start=source.copy()
                if q==clip['duration']*4:
                    error=float(np.linalg.norm(source-start,axis=1).max())*X.DEFAULT_SIZE
                    result['loops'].append(dict(slot=slot,error_world=error))
                    if error>2.:result['violations'].append(dict(slot=slot,failed=['source_loop'],error_world=error))
                clouds.append(source);frames.append(world);slot_ids.append(slot_id);ticks.append(tick)
        D.need(len(clouds)==578 and len(result['loops'])==2,'All385+193 quarters/two source loops required')
        path=a.output/'actual-source578-clouds.npz'
        np.savez_compressed(path,source_native=np.asarray(clouds,dtype=np.float64),source_frames=np.asarray(frames,dtype=np.float64),
            slot_id=np.asarray(slot_ids,dtype=np.uint8),tick=np.asarray(ticks,dtype=np.float64),owners=owners,
            source_native_rest=rest,source_local_rigid_reference=local,sole_L=sole['L'],sole_R=sole['R'])
        X.require_frozen(a.readiness)
        D.need(S.actions_record(bpy)==author['all_Actions'] and D.sha(author['candidate'])==author['candidate_sha256'],
               'Read-only source sampling changed saved source/Actions')
        result.update(pass_all=not result['violations'],actual_quarters=578,source_vertices=785,source_faces=1554,source_reference27=27,
            weighted_owners=24,actual_source_sha256=author['candidate_sha256'],actual_author_sha256=D.sha(a.study/'authoring.json'),
            source_clouds_sha256=D.sha(path),source_clouds_dtype='Float64_lossless',maximum_errors=maximum,minimum_body_floor_world=floor,
            Size_once=1.25,world_bound=2.,rigid_world_bound=.003,helper_sha256=D.sha(__file__),native_motion578_positive=None)
        D.write(a.output/'source578.json',result)
        D.need(result['pass_all'],'Actual source578 feet/floor/rigid/loop violation; preserve full clouds/rows')
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'source578.json',result);raise


if __name__=='__main__':main()
