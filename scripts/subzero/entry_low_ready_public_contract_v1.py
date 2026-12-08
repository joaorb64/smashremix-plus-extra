"""Named metadata-only incremental entry successor; frozen private102 is history.

The compact coordinator review is pinned outside the native/private closure.
Fresh public ROM+symbol parity remains an external mandatory adoption gate.
"""
import copy
import json
from pathlib import Path
from scripts.subzero import entry_low_ready_private_contract_v1 as Q
C=Q.C
ROOT=Path(__file__).resolve().parents[2]

SCHEMA='subzero-entry-low-ready-public102-source62-incremental-v1'
MARKER='own_entry_low_ready_incremental'
PRIVATE_CONTRACT_SHA='23226c5e3758c8bcd6835203390de991c1593361245d9f2c42cfc58177811e87'
PRIVATE_MANIFEST_SHA='028bc701034339625796eb1842e9d7c1d83a7c24d40871ec2683eb8d38e0c96b'
BUILD_SHA='1c7736238a085aa815fcd2c6fc8b7c02be01798603fceb7d42eed0b2b4b3f7d1'
ROM_SHA='6c8ecffe6a8ae8b10f6c740ac01e7334bd83e45a36eb97f382f859f19fbd504a'
SYMBOLS_SHA='192879225ecc63ecbc2cd90aee1d9af07dcc333124b74161733f354d88f998ac'
READER_SHA='de4b47e07e1c3f134769336e8562523fa785f962c2434d132ac8c57c1964741a'
ALLOCATION_SHA='e57b20ef3846f71d56564fc66c244584d346e817b0741565b9f8083f24624e34'
CHAIN_SHA='ba7b34b34b6ff496b79472737c261103296d4606ceaac93af68218205d1c0e45'
ROOT_REVIEW_SHA='3c9dfc0b311c497f8d5e79e4c64b05383990ddd94bb1f4e1effd38302869f40b'
METADATA={'animation_sources.json','export-manifest.json'}
PUBLIC_BUILD_SCHEMA='subzero-entry-low-ready-public102-compiled-capture-v1'


def fresh_output(path,read_roots):
    output=Path(path).absolute()
    for parent in (output,*output.parents):
        if parent.exists():
            info=parent.lstat()
            if parent.is_symlink()or getattr(info,'st_file_attributes',0)&0x400:
                raise ValueError('No linked/reparse public output ancestry')
    output=output.resolve();roots=[Path(p).resolve()for p in read_roots]
    if (output.exists()or not output.is_relative_to(ROOT/'artifacts/subzero')
            or any(output.is_relative_to(p)or p.is_relative_to(output)for p in roots)):
        raise ValueError('One fresh public output disjoint from every read root required')
    return output


def complete_pins():
    value=ROOT_REVIEW_SHA
    if type(value)is not str or len(value)!=64 or any(c not in '0123456789abcdef'for c in value):
        raise ValueError('Actual coordinator incremental-entry review remains pending')
    if C.sha(Path(Q.__file__))!=PRIVATE_CONTRACT_SHA:
        raise ValueError('Frozen private102 contract changed')


def expected_review():
    return dict(schema='subzero-entry-low-ready-incremental-public-review-v1',passed=True,
        accepted_for_incremental_entry_public_staging=True,private_contract_sha256=PRIVATE_CONTRACT_SHA,
        predecessor_public97_manifest_sha256=Q.PUBLIC97_MANIFEST,source62_sha256=Q.SOURCE62,
        source60_sha256=C.SOURCE60,historical_source59_sha256=C.SOURCE59,current_RUN_sha256=C.NEW_RUN,
        source62_visual_root_review_sha256=Q.VISUAL,private_build_sha256=BUILD_SHA,
        private102_manifest_sha256=PRIVATE_MANIFEST_SHA,ROM_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
        compiled_reader_sha256=READER_SHA,allocation_sha256=ALLOCATION_SHA,native_entry_chain_sha256=CHAIN_SHA,
        source_actions=62,active_clips=61,native_entry_rows=240,native_terminal_observations=4,
        neutral_Wait_suffix_rows=16,max_body_TRS_error=0.0,native_motion_menu_request_bytes=13648,
        no_car_no_B4B5_no_dust=True,ordinary25_no_TransN=True,
        full_SetStatus_GC_File_actor_terrain_scheduler_8Mi_RSP_GPU_or_manual_accepted=False,
        fresh_public_ROM_symbols_parity_required_before_adoption=True)


def validate_review(raw):
    complete_pins()
    if type(raw)is not bytes or C.digest(raw)!=ROOT_REVIEW_SHA:
        raise ValueError('Exact actual coordinator review RAW required')
    actual=json.loads(raw);expected=expected_review()
    if type(actual)is not dict or set(actual)!=set(expected)or not Q.equal(actual,expected):
        raise ValueError('Review does not approve this exact subject/subsystem-only scope')
    return actual


def bindings(profile):
    result=Q.bindings(profile)
    result['_entry_low_ready_private']['status']=(
        'Incremental low-ready no-vehicle entry. Reviewed source62 and compiled ordinary25 '
        'subsystem chains/sizing requests passed. Full SetStatus, actor/GC/File residency, '
        'terrain/scheduler, physical8Mi, graphics and manual gameplay remain open.')
    return result


def private_manifest_projection(package,profile):
    result=Q.manifest(package,profile)
    raw=C.encode(Q.bindings(profile))
    result['files']['animation_sources.json']=dict(bytes=len(raw),sha256=C.digest(raw))
    if C.digest(C.encode(result))!=PRIVATE_MANIFEST_SHA:
        raise ValueError('Current102 physical payload/profile differs from actual compiled private102')
    return result


