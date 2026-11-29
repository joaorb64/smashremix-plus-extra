"""Actual reviewed native32 export, pending source-only visuals/native budget.

No old author BIN can stand in for the separately transported matched export.
All future positives remain unset until their actual jobs and root review.
"""
from pathlib import Path
import json
import math
import numpy as np
from scripts.dragonite import source_bind_transport_x2_v2 as B
from scripts.dragonite import motion_codec_units_v2 as U
from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import native_model_data_v1 as D

ROOT=Path(__file__).resolve().parents[2]
ACTUAL_SOURCE578_SHA256='08f672d6759e4815d48b96db758cc2ecad81a91184d23ab84ceea3949fbaff07'
ACTUAL_SOURCE_ROOT_REVIEW_SHA256='437d7e011c54361bd2e377d3ca75852605064397bb01482aa886ce685ef360d4'
ACTUAL_TYPED16_WITNESS_SHA256='e8dccec19709a700e12e75dcfcf66dfedde96395dae0d11b998f82a402c32930'
ACTUAL_TYPED16_ROOT_REVIEW_SHA256='a8dbed06e9f1dc894323a39d767034992fb97fcb734fc51f3f546c7c99deca67'
ACTUAL_FLOAT32_EXPORT_ROOT_REVIEW_SHA256='02fc2ebff2aaae8b0e7fca7061810aabd97b4600a1d38d168fe72e4f454f45c9'
EXPECTED_FLOAT32_EXPORT_HELPER_SHA256='672acf06030f4e4f57d9f930b27d9317041e358d9e93d83a36ae1106801a64bb'
EXPECTED_CODEC_UNITS_HELPER_SHA256='d4640cde193495f11479d03937e4faada6a61a34aaf0f358f7062e8e8d5bb3be'
ACTUAL_MATCHED_EXPORT_SHA256='da7b1df4c2482ed13ec084b7b0f5ae527edd1ec576fdb4bfcb1d6ad4189c317d'
ACTUAL_SOURCE_MOVIES_SHA256='55d53dfa14f483bd1fc3b463724f976db5cbc9d405e05aecf938a102e97b3069'
ACTUAL_SOURCE_VISUAL_ROOT_REVIEW_SHA256='6f46bd472a6b84e0eecbf712312f0fb9314f0867921615cd9dc03e6943f5ac04'
ACTUAL_NATIVE9_HI_SHA256=None
ACTUAL_NATIVE9_LO_SHA256=None
ACTUAL_NATIVE9_ROOT_REVIEW_SHA256=None
ACTUAL_FULL_BUDGET_SHA256=None


