"""Pending public104 metadata bridge over the frozen private104 source contract.

The native helper closure never imports this module. Actual quarter and compact
root-review pins remain unset until both fresh native gates and root review pass.
Canonical repeat consumes only owned source/profile/review bytes; native logs
are external first-stage authorities, not fallback inputs to routine export.
"""
import copy
import json
import math
from pathlib import Path

from scripts.subzero import ground_compact_private_contract_v1 as Q
C = Q.C
ROOT = Path(__file__).resolve().parents[2]
SCHEMA = 'subzero-ground-compact-public104-source65-incremental-v1'
MARKER = 'own_ground_compact_incremental'
PUBLIC_BUILD_SCHEMA = 'subzero-ground-compact-public104-compiled-capture-v1'
METADATA = {'animation_sources.json', 'export-manifest.json'}
PRIVATE_CONTRACT_SHA = '72d214efdd7560e9ea3f4ee89031705bb797fb3d55f815aa60c9e24354e3d8d3'
PRIVATE_MANIFEST_SHA = 'ee87c954b69fc12cb07e368469d32bd78ad40f7ac2c684f20a2189cc72529f7f'
BUILD_SHA = '0f7eb1fcd0f52e7b9bb0a90b07e6190369c7f9964e02a5314b6dfdee8ba9c7b4'
ROM_SHA = '5247caf2193e6b2b3ca507e27c850db7aa4ce6458d71ea0545ee184f3ff97c49'
SYMBOLS_SHA = '192879225ecc63ecbc2cd90aee1d9af07dcc333124b74161733f354d88f998ac'
READER_SHA = '100eaee65e37b83ea9227bc33d4fa7e4b64be6535ee55ff402aa7cc1b104da11'
INTEGER_SHA = '4aefbee22388359efb5375bec773e519489639e132406d2d327ef110063c6d5a'
QUARTER_SHA = '660fbb9b18153096677a8f69f8273037d4fc3c72b8280b9e9e076e67baf803c3'
ROOT_REVIEW_SHA = 'd46c15c6a9489a281c386090ce71fce4697098d31d8900e12af79829320e5c40'
NATIVE_HELPERS = {
    'scripts/subzero/compiled_ground_compact_private_v1.py': 'b7f8548093abb5815625c864c61203525b18e16d150254a115fea068ef6cf2db',
    'scripts/subzero/ground_compact_native_demo_v2.py': '3ea125d435cb67447ebc28c64321e0abe10b14c04e6605e13ce665438d4763cf',
    'scripts/subzero/probe_ground_compact_demo_consumer_v4.py': '48bfc5a39bd11faa520807a9cab847ab8a9a7b9eb1eb9652c4ecf9561fb91da1',
}
FILES = {'DASH': 5462, 'RUN': 5502, 'RUN_BRAKE': 5503}  # Actual private5247 readback, not future ID assumptions.
SLOTS = ('DASH', 'RUN', 'RUN_BRAKE')
FALSE_SCOPE = 'registered_player_motion_events_after_SetStatus_physics_map_scheduler_full_scene8Mi_four_players_RSP_GPU_public_manual_accepted'
fresh_output = Q.P.fresh_output


def _sha(value):
    return type(value) is str and len(value) == 64 and all(ch in '0123456789abcdef' for ch in value)


def complete_pins():
    if not all(_sha(value) for value in (INTEGER_SHA, QUARTER_SHA, ROOT_REVIEW_SHA)):
        raise ValueError('Actual complete V4 integer/quarter and root incremental review remain pending')
    if C.sha(Path(Q.__file__)) != PRIVATE_CONTRACT_SHA:
        raise ValueError('Frozen private104 source contract changed')
    if any(C.sha(ROOT/name) != digest for name, digest in NATIVE_HELPERS.items()):
        raise ValueError('Frozen actual native helper closure changed')


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def domain(mode):
    step = 1. if mode == 'integer' else .25
    return [(f, slot, index, index*step) for f in (-1, 1) for slot in SLOTS
            for index in range(round((40 if slot == 'RUN' else Q.MOTIONS[slot]['duration']+8)/step)+1)]


