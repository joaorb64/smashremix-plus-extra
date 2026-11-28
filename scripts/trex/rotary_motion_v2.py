"""Explicit three-Action provenance and active finite binding after actual V1 witness."""
from scripts.trex.source_motion import *

FPS_READY = '64f0996429d527faa43f02c6fd060b192e4eab577007fe4e5d76b120efb8190c'
OLD_AUTHOR = 'b7ed0bbbe1955911a72548c4daf4d2a97cc03cea024c660e68cb22832963bbb3'
OLD_CANDIDATE = '545e6e26ada078035145e55c9b535e2444624eac999cceae6a18a7f150bd5075'
WITNESS = 'da4b230ecd075b94c98cad8af54898dc73774b8f1d4eb8865a1c01df68f4dde4'
FAILED866 = '4321a6fd3d578c9a59ce49937ab8afea582acc5dba904b064b6b48a3dbf5035d'
ACTION = 'TREX_FIVE_GUN_SOURCE43_HEMISPHERE_V2'
REPAIR_SCHEMA = 'trex-two-rotary-sign-only-source-repair-v2'
SPECS = {slot: dict(spec) for slot, spec in SPECS.items()}
SPECS['FIVE_GUN']['action'] = ACTION


def previous_evidence():
    base = ROOT / 'artifacts/trex/source-motion-v1'
    ready_path = ROOT / 'artifacts/trex/source-two-motion-ready-v1/readiness-v3.json'
    ready = read(ready_path)
    need(sha(ready_path) == FPS_READY and all(sha(ROOT / p) == h for p, h in ready['helper_sha256'].items()) and
        all(sha(p) == h for p, h in ready['actual_input_RAW_sha256'].items()), 'Original FPS9/19 frozen map changed')
    old = read(base / 'authoring.json')
    witness_path = base / 'rotary-diagnosis-v1/rotary-quaternion-diagnosis.json'
    witness = read(witness_path)
    need(sha(base / 'authoring.json') == OLD_AUTHOR and old['saved_readback_passed'] and
        sha(old['candidate']) == old['candidate_sha256'] == OLD_CANDIDATE and sha(witness_path) == WITNESS and
        witness['diagnosis_completed'] and sha(ROOT / 'artifacts/trex/source-motion-audit-v1/source-motion-audit.json') == FAILED866,
        'Actual immutable saved source/failed866/installed-quaternion witness required')
    for name, turns in (('TrexRotaryL_Spin', 6), ('TrexRotaryR_Spin', -4)):
        row = witness['bones'][name]; wanted = 2 * math.pi * turns
        need(len(row['negative_key_dot_intervals']) == abs(turns) and
            abs(row['integer_short_arc_integral'] - wanted) <= .002 and
            abs(row['sign_continuous_saved_key_counterfactual_integral'] - wanted) <= .002 and
            not row['original_unchanged_0_002_guard_pass'], 'Actual saved sign-winding cause was not proved')
    return old, witness


def validate_successor(author):
    old, _ = previous_evidence()
    references = {r['action']: r['sha256'] for r in old['source43_actions'].values()}
    need(author['repair_schema'] == REPAIR_SCHEMA and author['source_parent_author_sha256'] == OLD_AUTHOR and
        author['source_parent_candidate_sha256'] == OLD_CANDIDATE and author['actual_quaternion_witness_sha256'] == WITNESS and
        author['retained_original_Actions'] == references and author['actual_source_Actions'] == 3 and
        author['source43_actions']['FIVE_GUN']['action'] == ACTION and author['rotary_key_and_handle_signs_only'] and
        author['maximum_integer43_basis_error'] == author['maximum_integer43_world_error'] == 0. and
        author['saved_scene_clock'] == {'fps': 60, 'fps_base': 1.},
        'Explicit same-source three-Action sign-only successor required')


def validate_saved_actions(bpy, author):
    expected = dict(author['retained_original_Actions'])
    expected[ACTION] = author['source43_actions']['FIVE_GUN']['sha256']
    need(len(bpy.data.actions) == 3 and {a.name: action_fingerprint(a) for a in bpy.data.actions} == expected,
        'Both original source Actions and the one repaired finite Action must remain exact')