def private_RAW_projection(package,profile):
    raw=C.inventory(package)
    raw['animation_sources.json']=C.digest(C.encode(Q.bindings(profile)))
    raw['export-manifest.json']=C.digest(C.encode(private_manifest_projection(package,profile)))
    return raw


def manifest(package,profile,review_raw):
    validate_review(review_raw);private_manifest_projection(package,profile)
    result=Q.manifest(package,profile)
    result['schema']=SCHEMA
    result[MARKER]=dict(root_review_RAW=review_raw.decode('utf-8'),root_review_sha256=ROOT_REVIEW_SHA,
        private_source102_manifest_sha256=PRIVATE_MANIFEST_SHA,private_build_sha256=BUILD_SHA,
        private_ROM_sha256=ROM_SHA,private_symbols_sha256=SYMBOLS_SHA,
        native_entry_chain_sha256=CHAIN_SHA,allocation_request_sha256=ALLOCATION_SHA,
        private_profile_and_old_pending_markers_are_historical_compilation_inputs=True,
        fresh_public_ROM_symbols_parity_required_before_adoption=True,
        full_SetStatus_GC_File_actor_terrain_scheduler_8Mi_RSP_GPU_or_manual_accepted=False)
    return result


def guard(package):
    complete_pins();package=Path(package)
    profile=C.read(C.safe(package,Q.PROFILE));Q.validate_profile(profile)
    raw=C.inventory(package);old=profile['predecessor97_RAW']
    if set(raw)!=set(old)|Q.ADDITIONS or len(raw)!=102:
        raise ValueError('Exact102 physical current public entry paths required')
    if any(raw[n]!=h for n,h in old.items()if n not in Q.OVERLAYS):
        raise ValueError('Protected current97 body/RUN/scenes/assets changed')
    if (raw[Q.SCENE]!=Q.SOURCE62 or C.safe(package,Q.RUNTIME).read_bytes()!=Q.RUNTIME_RAW
            or C.safe(package,'main.asm').read_bytes()!=Q.main_source(profile)):
        raise ValueError('Actual source62/no-car code/bindings differ')
    for slot,row in Q.ENTRY.items():
        if raw['animations/'+slot+'.bin']!=row['sha256']:
            raise ValueError('Reviewed ordinary entry packet changed: '+slot)
    if C.safe(package,'animation_sources.json').read_bytes()!=C.encode(bindings(profile)):
        raise ValueError('Current public entry status/bindings differ')
    current=C.read(C.safe(package,'export-manifest.json'))
    if type(current)is not dict or type(current.get(MARKER))is not dict:
        raise ValueError('No private102/legacy fallback: current public entry marker required')
    marker=current[MARKER]
    if type(marker.get('root_review_RAW'))is not str:
        raise ValueError('Owned exact compact root review RAW required')
    review_raw=marker['root_review_RAW'].encode('utf-8');review=validate_review(review_raw)
    projected=private_manifest_projection(package,profile)
    C.validate_profile(C.read(C.safe(package,C.PROFILE)))
    C.LEGACY.proof_guard(C.read(C.safe(package,C.LEGACY.PROOF_FILE)))
    if C.safe(package,'export-manifest.json').read_bytes()!=C.encode(manifest(package,profile,review_raw)):
        raise ValueError('Exact current102 metadata and all101 nonself file ledger required')
    return dict(profile=profile,RAW=raw,manifest=current,review=review,review_RAW=review_raw,
        private_manifest=projected,private_RAW=private_RAW_projection(package,profile))


def project_private102(package,output,view):
    """Fresh owned-data projection; unchanged private Q.guard checks it in full."""
    package,output=Path(package),Path(output)
    if output.exists():raise FileExistsError('Preserve every private102 projection')
    output.mkdir(parents=True)
    replacements={'animation_sources.json':C.encode(Q.bindings(view['profile'])),
                  'export-manifest.json':C.encode(view['private_manifest'])}
    for name,h in view['private_RAW'].items():
        data=replacements[name]if name in replacements else C.safe(package,name).read_bytes()
        if C.digest(data)!=h:raise ValueError('Owned private102 projection differs: '+name)
        target=output/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb')as stream:stream.write(data)
    projected=Q.guard(output)
    if projected['RAW']!=view['private_RAW']:
        raise ValueError('Exact private102 RAW projection failed')
    return projected


def require_public_compile(capture,package):
    """Mandatory external adoption gate; never embedded back into source proof."""
    capture=Path(capture).resolve();view=guard(package)
    build=C.read(C.safe(capture,'build.json'))
    if (build['schema']!=PUBLIC_BUILD_SCHEMA or build['passed']is not True
            or build['source_inputs_sha256']!=view['RAW']
            or build['source_manifest_sha256']!=view['RAW']['export-manifest.json']
            or build['rom_sha256']!=ROM_SHA or build['symbols_sha256']!=SYMBOLS_SHA
            or build['exact_private_ROM_symbols_parity']is not True
            or build['final_protection']['passed']is not True
            or guard(capture/'inputs')['RAW']!=view['RAW']):
        raise ValueError('Actual matching public102 compiled capture/parity/protection required before adoption')
    for key,h in (('captured_rom',ROM_SHA),('captured_symbols',SYMBOLS_SHA)):
        path=Path(build[key]);path=path.resolve()if path.is_absolute()else(capture/path).resolve()
        if not path.is_relative_to(capture):raise ValueError('Compiled artifact escapes its capture')
        if C.sha(C.safe(capture,path.relative_to(capture).as_posix()))!=h:
            raise ValueError('Actual public ROM/symbol bytes differ from qualified private code')
    return dict(build_sha256=C.sha(capture/'build.json'),ROM_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
        private_native_evidence_retained_by_exact_ROM_symbols_parity=True,
        new_actor_GC_File_8Mi_RSP_GPU_or_manual_accepted=False)
