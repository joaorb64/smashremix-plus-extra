"""Unexecuted fail-closed gate for an actual reviewed full5598 neutral33 fit.

Separate from source author support: pinning the future measured fit must not
alter any executed source-author helper bytes or its original receipt.
"""
from pathlib import Path
from scripts.gyarados import source_motion as S

FIT_HELPER = 'c4f1271ff99e4ee5b21b45cfcb6e9b9a8522faf93573f0a85a98158bcb0384c4'
FIT_PROOF = '6a8c7d142acb78f9b51793b8cf7802e3f9dd209e2b5a5c76615fdeed003ca1dc'
FIT_ROOT_REVIEW = 'c584d0ca0e34d77d4a0bd8265b4a7e4f6e870bd5cb0c24babf04db71e2c28285'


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
    review_path = Path(__file__).resolve().parents[2] / 'artifacts/gyarados/root-actual-neutral-RGB-next-ready-v1/readiness.json'
    review = S.read(review_path)
    S.need(S.sha(review_path) == FIT_ROOT_REVIEW and
           review['schema'] == 'gyarados-root-actual-neutral-fit-and-RGBV2-next-readiness-v1' and
           review['actual_neutral_fit_sha256'] == FIT_PROOF and
           {'negative-Y','positive-X','three-quarter','reverse-three-quarter'} <=
               set(review['actual_source_and_fitted_views_personally_inspected']) and
           review['default_Size_once_at_runtime'] == 2.5 and
           review['periodic_packet_or_model_or_native_or_gameplay_positive'] is None,
           'Actual root-observed four fitted views required; no physical/native acceptance inferred')
    payload_path = Path(path) / 'source-geometry.json'
    S.need(S.sha(payload_path) == fit['source_geometry_sha256'], 'Actual neutral33 geometry payload changed')
    payload = S.read(payload_path)
    S.need(payload['native_body_joints'] == 33 and payload['total_engine_slots'] == 37 and
           payload['default_Size'] == fit['prospective_default_Size'] == 2.5 and payload['default_Size_not_baked'],
           'Actual unchanged33/37/defaultSize/no-double-scale contract required')
    return fit, payload