def validate_native(report, mode):
    """Validate the actual known receipt schema, without executing any helper."""
    if mode not in ('integer', 'quarter') or type(report) is not dict:
        raise ValueError('Exact native mode/report required')
    if (report['schema'] != 'subzero-private104-real-Demo-ground3-consumer-v4'
            or report['mode'] != mode or report['passed'] is not True
            or report['rom_sha256'] != ROM_SHA or report['symbols_sha256'] != SYMBOLS_SHA
            or report['build_sha256'] != BUILD_SHA or report['source104_manifest_sha256'] != PRIVATE_MANIFEST_SHA
            or report['fighter_id'] != 77 or report['actual_File_count'] != 5520
            or report['finally_all_readsets_unchanged'] is not True or report[FALSE_SCOPE] is not False
            or report['native_Demo_constructor_and_destroy_executed'] is not True
            or report['actual_native_animation_heap_and_GC_AObj_allocation_executed'] is not True
            or report['no_host_FP_status_timer_pose_or_native_heap_pointer_writes'] is not True):
        raise ValueError('Exact actual5247/private104 real-Demo native pass required')
    rows, resources, contexts = report['rows'], report['resources'], report['contexts']
    identities = [(r['facing'], r['slot'], r['sample_index'], r['logical_tick']) for r in rows]
    if identities != domain(mode) or report['row_count'] != len(identities):
        raise ValueError('Fresh complete236/926 domain missing/duplicated/stale')
    for row in rows:
        tick, slot = row['logical_tick'], row['slot']
        duration = Q.MOTIONS[slot]['duration']
        expected_clock = tick % 20 if slot == 'RUN' else tick if tick < duration else 0.
        if (not _number(row['actual25_TRS_error']) or row['actual25_TRS_error'] > 1e-4
                or not _number(row['native_GObj_clock']) or abs(row['native_GObj_clock']-expected_clock) > 1e-5
                or row['actual_body_AObjs'] != 225 or row['native_global_AObj_active'] != 225
                or type(row['actual_Task_cursor']) is not int or not 0x802459D0 <= row['actual_Task_cursor'] <= 0x803903E0):
            raise ValueError('Actual body/clock/real-pool/heap witness exceeds its unchanged bound')
        if slot != 'RUN' and row['native_body_all_NULL_wait'] is not (tick >= duration):
            raise ValueError('Finite native END/8suffix NULL-wait witness differs')
    if report['max_actual25_TRS_error'] != max(r['actual25_TRS_error'] for r in rows):
        raise ValueError('Native maximum does not summarize actual rows')
    if [(r['facing'], r['slot']) for r in resources] != [(f,s) for f in (-1,1) for s in SLOTS]:
        raise ValueError('Exact six fresh native role/facing resource contexts required')
    step = 1. if mode == 'integer' else .25
    for row in resources:
        slot = row['slot']; expected_count = round((40 if slot == 'RUN' else Q.MOTIONS[slot]['duration']+8)/step)+1
        if (row['File'] != FILES[slot] or row['source_programs'] != 26 or row['executed_body_DObjs'] != 25
                or row['compatibility_program26_executed'] is not False
                or row['entire_relocated_packet_exact'] is not True
                or row['relocated_payload_bytes'] != Q.MOTIONS[slot]['bytes']
                or row['internal_relocation_sites'] != list(range(0,104,4))
                or row['actual_native_pointer_array_indices_read'] != list(range(25))
                or row['native_entry_counts']['File_force'] != 1
                or row['native_entry_counts']['animation_player'] != expected_count
                or row['real_AObj_unique_allocations'] != 225
                or row['native_RUN_two_complete_wraps_observed'] is not (slot == 'RUN')
                or row['native_BRAKE_STEP20_and_canonical_tail_observed'] is not (slot == 'RUN_BRAKE')):
            raise ValueError('Native load/traversal/continuous/EOF/STEP resource identity differs')
        tracks = row['final_actual_track_lists']
        if len(tracks) != 25 or [r['source_joint'] for r in tracks] != list(range(25)):
            raise ValueError('Actual25 linked DObj identities incomplete')
        if any(sorted(a['track'] for a in r['AObjs']) != [1,2,3,5,6,7,8,9,10] for r in tracks):
            raise ValueError('Native AObj explicit track domain differs')
    if [c['facing'] for c in contexts] != [-1,1]:
        raise ValueError('Actual two fresh Demo constructors missing')
    for row in contexts:
        count = row['actual_derived_roster_count']; size = row['real_animation_heap_bytes']
        if (type(count) is not int or not 0 < count < 256 or len(row['all_actual_roster_sizing_rows']) != count
                or len(row['actual_sizing_table_field_write_counts']) != count*3
                or not all(type(pair[1]) is int and pair[1] > 0 for pair in row['actual_sizing_table_field_write_counts'])
                or type(size) is not int or size <= 0 or size != max(row['own_native_sizing_row'][1:])
                or row['observed_native_FTData74_after_init'] != size
                or row['actual_FP9D0_after_constructor'] != row['real_animation_heap']
                or row['native_AObj_active_before_destroy'] != 225 or row['native_AObj_active_after_destroy'] != 0
                or row['native_FP_pool_roundtrip_exact'] is not True or row['entire_relocated_Main_model_unchanged'] is not True):
            raise ValueError('Actual native sizing/heap/pool/destructor evidence differs')
    helpers = report['input_helper_RAW']
    for name, digest in NATIVE_HELPERS.items():
        if helpers.get(str((ROOT/name).resolve())) != digest:
            raise ValueError('Native receipt did not consume its exact qualified helper')
    return report


