"""Minimal253 taunt stage, with actual editable source export on every run.

The coordinator invokes this through the existing pipeline/outer resource
lease. It never changes the canonical package before strict stage validation.
"""
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from scripts.drmundo.taunt_contract import (
    ADDITIONS, OVERLAYS, PREVIOUS_RECORD_SHA, SOURCE_SHA, baseline_guard,
    canonical_request, expected_manifest, json_bytes, outer_guard,
    previous_record, proof_guard, sha, stable, subject,
)
from scripts.drmundo.taunt_data import ACTION
from scripts.drmundo.taunt_moves import expected_bindings, expected_main, move_data
from scripts.drmundo.signature_data import artifact_digest

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/DrMundo'


def prepare_proof(package,study):
    """First stage only. Routine export reads the already embedded subject."""
    study=Path(study).resolve();base=study.parent
    paths=dict(authoring=study/'authoring.json',geometry=study/'audit-v2/source-native-taunt-audit.json',
               reference=base/'reference-v1/reference.json',finish_reference=base/'finish-reference-v2/finish-reference.json',
               visual_review=study/'root-full-visual-review-v2.json',encoding=study/'encoded-review-v2/encoding-proof.json',
               full_render=base/'full-preview-attempt-v2/steps.json',encode_capture=base/'encoding-attempt-v2/steps.json',
               qualified117=ROOT/'artifacts/drmundo/builds/20261127-132951-337619/air-qualification.json',
               native_prototype=base/'native-taunt-v1/native-taunt-probe.json')
    proof=dict(schema='drmundo-reviewed-quiet-taunt-v1',subjects={name:path.read_bytes().decode('utf-8') for name,path in paths.items()},
               qualified250_manifest=json.loads((package/'source-manifest.json').read_text(encoding='utf-8')),
               qualified250_bindings={n:(package/n).read_bytes().decode('utf-8') for n in ('main.asm','animation_sources.json')})
    return baseline_guard(package,proof)


