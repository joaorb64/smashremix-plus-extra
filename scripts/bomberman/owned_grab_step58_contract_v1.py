"""Private actual58/284-role contract; the owned280 parent remains distinct.

First preparation authenticates the saved study. Subsequent exports consume the
owned scene/profile and reconstruct the complete real280 parent in their output;
they do not open a historical study, native receipt or ignored backup.
"""
import base64
import json
from pathlib import Path
from types import MappingProxyType

from scripts.bomberman import owned_captured_source56_v1 as PARENT
from scripts.bomberman import grab_step58_roles_v1 as ROLES

ROOT, SAFE = PARENT.ROOT, PARENT.SAFE
chain, need, sha, encode, canonical = PARENT.chain, PARENT.need, PARENT.sha, PARENT.encode, PARENT.canonical
replay_packet, packet_metadata = PARENT.replay_packet, PARENT.packet_metadata
ORIGINAL_ROM_SHA, BACKUP = PARENT.ORIGINAL_ROM_SHA, PARENT.BACKUP
SCHEMA = 'bomberman-private-owned58-leading-foot-grab-source-v1'
PROFILE = 'grab_step_source/profile.json'
SCENE = 'bomberman-owned-grab-step-source58-v1.blend'
SCENE_SHA = '97e9a7c45a99b6d062bd85921f21378c16b56cac771726f408840c8b4ac290bd'
AUTHOR_SHA = '755ad66275099148ebe8e7790200d48abc1d71e560722bd3bd95a8f722e7dbdb'
AUTHOR_HELPER_SHA = '392a3d1fee4f1ff1f91b105b90c9f8d88f225e44f9efa6805930fb446e2125ec'
VISUAL_SHA = '9f171f246e5c3fe8a45de767ad750e52bdd723e4dd6e825046a1ec2a5f8b3109'
VARIANT_SHA = {
    'GRAB_STEP_RESEARCH_V1': '44f3c14f6f2713db4c85182abb5061870020edd8a77f00dc5ebdd939af854280',
    'GRAB_PULL_STEP_RESEARCH_V1': 'a7cd5a5f77d1a10b9ed0deb0b60b376345067c2424307f7ce0ad2068b7e8b1f6',
}
NEW_PACKETS = tuple('animations/' + ROLES.FILES[n] for n in ROLES.VARIANTS)
NEW_FILES = (PROFILE, SCENE, *NEW_PACKETS)
REPLACED = ('main.asm', 'animation_sources.json', 'source-manifest.json')


def _parent_bytes(files):
    """Exact byte contract on a complete280 value, not an old guard on58."""
    need(len(files) in (280, 281) and (len(files) == 280 or BACKUP in files), 'Complete parent280/optional backup required')
    core = {n: sha(b) for n, b in files.items() if n not in (PARENT.PROFILE, 'source-manifest.json', BACKUP)}
    profile_raw = files[PARENT.PROFILE]; profile = json.loads(profile_raw)
    historical_profile = base64.b64decode(profile['historical_private_profile_RAW_base64'], validate=True)
    historical_manifest = base64.b64decode(profile['historical_private_manifest_RAW_base64'], validate=True)
    need(profile_raw == PARENT.encode(PARENT.public_profile(historical_profile, historical_manifest, core)),
        'Complete reconstructed owned280 profile/payload authority differs')
    need(files['source-manifest.json'] == PARENT.public_manifest(historical_manifest, profile_raw),
        'Complete reconstructed owned280 managed manifest differs')
    manifest = json.loads(files['source-manifest.json'])
    need(len(manifest['files']) == 237 and all(n in files and sha(files[n]) == h for n, h in manifest['files'].items()),
        'Complete parent237 managed files differ')
    need(len([n for n in files if n.startswith('animations/')]) == 199
        and sha(files[PARENT.SCENE]) == PARENT.SCENE_SHA
        and sha(files[PARENT.PACKET]) == PARENT.PACKET_SHA, 'Parent199/scene56/captured CUB differ')
    return profile, manifest


