"""Named public successor for incremental RUN; frozen private proof is history.

No old eligibility or executed helper is modified. Pending quarter/root pins
refuse staging and export. Only owned package data supplies repeat authority.
"""
import copy
from pathlib import Path

from scripts.subzero import run_articulated_private_contract_v1 as C

SCHEMA = 'subzero-run-articulated-public97-source60-active59-v1'
MARKER = 'own_run_articulation_incremental'
REVIEW_SCHEMA = 'subzero-run-articulated-incremental-public-review-v1'
PRIVATE_CONTRACT_SHA = '80fce510ec48cb2d6269e891d7911bee7ccea09bf4c3e4c174a0362f8ab73bab'
ROM_SHA = 'f694f2f33fa86674ad3071cf6c8e520e83d0099982f1bcbb37279759da4717dd'
SYMBOLS_SHA = '2f2b9e2a4418ba603893ef34cd0c94d4c6a84affaa11777f466e17d9339feebb'
BUILD_SHA = 'd680c06e087d3149d9c77e63ff600e3d0edd2201ad24f6384fda7f9a8e1f25ea'
COMPILED_SOURCE97_MANIFEST_SHA = '8b7a72851cca1b5e70ee966b70b8fca30c45800bb0e878e88b536ab54298fa1b'
COMPILED_READER_SHA = '22b38bc1762fe032bd7cee250521e2a7c2f9d4737966a47d6bda2c71080d144f'
ALLOCATION_SHA = 'a2682fc1e0cc6ec290e9db9308d40fea28686abefbb3a270363675f6fd92d8a7'
INTEGER_SHA = 'b4460ccf376b195512082057f27a6f55f628e2aae7e012ccf6f1d4737edc8b60'
QUARTER_SHA = '22edc1eb674e0488c645c414f51915505c38446015435abfbf25937b01b8cb32'
ROOT_REVIEW_SHA = 'c39cb2938c7a91dbfa0bc614be9becf7527a25537246417ebdbc5ddab67720b7'


def complete_pins():
    if any(type(v) is not str or len(v) != 64 or any(c not in '0123456789abcdef' for c in v)
           for v in (QUARTER_SHA,ROOT_REVIEW_SHA)):
        raise ValueError('Actual quarter execution and root review remain pending')
    if C.sha(Path(C.__file__)) != PRIVATE_CONTRACT_SHA:
        raise ValueError('Frozen private source contract changed')


def expected_review():
    complete_pins()
    return dict(schema=REVIEW_SCHEMA,passed=True,accepted_for_incremental_RUN_public_staging=True,
        historical_source59_sha256=C.SOURCE59,source60_sha256=C.SOURCE60,RUN_sha256=C.NEW_RUN,
        build_sha256=BUILD_SHA,rom_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
        compiled_reader_sha256=COMPILED_READER_SHA,allocation_sha256=ALLOCATION_SHA,
        integer_sha256=INTEGER_SHA,quarter_sha256=QUARTER_SHA,
        source_actions=60,active_clips=59,integer_rows=82,quarter_rows=322,
        full_acting_or_final_visual_approval=False,
        actor_File_residency_physics_8Mi_RSP_GPU_or_manual_accepted=False)


def validate_review(raw):
    complete_pins()
    if type(raw) is not bytes or C.digest(raw) != ROOT_REVIEW_SHA:
        raise ValueError('The exact actual compact root review is required')
    import json
    review = json.loads(raw)
    expected = expected_review()
    if type(review) is not dict or set(review) != set(expected):
        raise ValueError('Unknown or missing root-review fields')
    if any(type(review[k]) is not type(v) or review[k] != v for k,v in expected.items()):
        raise ValueError('Root review does not approve this exact incremental subject/scope')
    return review


def bindings(profile):
    result = C.bindings(profile)
    result['_status'] = ('Incremental RUN articulation; matched compiled ordinary25 integer/quarter '
        'parser checks passed. Front guard remains high/wide. Actor, graphics and manual gameplay '
        'acceptance remain open. The original95/source59 records are historical.')
    return result


