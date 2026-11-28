"""Export the owned Zangief source using explicit native-compatible helpers.

Invoke inside scripts/heavy_resource.py; does not install dependencies.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor, derive_profile

PACKAGE=ROOT/'extra_characters/Zangief'
from scripts.zangief.signature_data import SLOTS
OUTPUTS=('main.bin','character.bin',*('animations/'+s+'.bin' for s in ('IDLE',*SLOTS)),'moves_data.asm','zangief.blend')


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def install(staged,package):
    if (package/'ground-kit-source.json').exists():
        raise ValueError('Owned ground-kit layer requires its canonical seventeen-Action routine export; never install an old nine-clip subset')
    report=json.loads((staged/'report.json').read_text())
    if set(report['files'])!=set(OUTPUTS):raise ValueError('Incomplete Zangief export set')
    for name,record in report['files'].items():
        path=staged/name
        if not path.is_file() or path.stat().st_size!=record['bytes'] or digest(path)!=record['sha256']:
            raise ValueError('Zangief export hash mismatch: '+name)
    originals={name:(package/name).read_bytes() if (package/name).is_file() else None for name in OUTPUTS}
    changed=[]
    temporary_files=[]
    try:
        for name in OUTPUTS:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            descriptor,temporary_name=tempfile.mkstemp(prefix=target.name+'.',suffix='.installing',dir=target.parent)
            temporary=Path(temporary_name);temporary_files.append(temporary)
            with os.fdopen(descriptor,'wb') as stream:stream.write((staged/name).read_bytes())
            os.replace(temporary,target);changed.append(name)
    except BaseException:
        for name in reversed(changed):
            target=package/name
            if originals[name] is None:target.unlink(missing_ok=True)
            else:target.write_bytes(originals[name])
        raise
    finally:
        for temporary in temporary_files:temporary.unlink(missing_ok=True)
    # Detailed packed poses stay in the ignored stage report; version only the
    # source/output identity and compact statistics alongside the native pair.
    manifest=dict(report,model={key:value for key,value in report.get('model',{}).items()
                                if key!='packed_triangles'})
    (package/'export-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return report


def export_current_ground_kit(args):
    """Read-only canonical reexport before any predecessor profile/req writes."""
    from scripts.zangief.ground_kit_contract import guard,inventory,record,encode,source_bindings,main_source,commands,manifest
    if args.author_signatures or args.source_candidate or args.geometry_evidence or args.create_if_missing:
        raise ValueError('Current owned ground-kit routine export uses only its canonical reviewed saved source')
    proof,_=guard(PACKAGE);before=inventory(PACKAGE)
    source=PACKAGE/'zangief.blend';source_hash=digest(source)
    _,native_main,native_model=read_donor(args.rom)
    run=ROOT/'artifacts/zangief/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_model)
    staged=run/'staged'
    command=[str(args.blender),'--background','--threads','2',str(source),'--python-exit-code','1',
             '--python',str(ROOT/'scripts/zangief/export_ground_kit.py'),'--','--donor-dir',str(donor),
             '--output',str(staged)]
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    with (run/'export.stdout.log').open('w') as out,(run/'export.stderr.log').open('w') as err:
        subprocess.run(command,cwd=ROOT,check=True,timeout=args.timeout,stdout=out,stderr=err,creationflags=flags)
    report=json.loads((staged/'report.json').read_bytes())
    if not report['pass_all'] or report['source_sha256']!=proof['source_sha256'] or report['native_clips']!=17:
        raise ValueError('Complete seventeen-clip current layer reexport required')
    for name,expected in report['files'].items():
        if record(name,(staged/name).read_bytes())!=expected or digest(staged/name)!=before[name]:
            raise ValueError('Current saved-source routine export changed matched native input: '+name)
    if digest(source)!=source_hash or inventory(PACKAGE)!=before:
        raise ValueError('Canonical routine export changed authored source or physical43')
    guard(PACKAGE)
    complete=run/'package';shutil.copytree(PACKAGE,complete)
    for name in report['files']:
        target=complete/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(staged/name,target)
    # Recreate the whole matched layer from canonical embedded provenance and
    # actual source outputs, rather than presenting the export subset as43.
    (complete/'ground-kit-source.json').write_bytes(encode(proof))
    (complete/'animation_sources.json').write_bytes(source_bindings(proof))
    (complete/'main.asm').write_bytes(main_source(proof))
    (complete/'tilt_data.asm').write_bytes(commands(proof))
    (complete/'export-manifest.json').write_bytes(encode(manifest(complete,proof)))
    guard(complete);matched=inventory(complete)
    if matched!=before or inventory(PACKAGE)!=before:
        raise ValueError('Complete canonical43 stage must reproduce every physical RAW input')
    stage_report=dict(pass_all=True,installed=False,routine_canonical_only=True,stage=str(complete),source_export=str(staged),
        source_sha256=source_hash,source_actions=17,native_clips=17,physical_inputs=43,
        all43_RAW_exact=True,source_reexport_report_sha256=digest(staged/'report.json'),
        source_proof_RAW_sha256=digest(complete/'ground-kit-source.json'),
        files={n:dict(sha256=h,bytes=(complete/n).stat().st_size)for n,h in matched.items()},live_gameplay_verified=False)
    (run/'complete-stage-report.json').write_bytes(encode(stage_report))
    print(json.dumps(dict(character='Zangief',source_blend_sha256=source_hash,logs=str(run),staged=str(complete),source_export=str(staged),
        canonical_inputs=43,source_actions=17,native_clips=17,all43_RAW_unchanged=True,
        installed=False,status='owned_ground_kit_canonical_reexport_exact_gameplay_unverified')))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    ap.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    ap.add_argument('--create-if-missing',action='store_true')
    ap.add_argument('--author-signatures',action='store_true',help='Add owned Actions to a fresh preserved source candidate')
    ap.add_argument('--source-candidate',type=Path,help='Export/install an already reviewed preserved candidate as a matched set')
    ap.add_argument('--geometry-evidence',type=Path,help='Explicit reviewed acquired-mesh candidate proof; requires --source-candidate')
    ap.add_argument('--stage-only',action='store_true',help='Export/audit a matched candidate without replacing installed source/resources')
    ap.add_argument('--timeout',type=int,default=600)
    args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run this pipeline through scripts/heavy_resource.py')
    if not args.blender.is_file():raise FileNotFoundError(args.blender)
    if (PACKAGE/'ground-kit-source.json').exists():
        export_current_ground_kit(args)
        return
    if args.geometry_evidence and not args.source_candidate:raise ValueError('Geometry evidence requires an explicit source candidate')
    resources,native_main,native_model=read_donor(args.rom)
    profile=derive_profile(resources,native_main,native_model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists() and json.loads(profile_path.read_text())!=profile:
        raise ValueError('Native profile changed; do not overwrite an authored skeleton')
    profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    for name in ('main','character'):
        lines=['${CHARACTER}' if file_id==0x14C else f'{file_id:04X} native donor resource'
               for file_id in resources[name]['dependencies']]
        content='\n'.join([*lines,'END OF REQ LIST'])+'\n'
        req=PACKAGE/f'{name}_reqlist.txt'
        if req.exists() and req.read_text()!=content:
            raise ValueError('Dependencies changed outside matched export: '+str(req))
        req.write_text(content)
    run=ROOT/'artifacts/zangief/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_model)
    if args.source_candidate and args.author_signatures:raise ValueError('Review or author one source candidate at a time')
    blend=args.source_candidate.resolve() if args.source_candidate else PACKAGE/'zangief.blend'
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    def step(name,command):
        with (run/f'{name}.stdout.log').open('w') as out,(run/f'{name}.stderr.log').open('w') as err:
            subprocess.run(command,cwd=ROOT,check=True,timeout=args.timeout,stdout=out,stderr=err,creationflags=flags)
    if not blend.exists():
        if not args.create_if_missing:raise FileNotFoundError('Create the source once with --create-if-missing')
        step('create',[str(args.blender),'--background','--threads','2','--python-exit-code','1',
                      '--python',str(ROOT/'scripts/zangief/create_source.py'),'--','--output',str(blend)])
    source_hash=digest(blend)
    if args.author_signatures:
        candidate=run/'zangief-signatures.blend'
        step('author',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                      '--python',str(ROOT/'scripts/zangief/author_signatures.py'),'--','--output',str(candidate),
                      '--evidence-dir',str(run/'authoring')])
        blend=candidate;source_hash=digest(blend)
    staged=run/'staged'
    export_command=[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                   '--python',str(ROOT/'scripts/zangief/export_package.py'),'--','--donor-dir',str(donor),
                   '--output-dir',str(staged)]
    if args.geometry_evidence:export_command.extend(('--geometry-evidence',str(args.geometry_evidence.resolve())))
    step('export',export_command)
    if digest(blend)!=source_hash:raise ValueError('Routine export changed authored source')
    if args.stage_only:
        report=json.loads((staged/'report.json').read_text())
        print(json.dumps(dict(character='Zangief',source_blend_sha256=source_hash,model_bytes=report['files']['character.bin']['bytes'],
            logs=str(run),staged=str(staged),installed=False,status='matched_candidate_staged_not_installed_gameplay_unverified')))
        return
    report=install(staged,PACKAGE)
    if not (PACKAGE/'portrait.png').is_file() or not (PACKAGE/'stock_icon_0.png').is_file():
        step('identity',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                        '--python',str(ROOT/'scripts/zangief/render_identity.py'),'--','--evidence-dir',str(run/'identity')])
    print(json.dumps(dict(character='Zangief',source_blend_sha256=source_hash,
                         model_bytes=report['files']['character.bin']['bytes'],logs=str(run),
                         status='export_passed_runtime_unverified',signature_spd_lariat='implemented_offline_runtime_unverified')))


if __name__=='__main__':main()