def authority_from_study(parent, study, review_path):
    study, review_path = chain(study), chain(review_path)
    raw = chain(study/'source-step58-study.json').read_bytes(); author = json.loads(raw)
    review_raw = review_path.read_bytes(); review = json.loads(review_raw)
    need(sha(raw) == AUTHOR_SHA and author['passed'] is True and author['source_saved'] is True
        and author['schema'] == 'bomberman-owned56-private58-one-leading-foot-step-source-study-v3'
        and author['final_protection']['all_exact'] is True, 'Exact successful saved58 source study required')
    need(sha(review_raw) == VISUAL_SHA and review['source_acting_accepted_for_private_research'] is True
        and review['DK_contact_or_clearance_accepted'] is False, 'Exact limited source-acting review required')
    need(author['source_RAW'] == {n: sha(b) for n, b in parent.items()}, 'Study actual owned280 input differs')
    scene = chain(author['candidate'])
    need(scene.is_relative_to(study) and sha(scene.read_bytes()) == author['candidate_sha256'] == SCENE_SHA,
        'Exact saved58 scene required')
    authority = dict(author_receipt_sha256=AUTHOR_SHA, author_helper_sha256=AUTHOR_HELPER_SHA,
        limited_source_visual_review_sha256=VISUAL_SHA, source58_scene_sha256=SCENE_SHA,
        old56_Action_records=author['old56_Action_records'], variants=author['variants'],
        assets_sha256=author['assets_sha256'], material_ownership=author['material_ownership'],
        complete_original_control_context=author['original_complete_control'])
    validate_authority(parent, authority)
    return authority, scene.read_bytes()


def validate_authority(parent, authority):
    old, _manifest = _parent_bytes(parent)
    expected_actions = dict(old['protected55_Action_records'])
    expected_actions[ROLES.ACTION] = old['captured_Action_record_sha256']
    need(authority['author_receipt_sha256'] == AUTHOR_SHA
        and authority['author_helper_sha256'] == AUTHOR_HELPER_SHA
        and authority['limited_source_visual_review_sha256'] == VISUAL_SHA
        and authority['source58_scene_sha256'] == SCENE_SHA, 'Saved58 literal authority differs')
    need(authority['old56_Action_records'] == expected_actions
        and authority['assets_sha256'] == old['assets_sha256']
        and canonical(authority['material_ownership']) == canonical(old['material_ownership'])
        and authority['complete_original_control_context'] == old['complete_original_control_context'],
        'Actual58 retained56/assets/materials/full control context differs')
    need(set(authority['variants']) == set(ROLES.VARIANTS), 'Exactly two declared source variants required')
    for slot, (parent_slot, _marker, ticks, _status) in ROLES.VARIANTS.items():
        need(authority['variants'][slot] == dict(action='BOMBERMAN_' + slot, parent=parent_slot,
            duration=ticks, record_sha256=VARIANT_SHA[slot]), 'Exact saved58 variant record differs: ' + slot)


def profile(parent, authority, packets=None):
    validate_authority(parent, authority)
    core = {n: sha(b) for n, b in parent.items() if n != BACKUP}
    need(len(core) == 280, 'Actual full parent280 required')
    return dict(schema=SCHEMA, source_role='private-leading-foot-step-research',
        required_core_files=284, source_Actions=58, animation_files=201,
        parent_owned280_core_SHA256=core, parent_replaced_RAW_base64={
            n: base64.b64encode(parent[n]).decode('ascii') for n in REPLACED},
        authority=authority, source58_scene=SCENE, source58_scene_sha256=SCENE_SHA,
        new_packets=packets, current_R30_events_and_push72_preserved=True,
        original199_packets_preserved=True, DK_contact_or_clearance_accepted=False,
        native_or_GPU_or_gameplay_or_adoption_accepted=False)


def prepare_files(parent, authority, scene):
    need(sha(scene) == SCENE_SHA, 'Owned new58 scene SHA differs')
    result = dict(parent)
    need(not set(NEW_FILES).intersection(result), 'New private source paths must not alias parent files')
    result[SCENE] = scene; result[PROFILE] = encode(profile(parent, authority))
    return result


def restore_parent(files, value):
    parent = {n: b for n, b in files.items() if n not in NEW_FILES}
    for n in REPLACED:
        parent[n] = base64.b64decode(value['parent_replaced_RAW_base64'][n], validate=True)
    need({n: sha(b) for n, b in parent.items() if n != BACKUP} == value['parent_owned280_core_SHA256'],
        'Whole real parent280 byte reconstruction differs')
    _parent_bytes(parent)
    return parent


