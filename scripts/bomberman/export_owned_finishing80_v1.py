"""Fresh matched owned80 export with native motion and doubled-bomb replay."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_finishing80_v1 as F

SUPPORT_SHA = '4bec26bfc16a1db73d54b457c1104a3cf6a9b3feb9560b8a443e5ab9fbb059e9'


def dispatch(source):
    parser = argparse.ArgumentParser(description='Matched owned80 Bomberman export', allow_abbrev=False)
    parser.add_argument('--source-package', type=Path, default=source)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--bomb-profile', choices=('hero',), default='hero')
    args = parser.parse_args()
    F.O.need(args.source_package.resolve() == Path(source).resolve(), 'Owned80 source differs')
    F.guard(source)
    from datetime import datetime, timezone
    out = args.output.resolve() if args.output else ROOT/'artifacts/bomberman/owned80-public-exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--source-package', str(Path(source).resolve()),
            '--output', str(out), '--bomb-profile', 'hero']
    result = subprocess.run(argv, cwd=ROOT)
    F.O.need(result.returncode == 0, 'Actual owned80 child export failed')
    return 0


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--source-package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--bomb-profile', choices=('hero',), default='hero')
    args = parser.parse_args()
    F.O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole lease required')
    source = F.O.safe(args.source_package)
    checked = F.guard(source)
    before = checked['files']
    out = F.O.safe(args.output)
    F.O.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman') and
             not out.is_relative_to(source), 'Fresh disjoint owned80 output required')
    from scripts.bomberman import prepare_owned_export_support_v1 as S
    from scripts.bomberman import qualify_owned_export_support_v2 as Q
    delay = (ROOT/'src/InputDelay.asm').read_bytes()
    F.O.need(delay == (ROOT/'smashremix/src/InputDelay.asm').read_bytes(), 'Canonical InputDelay required')
    original = ROOT/'smashremix/roms/original.z64'
    original_sha = F.O.sha(original.read_bytes())
    F.O.need(original_sha == 'cf2e1875a9b136975e03799feb1ef38d1c351ec153017ce077e3092c72627846',
             'Locked original native donor ROM')
    out.mkdir(parents=True)
    report = dict(schema='bomberman-owned80-normal19-export-v2', passed=False,
        installed=False, source_package=str(source), required_core_files=288,
        phase='fresh-native-support77')
    try:
        generated = S.generate(out/'support', False)
        projection = Q.fingerprints(out/'support')
        F.O.need(generated['passed'] and len(projection) == 77 and
                 F.O.sha((json.dumps(projection, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()) == SUPPORT_SHA,
                 'Exact fresh support77 required')
        reference = out/'support/authoring-reference'
        argv = ['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe', '--background', '--factory-startup',
            '--threads', '2', '--python-exit-code', '1', '--python',
            str(ROOT/'scripts/bomberman/extract_owned_finishing80_v1.py'), '--',
            '--source-package', str(source), '--reference', str(reference), '--output', str(out/'replay')]
        with (out/'replay.stdout.log').open('xb') as stdout, (out/'replay.stderr.log').open('xb') as stderr:
            result = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=900)
        F.O.need(result.returncode == 0, 'Fresh owned80 motion replay failed')
        replay = json.loads((out/'replay/replay.json').read_bytes())
        F.O.need(replay['passed'] and replay['actual_fresh_clips'] == 19 and
                 replay['complete80_records_exact'], 'Complete80/normal19 replay required')
        from scripts.bomberman.runtime.build_bomb import create as base_bomb
        from scripts.bomberman.runtime.hero_fireball_v9 import create as doubled_bomb
        base_bomb(out/'bomb-replay/base', original)
        bomb = doubled_bomb(out/'bomb-replay/base/bomb.bin', out/'bomb-replay/resource')
        F.O.need((out/'bomb-replay/resource/bomb.bin').read_bytes() == before['bomb.bin'] and
                 bomb['radius'] == 60 and bomb['visible_diameter_multiplier'] == 2,
                 'Fresh doubled-bomb resource differs')
        stage = out/'Bomberman'
        stage.mkdir()
        for name, raw in before.items():
            path = stage/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        for slot in F.REPLAY:
            raw = (out/'replay/animations'/f'{slot}.bin').read_bytes()
            F.O.need(raw == before[f'animations/{slot}.bin'], 'Fresh normal packet differs: '+slot)
            (stage/'animations'/f'{slot}.bin').write_bytes(raw)
        F.O.need(F.guard(stage)['files'] == before == F.guard(source)['files'],
                 'Complete owned80 source/output map must replay exact')
        report.update(passed=True, phase='complete', stage=str(stage),
            replay_SHA=F.O.sha((out/'replay/replay.json').read_bytes()),
            doubled_bomb_SHA=F.O.sha(before['bomb.bin']),
            actual_fresh_normal_packets=19, copied_unmodified_motion_packets=180,
            all288_required_RAW_exact=True, all80_scene_records_exact=True,
            fresh_support77=projection, compiled_native_visual_or_install_acceptance=False)
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        active = sys.exc_info()[1]
        checks = {}
        errors = []
        tests = [
            ('source_all_files_RAW_exact', lambda: F.source_files(source) == before),
            ('InputDelay_exact', lambda: (ROOT/'src/InputDelay.asm').read_bytes() == delay ==
                (ROOT/'smashremix/src/InputDelay.asm').read_bytes()),
            ('locked_original_ROM_exact', lambda: F.O.sha(original.read_bytes()) == original_sha),
            ('routine_code_exact', lambda: all((ROOT/n).is_file() and F.O.sha((ROOT/n).read_bytes()) == h
                for n, h in checked['profile']['routine_code_SHA256'].items())),
            ('fresh_support77_unchanged', lambda: report.get('fresh_support77') is None or
                Q.fingerprints(out/'support') == report['fresh_support77'])]
        for name, function in tests:
            try:
                checks[name] = bool(function())
            except BaseException as error:
                checks[name] = False
                errors.append(dict(check=name, error=repr(error)))
        report.update(protections=checks, protection_errors=errors)
        report['passed'] = report['passed'] and all(checks.values())
        (out/'export.json').write_bytes(F.O.encoded(report))
        if not all(checks.values()) and active is None:
            raise ValueError('Owned80 routine export protection failed')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
