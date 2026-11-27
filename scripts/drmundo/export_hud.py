"""Re-export the actual source253, then add only the accepted source HUD layer."""
import copy
from datetime import datetime,timezone
import os
from pathlib import Path
import shutil
from types import SimpleNamespace

from scripts.drmundo.hud_contract import (
    ADDITIONS,PNG_SHA,guard,proof_guard,expected_manifest,validate_stage,read,subject,
)
from scripts.drmundo.taunt_contract import json_bytes,sha,outer_guard

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/DrMundo'


def prepare_proof(capture,presentation):
    capture=Path(capture);presentation=Path(presentation)
    paths=dict(qualified253=capture/'taunt-qualification.json',source_fit=presentation/'hud-study-v1/root-source-fit-review-v1.json',native_prototype=presentation/'hud-native-candidate-v1/hud-draw-probe.json')
    return proof_guard(dict(schema='drmundo-reviewed-classic-source-hud-v1',subjects={n:p.read_bytes().decode('utf-8') for n,p in paths.items()}))


def run(args,package=PACKAGE):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing sole heavy lease required')
    package=Path(package);manifest=read(package/'source-manifest.json');installed=bool(manifest.get('own_source_hud'))
    blocked=('create','source_blend','author_signatures','refine_bonesaw','runtime_reference','grab_runtime','motion_audit','air_evidence','taunt_evidence')
    if any(getattr(args,n,None) for n in blocked):raise ValueError('Source HUD export is canonical-only; no author/runtime overrides')
    if installed:
        if getattr(args,'hud_evidence',None) or getattr(args,'hud_input',None):raise ValueError('Installed source HUD export is canonical-only; reject external HUD overrides')
        view=guard(package,manifest);proof=view['proof'];old=view['manifest'];png=package/'hud.png'
    else:
        if not getattr(args,'hud_evidence',None) or not getattr(args,'hud_input',None):raise ValueError('First source HUD stage needs exact reviewed --hud-evidence and --hud-input')
        outer_guard(package,manifest);proof=proof_guard(read(args.hud_evidence));old=manifest;png=Path(args.hud_input)
    raw=subject(proof,'qualified253')['raw_captured_input_hashes']
    if sha(png)!=PNG_SHA or __import__('hashlib').sha256(json_bytes(old)).hexdigest()!=raw['source-manifest.json'] or any(sha(package/n)!=h for n,h in raw.items() if n!='source-manifest.json'):raise ValueError('Exact accepted PNG and all252 physical predecessor RAW inputs required')
    before={n:sha(package/n) for n in [*manifest['generated_files'],'source-manifest.json']}
    folder=ROOT/'artifacts/drmundo/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');base=folder/'qualified253-input';base.mkdir(parents=True)
    # A typed historical manifest is permitted only after every physical255
    # input above passes. The source scene/body/54 clips themselves stay real.
    for n in raw:
        target=base/n;target.parent.mkdir(parents=True,exist_ok=True)
        if n=='source-manifest.json':target.write_bytes(json_bytes(old))
        else:shutil.copyfile(package/n,target)
        if sha(target)!=raw[n]:raise ValueError('Historical253 input copy differs: '+n)
    inner=SimpleNamespace(**vars(args));inner.stage_only=True;inner.hud_evidence=None;inner.hud_input=None
    from scripts.drmundo.export_taunt import run as export_source
    # Keep the actual canonical scene location: its strict persistent image
    # contract also records resolved packed-image paths. Only the typed input
    # manifest/body ledger is staged in the historical253 copy above.
    actual=export_source(inner,base,source_authority=package/'drmundo.blend');stage=Path(actual['stage'])
    if any(sha(stage/n)!=h for n,h in raw.items()):raise ValueError('Fresh actual source253 export differs before the image layer')
    shutil.copyfile(png,stage/'hud.png');(stage/'hud-source.json').write_bytes(json_bytes(proof))
    current=expected_manifest(old,proof,stage);(stage/'source-manifest.json').write_bytes(json_bytes(current))
    names=[*current['generated_files'],'source-manifest.json']
    report=dict(current,files={n:dict(bytes=(stage/n).stat().st_size,sha256=sha(stage/n)) for n in names});(stage/'report.json').write_bytes(json_bytes(report))
    validate_stage(stage)
    from scripts.drmundo.recovery_stage import validate
    validate(stage)
    if len(names)!=255 or any(sha(stage/n)!=h for n,h in raw.items() if n!='source-manifest.json') or any(sha(package/n)!=h for n,h in before.items()):raise ValueError('Actual255 stage/protected252/canonical input preservation required')
    if installed and any((stage/n).read_bytes()!=(package/n).read_bytes() for n in names):raise ValueError('Canonical-only source HUD repeat must reproduce all255 RAW files')
    receipt=dict(pass_all=True,managed_files=255,protected_predecessor_RAW_files=252,source253_actual_reexport=actual,source_HUD_input_sha256=PNG_SHA,canonical_inputs_unchanged=True,canonical_only_repeat=installed,all255_RAW_exact_on_repeat=installed,declared_additions=sorted(ADDITIONS),declared_overlays=['source-manifest.json'])
    (folder/'hud-fresh-raw-proof.json').write_bytes(json_bytes(receipt))
    if not getattr(args,'stage_only',False):
        from scripts.blitz_pipeline import install_outputs
        install_outputs(stage,package,tuple(names))
    result=dict(character='DrMundo',stage=str(stage),evidence=str(folder),installed=not getattr(args,'stage_only',False),files=255,native_clips=54,live_gameplay_verified=False)
    print(__import__('json').dumps(result,indent=2));return result
