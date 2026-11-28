"""Compose matched41 using the actual final879 selection, excluding old DTilt.

No export or active-approval bypass is provided. All source, CUBIC,
regional-volume, native endpoint and full normal/crouch visual evidence must
exist and be explicitly pinned. Actual source export precedes reversible
installation; canonical-only repeat then gates build/qualification.
"""
import argparse
import base64
import json
from pathlib import Path
import shutil
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.source_contract import PACKAGE, sha
from scripts.mises.signature_data import SLOTS, IMPLEMENTED
from scripts.mises.attack_data import ATTACKS
from scripts.mises.normal_layer import (BASELINE27, CHANGED_OLD, CROUCH, NEW_CLIPS, ALL_CLIPS, NEW_FILES,
    digest, dictionary_sha, json_bytes, need, bindings, move_data, native_bindings, main_asm, main_whitelist, normal_contract, stage_manifest, validate_stage)

REQUIRED = {'source_author', 'normal_fit', 'dtilt_fit', 'body', 'crouch_author',
            'native_normals', 'native_dtilt', 'native_endpoints', 'timing', 'crouch_timing', 'visual_review'}


def evidence(path):
    record = json.loads(path.read_text())
    need(record['schema'] == 'mises-matched17-complete41-stage-evidence-v1' and set(record['files']) == REQUIRED,
         'Explicit complete11 source/native/visual evidence pins required')
    data, files = {}, {}
    for name, row in record['files'].items():
        need(set(row) == {'path', 'sha256'}, 'Only exact path/SHA evidence entries accepted')
        p = Path(row['path']).resolve()
        need(p.is_file() and sha(p) == row['sha256'], 'Actual prerequisite changed/missing: ' + name)
        files[name], data[name] = p, json.loads(p.read_text())
    return record, files, data


