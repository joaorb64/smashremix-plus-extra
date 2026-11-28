"""Unexecuted fail-closed gate for an actual reviewed full5598 neutral33 fit.

Separate from source author support: pinning the future measured fit must not
alter any executed source-author helper bytes or its original receipt.
"""
from pathlib import Path
from scripts.gyarados import source_motion as S

FIT_HELPER = 'c4f1271ff99e4ee5b21b45cfcb6e9b9a8522faf93573f0a85a98158bcb0384c4'
FIT_PROOF = None
FIT_ROOT_REVIEW = None


def load(path, expected):
    S.need(FIT_PROOF is not None and FIT_ROOT_REVIEW is not None and expected == FIT_PROOF,
           'Actual reviewed full5598 neutral33 proof and root review must be pinned before native-scale checks')
    proof_path = Path(path) / 'native-fit-study.json'
    fit = S.read(proof_path)
    S.need(S.sha(proof_path) == FIT_PROOF and fit['pass_neutral_study'] and fit['geometry'] == 'full5598' and
           fit['helper_sha256'] == FIT_HELPER and fit['runtime_vertices'] == 2940 and fit['runtime_faces'] == 5598 and
           fit['source_recovery_sha256'] == S.RECOVERY and fit['original_reference_sha256'] == S.SOURCE and
           fit['original62_40_5598_UVs_weights_pixels_preserved'] and S.sha(fit['candidate']) == fit['candidate_sha256'],
           'Exact actual saved full5598 neutral33 fit/reference required; no LOD substitution')
    review_path = Path(path) / 'root-neutral-motion-preparation-review-v1.json'
    review = S.read(review_path)
    S.need(S.sha(review_path) == FIT_ROOT_REVIEW and review['actual_neutral_fit_sha256'] == FIT_PROOF and
           review['personally_viewed_all_four_fitted_views'] and review['accepted_for_bounded_source_motion_comparison'],
           'Actual fitted-view review required before scale-bound motion comparison')
    payload_path = Path(path) / 'source-geometry.json'
    S.need(S.sha(payload_path) == fit['source_geometry_sha256'], 'Actual neutral33 geometry payload changed')
    payload = S.read(payload_path)
    S.need(payload['native_body_joints'] == 33 and payload['total_engine_slots'] == 37 and
           payload['default_Size'] == fit['prospective_default_Size'] == 2.5 and payload['default_Size_not_baked'],
           'Actual unchanged33/37/defaultSize/no-double-scale contract required')
    return fit, payload
