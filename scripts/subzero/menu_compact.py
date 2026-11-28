"""Compact portable menu evidence; full frame diagnostics stay in artifacts."""
import base64
import copy
import hashlib
import json
import zlib
from scripts.subzero.menu_data import MENU

SCHEMA = 'subzero-five-original-menu-resources-compact-v2'
IDENTITY = {'candidate', 'candidate_sha256', 'saved_readback_passed',
            'all54_old_source_Actions_native_reexports_and87_RAW_exact'}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


def summary_hash(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def encode_history(raw):
    packed = zlib.compress(raw, 9)
    return dict(codec='zlib-base64-v1', raw_bytes=len(raw),
        raw_sha256=hashlib.sha256(raw).hexdigest(),
        zlib_sha256=hashlib.sha256(packed).hexdigest(),
        data=base64.b64encode(packed).decode('ascii'))


def decode_history(proof, expected_raw_sha, expected_raw_bytes, expected_zlib_sha):
    try:
        row = proof['previous88_manifest']
        if (set(row) != {'codec', 'raw_bytes', 'raw_sha256', 'zlib_sha256', 'data'} or
                row['codec'] != 'zlib-base64-v1' or row['raw_bytes'] != expected_raw_bytes or
                row['raw_sha256'] != expected_raw_sha or row['zlib_sha256'] != expected_zlib_sha):
            raise ValueError('Exact historical88 codec/size/lineage required')
        packed = base64.b64decode(row['data'], validate=True)
        if hashlib.sha256(packed).hexdigest() != expected_zlib_sha:
            raise ValueError('Exact compressed historical88 bytes required')
        decoder = zlib.decompressobj()
        raw = decoder.decompress(packed, expected_raw_bytes + 1)
        if (len(raw) != expected_raw_bytes or not decoder.eof or decoder.unused_data or
                decoder.unconsumed_tail or hashlib.sha256(raw).hexdigest() != expected_raw_sha):
            raise ValueError('Bounded complete lossless historical88 bytes required')
        raw.decode('utf-8')
        return raw
    except (KeyError, TypeError, ValueError, zlib.error) as error:
        raise ValueError('Invalid immutable compressed historical88') from error


def summarize(name, full):
    result = copy.deepcopy(full)
    if name == 'authoring':
        result['complete_saved_scene_authoring_contract_sha256'] = hashlib.sha256(
            json.dumps({k: v for k, v in full.items() if k not in IDENTITY},
                       sort_keys=True).encode()).hexdigest()
        for key in ('source_pose_guards', 'exact_source_and_packed_loop_or_terminal_joins'):
            result[key + '_count'] = len(result[key])
            result[key + '_sha256'] = summary_hash(result.pop(key))
        result.pop('candidate', None)
        result.pop('qualified_capture', None)
    elif name == 'strict_audit':
        result['all_hurtbox_rows_within_unchanged_inherited_envelope'] = all(
            row['within_unchanged_inherited_envelope'] for row in full['hurtbox_coverage'])
        result['maximum_pose_join_actual_evaluated_source_delta_native'] = max(
            row['actual_evaluated_source_delta_native'] for row in full['pose_joins'])
        result['maximum_pose_join_actual_packed_delta_native'] = max(
            row['actual_packed_delta_native'] for row in full['pose_joins'])
        for key in ('quarter_samples', 'hurtbox_coverage', 'pose_joins'):
            result[key + '_count'] = len(result[key])
            result[key + '_sha256'] = summary_hash(result.pop(key))
        result.pop('candidate', None)
    elif name == 'native_reference':
        simple = []
        for row in full['rows']:
            keys = ('slot', 'native_file', 'actual_resource_sha256', 'native_flags',
                'actual_body_order', 'actual_parser_frames', 'actual_parser_loop', 'parser_note',
                'first_native_clock_zero_update', 'actual_generic_proc_update_is_NULL',
                'no_gameplay_Idle_transition_claimed', 'alias_bridge',
                'declared_FGM_not_seen_in_bounded_trace')
            item = {key: row[key] for key in keys}
            terminal = [value for value in row['actual_screen_updates']
                        if row['slot'] == 1 and value['update'] >= 120]
            item['finite_terminal_hold_summary'] = dict(observations=len(terminal),
                all_clock_zero=all(value['native_clock'] == 0 for value in terminal),
                all_status_0x10001=all(value['status'] == 0x10001 for value in terminal),
                all_proc_update_NULL=all(value['proc_update'] == 0 for value in terminal),
                all_body_delta_from_initial48_25=all(
                    value['maximum_body_delta_from_initial'] == 48.25 for value in terminal))
            item['full_row_sha256'] = summary_hash(row)
            simple.append(item)
        result['rows'] = simple
        for key in ('current_input_hashes_before', 'current_input_hashes_after'):
            result[key + '_sha256'] = summary_hash(result.pop(key))
    elif name in ('source_timing', 'packed_timing'):
        movies = []
        for row in full['records']:
            drop = {'frames', 'actual_decoded_durations_ms', 'actual_decoded_starts_ms',
                    'raw_pages', 'actual_decoded_pages', 'loop_duplicate_endpoint_proof_image', 'gif'}
            item = {key: value for key, value in row.items() if key not in drop}
            item['actual_decoded_duration_total_ms'] = sum(row['actual_decoded_durations_ms'])
            item['actual_decoded_durations_count'] = len(row['actual_decoded_durations_ms'])
            item['actual_frame_schedule_sha256'] = summary_hash(row['frames'])
            item['actual_decoded_durations_sha256'] = summary_hash(row['actual_decoded_durations_ms'])
            item['actual_raw_review_pages'] = len(row['raw_pages'])
            item['actual_decoded_review_pages'] = len(row['actual_decoded_pages'])
            covered = [[index for page in pages for index in range(
                page['first_observation'], page['first_observation'] + page['observations'])]
                for pages in (row['raw_pages'], row['actual_decoded_pages'])]
            item['actual_RAW_and_decoded_board_coverage_complete'] = (
                covered[0] == list(range(len(row['frames']))) and
                covered[1] == list(range(row['actual_encoded_frames'])))
            spec = MENU[row['slot']]
            ticks = (list(range(spec['duration'])) * row['cycles'] if spec['loop']
                     else list(range(spec['duration'] + 1)))
            durations = [(round((i + 1) * 100 / 60) - round(i * 100 / 60)) * 10
                         for i in range(len(ticks))]
            item['actual_resource_tick_observation_and_duration_schedule_exact'] = (
                [value['resource_tick'] for value in row['frames']] == ticks and
                [value['game_observation'] for value in row['frames']] == list(range(len(ticks))) and
                [value['duration_ms'] for value in row['frames']] == durations)
            item['full_movie_record_sha256'] = summary_hash(row)
            movies.append(item)
        result['records'] = movies
    elif name == 'owned_menu_native':
        simple = []
        for row in full['rows']:
            clocks = row['clocks']
            ticks = sorted({clock['resource_tick'] for clock in clocks})
            simple.append(dict(slot=row['slot'], source_slot=row['source_slot'],
                complete=row['complete'], full_resource_clock_bank=row['full_resource_clock_bank'],
                alias_bridge=row['alias_bridge'], new_flags=row['new_flags'],
                actual_original_native_row=row['actual_original_native_row'],
                clock_observations=len(clocks),
                all_body_and_clock_assertions_passed=all(
                    clock['body_and_clock_assertions_passed'] for clock in clocks),
                source_tick_distinct_count=len(ticks), source_tick_min=min(ticks),
                source_tick_max=max(ticks), source_tick_set_sha256=summary_hash(ticks),
                full_native_row_sha256=summary_hash(row)))
        result['rows'] = simple
        for key in ('original_reference', 'current_inputs_before', 'current_inputs_after'):
            result[key + '_sha256'] = summary_hash(result.pop(key))
    return result


def summarize_preview(mode, full):
    result = {key: value for key, value in full.items() if key != 'records'}
    result['RAW_record_count'] = len(full['records'])
    result['RAW_records_sha256'] = summary_hash(full['records'])
    expected = {(slot, tick) for slot, spec in MENU.items()
                for tick in range(spec['duration'] + 1)}
    result['exact_all676_slot_tick_coverage'] = (
        len(full['records']) == len(expected) == 676 and
        {(row['slot'], row['source_frame']) for row in full['records']} == expected)
    if mode == 'source':
        result['maximum_evaluated_prefix_once_error_native'] = max(
            row['actual_evaluated_prefix_once_error_native'] for row in full['records'])
    return result


def compact_full(proof, provenance):
    records, previews = {}, {}
    for name, record in proof['records'].items():
        full = json.loads(record['text'])
        summary = summarize(name, full)
        records[name] = dict(full_evidence_sha256=record['sha256'],
            full_evidence_bytes=len(record['text'].encode('utf-8')),
            summary_sha256=summary_hash(summary), summary=summary)
    for mode, record in proof['preview_manifests'].items():
        summary = summarize_preview(mode, json.loads(record['text']))
        previews[mode] = dict(full_evidence_sha256=record['sha256'],
            full_evidence_bytes=len(record['text'].encode('utf-8')),
            summary_sha256=summary_hash(summary), summary=summary)
    return dict(schema=SCHEMA,
        previous88_manifest=encode_history(proof['previous88_manifest_text'].encode('utf-8')),
        previous88_binding_reference=copy.deepcopy(proof['previous88_binding_reference']),
        records=records, preview_manifests=previews, provenance=provenance)
