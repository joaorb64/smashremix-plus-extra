"""Check one captured Blitz ROM, its exact export and matched symbols offline."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True, help='Successful captured build.json')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    build_path = args.build.resolve()
    build = json.loads(build_path.read_text(encoding='utf-8-sig'))
    export = json.loads(Path(build['export_manifest']).read_text(encoding='utf-8-sig'))
    report_path = Path(export['exporter_report'])
    report = json.loads(report_path.read_text())
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    rom, symbols = Path(build['captured_rom']), Path(build['symbols'])
    digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    if digest(rom) != build['rom_sha256'].lower():
        raise ValueError('Captured ROM no longer matches its build manifest')
    if digest(symbols) != build['symbols_sha256'].lower():
        raise ValueError('Captured symbols no longer match their build manifest')
    steps = [
        ('boot-integrity', ['scripts/blitz/boot_check.py', '--rom', str(rom),
            '--symbols', str(symbols), '--output-dir', str(output/'boot')]),
        ('boot-check-regressions', ['-m', 'unittest', 'discover', '-s', 'tests',
            '-p', 'test_blitz_boot.py', '-v']),
        ('source-lock', ['scripts/blitz/fetch_sources.py', '--verify-only']),
        ('moves', ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_blitz_moves.py', '-v']),
        ('installation', ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_blitz_pipeline.py', '-v']),
        ('native-format', ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_blitz_humanoid_*.py', '-v']),
        ('presentation', ['-m', 'unittest', 'discover', '-s', 'scripts/blitz', '-p', 'test_presentation.py', '-v']),
        ('team-uniforms', ['-m','unittest','tests.test_blitz_uniforms','tests.test_blitz_uniform_runtime','-v']),
        ('compiled-resources', ['scripts/blitz/validate_rom.py', '--rom', str(rom), '--symbols', str(symbols),
            '--export-report', str(report_path), '--processed-package', build['processed_package'],
            '--require-identity', '--output-dir', str(output/'resources')]),
        ('compiled-runtime', ['tests/test_blitz_runtime.py', '--rom', str(rom), '--symbols', str(symbols)]),
    ]
    results = []
    for name, command in steps:
        completed = subprocess.run([sys.executable, *command], cwd=ROOT, capture_output=True,
                                   text=True, timeout=300)
        log = output/f'{name}.log'
        log.write_text(completed.stdout+completed.stderr, encoding='utf-8')
        results.append(dict(check=name, passed=completed.returncode == 0,
                            exit_code=completed.returncode, log=str(log)))
        print(f'{name}: {"PASS" if completed.returncode == 0 else "FAIL"} ({log})', flush=True)
    canonical_input = ROOT/'smashremix/src/InputDelay.asm'
    input_clean = digest(ROOT/'src/InputDelay.asm') == digest(canonical_input)
    source_unchanged = digest(ROOT/'extra_characters/Blitz/blitz.blend') == report['source_blend_sha256']
    result = dict(recorded_utc=datetime.now(timezone.utc).isoformat(), build_manifest=str(build_path),
        rom=str(rom), rom_sha256=digest(rom), symbols_sha256=digest(symbols),
        source_blend_sha256=report['source_blend_sha256'], source_unchanged=source_unchanged,
        canonical_input_delay=input_clean, checks=results,
        offline_checks_passed=all(r['passed'] for r in results) and input_clean and source_unchanged,
        live_gameplay_accepted=False,
        live_limitation='Live gameplay is outside this offline verification; no emulator is invoked')
    (output/'validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['offline_checks_passed'] else 1)


if __name__ == '__main__':
    main()
