"""Prepare/export Scorpion's own matched native baseline without dependencies."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile,chain
from scripts.blitz_pipeline import install_outputs
from scripts.scorpion.spear_lifecycle_update import RUNTIME_UPDATES

PACKAGE=ROOT/'extra_characters/Scorpion'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def install_specials(stage,package=PACKAGE):
    """Validate fresh bytes/references, atomically replace the full matched set."""
    from scripts.scorpion.verify_specials import verify
    stage=Path(stage).resolve();package=Path(package).resolve();verified=verify(stage,stage=True)
    report=json.loads((stage/'report.json').read_text());records={**report['files'],**report['reference_files']}
    if set(report['files'])!=set(verified['matched_outputs'])|{'source-manifest.json'} or set(report['reference_files'])!=set(verified['reference_files']):raise ValueError('Staged transaction inventory differs')
    targets={}
    for name,row in records.items():
        target=(package/name).resolve();source=(stage/name).resolve()
        if not target.is_relative_to(package) or not source.is_relative_to(stage):raise ValueError('Matched output leaves explicit package/stage scope')
        if not source.is_file() or sha(source)!=row['sha256'] or source.stat().st_size!=row['bytes']:raise ValueError('Fresh stage changed: '+name)
        targets[name]=target
    backups={n:p.read_bytes() if p.exists() else None for n,p in targets.items()}
    try:
        for name,target in targets.items():
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/name,target)
            if sha(target)!=records[name]['sha256']:raise ValueError('Copied matched file differs: '+name)
        verify(package)
    except BaseException:
        for name,target in targets.items():
            if backups[name] is None:
                if target.exists():target.unlink()
            else:target.write_bytes(backups[name])
        raise
    return report


def run(args):
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Invoke through heavy_resource.py')
    if (PACKAGE/'owned_idle_source.json').exists()or(PACKAGE/'private_idle_loop_source.json').exists():
        from scripts.scorpion.owned_idle_pipeline_v1 import run as run_owned62
        return run_owned62(args,PACKAGE)
    if (PACKAGE/'render_source/alpha-edge-profile.json').is_file():
        from scripts.ninja_alpha_edge import run_pipeline
        return run_pipeline(args,PACKAGE)
    if args.install_stage:
        report=install_specials(args.install_stage);print(json.dumps(dict(installed=True,source_sha256=report['source_sha256'],clips=report.get('total_native_clips',8),matched_files=len(report['files']),references=len(report['reference_files']))));return
    from scripts.scorpion.spear_damage_contract import corrected_manifest
    if (PACKAGE/'source-manifest.json').is_file() and corrected_manifest(json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))):
        from scripts.scorpion.spear_damage_pipeline import run as run_corrected_spear
        return run_corrected_spear(args,PACKAGE)
    if getattr(args,'entry_study',None)or getattr(args,'entry_capture',None)or(PACKAGE/'entrance-source.json').exists():
        from scripts.scorpion.export_entrance import export
        from scripts.scorpion.verify_specials import verify
        current=verify(PACKAGE);routine=current.get('own_grounded_entry',False);study=getattr(args,'entry_study',None);capture=getattr(args,'entry_capture',None)
        legacy=[getattr(args,n,None)for n in('icon_study','icon_capture','portrait_study','portrait_capture','menu_study','taunt_study','taunt_voice_proof','special_air_study','air_study','motion_study','dash_study','special_study','blend','grab_runtime','runtime_update_evidence')]
        if any(legacy)or getattr(args,'runtime_update',[])or(routine and(study is not None or capture is not None)):raise ValueError('Entry routine export uses canonical source only; no legacy/runtime overrides')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True);stage=run_dir/'package'
        report=export(PACKAGE,stage,study=study,capture=capture,blender=getattr(args,'blender','C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=58)));return
    if getattr(args,'icon_study',None)or getattr(args,'icon_capture',None)or(PACKAGE/'stock-hud-source.json').exists():
        from scripts.scorpion.export_icons import export
        from scripts.scorpion.verify_specials import verify
        current=verify(PACKAGE);routine=current.get('own_stock_hud_icons',False);study=getattr(args,'icon_study',None);capture=getattr(args,'icon_capture',None)
        legacy=[getattr(args,n,None)for n in('portrait_study','portrait_capture','menu_study','taunt_study','taunt_voice_proof','special_air_study','air_study','motion_study','dash_study','special_study','blend','grab_runtime','runtime_update_evidence')]
        if any(legacy)or getattr(args,'runtime_update',[])or(routine and(study is not None or capture is not None)):raise ValueError('Stock/HUD routine export uses canonical source only: PNGs and embedded proof; no overrides')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');stage=run_dir/'package';report=export(PACKAGE,stage,study=study,capture=capture)
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=56)));return
    if getattr(args,'portrait_study',None)or getattr(args,'portrait_capture',None)or(PACKAGE/'portrait-source.json').exists():
        from scripts.scorpion.export_portrait import export
        from scripts.scorpion.verify_specials import verify
        current=verify(PACKAGE);routine=current.get('own_source_portrait',False);study=getattr(args,'portrait_study',None);capture=getattr(args,'portrait_capture',None)
        legacy=[getattr(args,n,None)for n in('menu_study','taunt_study','taunt_voice_proof','special_air_study','air_study','motion_study','dash_study','special_study','blend','grab_runtime','runtime_update_evidence')]
        if any(legacy)or getattr(args,'runtime_update',[])or(routine and(study is not None or capture is not None)):raise ValueError('Portrait routine export uses canonical source only: PNG/proof; no source/runtime overrides')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');stage=run_dir/'package'
        report=export(PACKAGE,stage,study=study,capture=capture)
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=56)));return
    if getattr(args,'menu_study',None)or(PACKAGE/'menu-source.json').exists():
        from scripts.scorpion.verify_specials import verify
        from scripts.scorpion.menu_contract import collect_study,validate_proof
        current=verify(PACKAGE);study=(getattr(args,'menu_study',None)or PACKAGE).resolve();routine=current.get('own_menu_presentation',False)
        legacy=[getattr(args,n,None)for n in('taunt_study','taunt_voice_proof','special_air_study','air_study','motion_study','dash_study','special_study','blend','grab_runtime','runtime_update_evidence')]
        if any(legacy)or getattr(args,'runtime_update',[])or(routine and study!=PACKAGE.resolve()):raise ValueError('Menu routine export uses canonical source only; no legacy/runtime overrides')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True);stage=run_dir/'package'
        command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_menus.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        if not routine:
            proof=collect_study(PACKAGE,study);validate_proof(proof);path=run_dir/'host-collected-menu-proof.json';path.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');command+=['--proof',str(path)]
        with(run_dir/'blender.stdout.log').open('w',encoding='utf-8')as out,(run_dir/'blender.stderr.log').open('w',encoding='utf-8')as err:result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched menu export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text(encoding='utf-8'))
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=56)));return
    if getattr(args,'taunt_study',None)or(PACKAGE/'taunt-source.json').exists():
        from scripts.scorpion.verify_specials import verify
        from scripts.scorpion.taunt_contract import collect_study,validate_proof
        current=verify(PACKAGE);study=(getattr(args,'taunt_study',None)or PACKAGE).resolve();routine=current.get('own_taunt',False)
        legacy=[getattr(args,n,None)for n in('special_air_study','air_study','motion_study','dash_study','special_study','blend','grab_runtime','runtime_update_evidence')]
        voice=getattr(args,'taunt_voice_proof',None)
        if any(legacy)or getattr(args,'runtime_update',[])or(routine and(study!=PACKAGE.resolve()or voice)):raise ValueError('Taunt routine export uses canonical source only; no legacy/runtime overrides')
        if not routine and not voice:raise ValueError('First taunt stage requires accepted positive-handle voice proof')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True);stage=run_dir/'package'
        command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_taunt.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        if not routine:
            proof=collect_study(PACKAGE,study,voice);validate_proof(proof);path=run_dir/'host-collected-taunt-proof.json';path.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');command+=['--proof',str(path)]
        with(run_dir/'blender.stdout.log').open('w',encoding='utf-8')as out,(run_dir/'blender.stderr.log').open('w',encoding='utf-8')as err:result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched taunt export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text(encoding='utf-8'))
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=52)));return
    if getattr(args,'special_air_study',None)or(PACKAGE/'continuity-source.json').exists():
        from scripts.scorpion.verify_specials import verify
        from scripts.scorpion.special_air_contract import collect_study,validate_proof
        current=verify(PACKAGE);study=(getattr(args,'special_air_study',None)or PACKAGE).resolve();routine=current.get('own_special_air_continuity',False)
        legacy=[getattr(args,n,None)for n in('air_study','motion_study','dash_study','special_study','blend','grab_runtime','runtime_update_evidence')]
        if any(legacy)or getattr(args,'runtime_update',[])or(routine and study!=PACKAGE.resolve()):raise ValueError('Special-air routine export uses canonical source only; no legacy or runtime overrides')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True);stage=run_dir/'package'
        command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_special_air_continuity.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        if not routine:
            proof=collect_study(PACKAGE,study);validate_proof(proof);proof_path=run_dir/'host-collected-continuity-proof.json';proof_path.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');command+=['--proof',str(proof_path)]
        with(run_dir/'blender.stdout.log').open('w',encoding='utf-8')as out,(run_dir/'blender.stderr.log').open('w',encoding='utf-8')as err:result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched special-air continuity export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text(encoding='utf-8'))
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=51)));return
    if getattr(args,'air_study',None)or(PACKAGE/'air-source.json').exists():
        from scripts.scorpion.verify_specials import verify
        from scripts.scorpion.air_contract import collect_study,validate_proof
        current=verify(PACKAGE);study=(getattr(args,'air_study',None)or PACKAGE).resolve();routine=current.get('own_air_motions',False)
        legacy=[getattr(args,n,None)for n in('motion_study','dash_study','special_study','blend','grab_runtime')]
        if routine and(study!=PACKAGE.resolve()or any(v for v in legacy)or getattr(args,'runtime_update',[])):raise ValueError('Installed air routine export uses canonical source only')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True);stage=run_dir/'package'
        command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_air_motions.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        if not routine:
            proof=collect_study(PACKAGE,study);validate_proof(proof);proof_path=run_dir/'host-collected-air-proof.json';proof_path.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');command+=['--proof',str(proof_path)]
        with(run_dir/'blender.stdout.log').open('w',encoding='utf-8')as out,(run_dir/'blender.stderr.log').open('w',encoding='utf-8')as err:result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched air-motion export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text(encoding='utf-8'))
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=51)));return
    if args.motion_study or (PACKAGE/'motion-source.json').exists():
        from scripts.scorpion.verify_specials import verify
        current=verify(PACKAGE) # reject any protected mutation before Blender
        study=(args.motion_study or PACKAGE).resolve()
        if current.get('own_major_motions')and study!=PACKAGE.resolve():raise ValueError('Installed major-motion routine export uses canonical source only')
        run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True);stage=run_dir/'package'
        command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_motions.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        with (run_dir/'blender.stdout.log').open('w',encoding='utf-8')as out,(run_dir/'blender.stderr.log').open('w',encoding='utf-8')as err:result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched major-motion export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text(encoding='utf-8'))
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=41)));return
    if args.dash_study or (PACKAGE/'dash-source.json').exists():
        from scripts.scorpion.verify_specials import verify
        verify(PACKAGE) # reject canonical/draft mutation before Blender
        study=(args.dash_study or PACKAGE).resolve();run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True)
        stage=run_dir/'package';command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_dash.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        with (run_dir/'blender.stdout.log').open('w')as out,(run_dir/'blender.stderr.log').open('w')as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched dash export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text())
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=33)));return
    if args.special_study or (PACKAGE/'special-source.json').exists():
        study=(args.special_study or PACKAGE).resolve();run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');run_dir.mkdir(parents=True)
        stage=run_dir/'package';command=[str(args.blender),'--threads','2','--background','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/export_specials.py'),'--','--output-dir',str(stage),'--study-dir',str(study),'--rom',str(args.rom)]
        if args.blend:command+=['--blend',str(args.blend.resolve())]
        if args.grab_runtime:command+=['--grab-runtime',str(args.grab_runtime.resolve())]
        for name in args.runtime_update:command+=['--runtime-update',name]
        if args.runtime_update_evidence:command+=['--runtime-update-evidence',str(args.runtime_update_evidence.resolve())]
        with (run_dir/'blender.stdout.log').open('w') as out,(run_dir/'blender.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise RuntimeError('Matched special export failed; see '+str(run_dir))
        report=json.loads((stage/'report.json').read_text())
        if not args.stage_only:install_specials(stage)
        print(json.dumps(dict(stage=str(stage),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=report.get('total_native_clips',8))));return
    source=(args.blend or PACKAGE/'scorpion.blend').resolve()
    if not source.is_file():
        raise FileNotFoundError('Supply the saved authored actual-source scene')
    resources,main,model=read_donor(args.rom)
    profile=derive_profile(resources,main,model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists():
        if json.loads(profile_path.read_text())!=profile: raise ValueError('Native profile changed')
    else: profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run_dir/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    stage=run_dir/'package';stage.mkdir()
    command=[str(args.blender),'--threads','2','--background','--disable-autoexec',
             '--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/create_source.py'),'--',
             '--profile',str(profile_path),'--donor-dir',str(donor),'--output-dir',str(stage),
             '--blend',str(source)]
    with (run_dir/'blender.stdout.log').open('w') as out,(run_dir/'blender.stderr.log').open('w') as err:
        completed=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if completed.returncode: raise RuntimeError(f'Blender failed; logs: {run_dir}')
    report=json.loads((stage/'model-report.json').read_text())
    for name in ('main','character'):
        generated=(stage/f'{name}.bin').read_bytes()
        chain(generated,resources[name]['table_head']);chain(generated,resources[name]['resource_head'])
    if (stage/'character.bin').stat().st_size>256000: raise ValueError('Model exceeds 256000B working budget')
    # Re-exporting existing Actions must not silently alter this body-only pass.
    prior=json.loads((PACKAGE/'source-manifest.json').read_text())
    for name in report['animations']:
        if sha(stage/'animations'/f'{name}.bin')!=prior['animations'][name]['sha256']:
            raise ValueError('Actual-source replacement changed an authored spear animation')
    assets=args.source_assets.resolve() if args.source_assets else PACKAGE
    asset_files=tuple(str(p.relative_to(assets)).replace('\\','/') for folder in ('source/mk4','textures/mk4')
                      for p in sorted((assets/folder).rglob('*')) if p.is_file())+('model_sources.json',)
    for relative in asset_files:
        destination=stage/relative;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(assets/relative,destination)
    # Install the pair, lists, and source identity through the existing generic
    # rollback-safe installer, always supplying Scorpion's explicit destination.
    for name in ('main','character'):
        dependencies=['${CHARACTER}' if item==0x14c else f'{item:04X} native donor resource'
                      for item in resources[name]['dependencies']]
        (stage/f'{name}_reqlist.txt').write_text('\n'.join(dependencies+['END OF REQ LIST'])+'\n')
    manifest=dict(schema='scorpion-mk4-spear-source-export-v3',source=report['asset_origin'],
                  blend_sha256=sha(source),profile_sha256=sha(profile_path),
                  main_sha256=sha(stage/'main.bin'),character_sha256=sha(stage/'character.bin'),
                  donor_main_sha256=hashlib.sha256(main).hexdigest(),
                  donor_character_sha256=hashlib.sha256(model).hexdigest(),
                  triangles=report['triangles'],model_bytes=report['model_bytes'],
                  source_fit=report['source_fit'],textures=report['textures'],
                  source_assets={name:sha(stage/name) for name in asset_files},
                  custom_spear_implemented=True,live_gameplay_verified=False,
                  bindings_sha256=sha(PACKAGE/'animation_sources.json'),
                  animations={name:dict(sha256=sha(stage/'animations'/f'{name}.bin'),duration_ticks=value['duration_ticks'],markers=value['markers'])
                              for name,value in report['animations'].items()},
                  moves_sha256=sha(stage/'moves_data.asm'),projectile_data_sha256=sha(stage/'projectile_data.asm'),
                  runtime_sha256=sha(PACKAGE/'ScorpionSpear.asm'),config_sha256=sha(PACKAGE/'config.yaml'),
                  audio_sources_sha256=sha(PACKAGE/'audio_sources.json'),voice_sha256=sha(PACKAGE/'sounds/get_over_here.wav'))
    (stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected=('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','source-manifest.json',
              'moves_data.asm','projectile_data.asm','animations/NSP_GROUND.bin','animations/NSP_AIR.bin')+asset_files
    if args.install_source:
        shutil.copyfile(source,stage/'scorpion.blend');expected+=('scorpion.blend',)
    (stage/'report.json').write_text(json.dumps(dict(files={name:dict(
        sha256=sha(stage/name),bytes=(stage/name).stat().st_size) for name in expected}),indent=2)+'\n')
    install_outputs(stage,PACKAGE,expected)
    print(json.dumps(dict(**manifest,evidence=str(run_dir)),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    p.add_argument('--blend',type=Path)
    p.add_argument('--source-assets',type=Path,help='Explicit staged selected-source and native texture assets')
    p.add_argument('--install-source',action='store_true')
    p.add_argument('--dash-study',type=Path,help='Reviewed original dash source; installed routine export uses canonical33-clip set')
    p.add_argument('--motion-study',type=Path,help='Reviewed8-motion source first stage; installed routine uses canonical41-clip set only')
    p.add_argument('--air-study',type=Path,help='Reviewed10-air-motion first stage; installed routine uses canonical51-clip set only')
    p.add_argument('--special-air-study',type=Path,help='Reviewed two-special continuity first stage; installed routine uses canonical source only')
    p.add_argument('--taunt-study',type=Path,help='Reviewed finite taunt first stage; installed routine uses canonical52-clip source only')
    p.add_argument('--menu-study',type=Path,help='Reviewed four-menu first stage; installed routine uses canonical56-clip source only')
    p.add_argument('--portrait-study',type=Path,help='Accepted source/native/CSS portrait study for the first174-file image-only stage')
    p.add_argument('--portrait-capture',type=Path,help='Qualified166-check menu capture for the first portrait stage only')
    p.add_argument('--icon-study',type=Path,help='Accepted source/native stock/HUD art, exact temporary layout and draw prototype for first177 stage')
    p.add_argument('--icon-capture',type=Path,help='Qualified175-check portrait capture for the first stock/HUD stage only')
    p.add_argument('--entry-study',type=Path,help='Reviewed two-Action90/30 entry study; routine reexports canonical source')
    p.add_argument('--entry-capture',type=Path,help='Qualified184-check177-file stock/HUD predecessor for first entry stage')
    p.add_argument('--taunt-voice-proof',type=Path,help='Accepted positive voice-handle preflight for first taunt stage only')
    p.add_argument('--special-study',type=Path,help='Reviewed fresh source/motion metadata for complete special staging')
    p.add_argument('--grab-runtime',type=Path,help='Explicit reviewed first-stage grab draft; default routine export reads canonical runtime')
    p.add_argument('--stage-only',action='store_true')
    p.add_argument('--install-stage',type=Path,help='Validate and atomically install a complete pre-reviewed special stage')
    p.add_argument('--runtime-update',action='append',choices=RUNTIME_UPDATES,default=[])
    p.add_argument('--runtime-update-evidence',type=Path)
    run(p.parse_args())
