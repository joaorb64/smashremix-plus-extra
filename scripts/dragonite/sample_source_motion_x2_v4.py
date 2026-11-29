"""Independent evaluated source578 clouds, feet/floor/rigid/loop guards.

No native-pose substitution. Lossless Float64 clouds retain the actual saved
Blender evaluation for the separately executed ordinary native player audit.
"""
import argparse
import hashlib
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import source_bind_transport_x2_v1 as B
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.preview_runtime_texture256 import geometry


def rigid(points,owners,worlds):
    result=np.empty_like(points)
    for owner in set(owners):
        ids=np.flatnonzero(owners==owner);matrix=worlds[owner]
        result[ids]=points[ids]@matrix[:3,:3].T+matrix[:3,3]
    return result


def captured_materials(actor):
    result=[]
    for material in actor.data.materials:
        nodes=[]
        for node in material.node_tree.nodes if material.use_nodes else []:
            row=dict(type=node.type,name=node.name)
            if node.type=='TEX_IMAGE':
                image=node.image
                row.update(interpolation=node.interpolation,extension=node.extension,
                    image=None if image is None else dict(name=image.name,size=list(image.size),
                        packed_sha256=None if image.packed_file is None else hashlib.sha256(image.packed_file.data).hexdigest(),
                        colorspace=image.colorspace_settings.name))
            if node.type=='BSDF_PRINCIPLED':
                row.update(roughness=float(node.inputs['Roughness'].default_value),
                    metallic=float(node.inputs['Metallic'].default_value),alpha=float(node.inputs['Alpha'].default_value),
                    Base_Color=list(node.inputs['Base Color'].default_value))
            nodes.append(row)
        links=[] if not material.use_nodes else sorted((link.from_node.type,link.from_socket.name,link.to_node.type,link.to_socket.name)
            for link in material.node_tree.links)
        result.append(dict(name=material.name,use_nodes=material.use_nodes,use_backface_culling=material.use_backface_culling,
            surface_render_method=getattr(material,'surface_render_method',None),nodes=nodes,links=links))
    return dict(materials=result,polygon_material_indices=[p.material_index for p in actor.data.polygons],
        active_UV=None if actor.data.uv_layers.active is None else actor.data.uv_layers.active.name)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Coordinator existing sole resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('study','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-x2-actual-source-bind-evaluated-source578-v2',pass_all=False,rows=[],violations=[],loops=[],native_executed=False)
    try:
        X.require_frozen(a.readiness);author,fit,witness=B.require_witness(a.study)
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        actor,rig=bpy.data.objects['DragoniteNativeFit256_CANDIDATE'],bpy.data.objects['DragoniteNativeRig32']
        D.need(S.actions_record(bpy)==author['all_Actions'] and
            S.digest(geometry(actor,rig))==author['fitted785_1554_UV_normals24owners_geometry_sha256'],
            'Actual source Actions/geometry/rig/weights/UV/normals changed')
        conversion=np.asarray(fit['authoring_to_runtime']);owners=np.asarray(fit['vertex_runtime_owners'],int)
        rest=np.asarray([(conversion@np.r_[np.asarray(actor.matrix_world@v.co),1])[:3]for v in actor.data.vertices])
        actual_bind=B.measured_source_bind(rig,fit,witness)
        local=np.empty_like(rest)
        for owner in set(owners):
            ids=np.flatnonzero(owners==owner);inverse=np.linalg.inv(actual_bind[owner])
            local[ids]=rest[ids]@inverse[:3,:3].T+inverse[:3,3]
        sole={}
        for side in ('L','R'):
            ids=np.flatnonzero(np.isin(owners,[fit['source_owner_to_runtime'][side+'FootJ'],fit['source_owner_to_runtime'][side+'ToeN']]))
            sole[side]=ids[rest[ids,1]<=rest[ids,1].min()+.70]
            D.need(len(sole[side])>0,'Own source foot/toe sole cloud required')
        clouds,frames,slot_ids,ticks=[],[],[],[]
        native_targets=[]
        source_normals=[];material_capture=captured_materials(actor)
        axis=conversion[:3,:3]/fit['uniform_native_units_per_source_unit']
        maximum=dict(rigid=0.,source_absolute_sole=0.,source_plant=0.)
        floor=math.inf
        for slot_id,(slot,clip)in enumerate(X.CLIPS.items()):
            D.need(D.sha(a.study/'animations'/(slot+'.bin'))==author['new_clips'][slot]['sha256'],'Actual source-exported ordinary30 BIN changed')
            anchors={};start=None
            for q in range(clip['duration']*4+1):
                tick=q/4;world=S.frames(bpy,rig,fit,bpy.data.actions[clip['action']],tick)
                evaluated=actor.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
                try:
                    source=np.asarray([(conversion@np.r_[np.asarray(evaluated.matrix_world@v.co),1])[:3]for v in mesh.vertices],dtype=np.float64)
                    normal_world=np.linalg.inv(np.asarray(evaluated.matrix_world)[:3,:3]).T
                    normals=np.asarray([tuple(n.vector)for n in mesh.corner_normals],dtype=np.float64)@normal_world.T@axis.T
                    lengths=np.linalg.norm(normals,axis=1)
                    D.need(normals.shape==(4662,3) and np.isfinite(normals).all() and np.all(lengths>0),
                           'Complete finite actually evaluated source corner normals required')
                    source_normals.append(normals/lengths[:,None])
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
                native_targets.append(B.native_targets(world,actual_bind,fit))
        D.need(len(clouds)==578 and len(result['loops'])==2,'All385+193 quarters/two source loops required')
        path=a.output/'actual-source578-clouds.npz'
        np.savez_compressed(path,source_native=np.asarray(clouds,dtype=np.float64),source_frames=np.asarray(frames,dtype=np.float64),
            slot_id=np.asarray(slot_ids,dtype=np.uint8),tick=np.asarray(ticks,dtype=np.float64),owners=owners,
            source_native_rest=rest,source_local_rigid_reference=local,sole_L=sole['L'],sole_R=sole['R'],
            source_native_normals=np.asarray(source_normals,dtype=np.float64),
            source_actual_bind=actual_bind,native_target_frames=np.asarray(native_targets,dtype=np.float64))
        previous=np.load(B.FAILED_SOURCE578.parent/'actual-source578-clouds.npz',allow_pickle=False)
        source_exact=all(np.array_equal(previous[name],value)for name,value in
            (('source_native',np.asarray(clouds)),('source_frames',np.asarray(frames)),('source_native_normals',np.asarray(source_normals))))
        D.need(source_exact,'Corrected observer changed actual evaluated source positions/normals/frames')
        X.require_frozen(a.readiness)
        D.need(S.actions_record(bpy)==author['all_Actions'] and D.sha(author['candidate'])==author['candidate_sha256'],
               'Read-only source sampling changed saved source/Actions')
        result.update(pass_all=not result['violations'],actual_quarters=578,source_vertices=785,source_faces=1554,source_reference27=27,
            weighted_owners=24,actual_source_sha256=author['candidate_sha256'],actual_author_sha256=D.sha(a.study/'authoring.json'),
            source_clouds_sha256=D.sha(path),source_clouds_dtype='Float64_lossless',maximum_errors=maximum,minimum_body_floor_world=floor,
            Size_once=1.25,world_bound=2.,rigid_world_bound=.003,helper_sha256=D.sha(__file__),native_motion578_positive=None,
            actual_evaluated_source_corner_normals578_4662=True,source_material_capture=material_capture,
            source_normal_dtype='Float64_lossless',source_movie_data_added_without_pose_or_physical_guard_changes=True,
            actual_source_bind_witness_sha256=B.WITNESS_SHA256,
            all_fresh_source578_positions_normals_and_frames_bit_exact_failed_reference=source_exact,
            native_targets_separately_archived_not_substituted_for_source=True,
            native_target_formula='actual_source_world @ inverse(actual_Blender_source_bind) @ native_profile_bind',
            source_Actions_mesh_UV_materials_or_weights_changed=False,scene_saved=False)
        D.write(a.output/'source578.json',result)
        D.need(result['pass_all'],'Actual source578 feet/floor/rigid/loop violation; preserve full clouds/rows')
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'source578.json',result);raise


if __name__=='__main__':main()
