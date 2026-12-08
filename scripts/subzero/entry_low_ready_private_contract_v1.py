"""Uninstalled source62 ordinary-body/no-vehicle proposal over exact public97.

The predecessor public package is reconstructed only from owned physical files
and three authenticated metadata operands. Its old acceptance does not approve
the new entry bindings, native lifecycle, allocation or graphics.
"""
import copy
import json
from pathlib import Path
from scripts.subzero import run_articulated_public_contract_v1 as P
C = P.C

SCHEMA = 'subzero-entry-low-ready-private-source62-v1'
PROFILE = 'entry_source/profile.json'
SCENE = 'entry_source/subzero-entry-low-ready-source62-v1.blend'
RUNTIME = 'SubZeroEntryLowReady.asm'
MARKER = 'own_entry_low_ready_private'
SOURCE62 = '5de13cafcf01de519e7171176ab9063377c18c250a1a5b6093031d44cac85adb'
PUBLIC97_MANIFEST = '011504414b50dbf3dc411abf051abc41d32eabd842f97c3a0d13c5618c15c711'
AUTHOR = '899bca8bf0291785994e6cb73008a5b456e1142b40f25f9ac15dcc2968ca8009'
AUDIT = 'eeee06f1b77a488f83da1b5a9d7561f93e0f65945d6a67243961ea5b6d4d18d5'
VISUAL = 'b86f8126cec6af18f81068dc9677dfbab15025d270c0b20d51da167e2da1ab7d'
FLOAT32_CONTROL = 'dd207056d6439c60d6e167b534a90b5c3356d9d0e7c6b019d1bb47b93b0a9fd7'
ENTRY = {
    'ENTRY_START':dict(action='SUBZERO_ENTRY_LOW_READY_START_V1', duration=90,
        actions=[0xE0,0xE1], sha256='c2596422bd9b3ead7a017dc7cb6d67d44b5399df3f93cecd2f358523d23c7765'),
    'ENTRY_END':dict(action='SUBZERO_ENTRY_LOW_READY_END_V1', duration=30,
        actions=[0xE2,0xE3], sha256='bf7d2be7a0b8a2a0b51cd65ae6d68b735722069052ea1f830e314a2a79eb57aa')}
OVERLAYS = {'main.asm','animation_sources.json','export-manifest.json'}
ADDITIONS = {PROFILE,SCENE,RUNTIME,*('animations/'+s+'.bin' for s in ENTRY)}

RUNTIME_RAW = b'''// Owned quiet ordinary-body entry. No car, audio or dust submission.
scope SubZeroEntryLowReady {
    OS.align(4)
    entry_moveset:
    // Common initialization clears its load0 flags; reveal on logical1.
    Moveset.WAIT(1)
    Moveset.SET_FLAG(2)
    Moveset.END()

    scope entry_physics_: {
        lw t0, 0x84(a0)
        lw t1, 0x8E8(t0)
        lw t2, 0x854(t0)
        sw t2, 0x1C(t1)
        lw t2, 0x858(t0)
        sw t2, 0x20(t1)
        lw t2, 0x85C(t0)
        jr ra
        sw t2, 0x24(t1)
    }
}
'''
MAIN_APPEND = '''
// Private low-ready source62 entry. Native common entry yaw/Wait cleanup retained.
include "./SubZeroEntryLowReady.asm"
Character.table_patch_start(entry_action, Character.id.SUBZERO, 0x8)
dw 0xE0, 0xE1
OS.patch_end()
Character.table_patch_start(entry_script, Character.id.SUBZERO, 0x4)
dw 0x8013DD68
OS.patch_end()
Character.edit_action_parameters(SUBZERO, 0xE0, File.SUBZERO_ANIM_ENTRY_START, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE1, File.SUBZERO_ANIM_ENTRY_START, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE2, File.SUBZERO_ANIM_ENTRY_END, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE3, File.SUBZERO_ANIM_ENTRY_END, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action(SUBZERO, 0xE0, -1, 0x8013DF7C, 0, SubZeroEntryLowReady.entry_physics_, 0)
Character.edit_action(SUBZERO, 0xE1, -1, 0x8013DF7C, 0, SubZeroEntryLowReady.entry_physics_, 0)
Character.edit_action(SUBZERO, 0xE2, -1, 0x8013DA94, 0, SubZeroEntryLowReady.entry_physics_, 0)
Character.edit_action(SUBZERO, 0xE3, -1, 0x8013DA94, 0, SubZeroEntryLowReady.entry_physics_, 0)
'''


