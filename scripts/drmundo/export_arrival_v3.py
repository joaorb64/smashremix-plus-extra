"""Matched first arrival stage or canonical-only repeat via the existing lease.

First export never installs. A later reviewed install needs a complete269
backup/rollback transition; its actual canonical-only repeat precedes building.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
from scripts.drmundo import arrival_package_v1 as K
from scripts.drmundo.arrival_owned_process_v1 import run_owned

ROOT=K.ROOT


def first_subjects(study,package,native):
    study,package,native=map(Path,(study,package,native))
    paths=dict(authoring=study/'authoring.json',geometry=study/'audit-v1/source-native-entrance-audit.json',
        geometry_root=ROOT/'artifacts/drmundo/root-original-arrival-full482-job-v2/root-full482-review.json',
        visual=study/'encoded-v1/worker-full-visual-review-v1.json',
        carrier=ROOT/'artifacts/drmundo/entrance-next-20261128/typed16-entry-carrier-v1/entry-carrier.json',
        carrier_root=ROOT/'artifacts/drmundo/entrance-next-20261128/typed16-entry-carrier-v1/root-entry-carrier-review-v1.json',
        native=native,native_root=ROOT/K.NATIVE_ROOT_PATH)
    K.need(native.resolve()==(ROOT/K.NATIVE_PATH).resolve() and
        all(K.sha(path)==K.RECORD_SHA[name] for name,path in paths.items()),
        'First stage requires the exact actual source61/strict/visual/carrier/native/root family')
    subjects={name:path.read_bytes().decode('utf-8') for name,path in paths.items()}
    author=json.loads(subjects['authoring']); source=study/'drmundo-entrance-study.blend'
    K.need(K.inventory(package)==author['baseline265_RAW'] and K.sha(source)==K.SOURCE,
           'Complete unchanged current265 and actual reviewed61 source')
    return source,dict(schema='drmundo-reviewed-source61-arrival-stage-v1',subjects=subjects,
        previous265_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),
        previous265_sources={name:(package/name).read_bytes().decode('utf-8')
                             for name in ('main.asm','animation_sources.json','classic-integration.json')},
        actual_source_export_text=None)


def run(args,package):
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root sole resource lease required')
    package=Path(package); before=K.inventory(package)
    current=K.read(package/'source-manifest.json'); installed=bool(current.get('own_original_arrival'))
    if installed:
        K.canonical_request(package,args)
        source,proof=package/'drmundo.blend',K.read(package/K.PROOF)
    else:
        rejected=('create','source_blend','author_signatures','refine_bonesaw','runtime_reference','grab_runtime',
                  'motion_audit','air_evidence','taunt_evidence','hud_evidence','hud_input','menu_study','menu_native_proof')
        K.need(not any(getattr(args,name,None) for name in rejected) and args.stage_only and
               getattr(args,'arrival_study',None) is not None and getattr(args,'arrival_native_proof',None) is not None,
               'First source61 arrival export requires exact study/native and --stage-only; no install or other overrides')
        source,proof=first_subjects(args.arrival_study,package,args.arrival_native_proof)
    from scripts.blitz_humanoid.profile import read_donor,derive_profile
    from scripts.drmundo.classic_bundle import validated_profile
    resources,main,model=read_donor(args.rom)
    profile=validated_profile(derive_profile(resources,main,model),package)
    K.need(profile==K.read(package/'profile.json'),'Matched arrival preserves the actual native profile')
    K.need(Path(args.blender).is_file(),'Use existing locked Blender; no dependency installation')
    folder=ROOT/'artifacts/drmundo/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=folder/'donor'; donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(main); (donor/'character.bin').write_bytes(model)
    exported=folder/'actual-source-export'
    argv=[str(args.blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1',
        '--python',str(ROOT/'scripts/drmundo/export_arrival_body_v1.py'),'--','--source',str(source),
        '--package',str(package),'--donor',str(donor),'--output-dir',str(exported)]
    with (folder/'source-export.stdout.log').open('w',encoding='utf-8') as out,(folder/'source-export.stderr.log').open('w',encoding='utf-8') as err:
        child=run_owned(argv,cwd=ROOT,stdout=out,stderr=err,timeout=600,ledger=folder/'source-export.process.json',
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    K.need(child.returncode==0,'Actual arrival source/model/all60 export failed; preserve '+str(folder))
    K.need(K.inventory(package)==before and K.sha(source)==K.SOURCE,'Source export changed current physical inputs')
    stage=folder/'package'
    if installed:
        report=K.repeat(stage,package,exported)
    else:
        proof['actual_source_export_text']=(exported/'source-export.json').read_bytes().decode('utf-8')
        report=K.compose(stage,package,source,exported,proof)
        K.validate_stage(stage)
    K.need(len(report['files'])==269 and len(report['animations'])==60 and K.inventory(package)==before,
           'Complete actual269/60 report transport and unchanged canonical inputs')
    receipt=dict(pass_all=True,stage=str(stage),source_sha256=K.SOURCE,physical_inputs=269,managed_inputs=265,
        source_actions=61,native_clips=60,source_export_sha256=K.sha(exported/'source-export.json'),
        report_sha256=K.sha(stage/'report.json'),files=K.inventory(stage),routine_canonical_only=installed,
        canonical_inputs_unchanged=True,installed=False,compiled_File_heap_boot_public_or_GPU=False)
    (folder/'arrival-fresh-raw-proof.json').write_bytes(K.encode(receipt))
    print(json.dumps(dict(character='DrMundo',stage=str(stage),evidence=str(folder),installed=False,
                         physical_inputs=269,native_clips=60),indent=2))
    return receipt
