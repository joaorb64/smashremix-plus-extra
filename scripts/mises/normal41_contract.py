"""Fail-closed production41 authority above the unchanged source-study layer.

Actual composition provenance is pinned now. Acceptance pins stay None until
the coordinator reviews real source/input/contact/install/canonical receipts.
No resource projection, source-study fallback or package mutation is provided.
"""
import hashlib
import json
from pathlib import Path

from scripts.mises.normal_layer import validate_stage, BASELINE27, dictionary_sha, ALL_CLIPS, SLOTS, need

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/Mises'
BASE = ROOT / 'artifacts/mises/attacks-20261128'
RECORD = '9fdc31bebc9b1301aa6705c0730fba7dadd6ce318fa3b10d3644185b6a34e6f2'
SOURCE = 'b66a0414c8709150542c445c59379f83603b9de5f83e5d72e965843e029ac251'
MODEL = '4b739c76422fe8a692bfd6d42dff1d19cabc60eba890068077c4982497d77edb'
VISUAL = '266378a83b75b3d8aad0ad57a7b014027e0e1ea07444081fe6c24e7dd8d99cdd'
INPUT_HELPER = 'bd401d1c3766175d25873becd2a9b79a1cc479bd9681400bd5fee049f3e0fa16'
PINS = dict(source_export=None, native_input_full=None, native_contact_full=None,
            first_install=None, first_canonical_repeat=None)
PREREQUISITES = BASE / 'production41-prerequisites-v1.json'
HISTORICAL_CAPTURE = ROOT / 'artifacts/mises/builds/20261126-195539-340'
HISTORICAL_ROM = 'b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97'
HISTORICAL_SYMBOLS = 'a85237e24a59a262e7b70da3c97c1b1994874361b0ad196ae3dc5e25f71599f6'
CANONICAL_INPUT_DELAY = 'a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(data):
    return hashlib.sha256(bytes(data)).hexdigest()


def encode(data):
    return (json.dumps(data, indent=2) + '\n').encode('utf-8')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def inventory(folder):
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def resources():
    return {'MISES_MAIN': 'main.bin', 'MISES_CHARACTER': 'character.bin',
        **{'MISES_ANIM_' + slot: 'animations/' + slot + '.bin' for slot in ALL_CLIPS}}


def template(folder):
    """Immutable actually composed study; this is not production approval."""
    folder = Path(folder)
    manifest, record = validate_stage(folder, RECORD)
    raw = inventory(folder)
    need(len(raw) == 41 and len(record['actual17_bindings']) == 17 and len(record['preserved24_actions']) == 24 and
         raw['mises.blend'] == SOURCE and raw['character.bin'] == MODEL and
         record['actual_evidence_sha256']['visual_review'] == VISUAL and
         manifest['registered_resources19'] == resources(), 'Actual complete41/source25/native17/File19 subject required')
    need(record['actual_book']['native_actual_faces_matched'] == 48 and
         record['actual_book']['engine_joint'] == 10 and len(record['own11_source_boxes']) == 11,
         'Actual unchanged book48/owned11 descriptor source required')
    need(dictionary_sha(record['original27_RAW']) == BASELINE27 and
         all(raw['animations/' + slot + '.bin'] == record['original27_RAW']['animations/' + slot + '.bin'] for slot in SLOTS),
         'All original7 native clips and exact full27 history required')
    return record, raw


def verify_source_receipt(path, raw):
    value = read(path)
    need(value['schema'] == 'mises-actual-source17-complete41-export-v1' and value['pass_all'] and value['source_regenerated'] and
         value['source25_sha256'] == SOURCE and value['normal_source_sha256'] == RECORD and
         (value['native_clips'], value['registered_resources'], value['actual_source_quarter_poses']) == (17, 19, 1267) and
         value['geometry_support_body_book_pass'] and value['original7_native_and_model_RAW_exact'] and
         value['only264_Main_bytes_permitted'] and value['files41_RAW'] == raw,
         'Actual source25/native17 regenerated1267 complete41 receipt required')
    need(all(v <= 2 for v in value['maximum'].values()) and value['minimum']['floor'] >= -2 and
         value['minimum']['active_book_margin'] >= 0, 'Actual unchanged source/body/book/foot/floor guards required')
    return value


def guard(folder, prerequisite_path=None):
    record, raw = template(folder)
    need(all(isinstance(value, str) and len(value) == 64 for value in PINS.values()),
         'Pin actual reviewed source export, full native input/contact, first install and canonical41 repeat before production use')
    path = Path(prerequisite_path) if prerequisite_path is not None else PREREQUISITES
    authority = read(path)
    need(authority['schema'] == 'mises-actual-reviewed-production41-prerequisites-v1' and
         set(authority['files']) == set(PINS), 'Exact five actual prerequisite records required')
    proofs, paths = {}, {}
    for name, row in authority['files'].items():
        need(set(row) == {'path', 'sha256'} and row['sha256'] == PINS[name] and sha(row['path']) == PINS[name],
             'Actual immutable production prerequisite missing/changed: ' + name)
        paths[name], proofs[name] = Path(row['path']), read(row['path'])
    exported = verify_source_receipt(paths['source_export'], raw)
    inputs = proofs['native_input_full']
    need(inputs['pass_all'] and inputs['phase'] == 'full' and inputs['helper_sha256'] == INPUT_HELPER and
         [len(inputs[k]) for k in ('input_rows', 'body_rows', 'combo_rows', 'end_rows')] == [18, 450, 6, 14] and
         inputs['actual_owned_book_faces'] == 48 and inputs['new_compiled_File_verified'] is False,
         'Actual V3 full18/450/6/14 prospective input/window/finite receipt required')
    contacts = proofs['native_contact_full']
    need(contacts['pass_all'] and contacts['phase'] == 'full' and contacts['physical_contact_scope_complete'] and
         contacts['input_proof_sha256'] == PINS['native_input_full'] and
         [len(contacts[k]) for k in ('surface_rows', 'victim_rows')] == [168, 126] and contacts['actual_book_faces'] == 48 and
         all(row['own_full11_descriptors'] and len(row['own_full11_descriptors']) == 11 for row in contacts['victim_rows']),
         'Actual complete book168/intact own11 victim126 contact proof required')
    installed = proofs['first_install']
    need(installed['schema'] == 'mises-reviewed-first-export-reversible41-install-v1' and installed['installed'] and
         installed['normal_source_sha256'] == RECORD and installed['actual_source_export_receipt_sha256'] == PINS['source_export'] and
         installed['original27_RAW'] == record['original27_RAW'] and installed['installed41_RAW'] == raw and
         inventory(installed['baseline27_backup']) == record['original27_RAW'],
         'Actual reversible41 install and complete original27 backup required')
    repeated = proofs['first_canonical_repeat']
    need(repeated['pass_all41_RAW'] and repeated['package41_RAW'] == raw and
         inventory(repeated['first']) == raw and inventory(repeated['repeat']) == raw and
         Path(repeated['current']).resolve() == PACKAGE.resolve(), 'Actual complete first/current/canonical-only41 repeat required')
    repeat_source = paths['first_canonical_repeat'].parent / 'source-export.json'
    need(sha(repeat_source) == repeated['actual_source_export_sha256'], 'Actual canonical source-repeat child receipt changed')
    verify_source_receipt(repeat_source, raw)
    return record, raw
