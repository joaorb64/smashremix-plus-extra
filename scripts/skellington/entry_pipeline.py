"""Strict staged Skellington entry set; no automatic install from stage().

Re-exports the unchanged original fighter and the separate saved entry source,
then adds the reviewed owned runtime and explicit File6/dependency/preload
bindings. All original model/animation bytes must stay exact. No shared patch.
"""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts import skellington_pipeline as legacy
from scripts.skellington_humanoid.bindings import OUTPUTS as BASE_OUTPUTS
from scripts.skellington_humanoid.profile import load_profile,read_donor,derive_profile
from scripts.skellington.native_motion import stage_native_support
from scripts.skellington.entry_source_contract import verify_profile

PACKAGE=ROOT/'extra_characters/Skellington'
EXTRAS=('animations/ENTRY_HILL.bin','entry_hill.bin','entry_hill.blend','entry_sources.json','SkellingtonEntry.asm','main.asm','config.yaml','main_reqlist.txt','entry_resource.json','entry_source_export.json')
MANAGED=(*BASE_OUTPUTS,*EXTRAS)
TEXT={'.asm','.json','.yaml','.yml','.txt'}


def digest(data):return hashlib.sha256(data).hexdigest()
def identity(path):
    data=path.read_bytes();normalized=data.replace(b'\r\n',b'\n')if path.suffix.lower()in TEXT else data
    return dict(bytes=len(data),sha256=digest(data),content_sha256=digest(normalized))
def same_content(path,record):return path.is_file()and identity(path)['content_sha256']==record['content_sha256']


def safe_relative(name):
    p=Path(name)
    if p.is_absolute()or'..'in p.parts or str(p)in ('','.'):raise ValueError('Unsafe staged package path')
    return p


def bindings(main,config,requests):
    original=main
    include='include "./SkellingtonEntry.asm"'
    if include not in main:
        anchor='include "./SkellingtonPresentation.asm"'
        if main.count(anchor)!=1:raise ValueError('Current owned include anchor differs')
        main=main.replace(anchor,anchor+'\n'+include)
    main=main.replace('dw SkellingtonSpecial.initial_script_','dw SkellingtonEntry.initial_script_')
    main=main.replace('dw 0x8013DD68','dw SkellingtonEntry.entry_begin_')
    for action in ('0xE0','0xE1'):
        old=f'Character.edit_action_parameters(SKELLINGTON, {action}, File.SKELLINGTON_ANIM_ENTRY,'
        new=f'Character.edit_action_parameters(SKELLINGTON, {action}, File.SKELLINGTON_ANIM_ENTRY_HILL,'
        if main.count(old)+main.count(new)!=1:raise ValueError('Expected one native appear binding per action')
        main=main.replace(old,new)
    if 'Character.edit_menu_action_parameters(SKELLINGTON, 0xA, File.SKELLINGTON_ANIM_ENTRY,'not in main:raise ValueError('Original menu ENTRY binding must remain intact')
    before=yaml.safe_load(config);desired=['entry_hill','0008','3FFFC']
    if before['files'][0]!=desired:
        if before['files']!=['0x0','0x15E','0x14D','0x0']:raise ValueError('File6 is occupied or native misc slots differ')
        config=config.replace('files: ["0x0", "0x15E", "0x14D", "0x0"]','files: [["entry_hill", "0008", "3FFFC"], "0x15E", "0x14D", "0x0"]')
    if 'entry_hill'not in before.get('tag_team_preloads',[]):
        if before.get('tag_team_preloads')!=['0x14D','0x15E']:raise ValueError('Expected current explicit preload set')
        config=config.replace('tag_team_preloads: ["0x14D", "0x15E"]','tag_team_preloads: ["0x14D", "0x15E", "entry_hill"]')
    if before.get('extend_main_reqlist',0)==0:config+='\n# One real external dependency makes the separate entry hill resident.\nextend_main_reqlist: 1\n'
    elif before['extend_main_reqlist']!=1:raise ValueError('Unexpected existing dependency extension')
    if '${FILE_6}'not in requests:
        if requests.count('END OF REQ LIST')!=1:raise ValueError('Expected native main dependency terminator')
        requests=requests.replace('END OF REQ LIST','${FILE_6}\nEND OF REQ LIST')
    if requests.count('${FILE_6}')!=1:raise ValueError('File6 dependency is duplicated')
    after=yaml.safe_load(config);expected=dict(before);expected['files']=[desired,*before['files'][1:]];expected['tag_team_preloads']=['0x14D','0x15E','entry_hill'];expected['extend_main_reqlist']=1
    if after!=expected:raise ValueError('Entry configuration changed unrelated fields')
    return main,config,requests