def require_inputs(a):
    D.need(all(pin is not None for pin in(ACTUAL_TYPED16_WITNESS_SHA256,ACTUAL_TYPED16_ROOT_REVIEW_SHA256,
        ACTUAL_FLOAT32_EXPORT_ROOT_REVIEW_SHA256,EXPECTED_FLOAT32_EXPORT_HELPER_SHA256)),
        'Actual completed typed16 diagnosis and reviewed distinct Float32 export pins remain unset')
    extra_protected={}
    for path,pin in((a.source_root_review,ACTUAL_SOURCE_ROOT_REVIEW_SHA256),
        (a.typed16_witness,ACTUAL_TYPED16_WITNESS_SHA256),(a.typed16_root_review,ACTUAL_TYPED16_ROOT_REVIEW_SHA256),
        (a.matched_export_root_review,ACTUAL_FLOAT32_EXPORT_ROOT_REVIEW_SHA256)):
        D.need(D.sha(path)==pin,'Actual typed16/native32 root prerequisite changed')
        extra_protected[str(path.resolve())]=pin
    typed=D.read(a.typed16_witness);typed_review=D.read(a.typed16_root_review);export_review=D.read(a.matched_export_root_review)
    source_review=D.read(a.source_root_review)
    D.need(source_review['schema']=='dragonite-root-actual-source-bind578-review-v1' and source_review['pass_source578'] and
        source_review['actual_source578_sha256']==ACTUAL_SOURCE578_SHA256 and source_review['actual_exit']==0 and
        source_review['all578_positions_normals_frames_rest_owners_soles_and_times_bit_exact_failed_reference'] and
        source_review['actual_native_targets_separate'] and source_review['both_source_loop_errors_zero'] and
        not source_review['native9_full578_codec_source_movies_or_functional_qualified'],
        'Actual fresh-source578 root review required; no source movies/native qualification inferred')
    D.need(D.sha(U.__file__)==EXPECTED_CODEC_UNITS_HELPER_SHA256 and
        D.sha(ROOT/'scripts/dragonite/export_source_bind_motion_float32_v2.py')==EXPECTED_FLOAT32_EXPORT_HELPER_SHA256,
        'Exact executed U2/E2 support and exporter required')
    extra_protected[str(Path(U.__file__).resolve())]=EXPECTED_CODEC_UNITS_HELPER_SHA256
    extra_protected[str((ROOT/'scripts/dragonite/export_source_bind_motion_float32_v2.py').resolve())]=EXPECTED_FLOAT32_EXPORT_HELPER_SHA256
    D.need(typed['schema']=='dragonite-typed16-source-bind-codec-witness-v1' and typed['measurement_completed'] and
        len(typed['rows'])==578 and typed['actual_source578_sha256']==U.SOURCE578_SHA and
        typed['actual_negative_export_sha256']==U.FAILED_EXPORT_SHA and typed['maximum_independent_native16_scalar_error']<=1e-6 and
        typed['both_complete_native16_quarter_scalar_periods_exact'] and not typed['source_or_packet_modified'],
        'Actual complete578 correctly typed native16 diagnosis required; no native16 pass inferred')
    D.need(typed_review['schema']=='dragonite-root-typed16-unit-witness-review-v1' and
        typed_review['actual_witness_sha256']==ACTUAL_TYPED16_WITNESS_SHA256 and
        typed_review['all578_rows_and_original_native16_packets_exact'] and typed_review['accepted_to_prepare_distinct_native32'] and
        not typed_review['native16_qualified'],'Actual diagnosis root review required')
    D.need(export_review['schema']=='dragonite-root-source-bind-native32-export-review-v1' and
        export_review['actual_export_sha256']==ACTUAL_MATCHED_EXPORT_SHA256 and
        export_review['actual_source578_sha256']==U.SOURCE578_SHA and
        export_review['all578_rows_two_packets_and_loops_exact'] and export_review['native_flags8_pointer30_SetAnim14_verified'] and
        export_review['accepted_for_actual_native9'] and not export_review['actual_native_motion_qualified'],
        'Actual distinct Float32 full578 export root review required, not a proposed-positive pin')
    D.need(ACTUAL_SOURCE578_SHA256 is not None and ACTUAL_MATCHED_EXPORT_SHA256 is not None and
        ACTUAL_SOURCE_MOVIES_SHA256 is not None and ACTUAL_SOURCE_VISUAL_ROOT_REVIEW_SHA256 is not None,
        'Literal actual corrected578/matched-export/source-movies/root positives are unset')
    for path,pin in((a.source_samples,ACTUAL_SOURCE578_SHA256),(a.matched_export,ACTUAL_MATCHED_EXPORT_SHA256),
        (a.source_movies,ACTUAL_SOURCE_MOVIES_SHA256),(a.source_visual_root_review,ACTUAL_SOURCE_VISUAL_ROOT_REVIEW_SHA256)):
        D.need(D.sha(path)==pin,'Actual corrected-motion prerequisite changed: '+str(path))
    author,fit,witness=B.require_witness(a.study)
    source,export,movies,review=map(D.read,(a.source_samples,a.matched_export,a.source_movies,a.source_visual_root_review))
    D.need(source['schema']=='dragonite-x2-actual-source-bind-evaluated-source578-v2' and source['pass_all'] and
        source['actual_quarters']==578 and source['actual_source_sha256']==author['candidate_sha256'] and
        source['actual_author_sha256']==D.sha(a.study/'authoring.json') and source['actual_source_bind_witness_sha256']==B.WITNESS_SHA256 and
        source['helper_sha256']==D.sha(ROOT/'scripts/dragonite/sample_source_motion_x2_v4.py') and
        source['native_target_formula']=='actual_source_world @ inverse(actual_Blender_source_bind) @ native_profile_bind' and
        source['actual_evaluated_source_corner_normals578_4662'] and
        source['native_targets_separately_archived_not_substituted_for_source'] and
        source['all_fresh_source578_positions_normals_and_frames_bit_exact_failed_reference'] and
        source['maximum_errors']['rigid']<=.003 and source['minimum_body_floor_world']>=-2. and
        not source['violations'] and len(source['loops'])==2 and all(r['error_world']<=2. for r in source['loops']) and
        not source['native_executed'],'Actual fresh source physical578 at unchanged bounds required')
    expected=[(slot,q/4)for slot,c in X.CLIPS.items()for q in range(4*c['duration']+1)]
    D.need([(r['slot'],r['tick'])for r in source['rows']]==expected,'Complete source578 identities/order required')
    cloud_path=a.source_samples.parent/'actual-source578-clouds.npz'
    D.need(D.sha(cloud_path)==source['source_clouds_sha256'],'Actual lossless source cloud archive changed')
    with np.load(cloud_path,allow_pickle=False)as archive:cloud={k:archive[k]for k in archive.files}
    for key,shape in(('source_native',(578,785,3)),('source_frames',(578,32,4,4)),('native_target_frames',(578,32,4,4)),
        ('source_actual_bind',(32,4,4)),('source_native_normals',(578,4662,3))):
        D.need(cloud[key].shape==shape and cloud[key].dtype==np.float64 and np.isfinite(cloud[key]).all(),
            'Complete actual Float64 source/bind/target/normal data required: '+key)
    D.need(np.array_equal(cloud['source_actual_bind'],np.asarray(witness['actual_saved_Blender_bind_native'])),
        'Actual source bind differs from witness')
    D.need(export['schema']=='dragonite-matched-source-bind-native32-LINEAR-export-v1' and export['completed'] and
        export['pass_offline_codec'] and not export['scene_saved'] and not export['installed'] and
        not export['packed_int16_native_grid_LUT_point_or_actual_CPU_qualified'] and
        export['actual_source578_sha256']==ACTUAL_SOURCE578_SHA256 and export['actual_source_scene_sha256']==author['candidate_sha256'] and
        export['actual_author_sha256']==D.sha(a.study/'authoring.json') and export['actual_source_bind_witness_sha256']==B.WITNESS_SHA256 and
        export['helper_sha256']==EXPECTED_FLOAT32_EXPORT_HELPER_SHA256 and
        export['support_sha256']==EXPECTED_CODEC_UNITS_HELPER_SHA256 and
        export['actual_typed16_witness_sha256']==ACTUAL_TYPED16_WITNESS_SHA256 and export['native_flags']==8 and export['pointer_count']==30 and
        export['matched_Main_sha256']==author['matched_Main_sha256'] and export['matched_character_sha256']==author['matched_character_sha256'] and
        export['matched_profile_sha256']==author['matched_profile_sha256'] and export['default_Size_once']==1.25 and
        export['source_all_Actions_preserved'] and not export['source_geometry_pixels_rig_or_metadata_changed'] and
        len(export['rows'])==578 and export['maximum_ideal_float_local_continuous_codec_world_error']<=2. and
        len(export['loops'])==2 and all(r['error_world']<=2. for r in export['loops']),
        'Actual same-scene distinct native32 export required; original/native16 BINs are not this export')
    packets={};protected={str(q.resolve()):D.sha(q)for q in(a.source_samples,cloud_path,a.matched_export,a.source_movies,a.source_visual_root_review)}
    D.need(set(export['clips'])==set(X.CLIPS),'Both transported clips required')
    for slot,spec in X.CLIPS.items():
        row=export['clips'][slot];path=Path(row['path']);report=row['report']
        D.need(path.resolve()!= (a.study/'animations'/(slot+'.bin')).resolve() and D.sha(path)==row['sha256'] and
            row['action']==spec['action'] and report['pointer_count']==30 and report['native_flags']==8 and
            report['duration_ticks']==spec['duration'] and report['loop'] and report['source_fps']==60 and
            report['decoded']['all_native32_integer_reader_parity'] and report['decoded']['two_complete_scalar_periods_exact'] and
            report['original_native_helper_local_contract_unchanged'] and report['native_frame_order']==S.traversal(fit) and
            report['source_bind_transport']=='actual_source_world @ inverse(actual_Blender_bind) @ native_profile_bind',
            'Actual raw-Float32 packet path/bytes/30-array/flag8/control/LOOP contract required')
        packets[slot]=path;protected[str(path.resolve())]=row['sha256']
    D.need(export['old_native16_export_and_original_author_BINs_preserved'] and
        all(D.sha(p)==h for p,h in export['protected_input_RAW_sha256'].items()),
        'Original negative native16 and author packets or source inputs changed')
    protected.update(export['protected_input_RAW_sha256']);protected.update(extra_protected)
    D.need(movies['schema']=='dragonite-four-source-only-full-movies-v1' and movies['pass_all'] and
        movies['actual_RAW_frames']==292 and movies['complete_contact_boards']==12 and len(movies['movies'])==4 and
        movies['source578_sha256']==ACTUAL_SOURCE578_SHA256 and movies['native578_hi_sha256']is None and movies['native578_lo_sha256']is None and
        not movies['native_display_GPU_or_functional_accepted'],'Actual full source-only movies required before native motion')
    D.need(review['schema']=='dragonite-source-bind-source-only-movie-root-review-v1' and
        review['actual_encoding_sha256']==ACTUAL_SOURCE_MOVIES_SHA256 and review['actual_source578_sha256']==ACTUAL_SOURCE578_SHA256 and
        review['actual_scene_sha256']==author['candidate_sha256'] and review['all12_complete_boards_personally_viewed'] and
        review['all_RAW_and_actual_decode_frames_and_timing_verified'] and review['accepted_for_native_motion_preparation'] and
        not review['native_full578_qualified'],'Actual source-only visual review required; proposed review is not acceptance')
    for path,h in movies['protected_input_RAW_sha256'].items():D.need(D.sha(path)==h,'Actual source movie input changed: '+path);protected[path]=h
    keys=set()
    for row in movies['movies']:
        key=row['slot'],row['mode'],row['view'];D.need(key not in keys,'Duplicate actual source movie');keys.add(key)
        D.need(key in{(s,'source',v)for s in X.CLIPS for v in('front','side')} and row['indexed_to_decoded_timeline_exact'] and
            row['duration_ms']==(1600 if row['slot']=='IDLE'else 800),'Actual complete source movie identities/timing differ')
        for path,h in[(row['GIF'],row['GIF_sha256'])]+[(r['path'],r['sha256'])for r in row['contact_boards']+row['actual_decoded']]:
            D.need(D.sha(path)==h,'Actual source movie artifact changed: '+path);protected[path]=h
    return author,fit,source,cloud,export,packets,protected