def native_gate(native, fit, fit_path, count, slots):
    need(native['pass_codec_playback'] and native['full_source_study_sha256'] == sha(fit_path) and
         len(native['rows']) == count and set(native['clips']) == set(slots), 'Actual matched native source/packet playback required')
    expected = {(slot, quarter / 4) for slot in slots for quarter in range(fit['clips'][slot]['quarter_poses'])}
    actual = [(row['slot'], row['frame']) for row in native['rows']]
    need(len(actual) == len(set(actual)) == len(expected) and set(actual) == expected,
         'Exact all-quarter native row ownership required')
    for slot in slots:
        row = native['clips'][slot]
        need(row['packet_sha256'] == fit['clips'][slot]['sha256'] and row['all_original_integer_channels_exact'] and
             row['finite_end_hold_exact'] and row['maximum_native25_TRS_error'] <= 1e-4 and
             row['maximum_actual_native_source_error'] <= 2, 'Native exact integer/finite surface guard failed')
    need(all(r['native25_TRS_error'] <= 1e-4 and r['actual_native_source723_maximum_error'] <= 2 for r in native['rows']),
         'Every native quarter requires unchanged TRS/source surface bounds')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--evidence-sha256', required=True)
    p.add_argument('--baseline-backup', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    need(sha(a.evidence) == a.evidence_sha256, 'Literal reviewed evidence inventory required')
    inventory, files, proofs = evidence(a.evidence)
    author, normals, dtilt, body, crouch = [proofs[k] for k in ('source_author', 'normal_fit', 'dtilt_fit', 'body', 'crouch_author')]
    original = author['complete_package_RAW_before']
    need(len(original) == 27 and dictionary_sha(original) == BASELINE27 and
         {q.relative_to(PACKAGE).as_posix(): sha(q) for q in PACKAGE.rglob('*') if q.is_file()} == original,
         'Exact complete qualified original27 must remain canonical before this uninstalled composition')
    source = Path(author['candidate'])
    need(author['schema'] == 'mises-appended25-owned-CrouchWait-DTilt-source-v1' and author['saved_readback_passed'] and
         author['total_editable_Actions'] == 25 and len(author['preserved_actions']) == 24 and
         sha(source) == author['candidate_sha256'] and author['maximum_active723_surface_change_source'] <= .00002 and
         author['maximum_integer_foot_error_source'] <= .00002 and author['all26_start_recovery_final_channels_match_actual_CrouchWait'],
         'Actual saved25 with protected24/723 active surfaces/own CrouchWait joins required')
    need(normals['fitting_completed'] and normals['pass_codec_geometry'] and len(normals['quarter_poses']) == 879 and
         normals['candidate_sha256'] == author['original24_source_sha256'] and
         normals['maximum']['source_packed'] <= 2 and normals['maximum']['codec'] <= 2 and
         normals['maximum']['foot_drift'] <= 2 and normals['minimum']['body_floor_delta'] >= -2 and
         normals['minimum']['active_book_sphere_margin'] >= 0 and normals['canonical27_RAW'] == original,
         'Actual planted879 geometry/support/book gate required; old volume failure is separate')
    need(body['pass_all'] and body['actual_pose_rows'] == 1267 and len(body['new_boxes']) == 11 and
         body['candidate_source_sha256'] == author['original24_source_sha256'] and
         body['full879_report_sha256'] == sha(files['normal_fit']) and body['maximum_new_source_body_gap'] <= 2 and
         body['canonical27_RAW'] == original and author['prior_body_report_sha256'] == sha(files['body']),
         'Actual same-source full1267 own11-box union required')
    need(dtilt['fitting_completed'] and dtilt['pass_codec_geometry'] and dtilt['pass_all_original_physical_guards'] and
         len(dtilt['quarter_poses']) == 145 and dtilt['candidate_sha256'] == author['candidate_sha256'] and
         dtilt['actual_body_main_sha256'] == body['candidate_main_sha256'] and dtilt['canonical27_RAW'] == original,
         'Actual matched145 DTilt geometry/support/body/book pass required')
    need(crouch['saved_readback_passed'] and crouch['candidate_sha256'] ==
         'cab5be59a18f7df678cddbb1787a1029b02a69f9e621b0ac041c79a2906302c2', 'Actual preserved own17 crouch reference required')
    final_native=proofs['native_normals']
    need(final_native['schema']=='mises-own-native-final7-matched879-quarter-codec-v1' and
         final_native['pass_codec_playback'] and final_native['normal_fit_sha256']==sha(files['normal_fit']) and
         final_native['dtilt_fit_sha256']==sha(files['dtilt_fit']) and
         final_native['candidate_source25_sha256']==author['candidate_sha256'] and
         final_native['actual_body_Main_sha256']==body['candidate_main_sha256'] and
         final_native['retained_Idle_to_Idle_DTilt_excluded'] is True and
         len(final_native['rows'])==879 and set(final_native['clips'])==set(ATTACKS),
         'Actual final879 must use six planted normals plus actual new ownCrouchWait DTilt145')
    expected_rows={(slot,q/4)for slot,spec in ATTACKS.items()for q in range(spec['duration']*4+1)}
    actual_rows=[(row['slot'],row['frame'])for row in final_native['rows']]
    need(len(actual_rows)==len(set(actual_rows))==879 and set(actual_rows)==expected_rows,
         'Exact final879 row identities required; retained old DTilt cannot be substituted')
    for slot in ATTACKS:
        clip=final_native['clips'][slot]
        expected_clip=dtilt['clips']['DTILT_CROUCH']if slot=='DTILT'else normals['clips'][slot]
        need(clip['packet_sha256']==expected_clip['sha256'] and clip['all_original_integer_channels_exact'] and
             clip['finite_end_hold_exact'] and clip['maximum_native25_TRS_error']<=1e-4 and
             clip['maximum_actual_native_source_error']<=2,'Actual final879 packet/native guard failed')
    need(all(row['native25_TRS_error']<=1e-4 and row['actual_native_source723_maximum_error']<=2
             for row in final_native['rows']),'Every actual matched native quarter requires unchanged bounds')
    native_gate(proofs['native_dtilt'], dtilt, files['dtilt_fit'], 145, ('DTILT_CROUCH',))
    endpoint = proofs['native_endpoints']
    need(endpoint['pass_all'] and endpoint['actual_DTilt145_report_sha256'] == sha(files['dtilt_fit']) and
         endpoint['actual_body1267_report_sha256'] == sha(files['body']) and
         set(endpoint['cases']) == {'CROUCH_START', 'CROUCH_WAIT', 'CROUCH_END', 'DTILT_CROUCH'} and
         endpoint['cases']['CROUCH_START']['target'] == endpoint['cases']['DTILT_CROUCH']['target'] == 'CROUCH_WAIT' and
         endpoint['cases']['CROUCH_END']['target'] == 'IDLE' and len(endpoint['transitions']) == 3,
         'Actual four-case own native crouch/DTilt endpoint constructor proof required')
    for slot, count in {'CROUCH_START': 140, 'DTILT_CROUCH': 158, 'CROUCH_END': 23, 'CROUCH_WAIT': 121}.items():
        rows = endpoint['cases'][slot]['rows']
        need([r['tick'] for r in rows] == list(range(count)) and all(r['maximum_native25_error'] <= 1e-4 for r in rows),
             'Complete actual endpoint row sequence required: ' + slot)
    timing, crouch_timing, review = [proofs[k] for k in ('timing', 'crouch_timing', 'visual_review')]
    need(timing['pass_encode'] and timing['candidate_sha256'] == author['candidate_sha256'] and
         len(timing['movies']) == 28 and timing['actual_raw_frames'] == 900 and timing['extra_terminal_hold_ms'] == 0 and
         timing['source_packed_report_pins'] == [sha(files[k]) for k in ('normal_fit', 'dtilt_fit', 'body')],
         'Complete actual28 refined-normal movies/source pins required')
    need(crouch_timing['pass_encode'] and crouch_timing['candidate_sha256'] == crouch['candidate_sha256'] and
         len(crouch_timing['movies']) == 12 and all(m['extra_terminal_hold_ms'] == 0 for m in crouch_timing['movies']),
         'Complete actual12 own crouch movies required')
    for movies, slots in ((timing['movies'], {*ATTACKS} - {'DTILT'} | {'DTILT_CROUCH'}),
                         (crouch_timing['movies'], set(CROUCH))):
        expected = {(slot, mode, view) for slot in slots for mode in ('source', 'packed') for view in ('front', 'side')}
        actual = [(m['slot'], m['mode'], m['view']) for m in movies]
        need(len(actual) == len(set(actual)) and set(actual) == expected, 'Exact complete source/packed front/side movie inventory required')
    need(review['schema'] == 'mises-root-full-normal-refinement-visual-review-v1' and
         review['candidate_sha256'] == author['candidate_sha256'] and
         review['timing_sha256'] == sha(files['timing']) and review['crouch_timing_sha256'] == sha(files['crouch_timing']) and
         review['all28_source_packed_full_movies_personally_reviewed'] is True and
         review['all12_owned_crouch_movies_personally_reviewed'] is True and
         review['accepted_for_prospective_matched_stage'] is True and review['gameplay_or_GPU_claimed'] is False,
         'Actual coordinator review of all40 movies required before prospective staging')
    movie_summary = []
    for movie in [*timing['movies'], *crouch_timing['movies']]:
        need(sha(movie['gif']) == movie['sha256'] and movie['extra_terminal_hold_ms'] == 0, 'Reviewed GIF changed')
        for raw in movie['actual_source_frames']:
            need(sha(raw['image']) == raw['sha256'], 'Reviewed raw frame changed')
        movie_summary.append({k: movie[k] for k in ('slot', 'mode', 'view', 'sha256', 'actual_duration_ms')})
    body_main = files['body'].parent / 'main.bin'
    need(sha(body_main) == body['candidate_main_sha256'], 'Actual qualified own-body Main candidate changed')
    profile = json.loads((PACKAGE / 'profile.json').read_text())
    changed = main_whitelist((PACKAGE / 'main.bin').read_bytes(), body_main.read_bytes(), profile)
    need(len(changed) == body['actual_changed_byte_count'], 'Own Main264-byte ledger changed')
    payloads = {name: (PACKAGE / name).read_bytes() for name in original}
    payloads.update({'mises.blend': source.read_bytes(), 'main.bin': body_main.read_bytes(),
        'main.asm': main_asm(payloads['main.asm']), 'MisesNormals.asm': native_bindings()})
    actual_bindings = bindings(json.loads(payloads['animation_sources.json']), crouch)
    payloads['animation_sources.json'] = json_bytes(actual_bindings)
    reports = {}
    for slot, spec in ATTACKS.items():
        study, entry, source_key = (files['dtilt_fit'].parent, dtilt['clips']['DTILT_CROUCH'], 'DTILT_CROUCH') if slot == 'DTILT' else (
            files['normal_fit'].parent, normals['clips'][slot], slot)
        path = study / 'animations' / (source_key + '.bin')
        need(sha(path) == entry['sha256'], 'Actual reviewed CUBIC packet changed: ' + slot)
        payloads['animations/' + slot + '.bin'] = path.read_bytes()
        reports[slot] = dict(duration_ticks=entry['duration'], source_fps=60, loop=False, markers=entry['markers'])
    for slot in CROUCH:
        path = files['crouch_author'].parent / 'animations' / (slot + '.bin')
        need(sha(path) == crouch['animation_reports'][slot]['sha256'], 'Owned crouch packet changed')
        payloads['animations/' + slot + '.bin'] = path.read_bytes()
    payloads['normal_data.asm'] = move_data(reports, author['actual_book'])
    payloads['normal-contract.json'] = json_bytes(normal_contract(reports, author['actual_book']))
    expected = set(original) | NEW_FILES
    need(len(expected) == 41 and set(payloads) == expected - {'normal-source.json'}, 'Complete prospective41 inventory required')
    record = dict(schema='mises-prospective-matched17-normal-source-v1', original27_RAW=original,
        original_export_manifest_zlib_base64=base64.b64encode(zlib.compress(payloads['export-manifest.json'], 9)).decode(),
        original_main_zlib_base64=base64.b64encode(zlib.compress((PACKAGE / 'main.bin').read_bytes(), 9)).decode(),
        actual_source25_sha256=author['candidate_sha256'], actual17_bindings=actual_bindings,
        preserved_assets=author['preserved_assets'], preserved24_actions=author['preserved_actions'],
        source_CUBIC_recipe='All9 native16 integer endpoint STEP/RATE/CUB_BLOCK1/END; fit true quarter TRS; no constant-channel reduction',
        actual_book=author['actual_book'],
        actual_changed_Main_byte_indices=changed,
        payload39_RAW={n: digest(b) for n, b in payloads.items() if n != 'export-manifest.json'},
        actual_evidence_sha256={n: sha(path) for n, path in files.items()}, actual_reviewed40_movies=movie_summary,
        own11_source_boxes=[dict(order=b['order'], joint=b['joint'], offset=b['new_offset'], size=b['new_size']) for b in body['new_boxes']],
        actual_source_export_receipt_required_before_install=True, canonical41_repeat_required_before_build=True,
        native_new_File_and_actual_heap_allocation_and_GPU_live_gameplay_pending=True)
    payloads['normal-source.json'] = json_bytes(record)
    manifest = stage_manifest(record, digest(payloads['normal-source.json']))
    payloads['export-manifest.json'] = json_bytes(manifest)
    backup, output = a.baseline_backup.resolve(), a.output_dir.resolve()
    need(not backup.exists() and not output.exists() and backup != output and backup not in output.parents and output not in backup.parents and
         PACKAGE.resolve() not in backup.parents and PACKAGE.resolve() not in output.parents,
         'Separate fresh original27 backup and complete41 stage directories required')
    backup.mkdir(parents=True)
    for name, expected_sha in original.items():
        path = backup / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PACKAGE / name, path)
        need(sha(path) == expected_sha, 'Original27 backup failed')
    output.mkdir(parents=True)
    for name, data in payloads.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    validate_stage(output, manifest['normal_source_sha256'])
    need({q.relative_to(PACKAGE).as_posix(): sha(q) for q in PACKAGE.rglob('*') if q.is_file()} == original,
         'Uninstalled composition changed canonical27')
    print(json.dumps(dict(complete41_stage=True, native_clips=17, resources=19, installed=False,
        stage=str(output), normal_source_sha256=manifest['normal_source_sha256'],
        actual_source_export_required_before_install=True, canonical_repeat_required_before_build=True)))


if __name__ == '__main__':
    main()
