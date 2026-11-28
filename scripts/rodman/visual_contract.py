"""Small self-contained63-file photographed Rodman source contract.

The qualified62-file physical kit and its old proof pins remain immutable
history. Only the declared model/source/bindings and four grounded clips change.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.rodman import kit_contract as kit
from scripts.rodman.signature_data import artifact_digest

SOURCE = 'd2a5df5f5b392289a87a533c503fc4dbc09f28c2a78150684c97359367fd1443'
AUTHOR = 'b076c17e33d6686475b9c497bc109a5030430847746ab38f9e4f95c79cb29246'
EXPORT = 'fe19a41470a40ccd55302cd4111ec0806452f44139ebf36e5083166545c5e752'
GEOMETRY = '80fc20b8240ca00351e8644d99c407c84e0f1ee68995f496c4c6d058a03e96b1'
GROUND = '351b8903694554388013a54e0793bf67db62acd769817a89a514848d8c763bbb'
CODEC = '5ab4b89d4baabd3782ffc14a649308eb8d72df84ede9aad348794d95c4638a1e'
PHOTO_LOCK = '33d57728896fdbe35ec1d5683365e7c2c6746bc2ab3fe63de140312d49026899'
REVIEW = 'f390bf846042e3635e67bc08319b17f72fef5d0191f040b10bea153a9ad31476'
COMPACT_EVIDENCE = '311b1266bf86be82d9b5a07f75b3ff3fedff568299bbf2e35ebbd058f858bf3c'
CHANGED_CLIPS = {'IDLE', 'PASS_GROUND', 'DUNK_GROUND', 'LANDING_SPECIAL'}
OVERLAYS = {'rodman.blend', 'main.bin', 'character.bin', 'moves_data.asm', 'animation_sources.json', 'source-manifest.json'} | {'animations/'+s+'.bin' for s in CHANGED_CLIPS}
ADDITIONS = {'visual-source.json'}
sha, digest, encode, inventory = kit.sha, kit.digest, kit.encode, kit.inventory


def read(path):
    return json.loads(Path(path).read_bytes())


def compact_evidence(exported, geometry, grounding, codec):
    """Discard only bulk diagnostic rows; pin this complete typed summary."""
    model = exported['model_report']
    return dict(source_export_sha256=EXPORT, geometry_sha256=GEOMETRY,
        grounding_author_sha256=GROUND, codec_author_sha256=CODEC,
        source_asset_sha256=codec['original_assets_sha256'],
        all12_V7_native_BIN_sha256=codec['all12_V7_native_BIN_sha256'],
        maximum_integer_matrix_error=codec['maximum_integer_matrix_error'],
        grounded4=grounding['exported4'], source_export_files=exported['files'],
        source_export=dict(pass_all=exported['pass_all'], candidate_sha256=exported['candidate_sha256'],
            actual_source_Action_count=exported['actual_source_Action_count'],
            active_bindings=exported['active_bindings'], all12_V7_native_BINs_exact=exported['all12_V7_native_BINs_exact'],
            original17_reference_Actions_exact=exported['original17_reference_Actions_exact']),
        model=dict(triangles=model['triangles'], bytes=model['model_bytes'],
            held_display=model['held_football_display'], hand_grip_native=model['variants']['football']['grip']),
        geometry={k: geometry[k] for k in ('pass_all', 'source_sha256', 'export_sha256', 'quarter_rows', 'clip_count',
            'actual_source_Action_count', 'all_actual_source_native_faces_exact', 'actual_source_native_faces',
            'maximum_TOTAL', 'maximum_motion', 'maximum_rigid_skin', 'maximum_grounded_sole_delta',
            'maximum_grounded_absolute_sole', 'minimum_grounded_body_floor', 'maximum_source_shoulder_gap', 'maximum_native_shoulder_gap')},
        geometry_pose_violations=len(geometry['pose_violations']), geometry_contact_violations=len(geometry['contact_violations']),
        original13_and_seventeen_reference_Actions_preserved=True)


def verify_review(review, encoding_sha256):
    if (not review.get('accepted_for_matched_visual_layer') or review.get('source_sha256') != SOURCE
            or review.get('export_sha256') != EXPORT or review.get('geometry_sha256') != GEOMETRY
            or set(review.get('reviewed_full_slots', [])) != CHANGED_CLIPS
            or (review.get('source_raw_frames'), review.get('packed_raw_frames')) != (188, 188)
            or review.get('encoding_sha256') != encoding_sha256):
        raise ValueError('Actual accepted four full source/packed movie pairs and unchanged1780 review required')


def predecessor(proof, old_kit):
    """Validate the original62 logically; no backup file or ignored path is read."""
    before = proof['predecessor62_RAW']
    original = kit.validate_proofs(old_kit)
    expected = set(old_kit['baseline54_RAW']) | kit.ADDITIONS
    if len(before) != 62 or set(before) != expected or before['rodman.blend'] != kit.SOURCE:
        raise ValueError('Exact qualified62 predecessor identity required')
    for name, identity in old_kit['baseline54_RAW'].items():
        if name not in kit.OVERLAYS and before[name] != identity:
            raise ValueError('Original qualified54 history changed: '+name)
    for name, binary in kit.expected_new_files(old_kit).items():
        if digest(binary) != before[name]:
            raise ValueError('Original physical-kit runtime/proof/binding identity changed: '+name)
    for slot in original['author']['new_animation_reports']:
        if before['animations/'+slot+'.bin'] != original['author']['new_animation_reports'][slot]['report']['sha256']:
            raise ValueError('Original physical-kit animation identity changed: '+slot)
    old_manifest = kit.encode(kit.manifest_value(old_kit))
    if digest(old_manifest) != before['source-manifest.json'] or proof['predecessor_manifest_RAW'].encode('utf-8') != old_manifest:
        raise ValueError('Original physical-kit manifest or proof pins were rebased')
    if digest(proof['predecessor_bindings_RAW'].encode('utf-8')) != before['animation_sources.json']:
        raise ValueError('Original twelve bindings changed in provenance')


def validate(proof, old_kit):
    if proof['schema'] != 'rodman-photo-grounded-codec-visual-layer-v1' or proof['source_sha256'] != SOURCE:
        raise ValueError('Exact actual twenty-one-Action visual layer required')
    if digest(proof['author_RAW'].encode('utf-8')) != AUTHOR:
        raise ValueError('Actual saved V9 source author receipt changed')
    if digest(proof['photo_reference_lock_RAW'].encode('utf-8')) != PHOTO_LOCK:
        raise ValueError('Original archived Hangtime photograph/palette provenance changed')
    author, evidence = json.loads(proof['author_RAW']), proof['evidence']
    if COMPACT_EVIDENCE is None or digest(encode(evidence)) != COMPACT_EVIDENCE:
        raise ValueError('Exact actual source/export/full1780 evidence summary required')
    if author['candidate_sha256'] != SOURCE or author['canonical62_RAW'] != proof['predecessor62_RAW'] or len(author['all_source_Actions']) != 21 or len(author['all13_Actions']) != 13:
        raise ValueError('Preserve actual original13/seventeen references and twenty-one total Actions')
    if author['active_bindings'] != evidence['source_export']['active_bindings'] or set(author['active_bindings']) != set(json.loads(proof['predecessor_bindings_RAW'])['bindings']):
        raise ValueError('Actual source/native twelve binding set differs')
    if any(evidence['source_export_files']['animations/'+s+'.bin']['sha256'] != h for s, h in evidence['all12_V7_native_BIN_sha256'].items()):
        raise ValueError('One of the twelve V7 native clips changed')
    if proof['overlays'] != sorted(OVERLAYS) or proof['additions'] != sorted(ADDITIONS):
        raise ValueError('Declared minimal visual overlays changed')
    if REVIEW is None or digest(proof['accepted_review_RAW'].encode('utf-8')) != REVIEW:
        raise ValueError('Exact actually completed coordinator full-movie review must be pinned before staging')
    verify_review(json.loads(proof['accepted_review_RAW']), proof['encoding_sha256'])
    predecessor(proof, old_kit)
    return author, evidence


def prepare(package, study, exported_dir, geometry_path, review_path, encoding_path):
    package, study, exported_dir = map(Path, (package, study, exported_dir))
    _, old_manifest = kit.guard(package)
    before = inventory(package)
    paths = dict(author=study/'visual-study.json', export=exported_dir/'model-report.json',
        geometry=Path(geometry_path), grounding=study/'grounding-author.json', codec=study/'codec-author.json')
    pins = dict(author=AUTHOR, export=EXPORT, geometry=GEOMETRY, grounding=GROUND, codec=CODEC)
    if any(sha(p) != pins[n] for n, p in paths.items()):
        raise ValueError('Exact actual V9/source-export/full1780/grounding/codec receipts required')
    author, exported, geometry, grounding, codec = [read(paths[n]) for n in ('author','export','geometry','grounding','codec')]
    if before != author['canonical62_RAW'] or sha(author['candidate']) != SOURCE:
        raise ValueError('Actual saved source and qualified62 predecessor required')
    if any(sha(exported_dir/n) != row['sha256'] for n,row in exported['files'].items()):
        raise ValueError('An actual matched source export file changed')
    encoding = read(encoding_path)
    if not encoding['pass_all'] or len(encoding['movies']) != 8 or any(not m['indexed_to_decoded_timeline_exact'] or m['terminal_pause_added'] or m['source_sha256'] != SOURCE for m in encoding['movies']):
        raise ValueError('All eight actual encoded timelines must pass')
    review = read(review_path)
    verify_review(review, sha(encoding_path))
    for movie in encoding['movies']:
        if sha(movie['GIF']) != movie['GIF_sha256']:
            raise ValueError('An actually reviewed encoded movie changed')
    proof = dict(schema='rodman-photo-grounded-codec-visual-layer-v1', source_sha256=SOURCE,
        predecessor62_RAW=before,
        predecessor_manifest_RAW=(package/'source-manifest.json').read_bytes().decode('utf-8'),
        predecessor_bindings_RAW=(package/'animation_sources.json').read_bytes().decode('utf-8'),
        author_RAW=paths['author'].read_bytes().decode('utf-8'),
        photo_reference_lock_RAW=(Path(__file__).resolve().parent/'visual-source-lock.json').read_bytes().decode('utf-8'),
        evidence=compact_evidence(exported, geometry, grounding, codec),
        accepted_review_RAW=Path(review_path).read_bytes().decode('utf-8'), encoding_sha256=sha(encoding_path),
        overlays=sorted(OVERLAYS), additions=sorted(ADDITIONS),
        original13_and_V7_17_reference_Actions_exact=True, active_source_Actions=21,
        changed_native_clips=sorted(CHANGED_CLIPS), retained_native_clips=8,
        all12_V7_native_BINs_exact=True, fractional_source_world_paths_changed=True,
        old_kit_proof_pins_unchanged=True, compiled_native_qualification_pending=True, live_gameplay_verified=False)
    validate(proof, read(package/'kit-source.json'))
    return proof


def binding_overlay(proof):
    original = json.loads(proof['predecessor_bindings_RAW'])
    author = json.loads(proof['author_RAW'])
    for key, description in original['gameplay']['custom_action_overrides'].items():
        for slot, binding in original['bindings'].items():
            description = description.replace(binding['action'], author['active_bindings'][slot]['action'])
        original['gameplay']['custom_action_overrides'][key] = description
    original['bindings'] = author['active_bindings']
    original['visual_source_refinement'] = dict(source_actions=21, original13_Actions_preserved=True,
        V7_seventeen_reference_Actions_preserved=True, changed_native_clips=sorted(CHANGED_CLIPS),
        all12_V7_native_BINs_exact=True, fractional_source_world_paths_changed=True)
    return encode(original)


def manifest(proof):
    author, evidence = json.loads(proof['author_RAW']), proof['evidence']
    value = copy.deepcopy(json.loads(proof['predecessor_manifest_RAW']))
    files, model = evidence['source_export_files'], evidence['model']
    value.update(blend_sha256=SOURCE, main_sha256=files['main.bin']['sha256'], character_sha256=files['character.bin']['sha256'],
        model_bytes=model['bytes'], triangles=model['triangles'], own_photo_visual_layer=True, visual_source='visual-source.json',
        source='Original Hangtime body/head photographs on a newly authored fitted athlete and preserved basketball',
        visual_source_lock_sha256=PHOTO_LOCK, photo_texture_preparation_sha256=author['original_source_sprites_sha256'],
        visual_origin='Original archived Hangtime body/head photographs mapped to newly authored fitted3D volume; no source-game3D mesh',
        editable_source_Action_count=21, live_gameplay_verified=False)
    value['basketball']['held_display'] = model['held_display']
    value['basketball']['hand_grip_native'] = model['hand_grip_native']
    for slot, binding in author['active_bindings'].items():
        row = value['animations'][slot]
        if slot in CHANGED_CLIPS:
            row['report'] = copy.deepcopy(evidence['grounded4'][slot]['report'])
        row['action'] = row['report']['action'] = binding['action']
        row['report']['sha256'] = files['animations/'+slot+'.bin']['sha256']
    updates = {'rodman.blend': SOURCE,
        **{n: files[n]['sha256'] for n in OVERLAYS if n in files},
        'animation_sources.json': artifact_digest('animation_sources.json', binding_overlay(proof)),
        'visual-source.json': artifact_digest('visual-source.json', encode(proof))}
    value['generated_files'].update(updates)
    return value


def guard(package):
    package = Path(package)
    raw = (package/'visual-source.json').read_bytes()
    proof = json.loads(raw)
    author, evidence = validate(proof, read(package/'kit-source.json'))
    if raw != encode(proof):
        raise ValueError('Physical visual source serialization changed')
    actual, before = inventory(package), proof['predecessor62_RAW']
    if len(actual) != 63 or set(actual) != set(before) | ADDITIONS:
        raise ValueError('Complete matched63 physical inputs required')
    for name, identity in before.items():
        if name not in OVERLAYS and actual[name] != identity:
            raise ValueError('Visual layer changed protected predecessor RAW: '+name)
    if actual['rodman.blend'] != SOURCE or (package/'animation_sources.json').read_bytes() != binding_overlay(proof):
        raise ValueError('Actual saved twenty-one-Action source or active bindings changed')
    for name, row in evidence['source_export_files'].items():
        if actual[name] != row['sha256']:
            raise ValueError('Matched source/model/clip/ball input differs: '+name)
    if (package/'source-manifest.json').read_bytes() != encode(manifest(proof)):
        raise ValueError('Matched visual source manifest changed')
    return proof, manifest(proof)


def select_source(package, study=None):
    if study is not None:
        raise ValueError('Installed Rodman visual layer rejects external source/study override before export')
    proof, _ = guard(package)
    return Path(package)/'rodman.blend', proof