def native_observations(integer, quarter):
    validate_native(integer, 'integer'); validate_native(quarter, 'quarter')
    if (quarter['integer_receipt_sha256'] != INTEGER_SHA
            or integer['input_helper_RAW'] != quarter['input_helper_RAW']):
        raise ValueError('Quarter did not follow the same exact fresh integer closure')
    contexts = integer['contexts']+quarter['contexts']
    heaps = {r['real_animation_heap_bytes'] for r in contexts}
    rosters = {r['actual_derived_roster_count'] for r in contexts}
    if len(heaps) != 1 or len(rosters) != 1:
        raise ValueError('Fresh native context allocation subjects differ')
    return dict(actual_animation_heap_bytes=heaps.pop(), actual_derived_roster_count=rosters.pop(),
        actual_body_AObjs=225, actual_AObj_struct_bytes=36,
        max_integer_TRS_error=integer['max_actual25_TRS_error'], max_quarter_TRS_error=quarter['max_actual25_TRS_error'])


def expected_review(observations):
    return dict(schema='subzero-ground-compact65-incremental-public-review-v1', passed=True,
        accepted_for_incremental_ground_public_staging=True, private_contract_sha256=PRIVATE_CONTRACT_SHA,
        predecessor_public102_manifest_sha256=Q.PREDECESSOR, source65_sha256=Q.SOURCE,
        source_authoring_sha256=Q.AUTHOR, saved_geometry_sha256=Q.SAVED_GEOMETRY, physical_seams_sha256=Q.SEAMS,
        complete_transition_visual_root_review_sha256=Q.FULL_VISUAL_REVIEW_SHA,
        private_build_sha256=BUILD_SHA, private104_manifest_sha256=PRIVATE_MANIFEST_SHA,
        ROM_sha256=ROM_SHA, symbols_sha256=SYMBOLS_SHA, compiled_reader_sha256=READER_SHA,
        native_integer_sha256=INTEGER_SHA, native_quarter_sha256=QUARTER_SHA,
        source_actions=65, active_clips=61, registered_resources=64, ordinary_body_DObjs=25, source_programs=26,
        integer_rows=236, quarter_rows=926, native_observations=observations,
        native_scope='Real Demo/GC/File/animationheap/AObj reuse and continuous ordinary16 animation-transform only',
        complete_acting_polish_accepted=False,
        full_Man_physics_input_motion_events_after_SetStatus_scheduler_scene8Mi_four_players_RSP_GPU_manual_accepted=False,
        fresh_public_ROM_symbols_parity_required_before_adoption=True)


def validate_review(raw):
    complete_pins()
    if type(raw) is not bytes or C.digest(raw) != ROOT_REVIEW_SHA:
        raise ValueError('Exact actual compact coordinator review RAW required')
    actual = json.loads(raw); obs = actual['native_observations']
    if (type(obs) is not dict or set(obs) != {'actual_animation_heap_bytes','actual_derived_roster_count','actual_body_AObjs',
            'actual_AObj_struct_bytes','max_integer_TRS_error','max_quarter_TRS_error'}
            or type(obs['actual_animation_heap_bytes']) is not int or obs['actual_animation_heap_bytes'] <= 0
            or type(obs['actual_derived_roster_count']) is not int or not 0 < obs['actual_derived_roster_count'] < 256
            or type(obs['actual_body_AObjs']) is not int or obs['actual_body_AObjs'] != 225
            or type(obs['actual_AObj_struct_bytes']) is not int or obs['actual_AObj_struct_bytes'] != 36
            or any(not _number(obs[k]) or not 0 <= obs[k] <= 1e-4 for k in ('max_integer_TRS_error','max_quarter_TRS_error'))
            or not Q.equal(actual, expected_review(obs))):
        raise ValueError('Root review subject/type/actual allocation/subsystem scope differs')
    return actual