def child(command,folder,label,timeout):
    (folder/(label+'.command.json')).write_text(json.dumps(command,indent=2)+'\n')
    with (folder/(label+'.stdout.log')).open('w',encoding='utf-8')as out,(folder/(label+'.stderr.log')).open('w',encoding='utf-8')as err:
        result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=timeout,creationflags=legacy.NO_WINDOW)
    if result.returncode:raise RuntimeError(f'{label} failed with exit{result.returncode}; preserve {folder}')


def verify_stage(folder,package=None):
    report=json.loads((folder/'report.json').read_text())
    if report.get('schema')!='skellington-matched-entry-stage-v1'or set(report.get('files',{}))!=set(MANAGED):raise ValueError('Incomplete matched entry output set')
    for name,record in {**report['files'],**report['references']}.items():
        path=folder/safe_relative(name)
        if identity(path)!=record:raise ValueError('Fresh staged bytes differ: '+name)
    if set(report['files'])&set(report['references']):raise ValueError('Reference/output closure overlaps')
    if package:
        for name,record in report['canonical_inputs'].items():
            if not same_content(package/safe_relative(name),record):raise ValueError('Canonical source changed since stage: '+name)
    actor=(folder/'animations/ENTRY_HILL.bin').read_bytes();prop=(folder/'entry_hill.bin').read_bytes()
    if len(actor)!=10304 or digest(actor)!='71b69f295c5b4d9f8ec852b5757c30ddff72ad71143aed845b0fc9738b9b414a' or len(prop)!=251216 or digest(prop)!='64d5054ee973afbadbac0c9362f96a12534af81cc6de127361b4049e4c2a4398':raise ValueError('Selected actor/prop no longer matches qualified native geometry')
    sources=json.loads((folder/'entry_sources.json').read_text())
    if digest((folder/'entry_hill.blend').read_bytes())!=sources['source_sha256']or digest((folder/'skellington.blend').read_bytes())!=sources['original_source_sha256']:raise ValueError('Original/secondary scene mismatch')
    verify_profile(folder/'profile.json',sources)
    text=(folder/'main.asm').read_text();config=(folder/'config.yaml').read_text();req=(folder/'main_reqlist.txt').read_text()
    if bindings(text,config,req)!=(text,config,req):raise ValueError('Staged entry bindings are incomplete')
    return report


def stage(a,*,quiet=False):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator must use existing shared resource lease')
    package=a.package.resolve();source_dir=(a.source_dir or package).resolve();runtime=(a.runtime or package/'SkellingtonEntry.asm').resolve();run=a.output_dir.resolve()
    if run.exists():raise FileExistsError('Use a fresh matched-stage folder')
    required=(package/'skellington.blend',package/'profile.json',source_dir/'entry_hill.blend',source_dir/'entry_sources.json',runtime,a.rom)
    if any(not p.is_file()for p in required):raise FileNotFoundError('Matched entry stage has a missing explicit source/runtime input')
    inputs={p.relative_to(package).as_posix():identity(p)for p in package.rglob('*')if p.is_file()and p.name!='ENTRANCE_STUDY.md'and p.suffix not in ('.blend1','.blend2')}
    run.mkdir(parents=True);candidate=run/'package';candidate.mkdir();donor=run/'donor';donor.mkdir();native=run/'entry-export'
    profile=load_profile(package/'profile.json');resources,main,model=read_donor(a.rom)
    if profile!=derive_profile(resources,main,model):raise ValueError('Original native profile contract differs')
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model);stage_native_support(a.rom,donor)
    blender,version=legacy.find_blender(a.blender)
    child([str(blender),'-b','-t','2','--disable-autoexec',str(package/'skellington.blend'),'--python-exit-code','1','--python',str(ROOT/'scripts/skellington_humanoid/export_package.py'),'--','--profile',str(package/'profile.json'),'--donor-dir',str(donor),'--output-dir',str(candidate)],run,'original-fighter-export',a.timeout_seconds)
    original_report=json.loads((candidate/'report.json').read_text())
    for name in BASE_OUTPUTS:
        if not same_content(candidate/name,identity(package/name)):raise ValueError('Original matched fighter output changed: '+name)
    for name in ('entry_hill.blend','entry_sources.json'):shutil.copyfile(source_dir/name,candidate/name)
    child([str(blender),'-b','-t','2','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/skellington/export_saved_entry.py'),'--','--contract',str(candidate/'entry_sources.json'),'--profile',str(package/'profile.json'),'--output-dir',str(native)],run,'secondary-entry-export',a.timeout_seconds)
    shutil.copyfile(native/'animations/ENTRY_HILL.bin',candidate/'animations/ENTRY_HILL.bin');shutil.copyfile(native/'entry_hill.bin',candidate/'entry_hill.bin')
    shutil.copyfile(native/'entry-hill-report.json',candidate/'entry_resource.json');shutil.copyfile(native/'source-export.json',candidate/'entry_source_export.json');shutil.copyfile(runtime,candidate/'SkellingtonEntry.asm')
    main_text,config,requests=bindings((package/'main.asm').read_text(),(package/'config.yaml').read_text(),(package/'main_reqlist.txt').read_text())
    for name,value in (('main.asm',main_text),('config.yaml',config),('main_reqlist.txt',requests)):(candidate/name).write_text(value)
    references={}
    for name,record in inputs.items():
        if name in MANAGED:continue
        destination=candidate/safe_relative(name);destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,destination);references[name]=identity(destination)
    for name,record in inputs.items():
        if identity(package/name)!=record:raise ValueError('Canonical source mutated during staging: '+name)
    result=dict(schema='skellington-matched-entry-stage-v1',installed=False,original_fighter_outputs_preserved=len(BASE_OUTPUTS),original_actions_preserved=65,blender_version=version,
        files={name:identity(candidate/name)for name in MANAGED},references=references,canonical_inputs=inputs,original_export_report=original_report,
        animations={**original_report['animations'],'ENTRY_HILL':json.loads((candidate/'entry_source_export.json').read_text())['body']},model=original_report['model'],
        battle_only_E0_E1=True,original_menu_ENTRY_retained=True,explicit_owned_File6_and_preload=True,processed_main_dependency_extension_bytes=4,
        original_body_profile_scene_retained=True,stage_runtime_sha256=identity(candidate/'SkellingtonEntry.asm')['content_sha256'],
        pending=['Actual native resource load/heap capacity/initializer capture','Strict reviewed installation and scoped build','Manual GPU/camera/game-start acceptance'])
    (candidate/'report.json').write_text(json.dumps(result,indent=2)+'\n');verify_stage(candidate,package)
    if not quiet:print(json.dumps(dict(stage=str(candidate),managed=len(MANAGED),references=len(references),original_outputs_exact=len(BASE_OUTPUTS),installed=False)))
    return candidate


