"""Scoped source-authoritative54→62 kit stage/routine export, no new lease.

First stage requires the exact reviewed source and actual native proof pins.
Installed routine exports read only canonical embedded records, never ignored
historical paths. Actual model/ball/all12 clips are exported in Blender; the
host assembles the exact layer and enforces every protected physical input.
"""
import json,os,shutil,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.kit_contract import (PROOF_PINS,SOURCE,OVERLAYS,ADDITIONS,sha,digest,encode,inventory,validate_proofs,expected_new_files,manifest_value,guard,select_source)
from scripts.blitz_humanoid.profile import read_donor,derive_profile
from scripts.blitz_pipeline import install_outputs

PACKAGE=ROOT/'extra_characters/Rodman'

def first_records(study,native):
    study=Path(study).resolve();native=Path(native).resolve()
    base=ROOT/'artifacts/rodman/kit-20261127';capture=ROOT/'artifacts/rodman/builds/20261126-194626-566700'
    paths=dict(author=study/'authoring.json',audit=study/'audit-v1/source-native-kit-audit.json',visual=study/'root-full-visual-review-v1.json',timing=study/'encoded-v1/encoding.json',reference=base/'reference-v1/reference.json',qualified_build=capture/'build.json',qualified_boot=capture/'verification.json',native_prospective=native)
    raw={n:p.read_bytes()for n,p in paths.items()}
    if any(PROOF_PINS[n]is None or digest(b)!=PROOF_PINS[n]for n,b in raw.items()):raise ValueError('First stage requires every exact reviewed proof, including the completed prospective native gate')
    author=json.loads(raw['author'].decode('utf-8'));baseline=author['canonical54_RAW']
    if inventory(PACKAGE)!=baseline:raise ValueError('First kit stage changed protected qualified input54 RAW baseline')
    source=study/'rodman-kit.blend'
    if sha(source)!=SOURCE:raise ValueError('Explicit first-stage saved source changed')
    records=dict(schema='rodman-original-physical-kit-source-v1',baseline54_RAW=baseline,old_manifest_RAW=(PACKAGE/'source-manifest.json').read_bytes().decode('utf-8'),old_main_asm_RAW=(PACKAGE/'main.asm').read_bytes().decode('utf-8'),old_bindings_RAW=(PACKAGE/'animation_sources.json').read_bytes().decode('utf-8'),proofs={n:b.decode('utf-8')for n,b in raw.items()})
    validate_proofs(records)
    return source,records

