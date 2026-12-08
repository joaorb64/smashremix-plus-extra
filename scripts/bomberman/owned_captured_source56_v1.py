"""Closed owned56/280-core source contract; historical receipts are inert IDs.

Only bomberman.blend1 is optional. No old source scene, capture, qualification,
ignored support directory or historical report is opened by the routine guard.
"""
import base64
import hashlib
import json
from pathlib import Path
from types import MappingProxyType

from scripts.bomberman import captured_tuck_matched_contract_v2 as PRIVATE

ROOT = Path(__file__).absolute().parents[2]
SAFE = PRIVATE.SAFE
chain, need = PRIVATE.chain, PRIVATE.need
SCHEMA = 'bomberman-owned56-closed280-source-v1'
PROFILE, SCENE, PACKET = PRIVATE.PROFILE, PRIVATE.SCENE, PRIVATE.PACKET
SCENE_SHA, PACKET_SHA = PRIVATE.SCENE_SHA, PRIVATE.PACKET_SHA
BACKUP = 'bomberman.blend1'
PRIVATE_PROFILE_SHA = '1582f289690a08195f0fcd3df9bd1ba2cda65142a32d01a34a9ff9021aa7d7c6'
PRIVATE_MANIFEST_SHA = '450cc336e17cca49fa24d1cdfb5a42c8de3231c8ae584f6ae469a0308557ad08'
CORE_MAP_SHA = '4c06b89d8193f20fd3500ea3f08de1c6f507a672c25ef03399c66e7ff69da13b'
ORIGINAL_ROM_SHA = 'cf2e1875a9b136975e03799feb1ef38d1c351ec153017ce077e3092c72627846'
QUALIFIED_ROM_SHA = '922e11ab57b45d564744f44a1245b463a024c35edfcd5b812cafbe909a080a0e'
QUALIFIED_SYMBOLS_SHA = '5771c1cd0b6d879dd97c2b6453c6acf932994c0e1dfc438e0b1ec10bbf270a80'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def public_profile(private_raw, manifest_raw, core_hashes):
    need(sha(private_raw) == PRIVATE_PROFILE_SHA and sha(manifest_raw) == PRIVATE_MANIFEST_SHA,
        'Exact qualified private role metadata required')
    need(sha(canonical(core_hashes)) == CORE_MAP_SHA and len(core_hashes) == 278,
        'Exact qualified required payload/source domain required')
    private = json.loads(private_raw)
    profile = dict(private)
    profile.update(schema=SCHEMA, source_role='owned56-closed-routine-export',
        historical_private_profile_RAW_base64=base64.b64encode(private_raw).decode('ascii'),
        historical_private_manifest_RAW_base64=base64.b64encode(manifest_raw).decode('ascii'),
        required_core_except_profile_manifest_SHA256=core_hashes,
        required_core_files=280, optional_preserved_backup=BACKUP,
        original_SSB64_ROM_sha256=ORIGINAL_ROM_SHA,
        routine_read_set=['owned required280 source files', 'locked original SSB64 ROM', 'locked exporter code/dependencies'],
        historical_qualification_identities=dict(ROM_sha256=QUALIFIED_ROM_SHA, symbols_sha256=QUALIFIED_SYMBOLS_SHA,
            compiled_qualification='79a95ee50bf381b5689fcccfbdb6f1eb4682671280921e5ad5311e9b14f3f073',
            native_capture='9d5ebb5692b8686c4f49d23337e33d9f354fcbf5eec591a496f3d9e7ed160bdd',
            native_head_surfaces='ac6de67eac37dcee985c446fd15ae64f9e59751bc7ee875ea1b92035e083642c',
            native_quarters='6223aa80e22c99eff9dc379571eb406c23399e1d398f44999730b8a56c65e6e0'),
        current_public_export_and_compiled_parity_required=True,
        audible_or_GPU_or_gameplay_acceptance=False)
    return profile


