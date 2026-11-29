"""Closed production75 authority above the immutable source29 matched layer.

The source-layer three literal pins and all five production pins must be real
reviewed records. This module performs no source export/install/native run.
"""
import json
from pathlib import Path
from scripts.rodman import crouch_contract as S

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Rodman'
PREREQUISITES=ROOT/'artifacts/rodman/crouch-motion-20261128/production75-prerequisites-v1.json'
PINS=dict(source_export=None,native_full=None,first_stage=None,first_install=None,first_canonical_repeat=None)
SOURCE,AUTHOR,AUDIT,REVIEW=S.SOURCE,S.AUTHOR,S.AUDIT,S.REVIEW
sha,digest,encode,inventory,read,map_digest=S.sha,S.digest,S.encode,S.inventory,S.read,S.map_digest
QUALIFIED63=S.T.QUALIFIED63
SOURCE_EXPORT_HELPER='fcd62917393726b8053a722054a43b061fae81ac36a8a6c264d6854467eeaaa4'
FULL_COUNTS=dict(all20_actual_source_resources=60,retained_six_tilt_constructors=12,
    retained_tilt_body_input_endpoints=476,retained_tilt_hand_Size=144,retained_tilt_stock_victim_group=78,
    crouch_native_constructor_input_body_end_Wait=482,source_hand_Size_and_own11=258,
    all10_actual_display_and_hook=140,all10_native_physics_map=40)


def resources(proof):
    return {'RODMAN_MAIN':'main.bin','RODMAN_CHARACTER':'character.bin','RODMAN_FILE_BASKETBALL':'basketball.bin',
        **{'RODMAN_ANIM_'+slot:'animations/'+slot+'.bin'for slot in proof['animations']}}


def verify_source(path,proof,raw=None,canonical=False):
    value=read(path)
    if (not value['pass_all']or value['source_sha256']!=SOURCE or(value['source_Actions'],value['native_clips'])!=(29,20)
            or value['helper_sha256']!=SOURCE_EXPORT_HELPER or sha(ROOT/'scripts/rodman/export_crouch_kit.py')!=SOURCE_EXPORT_HELPER):
        raise ValueError('Actual frozen source29/native20 exporter receipt required')
    base={k:v for k,v in proof.items()if k not in ('source_export_RAW','native_proof_RAW')}
    if value['source_base_proof_sha256']!=digest(encode(base)):
        raise ValueError('Actual source29 export/base proof identity changed')
    # The complete proof carries the first export verbatim. Fresh canonical
    # receipts differ in path/time and are checked against all75 physical bytes.
    if canonical and (not value['canonical_only']or not value['full75_RAW_repeat_exact']):
        raise ValueError('Actual canonical-only source29/full75 repeat required')
    for slot,row in proof['animations'].items():
        if value['files']['animations/'+slot+'.bin']['sha256']!=row['sha256']:
            raise ValueError('One of actual20 source-native clips changed: '+slot)
    if raw is not None and any(raw[n]!=row['sha256']for n,row in value['files'].items()):
        raise ValueError('Actual source/model/ball/moves/every exported payload differs from complete75')
    return value


def guard(folder,prerequisite_path=None):
    proof,raw=S.guard(folder)
    if not all(isinstance(h,str)and len(h)==64 for h in PINS.values()):
        raise ValueError('Pin real source/full1690/first75/install/direct canonical75 repeat before production')
    authority=read(prerequisite_path or PREREQUISITES)
    if authority['schema']!='rodman-actual-reviewed-production75-prerequisites-v1'or set(authority['files'])!=set(PINS):
        raise ValueError('Exactly five actual production75 prerequisite records required')
    paths={}
    for name,row in authority['files'].items():
        if set(row)!={'path','sha256'}or row['sha256']!=PINS[name]or sha(row['path'])!=PINS[name]:
            raise ValueError('Actual production75 prerequisite changed: '+name)
        paths[name]=Path(row['path'])
    first=verify_source(paths['source_export'],proof,raw)
    native=read(paths['native_full'])
    if (not native['pass_all']or native['phase']!='full'or not native['complete_native_gate']
            or not native['physical_victim_contact_complete']or not native['all_new_tilt_and_crouch_bindings_executed']
            or native['source_sha256']!=SOURCE or native['source_export_sha256']!=PINS['source_export']
            or native['native_row_counts']!=FULL_COUNTS or not native['prospective_only']
            or native['actual_new_compiled23_Files_verified'] is not False
            or digest(proof['native_proof_RAW'].encode())!=PINS['native_full']):
        raise ValueError('Actual complete1690 combined tilt/crouch/own11 native scope required; no old69 substitute')
    staged=read(paths['first_stage'])
    suffix='-stage-report.json'
    if not paths['first_stage'].name.endswith(suffix):raise ValueError('Actual external first75 stage report naming required')
    stage=paths['first_stage'].with_name(paths['first_stage'].name[:-len(suffix)])
    if (not staged['pass_all']or staged['installed']or staged['all75_RAW']!=raw
            or(staged['physical_inputs'],staged['source_Actions'],staged['native_clips'],staged['resources'])!=(75,29,20,23)
            or staged['original63_RAW']!=proof['predecessor63_RAW']or not staged['protected59_RAW_exact']
            or staged['source_proof_sha256']!=S.FIRST_MATCHED_PROOF or inventory(stage)!=raw):
        raise ValueError('Actual immutable complete75 first stage required')
    installed=read(paths['first_install'])
    if (installed['schema']!='rodman-reviewed75-first-install-v1'or not installed['installed']
            or installed['all75_RAW']!=raw or installed['original63_RAW']!=proof['predecessor63_RAW']
            or installed['source_export_sha256']!=PINS['source_export']or installed['native_full_sha256']!=PINS['native_full']
            or installed['first_stage_report_sha256']!=PINS['first_stage']
            or inventory(installed['original63_backup'])!=proof['predecessor63_RAW']):
        raise ValueError('Actual reversible full75 install and every63 predecessor file backup required')
    repeated=read(paths['first_canonical_repeat'])
    if (not repeated['pass_all']or not repeated['routine_canonical_only']or repeated['all75_RAW']!=raw
            or Path(repeated['source_authority']).resolve()!=(PACKAGE/'rodman.blend').resolve()
            or repeated['actual_export_exit_code']!=0 or inventory(repeated['stage'])!=raw
            or sha(repeated['actual_source_reexport'])!=repeated['actual_source_reexport_sha256']):
        raise ValueError('Actual complete installed canonical75 source repetition required')
    verify_source(repeated['actual_source_reexport'],proof,raw,canonical=True)
    return proof,raw
