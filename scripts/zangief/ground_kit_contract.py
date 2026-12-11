"""Small matched-source contract for the reviewed original crouch/tilt layer.

The original33 inventory and export manifest remain immutable predecessors.
This module performs no installation, Blender work or native acceptance.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.zangief.crouch_data import CROUCH
from scripts.zangief.tilt_data import TILTS
from scripts.zangief.ground_kit_moves import move_data, integration_source
from scripts.zangief.signature_data import artifact_digest

OVERLAYS = {'zangief.blend', 'animation_sources.json', 'main.asm', 'export-manifest.json'}
NEW_SLOTS = {**CROUCH, **TILTS}
ADDITIONS = {'animations/'+s+'.bin' for s in NEW_SLOTS} | {'tilt_data.asm', 'ground-kit-source.json'}
SOURCE = 'e416613b126f9e7c707051c03ea9ee12d721fd166be5d3307273a9a11d862d1e'
AUDIT = 'a5cf0140bffdd8f999d035eb4fb9c984119b9f272f50c67e473a2d7b43a9eb54'
CROUCH_SOURCE = '3aac51be7171af036a0f77e1a82da84a7e1d0d0ed7842c10c59a17fb1a577af7'
SOURCE_PROOF_SHA256 = 'b5e8a5b7acfba22210308462bcd4ac35bd12f8b8d7ed3643db6a3bcf772442e3'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False)+'\n').encode('utf-8')


def inventory(package):
    package = Path(package)
    return {p.relative_to(package).as_posix(): sha(p) for p in sorted(package.rglob('*')) if p.is_file()}


def record(name, data):
    normalized = data.replace(b'\r\n', b'\n') if name.endswith(('.asm', '.txt')) else data
    return dict(bytes=len(normalized), sha256=artifact_digest(name, data))


def prepare(package, study, audit_path, review_path, crouch_study, crouch_review):
    """Validate real completed studies, then compact their unchanged evidence."""
    package, study, crouch_study = map(Path, (package, study, crouch_study))
    author_path = study/'authoring.json'
    author = json.loads(author_path.read_bytes())
    audit = json.loads(Path(audit_path).read_bytes())
    review = json.loads(Path(review_path).read_bytes())
    crouch = json.loads((crouch_study/'authoring.json').read_bytes())
    crouch_audit_path = crouch_study/'audit-v1/source-native-crouch-audit.json'
    crouch_audit = json.loads(crouch_audit_path.read_bytes())
    crouch_visual = json.loads(Path(crouch_review).read_bytes())
    before = inventory(package)
    if len(before) != 33 or before != author['canonical33_RAW'] or before != crouch['canonical33_RAW']:
        raise ValueError('Exact selected original33 physical inputs required')
    if not author['pass_all'] or author['candidate_sha256'] != SOURCE or sha(author['candidate']) != SOURCE:
        raise ValueError('Exact accepted saved seventeen-Action source required')
    if sha(audit_path) != AUDIT or not audit['pass_all'] or audit['source_sha256'] != SOURCE:
        raise ValueError('Exact unchanged passed649-quarter strict audit required')
    if review.get('strict_audit_sha256') != AUDIT or review.get('author_sha256') != sha(author_path):
        raise ValueError('Actual coordinator full source/packed movie review differs')
    # Also verifies all actual128 active hand quarters and same-source acceptance.
    commands, spheres = move_data(audit, review)
    if not crouch['pass_all'] or crouch['candidate_sha256'] != CROUCH_SOURCE or sha(crouch['candidate']) != CROUCH_SOURCE:
        raise ValueError('Accepted owned crouch source required')
    if sha(crouch_audit_path) != author['owned_crouch_audit_sha256'] or not crouch_audit['pass_all'] or (crouch_audit['quarter_rows'], crouch_audit['hurt_rows_count'], crouch_audit['join_rows']) != (715, 7865, 6):
        raise ValueError('Actual complete passed715-quarter owned crouch proof required')
    if sha(crouch_review) != author['full_crouch_source_packed_visual_review_sha256']:
        raise ValueError('Preserve exact earlier full six-movie crouch review')
    # Its actual review schema is retained, not translated into new acceptance.
    if not crouch_visual.get('accepted_for_tilt_source_endpoint'):
        raise ValueError('Earlier root full crouch review lacks source acceptance')
    old = author['preserved12_native']
    animations = {s: dict(action=r['action'], loop=r['loop'], sha256=r['sha256']) for s, r in old.items()}
    animations.update({s: dict(action=r['action'], loop=False, sha256=r['sha256']) for s, r in author['new_animation_reports'].items()})
    if len(animations) != 17 or len(author['preserved12_actions']) != 12 or len(author['new5_actions']) != 5:
        raise ValueError('Exactly twelve preserved plus five original source Actions required')
    for slot, row in animations.items():
        if slot in author['new_animation_reports']:
            path = study/'animations'/(slot+'.bin')
        else:
            path = Path(old[slot]['path'])
        if sha(path) != row['sha256']:
            raise ValueError('Actual previously reviewed native clip changed: '+slot)
    compact_audit = {k: audit[k] for k in ('pass_all', 'source_sha256', 'quarter_rows', 'hurt_rows_count', 'join_rows', 'default_size_applied_once', 'active_hand_surface_rows')}
    return dict(schema='zangief-owned-crouch-five-tilt-layer-v1',
        predecessor33_RAW=before,
        predecessor_export_manifest_RAW=(package/'export-manifest.json').read_bytes().decode('utf-8'),
        predecessor_animation_sources_RAW=(package/'animation_sources.json').read_bytes().decode('utf-8'),
        predecessor_main_RAW=(package/'main.asm').read_bytes().decode('utf-8'),
        source_sha256=SOURCE, source_asset_sha256=author['all_old_source_assets_sha256'],
        all17_Actions={**author['preserved12_actions'], **author['new5_actions']}, animations=animations,
        original12_Action_hashes=author['preserved12_actions'],
        author_sha256=sha(author_path), strict_audit_sha256=AUDIT,
        strict_audit_contact_evidence=compact_audit,
        accepted_full_tilt_review_RAW=Path(review_path).read_bytes().decode('utf-8'),
        owned_crouch_source_sha256=CROUCH_SOURCE, owned_crouch_author_sha256=sha(crouch_study/'authoring.json'),
        owned_crouch_strict_audit_sha256=sha(crouch_audit_path),
        accepted_full_crouch_review_RAW=Path(crouch_review).read_bytes().decode('utf-8'),
        hand_spheres=spheres, tilt_commands_sha256=hashlib.sha256(commands).hexdigest(),
        overlays=sorted(OVERLAYS), additions=sorted(ADDITIONS),
        old_SPD_lariat_and_source_assets_unchanged=True,
        compiled_native_qualification_pending=True, live_gameplay_verified=False)


def source_bindings(proof):
    original = json.loads(proof['predecessor_animation_sources_RAW'])
    for slot in NEW_SLOTS:
        row = proof['animations'][slot]
        original[slot] = dict(action=row['action'], loop=row['loop'])
    original['_ground_kit_status'] = 'Original owned crouch/five wrestling tilts; compiled qualification and manual gameplay acceptance tracked separately.'
    return encode(original)


def main_source(proof):
    if '_capture_attachment_layer_v1' in proof:
        from scripts.zangief.capture_attachment_v1 import main_source as capture_main_source
        return capture_main_source(proof)
    original = proof['predecessor_main_RAW'].encode('utf-8')
    return original+(b'' if original.endswith(b'\n') else b'\n')+integration_source()


def commands(proof):
    data, spheres = move_data(proof['strict_audit_contact_evidence'], json.loads(proof['accepted_full_tilt_review_RAW']))
    if spheres != proof['hand_spheres'] or hashlib.sha256(data).hexdigest() != proof['tilt_commands_sha256']:
        raise ValueError('Recorded source hand spheres or current event generator changed')
    return data


def manifest(package, proof):
    """Extend the predecessor, preserving its old proof pins and model reports."""
    package = Path(package)
    if '_capture_attachment_layer_v1' in proof:
        from scripts.zangief.capture_attachment_v1 import manifest as capture_manifest
        return capture_manifest(package, proof)
    result = copy.deepcopy(json.loads(proof['predecessor_export_manifest_RAW']))
    result.update(source_blend_sha256=proof['source_sha256'],
        status='owned_ground_kit_offline_export_gameplay_unverified',
        ground_kit=dict(source='ground-kit-source.json', source_actions=17, owned_bindings=19,
            strict_tilt_audit_sha256=proof['strict_audit_sha256'],
            strict_crouch_audit_sha256=proof['owned_crouch_strict_audit_sha256'],
            native_qualification_tracked_separately=True, live_gameplay_verified=False))
    for slot in NEW_SLOTS:
        result['animations'][slot] = dict(action=proof['animations'][slot]['action'],
            source_sha256=proof['source_sha256'],
            native_sha256=proof['animations'][slot]['sha256'],
            loop=proof['animations'][slot]['loop'],
            duration_ticks=NEW_SLOTS[slot]['duration'])
    names = {'zangief.blend', 'main.asm', 'animation_sources.json'} | ADDITIONS
    for name in sorted(names):
        result['files'][name] = record(name, (package/name).read_bytes())
    return result


def guard(package):
    package = Path(package)
    if (package / 'capture-attachment-source.json').exists():
        from scripts.zangief.capture_attachment_v1 import guard as capture_guard
        return capture_guard(package)
    raw = (package/'ground-kit-source.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_PROOF_SHA256:
        raise ValueError('Exact actually exported reviewed seventeen-Action source proof RAW required; provenance cannot be rebased')
    proof = json.loads(raw)
    if proof['schema'] != 'zangief-owned-crouch-five-tilt-layer-v1' or proof['source_sha256'] != SOURCE or proof['strict_audit_sha256'] != AUDIT:
        raise ValueError('Unrecognized reviewed matched ground-kit source layer')
    before = proof['predecessor33_RAW']; actual = inventory(package)
    if len(before) != 33 or len(actual) != 43 or set(actual) != set(before)|ADDITIONS:
        raise ValueError('Complete original33 plus ten-input ground-kit layer required')
    if any(actual[n] != h for n, h in before.items() if n not in OVERLAYS):
        raise ValueError('Protected one of29 original source/export/kit inputs changed')
    if actual['zangief.blend'] != SOURCE:
        raise ValueError('Canonical source differs from the reviewed seventeen-Action source')
    if (package/'animation_sources.json').read_bytes() != source_bindings(proof) or (package/'main.asm').read_bytes() != main_source(proof):
        raise ValueError('Ordinary native bindings or original SPD/lariat include changed')
    if (package/'tilt_data.asm').read_bytes() != commands(proof):
        raise ValueError('Actual native source-derived physical tilt commands changed')
    for slot, row in proof['animations'].items():
        if actual['animations/'+slot+'.bin'] != row['sha256']:
            raise ValueError('Actual native matched clip changed: '+slot)
    expected = manifest(package, proof)
    if (package/'export-manifest.json').read_bytes() != encode(expected):
        raise ValueError('Matched export manifest or preserved predecessor pins changed')
    return proof, expected
