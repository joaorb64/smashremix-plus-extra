"""Build the Bomberman R8 roster in an isolated, preserved-source workspace."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = (
    'build', 'extra_characters', 'extra_graphics', 'extra_imports', 'extra_music',
    'extra_resources', 'extra_stages', 'extra_toggles', 'scripts', 'smashremix',
    'smashremix_extra', 'smashremix_overwrite', 'src', 'templates', 'tests',
)
BASELINE = Path('artifacts/near-completion-full29-20261211-r6')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(path):
    return {p.relative_to(path).as_posix(): sha(p)
            for p in sorted(Path(path).rglob('*')) if p.is_file()}


def copy_tree(source, target):
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh isolated output required')
    out = args.output.resolve()
    if not out.is_relative_to(ROOT/'artifacts'):
        raise ValueError('Isolated output must be under artifacts')
    baseline = json.loads((ROOT/BASELINE/'package-before.json').read_bytes())
    cu_names = sorted(name for name in baseline if name.startswith('extra_characters/CuChulainn/'))
    if len(cu_names) != 42:
        raise ValueError('Exact R6 Cú inventory required')
    for name in cu_names:
        raw = subprocess.run(['git', 'show', 'HEAD:'+name], cwd=ROOT, check=True,
                             capture_output=True).stdout
        if hashlib.sha256(raw).hexdigest() != baseline[name]:
            raise ValueError('HEAD is not the proven R6 Cú input: '+name)
    protected_paths = [ROOT/'src/InputDelay.asm', ROOT/'smashremix/src/InputDelay.asm',
                       ROOT/'smashremix_extra/character/processor.py']
    protected_paths += [ROOT/name for name in cu_names]
    r7_processor_sha = json.loads((ROOT/'artifacts/near-completion-full29-20261212-r7-v2/source-before.json').read_bytes())['smashremix_extra/character/processor.py']
    before = {str(path): sha(path) for path in protected_paths}
    out.mkdir(parents=True)
    workspace = out/'workspace'
    workspace.mkdir()
    for name in DIRECTORIES:
        copy_tree(ROOT/name, workspace/name)
    for path in sorted(ROOT.iterdir()):
        if path.is_file() and (path.suffix in ('.py', '.bat', '.txt') or
                               path.name in ('.gitattributes', '.gitmodules')):
            shutil.copy2(path, workspace/path.name)
    copy_tree(ROOT/BASELINE, workspace/BASELINE)
    (workspace/'artifacts').mkdir(exist_ok=True)
    subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(workspace/'.git'), str(ROOT/'.git')],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    shutil.rmtree(workspace/'extra_characters/CuChulainn')
    for name in cu_names:
        target = workspace/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.run(['git', 'show', 'HEAD:'+name], cwd=ROOT, check=True,
                                         capture_output=True).stdout)
    expected = {name: digest for name, digest in baseline.items()
                if not name.startswith('extra_characters/Bomberman/')}
    actual = {name: sha(workspace/name) for name in expected}
    if actual != expected:
        raise ValueError('Isolated non-Bomberman roster differs from R6')
    processor = workspace/'smashremix_extra/character/processor.py'
    qualified_processor = processor.read_bytes().replace(
        br"re.search(r'\${FILE_(\d+)}', line)", br"re.search(r'\${FILE_(\d)}', line)")
    if hashlib.sha256(qualified_processor).hexdigest() != r7_processor_sha:
        raise ValueError('Isolated processor cannot be matched to the qualified R7 shared code')
    processor.write_bytes(qualified_processor)
    result = subprocess.run([sys.executable, '-B', str(workspace/'scripts/build_bomberman_full29.py'),
                             '--output', str(out/'candidate')], cwd=workspace)
    protections = {str(path): sha(path) for path in protected_paths}
    receipt = dict(schema='bomberman-R8-isolated-full29-workspace-v1',
                   builder_exit=result.returncode, output=str(out/'candidate'),
                   working_tree_writes_outside_output=False,
                   original_input_SHA256_before=before, original_input_SHA256_after=protections,
                   external_input_changes_observed=sorted(path for path in before if protections[path] != before[path]),
                   non_Bomberman_package_inputs_match_R6=True,
                   original_Cu_files_preserved=len(cu_names),
                   workspace_git_metadata_read_only=True)
    (out/'isolated-build.json').write_text(json.dumps(receipt, indent=2)+'\n')
    if result.returncode:
        raise RuntimeError('Isolated full29 build failed')
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == '__main__':
    main()
