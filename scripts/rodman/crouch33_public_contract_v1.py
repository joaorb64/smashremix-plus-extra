"""Downstream public75 contract; frozen source/native contracts stay unchanged."""
import copy
import json
import os
import stat
from pathlib import Path

from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman import crouch33_public_codec_v1 as CODEC

MANIFEST = 'source-manifest.json'
RECORD = 'crouch-source.json'
REVIEW_SCHEMA = 'rodman-source33-full1690-root-native-review-v1'
GROUP_COUNTS = dict(all20_actual_source_resources=60, retained_six_tilt_constructors=12,
    retained_tilt_body_input_endpoints=476, retained_tilt_hand_Size=144,
    retained_tilt_stock_victim_group=78, crouch_native_constructor_input_body_end_Wait=482,
    source_hand_Size_and_own11=258, all10_actual_display_and_hook=140, all10_native_physics_map=40)


def safe(path):
    path = Path(path).absolute()
    CODEC.require('..' not in path.parts, 'Noncanonical public path')
    for at in (*reversed(path.parents), path):
        st = os.lstat(at)
        CODEC.require(not stat.S_ISLNK(st.st_mode) and not getattr(st, 'st_file_attributes', 0)&0x400,
                      'Public source reparse/symlink rejected: '+str(at))
    return path


def read_envelope(package):
    path = safe(Path(package)/RECORD)
    CODEC.require(path.stat().st_size <= CODEC.MAX_ENVELOPE, 'Oversized public source record')
    raw = path.read_bytes()
    value = CODEC.validate_envelope(raw)
    base = value['source_base']
    C.validate_base(base)
    review = value['native_review']
    CODEC.require(set(review) == {'schema', 'passed', 'source_sha256', 'source_base_proof_sha256',
        'source_export_sha256', 'native_sha256', 'group_counts', 'details',
        'compiled_new23_or_heap_or_GPU_accepted'}, 'Wrong root native-review schema')
    CODEC.require(review['schema'] == REVIEW_SCHEMA and review['passed'] is True and
        review['source_sha256'] == C.SOURCE and review['source_base_proof_sha256'] == CODEC.BASE_SHA and
        review['source_export_sha256'] == CODEC.SOURCE_AUTHORITY and review['native_sha256'] == CODEC.NATIVE_SHA,
        'Actual current C33/root native subject differs')
    CODEC.require(C.encode(review['group_counts']) == C.encode(GROUP_COUNTS) and
        type(review['details']) is dict and review['compiled_new23_or_heap_or_GPU_accepted'] is False,
        'Actual full1690 domain/scope differs')
    return dict(base=base, base_raw=value['source_base_raw'], review=review,
                review_raw=value['native_review_raw'], envelope=value['envelope'], envelope_raw=raw)


def files(package, base, require_manifest=True):
    root = safe(package)
    expected = set(base['predecessor63_RAW']) | C.ADDITIONS
    CODEC.require(len(expected) == 75 and len(base['predecessor63_RAW']) == 63 and
                  not set(base['predecessor63_RAW']) & C.ADDITIONS, 'Exact old63/new12 layout required')
    actual, folded, folders = {}, set(), [root]
    while folders:
        for entry in os.scandir(folders.pop()):
            path = safe(entry.path)
            mode = os.lstat(path).st_mode
            if stat.S_ISDIR(mode):
                folders.append(path)
            else:
                CODEC.require(stat.S_ISREG(mode), 'Unsupported public filesystem object')
                name = path.relative_to(root).as_posix()
                CODEC.require(name.casefold() not in folded, 'Case-colliding public path')
                folded.add(name.casefold())
                actual[name] = path
    CODEC.require(set(actual)-{MANIFEST} == expected-{MANIFEST} and
                  (not require_manifest or MANIFEST in actual), 'Exact public75 file domain required')
    return actual


def check_payloads(actual, base):
    for name, digest in base['predecessor63_RAW'].items():
        if name not in C.OVERLAYS:
            CODEC.require(C.sha(actual[name]) == digest, 'Protected predecessor changed: '+name)
    CODEC.require(C.sha(actual['rodman.blend']) == C.SOURCE, 'Actual source33 scene required')
    generated = {'main.asm': C.main_source(base), 'animation_sources.json': C.source_bindings(base),
        'crouch_data.asm': C.validate_base(base)[1],
        'tilt_data.asm': C.T.validate_base(json.loads(base['tilt_base_RAW']))[1],
        'tilt-source.json': base['tilt_base_RAW'].encode()}
    for name, raw in generated.items():
        CODEC.require(actual[name].read_bytes() == raw, 'Actual generated source differs: '+name)
    CODEC.require(len(base['animations']) == 20, 'Active20 source clips required')
    for slot, row in base['animations'].items():
        CODEC.require(C.sha(actual['animations/'+slot+'.bin']) == row['sha256'], 'Active source clip differs: '+slot)


def manifest_value(package, base, checked, actual):
    result = copy.deepcopy(C.manifest(package, base))
    CODEC.require('public_source' not in result and 'public_files_RAW' not in result,
                  'Unexpected downstream fields in frozen manifest')
    result['public_source'] = dict(schema='rodman-crouch33-public-source-identity-v1',
        source_sha256=C.SOURCE, original_base_RAW_size=CODEC.BASE_SIZE,
        original_base_RAW_sha256=CODEC.BASE_SHA, compressed_base_sha256=CODEC.COMPRESSED_SHA,
        envelope_RAW_sha256=C.digest(checked['envelope_raw']),
        original_source_export_sha256=CODEC.SOURCE_AUTHORITY, native_sha256=CODEC.NATIVE_SHA,
        native_review_RAW_sha256=CODEC.ROOT_REVIEW_SHA)
    result['public_files_RAW'] = {n: C.sha(p) for n, p in sorted(actual.items()) if n != MANIFEST}
    CODEC.require(len(result['public_files_RAW']) == 74, 'Exactly74 non-self RAW manifest entries required')
    return result


def manifest(package, base):
    checked = read_envelope(package)
    CODEC.require(C.encode(base) == C.encode(checked['base']), 'Original source object identity differs')
    actual = files(package, base, require_manifest=False)
    check_payloads(actual, base)
    return manifest_value(package, base, checked, actual)


def guard(package):
    checked = read_envelope(package)
    base = checked['base']
    actual = files(package, base)
    check_payloads(actual, base)
    CODEC.require(actual[MANIFEST].read_bytes() == C.encode(manifest_value(package, base, checked, actual)),
                  'Actual public75 manifest differs')
    return base, {n: C.sha(p) for n, p in sorted(actual.items())}
