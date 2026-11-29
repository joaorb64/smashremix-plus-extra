"""Matched ordinary30 re-export from the unchanged authored source/Actions.

Only bind-frame transport changes. Native16 encoder/reader/control semantics
remain the existing ones; native LUT/player/point behavior is a future gate.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
from scripts.blitz_humanoid.animation import encode_track,pack_pose
from scripts.dragonite import source_bind_transport_x2_v1 as B
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.preview_runtime_texture256 import geometry


def write_clip(bpy,rig,fit,action,duration,source_bind,source_reference):
    order=S.traversal(fit);rest=[dict(r['bind_local_values'])for r in fit['joints']]
    values=[{k:[]for k in JA.EDITABLE}for _ in rest];previous=[dict(v)for v in rest]
    target_frames=[];maximum_local_matrix_difference=0.
    for tick in range(duration+1):
        source_world=np.asarray(S.frames(bpy,rig,fit,action,tick))
        D.need(np.array_equal(source_world,source_reference[4*tick]),'Same-scene integer frames changed before matched export')
        world=B.native_targets(source_world,source_bind,fit);target_frames.append(world)
        for row in fit['joints']:
            i,parent=row['index'],row['parent'];local=world[i]if parent is None else np.linalg.inv(world[parent])@world[i]
            value=JA.decompose(local,previous[i]);previous[i]=value
            maximum_local_matrix_difference=max(maximum_local_matrix_difference,float(np.abs(JA.matrix(value)-local).max()))
            pack_pose([value[k]for k in JA.EDITABLE])
            for k in JA.EDITABLE:values[i][k].append(value[k])
    scripts=[];null=[]
    for slot,i in enumerate(order):
        row=fit['joints'][i]
        if row['original_carrier_index']in(5,14,27):scripts.append(None);null.append(i);continue
        if i==0:
            scripts.append(encode_track([pack_pose([rest[i][k]for k in JA.EDITABLE])]*(duration+1),loop=True));continue
        tracks={JA.NAMES.index(k):seq for k,seq in values[i].items()if max(abs(v-rest[i][k])for v in seq)>JA.tol(k,rest[i][k])}
        if not tracks:scripts.append(None);null.append(i)
        else:scripts.append(FT.encode_linear(tracks,list(range(duration+1)),loop=True))
    binary=FT.write_file(scripts);binary+=bytes((-len(binary))%4);S.decode_clip(binary,len(order))
    return binary,dict(pointer_count=len(order),native_frame_order=order,static_NULL_runtime_frames=null,duration_ticks=duration,loop=True,
        native_flags=0,source_fps=60,native_carrier_helper_local_contract_unchanged=True,
        original_native_script_two_periods_scalar_exact=True,
        maximum_local_target_TRS_reconstruction_model_difference=maximum_local_matrix_difference,
        source_bind_transport='actual_source_world @ inverse(actual_Blender_bind) @ native_profile_bind',
        codec='Unchanged figatree.encode_linear/write_file and existing selective native16 track rules')


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in('study','source-samples','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-matched-source-bind-ordinary30-export-v1',completed=False,pass_offline_codec=False,
        scene_saved=False,installed=False,actual_native9_positive=None,actual_native_full578_positive=None,clips={})
    try:
        X.require_frozen(a.readiness);author,fit,source,archive=B.require_samples(a.source_samples,a.study)
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        rig,actor=bpy.data.objects['DragoniteNativeRig32'],bpy.data.objects['DragoniteNativeFit256_CANDIDATE']
        D.need(S.actions_record(bpy)==author['all_Actions'] and
            S.digest(geometry(actor,rig))==author['fitted785_1554_UV_normals24owners_geometry_sha256'],
            'Original source Actions/geometry/weights/UV/normals changed')
        source_bind=B.measured_source_bind(rig,fit,D.read(B.WITNESS));(a.output/'animations').mkdir()
        old_packets={str(a.study/'animations'/(slot+'.bin')):author['new_clips'][slot]['sha256']for slot in X.CLIPS}
        D.need(all(D.sha(k)==h for k,h in old_packets.items()),'Original untransported BIN references changed')
        owners=archive['owners'];bind=np.asarray([r['bind_world_native']for r in fit['joints']])
        rest=archive['source_native_rest'];local=np.asarray([(np.linalg.inv(bind[int(o)])@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        codec_rows=[];cursor=0;maximum=0.;loop_rows=[]
        for slot,clip in X.CLIPS.items():
            count=clip['duration']*4+1
            binary,report=write_clip(bpy,rig,fit,bpy.data.actions[clip['action']],clip['duration'],source_bind,archive['source_frames'][cursor:cursor+count])
            path=a.output/'animations'/(slot+'.bin');path.write_bytes(binary);tracks=S.decode_clip(binary,30)
            first=None
            for q in range(count):
                world=np.asarray(S.decoded_worlds(fit,tracks,q/4));point=(world[owners]@np.column_stack((local,np.ones(len(local))))[:,:,None])[:,:3,0]
                error=float(np.linalg.norm(point-archive['source_native'][cursor+q],axis=1).max())*X.DEFAULT_SIZE
                maximum=max(maximum,error);codec_rows.append(dict(slot=slot,tick=q/4,ideal_profile_bind_float_local_continuous_codec_world_error=error))
                if first is None:first=point.copy()
                if q==count-1:loop_rows.append(dict(slot=slot,error_world=float(np.linalg.norm(point-first,axis=1).max())*X.DEFAULT_SIZE))
            result['clips'][slot]=dict(action=clip['action'],path=str(path.resolve()),sha256=D.sha(path),bytes=len(binary),report=report)
            cursor+=count
        D.need(cursor==len(codec_rows)==578 and len(loop_rows)==2,'All same-source578 quarters and two LOOP joins required')
        X.require_frozen(a.readiness)
        D.need(D.sha(author['candidate'])==author['candidate_sha256'] and S.actions_record(bpy)==author['all_Actions'] and
            S.digest(geometry(actor,rig))==author['fitted785_1554_UV_normals24owners_geometry_sha256'] and
            all(D.sha(k)==h for k,h in old_packets.items()),'Matched export altered original scene/Actions/art or old packets')
        result.update(completed=True,pass_offline_codec=maximum<=2. and all(r['error_world']<=2. for r in loop_rows),
            maximum_ideal_float_local_continuous_codec_world_error=maximum,rows=codec_rows,loops=loop_rows,world_bound=2.,
            actual_source578_sha256=B.ACTUAL_CORRECTED_SOURCE578_SHA256,actual_author_sha256=D.sha(a.study/'authoring.json'),
            actual_source_scene_sha256=author['candidate_sha256'],actual_source_bind_witness_sha256=B.WITNESS_SHA256,
            matched_Main_sha256=author['matched_Main_sha256'],matched_character_sha256=author['matched_character_sha256'],
            matched_profile_sha256=author['matched_profile_sha256'],default_Size_once=1.25,old_untransported_BINs_preserved=old_packets,
            source_all_Actions_preserved=True,source_geometry_pixels_rig_or_metadata_changed=False,helper_sha256=D.sha(__file__),
            packed_int16_native_grid_LUT_point_or_actual_CPU_qualified=False,
            boundary='Offline ideal float-local continuous codec check only; actual packed LUT/native9 then full578/feet/floor/loop remain mandatory')
        D.write(a.output/'matched-export.json',result)
        D.need(result['pass_offline_codec'],'Matched bind export violates unchanged offline world2 or LOOP bound; preserve all new/old packets')
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'matched-export.json',result);raise


if __name__=='__main__':main()