def validate_stage(stage):
    stage=Path(stage);manifest=json.loads((stage/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest.get('own_menu_acting'):
        from scripts.drmundo.menu_contract import validate_stage as validate_menus
        return validate_menus(stage)
    if manifest.get('own_source_hud'):
        from scripts.drmundo.hud_contract import validate_stage as validate_hud
        return validate_hud(stage)
    proof=outer_guard(stage,manifest);report=json.loads((stage/'report.json').read_text(encoding='utf-8'))
    if set(report)!=set(manifest)|{'files'} or any(report[k]!=v for k,v in manifest.items()) or set(report['files'])!=set(manifest['generated_files'])|{'source-manifest.json'}:
        raise ValueError('Exact253 report/manifest identity required')
    for name,row in report['files'].items():
        if row!=dict(bytes=(stage/name).stat().st_size,sha256=sha(stage/name)):raise ValueError('Taunt strict RAW report differs: '+name)
    return report


def run(args,package=PACKAGE,source_authority=None):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the existing coordinator outer resource lease')
    package=Path(package);current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'));installed=bool(current.get('own_taunt'))
    if installed:
        canonical_request(package,args,current);proof=outer_guard(package,current);source=Path(source_authority) if source_authority is not None else package/'drmundo.blend'
        current_record=json.loads((package/'classic-integration.json').read_text(encoding='utf-8'));old_record=previous_record(current_record,proof)
    else:
        if source_authority is not None:raise ValueError('Internal canonical source authority is only valid after installed253 validation')
        blocked=('create','author_signatures','refine_bonesaw','runtime_reference','grab_runtime','motion_audit','air_evidence')
        if any(getattr(args,n,None) for n in blocked):raise ValueError('First taunt stage only accepts the reviewed source/evidence')
        if not getattr(args,'source_blend',None) or not getattr(args,'taunt_evidence',None):raise ValueError('First taunt stage requires --source-blend and --taunt-evidence')
        # Verify the entire current qualified250 before any copy/Blender job.
        from scripts.drmundo.air_stage import outer_guard as old_guard
        old_guard(package,current)
        proof=proof_guard(json.loads(Path(args.taunt_evidence).read_text(encoding='utf-8')));baseline_guard(package,proof)
        source=Path(args.source_blend).resolve();old_record=json.loads((package/'classic-integration.json').read_text(encoding='utf-8'))
        if sha(package/'classic-integration.json')!=PREVIOUS_RECORD_SHA:raise ValueError('Exact qualified250 integration RAW required')
        previous_record(old_record,proof)
    if sha(source)!=SOURCE_SHA:raise ValueError('Exact reviewed saved source required')
    old=proof['qualified250_manifest'];before={n:sha(package/n) for n in (*current['generated_files'],'source-manifest.json')}
    folder=ROOT/'artifacts/drmundo/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    evidence=folder/'reviewed-evidence.json';evidence.write_bytes(json_bytes(proof))
    from scripts.blitz_humanoid.profile import read_donor
    unused,donor_main,donor_model=read_donor(args.rom);donor=folder/'donor';donor.mkdir()
    (donor/'main.bin').write_bytes(donor_main);(donor/'character.bin').write_bytes(donor_model)
    command=[str(args.blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1',
             '--python',str(ROOT/'scripts/drmundo/export_taunt_body.py'),'--','--source',str(source),
             '--profile',str(package/'profile.json'),'--evidence',str(evidence),'--evidence-sha256',sha(evidence),
             '--package',str(package),'--donor',str(donor),
             '--output-dir',str(folder/'source-export')]
    with (folder/'source-export.stdout.log').open('w',encoding='utf-8') as out,(folder/'source-export.stderr.log').open('w',encoding='utf-8') as err:
        result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:raise RuntimeError('Actual taunt source export failed; see '+str(folder))
    if sha(source)!=SOURCE_SHA or any(sha(package/n)!=h for n,h in before.items()):raise ValueError('Read-only source export changed canonical inputs')
    stage=folder/'package';stage.mkdir()
    for name in (*old['generated_files'],'source-manifest.json'):
        destination=stage/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,destination)
    shutil.copyfile(source,stage/'drmundo.blend');shutil.copyfile(folder/'source-export/TAUNT.bin',stage/'animations/TAUNT.bin')
    # Install actual reexports after comparing them to every qualified byte;
    # copied historical resources are not the only model/animation authority.
    shutil.copyfile(folder/'source-export/character.bin',stage/'character.bin')
    for slot in old['animations']:shutil.copyfile(folder/'source-export/animations'/f'{slot}.bin',stage/'animations'/f'{slot}.bin')
    shutil.copyfile(folder/'source-export/main-before-classic.bin',stage/'main.bin')
    from scripts.drmundo.classic_bundle import patch_main
    patch_main(stage,json.loads((package/'profile.json').read_text(encoding='utf-8')),old_record)
    if sha(stage/'main.bin')!=subject(proof,'authoring')['baseline250_RAW']['main.bin']:raise ValueError('Actual source Main plus exact shield/hurt patches differs')
    (stage/'taunt-source.json').write_bytes(json_bytes(proof));(stage/'taunt_data.asm').write_bytes(move_data())
    refs=proof['qualified250_bindings'];(stage/'main.asm').write_bytes(expected_main(refs['main.asm']).encode('utf-8'))
    (stage/'animation_sources.json').write_bytes(json_bytes(expected_bindings(refs['animation_sources.json'],ACTION)))
    record=copy.deepcopy(old_record)
    record['taunt_overlay']=dict(schema='drmundo-quiet-taunt-overlay-v1',reviewed_proof_sha256=stable(proof),previous250_record_raw_sha256=PREVIOUS_RECORD_SHA,
                                all245_protected_RAW_exact=True,old54_Actions53_native_clips_exact=True,original_callbacks_and_physics=True,quiet_owned_events=True)
    for name in refs:record['carried_files'][name]=sha(stage/name)
    (stage/'classic-integration.json').write_bytes(json_bytes(record))
    manifest=expected_manifest(proof,sha(stage/'classic-integration.json'))
    # Seed in the same pinned predecessor order on first and routine export.
    names=[*old['generated_files'],*sorted(ADDITIONS)]
    manifest['generated_files']={n:artifact_digest(n,(stage/n).read_bytes()) for n in names}
    (stage/'source-manifest.json').write_bytes(json_bytes(manifest));names=[*names,'source-manifest.json']
    report=dict(manifest,files={n:dict(bytes=(stage/n).stat().st_size,sha256=sha(stage/n)) for n in names})
    (stage/'report.json').write_bytes(json_bytes(report));validate_stage(stage)
    from scripts.drmundo.recovery_stage import validate as validate_full_classic
    validate_full_classic(stage)
    raw=subject(proof,'authoring')['baseline250_RAW'];protected=sorted(set(raw)-OVERLAYS)
    if len(protected)!=245 or any(sha(stage/n)!=raw[n] for n in protected):raise ValueError('Exact245 protected RAW files required')
    if installed and any((stage/n).read_bytes()!=(package/n).read_bytes() for n in names):raise ValueError('Canonical-only taunt repeat must reproduce all253 RAW files')
    (folder/'taunt-fresh-raw-proof.json').write_bytes(json_bytes(dict(pass_all=True,managed_files=253,protected_RAW=245,original53_native_exact=True,
            declared_overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),actual_editable_source_export=True,canonical_inputs_unchanged=True,
            canonical_only_repeat=installed,all253_RAW_exact_on_repeat=installed,source_export_sha256=sha(folder/'source-export/source-export.json'))))
    if not getattr(args,'stage_only',False):
        from scripts.blitz_pipeline import install_outputs
        install_outputs(stage,package,tuple(names))
    result=dict(character='DrMundo',stage=str(stage),evidence=str(folder),installed=not getattr(args,'stage_only',False),files=253,native_clips=54,source_sha256=SOURCE_SHA,
                live_gameplay_verified=False,status='quiet_taunt_source_exported_fresh_compiled_native_resource_heap_boot_pending')
    print(json.dumps(result,indent=2));return result