def install(candidate,package=PACKAGE):
    """Use the existing package transaction after full closure/source checks."""
    candidate=candidate.resolve();package=package.resolve();report=verify_stage(candidate,package)
    backup=candidate.parent/'baseline-package'
    if backup.exists():raise FileExistsError('Keep the exact first baseline backup; use a new stage for another install')
    backup.mkdir()
    for name,record in report['canonical_inputs'].items():
        source=package/safe_relative(name);destination=backup/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination)
        if identity(destination)!=identity(source):raise ValueError('Preserved baseline backup differs: '+name)
    (candidate.parent/'baseline-inventory.json').write_text(json.dumps(report['canonical_inputs'],indent=2)+'\n')
    result=legacy.install_outputs(candidate,package,outputs=MANAGED)
    for name,record in report['files'].items():
        if identity(package/name)!=record:raise ValueError('Installed matched entry differs: '+name)
    metadata=dict(stage=str(candidate.parent),export_manifest=str(candidate.parent/'export.json'),installed_outputs=len(result),baseline_backup=str(backup),status='matched_entry_installed_native_unqualified')
    (candidate.parent/'export.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return metadata


def routine_export(args):
    if args.action is not None:raise ValueError('A diagnostic override cannot replace the selected matched entry; use a separate diagnostic package')
    if args.blend.resolve()!=(PACKAGE/'skellington.blend').resolve():raise ValueError('The matched entry requires its original fighter scene plus the declared secondary source')
    exports=ROOT/'artifacts/skellington/exports';exports.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix='entry-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-'),dir=exports));run.rmdir()
    a=argparse.Namespace(package=PACKAGE,source_dir=PACKAGE,runtime=PACKAGE/'SkellingtonEntry.asm',rom=args.rom.resolve(),blender=args.blender,output_dir=run,timeout_seconds=args.timeout_seconds)
    candidate=stage(a,quiet=True);result=install(candidate,PACKAGE)
    metadata={**result,'stage':str(run),'export_manifest':str(run/'export.json'),'status':'export_passed_runtime_not_tested','matched_entry':True}
    metadata['status']='export_passed_runtime_not_tested';(run/'export.json').write_text(json.dumps(metadata,indent=2)+'\n');return metadata


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,default=PACKAGE);p.add_argument('--source-dir',type=Path);p.add_argument('--runtime',type=Path)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');p.add_argument('--blender');p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--timeout-seconds',type=int,default=300)
    a=p.parse_args()
    try:stage(a)
    except BaseException:
        import traceback
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