def require_full_budget(a):
    pins=(ACTUAL_NATIVE9_HI_SHA256,ACTUAL_NATIVE9_LO_SHA256,ACTUAL_NATIVE9_ROOT_REVIEW_SHA256,ACTUAL_FULL_BUDGET_SHA256)
    D.need(all(isinstance(p,str) and len(p)==64 for p in pins),'Full578 waits for actual9 hi/lo/root and measured-budget literal pins')
    paths=(a.smoke_hi,a.smoke_lo,a.smoke_root_review,a.full_budget)
    D.need(all(path is not None and D.sha(path)==pin for path,pin in zip(paths,pins)),'Actual full-run prerequisites changed')
    smoke={detail:D.read(path)for detail,path in((1,a.smoke_hi),(2,a.smoke_lo))};review=D.read(a.smoke_root_review);budget=D.read(a.full_budget)
    for detail,p in smoke.items():
        D.need(p['schema']=='dragonite-transported-bind-real-native32-quarter-motion-v2' and p['pass_requested_scope'] and
            not p['full578_passed'] and p['requested_quarters']==9 and p['detail']==detail and len(p['rows'])==9 and not p['violations'] and
            p['actual_source578_sha256']==ACTUAL_SOURCE578_SHA256 and p['actual_matched_export_sha256']==ACTUAL_MATCHED_EXPORT_SHA256 and
            p['actual_candidate_sha256']==X.ACTUAL_X2_CANDIDATE_SHA256 and
            p['actual_source_visual_review_sha256']==ACTUAL_SOURCE_VISUAL_ROOT_REVIEW_SHA256 and
            p['helper_sha256']==D.sha(ROOT/'scripts/dragonite/probe_source_bind_motion_float32_native_v4.py') and
            p['native_point_all785'] and p['actual_motion_flags']==8 and p['Size_once']==1.25 and p['world_bound']==2. and
            p['direct_packed_point_calls']==p['direct_float_local_point_calls']==9*785 and
            p['native_world_basis_queries']==9*24 and p['elapsed_seconds']>0 and len(p['timing']['rows'])==9,
            'Actual full nine-row/two785-query smoke in each detail required')
        path=(a.smoke_hi if detail==1 else a.smoke_lo).parent/'actual-native-motion-clouds.npz'
        D.need(D.sha(path)==p['actual_native_clouds_sha256'],'Actual native9 lossless point archive changed')
    D.need(review['schema']=='dragonite-transported-native32-9-paired-root-review-v1' and
        review['actual_hi_sha256']==ACTUAL_NATIVE9_HI_SHA256 and review['actual_lo_sha256']==ACTUAL_NATIVE9_LO_SHA256 and
        review['all18_rows_clouds_and_frozen_inputs_exact'] and review['accepted_for_full578'] and not review['full578_qualified'],
        'Actual paired smoke/root review required')
    D.need(budget['schema']=='dragonite-actual-native32-9-derived-full578-budget-v1' and budget['root_reviewed'] and
        budget['actual_hi_smoke_sha256']==ACTUAL_NATIVE9_HI_SHA256 and budget['actual_lo_smoke_sha256']==ACTUAL_NATIVE9_LO_SHA256 and
        budget['requested_full_rows_per_detail']==578 and budget['packed_and_float_queries_per_row']==[785,785] and
        budget['no_point_or_row_trimming'] and budget['timing_uncertainty_for_Walk_and_loop_playback_declared'],
        'Actual observed9-derived full per-detail budget required, not the old7200 default')
    for detail,p in smoke.items():
        q=budget['details'][str(detail)];timing=p['timing']['rows'];peak=max(r['elapsed_seconds']for r in timing)
        # Prefix-only evidence is not a worst-case Walk benchmark. Require an
        # explicit conservative factor and retain that uncertainty in root review.
        factor=q['prefix_to_full_row_safety_factor']
        D.need(type(factor)in(int,float) and math.isfinite(factor) and factor>=4,'Full-run row safety factor must reflect prefix uncertainty')
        reserve=578*peak*factor+4*p['elapsed_seconds']
        D.need(type(q['timeout_seconds'])is int and q['timeout_seconds']>=math.ceil(reserve) and
            q['observed9_peak_row_seconds']==peak and
            type(q['estimated_full_seconds'])in(int,float) and math.isfinite(q['estimated_full_seconds']) and
            q['timeout_seconds']>=q['estimated_full_seconds']>0,'Measured per-detail full budget is incomplete or undersized')
    protected={str(p.resolve()):D.sha(p)for p in paths}
    for p in(a.smoke_hi,a.smoke_lo):
        q=p.parent/'actual-native-motion-clouds.npz';protected[str(q.resolve())]=D.sha(q)
    return budget['details'][str(a.detail)]['timeout_seconds'],protected
