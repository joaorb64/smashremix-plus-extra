"""Uninstalled97-file source60/active59 RUN trial; no public/native approval.

The real historical59 source remains subzero.blend. A second owned scene and
profile describe the new RUN. No legacy95 eligibility or evidence is rewritten.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import stat

from scripts.subzero import menu_contract as LEGACY

SCHEMA = 'subzero-run-articulated-private97-source60-active59-v1'
PROFILE_SCHEMA = 'subzero-run-articulated-owned-source-profile-v1'
SCENE = 'run_source/subzero-run-articulated-v2.blend'
PROFILE = 'run_source/profile.json'
ACTION = 'SUBZERO_RUN_ARTICULATED_V2'
MARKER = 'own_run_articulation_trial'
OVERLAYS = {'animations/RUN.bin', 'animation_sources.json', 'export-manifest.json'}
ADDITIONS = {SCENE, PROFILE}
SOURCE59 = '07b89a5285c080117075699eab6b1afdbc4a2b8fe631dffa78d27318b2fc668e'
SOURCE60 = 'ec4c2f83015348fa21e9431d80ae2ac5cacc9fcf172ba328663591a8e067fe80'
MANIFEST95 = '21f8a50db7173729f8dcf30566e7f83b8a6bf362e4bc70d9227e7594b9d16b2b'
OLD_RUN = '76ee435ddd9a2206e4c1491cfe4fd5df8aa1e074d404c2b80a4d963749a47ed8'
NEW_RUN = 'ca19e00eff882e3a3f83c982e65d641b04f69fc10279daa81b9119f1e43b58e9'
PINS = {
    'authoring': 'a0c3ba9debc5c7912caf280235adfcfcd4797b012fe4bcd81783187ea764dc7d',
    'prefix': 'ad14b7edc96d1a010ee16bdcdc80d0aa861dc16208a93fd528f74f9da22272c6',
    'byte_review': '58dc5655a135881023467774a3ad1ded9757e6db5e4db21fe3a89003a49546e5',
    'visual_review': '9a8d5295430a6a0f0365fc9591f164e820e8213c1de3bf1c5dfa802ca6ac1451',
    'encoding': 'db1a3f0ababe2ffc4bfe4c3b899dd1ed987d2c375561ff1448472f3b6fb8d25f',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sha(path):
    return digest(Path(path).read_bytes())


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def read(path):
    return json.loads(Path(path).read_bytes())


def safe(root, name):
    root = Path(root).absolute()
    relative = Path(name)
    if relative.is_absolute() or relative.drive or '..' in relative.parts or relative.as_posix() != name:
        raise ValueError('Only explicit relative owned file names')
    path = root / relative
    for ancestor in [root, *list(path.relative_to(root).parents)[:-1]]:
        candidate = ancestor if ancestor.is_absolute() else root / ancestor
        s = candidate.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('No linked/reparse source directories')
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
        raise ValueError('Only real regular owned files')
    return path


def inventory(root):
    root, result = Path(root).absolute(), {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs:
            s = (Path(directory)/name).lstat()
            if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
                raise ValueError('Unknown linked/reparse package directory')
        for name in files:
            p = Path(directory)/name
            rel = p.relative_to(root).as_posix()
            result[rel] = sha(safe(root, rel))
    return result


def evidence(profile):
    if set(profile['evidence_RAW']) != set(PINS):
        raise ValueError('Exact five actual V2 evidence subjects required')
    records = {}
    for name, expected in PINS.items():
        text = profile['evidence_RAW'][name]
        if type(text) is not str or digest(text.encode()) != expected:
            raise ValueError('Actual V2 evidence RAW changed: ' + name)
        records[name] = json.loads(text)
    a, p, b, v, e = (records[k] for k in ('authoring','prefix','byte_review','visual_review','encoding'))
    if (a['passed'] is not True or a['candidate_sha256'] != SOURCE60
            or a['source_sha256'] != SOURCE59 or a['candidate_action_count'] != 60
            or a['candidate_Action'] != ACTION or a['candidate_native']['sha256'] != NEW_RUN
            or a['original59_Actions_preserved'] is not True or a['source59_unchanged'] is not True
            or a['current_canonical95_RAW'] != profile['predecessor95_RAW']):
        raise ValueError('Actual source60/original59 preservation authority differs')
    if (p['complete81'] is not True or len(p['rows']) != 81 or len(p['hurt_rows']) != 231
            or b['passed'] is not True or b['source_candidate_sha256'] != SOURCE60
            or b['quarter_rows'] != 81 or b['integer_IK_rows'] != 38
            or b['candidate_RUN_sha256'] != NEW_RUN):
        raise ValueError('Actual source/packed/independent-byte trial differs')
    if (v['accepted_for_native_trial_preparation_only'] is not True
            or v['full_acting_or_final_visual_approval'] is not False
            or v['public_dispatch_install_or_native_acceptance'] is not False
            or v['source_sha256'] != SOURCE60 or e['actual_raw_images'] != 84
            or e['complete_GIFs'] != 4 or e['whole_RAW_boards'] != 4 or e['whole_decoded_boards'] != 4):
        raise ValueError('Only the actual incremental visual/native-preparation scope is supported')
    return records


def validate_profile(profile):
    if set(profile) != {'schema','scene','action','historical_source','predecessor95_RAW',
            'historical_manifest_patch','historical_bindings_RAW','historical_RUN_hex',
            'evidence_RAW','native_or_public_accepted'}:
        raise ValueError('Exact owned private profile fields required')
    if (profile['schema'] != PROFILE_SCHEMA or profile['scene'] != SCENE or profile['action'] != ACTION
            or profile['historical_source'] != 'subzero.blend' or profile['native_or_public_accepted'] is not False):
        raise ValueError('Private source profile is not public/native approval')
    old = profile['predecessor95_RAW']
    if len(old) != 95 or old['subzero.blend'] != SOURCE59 or old['export-manifest.json'] != MANIFEST95:
        raise ValueError('Only actual original95/07b source is supported')
    if digest(profile['historical_bindings_RAW'].encode()) != old['animation_sources.json']:
        raise ValueError('Historical binding RAW differs')
    raw = bytes.fromhex(profile['historical_RUN_hex'])
    if len(raw) != 3620 or digest(raw) != OLD_RUN or old['animations/RUN.bin'] != OLD_RUN:
        raise ValueError('Historical physical RUN bytes were not preserved')
    if set(profile['historical_manifest_patch']) != {'schema','RUN','files'}:
        raise ValueError('Only exact reverse-projection operands are permitted')
    return evidence(profile)


def bindings(profile):
    result = json.loads(profile['historical_bindings_RAW'])
    active = {s:r for s,r in result.items() if isinstance(r,dict) and 'action' in r}
    if len(active) != 59 or active['RUN'] != dict(action='SUBZERO_RUN', loop=True):
        raise ValueError('Exact original59 binding family required')
    result['RUN'] = dict(result['RUN'], action=ACTION)
    result['_status'] = ('Private source60/active59 RUN articulation trial; original menu/native '
        'evidence is historical. New RUN compiled/native/runtime appearance acceptance pending.')
    return result


def historical_manifest(current, profile):
    old = copy.deepcopy(current)
    if old.pop(MARKER, None) is None:
        raise ValueError('Missing explicit current RUN trial marker')
    patch = profile['historical_manifest_patch']
    old['schema'] = patch['schema']
    old['animations']['RUN'] = patch['RUN']
    old['files'] = patch['files']
    if digest(encode(old)) != MANIFEST95:
        raise ValueError('Actual historical95 manifest cannot be recovered RAW-exact')
    return old


def manifest(package, profile, old):
    records = validate_profile(profile)
    result = copy.deepcopy(old)
    result['schema'] = SCHEMA
    result['animations']['RUN'] = dict(action=ACTION, report=records['authoring']['candidate_native'],
        markers=old['animations']['RUN']['markers'])
    result[MARKER] = dict(profile=PROFILE, profile_sha256=sha(Path(package)/PROFILE),
        source_scene=SCENE, source_scene_sha256=SOURCE60, active_RUN_action=ACTION,
        active_RUN_sha256=NEW_RUN, preserved_source59_sha256=SOURCE59,
        historical95_manifest_sha256=MANIFEST95, full_acting_or_native_or_public_accepted=False)
    expected = set(profile['predecessor95_RAW']) | ADDITIONS
    result['files'] = {n:dict(bytes=safe(package,n).stat().st_size, sha256=sha(safe(package,n)))
        for n in sorted(expected-{'export-manifest.json'})}
    return result


def guard(package):
    package = Path(package)
    actual = inventory(package)
    profile = read(safe(package, PROFILE))
    records = validate_profile(profile)
    if len(actual) != 97 or set(actual) != set(profile['predecessor95_RAW']) | ADDITIONS:
        raise ValueError('Exact97 physical paths required')
    for name, expected in profile['predecessor95_RAW'].items():
        if name not in OVERLAYS and actual[name] != expected:
            raise ValueError('Protected original92 physical bytes changed: ' + name)
    if actual[SCENE] != SOURCE60 or actual['animations/RUN.bin'] != NEW_RUN:
        raise ValueError('Actual new owned source/RUN differs')
    if (safe(package,'animation_sources.json').read_bytes() != encode(bindings(profile))):
        raise ValueError('Only explicit current RUN binding is allowed')
    current = read(safe(package,'export-manifest.json'))
    old = historical_manifest(current, profile)
    old_names = set(old['files']) | {'export-manifest.json'}
    if old_names != set(profile['predecessor95_RAW']):
        raise ValueError('Historical role inventory differs')
    for name, row in old['files'].items():
        if row['sha256'] != profile['predecessor95_RAW'][name]:
            raise ValueError('Historical file ledger differs')
    # This validates original historical menu evidence only, not new RUN/native.
    LEGACY.proof_guard(read(safe(package, LEGACY.PROOF_FILE)))
    if safe(package,'export-manifest.json').read_bytes() != encode(manifest(package,profile,old)):
        raise ValueError('Current complete manifest/physical ledger differs')
    return dict(profile=profile, records=records, manifest=current, historical95_manifest=old, RAW=actual)