def private_manifest_projection(package,profile,old):
    """Exact physical private97 authority; only current status is projected back."""
    projected = C.manifest(package,profile,old)
    raw = C.encode(C.bindings(profile))
    projected['files']['animation_sources.json'] = dict(bytes=len(raw),sha256=C.digest(raw))
    if C.digest(C.encode(projected)) != COMPILED_SOURCE97_MANIFEST_SHA:
        raise ValueError('Current physical payload/profile ledger differs from actual compiled private97')
    return projected


def manifest(package,profile,old,review_raw):
    validate_review(review_raw)
    private_manifest_projection(package,profile,old)
    result = C.manifest(package,profile,old)
    result['schema'] = SCHEMA
    result[MARKER] = dict(root_review_RAW=review_raw.decode('utf-8'),root_review_sha256=ROOT_REVIEW_SHA,
        historical_private_contract_sha256=PRIVATE_CONTRACT_SHA,
        source60_sha256=C.SOURCE60,active_RUN_sha256=C.NEW_RUN,
        actual_compiled_ROM_sha256=ROM_SHA,integer_sha256=INTEGER_SHA,quarter_sha256=QUARTER_SHA,
        actual_compiled_source97_manifest_sha256=COMPILED_SOURCE97_MANIFEST_SHA,
        compiled_context='private97 capture;public current metadata changes are separate',
        scope='Incremental RUN only;ordinary25 controlled parser;request-only sizing',
        full_acting_actor_File_residency_physics_8Mi_RSP_GPU_or_manual_accepted=False)
    return result


def guard(package):
    complete_pins()
    package = Path(package)
    actual = C.inventory(package)
    profile = C.read(C.safe(package,C.PROFILE))
    records = C.validate_profile(profile)
    expected_names = set(profile['predecessor95_RAW']) | C.ADDITIONS
    if len(actual) != 97 or set(actual) != expected_names:
        raise ValueError('Exact97 owned physical public paths required')
    for name,sha in profile['predecessor95_RAW'].items():
        if name not in C.OVERLAYS and actual[name] != sha:
            raise ValueError('Protected original92 physical bytes changed: '+name)
    if actual[C.SCENE] != C.SOURCE60 or actual['animations/RUN.bin'] != C.NEW_RUN:
        raise ValueError('Owned source60/current RUN differs')
    if C.safe(package,'animation_sources.json').read_bytes() != C.encode(bindings(profile)):
        raise ValueError('Only the actual current59 binding family/current status is supported')
    current = C.read(C.safe(package,'export-manifest.json'))
    if type(current) is not dict or type(current.get(MARKER)) is not dict:
        raise ValueError('Missing current incremental public marker')
    marker = current[MARKER]
    review_text = marker['root_review_RAW']
    if type(review_text) is not str:
        raise ValueError('Embedded compact review must be exact UTF-8 text')
    review_raw = review_text.encode('utf-8')
    review = validate_review(review_raw)
    projected = copy.deepcopy(current)
    del projected[MARKER]
    old = C.historical_manifest(projected,profile)
    if (set(old['files']) | {'export-manifest.json'}) != set(profile['predecessor95_RAW']):
        raise ValueError('Historical95 physical-role inventory differs')
    for name,row in old['files'].items():
        if row['sha256'] != profile['predecessor95_RAW'][name]:
            raise ValueError('Historical95 role hash differs')
    private_manifest_projection(package,profile,old)
    # Unchanged original menu proof is historical; no current RUN credit.
    C.LEGACY.proof_guard(C.read(C.safe(package,C.LEGACY.PROOF_FILE)))
    if C.safe(package,'export-manifest.json').read_bytes() != C.encode(manifest(package,profile,old,review_raw)):
        raise ValueError('Current complete public manifest/physical RAW ledger differs')
    return dict(profile=profile,records=records,manifest=current,historical95_manifest=old,
        review=review,review_RAW=review_raw,RAW=actual,
        compiled_private_projection_sha256=COMPILED_SOURCE97_MANIFEST_SHA)
