"""Export the owned Sub-Zero source using explicit native-compatible helpers.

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
from scripts.subzero.ice_move import OUTPUTS
from scripts.subzero.special_data import SPECIALS,BASELINE_MODEL

PACKAGE=ROOT/'extra_characters/SubZero'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def outputs(report):
    if report.get('own_original_menus'):
        return tuple(sorted(set(report['files']) | {'export-manifest.json'}))
    if report.get('own_source_head_UI'):
        from scripts.subzero.taunt_stage import ADDED as TAUNT_ADDED
        from scripts.subzero.head_ui_contract import ADDED as UI_ADDED
        return tuple(sorted(set(report['taunt_authoring']['baseline84_files']) | TAUNT_ADDED | UI_ADDED))
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import ADDED
        return tuple(sorted(set(report['taunt_authoring']['baseline84_files']) | ADDED))
    if report.get('own_air_motions'):
        from scripts.subzero.air_stage import ADDED
        return tuple(sorted(set(report['air_authoring']['baseline72_files']) | ADDED))
    if report.get('own_motions'):
        from scripts.subzero.motion_stage import ADDED
        return tuple(sorted(set(report['motion_authoring']['baseline64_files'])|ADDED))
    if report.get('own_dash'):
        from scripts.subzero.dash_stage import ADDED
        return tuple(sorted(set(report['dash_authoring']['baseline62_files'])|ADDED))
    if report.get('own_grabs'):
        from scripts.subzero.grabs_stage import ADDED
        return tuple(sorted(set(report['grab_authoring']['baseline56_files'])|ADDED))
    if report.get('own_combat'):
        from scripts.subzero.combat_stage import ADDED
        return tuple(sorted(set(report['combat_authoring']['baseline39_files'])|ADDED))
    if report.get('own_attacks'):
        from scripts.subzero.attacks_stage import ADDED
        return tuple(sorted(set(report['attack_authoring']['baseline30_files'])|ADDED))
    return (*OUTPUTS,*('animations/'+s+'.bin'for s in SPECIALS),'special_data.asm','animation_sources.json','export-manifest.json')if report.get('own_specials')else OUTPUTS


def validate(staged):
    report=json.loads((staged/'report.json').read_text());expected=outputs(report)
    if report.get('own_original_menus'):
        from scripts.subzero.menu_contract import outer_guard
        outer_guard(staged, report)
        return report
    if set(report['files'])!=set(expected):raise ValueError('Incomplete Sub-Zero matched export set')
    for name,entry in report['files'].items():
        p=staged/name
        if not p.is_file()or len(p.read_bytes())!=entry['bytes']or digest(p)!=entry['sha256']:raise ValueError('Staged Sub-Zero hash mismatch: '+name)
    if report.get('own_source_head_UI'):
        from scripts.subzero.head_ui_contract import outer_guard as UI_guard
        UI_guard(staged, report)
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import outer_guard
        outer_guard(staged, report)
    if report.get('own_air_motions'):
        from scripts.subzero.air_stage import outer_guard
        outer_guard(staged, report)
    if report.get('own_specials'):
        if digest(PACKAGE/'profile.json')!=report['profile_sha256']or digest(staged/'character.bin')!=BASELINE_MODEL:raise ValueError('Reviewed native profile/actual body changed')
        if report['source_blend_sha256']!=digest(staged/'subzero.blend'):raise ValueError('Staged source differs')
        for slot,entry in report['special_authoring']['original_native_bytes'].items():
            if digest(staged/'animations'/(slot+'.bin'))!=entry:raise ValueError('Original reviewed clip changed')
        g=report['special_geometry']
        if g['maximum_contact_outside_native']>0 or g['maximum_sole_height_delta_native']>2 or g['minimum_body_floor_delta_native']< -2 or not g['source_pose_intent_verified']:raise ValueError('Actual packed pose proof failed')
    if report.get('own_attacks'):
        from scripts.subzero.attacks_stage import guard
        guard(staged,report)
    if report.get('own_grabs'):
        from scripts.subzero.grabs_stage import guard
        guard(staged,report)
    if report.get('own_combat'):
        from scripts.subzero.combat_stage import guard
        guard(staged,report)
    if report.get('own_dash'):
        from scripts.subzero.dash_stage import guard
        guard(staged,report)
    if report.get('own_motions'):
        from scripts.subzero.motion_stage import guard
        guard(staged,report)
    return report


def install(staged,package):
    report=validate(staged);expected=outputs(report)
    for name,record in report['files'].items():
        path=staged/name
        if not path.is_file() or path.stat().st_size!=record['bytes'] or digest(path)!=record['sha256']:
            raise ValueError('Sub-Zero export hash mismatch: '+name)
    originals={name:(package/name).read_bytes() if (package/name).is_file() else None for name in expected}
    changed=[]
    temporary_files=[]
    try:
        for name in expected:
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
    # Preserve per-vertex export evidence in the ignored stage report.
    if not report.get('own_specials'):
        manifest=dict(report,model={key:value for key,value in report.get('model',{}).items()if key!='packed_triangles'})
        (package/'export-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return report


def menu_preflight(args):
    from scripts.subzero.menu_contract import preflight
    return preflight(PACKAGE, args)


def taunt_preflight(args):
    """Full current87 guard precedes any external authoring or Blender launch."""
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
    legacy = args.author_ice_shot or args.replace_ice_shot or args.grab_runtime or args.motion_audit or args.air_evidence
    if manifest.get('own_source_head_UI'):
        from scripts.subzero.head_ui_contract import outer_guard as UI_guard
        UI_guard(PACKAGE)
        if legacy or args.source_candidate or args.taunt_evidence:
            raise ValueError('Installed UI88 export is canonical-only; no source/evidence/runtime/authoring overrides')
        return True
    if manifest.get('own_taunt'):
        from scripts.subzero.taunt_stage import outer_guard
        outer_guard(PACKAGE)
        if legacy or args.source_candidate or args.taunt_evidence:
            raise ValueError('Installed taunt export is canonical-only; external authoring/source/evidence/runtime overrides are disabled')
        return True
    if args.taunt_evidence:
        from scripts.subzero.taunt_stage import proof_guard, SOURCE, BASELINE_MANIFEST
        if legacy or args.source_candidate is None:
            raise ValueError('First taunt stage selects only reviewed source plus exact evidence')
        proof = json.loads(args.taunt_evidence.read_text(encoding='utf-8'))
        prior, author = proof_guard(proof)
        if digest(args.source_candidate) != SOURCE or digest(PACKAGE / 'export-manifest.json') != BASELINE_MANIFEST or any(digest(PACKAGE / n) != h for n, h in author['baseline84_files'].items()):
            raise ValueError('First taunt stage requires exact accepted source and all qualified84 RAW inputs')
        return True
    if args.source_candidate and args.source_candidate.is_file():
        from scripts.subzero.taunt_data import SOURCE
        if digest(args.source_candidate) == SOURCE:
            raise ValueError('First reviewed taunt source requires its explicit accepted evidence')
    return False


def air_preflight(args):
    """Reject installed authoring overrides before donor extraction/Blender."""
    if menu_preflight(args) is not None:
        return
    if taunt_preflight(args):
        return
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
    legacy = (args.author_ice_shot or args.replace_ice_shot or args.grab_runtime or args.motion_audit)
    if manifest.get('own_air_motions'):
        from scripts.subzero.air_stage import outer_guard
        outer_guard(PACKAGE)
        if legacy or args.source_candidate or args.air_evidence:
            raise ValueError('Installed air export is canonical-only; external source/evidence/runtime/authoring overrides are disabled')
    elif args.air_evidence:
        from scripts.subzero.air_stage import proof_guard, SOURCE, BASELINE_MANIFEST
        if legacy or args.source_candidate is None:
            raise ValueError('First air stage selects only reviewed source plus air evidence')
        proof = json.loads(args.air_evidence.read_text(encoding='utf-8'))
        prior, author, reference = proof_guard(proof)
        if digest(args.source_candidate) != SOURCE or digest(PACKAGE / 'export-manifest.json') != BASELINE_MANIFEST or any(digest(PACKAGE / name) != pin for name, pin in author['baseline72_files'].items()):
            raise ValueError('First air stage requires exact source and all qualified72 RAW inputs')
    elif args.source_candidate and args.source_candidate.is_file():
        from scripts.subzero.air_stage import SOURCE
        if digest(args.source_candidate) == SOURCE:
            raise ValueError('First reviewed air source requires its explicit accepted evidence')


def ground_compact_preflight(args, package=None):
    """Select owned104 before its retained entry102 and RUN97 history."""
    from scripts.subzero import ground_compact_private_contract_v1 as Q
    from scripts.subzero import ground_compact_public_contract_v1 as P
    package = PACKAGE if package is None else Path(package)
    current = json.loads((package/'export-manifest.json').read_text(encoding='utf-8'))
    if P.MARKER not in current:
        if Q.MARKER in current or (package/Q.PROFILE).exists() or (package/Q.SCENE).exists():
            raise ValueError('Private compact ground source requires its qualified public successor before routine export')
        return False
    P.guard(package)
    overrides = ('create_if_missing', 'source_candidate', 'install_staged',
                 'author_ice_shot', 'replace_ice_shot', 'grab_runtime',
                 'motion_audit', 'air_evidence', 'taunt_evidence', 'menu_evidence')
    if any(getattr(args, name, None) for name in overrides):
        raise ValueError('Installed ground104 export uses its owned source and review; external source/evidence/stage overrides are disabled')
    return True

def export_ground_compact(args):
    """Freshly repeat all104 owned files without changing the installed set."""
    from scripts.subzero import ground_compact_private_contract_v1 as Q
    from scripts.subzero import ground_compact_public_contract_v1 as P
    before = P.guard(PACKAGE)['RAW']
    if not args.blender.is_file():
        raise FileNotFoundError(args.blender)
    resources, native_main, native_model = read_donor(args.rom)
    profile = derive_profile(resources, native_main, native_model)
    if profile != json.loads((PACKAGE/'profile.json').read_text()):
        raise ValueError('Native profile changed; preserve the authored ground skeleton')
    run = ROOT/'artifacts/subzero/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor = run/'donor'
    donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main)
    (donor/'character.bin').write_bytes(native_model)
    staged = run/'staged'
    command = [str(args.blender), '--background', '--threads', '2', '--factory-startup',
               '--disable-autoexec', '--python-exit-code', '1', '--python',
               str(ROOT/'scripts/subzero/export_ground_compact_public_v1.py'), '--',
               '--package', str(PACKAGE), '--donor-dir', str(donor),
               '--output-dir', str(staged)]
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0
    # The existing outer lease bounds this complete Blender child tree.
    with (run/'export.stdout.log').open('w') as stdout, (run/'export.stderr.log').open('w') as stderr:
        subprocess.run(command, cwd=ROOT, check=True, stdout=stdout, stderr=stderr, creationflags=flags)
    report = json.loads((staged/'export.json').read_text())
    package = staged/'package'
    if (report['schema'] != 'subzero-ground-compact-public104-matched-export-v1'
            or report['mode'] != 'owned-public104-repeat'
            or report['private_source65_fresh_regeneration'] is not True
            or report['passed'] is not True or report['complete104_RAW_repeat_exact'] is not True
            or report['inputs_unchanged'] is not True
            or report['root_review_sha256'] != P.ROOT_REVIEW_SHA
            or report['input104_RAW'] != before or report['complete104_RAW'] != before
            or P.guard(package)['RAW'] != before or P.guard(PACKAGE)['RAW'] != before):
        raise ValueError('Complete ground104 repeat or canonical preservation failed')
    print(json.dumps(dict(character='Sub-Zero', stage=str(package), logs=str(run),
        source_blend_sha256=Q.SOURCE, historical_source59_sha256=Q.C.SOURCE59,
        matched_files=104, active_clips=61,
        status='incremental_ground104_matched_stage' if args.stage_only else 'incremental_ground104_exported_manual_pending',
        full_SetStatus_GC_File_actor_terrain_scheduler_8Mi_RSP_GPU_or_manual_accepted=False)))


def entry_low_ready_preflight(args, package=None):
    """Select the complete owned102 before its retained RUN97 history."""
    from scripts.subzero import entry_low_ready_private_contract_v1 as Q
    from scripts.subzero import entry_low_ready_public_contract_v1 as P
    package = PACKAGE if package is None else Path(package)
    current = json.loads((package/'export-manifest.json').read_text(encoding='utf-8'))
    if P.MARKER not in current:
        if Q.MARKER in current or (package/Q.PROFILE).exists() or (package/Q.SCENE).exists():
            raise ValueError('Private entry source requires its qualified public successor before routine export')
        return False
    P.guard(package)
    overrides = ('create_if_missing', 'source_candidate', 'install_staged',
                 'author_ice_shot', 'replace_ice_shot', 'grab_runtime',
                 'motion_audit', 'air_evidence', 'taunt_evidence', 'menu_evidence')
    if any(getattr(args, name, None) for name in overrides):
        raise ValueError('Installed entry102 export uses its owned source and review; external source/evidence/stage overrides are disabled')
    return True


def export_entry_low_ready(args):
    """Freshly repeat all102 owned files without changing the installed set."""
    from scripts.subzero import entry_low_ready_private_contract_v1 as Q
    from scripts.subzero import entry_low_ready_public_contract_v1 as P
    before = P.guard(PACKAGE)['RAW']
    if not args.blender.is_file():
        raise FileNotFoundError(args.blender)
    resources, native_main, native_model = read_donor(args.rom)
    profile = derive_profile(resources, native_main, native_model)
    if profile != json.loads((PACKAGE/'profile.json').read_text()):
        raise ValueError('Native profile changed; preserve the authored entry skeleton')
    run = ROOT/'artifacts/subzero/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor = run/'donor'
    donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main)
    (donor/'character.bin').write_bytes(native_model)
    staged = run/'staged'
    command = [str(args.blender), '--background', '--threads', '2', '--factory-startup',
               '--disable-autoexec', '--python-exit-code', '1', '--python',
               str(ROOT/'scripts/subzero/export_entry_low_ready_public_v1.py'), '--',
               '--package', str(PACKAGE), '--donor-dir', str(donor),
               '--output-dir', str(staged)]
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0
    # The existing outer lease bounds this complete Blender child tree.
    with (run/'export.stdout.log').open('w') as stdout, (run/'export.stderr.log').open('w') as stderr:
        subprocess.run(command, cwd=ROOT, check=True, stdout=stdout, stderr=stderr, creationflags=flags)
    report = json.loads((staged/'export.json').read_text())
    package = staged/'package'
    if (report['passed'] is not True or report['complete102_RAW_repeat_exact'] is not True
            or report['inputs_unchanged'] is not True
            or report['root_review_sha256'] != P.ROOT_REVIEW_SHA
            or report['input102_RAW'] != before or report['complete102_RAW'] != before
            or P.guard(package)['RAW'] != before or P.guard(PACKAGE)['RAW'] != before):
        raise ValueError('Complete entry102 repeat or canonical preservation failed')
    print(json.dumps(dict(character='Sub-Zero', stage=str(package), logs=str(run),
        source_blend_sha256=Q.SOURCE62, historical_source59_sha256=Q.C.SOURCE59,
        matched_files=102, active_clips=61,
        status='incremental_entry102_matched_stage' if args.stage_only else 'incremental_entry102_exported_manual_pending',
        full_SetStatus_GC_File_actor_terrain_scheduler_8Mi_RSP_GPU_or_manual_accepted=False)))


def run_articulated_preflight(args):
    """Recognize the current RUN subject before historical95 eligibility."""
    from scripts.subzero import run_articulated_private_contract_v1 as C
    from scripts.subzero import run_articulated_public_contract_v1 as P
    current = json.loads((PACKAGE/'export-manifest.json').read_text(encoding='utf-8'))
    if P.MARKER not in current:
        if C.MARKER in current or (PACKAGE/C.PROFILE).exists():
            raise ValueError('Private RUN source requires its qualified public successor before routine export')
        return False
    P.guard(PACKAGE)
    overrides = ('source_candidate', 'install_staged', 'author_ice_shot',
                 'replace_ice_shot', 'grab_runtime', 'motion_audit',
                 'air_evidence', 'taunt_evidence', 'menu_evidence')
    if any(getattr(args, name, None) for name in overrides):
        raise ValueError('Installed RUN97 export uses its owned source and review; external source/evidence/stage overrides are disabled')
    return True


def export_articulated_run(args):
    """Repeat the complete owned97; the canonical package is already installed."""
    from scripts.subzero import run_articulated_private_contract_v1 as C
    from scripts.subzero import run_articulated_public_contract_v1 as P
    before = P.guard(PACKAGE)['RAW']
    if not args.blender.is_file():
        raise FileNotFoundError(args.blender)
    resources, native_main, native_model = read_donor(args.rom)
    profile = derive_profile(resources, native_main, native_model)
    if profile != json.loads((PACKAGE/'profile.json').read_text()):
        raise ValueError('Native profile changed; preserve the authored RUN skeleton')
    run = ROOT/'artifacts/subzero/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor = run/'donor'
    donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main)
    (donor/'character.bin').write_bytes(native_model)
    staged, receipt = run/'staged', run/'export.json'
    command = [str(args.blender), '--background', '--threads', '2', '--factory-startup',
               '--disable-autoexec', '--python-exit-code', '1', '--python',
               str(ROOT/'scripts/subzero/export_run_articulated_public_v1.py'), '--',
               '--package', str(PACKAGE), '--donor-dir', str(donor),
               '--output-dir', str(staged), '--report', str(receipt)]
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0
    # The existing outer resource helper owns the complete child-tree timeout.
    with (run/'export.stdout.log').open('w') as stdout, (run/'export.stderr.log').open('w') as stderr:
        subprocess.run(command, cwd=ROOT, check=True, stdout=stdout, stderr=stderr, creationflags=flags)
    report = json.loads(receipt.read_text())
    if (report['passed'] is not True or report['canonical97_RAW_repeat_exact'] is not True
            or report['source_helper_donor_readset_unchanged'] is not True
            or P.guard(staged)['RAW'] != before or P.guard(PACKAGE)['RAW'] != before):
        raise ValueError('Complete RUN97 repeat or canonical preservation failed')
    print(json.dumps(dict(character='Sub-Zero', stage=str(staged), logs=str(run),
        source_blend_sha256=C.SOURCE60, historical_source59_sha256=C.SOURCE59,
        matched_files=97, active_clips=59,
        status='incremental_RUN97_matched_stage' if args.stage_only else 'incremental_RUN97_exported_manual_pending',
        full_acting_actor_GPU_or_manual_accepted=False)))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    ap.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    ap.add_argument('--create-if-missing',action='store_true',help='Retired: source must be a reviewed actual-mesh scene')
    ap.add_argument('--author-ice-shot',action='store_true',help='Add original cast Actions in a fresh staged source candidate')
    ap.add_argument('--replace-ice-shot',action='store_true',help='Explicitly replace only existing owned ice-shot Actions')
    ap.add_argument('--source-candidate',type=Path,help='Export a separately reviewed fitted source, installing it with the complete matched set')
    ap.add_argument('--stage-only',action='store_true',help='Export/validate for visual review without installation')
    ap.add_argument('--install-staged',type=Path,help='Install an already reviewed complete matched stage')
    ap.add_argument('--grab-runtime',type=Path,help='Explicit reviewed draft for first native grab stage; routine default is canonical only')
    ap.add_argument('--motion-audit',type=Path,help='Exact reviewed saved-source audit for the first motion stage; routine repeat uses installed evidence')
    ap.add_argument('--air-evidence',type=Path,help='Complete reviewed air evidence for the first stage; installed repeat uses canonical embedded proof only')
    ap.add_argument('--taunt-evidence',type=Path,help='Reviewed first taunt proof; routine repeat uses canonical embedded evidence only')
    ap.add_argument('--menu-evidence',type=Path,help='First qualified88 to reviewed07b menu proof; installed95 uses canonical embedded evidence only')
    ap.add_argument('--timeout',type=int,default=600)
    args=ap.parse_args()
    if args.create_if_missing:
        raise ValueError('Procedural body creation is retired; supply the reviewed actual-MK4 source candidate')
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run this pipeline through scripts/heavy_resource.py')
    if (PACKAGE/'render_source/alpha-edge-profile.json').is_file():
        from scripts.ninja_alpha_edge import run_pipeline
        run_pipeline(args,PACKAGE)
        return
    if ground_compact_preflight(args):
        export_ground_compact(args)
        return
    if entry_low_ready_preflight(args):
        export_entry_low_ready(args)
        return
    if run_articulated_preflight(args):
        export_articulated_run(args)
        return
    air_preflight(args)
    if args.install_staged:
        if args.source_candidate or args.stage_only or args.author_ice_shot or args.replace_ice_shot or args.grab_runtime or args.motion_audit or args.air_evidence or args.taunt_evidence or args.menu_evidence:raise ValueError('Choose stage export or install')
        staged=args.install_staged.resolve();report=install(staged,PACKAGE);print(json.dumps(dict(status='matched_specials_installed_manual_pending',stage=str(staged),source_sha256=report['source_blend_sha256'])));return
    current = json.loads((PACKAGE/'export-manifest.json').read_text(encoding='utf-8'))
    if current.get('own_source_head_UI') and not current.get('own_original_menus') and not args.menu_evidence:
        from types import SimpleNamespace
        from scripts.subzero.export_head_ui import stage as UI_stage
        run=ROOT/'artifacts/subzero/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        staged=run/'staged'
        UI_stage(SimpleNamespace(output_dir=staged, evidence=None, ui_dir=None), package=PACKAGE)
        report=validate(staged)if args.stage_only else install(staged,PACKAGE)
        print(json.dumps(dict(character='Sub-Zero',stage=str(staged),source_blend_sha256=report['source_blend_sha256'],
            status='UI88_matched_stage_review_pending'if args.stage_only else'UI88_exact_RAW_installed_gameplay_unverified',
            no_Blender_or_native_replay=True)))
        return
    if not args.blender.is_file():raise FileNotFoundError(args.blender)
    resources,native_main,native_model=read_donor(args.rom)
    profile=derive_profile(resources,native_main,native_model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists() and json.loads(profile_path.read_text())!=profile:
        raise ValueError('Native profile changed; do not overwrite an authored skeleton')
    if not profile_path.exists():profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    run=ROOT/'artifacts/subzero/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_model)
    blend=args.source_candidate.resolve() if args.source_candidate else PACKAGE/'subzero.blend'
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    def step(name,command):
        with (run/f'{name}.stdout.log').open('w') as out,(run/f'{name}.stderr.log').open('w') as err:
            subprocess.run(command,cwd=ROOT,check=True,timeout=args.timeout,stdout=out,stderr=err,creationflags=flags)
    if not blend.exists():
        raise FileNotFoundError('The reviewed actual-mesh source is required; procedural fallback is disabled')
    if json.loads((PACKAGE/'export-manifest.json').read_text()).get('own_grabs'):
        from scripts.subzero.grabs_stage import select_runtime
        select_runtime(PACKAGE,args.grab_runtime) # reject unreviewed canonical code changes before Blender
    if args.author_ice_shot or args.replace_ice_shot:
        shutil.copy2(blend,run/'source-before.blend')
        candidate=run/'authored/subzero-ice-shot.blend'
        step('author',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                      '--python',str(ROOT/'scripts/subzero/author_ice_shot.py'),'--','--output',str(candidate),
                      '--evidence-dir',str(run/'authoring'),*(['--replace-existing'] if args.replace_ice_shot else [])])
        blend=candidate
    source_hash=digest(blend)
    staged=run/'staged'
    step('export',[str(args.blender),'--background','--threads','2','--disable-autoexec',str(blend),'--python-exit-code','1',
                   '--python',str(ROOT/'scripts/subzero/export_package.py'),'--','--donor-dir',str(donor),
                   '--output-dir',str(staged),*(['--grab-runtime',str(args.grab_runtime.resolve())]if args.grab_runtime else []),
                   *(['--motion-audit',str(args.motion_audit.resolve())]if args.motion_audit else []),
                   *(['--air-evidence',str(args.air_evidence.resolve())]if args.air_evidence else []),
                   *(['--taunt-evidence',str(args.taunt_evidence.resolve())]if args.taunt_evidence else []),
                   *(['--menu-evidence',str(args.menu_evidence.resolve())]if args.menu_evidence else [])])
    if digest(blend)!=source_hash:raise ValueError('Routine export changed authored source')
    report=validate(staged)if args.stage_only else install(staged,PACKAGE)
    print(json.dumps(dict(character='Sub-Zero',source_blend_sha256=source_hash,
                         model_bytes=report['files']['character.bin']['bytes'],logs=str(run),
                         status='matched_stage_review_pending'if args.stage_only else'export_passed_runtime_unverified',stage=str(staged),signature_ice_shot='implemented_offline_runtime_unverified')))


if __name__=='__main__':main()