def guard(source):
    """The base extractor receives an explicit prepared282 subject, not280."""
    files = SAFE.snapshot(chain(source), 285); value = json.loads(files[PROFILE])
    parent = restore_parent(files, value)
    need(set(files) == set(parent) | {PROFILE, SCENE}, 'Exact prepared282 source domain required')
    need(files[PROFILE] == encode(profile(parent, value['authority']))
        and sha(files[SCENE]) == SCENE_SHA, 'Complete prepared source58 profile/scene differs')
    return dict(files=MappingProxyType(files), parent_files=MappingProxyType(parent),
        profile=value, parent_profile=json.loads(parent[PARENT.PROFILE]), manifest=json.loads(parent['source-manifest.json']))


def matched_manifest(parent, files, profile_raw):
    result = json.loads(parent['source-manifest.json'])
    result['parent_owned56_marker'] = result.pop('owned_captured_tuck_source')
    result['blend_sha256'] = SCENE_SHA; result['owned_clips'] = 58
    for n in ('main.asm', 'animation_sources.json', PROFILE, *NEW_PACKETS):
        result['files'][n] = sha(profile_raw) if n == PROFILE else sha(files[n])
    result['owned_grab_step_source'] = dict(schema=SCHEMA, profile=PROFILE, profile_sha256=sha(profile_raw),
        active_scene=SCENE, scene_sha256=SCENE_SHA, required_core_files=284,
        actual_source_Actions=58, original199_packets_preserved=True, new_streams=2,
        R30_events_and_push72_preserved=True, native_contact_accepted=False)
    return encode(result)


def compose(parent, authority, scene, generated):
    result = dict(parent); result.update(generated); result[SCENE] = scene
    packets = {n: dict(bytes=len(result[n]), sha256=sha(result[n])) for n in NEW_PACKETS}
    result[PROFILE] = encode(profile(parent, authority, packets))
    result['source-manifest.json'] = matched_manifest(parent, result, result[PROFILE])
    validate_matched_files(result)
    return result


def validate_matched_files(files):
    value = json.loads(files[PROFILE]); parent = restore_parent(files, value)
    need(set(files) == set(parent) | set(NEW_FILES), 'Exact matched284 source domain required')
    packets = {n: dict(bytes=len(files[n]), sha256=sha(files[n])) for n in NEW_PACKETS}
    need(files[PROFILE] == encode(profile(parent, value['authority'], packets))
        and sha(files[SCENE]) == SCENE_SHA, 'Whole matched58 role profile differs')
    allowed = set(REPLACED)
    need(all(files[n] == b for n, b in parent.items() if n not in allowed),
        'Original199/model/Main/config/runtime/audio/Jet/suits/source56 changed')
    need(files['main.asm'] == ROLES.bind_main(parent['main.asm']), 'Only the two current A6/A7 aliases may change')
    metadata = json.loads(files['animation_sources.json']); old = json.loads(parent['animation_sources.json'])
    need(set(metadata['owned']) == set(old['owned']) | set(ROLES.VARIANTS)
        and all(metadata['owned'][n] == row for n, row in old['owned'].items())
        and metadata['compatibility'] == old['compatibility'], 'Actual58 metadata must retain all historical rows')
    need(files['source-manifest.json'] == matched_manifest(parent, files, files[PROFILE]),
        'Whole matched284 managed manifest differs')
    manifest = json.loads(files['source-manifest.json'])
    need(len(manifest['files']) == 240 and all(sha(files[n]) == h for n, h in manifest['files'].items())
        and len([n for n in files if n.startswith('animations/')]) == 201, 'Actual240-managed/201-packet domain differs')
    return dict(files=MappingProxyType(files), parent_files=MappingProxyType(parent), profile=value, manifest=manifest)


def guard_matched(source):
    return validate_matched_files(SAFE.snapshot(chain(source), 285))


def materialize(files, destination):
    destination = chain(destination, True)
    need(not destination.exists() and destination.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh artifact view required')
    destination.mkdir(parents=True, exist_ok=False)
    # Preserve every old File allocator order, then the two explicitly new paths.
    order = [n for n in files if n not in NEW_PACKETS] + [n for n in NEW_PACKETS if n in files]
    for name in order:
        target = destination.joinpath(*SAFE.relative(name)); target.parent.mkdir(parents=True, exist_ok=True)
        chain(target.parent)
        with target.open('xb') as stream: stream.write(files[name])
    need(SAFE.snapshot(destination, 285) == dict(files), 'Whole materialized source view differs')
    return destination
