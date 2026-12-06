"""Author/export one Dr. Mundo matched signature set under the existing lease."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile
from scripts.blitz_pipeline import install_outputs
from scripts.drmundo.signature_data import SLOTS,artifact_digest
PACKAGE=ROOT/'extra_characters/DrMundo'


def canonical_air_request(package,args,current_manifest=None):
    """Installed air exports use only their validated, embedded source contract."""
    current=current_manifest if current_manifest is not None else json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if current.get('own_original_arrival'):
        from scripts.drmundo.arrival_package_v1 import canonical_request
        canonical_request(package,args)
        return
    if current.get('own_menu_acting'):
        from scripts.drmundo.menu_contract import canonical_request
        canonical_request(package,args)
        return
    if current.get('own_taunt'):
        from scripts.drmundo.taunt_contract import canonical_request
        canonical_request(package,args,current)
        return
    if not current.get('own_air_motions'):return
    from scripts.drmundo.air_stage import outer_guard
    outer_guard(package,current)
    overrides=('create','source_blend','author_signatures','refine_bonesaw','runtime_reference','grab_runtime','motion_audit','air_evidence')
    supplied=[name for name in overrides if getattr(args,name,None)]
    if supplied:raise ValueError('Installed air export is canonical-only; external authoring/qualification overrides are prohibited: '+', '.join(supplied))


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Run through scripts/heavy_resource.py')
    current_manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
    if current_manifest.get('own_original_arrival') or getattr(args,'arrival_study',None) or getattr(args,'arrival_native_proof',None):
        from scripts.drmundo.export_arrival_v3 import run as arrival_run
        return arrival_run(args,PACKAGE)
    if current_manifest.get('own_menu_acting') or getattr(args,'menu_study',None) or getattr(args,'menu_native_proof',None):
        from scripts.drmundo.export_menus import run as menus_run
        return menus_run(args,PACKAGE)
    if current_manifest.get('own_source_hud') or getattr(args,'hud_evidence',None) or getattr(args,'hud_input',None):
        from scripts.drmundo.export_hud import run as hud_run
        return hud_run(args,PACKAGE)
    if current_manifest.get('own_taunt') or getattr(args,'taunt_evidence',None):
        from scripts.drmundo.export_taunt import run as taunt_run
        return taunt_run(args,PACKAGE)
    canonical_air_request(PACKAGE,args,current_manifest) # Reject mutation/overrides before donor extraction or Blender.
    if current_manifest.get('own_recovery'):
        from scripts.drmundo.runtime_ledger import select
        select(PACKAGE,getattr(args,'runtime_reference',None)) # fail before Blender on unreviewed code mutation
    resources,main,model=read_donor(args.rom)
    from scripts.drmundo.classic_bundle import validated_profile,refresh_classic_stage
    profile=validated_profile(derive_profile(resources,main,model))
    folder=ROOT/'artifacts/drmundo/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=folder/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    def step(name,command):
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,creationflags=flags,timeout=600)
        if result.returncode:raise RuntimeError(f'DrMundo {name} failed; see {folder}')
    canonical=PACKAGE/'drmundo.blend'
    selected=getattr(args,'source_blend',None)
    source=selected.resolve() if selected else canonical
    if not source.is_file():raise FileNotFoundError(source)
    refine=getattr(args,'refine_bonesaw',False)
    if sum(bool(v) for v in (refine,args.author_signatures,selected))>1:
        raise ValueError('Choose one reviewed source, authoring, or throw refinement')
    if args.author_signatures or refine:
        candidate=folder/'drmundo-signatures.blend'
        author='refine_bonesaw.py' if refine else 'author_signatures.py'
        step('author',[str(args.blender),'--background','--threads','2','--disable-autoexec',str(source),'--python-exit-code','1',
                       '--python',str(ROOT/'scripts/drmundo'/author),'--','--output',str(candidate),
                       '--evidence-dir',str(folder/'authoring')])
        source=candidate
    before=hashlib.sha256(source.read_bytes()).hexdigest();stage=folder/'package'
    step('export',[str(args.blender),'--background','--threads','2','--disable-autoexec',str(source),'--python-exit-code','1',
                   '--python',str(ROOT/'scripts/drmundo/export_signatures.py'),'--','--donor',str(donor),'--output',str(stage),
                   *(['--runtime-reference',str(args.runtime_reference.resolve())]if getattr(args,'runtime_reference',None)else []),
                   *(['--grab-runtime',str(args.grab_runtime.resolve())]if getattr(args,'grab_runtime',None)else []),
                   *(['--air-evidence',str(args.air_evidence.resolve())]if getattr(args,'air_evidence',None)else []),
                   *(['--motion-audit',str(args.motion_audit.resolve())]if getattr(args,'motion_audit',None)else [])])
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Routine export changed source')
    expected=('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','source-manifest.json',
              'drmundo.blend','moves_data.asm','bonesaw.bin',*('animations/'+s+'.bin' for s in ('IDLE',*SLOTS)))
    report=json.loads((stage/'report.json').read_text())
    if 'cleaver_visual.asm' in report['files']:expected+=('cleaver_visual.asm',)
    if (PACKAGE/'classic-integration.json').exists():
        # Reapply the reviewed matched shield/coverage/bank resources after a
        # routine model/owned-animation export. Never revert them to the donor.
        expected=refresh_classic_stage(stage,PACKAGE)
        report=json.loads((stage/'report.json').read_text())
    if report.get('own_recovery'):
        from scripts.drmundo.recovery_stage import finalize
        expected=finalize(stage);report=json.loads((stage/'report.json').read_text())
    if set(report['files'])!=set(expected):raise ValueError('Signature set is incomplete')
    if report.get('own_major_motions'):
        from scripts.drmundo.motion_stage import check_fresh_raw
        raw_proof=check_fresh_raw(stage,PACKAGE,report)
        (folder/'motion-fresh-raw-proof.json').write_text(json.dumps(raw_proof,indent=2)+'\n',encoding='utf-8')
    if report.get('own_air_motions'):
        from scripts.drmundo.air_stage import check_fresh_raw
        raw_proof=check_fresh_raw(stage,PACKAGE,report)
        (folder/'air-fresh-raw-proof.json').write_text(json.dumps(raw_proof,indent=2)+'\n',encoding='utf-8')
    if refine:
        for name in expected:
            if name in ('drmundo.blend','source-manifest.json','animations/BONESAW_GROUND.bin','animations/BONESAW_AIR.bin'):continue
            # Generated text hashes normalize Git's line endings.
            if artifact_digest(name,(stage/name).read_bytes())!=artifact_digest(name,(PACKAGE/name).read_bytes()):
                raise ValueError('Throw refinement changed unrelated resource: '+name)
    if selected:
        manifest=json.loads((stage/'source-manifest.json').read_text())
        if manifest.get('source_variant')!='classic-11.11':raise ValueError('Reviewed replacement must identify classic source')
        # Geometry/prop may change; all installed motion and move timing must
        # remain exactly the latest refined set, including both ground/air throws.
        preserved=('moves_data.asm',*('animations/'+s+'.bin' for s in ('IDLE',*SLOTS)))
        for name in preserved:
            if artifact_digest(name,(stage/name).read_bytes())!=artifact_digest(name,(PACKAGE/name).read_bytes()):
                raise ValueError('Classic visual replacement changed installed motion/mechanics: '+name)
    if not getattr(args,'stage_only',False):install_outputs(stage,PACKAGE,expected)
    print(json.dumps(dict(character='DrMundo',status='signatures_exported_gameplay_unverified',evidence=str(folder),
                         source_sha256=before,model_sha256=report['character_sha256'],stage=str(stage),installed=not getattr(args,'stage_only',False)),indent=2))
