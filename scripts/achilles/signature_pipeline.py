"""Read-only saved-source export and strict matched install under shared lease."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile,chain
from scripts.blitz_pipeline import install_outputs
from scripts.achilles.signature_data import SLOTS,BASELINE_MODEL_SHA256,artifact_digest
from scripts.achilles.attack_data import ATTACKS
from scripts.achilles.combat_data import COMBAT
from scripts.achilles.recovery_data import RECOVERY
from scripts.achilles.identity_data import IDENTITY
PACKAGE=ROOT/'extra_characters/Achilles'
EXPECTED=('main.bin','character.bin','achilles.blend','moves_data.asm','animation_sources.json',
    'main_reqlist.txt','character_reqlist.txt','source-manifest.json',*('animations/'+s+'.bin' for s in SLOTS))


def expected_files(manifest):
    expected=(*EXPECTED,'attacks_data.asm',*('animations/'+s+'.bin' for s in ATTACKS)) if manifest.get('own_spear_normals') else EXPECTED
    expected=(*expected,'combat_data.asm',*('animations/'+s+'.bin' for s in COMBAT)) if manifest.get('own_spear_combat') else expected
    expected=(*expected,'recovery_data.asm',*('animations/'+s+'.bin' for s in RECOVERY)) if manifest.get('own_recovery_throws') else expected
    return (*expected,'main.asm','AchillesIdentity.asm',*('animations/'+s+'.bin' for s in IDENTITY)) if manifest.get('own_quiet_identity') else expected


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(stage):
    stage=Path(stage);report=json.loads((stage/'report.json').read_text());manifest=json.loads((stage/'source-manifest.json').read_text())
    expected=expected_files(manifest)
    if set(report['files'])!=set(expected):raise ValueError('Incomplete Achilles signature export')
    if manifest['schema']!=('achilles-quiet-identity-source-export-v6' if manifest.get('own_quiet_identity') else 'achilles-recovery-throws-source-export-v5' if manifest.get('own_recovery_throws') else 'achilles-combat-source-export-v4' if manifest.get('own_spear_combat') else 'achilles-signature-attacks-source-export-v3' if manifest.get('own_spear_normals') else 'achilles-signature-source-export-v2'):raise ValueError('Unrecognized Achilles stage schema')
    for name in expected:
        data=(stage/name).read_bytes();entry=report['files'][name]
        if len(data)!=entry['bytes'] or hashlib.sha256(data).hexdigest()!=entry['sha256']:raise ValueError('Staged file changed: '+name)
        if name!='source-manifest.json' and artifact_digest(name,data)!=manifest['generated_files'][name]:raise ValueError('Manifest file mismatch: '+name)
    if sha(PACKAGE/'profile.json')!=manifest['profile_sha256']:raise ValueError('Native profile changed after stage')
    if sha(stage/'character.bin')!=BASELINE_MODEL_SHA256 or manifest['original_baseline_model_exact'] is not True:raise ValueError('Original acquired actor/props changed')
    if sha(stage/'achilles.blend')!=manifest['blend_sha256']:raise ValueError('Staged source differs')
    expected_slots=set(SLOTS)|(set(ATTACKS) if manifest.get('own_spear_normals') else set())|(set(COMBAT) if manifest.get('own_spear_combat') else set())|(set(RECOVERY) if manifest.get('own_recovery_throws') else set())|(set(IDENTITY) if manifest.get('own_quiet_identity') else set())
    if set(manifest['animations'])!=expected_slots:raise ValueError('Saved owned Actions incomplete')
    if manifest.get('own_spear_normals'):
        for slot,digest in manifest['original_signature_animation_bytes'].items():
            if sha(stage/'animations'/(slot+'.bin'))!=digest:raise ValueError('Reviewed KIT Action changed: '+slot)
    if manifest.get('own_spear_combat'):
        for slot,digest in manifest['original_reviewed_animation_bytes'].items():
            if sha(stage/'animations'/(slot+'.bin'))!=digest:raise ValueError('Reviewed17clip Action changed: '+slot)
        if manifest['geometry'].get('combat_intended_directions_verified') is not True:raise ValueError('Actual spear combat direction not proven')
    if manifest.get('own_recovery_throws'):
        for slot,digest in manifest['original_combat_animation_bytes'].items():
            if sha(stage/'animations'/(slot+'.bin'))!=digest:raise ValueError('Reviewed32clip Action changed: '+slot)
        if manifest['geometry'].get('recovery_intended_directions_verified') is not True or manifest['geometry'].get('grab_maximum_outside_native',1)>0:raise ValueError('Actual recovery/catch weapon coverage not proven')
    geometry=manifest['geometry']
    if geometry['spear_maximum_outside_native']>0 or geometry['shield_maximum_outside_native']>0 or geometry['maximum_boot_delta_native']>2:raise ValueError('Native geometry proof failed')
    if manifest.get('own_quiet_identity'):
        from scripts.achilles.identity_layer import validate_stage
        validate_stage(stage,manifest,PACKAGE)
    return manifest


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing scripts/heavy_resource.py lease')
    if args.install_staged:
        if args.source_scene or args.stage_only:raise ValueError('Choose export or install, not both')
        stage=args.install_staged.resolve();manifest=validate(stage);install_outputs(stage,PACKAGE,expected_files(manifest))
        print(json.dumps(dict(status='matched_signature_install_passed_manual_pending',stage=str(stage),source_sha256=manifest['blend_sha256'])));return
    resources,main,model=read_donor(args.rom);profile=derive_profile(resources,main,model)
    if json.loads((PACKAGE/'profile.json').read_text())!=profile:raise ValueError('Keep actual native Achilles rig/profile')
    folder=ROOT/'artifacts/achilles/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');donor=folder/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    stage=folder/'staged';source=(args.source_scene or PACKAGE/'achilles.blend').resolve();before=sha(source)
    from scripts.achilles.identity_layer import SOURCE as IDENTITY_SOURCE
    exporter='export_identity.py' if before==IDENTITY_SOURCE else 'export_signatures.py'
    command=[str(args.blender),'--background','--threads','2',str(source),'--disable-autoexec','--python-exit-code','1',
        '--python',str(ROOT/'scripts/achilles'/exporter),'--','--donor',str(donor),'--output',str(stage)]
    with (folder/'export.stdout.log').open('w') as out,(folder/'export.stderr.log').open('w') as err:
        result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=600)
    if result.returncode:raise RuntimeError('Achilles strict signature export failed; see '+str(folder))
    if sha(source)!=before:raise ValueError('Read-only export changed saved source')
    manifest=validate(stage)
    for name in ('main','character'):
        data=(stage/(name+'.bin')).read_bytes()
        for key in ('table_head','resource_head'):chain(data,resources[name][key])
    if not args.stage_only:install_outputs(stage,PACKAGE,expected_files(manifest))
    print(json.dumps(dict(status='staged_signature_review_pending' if args.stage_only else 'matched_signature_export_installed_manual_pending',
        evidence=str(folder),stage=str(stage),source_sha256=before,model_sha256=manifest['character_sha256']),indent=2))