def public_manifest(manifest_raw, profile_raw):
    need(sha(manifest_raw) == PRIVATE_MANIFEST_SHA, 'Exact historical managed-file authority required')
    manifest = json.loads(manifest_raw)
    manifest['files'][PROFILE] = sha(profile_raw)
    manifest['owned_captured_tuck_source'] = dict(schema=SCHEMA, profile=PROFILE,
        profile_sha256=sha(profile_raw), active_scene=SCENE, scene_sha256=SCENE_SHA,
        actual_source_Actions=56, required_core_files=280, optional_backup=BACKUP,
        finite_packet_sha256=PACKET_SHA, original150_and177_binding_preserved=True,
        historical_compiled_ROM_sha256=QUALIFIED_ROM_SHA,
        current_public_export_and_compiled_parity_required=True)
    return encode(manifest)


def source_files(source):
    # snapshot validates every actual parent/file and rejects reparse points.
    files = SAFE.snapshot(chain(source), 281)
    need(len(files) in (280, 281), 'Exactly required280 plus optional named backup allowed')
    return files


def guard(source):
    files = source_files(source)
    profile_raw = files[PROFILE]; profile = json.loads(profile_raw)
    need(profile.get('schema') == SCHEMA, 'Named owned56 source contract required')
    private_raw = base64.b64decode(profile['historical_private_profile_RAW_base64'], validate=True)
    manifest_raw = base64.b64decode(profile['historical_private_manifest_RAW_base64'], validate=True)
    core = {n:sha(b) for n,b in files.items() if n not in (PROFILE, 'source-manifest.json', BACKUP)}
    expected = public_profile(private_raw, manifest_raw, core)
    need(profile_raw == encode(expected), 'Complete owned profile differs from exact authenticated roles')
    need(files['source-manifest.json'] == public_manifest(manifest_raw, profile_raw), 'Owned managed manifest differs')
    manifest = json.loads(files['source-manifest.json'])
    need(len(manifest['files']) == 237 and len([n for n in files if n.startswith('animations/')]) == 199,
        'Actual199-packet/237-managed source domain differs')
    need(all(n in files and sha(files[n]) == h for n,h in manifest['files'].items()), 'Managed source payload mismatch')
    need(sha(files[SCENE]) == SCENE_SHA and sha(files[PACKET]) == PACKET_SHA, 'Actual owned scene or finite cubic differs')
    return dict(files=MappingProxyType(files), profile=profile, manifest=manifest,
        core_files=MappingProxyType({n:b for n,b in files.items() if n != BACKUP}),
        required_core_files=280, physical_files=len(files))


def from_private(source):
    """One-time preparation from the sealed private281; no old capture required."""
    files = SAFE.snapshot(chain(source), 281)
    need(len(files) == 281 and BACKUP in files, 'Actual sealed full private281 required')
    core = {n:sha(b) for n,b in files.items() if n not in (PROFILE, 'source-manifest.json', BACKUP)}
    profile_raw = encode(public_profile(files[PROFILE], files['source-manifest.json'], core))
    files[PROFILE] = profile_raw
    files['source-manifest.json'] = public_manifest(files['source-manifest.json'], profile_raw)
    return files


def materialize(files, destination):
    destination = chain(destination, True)
    need(not destination.exists() and destination.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh artifact package required')
    destination.mkdir(parents=True, exist_ok=False)
    # Preserve inherited File allocator order. The one new ZZ path stays last.
    names = [n for n in files if n != PACKET]+[PACKET]
    for name in names:
        path = destination.joinpath(*SAFE.relative(name)); path.parent.mkdir(parents=True, exist_ok=True)
        chain(path.parent)
        with path.open('xb') as stream:
            stream.write(files[name])
    need(SAFE.snapshot(destination, 281) == dict(files), 'Materialized actual source inventory differs')
    return destination


# The pure serializer is unchanged; no historical study is read here.
replay_packet, packet_metadata = PRIVATE.replay_packet, PRIVATE.packet_metadata
