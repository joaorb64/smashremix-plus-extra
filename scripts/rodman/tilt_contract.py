"""Fail-closed63-to69 source25/native16 layer; old history stays immutable.

Source export may follow actual524/full-movie acceptance. Adoption additionally
requires actual same-source native constructor/body/input/contact/victim proof.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.rodman import visual_contract as V
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.tilt_moves import move_data, integration_source
from scripts.rodman.signature_data import artifact_digest

SOURCE = '44f5d18c26fd5f190da9428ea5e95136e30888b894e14909c6b6ce2753d0b39b'
AUTHOR = 'd946dfad5dd31ce9b9b280385e0e8e5013fe5506355e5232ca9e8b2ef957a7e7'
AUDIT = 'fb30f8bb66bbc61b0f03310af475db6ded619ad5b565615cd482e13cee65f77c'
REVIEW = '4f5d77e23ff77a0275e418bc19571e4a34c7a49f1cf0f498c8d7c780591ee89e'
ENCODING = '8982c98c1329f3143a1ecfc55a857f447e35fde67c2c96c5ff5fd02433122027'
QUALIFIED63 = '591fb47a13e12d0608ca34c6db33c5a6752c20627d8773a9e569d2c7e914fe75'
BASE63 = '395c534c1f0ce82949149b7bc771022a5d2925ed38fc3d40e3e29573d7f81abf'
VISUAL_SOURCE = 'b8358e19c3b0bbcd839afe230bb0be61f8468a2600f50e5858dfffe9c91440ce'
COMPACT524 = '88484987391c3647244bf81b68402300de300ab43dea1531af42fc7b0f58d550'
SOURCE_EXPORT = None
NATIVE = None
FIRST_MATCHED_PROOF = None
OVERLAYS = {'rodman.blend', 'animation_sources.json', 'main.asm', 'source-manifest.json'}
ADDITIONS = {'tilt_data.asm', 'tilt-source.json'} | {'animations/' + s + '.bin' for s in TILTS}
AUDIT_KEYS = ('pass_all', 'source_sha256', 'authoring_sha256', 'default_size_applied_once', 'quarter_rows',
              'hurt_rows_count', 'join_rows', 'active_hand_surface_rows', 'maximum_TOTAL', 'maximum_motion',
              'maximum_rigid_skin', 'maximum_absolute_sole', 'maximum_sole_delta', 'maximum_source_shoulder_gap',
              'maximum_native_shoulder_gap', 'minimum_body_floor')
sha, digest, encode, inventory = V.sha, V.digest, V.encode, V.inventory


def read(path):
    return json.loads(Path(path).read_bytes())


def map_digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()).hexdigest()


def validate_base(proof):
    if proof['schema'] != 'rodman-original-four-tilt-layer-v1' or proof['source_sha256'] != SOURCE:
        raise ValueError('Actual accepted source25 tilt layer required')
    for key, pin in (('author_RAW', AUTHOR), ('qualified63_RAW', QUALIFIED63), ('accepted_review_RAW', REVIEW),
                     ('visual_source_RAW', VISUAL_SOURCE)):
        if digest(proof[key].encode()) != pin:
            raise ValueError('Actual immutable accepted source/qualified63/visual history changed: ' + key)
    author = json.loads(proof['author_RAW'])
    old_visual = json.loads(proof['visual_source_RAW'])
    V.validate(old_visual, json.loads(proof['old_kit_source_RAW']))
    before = proof['predecessor63_RAW']
    if len(before) != 63 or map_digest(before) != BASE63 or before != author['canonical63_RAW']:
        raise ValueError('Immutable actual qualified63 RAW history required')
    for key, name in (('predecessor_main_RAW', 'main.asm'), ('predecessor_bindings_RAW', 'animation_sources.json'),
                      ('predecessor_manifest_RAW', 'source-manifest.json'), ('old_kit_source_RAW', 'kit-source.json')):
        if digest(proof[key].encode()) != before[name]:
            raise ValueError('Exact predecessor text/proof history changed: ' + name)
    if (not author['pass_all'] or author['candidate_sha256'] != SOURCE or author['source_Actions'] != 25
            or len(author['all21_reference_Actions']) != 21 or len(author['new4_Actions']) != 4
            or not author['all12_current_native_BINs_exact'] or proof['all25_Actions'] != {**author['all21_reference_Actions'], **author['new4_Actions']}):
        raise ValueError('Actual old21/new4 editable Actions and unchanged12 BINs required')
    evidence = proof['strict524_contact_evidence']
    if evidence['source_sha256'] != SOURCE or evidence['authoring_sha256'] != AUTHOR or proof['strict_audit_sha256'] != AUDIT:
        raise ValueError('Actual same-source strict524 receipt required')
    if map_digest(evidence) != COMPACT524 or proof['strict524_compact_sha256'] != COMPACT524:
        raise ValueError('Strict contact summary changed')
    review = json.loads(proof['accepted_review_RAW'])
    if (not review['accepted_for_native_tilt_preparation'] or review['source_sha256'] != SOURCE
            or review['strict_audit_sha256'] != AUDIT or review['encoding_sha256'] != ENCODING
            or (review['actual_RAW_frames'], review['actual_decoded_frames']) != (324, 241)
            or not review['all18_boards_personally_viewed']):
        raise ValueError('Actual complete324 RAW/decoded/18-board review required')
    if proof['overlays'] != sorted(OVERLAYS) or proof['additions'] != sorted(ADDITIONS):
        raise ValueError('Minimal complete69 declarations changed')
    commands, contacts = move_data(evidence)
    if proof['new_hand_contacts'] != contacts or proof['commands_sha256'] != digest(commands):
        raise ValueError('Actual source hand volumes/event clocks changed')
    expected_animations = copy.deepcopy(json.loads(proof['predecessor_bindings_RAW'])['bindings'])
    for slot, row in expected_animations.items():
        row['sha256'] = before['animations/' + slot + '.bin']
    for slot, row in author['new_animation_reports'].items():
        expected_animations[slot] = dict(action=row['action'], loop=False, sha256=row['sha256'])
    if proof['animations'] != expected_animations or proof['source_asset_sha256'] != author['original_source_assets_sha256']:
        raise ValueError('Actual old12/new4 bindings/photographic source assets changed')
    return author, commands


def prepare(package, study, audit, review, capture):
    package, study, capture = map(Path, (package, study, capture))
    visual, _ = V.guard(package)
    before = inventory(package)
    for path, pin in ((study / 'authoring.json', AUTHOR), (audit, AUDIT), (review, REVIEW),
                      (capture / 'visual-qualification.json', QUALIFIED63)):
        if sha(path) != pin:
            raise ValueError('Actual immutable author/strict/review/qualified63 receipt required')
    author, measured = read(study / 'authoring.json'), read(audit)
    if before != author['canonical63_RAW'] or sha(author['candidate']) != SOURCE:
        raise ValueError('Unchanged canonical63 and actual saved source25 required')
    animations = copy.deepcopy(json.loads((package / 'animation_sources.json').read_bytes())['bindings'])
    for slot, row in animations.items():
        row['sha256'] = before['animations/' + slot + '.bin']
    for slot, row in author['new_animation_reports'].items():
        if sha(study / 'animations' / (slot + '.bin')) != row['sha256']:
            raise ValueError('Actual saved new native clip changed: ' + slot)
        animations[slot] = dict(action=row['action'], loop=False, sha256=row['sha256'])
    evidence = {k: measured[k] for k in AUDIT_KEYS}
    commands, contacts = move_data(evidence)
    proof = dict(schema='rodman-original-four-tilt-layer-v1', source_sha256=SOURCE,
                 strict_audit_sha256=AUDIT, strict524_contact_evidence=evidence,
                 strict524_compact_sha256=map_digest(evidence),
                 author_RAW=(study / 'authoring.json').read_bytes().decode(),
                 qualified63_RAW=(capture / 'visual-qualification.json').read_bytes().decode(),
                 accepted_review_RAW=Path(review).read_bytes().decode(),
                 visual_source_RAW=(package / 'visual-source.json').read_bytes().decode(),
                 old_kit_source_RAW=(package / 'kit-source.json').read_bytes().decode(),
                 predecessor63_RAW=before, predecessor_main_RAW=(package / 'main.asm').read_bytes().decode(),
                 predecessor_bindings_RAW=(package / 'animation_sources.json').read_bytes().decode(),
                 predecessor_manifest_RAW=(package / 'source-manifest.json').read_bytes().decode(),
                 overlays=sorted(OVERLAYS), additions=sorted(ADDITIONS),
                 all25_Actions={**author['all21_reference_Actions'], **author['new4_Actions']},
                 source_asset_sha256=author['original_source_assets_sha256'], animations=animations,
                 new_hand_contacts=contacts, commands_sha256=digest(commands),
                 old21_Actions_12_BINs_profile_model_ball_jabs_boxout_rapid_specials_exact=True,
                 tuning='Original reversible7-damage forward/8-damage overhead hand checks; not Hangtime tuning',
                 compiled_native_qualification_pending=True, live_gameplay_verified=False)
    validate_base(proof)
    return proof


def complete_proof(base, exported, native):
    validate_base(base)
    if SOURCE_EXPORT is None or NATIVE is None or sha(exported) != SOURCE_EXPORT or sha(native) != NATIVE:
        raise ValueError('Pin actual same-source export and complete native constructor/body/contact/victim proof before staging')
    e, n = read(exported), read(native)
    if (not e['pass_all'] or (e['source_Actions'], e['native_clips']) != (25, 16) or e['source_sha256'] != SOURCE
            or not n['pass_all'] or not n.get('complete_native_gate') or not n.get('physical_victim_contact_complete')
            or n['source_sha256'] != SOURCE or n['source_export_sha256'] != SOURCE_EXPORT):
        raise ValueError('Partial native playback/metadata cannot authorize adoption')
    proof = copy.deepcopy(base)
    proof.update(source_export_RAW=Path(exported).read_bytes().decode(), native_proof_RAW=Path(native).read_bytes().decode())
    return proof


def source_bindings(proof):
    value = json.loads(proof['predecessor_bindings_RAW'])
    for slot, row in TILTS.items():
        value['bindings'][slot] = dict(action=row['action'], loop=False)
    value['gameplay']['custom_action_overrides']['Forward / up A'] = 'Original higher/middle/lower hand checks30; two-hand overhead contest40. New windows10..14/14..20; no ball or jump.'
    value['tilt_source'] = dict(record='tilt-source.json', source_Actions=25, native_clips=16, original21_and12_exact=True)
    return encode(value)


def main_source(proof):
    original = proof['predecessor_main_RAW'].encode()
    return original + (b'' if original.endswith(b'\n') else b'\n') + integration_source()


def manifest(package, proof):
    package = Path(package)
    value = copy.deepcopy(json.loads(proof['predecessor_manifest_RAW']))
    value.update(blend_sha256=SOURCE, editable_source_Action_count=25,
                 own_regular_A_tilts=True, tilt_source='tilt-source.json')
    author = json.loads(proof['author_RAW'])
    for slot, row in TILTS.items():
        value['animations'][slot] = dict(action=row['action'], report=author['new_animation_reports'][slot]['report'],
                                         markers=list(row['markers'].items()))
    for name in sorted((OVERLAYS - {'source-manifest.json'}) | ADDITIONS):
        value['generated_files'][name] = artifact_digest(name, (package / name).read_bytes())
    return value


def guard(package, require_first=True):
    package = Path(package)
    actual = inventory(package)
    proof = read(package / 'tilt-source.json')
    validate_base(proof)
    if require_first and (FIRST_MATCHED_PROOF is None or actual['tilt-source.json'] != FIRST_MATCHED_PROOF):
        raise ValueError('Pin actual executed first complete69 proof before adoption')
    if (SOURCE_EXPORT is None or NATIVE is None or digest(proof['source_export_RAW'].encode()) != SOURCE_EXPORT
            or digest(proof['native_proof_RAW'].encode()) != NATIVE):
        raise ValueError('Actual source/native receipts cannot become self-rehashed authority')
    complete_proof_values = json.loads(proof['native_proof_RAW'])
    if not complete_proof_values['pass_all'] or not complete_proof_values.get('complete_native_gate') or not complete_proof_values.get('physical_victim_contact_complete'):
        raise ValueError('Complete actual native gate required')
    before = proof['predecessor63_RAW']
    if len(actual) != 69 or set(actual) != set(before) | ADDITIONS or any(actual[n] != h for n, h in before.items() if n not in OVERLAYS):
        raise ValueError('Complete69/protected59 matched inputs required')
    if (actual['rodman.blend'] != SOURCE or (package / 'main.asm').read_bytes() != main_source(proof)
            or (package / 'animation_sources.json').read_bytes() != source_bindings(proof)
            or (package / 'tilt_data.asm').read_bytes() != validate_base(proof)[1]):
        raise ValueError('Actual saved source/native parameter/binding overlay changed')
    for slot, row in proof['animations'].items():
        if actual['animations/' + slot + '.bin'] != row['sha256']:
            raise ValueError('Old12/new4 native clip changed: ' + slot)
    exported = json.loads(proof['source_export_RAW'])
    if not exported['pass_all'] or any(actual[n] != r['sha256'] for n, r in exported['files'].items()):
        raise ValueError('Actual source25/model/ball/native16 export differs')
    if (package / 'source-manifest.json').read_bytes() != encode(manifest(package, proof)):
        raise ValueError('Matched source manifest differs')
    return proof, actual
