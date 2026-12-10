"""Named owned92 branch for the existing public Blitz pipeline.

The owned contract already binds the installed83 payloads to the saved source.
Regenerate all83 into a fresh output and require full package parity; identical
installed bytes need no replacement. The legacy86 branch is left unchanged.
"""
from __future__ import annotations
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O


def export(args,package,find_blender):
    package=O.chain(package);subject=O.guard(package);before=subject['inventory']
    O.need(args.action is None,'Owned92 routine export requires the complete active set; no Action override')
    blend=O.chain(args.blend.expanduser());rom=O.chain(args.rom.expanduser())
    O.need(blend==(package/'blitz.blend').absolute(),'Owned export must use its exact saved92 source')
    O.need(O.sha(rom.read_bytes())==O.ORIGINAL_ROM_SHA,'Locked original ROM differs')
    executable,version=find_blender(args.blender)
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Use the existing shared heavy-resource lease')
    exports=ROOT/'artifacts/blitz/exports';O.chain(exports);exports.mkdir(parents=True,exist_ok=True)
    started=datetime.now(timezone.utc)
    run=Path(tempfile.mkdtemp(prefix=started.strftime('%Y%m%d-%H%M%S-owned92-'),dir=exports))
    output=run/'routine'
    command=[sys.executable,str(ROOT/'scripts/blitz/export_owned_movement_v1.py'),
        '--source-package',str(package),'--output',str(output),'--blender',str(executable),'--rom',str(rom)]
    metadata=dict(started_utc=started.isoformat(),blend=str(blend),action=None,blender=str(executable),
        blender_version=version,stage=str(run),command=command,
        source_sha256=dict(blend=O.sha(blend.read_bytes()),profile=O.sha((package/'profile.json').read_bytes()),
            donor_rom=O.ORIGINAL_ROM_SHA,animation_sources=O.sha((package/'animation_sources.json').read_bytes()),
            owned_movement_profile=subject['profile_sha256']),
        producer_selection='blitz-owned92-routine-complete-matched-export-v1',
        deadline_owner='Existing outer heavy_resource.py whole-process deadline')
    (run/'request.json').write_bytes(O.canonical(metadata)+b'\n')
    flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
    env=dict(os.environ,OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',
             NUMEXPR_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
    with (run/'stdout.log').open('w',encoding='utf-8') as stdout,(run/'stderr.log').open('w',encoding='utf-8') as stderr:
        result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags)
    O.need(result.returncode==0,'Owned92 fresh export failed; retained evidence: '+str(run))
    raw=(output/'owned-export.json').read_bytes();receipt=json.loads(raw)
    O.need(receipt['schema']=='blitz-owned92-routine-complete-matched-export-v1' and receipt['passed'] is True
           and all(receipt['protections'].values()) and receipt['all83_fresh_RAW_exact'] is True
           and receipt['full_source_and_export_RAW_exact'] is True,'Complete owned routine export receipt required')
    O.need(O.guard(package)['inventory']==before==O.guard(output/'Blitz')['inventory'],
           'Actual installed/owned fresh package parity failed')
    metadata.update(output_sha256=subject['profile']['generated83_RAW_sha256'],
        finished_utc=datetime.now(timezone.utc).isoformat(),
        exporter_report=str(output/'fresh/generated/report.json'),export_manifest=str(run/'export.json'),
        status='export_passed_runtime_not_tested',owned_export_sha256=O.sha(raw),
        all83_regenerated_and_RAW_exact=True,whole122_owned_source_exact=True,
        identical_installed_payloads_preserved=True,native_or_gameplay_or_GPU_accepted=False)
    (run/'export.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    return metadata
