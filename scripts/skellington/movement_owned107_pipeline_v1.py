"""Normal owned107 export route with explicit current report/donor paths.

The coordinator may delegate here before the old entry route. Legacy105 returns
None unchanged. This module launches no lease or installer and never replaces
the historical package/report.json. Its fresh current report is external107.
"""
import argparse
from contextlib import redirect_stdout
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_owned107_preflight_v1 as P
from scripts.skellington import movement_owned107_donor_v1 as D
from scripts.skellington import movement_source70_preview_context_v2 as C

SCHEMA = 'skellington-owned107-normal-pipeline-v1'
CURRENT_REPORT_SCHEMA = 'skellington-owned-movement107-fresh-export-v1'


def check_export(package,manifest):
    """Read-only gate for default build/-SkipExport, before appender writes."""
    subject = Q.guard(package)
    manifest = C.safe(manifest)
    meta = json.loads(manifest.read_bytes())
    C.need(meta['schema'] == SCHEMA and meta['status'] == 'complete_owned107_repeat_manual_pending'
           and meta['source_package107_RAW'] == subject['RAW']
           and meta['complete107_owned_repeat_RAW_exact'] is True,
           'Exact completed current owned107 normal export required')
    current_path = C.safe(meta['exporter_report'])
    C.need(C.sha(current_path) == meta['exporter_report_sha256'],
           'Current external export report differs')
    current = json.loads(current_path.read_bytes())
    C.need(current['schema'] == CURRENT_REPORT_SCHEMA and current['passed'] is True
           and current['source107_RAW'] == subject['RAW']
           and current['exported107_RAW'] == subject['RAW']
           and current['all_inputs_and_preimported_helpers_unchanged'] is True
           and current['complete107_owned_repeat_RAW_exact'] is True,
           'External report is not the actual current full107 fresh export')
    stage = C.safe(meta['stage'])
    C.need(current_path.parent == stage and Q.guard(stage/'package')['RAW'] == subject['RAW'],
           'Export stage must be the real complete107 output, not a report projection')
    profile = json.loads((subject['package']/'profile.json').read_bytes())
    donor = C.safe(meta['donor_dir'])
    C.need(D.verify_donor(donor,profile) == meta['donor_RAW'],
           'Explicit current donor files differ')
    return meta


def export_if_owned(args,package,find_blender):
    subject = P.preflight(args,package)
    if subject is None:
        return None
    package = subject['package']
    rom = C.safe(Path(args.rom).expanduser())
    executable,version = find_blender(args.blender)
    root = C.safe(ROOT/'artifacts/skellington/exports')
    root.mkdir(parents=True,exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='owned107-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-'),dir=root))
    before = dict(subject['RAW'])
    rom_sha = C.sha(rom)
    with (run/'donor.stdout.log').open('w',encoding='utf-8')as log,redirect_stdout(log):
        donor,donor_report = D.prepare(package,rom,run/'donor-preparation')
    stage = run/'current-export'
    producer = ROOT/'scripts/skellington/export_movement_owned107_v1.py'
    command = [str(executable),'--background','--threads','2','--disable-autoexec',
        '--python-exit-code','1','--python',str(producer),'--','--package',str(package),
        '--donor-dir',str(donor),'--output',str(stage)]
    environment = os.environ.copy()
    environment.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
    with (run/'blender.stdout.log').open('w',encoding='utf-8')as stdout,\
         (run/'blender.stderr.log').open('w',encoding='utf-8')as stderr:
        result = subprocess.run(command,cwd=ROOT,env=environment,stdout=stdout,stderr=stderr,
            creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0)
    C.need(result.returncode == 0,'Owned107 producer failed; preserved logs: '+str(run))
    current = stage/'export.json'
    fresh = json.loads(current.read_bytes())
    C.need(fresh['passed'] is True and fresh['source107_RAW'] == fresh['exported107_RAW'] == before
           and Q.guard(package)['RAW'] == before and C.sha(rom) == rom_sha,
           'Normal owned107 fresh repeat/source/ROM identity differs')
    manifest = run/'pipeline-export.json'
    meta = dict(schema=SCHEMA,status='complete_owned107_repeat_manual_pending',
        stage=str(stage),export_manifest=str(manifest),exporter_report=str(current),
        exporter_report_sha256=C.sha(current),donor_dir=str(donor),donor_RAW=donor_report['donor_RAW'],
        donor_receipt=str(run/'donor-preparation/donor.json'),
        donor_receipt_sha256=C.sha(run/'donor-preparation/donor.json'),
        source_package=str(package),source_package107_RAW=before,
        source_author_sha256=Q.AUTHOR_SHA,root_review_sha256=Q.ROOT_REVIEW_SHA,
        original65_source_sha256=Q.ORIGINAL65_SHA,selected70_source_sha256=Q.SOURCE70_SHA,
        complete107_owned_repeat_RAW_exact=True,historical_package_report_RAW_preserved=True,
        command=command,blender=str(executable),blender_version=version,
        donor_ROM_sha256=rom_sha,helper_sha256=C.sha(Path(__file__)),
        deadline_owner='Existing outer coordinator heavy_resource whole-process deadline',
        installed=False,Man_full_scene8Mi_GPU_manual_accepted=False)
    with manifest.open('xb')as stream:stream.write(Q.encode(meta))
    check_export(package,manifest)
    return meta


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--check-export',type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(check_export(a.package,a.check_export)))
