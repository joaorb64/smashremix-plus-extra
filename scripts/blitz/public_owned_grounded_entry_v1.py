"""Disabled public owned93 branch using the exact complete123/source93 role.

The old movement_source.json is inert predecessor metadata. Routine export uses
only owned source+locked ROM/code, producing actual fresh83/whole123 evidence.
"""
from __future__ import annotations
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import grounded_tackle_source_v7 as T

PUBLIC_PROFILE_SHA256='2a931307b6096ca0a1414c680e5466a65c2fe9eaaa4c403204755b6f883c4750'
PUBLIC_NATIVE_QUALIFICATION_SHA256='ee365ddf12958b408b461bd8087721c16bda7ddf842c2fd494d33efade6ca79b'
REVIEWED_PRIVATE_SOURCE_PROFILE_SHA256='2a931307b6096ca0a1414c680e5466a65c2fe9eaaa4c403204755b6f883c4750'
SELECTION='blitz-owned93-grounded-tackle-v7-routine-complete-matched-export-v1'
CHILD_SCHEMA='blitz-private-Ground-only93-owned123-closed-fresh83-repeat-v7'
CHILD_PROTECTIONS={'source_unchanged','helpers_unchanged','locked_ROM_unchanged','both_InputDelay_unchanged'}
CHILD_SHA256='1065d869d5d170039f8382f93101ce421adfd1c299ba58a916c1f3f4abeda814'
SCENE_SHA256='91a8b30fe16bbba1675d34bc0d392550e2a73f387f5ab361674d149672de0d17'


def require_public_pins():
    for value in (PUBLIC_PROFILE_SHA256,PUBLIC_NATIVE_QUALIFICATION_SHA256):
        O.need(type(value) is str and len(value)==64 and all(c in '0123456789abcdef' for c in value),
            'Owned93 public profile/native qualification pins are not earned')
    O.need(PUBLIC_PROFILE_SHA256==REVIEWED_PRIVATE_SOURCE_PROFILE_SHA256,
        'This bridge admits only the explicit reviewed Ground-only93 source')