def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required; do not nest wrappers')
    study=getattr(args,'kit_study',None);native=getattr(args,'kit_native_proof',None)
    current=json.loads((PACKAGE/'source-manifest.json').read_bytes().decode('utf-8'))
    routine=bool(current.get('own_physical_kit'))
    if getattr(args,'create',False)or getattr(args,'author_signatures',False):raise ValueError('Kit export preserves existing saved source; create/old-author flags are not accepted')
    if routine:
        if native is not None:raise ValueError('Installed Rodman kit rejects external proof override before export')
        source,records=select_source(PACKAGE,study)
    else:
        if study is None or native is None or not getattr(args,'stage_only',False):raise ValueError('First kit export requires explicit reviewed study/native proof and --stage-only')
        source,records=first_records(study,native)
    # All external-override rejection and canonical RAW guards precede donor,
    # Blender or subprocess work. The profile is read/compared, never rewritten.
    before=inventory(PACKAGE);source_before=sha(source)
    resources,main,model=read_donor(args.rom);profile=derive_profile(resources,main,model)
    if json.loads((PACKAGE/'profile.json').read_bytes().decode('utf-8'))!=profile:raise ValueError('Preserve actual Rodman native26 profile')
    if not Path(args.blender).is_file():raise FileNotFoundError(args.blender)
    folder=ROOT/'artifacts/rodman/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    donor=folder/'donor';donor.mkdir();(donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    export=folder/'actual-source-export';proof=folder/'author-proof.json';proof.write_bytes(records['proofs']['author'].encode('utf-8'))
    argv=[str(args.blender),'--background','--threads','2','--disable-autoexec',str(source),'--python-exit-code','1','--python',str(ROOT/'scripts/rodman/export_kit_source.py'),'--','--donor',str(donor),'--output',str(export),'--author-proof',str(proof)]
    with (folder/'source-export.stdout.log').open('w',encoding='utf-8')as stdout,(folder/'source-export.stderr.log').open('w',encoding='utf-8')as stderr:
        completed=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if completed.returncode:raise RuntimeError('Actual Rodman kit source export failed; preserve '+str(folder))
    result=json.loads((export/'kit-reexport.json').read_text(encoding='utf-8'))
    if not result['pass_all']or result['source_sha256']!=SOURCE or not result['source_not_saved']or result['actual_source_Action_count']!=13 or(result['actual_old_clip_reexports'],result['actual_new_clip_reexports'])!=(7,5):raise ValueError('Actual source-authoritative complete13/12 reexport proof incomplete')
    if inventory(PACKAGE)!=before or sha(source)!=source_before:raise ValueError('Read-only source export changed canonical input/source')
    stage=folder/'package';shutil.copytree(PACKAGE,stage)
    # Compare the model/ball/main/all seven old source clips to the qualified
    # RAW predecessor. Keep current original text/config/assets byte-for-byte.
    baseline=records['baseline54_RAW']
    for name in('main.bin','character.bin','basketball.bin',*('animations/'+s+'.bin'for s in json.loads(records['old_manifest_RAW'])['animations'])):
        if sha(export/name)!=baseline[name]:raise ValueError('Actual source reexport changed protected qualified input RAW: '+name)
        shutil.copyfile(export/name,stage/name)
    shutil.copyfile(source,stage/'rodman.blend')
    for name,payload in expected_new_files(records).items():
        target=stage/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
    for slot in result['new_animations']:shutil.copyfile(export/'animations'/(slot+'.bin'),stage/'animations'/(slot+'.bin'))
    (stage/'source-manifest.json').write_bytes(encode(manifest_value(records)))
    guard(stage);actual=inventory(stage)
    if len(actual)!=62 or set(actual)!=set(baseline)|ADDITIONS:raise ValueError('Actual matched62 stage inventory incomplete')
    if routine and actual!=before:raise ValueError('Canonical-only kit repeat differs RAW from installed matched62')
    if inventory(PACKAGE)!=before:raise ValueError('Stage construction changed canonical inputs')
    report=dict(pass_all=True,character='Rodman',schema='rodman-kit-stage-v1',installed=False,stage_only=bool(getattr(args,'stage_only',False)),routine_canonical_only=routine,source_authority=str(source),source_sha256=sha(source),actual_source_Action_count=13,owned_clips=12,all50_predecessor_physical_RAW_preserved=True,old7_actual_reexports_RAW_exact=True,actual_model_ball_reexport_RAW_exact=True,declared_overlays=sorted(OVERLAYS),declared_additions=sorted(ADDITIONS),source_reexport_proof_sha256=sha(export/'kit-reexport.json'),files={n:dict(sha256=h,bytes=(stage/n).stat().st_size)for n,h in actual.items()},live_gameplay_verified=False)
    (folder/'stage-report.json').write_bytes(encode(report))
    if not getattr(args,'stage_only',False):
        install_ready=folder/'atomic-install-inputs';shutil.copytree(stage,install_ready);(install_ready/'report.json').write_bytes(encode(report))
        install_outputs(install_ready,PACKAGE,tuple(actual));guard(PACKAGE)
        if inventory(PACKAGE)!=actual:raise ValueError('Installed62 kit differs from verified source stage')
        report['installed']=True;(folder/'stage-report.json').write_bytes(encode(report))
    print(json.dumps(dict(pass_all=True,stage=str(stage),stage_report=str(folder/'stage-report.json'),physical_files=len(actual),owned_clips=12,source_reexported=True,routine_canonical_only=routine,installed=report['installed'])),flush=True)
    return report