def equal(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def validate_profile(profile):
    keys={'schema','scene','source62_sha256','predecessor97_RAW','predecessor_metadata_RAW',
          'source_authorities','entry_native_reports','entry_markers','proposal'}
    if type(profile)is not dict or set(profile)!=keys:
        raise ValueError('Exact private source62 profile fields required')
    if (profile['schema']!=SCHEMA or profile['scene']!=SCENE or profile['source62_sha256']!=SOURCE62
            or not equal(profile['proposal'],dict(native_flags=1,entry_script=0x8013DD68,
                ordinary_body_joints=25,source_actions=62,preserved_original_actions=60,
                native_entry_yaw='common initializer LR0; Wait restores saved facing',
                native_chain_allocation_compiled_File_GPU_or_public_accepted=False))):
        raise ValueError('Unknown entry proposal or unsupported source')
    raw=profile['predecessor97_RAW'];metadata=profile['predecessor_metadata_RAW']
    if (type(raw)is not dict or len(raw)!=97 or raw.get('export-manifest.json')!=PUBLIC97_MANIFEST
            or set(metadata)!=OVERLAYS):
        raise ValueError('Exact current97 predecessor and three metadata operands required')
    for name,text in metadata.items():
        if type(text)is not str or C.digest(text.encode('utf-8'))!=raw[name]:
            raise ValueError('Predecessor RAW metadata differs: '+name)
    old=json.loads(metadata['export-manifest.json'])
    if (set(old['files'])|{'export-manifest.json'})!=set(raw) or any(
            row['sha256']!=raw[name] for name,row in old['files'].items()):
        raise ValueError('Original public97 complete ledger differs')
    P.validate_review(old[P.MARKER]['root_review_RAW'].encode('utf-8'))
    evidence=profile['source_authorities']
    if set(evidence)!={'authoring_sha256','audit_sha256','visual_review_RAW','visual_review_sha256',
            'historical_Float32_transport_control_sha256','new_native_acceptance'}:
        raise ValueError('Unknown source-authority fields')
    if (evidence['authoring_sha256']!=AUTHOR or evidence['audit_sha256']!=AUDIT
            or evidence['visual_review_sha256']!=VISUAL
            or C.digest(evidence['visual_review_RAW'].encode('utf-8'))!=VISUAL
            or evidence['historical_Float32_transport_control_sha256']!=FLOAT32_CONTROL
            or evidence['new_native_acceptance']is not False):
        raise ValueError('Actual source62/visual and separate Float32 control required')
    visual=json.loads(evidence['visual_review_RAW'])
    if visual['source_sha256']!=SOURCE62 or visual['accepted_for_float32_adaptation']is not True:
        raise ValueError('Actual restrained source62 body review required')
    if set(profile['entry_native_reports'])!=set(ENTRY) or set(profile['entry_markers'])!=set(ENTRY):
        raise ValueError('Exact two entry source-report/marker roles required')
    return old


def bindings(profile):
    result=json.loads(profile['predecessor_metadata_RAW']['animation_sources.json'])
    if any(s in result for s in ENTRY):
        raise ValueError('The actual public97 has no owned entry slots')
    for slot,row in ENTRY.items():result[slot]=dict(action=row['action'],loop=False)
    result['_entry_low_ready_private']=dict(scene=SCENE,source_sha256=SOURCE62,
        role_actions={s:r['actions']for s,r in ENTRY.items()},native_flags=1,
        status='Uninstalled no-vehicle proposal; matched native chains/allocation/graphics pending')
    return result


def main_source(profile):
    return profile['predecessor_metadata_RAW']['main.asm'].encode('utf-8')+MAIN_APPEND.encode('utf-8')


def manifest(package,profile):
    old=validate_profile(profile);result=copy.deepcopy(old)
    result['schema']=SCHEMA
    for slot,row in ENTRY.items():
        result['animations'][slot]=dict(action=row['action'],report=profile['entry_native_reports'][slot],
            markers=profile['entry_markers'][slot])
    result[MARKER]=dict(profile=PROFILE,profile_sha256=C.sha(C.safe(package,PROFILE)),
        source62_sha256=SOURCE62,predecessor_public97_manifest_sha256=PUBLIC97_MANIFEST,
        native_entry_chain_allocation_compiled_File_GPU_or_public_accepted=False)
    names=set(profile['predecessor97_RAW'])|ADDITIONS
    result['files']={name:dict(bytes=C.safe(package,name).stat().st_size,sha256=C.sha(C.safe(package,name)))
        for name in sorted(names-{'export-manifest.json'})}
    return result


def guard(package):
    package=Path(package);profile=C.read(C.safe(package,PROFILE));validate_profile(profile)
    actual=C.inventory(package);old=profile['predecessor97_RAW']
    if set(actual)!=set(old)|ADDITIONS or len(actual)!=97+len(ADDITIONS):
        raise ValueError('Exact original97 plus five owned entry files required')
    if any(actual[name]!=h for name,h in old.items()if name not in OVERLAYS):
        raise ValueError('Protected94 current public97 payloads changed')
    if actual[SCENE]!=SOURCE62 or C.safe(package,RUNTIME).read_bytes()!=RUNTIME_RAW:
        raise ValueError('Exact owned scene/runtime required')
    for slot,row in ENTRY.items():
        if actual['animations/'+slot+'.bin']!=row['sha256']:
            raise ValueError('Reviewed ordinary source62 packet differs: '+slot)
    if (C.safe(package,'main.asm').read_bytes()!=main_source(profile)
            or C.safe(package,'animation_sources.json').read_bytes()!=C.encode(bindings(profile))
            or C.safe(package,'export-manifest.json').read_bytes()!=C.encode(manifest(package,profile))):
        raise ValueError('Exact last-writer bindings/metadata ledger required')
    C.validate_profile(C.read(C.safe(package,C.PROFILE)))
    C.LEGACY.proof_guard(C.read(C.safe(package,C.LEGACY.PROOF_FILE)))
    return dict(profile=profile,RAW=actual,predecessor97_RAW=old)


def project_public97(package,output,profile):
    """Fresh owned reverse projection; full unchanged P.guard runs on the result."""
    package,output=Path(package),Path(output)
    validate_profile(profile)
    if output.exists():raise FileExistsError('Preserve every predecessor projection')
    output.mkdir(parents=True)
    for name,h in profile['predecessor97_RAW'].items():
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True)
        raw=(profile['predecessor_metadata_RAW'][name].encode('utf-8') if name in OVERLAYS
             else C.safe(package,name).read_bytes())
        if C.digest(raw)!=h:raise ValueError('Owned public97 projection differs: '+name)
        with path.open('xb')as stream:stream.write(raw)
    result=P.guard(output)
    if result['RAW']!=profile['predecessor97_RAW']:
        raise ValueError('Complete public97 projection differs')
    return result
