"""Unbound 2x-time shield references; original source29 and packets stay exact."""
from pathlib import Path
from scripts.cu_chulainn.shield_study_data_v1 import (ROOT, PACKAGE, REPEAT_SHA256,
    ALLOWED_POSE_BONES, STUDY as ORIGINAL, baseline, read, sha, need,
    verify_author as verify_parent_author)

PARENT = ROOT/'artifacts/cu_chulainn/shield-study-20261129/source-v1'
PARENT_SOURCE = '0d9c1ce5ef9d713b31fa80fa2d566f587ec4d185b18cd28dbf2e5294bfa8e4d9'
PARENT_AUTHOR = '39a5db9b6228eef5c2dc6f54f2bc334ff0fbb1b5951cabbf3b039c987829c4d3'
WITNESS = PARENT/'quarter-diagnostic-v1/rotation-witness.json'
WITNESS_SHA = '471ffa79e8901d60b739105a119916a47cb3dbaa63eb68154d522fd0bf04e98c'
WITNESS_ROOT = ROOT/'artifacts/cu_chulainn/root-shield-quarter-job-v1/root-diagnostic-review-v1.json'
WITNESS_ROOT_SHA = 'da2f9cf7e9c79e03d83b2ae31bc4f67ae777bb317610bba3a7babd0c02d77ebe'
FAILED = PARENT/'audit-v2/source-native-shield-audit.json'
FAILED_SHA = '023a75a49f2104da3c5e1b936a9d8efa4b29dab9fa3e6ec40e1f7c56e9ad122e'
TIME_SCALE = 2
STUDY = {
    slot.replace('_STUDY','_TIMING2_STUDY'): dict(
        action=row['action'].replace('_STUDY','_TIMING2_STUDY'),
        reference_slot=slot, reference_action=row['action'], duration=row['duration']*TIME_SCALE,
        markers={k:t*TIME_SCALE for k,t in row['markers'].items()},
        design='Reversible unbound 2x-time copy of the exact original normalized shield arc')
    for slot,row in ORIGINAL.items()
}
QUARTERS = sum(r['duration']*4+1 for r in STUDY.values())
INTEGER_FRAMES = sum(r['duration']+1 for r in STUDY.values())


def parent():
    r=verify_parent_author(PARENT,PARENT_SOURCE,PARENT_AUTHOR)
    need(sha(WITNESS)==WITNESS_SHA and sha(WITNESS_ROOT)==WITNESS_ROOT_SHA
         and sha(FAILED)==FAILED_SHA,'Actual rotation cause/failure/root records changed')
    review=read(WITNESS_ROOT)
    need(review['actual_diagnostic_sha256']==WITNESS_SHA
         and review['accepted_for_source_export_precision_investigation']
         and not review['strict322_or_visual_or_native_or_gameplay_acceptance'],
         'Actual witness permits investigation only, never a strict pass')
    return r


def verify_author(study,source_sha,author_sha):
    study=Path(study);r=read(study/'authoring.json');prior=parent()
    need(sha(study/'authoring.json')==author_sha and r['schema']=='cu-shield-exact-normalized-timing-source31-v1'
         and r['pass_all'] and not r['installed'] and r['candidate_sha256']==source_sha==sha(r['candidate'])
         and r['parent_source_sha256']==PARENT_SOURCE and r['parent_author_sha256']==PARENT_AUTHOR
         and r['cause_witness_sha256']==WITNESS_SHA and r['cause_root_review_sha256']==WITNESS_ROOT_SHA
         and r['time_scale']==TIME_SCALE and r['actual_total_source_Action_count']==31
         and r['protected29_actions']=={**prior['old27_actions'],**prior['new2_actions']}
         and r['baseline42_RAW']==prior['baseline42_RAW']
         and r['source_assets_sha256']==prior['source_assets_sha256']
         and r['original16_native_SHA256']==prior['original16_native_SHA256']
         and r['negative2_packets_SHA256']=={s:x['sha256'] for s,x in prior['new_animation_reports'].items()}
         and r['exact_normalized_curves_markers_before_and_after_reload']
         and r['exact_normalized_pose_rows_before_reload']==QUARTERS
         and r['exact_normalized_pose_rows_after_reload']==QUARTERS
         and r['maximum_normalized_basis_error']==0. and r['maximum_normalized_pose_matrix_error']==0.
         and r['no_gameplay_binding_or_physics_choice'] and not r['strict_geometry_or_visual_acceptance'],
         'Actual saved source31/two slower references, exact source29/16/42 and normalized pose/curve proof required')
    need(set(r['new_animation_reports'])==set(STUDY),'Both exact timing proposals required')
    for s,row in STUDY.items():
        need(r['new_animation_reports'][s]['report']['duration_ticks']==row['duration']
             and r['new_animation_reports'][s]['report']['loop'] is False
             and sha(study/'animations'/(s+'.bin'))==r['new_animation_reports'][s]['sha256'],
             'Exact finite72/88 study packets required')
    return r
