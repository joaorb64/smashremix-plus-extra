"""Canonical-only regeneration of an installed, explicitly verified v17 set.

The process helper supplies only retained-Popen wait/tree-cleanup mechanics.
It supplies no Mises source, model, runtime, tuning or acceptance evidence.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts.scorpion.export_spear_damage import prepare,verify_stage,inventory,write_json
from scripts.scorpion.spear_damage_contract import verify_current,real_predecessor
from scripts.scorpion.source_contract import sha,content_sha
from scripts.mises.normal_owned_export_v1 import run_owned_export

ROOT=Path(__file__).resolve().parents[2]


def export(package,folder,*,blender):
    package=Path(package).resolve();folder=Path(folder).resolve();work=folder.parent
    if folder.name!='package' or work.exists():raise FileExistsError('Fresh named package stage required')
    manifest=verify_current(package);baseline=inventory(package)
    # This is the real predecessor of these current bytes. Its scene, meshes,
    # all61 Actions/profile/58 packets are BYTE IDENTICAL to actual current.
    # Only the two explicitly corrected data/manifest files are reconstructed.
    predecessor=real_predecessor(package)
    prepare(work,predecessor)
    write_json(work/'canonical-current-inputs.json',dict(package=str(package),RAW_sha256=baseline,
        actual_current_scene_sha256=sha(package/'scorpion.blend'),
        source_reexport_reads_byte_identical_materialized_current_scene=True,
        historical_manifest_and_attributes_are_separate_subject=True))
    command=[str(blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1',
             '--python',str(ROOT/'scripts/scorpion/export_spear_damage.py'),'--','source-export','--work-dir',str(work)]
    with(work/'source.stdout.log').open('w',encoding='utf-8')as out,(work/'source.stderr.log').open('w',encoding='utf-8')as err:
        run_owned_export(command,cwd=ROOT,stdout=out,stderr=err,timeout=180,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0),
            ledger=work/'owned-source-process.json',check=True)
    verification=verify_stage(folder)
    if inventory(folder)!=baseline or inventory(package)!=baseline:
        raise ValueError('Canonical-only full181 source repeat differs or modified current inputs')
    write_json(work/'candidate-verification.json',verification)
    records={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in baseline}
    report=dict(files={n:records[n]for n in set(manifest['matched_outputs'])|{'source-manifest.json'}},
        reference_files={n:records[n]for n in manifest['reference_files']},
        source_sha256=sha(package/'scorpion.blend'),total_native_clips=58,total_source_actions=61,
        all181_current_source_repeat_RAW_exact=True,all179_noncorrection_files_RAW_exact=True,
        old_guard_proofs_verified_against_real_historical181=True,
        source_saved=False,live_gameplay_verified=False)
    write_json(folder/'report.json',report)
    # The shared installer uses the ordinary strict verifier and transaction
    # inventory; the v17 verifier validates this nonproduct receipt separately.
    verify_current(folder,stage=True)
    return report


def run(args,package):
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing resource lease required')
    legacy=('entry_study','entry_capture','icon_study','icon_capture','portrait_study','portrait_capture',
            'menu_study','taunt_study','taunt_voice_proof','special_air_study','air_study','motion_study',
            'dash_study','special_study','blend','grab_runtime','runtime_update_evidence')
    if any(getattr(args,n,None)for n in legacy)or getattr(args,'runtime_update',[]):
        raise ValueError('Spear-corrected routine uses canonical source only; no legacy/runtime overrides')
    work=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    report=export(package,work/'package',blender=getattr(args,'blender','C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    if not args.stage_only:
        from scripts.scorpion_pipeline import install_specials
        install_specials(work/'package',package)
    print(json.dumps(dict(stage=str(work/'package'),installed=not args.stage_only,source_sha256=report['source_sha256'],clips=58)))
