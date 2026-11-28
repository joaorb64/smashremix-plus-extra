"""Closed, uninstalled Mises17-clip/41-file normal-group representation.

Coordinator acceptance of the first actual source export can provide a literal
pin before reversible installation. Canonical-only full41 repeat follows install
and gates the build. Staging never uses a resource projection.
"""
import base64
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib

from scripts.mises.attack_data import ATTACKS, proposal
from scripts.mises.signature_data import SLOTS, IMPLEMENTED

BASELINE27 = 'f1ddb50bb3dcd74fadac56115921db0059589af3a7cc5cfdf175bf0482acf017'
APPROVED_ACTIVE_RECORD_SHA256 = None
CHANGED_OLD = {'mises.blend', 'main.bin', 'main.asm', 'animation_sources.json', 'export-manifest.json'}
CROUCH = ('CROUCH_START', 'CROUCH_WAIT', 'CROUCH_END')
NEW_CLIPS = (*ATTACKS, *CROUCH)
ALL_CLIPS = (*SLOTS, *NEW_CLIPS)
NEW_FILES = {*(f'animations/{s}.bin' for s in NEW_CLIPS),
             'MisesNormals.asm', 'normal_data.asm', 'normal-contract.json', 'normal-source.json'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dictionary_sha(values):
    return digest(json.dumps(values, sort_keys=True, separators=(',', ':')).encode())


def json_bytes(values):
    return (json.dumps(values, indent=2) + '\n').encode()


def need(value, message):
    if not value:
        raise ValueError(message)


def history(encoded, expected_bytes):
    data = base64.b64decode(encoded, validate=True)
    inflater = zlib.decompressobj()
    raw = inflater.decompress(data, expected_bytes + 1)
    need(len(raw) == expected_bytes and inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail,
         'Exact bounded lossless historical payload required')
    return raw


def baseline(record):
    original = record['original27_RAW']
    need(len(original) == 27 and dictionary_sha(original) == BASELINE27,
         'Exact qualified original27 baseline required')
    encoded_history = record['original_export_manifest_zlib_base64']
    raw = history(encoded_history, 14841)
    need(digest(raw) == original['export-manifest.json'], 'Exact lossless original manifest required')
    return original, raw


def bindings(old, crouch):
    need(set(old) == set(SLOTS), 'Complete original7 bindings required')
    result = dict(old)
    for slot in ATTACKS:
        result[slot] = dict(action='MISES_DTILT_CROUCH' if slot == 'DTILT' else 'MISES_' + slot + '_PLANTED', loop=False)
    for slot in CROUCH:
        result[slot] = dict(action=crouch['animation_reports'][slot]['action'], loop=slot == 'CROUCH_WAIT')
    need(set(result) == set(ALL_CLIPS) and len(result) == 17, 'Complete17 bindings required')
    return result


def move_data(reports, book):
    data, _ = proposal(reports, book)
    return data


def native_bindings():
    routes = {'Jab1': 'JAB_1', 'Jab2': 'JAB_2', 'FTiltHigh': 'FTILT_HIGH',
        'FTiltMidHigh': 'FTILT_HIGH', 'FTilt': 'FTILT', 'FTiltMidLow': 'FTILT_LOW',
        'FTiltLow': 'FTILT_LOW', 'UTilt': 'UTILT', 'DTilt': 'DTILT'}
    lines = ['// Prospective original physical book normals and owned crouch joins.',
             'include "./normal_data.asm"', 'scope MisesNormals {',
             '    OS.align(4)', '    quiet:; dw 0', '}']
    lines += [f'Character.edit_action_parameters(MISES, Action.{action}, File.MISES_ANIM_{slot}, MisesAttacksData.{slot.lower()}, 0x1)'
              for action, slot in routes.items()]
    lines += [f'Character.edit_action_parameters(MISES, Action.{action}, File.MISES_ANIM_{slot}, MisesNormals.quiet, 0x1)'
              for action, slot in zip(('Crouch', 'CrouchIdle', 'CrouchEnd'), CROUCH)]
    for table in ('jab_3', 'rapid_jab'):
        lines += [f'Character.table_patch_start({table}, Character.id.MISES, 4)',
                  f'dw Character.{table}.DISABLED', 'OS.patch_end()']
    return ('\n'.join(lines) + '\n').encode()


def main_asm(original):
    newline = b'\r\n' if b'\r\n' in original else b'\n'
    anchor = b'include "./MisesSpecial.asm"' + newline
    need(original.count(anchor) == 1 and b'MisesNormals.asm' not in original, 'Exact additive main.asm anchor required')
    return original.replace(anchor, anchor + b'include "./MisesNormals.asm"' + newline)


def main_whitelist(original, candidate, profile):
    need(len(original) == len(candidate) == 2000, 'Exact unchanged own Main shell size required')
    # Native hurtboxes: header3 words, local offset3 floats, full size3 floats.
    import sys
    module_dir = str(Path(__file__).resolve().parents[1] / 'ssb64_model')
    if module_dir not in sys.path:
        sys.path.insert(0, module_dir)
    import gamedata as GD
    attr = profile['engine']['attribute_offset']
    before, after = GD.read_hurtboxes(original, attr), GD.read_hurtboxes(candidate, attr)
    need(len(before) == len(after) == 11, 'Exact11 original anchors required')
    allowed = set()
    for i, (old, new) in enumerate(zip(before, after)):
        field = attr + GD.HURTBOX_OFF + i * GD.HURTBOX_SIZE
        allowed.update(range(field + 12, field + 36))
        need(original[field:field + 12] == candidate[field:field + 12], 'Native joint/placement/grabbable header changed')
        need(old['joint'] == new['joint'], 'Own native hurtbox anchor changed')
        need(all(math.isfinite(x) for x in (*new['offset'], *new['size'])), 'Finite own descriptor values required')
        for axis in range(3):
            need(new['size'][axis] > 0 and new['offset'][axis] - new['size'][axis] / 2 <= old['offset'][axis] - old['size'][axis] / 2 and
                 new['offset'][axis] + new['size'][axis] / 2 >= old['offset'][axis] + old['size'][axis] / 2,
                 'New own box must union the entire old local box')
    changed = {i for i, (old, new) in enumerate(zip(original, candidate)) if old != new}
    need(len(allowed) == 264 and changed <= allowed, 'Only264 declared descriptor offset/size bytes may change')
    return sorted(changed)


def source_main(original, profile, boxes):
    import sys
    module_dir = str(Path(__file__).resolve().parents[1] / 'ssb64_model')
    if module_dir not in sys.path:
        sys.path.insert(0, module_dir)
    import gamedata as GD
    need([b['order'] for b in boxes] == list(range(11)), 'Exact ordered11 owned source volumes required')
    result = bytearray(original)
    old = GD.read_hurtboxes(original, profile['engine']['attribute_offset'])
    for i, row in enumerate(boxes):
        need(row['joint'] == old[i]['joint'], 'Owned source volume anchor changed')
        field = profile['engine']['attribute_offset'] + GD.HURTBOX_OFF + i * GD.HURTBOX_SIZE
        struct.pack_into('>6f', result, field + 12, *row['offset'], *row['size'])
    main_whitelist(original, result, profile)
    return bytes(result)


def normal_contract(reports, book):
    return dict(schema='mises-prospective-own-book-normals-and-crouch-v1', installed=False,
        native_clips=17, registered_resources=19, source_Actions=25, original7_native_RAW_preserved=True,
        actual_book=book, normal_timing=reports, owned_crouch=['Crouch', 'CrouchIdle', 'CrouchEnd'],
        DTilt_start_recovery_final_match_owned_CrouchWait=True, only264_Main_descriptor_bytes_permitted=True,
        raw_unlit_renderer_limitation=True, signature_moves_preserved=list(IMPLEMENTED),
        actual_source_export_required_before_install=True, canonical_repeat_required_before_build=True,
        fresh_build_heap_allocation_and_live_gameplay_pending=True)


def stage_manifest(record, record_sha256):
    resources = {'MISES_MAIN': 'main.bin', 'MISES_CHARACTER': 'character.bin',
                 **{'MISES_ANIM_' + s: 'animations/' + s + '.bin' for s in ALL_CLIPS}}
    return dict(schema='mises-prospective-complete41-matched17-stage-v1', character='Mises', installed=False,
        source_blend_sha256=record['actual_source25_sha256'], normal_source_sha256=record_sha256,
        files40_RAW={**record['payload39_RAW'], 'normal-source.json': record_sha256},
        registered_resources19=resources, native_clips=17, source_actions=25,
        actual_source_export_required_before_install=True, canonical41_repeat_required_before_build=True)


def validate_stage(folder, expected_record_sha256):
    folder = Path(folder)
    record_data = (folder / 'normal-source.json').read_bytes()
    need(digest(record_data) == expected_record_sha256, 'Literal expected source record required')
    record = json.loads(record_data)
    need(record['schema'] == 'mises-prospective-matched17-normal-source-v1' and
         record['actual_source_export_receipt_required_before_install'] is True and
         record['canonical41_repeat_required_before_build'] is True,
         'Supported explicitly uninstalled source-study representation required')
    old, _ = baseline(record)
    names = set(old) | NEW_FILES
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    need(len(names) == 41 and actual == names, 'Complete physical41 required; no projection or unexpected files')
    payload = record['payload39_RAW']
    need(set(payload) == names - {'normal-source.json', 'export-manifest.json'} and len(payload) == 39,
         'Complete39 nonrecursive payload inventory required')
    for name, expected in payload.items():
        need(digest((folder / name).read_bytes()) == expected, 'Matched payload changed: ' + name)
    for name in set(old) - CHANGED_OLD:
        need(digest((folder / name).read_bytes()) == old[name], 'Protected original input changed: ' + name)
    profile = json.loads((folder / 'profile.json').read_text())
    original_main = history(record['original_main_zlib_base64'], 2000)
    need(digest(original_main) == old['main.bin'], 'Exact original Main history required')
    changed = main_whitelist(original_main, (folder / 'main.bin').read_bytes(), profile)
    need(changed == record['actual_changed_Main_byte_indices'], 'Own Main patch ledger changed')
    need(digest((folder / 'mises.blend').read_bytes()) == record['actual_source25_sha256'], 'Matched saved25 source changed')
    animation_sources = json.loads((folder / 'animation_sources.json').read_text())
    need(animation_sources == record['actual17_bindings'] and set(animation_sources) == set(ALL_CLIPS),
         'Complete actual17 bindings required')
    manifest = json.loads((folder / 'export-manifest.json').read_text())
    need((folder / 'export-manifest.json').read_bytes() == json_bytes(stage_manifest(record, expected_record_sha256)),
         'Exact bounded generated manifest required; no rehashed metadata/extra fields')
    need(manifest['schema'] == 'mises-prospective-complete41-matched17-stage-v1' and
         manifest['normal_source_sha256'] == expected_record_sha256 and manifest['installed'] is False and
         set(manifest['files40_RAW']) == names - {'export-manifest.json'}, 'Complete portable stage manifest required')
    for name, expected in manifest['files40_RAW'].items():
        need(digest((folder / name).read_bytes()) == expected, 'Full41 manifest payload changed: ' + name)
    resources = {'MISES_MAIN': 'main.bin', 'MISES_CHARACTER': 'character.bin',
                 **{'MISES_ANIM_' + s: 'animations/' + s + '.bin' for s in ALL_CLIPS}}
    need(manifest['registered_resources19'] == resources and len(resources) == 19, 'Complete19 resource inventory required')
    need(all(0 < (folder / name).stat().st_size < 0x3FFFC for name in resources.values()), 'Native resource cap unchanged')
    return manifest, record


def validate_active(folder, approved_record_sha256=None):
    accepted = approved_record_sha256 or APPROVED_ACTIVE_RECORD_SHA256
    need(accepted is not None,
         'Explicit coordinator pin from reviewed first export required; repeat follows reversible install and gates the build')
    return validate_stage(folder, accepted)
