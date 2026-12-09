"""Exact saved41/failed-LIN subject for diagnostic movies, never approval."""
from scripts.zangief import ground_drive38_data_v2 as PARENT
from scripts.zangief.drive41_source_context_v1 import require_source41, NAMES

ROOT, PACKAGE = PARENT.ROOT, PARENT.PACKAGE
read, sha, need, encode, inventory = PARENT.read, PARENT.sha, PARENT.need, PARENT.encode, PARENT.inventory
MOTIONS = {slot: {**row, 'action': NAMES[slot]} for slot, row in PARENT.MOTIONS.items()}
EXPECTED_INTEGERS = sum(row['duration'] + 1 for row in MOTIONS.values())
AUDIT_SHA = '857bb05cc37b030e786497f17a8be3de35091c53c156185b2e6a7ccd634902ab'


def require_diagnostic(study, author_sha, audit_path):
    author = require_source41(study, author_sha)
    need(sha(audit_path) == AUDIT_SHA, 'Exact complete failed LIN audit required; no generic failed-proof fallback')
    audit = read(audit_path)
    need(audit['schema'] == 'zangief-source41-whole-boot-changed3-decoded319-v1' and
         audit['pass_all'] is False and audit['changed319_decoded_accepted'] is False and
         (audit['quarter_rows'], audit['hurt_rows_count'], audit['join_rows']) == (319, 3509, 6) and
         len(audit['loop_endpoints']) == 1 and len(audit['violations']) == 71 and
         audit['source_sha256'] == author['candidate_sha256'] and audit['authoring_sha256'] == author_sha and
         audit['helper_sha256'] == '4311cce704287d40a4725ae277a584181a055fa879acfb1190fba0af4a9ff9ae' and
         not audit['native_binding_physics_world_foot_sync_GPU_or_gameplay_accepted'],
         'Actual source41/complete failed LIN identity required; this permits diagnostic media only')
    return author, audit
