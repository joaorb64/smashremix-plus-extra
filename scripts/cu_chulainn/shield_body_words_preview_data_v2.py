"""Exact actually audited source29/new2 codec for full unbound visual review."""
from scripts.cu_chulainn import shield_body_word_codec_v1 as C
from scripts.cu_chulainn.shield_body_data_v1 import STUDY, INTEGER_FRAMES, verify_author

ROOT = C.ROOT
SOURCE_SHA = C.SOURCE_SHA
AUTHOR_SHA = C.AUTHOR_SHA
CODEC = ROOT/'artifacts/cu_chulainn/shield-study-20261129/body-word-codec-v1'
CODEC_SHA = '7457ac347b441dface00a50a2f54794b53fa4512ccb3d12a37858e35b33d2bd6'
AUDIT = CODEC/'audit-v2/source-native-shield-audit.json'
AUDIT_SHA = '409c9c24d631dfd4e5068bdfdc6a247415fb955333f11546fcf6e2a955fc5f7f'
ROOT_STRICT_REVIEW = ROOT/'artifacts/cu_chulainn/root-shield-body-word-strict-job-v2/root-strict-review.json'
ROOT_STRICT_REVIEW_SHA = '109e5ea69ed4f1a94c3f88371f5a0beb1d76e6afd41ee41ad005d6aaeca41baf'


def verify_matched(study, audit_path):
    C.need(study.resolve() == C.STUDY.resolve() and audit_path.resolve() == AUDIT.resolve()
           and C.sha(AUDIT) == AUDIT_SHA,
           'Use only the actual source29/new-codec strict642 result')
    C.need(ROOT_STRICT_REVIEW is not None and ROOT_STRICT_REVIEW_SHA is not None
           and C.sha(ROOT_STRICT_REVIEW) == ROOT_STRICT_REVIEW_SHA,
           'Actual root full642 review required before visual jobs')
    review = C.read(ROOT_STRICT_REVIEW)
    C.need(review['accepted_for_exact_codec_full_source_packed_movies_only'] is True,
           'Root acceptance is scoped to these exact-codec visual jobs')
    author = verify_author(C.STUDY, SOURCE_SHA, AUTHOR_SHA)
    codec = C.verify_candidate(CODEC, CODEC_SHA)
    audit = C.read(AUDIT)
    C.need(audit['pass_all']
           and audit['schema'] == 'cu-source-only-supported-shield-body-word-policy-geometry-v1'
           and audit['source_sha256'] == SOURCE_SHA and audit['authoring_sha256'] == AUTHOR_SHA
           and audit['derived_export_metadata_sha256'] == CODEC_SHA
           and audit['actual_point_witness_sha256'] == C.WITNESS_SHA
           and audit['actual_point_root_review_sha256'] == C.ROOT_WITNESS_REVIEW_SHA
           and (len(audit['quarters']), len(audit['hurt_rows']), len(audit['joins'])) == (642,7062,4)
           and (audit['quarter_rows'], audit['hurt_rows_count'], audit['join_rows']) == (642,7062,4)
           and audit['maximum_actual_source_native'] <= 2 and audit['maximum_motion_codec'] <= 2
           and audit['maximum_skin_rigid'] <= .003
           and audit['all_native_animation_SHA256'] == {s:r['sha256'] for s,r in codec['clips'].items()},
           'Require actual complete source/new-packet strict geometry, never the old negative packets')
    return author, audit, codec
