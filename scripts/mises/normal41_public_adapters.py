"""Guarded complete41 branches for two existing data bodies and old12 setup.

All original case IDs and legacy install/OUTPUTS controls remain. The runtime
setup receives the entire actual19 context; old7 are a named subset only.
"""
import json
from pathlib import Path
import re
import shutil
import tempfile

from scripts.mises import normal41_contract as C
from scripts.mises.normal_layer import stage_manifest, json_bytes
from scripts.mises.source_contract import display_triangles
from scripts.mises.signature_data import IMPLEMENTED


def assert_complete_source(case, package):
    package = Path(package)
    record, raw = C.guard(package)
    manifest = C.read(package / 'export-manifest.json')
    case.assertEqual(len(raw), 41)
    case.assertEqual(set(manifest['files40_RAW']), set(raw) - {'export-manifest.json'})
    case.assertEqual(manifest['registered_resources19'], C.resources())
    case.assertEqual((manifest['native_clips'], manifest['source_actions']), (17, 25))
    case.assertEqual(C.sha(package / 'mises.blend'), C.SOURCE)
    case.assertEqual(C.sha(package / 'character.bin'), C.MODEL)
    case.assertEqual(C.sha(package / 'normal-source.json'), C.RECORD)
    for name, expected in manifest['files40_RAW'].items():
        case.assertEqual(raw[name], expected)
    # Rehash these variants completely. The actual literal composition/source
    # authority must reject them even if all mutable inventories agree.
    root = C.BASE / 'production41-data-negative-controls'
    root.mkdir(parents=True, exist_ok=True)
    controls = ('source25', 'new_clip', 'old_clip', 'old_runtime', 'own_Main', 'visual_review', 'old27_history', 'bindings17')
    for label in controls:
        with case.subTest(rehashed_corruption=label), tempfile.TemporaryDirectory(prefix='matched41-', dir=root) as temp:
            target = Path(temp) / 'package'
            shutil.copytree(package, target)
            value = C.read(target / 'normal-source.json')
            if label in ('source25', 'new_clip', 'old_clip', 'old_runtime', 'own_Main'):
                name = {'source25': 'mises.blend', 'new_clip': 'animations/JAB_1.bin', 'old_clip': 'animations/IDLE.bin',
                    'old_runtime': 'MisesSpecial.asm', 'own_Main': 'main.bin'}[label]
                path = target / name
                data = bytearray(path.read_bytes())
                data[-1] ^= 1
                path.write_bytes(data)
                value['payload39_RAW'][name] = C.sha(path)
                if label == 'source25':
                    value['actual_source25_sha256'] = C.sha(path)
            elif label == 'visual_review':
                value['actual_evidence_sha256']['visual_review'] = '0' * 64
            elif label == 'old27_history':
                value['original27_RAW']['animations/IDLE.bin'] = '0' * 64
            else:
                value['actual17_bindings']['JAB_1']['action'] = 'FORGED_ACTION'
                path = target / 'animation_sources.json'
                path.write_bytes(json_bytes(value['actual17_bindings']))
                value['payload39_RAW']['animation_sources.json'] = C.sha(path)
            path = target / 'normal-source.json'
            path.write_bytes(json_bytes(value))
            (target / 'export-manifest.json').write_bytes(json_bytes(stage_manifest(value, C.sha(path))))
            with case.assertRaises(ValueError):
                C.guard(target)
    case.assertEqual(C.inventory(package), raw)


def assert_actual_original_book(case, package):
    package = Path(package)
    record, _ = C.guard(package)
    book = record['actual_book']
    profile = C.read(package / 'profile.json')
    model = (package / 'character.bin').read_bytes()
    case.assertEqual(C.digest(model), C.MODEL)
    case.assertEqual((book['source_object'], book['source_triangles'], book['native_actual_faces_matched']), ('MisesVisualBook', 48, 48))
    hand = next(row for row in profile['joints'] if row['name'] == 'hand.L')
    case.assertEqual((hand['index'], hand['engine_id']), (book['joint_index'], book['engine_joint']))
    field = profile['descriptor']['high_offset'] + hand['index'] * 44 + 4
    display = (int.from_bytes(model[field:field + 4], 'big') & 65535) * 4
    cloud = set(map(tuple, book['local_vertices']))
    actual = [tri for tri in display_triangles(model, display) if all(tuple(v[:3]) in cloud for v in tri)]
    case.assertEqual(len(actual), 48)
    case.assertEqual(C.read(package / 'signature-contract.json')['implemented'], list(IMPLEMENTED))
    # Historical model metadata stays historical; current geometry is checked
    # directly above and by the actual pinned complete-source export receipt.
    from scripts.mises.normal_layer import baseline
    _, old_bytes = baseline(record)
    old = json.loads(old_bytes)
    case.assertEqual(old['model_source_kind'], 'original portrait-referenced suited figure')
    case.assertFalse(old['photograph_mapped_to_face'])


def install_runtime_context(cls, capture):
    capture = Path(capture).resolve()
    if not (capture / 'source-inputs/normal-source.json').is_file():
        return False
    from scripts.mises.normal41_compiled import CapturedNormals
    context = CapturedNormals(capture)
    cls.full19_context = context
    cls.capture, cls.package, cls.report = capture, context.package, C.read(context.package / 'export-manifest.json')
    cls.profile, cls.contract = context.profile, C.read(context.package / 'signature-contract.json')
    cls.rom, cls.labels, cls.struct, cls.own_id = context.rom, context.labels, context.struct, context.own_id
    cls.table, cls.main, cls.attrs = context.table, context.main, context.attrs
    cls.size = context.book['actual_default_size']
    cls.data = {name: int(value, 0) for name, value in re.findall(
        r'constant\s+(\w+)\((-?(?:0x[0-9A-Fa-f]+|\d+))\)', (context.package / 'moves_data.asm').read_text())}
    # Retain ALL17 animation definitions and ALL19 resource records.
    cls.file_ids = {name: file for name, file in context.files.items() if name.startswith('MISES_ANIM_')}
    C.need(len(cls.file_ids) == 17 and len(context.resource_rows) == 19,
           'Old12 runtime setup must receive the full current19 context')
    return True


def runtime_summary(cls):
    context = getattr(cls, 'full19_context', None)
    if context is None:
        return {}
    return dict(actual_full41_source_snapshot=True, actual_resource_count=19, actual_native_clips=17,
        old7_verified_inside_actual19=True, actual_all19_resources=context.resource_rows,
        source41_RAW=context.raw, source25_sha256=C.SOURCE)
