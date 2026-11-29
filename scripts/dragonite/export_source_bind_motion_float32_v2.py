"""Distinct matched native32 LINEAR study from unchanged actual source archives.

No Blender save or source reauthoring. Integer native targets are an explicit
bind transport of the actual source; all578 source clouds remain ground truth.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_codec_units_v2 as U
from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import native_model_data_v1 as D


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in('study','source-samples','source-root-review','typed16-witness','typed16-root-review','readiness','output'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-matched-source-bind-native32-LINEAR-export-v1',completed=False,pass_offline_codec=False,
        scene_saved=False,installed=False,native9_positive=None,native_full578_positive=None,clips={},rows=[],loops=[])
    try:
        X.require_frozen(a.readiness);author,fit,source,archive=U.require_source(a.source_samples,a.study,a.source_root_review)
        D.need(U.TYPED16_WITNESS_SHA is not None and D.sha(a.typed16_witness)==U.TYPED16_WITNESS_SHA,
            'Literal actual completed full578 typed16 witness required before separate32 candidate')
        D.need(D.sha(a.typed16_root_review)==U.TYPED16_ROOT_REVIEW_SHA,
            'Actual full578 typed16 root review required')
        reviewed=D.read(a.typed16_root_review)
        D.need(reviewed['schema']=='dragonite-root-typed16-unit-witness-review-v1' and
            reviewed['actual_witness_sha256']==U.TYPED16_WITNESS_SHA and
            reviewed['all578_rows_and_original_native16_packets_exact'] and
            reviewed['accepted_to_prepare_distinct_native32'] and not reviewed['native16_qualified'],
            'Actual typed-unit negative review required; no native16 acceptance')
        witness=D.read(a.typed16_witness)
        D.need(witness['schema']=='dragonite-typed16-source-bind-codec-witness-v1' and witness['measurement_completed'] and
            len(witness['rows'])==578 and witness['actual_source578_sha256']==U.SOURCE578_SHA and
            witness['actual_negative_export_sha256']==U.FAILED_EXPORT_SHA and
            witness['maximum_independent_native16_scalar_error']<=1e-6 and not witness['source_or_packet_modified'],
            'Actual corrected observer evidence required; no presumed codec/native pass')
        protected=dict(witness['protected_input_RAW_sha256'])
        protected[str(a.typed16_witness.resolve())]=U.TYPED16_WITNESS_SHA
        owners=archive['owners'];bind=np.asarray([j['bind_world_native']for j in fit['joints']]);rest=archive['source_native_rest']
        local=np.asarray([(np.linalg.inv(bind[int(o)])@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        (a.output/'animations').mkdir();maximum=0.;cursor=0
        for slot,clip in X.CLIPS.items():
            count=clip['duration']*4+1;target=archive['native_target_frames'][cursor:cursor+count:4]
            binary,report=U.encode_float32(fit,target,clip['duration'])
            path=a.output/'animations'/(slot+'.bin');path.write_bytes(binary)
            world,decoded=U.float_samples(binary,fit,clip['duration'])
            first=None;maximum_target_local=0.
            for q in range(count):
                point=(world[q,owners]@np.column_stack((local,np.ones(len(local))))[:,:,None])[:,:3,0]
                errors=np.linalg.norm(point-archive['source_native'][cursor+q],axis=1)*X.DEFAULT_SIZE;error=float(errors.max());maximum=max(maximum,error)
                result['rows'].append(dict(slot=slot,tick=q/4,ideal_float_local_continuous_native32_source_world_error=error,worst_vertex=int(errors.argmax())))
                if q%4==0:maximum_target_local=max(maximum_target_local,float(np.abs(world[q]-archive['native_target_frames'][cursor+q]).max()))
                if first is None:first=point.copy()
                if q==count-1:result['loops'].append(dict(slot=slot,error_world=float(np.linalg.norm(point-first,axis=1).max())*X.DEFAULT_SIZE))
            report.update(decoded=decoded,maximum_integer_target_global_matrix_difference=maximum_target_local)
            old=witness['actual_native16_packets'][slot]
            report['packet_and_AObj_channel_comparison']=dict(native16_bytes=old['bytes'],native32_bytes=len(binary),
                native16_AObj_channels=old['AObj_channel_count'],native32_AObj_channels=sum(len(r['channels'])for r in report['scripts']),
                actual_native_allocation_heap_and_performance_accepted=False)
            result['clips'][slot]=dict(action=clip['action'],path=str(path.resolve()),sha256=D.sha(path),bytes=len(binary),report=report)
            cursor+=count
        D.need(cursor==len(result['rows'])==578 and len(result['loops'])==2,'All578 actual source quarters and both loops required')
        X.require_frozen(a.readiness);D.need(all(D.sha(q)==h for q,h in protected.items()),'Original scene/source/reference packets changed')
        result.update(completed=True,pass_offline_codec=maximum<=2. and all(r['error_world']<=2. for r in result['loops']),
            maximum_ideal_float_local_continuous_codec_world_error=maximum,world_bound=2.,default_Size_once=1.25,native_flags=8,pointer_count=30,
            actual_source578_sha256=U.SOURCE578_SHA,actual_typed16_witness_sha256=U.TYPED16_WITNESS_SHA,
            actual_source_scene_sha256=author['candidate_sha256'],actual_author_sha256=D.sha(a.study/'authoring.json'),
            actual_source_bind_witness_sha256=U.B.WITNESS_SHA256,matched_Main_sha256=author['matched_Main_sha256'],
            matched_character_sha256=author['matched_character_sha256'],matched_profile_sha256=author['matched_profile_sha256'],
            source_all_Actions_preserved=True,source_geometry_pixels_rig_or_metadata_changed=False,
            old_native16_export_and_original_author_BINs_preserved=True,protected_input_RAW_sha256=protected,
            helper_sha256=D.sha(__file__),support_sha256=D.sha(U.__file__),
            packed_int16_native_grid_LUT_point_or_actual_CPU_qualified=False,
            boundary='Distinct AObjEvent32 LINEAR format; existing native16 packet negatives retained. Actual flag8 ordinary player/NULL/clock and both785 direct point queries still required')
        D.write(a.output/'matched-export.json',result)
        D.need(result['pass_offline_codec'],'Distinct Float32 codec still fails unchanged offline world2; preserve candidate and all original packets')
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'matched-export.json',result);raise


if __name__=='__main__':main()
