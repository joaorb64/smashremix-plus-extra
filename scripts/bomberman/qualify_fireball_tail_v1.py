"""Matched source53/Hero candidate gates, serially inside one existing lease."""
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
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--resource', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh qualification output required')
    capture, resource = a.capture.resolve(), a.resource.resolve()
    build = json.loads((capture / 'build.json').read_bytes())
    if sha(capture / 'ssb64asm_extra.z64') != build['rom_sha256'] or sha(capture / 'symbols.log') != build['symbols_sha256']:
        raise ValueError('Exact immutable capture required')
    if (capture / 'inputs/bomb.bin').read_bytes() != (resource / 'bomb.bin').read_bytes() or sha(resource / 'resource.json') != build['resource_report_sha256']:
        raise ValueError('Exact matching qualified effect resource required')
    a.output.mkdir(parents=True)
    out = a.output.resolve()
    common = ['--rom', str(capture / 'ssb64asm_extra.z64'), '--symbols', str(capture / 'symbols.log')]
    jobs = [
        ('callbacks', ROOT / 'scripts/bomberman/runtime/check_hero_fireball_v3.py',
         common + ['--layout', str(capture / 'inputs/bomb_fx_layout.asm'), '--output', str(out / 'callbacks.json')]),
        ('sprites', ROOT / 'tests/test_bomberman_sprite_runtime.py', common + ['--out', str(out / 'sprites.json')]),
        ('grab-bindings', ROOT / 'scripts/bomberman/audit_grab_bindings_v1.py',
         ['--capture', str(capture), '--predecessor-rom', str(ROOT / 'artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v1.z64'), '--output', str(out / 'grab-bindings.json')]),
        ('resource-boot', ROOT / 'scripts/bomberman/runtime/audit_capture.py', ['--capture', str(capture), '--output', str(out / 'resource-boot.json')]),
        ('motion-heap', ROOT / 'scripts/bomberman/runtime/verify_native_heap.py', common + ['--candidate-dir', str(capture / 'inputs'), '--output', str(out / 'motion-heap.json')]),
        ('gfx-state', ROOT / 'scripts/bomberman/runtime/check_fireball_gfx_state_v2.py', ['--resource', str(resource), '--output', str(out / 'gfx-state.json')]),
        ('native25-local', ROOT / 'scripts/bomberman/probe_grab_native25_v3.py',
         ['--capture', str(capture), '--mode', 'integer', '--output', str(out / 'native25-local')]),
    ]
    report = dict(schema='bomberman-matched-source53-six-phase-Hero-qualification-v1', passed=False,
                  rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'], steps=[],
                  native_actor_hidden_insertion_capture_Wait_dispatcher_GPU_or_gameplay_accepted=False)
    def save():
        (out / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    save()
    for name, helper, arguments in jobs:
        before = sha(helper)
        argv = [sys.executable, '-B', str(helper), *arguments]
        print(json.dumps(dict(step=name, argv=argv)), flush=True)
        with (out / (name + '.stdout.log')).open('wb') as stdout, (out / (name + '.stderr.log')).open('wb') as stderr:
            completed = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=900)
        report['steps'].append(dict(step=name, helper_sha256=before, helper_unchanged=sha(helper) == before,
                                    exit_code=completed.returncode))
        save()
        if completed.returncode or sha(helper) != before:
            raise RuntimeError('Matched qualification failed: ' + name + '; preserve ' + str(out))
    report['passed'] = True
    save()
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
