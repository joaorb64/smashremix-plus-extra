"""Guarded42 bodies for two existing public data-case IDs, not new test IDs.

Legacy35 methods/OUTPUTS/install controls and all14 original native methods
remain unchanged. Coordinator wires these two calls only after the actual
source repeat and matching package transition. Until then they refuse35.
"""
import copy
import json
from pathlib import Path
import shutil
import tempfile
from PIL import Image
from scripts.cu_chulainn import hurley_contract as C

ROOT=Path(__file__).resolve().parents[2]


def refresh_untrusted_manifest(package):
    # Deliberately do not call the trusted manifest generator: a corruption
    # control must be able to rehash its forged inputs before the guard runs.
    path=package/'export-manifest.json';manifest=C.read(path);manifest['files']={n:dict(bytes=(package/n).stat().st_size,sha256=h)for n,h in C.inventory(package).items()if n!='export-manifest.json'};path.write_bytes(C.encode(manifest))


def assert_complete_matched_source(case,package):
    package=Path(package);proof,raw=C.guard(package);manifest=C.read(package/'export-manifest.json');source=C.read(package/'source-manifest.json');author,export=C.source_records(proof)
    case.assertEqual(len(raw),42);case.assertEqual(manifest['canonical_physical_inputs'],42);case.assertEqual(set(manifest['files']),set(raw)-{'export-manifest.json'})
    case.assertEqual(C.sha(package/'cu_chulainn.blend'),C.SOURCE);case.assertEqual(source['source_Actions'],{**author['old23_actions'],**author['new4_actions']});case.assertEqual(len(source['source_Actions']),27);case.assertEqual(len(source['animations']),16)
    case.assertEqual(C.digest(C.encode(proof['predecessor35_RAW'])),C.BASE35)
    for name,entry in export['files'].items():case.assertEqual(raw[name],entry['sha256']);case.assertEqual((package/name).stat().st_size,entry['bytes'])
    for name,entry in manifest['files'].items():case.assertEqual(raw[name],entry['sha256']);case.assertEqual((package/name).stat().st_size,entry['bytes'])
    # These are all rehashed mutations, not merely stale-manifest examples.
    controls=('source','new_clip','runtime','old_clip','old_visual_review','forged_new_review','forged_author','forged_old_history');temp=ROOT/'artifacts/cu_chulainn/data-negative-controls';temp.mkdir(parents=True,exist_ok=True)
    for label in controls:
        with case.subTest(rehashed_corruption=label),tempfile.TemporaryDirectory(prefix='matched42-',dir=temp)as folder:
            target=Path(folder)/'package';shutil.copytree(package,target)
            if label in('source','new_clip','runtime','old_clip'):
                name={'source':'cu_chulainn.blend','new_clip':'animations/HURLEY_HIGH.bin','runtime':'CuHurley.asm','old_clip':'animations/IDLE.bin'}[label];path=target/name;data=bytearray(path.read_bytes());data[-1]^=1;path.write_bytes(data)
            elif label=='old_visual_review':
                path=target/'visual-review.json';data=C.read(path);data['source_blend_sha256']='0'*64;path.write_bytes(C.encode(data))
            else:
                path=target/'hurley-source.json';data=C.read(path)
                if label=='forged_new_review':field='accepted_full_review_RAW';value=json.loads(data[field]);value['source_sha256']='0'*64;data[field]=C.encode(value).decode('utf-8')
                elif label=='forged_author':field='authoring_RAW';value=json.loads(data[field]);value['new4_actions'][next(iter(value['new4_actions']))]='0'*64;data[field]=C.encode(value).decode('utf-8')
                else:data['predecessor35_RAW']['animations/IDLE.bin']='0'*64
                path.write_bytes(C.encode(data))
            refresh_untrusted_manifest(target)
            with case.assertRaises(ValueError):C.guard(target,require_first_proof=label not in('forged_new_review','forged_author','forged_old_history'))
    case.assertEqual(C.inventory(package),raw)


def assert_reviewed_visual_identity(case,package):
    package=Path(package);proof,_=C.guard(package);old=json.loads(proof['predecessor_export_manifest_RAW']);review=C.read(package/'visual-review.json');new=json.loads(proof['accepted_full_review_RAW'])
    # The protected visual-review remains a historical source23/model record.
    case.assertEqual(review['source_blend_sha256'],old['blend_sha256']);case.assertEqual(review['model_sha256'],old['model_sha256']);case.assertTrue(review['source_front_side_and_poses_reviewed']);case.assertTrue(review['actual_native_depth_buffer_reviewed'])
    for name,entry in review['identity'].items():
        case.assertEqual(C.sha(package/name),entry['sha256'])
        with Image.open(package/name)as image:case.assertEqual(list(image.size),entry['dimensions'])
    case.assertEqual(new['source_sha256'],C.SOURCE);case.assertEqual(new['strict_audit_sha256'],C.AUDIT);case.assertTrue(new['accepted_to_prepare_native_integration']);case.assertTrue(new['all16_full_RAW_and_actual_decoded_boards_personally_viewed']);case.assertTrue(new['all28_front_source_contacts_personally_viewed']);case.assertEqual((new['source_RAW_frames'],new['packed_RAW_frames']),(134,134))
    case.assertFalse(new['compiled_prop_reflector_or_native_contact_verified']);case.assertFalse(new['live_gameplay_verified'])