def require_native_files(integer_path, quarter_path):
    complete_pins()
    if C.sha(integer_path) != INTEGER_SHA or C.sha(quarter_path) != QUARTER_SHA:
        raise ValueError('Actual full V4 integer/quarter authorities required')
    integer, quarter = C.read(integer_path), C.read(quarter_path)
    observations = native_observations(integer, quarter)
    if any(C.sha(Path(name)) != digest for report in (integer,quarter) for name,digest in report['input_helper_RAW'].items()):
        raise ValueError('Actual native consumed code read set changed')
    if any(C.sha(ROOT/name) != digest for report in (integer,quarter) for name,digest in report['primary_native_ABI_RAW'].items()):
        raise ValueError('Actual native primary ABI authority changed before first staging')
    return observations


def bindings(profile):
    result = Q.bindings(profile)
    result['_status'] = ('Incremental source65 compact RUN arms and matched DASH/BRAKE. Source/visual, real Demo '
        'animationheap/AObj reuse and continuous native16 integer/quarter playback passed. Man input/physics, '
        'later motion events, full scene8Mi/four-player capacity, RSP/GPU and manual gameplay remain open.')
    result[MARKER] = dict(profile=Q.PROFILE, scene=Q.SCENE, source65_sha256=Q.SOURCE,
        root_review_sha256=ROOT_REVIEW_SHA, private_compilation_pending_fields_are_historical=True,
        complete_acting_polish_RSP_GPU_or_manual_accepted=False)
    return result


def private_manifest_projection(package, profile):
    """Read-only equivalent of frozen Q.manifest, with explicit public normalization."""
    Q.validate_profile(profile)
    current = copy.deepcopy(C.read(C.safe(package, 'export-manifest.json')))
    current.pop(MARKER, None)
    old = Q.historical_manifest(current, profile)
    result = copy.deepcopy(old); result['schema'] = Q.SCHEMA
    for slot,row in Q.MOTIONS.items():
        result['animations'][slot] = dict(action=row['action'], report=Q.report_for(slot), markers=old['animations'][slot]['markers'])
    result[Q.MARKER] = dict(profile=Q.PROFILE, profile_sha256=C.sha(C.safe(package,Q.PROFILE)), source65_sha256=Q.SOURCE,
        predecessor_public102_manifest_sha256=Q.PREDECESSOR, source_authoring_sha256=Q.AUTHOR,
        full_visual_review_sha256=Q.FULL_VISUAL_REVIEW_SHA, native_allocation_compiled_GPU_public_manual_accepted=False)
    names = (set(profile['predecessor102_RAW'])|Q.ADDITIONS)-{'export-manifest.json'}
    result['files'] = {name:dict(bytes=C.safe(package,name).stat().st_size, sha256=C.sha(C.safe(package,name))) for name in sorted(names)}
    raw = C.encode(Q.bindings(profile))
    result['files']['animation_sources.json'] = dict(bytes=len(raw),sha256=C.digest(raw))
    if C.digest(C.encode(result)) != PRIVATE_MANIFEST_SHA:
        raise ValueError('Whole virtual private104 manifest differs from the actual compiled subject')
    return result


def private_RAW_projection(package, profile):
    raw = C.inventory(package)
    raw['animation_sources.json'] = C.digest(C.encode(Q.bindings(profile)))
    raw['export-manifest.json'] = C.digest(C.encode(private_manifest_projection(package,profile)))
    return raw


