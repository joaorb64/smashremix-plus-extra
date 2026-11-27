"""Three finite dash previews under the caller's existing heavy lease, no installer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing parent-owned heavy lease; never nest it')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--blender', type=Path, default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    args = parser.parse_args(); folder = args.study_dir.resolve()
    jobs = [('source-side-full', [str(args.blender), '--background', '--disable-autoexec', '--threads', '2', '--python-exit-code', '1',
             '--python', str(ROOT/'scripts/subzero/render_dash_source.py'), '--', '--blend', str(folder/'subzero-dash.blend'),
             '--sequence', 'DASH_ATTACK', '--view', 'side', '--step', '2', '--output-dir', str(folder/'source-side-full')])]
    for view in ('side', 'front'):
        jobs.append(('packed-'+view+'-full', [sys.executable, str(ROOT/'scripts/subzero/render_dash_packed.py'),
                    '--study-dir', str(folder), '--sequence', 'DASH_ATTACK', '--view', view, '--step', '2',
                    '--output-dir', str(folder/('packed-'+view+'-full'))]))
    if any((folder/name).exists() for name, command in jobs):
        raise FileExistsError('Preserve earlier previews; use fresh named output folders')
    helpers = {name: sha(ROOT/'scripts/subzero'/name) for name in ('render_dash_source.py', 'render_dash_packed.py', 'dash_data.py')}
    rows = []; receipt = folder/'full-preview-steps.json'
    for name, command in jobs:
        out = folder/(name+'.stdout.log'); err = folder/(name+'.stderr.log')
        with out.open('w', encoding='utf-8') as stdout, err.open('w', encoding='utf-8') as stderr:
            result = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=300,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        rows.append(dict(name=name, command=command, exit_code=result.returncode,
                         stdout_sha256=sha(out), stderr_sha256=sha(err), helper_sha256=helpers))
        receipt.write_text(json.dumps(rows, indent=2)+'\n', encoding='utf-8')
        if result.returncode:
            raise RuntimeError('Preview failed; retain logs: '+name)
    if any(sha(ROOT/'scripts/subzero'/name) != value for name, value in helpers.items()):
        raise ValueError('Frozen preview dependency changed during execution')
    print(json.dumps(dict(pass_all=True, jobs=[r['name'] for r in rows], receipt=str(receipt))))


if __name__ == '__main__':
    main()