def export_if_owned93(args,package,find_blender):
    package=O.chain(package)
    if not os.path.lexists(package/T.PROFILE):
        return None
    # A present unqualified/bad marker never falls through to owned92/legacy86.
    require_public_pins()
    subject=T.guard(package,PUBLIC_PROFILE_SHA256);before=subject['inventory'];data=subject['profile']
    required=subject['required_inventory']
    O.need(len(required)==123 and data['Action_count']==93,'Complete actual owned123/source93 role required')
    O.need(args.action is None,'Owned93 routine export requires all active slots; no Action override')
    blend,rom=O.chain(args.blend.expanduser()),O.chain(args.rom.expanduser())
    O.need(blend==(package/'blitz.blend').absolute(),'Use this exact saved93 owned scene')
    O.need(O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA,'Locked original ROM differs')
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Use the existing shared heavy-resource lease')
    child=ROOT/'scripts/blitz/export_grounded_tackle_trial_v7.py'
    scene=ROOT/'scripts/blitz/export_grounded_tackle_scene_v7.py'
    O.need(O.sha(child.read_bytes())==CHILD_SHA256 and O.sha(scene.read_bytes())==SCENE_SHA256,
        'Reviewed source-only complete83 producer differs')
    executable,version=find_blender(args.blender)
    exports=O.chain(ROOT/'artifacts/blitz/exports');exports.mkdir(parents=True,exist_ok=True)
    started=datetime.now(timezone.utc)
    run=Path(tempfile.mkdtemp(prefix=started.strftime('%Y%m%d-%H%M%S-owned93-'),dir=exports));output=run/'routine'
    command=[sys.executable,str(child),'--source-package',str(package),'--profile-sha256',PUBLIC_PROFILE_SHA256,
        '--output',str(output),'--blender',str(executable),'--rom',str(rom)]
    own=Path(__file__).read_bytes()
    helpers={str(p):O.sha(p.read_bytes()) for p in (child,scene,Path(T.__file__),Path(O.__file__))}
    delays={str(p):O.sha(p.read_bytes()) for p in (ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm')}
    metadata=dict(started_utc=started.isoformat(),blend=str(blend),action=None,blender=str(executable),
        blender_version=version,stage=str(run),command=command,producer_selection=SELECTION,actual_source_role=T.SCHEMA,
        source_required_files=123,source_physical_files=len(before),source_Action_count=93,
        source_required_SHA256=required,source_physical_SHA256=before,
        source_sha256=dict(blend=before['blitz.blend'],profile=before['profile.json'],donor_rom=O.ORIGINAL_ROM_SHA,
            animation_sources=before['animation_sources.json'],owned_grounded_profile=subject['profile_sha256']),
        public_native_qualification_identity_inert=PUBLIC_NATIVE_QUALIFICATION_SHA256,
        retained_owned92_metadata_is_inert=True,historical_qualification_files_read=False,
        deadline_owner='Existing outer heavy_resource.py whole-process deadline',
        native_or_gameplay_or_GPU_accepted=False,passed=False)
    (run/'request.json').write_bytes(O.canonical(metadata)+b'\n');failure=None
    try:
        flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
        env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        with (run/'stdout.log').open('w',encoding='utf-8') as stdout,(run/'stderr.log').open('w',encoding='utf-8') as stderr:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
        metadata['child_exit']=result.returncode
        O.need(result.returncode==0,'Owned93 fresh export failed; retained evidence: '+str(run))
        child_raw=(output/'repeat.json').read_bytes();receipt=json.loads(child_raw)
        O.need(receipt['schema']==CHILD_SCHEMA and receipt['passed'] is True and receipt['installed'] is False and
            set(receipt['protections'])==CHILD_PROTECTIONS and all(receipt['protections'].values()) and
            receipt['profile_sha256']==PUBLIC_PROFILE_SHA256 and receipt['actual_source_role']==T.SCHEMA and
            receipt['all83_fresh_RAW_exact'] is True and receipt['whole123_RAW_exact'] is True and
            receipt['source93_and_original92_exact'] is True and receipt['historical_study_or_native_artifacts_read'] is False,
            'Actual current complete83/whole123 Ground93 repeat receipt required')
        fresh=T.guard(output/'Blitz',PUBLIC_PROFILE_SHA256)
        O.need(fresh['inventory']==before==receipt['repeated_inventory']==receipt['source_before'],
            'Actual owned source/fresh package whole123 parity failed')
        report_path=output/'fresh/generated/report.json';report_raw=report_path.read_bytes();actual=json.loads(report_raw)
        O.need(O.chain(Path(receipt['current_exporter_report']))==report_path.absolute() and
            O.sha(report_raw)==receipt['current_exporter_report_sha256'], 'Child current exporter report path/RAW differs')
        generated={n:r['sha256'] for n,r in actual['files'].items()}
        O.need(len(generated)==83 and generated==data['generated83_SHA256'] and
            actual['files']==receipt['current_generated83'] and actual['source_blend_sha256']==before['blitz.blend'] and
            actual['profile_sha256']==before['profile.json'] and actual['bindings']==data['active_bindings'],
            'Current actual93 exporter source/binding/output83 metadata differs')
        O.need(all(O.sha((report_path.parent/n).read_bytes())==h and
                   (report_path.parent/n).read_bytes()==(package/n).read_bytes() for n,h in generated.items()),
            'Actual current83 fresh payload bytes differ')
        metadata.update(output_sha256=generated,finished_utc=datetime.now(timezone.utc).isoformat(),
            exporter_report=str(report_path),export_manifest=str(run/'export.json'),
            status='export_passed_runtime_not_tested',owned_export_sha256=O.sha(child_raw),
            actual_exporter_report_sha256=O.sha(report_raw),all83_regenerated_and_RAW_exact=True,
            whole123_owned_source_exact=True,current_source_and_export_RAW_exact=True,
            identical_installed_payloads_preserved=True,passed=True)
    except BaseException as e:
        failure=e;metadata['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks={}
        for name,check in {
            'owned_source_unchanged':lambda:T.guard(package,PUBLIC_PROFILE_SHA256)['inventory']==before,
            'public_helper_unchanged':lambda:Path(__file__).read_bytes()==own,
            'declared_helpers_unchanged':lambda:all(O.sha(Path(n).read_bytes())==h for n,h in helpers.items()),
            'locked_ROM_unchanged':lambda:O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA,
            'both_InputDelay_unchanged':lambda:all(O.sha(Path(n).read_bytes())==h for n,h in delays.items()),
        }.items():
            try:checks[name]=bool(check())
            except BaseException as e:
                checks[name]=False;metadata.setdefault('protection_errors',{})[name]=dict(type=type(e).__name__,message=str(e))
        metadata.update(protections=checks,passed=metadata['passed'] and all(checks.values()))
        destination=run/('export.json' if metadata['passed'] else 'export-failed.json')
        destination.write_bytes(O.canonical(metadata)+b'\n')
        if failure is None:O.need(all(checks.values()),'Owned93 protected input changed; retained evidence: '+str(destination))
    return metadata
