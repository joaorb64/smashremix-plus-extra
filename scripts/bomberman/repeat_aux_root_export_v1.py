"""Two bounded fresh source53/Hero exports and exact managed-output comparison."""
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
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--resource', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh repeat output required')
    source = a.source_package.resolve()
    before = {q.relative_to(source).as_posix(): sha(q) for q in source.rglob('*') if q.is_file()}
    a.output.mkdir(parents=True)
    results = []
    for name in ('first', 'repeat'):
        argv = [sys.executable, '-B', str(ROOT / 'scripts/bomberman/export_v8.py'),
                '--source-package', str(source), '--output', str((a.output / name).resolve()), '--bomb-profile', 'hero']
        print(json.dumps(dict(step=name, argv=argv)), flush=True)
        with (a.output / (name + '.stdout.log')).open('wb') as out, (a.output / (name + '.stderr.log')).open('wb') as err:
            result = subprocess.run(argv, cwd=ROOT, stdout=out, stderr=err, timeout=1200)
        results.append(dict(step=name, exit_code=result.returncode))
        if result.returncode:
            raise RuntimeError('Fresh producer export failed; preserve ' + str(a.output))
    first, second = a.output / 'first/Bomberman', a.output / 'repeat/Bomberman'
    one = json.loads((first / 'source-manifest.json').read_bytes())
    two = json.loads((second / 'source-manifest.json').read_bytes())
    if set(one['files']) != set(two['files']):
        raise ValueError('Managed output domains differ')
    differences = [name for name in one['files'] if sha(first / name) != sha(second / name)]
    exact_manifest = (first / 'source-manifest.json').read_bytes() == (second / 'source-manifest.json').read_bytes()
    owned = json.loads((source / 'animation_sources.json').read_bytes())['owned']
    preserved = [slot for slot in owned if (first / 'animations' / (slot + '.bin')).read_bytes() == (source / 'animations' / (slot + '.bin')).read_bytes()]
    all_packets = {q.name: sha(q) for q in (source / 'animations').glob('*.bin')}
    if len(all_packets) != 196 or any(sha(first / 'animations' / name) != digest for name, digest in all_packets.items()):
        raise ValueError('One of196 animation packets changed')
    expected_resource = json.loads((a.resource/'resource.json').read_bytes())
    if expected_resource['bytes'] != 24976 or expected_resource['sha256'] != sha(first/'bomb.bin'):
        raise ValueError('Exact independently generated R7 resource required')
    for name in ('bomb.bin','bomb_fx_layout.asm'):
        if (first/name).read_bytes() != (a.resource/name).read_bytes():
            raise ValueError('Matched R7 resource/layout differ')
    if (first/'BombermanSpecial.asm').read_bytes() != (ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes():
        raise ValueError('Matched six-phase native runtime required')
    protected = [name for name in one['files'] if name not in ('config.yaml','main_reqlist.txt')]
    import yaml
    cfg=yaml.safe_load((first/'config.yaml').read_text())
    prior=(source/'main_reqlist.txt').read_text().splitlines()
    expected=list(prior)
    at=next(i for i,line in enumerate(expected) if line.startswith('END OF'))
    expected[at:at]=['${FILE_6}','${FILE_7}']
    if cfg.get('extend_main_reqlist')!=2 or (first/'main_reqlist.txt').read_text().splitlines()!=expected:
        raise ValueError('Only the ordered two owned Main roots may be appended')
    exact = {name: (source / name).read_bytes() == (first / name).read_bytes() for name in protected}
    after = {q.relative_to(source).as_posix(): sha(q) for q in source.rglob('*') if q.is_file()}
    passed = not differences and exact_manifest and len(preserved) == len(owned) == 53 and all(exact.values()) and before == after
    report = dict(schema='bomberman-native-owned-aux-root-managed-repeat-v1', passed=passed,
                  managed_files=len(one['files']), all196_packets_RAW_exact=True, differences=differences, manifest_RAW_exact=exact_manifest,
                  first_manifest_sha256=sha(first / 'source-manifest.json'), second_manifest_sha256=sha(second / 'source-manifest.json'),
                  source_sha256=one['blend_sha256'], protected_files_exact=exact, exact53_animation_packets=len(preserved),
                  source_package_RAW_unchanged=before == after, installed=False, steps=results)
    (a.output / 'repeat/repeat-v1.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