def manifest(package, profile, review_raw):
    validate_review(review_raw)
    result = private_manifest_projection(package,profile)
    result['schema'] = SCHEMA
    result[MARKER] = dict(root_review_RAW=review_raw.decode('utf-8'), root_review_sha256=ROOT_REVIEW_SHA,
        private104_manifest_sha256=PRIVATE_MANIFEST_SHA, private_build_sha256=BUILD_SHA,
        private_ROM_sha256=ROM_SHA, private_symbols_sha256=SYMBOLS_SHA,
        actual_native_integer_sha256=INTEGER_SHA, actual_native_quarter_sha256=QUARTER_SHA,
        old_private_pending_scope_fields_are_historical_compilation_inputs=True,
        fresh_public_ROM_symbols_parity_required_before_adoption=True,
        full_Man_scene8Mi_four_players_RSP_GPU_or_manual_accepted=False)
    raw = C.encode(bindings(profile))
    result['files']['animation_sources.json'] = dict(bytes=len(raw),sha256=C.digest(raw))
    return result


def guard(package):
    complete_pins(); package=Path(package)
    profile=C.read(C.safe(package,Q.PROFILE)); Q.validate_profile(profile)
    raw=C.inventory(package); old=profile['predecessor102_RAW']
    if set(raw) != set(old)|Q.ADDITIONS or len(raw) != 104:
        raise ValueError('Exact104 current public paths required; no private/legacy fallback')
    if any(raw[name] != digest for name,digest in old.items() if name not in Q.OVERLAYS):
        raise ValueError('One of the97 protected predecessor paths changed')
    if raw[Q.SCENE] != Q.SOURCE or any(raw['animations/'+slot+'.bin'] != row['sha256'] for slot,row in Q.MOTIONS.items()):
        raise ValueError('Current saved source65 or one of its three typed payloads changed')
    if C.safe(package,'animation_sources.json').read_bytes() != C.encode(bindings(profile)):
        raise ValueError('Exact current public ownership/bindings/status required')
    current=C.read(C.safe(package,'export-manifest.json'))
    if type(current) is not dict or type(current.get(MARKER)) is not dict or type(current[MARKER].get('root_review_RAW')) is not str:
        raise ValueError('Current owned public104 marker/review required')
    review_raw=current[MARKER]['root_review_RAW'].encode('utf-8'); review=validate_review(review_raw)
    private_manifest=private_manifest_projection(package,profile)
    if C.safe(package,'export-manifest.json').read_bytes() != C.encode(manifest(package,profile,review_raw)):
        raise ValueError('Exact complete104 public metadata/103 nonself ledger required')
    return dict(profile=profile,RAW=raw,manifest=current,review=review,review_RAW=review_raw,
        private_manifest=private_manifest,private_RAW=private_RAW_projection(package,profile))


def project_private104(package, output, view):
    package,output=Path(package),Path(output)
    if output.exists(): raise FileExistsError('Preserve every private projection')
    output.mkdir(parents=True)
    replacements={'animation_sources.json':C.encode(Q.bindings(view['profile'])),
                  'export-manifest.json':C.encode(view['private_manifest'])}
    for name,digest in view['private_RAW'].items():
        data=replacements[name] if name in replacements else C.safe(package,name).read_bytes()
        if C.digest(data) != digest: raise ValueError('Owned exact private104 projection differs')
        target=output/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream: stream.write(data)
    projected=Q.guard(output)
    if projected['RAW'] != view['private_RAW']: raise ValueError('Full frozen Q.guard/private104 projection failed')
    return projected


def require_public_compile(capture, package):
    capture=Path(capture).resolve(); view=guard(package)
    build=C.read(C.safe(capture,'build.json'))
    if (build['schema'] != PUBLIC_BUILD_SCHEMA or build['passed'] is not True
            or build['source_inputs_sha256'] != view['RAW']
            or build['source_manifest_sha256'] != view['RAW']['export-manifest.json']
            or build['rom_sha256'] != ROM_SHA or build['symbols_sha256'] != SYMBOLS_SHA
            or build['exact_private_ROM_symbols_parity'] is not True
            or build['final_protection']['passed'] is not True or guard(capture/'inputs')['RAW'] != view['RAW']):
        raise ValueError('Actual complete public104 capture and whole private ROM/symbol parity required')
    for key,digest in (('captured_rom',ROM_SHA),('captured_symbols',SYMBOLS_SHA)):
        path=Path(build[key]);path=path.resolve() if path.is_absolute() else (capture/path).resolve()
        if not path.is_relative_to(capture) or C.sha(C.safe(capture,path.relative_to(capture).as_posix())) != digest:
            raise ValueError('Actual immutable public parity artifact differs')
    return dict(build_sha256=C.sha(capture/'build.json'),ROM_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
        exact_private_native_evidence_bridge=True,full_scene8Mi_RSP_GPU_manual_accepted=False)
