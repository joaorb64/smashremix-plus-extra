"""Install the qualified Hero audio set with a full backup and canonical repeat."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.audio_contract_v1 import check_source,INPUTS,SOUND
PACKAGE=ROOT/'extra_characters/Bomberman'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','baseline-capture','owner-audit','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();cap=a.capture;inputs=cap/'inputs'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or a.output.exists():raise ValueError('Existing lease and fresh install output required')
    build=json.loads((cap/'build.json').read_bytes());qualified=json.loads((cap/'audio-qualification.json').read_bytes());owner=json.loads(a.owner_audit.read_bytes())
    if not qualified['passed'] or len(qualified['steps'])!=15 or any(row['exit_code'] or not row['helper_unchanged'] for row in qualified['steps']):raise ValueError('Complete matching15 groups required')
    if any(x['rom_sha256']!=build['rom_sha256'] for x in (qualified,owner)) or not owner['passed'] or not owner['Hero_queued_binding_accepted']:
        raise ValueError('Matching independently audited owner damage/audio gate required')
    if sha(cap/'ssb64asm_extra.z64')!=build['rom_sha256'] or sha(cap/'symbols.log')!=build['symbols_sha256']:raise ValueError('Immutable capture changed')
    manifest=json.loads((inputs/'source-manifest.json').read_bytes());check_source(inputs,manifest)
    if inventory(inputs)!=json.loads((cap/'source-inputs.json').read_bytes()):raise ValueError('Captured source inventory changed')
    before=inventory(PACKAGE)
    baseline=json.loads((a.baseline_capture/'source-inputs.json').read_bytes())
    # The Item-tree capture precedes its committed README status update. The
    # audio candidate was copied from the actual current267 package and keeps
    # that exact README; never replace the newer note with the old capture.
    baseline_readme=dict(captured=baseline['README.md'],current_audio_input=sha(inputs/'README.md'))
    baseline['README.md']=baseline_readme['current_audio_input']
    if before!=baseline or len(before)!=267:raise ValueError('Canonical package no longer matches the qualified267 baseline')
    new=[*(f'audio_source/{name}' for name in INPUTS),f'sounds/{SOUND}.aifc']
    new_directories=[PACKAGE/name for name in ('audio_source','sounds') if not (PACKAGE/name).exists()]
    changed=[*new,'config.yaml','BombermanSpecial.asm','source-manifest.json']
    after_expected=inventory(inputs)
    if set(after_expected)!=set(before)|set(new) or len(after_expected)!=271:raise ValueError('Unexpected physical package domain')
    if any(after_expected[name]!=digest for name,digest in before.items() if name not in changed):raise ValueError('Unrelated package byte changed')
    for name,digest in manifest['files'].items():
        if sha(inputs/name)!=digest:raise ValueError('Managed source differs: '+name)
    a.output.mkdir(parents=True);backup=a.output/'previous267';shutil.copytree(PACKAGE,backup)
    if inventory(backup)!=before:raise ValueError('Full package backup differs')
    report=dict(schema='bomberman-qualified-Hero-audio-install-v1',installed=False,rom_sha256=build['rom_sha256'],
        evidence_sha256=sha(cap/'audio-qualification.json'),owner_audit_sha256=sha(a.owner_audit),
        preserved_README_identity=baseline_readme,
        backup=str(backup.resolve()),before_RAW=before,changed=changed,public_canonical_repeat=False,GPU_or_RSP_or_user_gameplay_accepted=False)
    def save():(a.output/'installation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        for name in changed:
            dest=PACKAGE/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(inputs/name,dest)
            if sha(dest)!=sha(inputs/name):raise ValueError('Installed copy differs')
        if inventory(PACKAGE)!=after_expected:raise ValueError('Installed full package differs')
        argv=[sys.executable,'-B',str(ROOT/'scripts/bomberman/export.py'),'--output',str((a.output/'canonical-export').resolve())]
        with (a.output/'canonical-export.stdout.log').open('wb') as out,(a.output/'canonical-export.stderr.log').open('wb') as err:
            result=subprocess.run(argv,cwd=ROOT,stdout=out,stderr=err,timeout=1200)
        if result.returncode:raise RuntimeError('Canonical public export failed')
        execution=json.loads((a.output/'canonical-export/export.json').read_bytes());fresh=Path(execution['stage'])
        if execution['public_producer_selection']['producer']!='scripts.bomberman.export_v11':raise ValueError('Canonical dispatcher did not select V11')
        if any((fresh/name).read_bytes()!=(inputs/name).read_bytes() for name in [*manifest['files'],'source-manifest.json']):raise ValueError('Canonical228/manifest public repeat differs')
        if inventory(PACKAGE)!=after_expected:raise ValueError('Public producer changed its installed source')
        report.update(installed=True,after_RAW=after_expected,public_canonical_repeat=True,managed_files=len(manifest['files']),physical_files=len(after_expected));save()
    except BaseException:
        for name in changed:
            dest=PACKAGE/name
            if name in before:shutil.copyfile(backup/name,dest)
            elif dest.exists():
                if sha(dest)!=after_expected[name]:raise ValueError('New file changed outside this installation transaction: '+name)
                dest.unlink()
        for directory in new_directories:
            if directory.is_dir() and not any(directory.iterdir()):directory.rmdir()
        report['rollback_RAW_exact']=inventory(PACKAGE)==before;save();raise
    print(json.dumps({k:report[k] for k in ('installed','rom_sha256','physical_files','managed_files','public_canonical_repeat')}),flush=True)


if __name__=='__main__':main()
