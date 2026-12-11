"""Disabled exact private512 constructor for one reviewed startup observer.

Uses frozen native845 initialization and the truthful scoped512 readback role.
No R3 metadata projection, arbitrary observer, readback-only shortcut, pose
repair or native API override. Root pins actual build/readback identities.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
READER = Path(__file__).with_name('captured_jump_startup_private_v1.py')
OBSERVER = Path(__file__).with_name('observe_jump_startup_private_v1.py')
CAPTURE = ROOT/'artifacts/gengar-unit-scale512-private-scoped-build-20261210-v1/capture'
READBACK = ROOT/'artifacts/gengar-unit-scale512-private-compiled-readback-20261210-v1/captured-Gengar-private512-readback.json'
EXPECTED_READER_SHA = '5d71c9df0382dc4acb5663edad17ffe5b5718c59c0feda523da959544544aebc'
EXPECTED_OBSERVER_SHA = '41688f283dd852febe670eeeb9488d2df02d3d558b303a3cda91c938fed81ea0'
EXPECTED_READBACK_SHA = '90bfb4be0800517d411e719c67b18177caabdda1f0a8f70748cd1feca1a546ea'
EXPECTED_BUILD_SHA = '9e688d99c350e62e7a4753511b4f412629a25a58aaab80689eb24b570dadd7c3'
EXPECTED_ROM_SHA = '411b50f45be8c42edb1eeb472dc092c12b21280df0103c0d05f6bb67a734283c'
EXPECTED_SYMBOLS_SHA = 'd9859a5f690f6d328835f85bb655d118da1a1cd942de1d1eeb7981b1fad74c98'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(all(p is not None for p in (EXPECTED_READER_SHA, EXPECTED_OBSERVER_SHA,
        EXPECTED_READBACK_SHA, EXPECTED_BUILD_SHA, EXPECTED_ROM_SHA, EXPECTED_SYMBOLS_SHA)),
        'Actual private capture/readback/observer review pending; constructor disabled')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole heavy lease required')
    need(args.capture.absolute() == CAPTURE and sha(READER) == EXPECTED_READER_SHA
         and sha(OBSERVER) == EXPECTED_OBSERVER_SHA and sha(READBACK) == EXPECTED_READBACK_SHA
         and sha(CAPTURE/'build.json') == EXPECTED_BUILD_SHA, 'Exact actual capture/readback/helpers required')
    record = json.loads(READBACK.read_bytes())
    need(record['passed'] and record['captured_inputs_unchanged']
         and not record['constructor_or_observer_executed']
         and record['parent_build_receipt_SHA256'] == EXPECTED_BUILD_SHA
         and record['ROM_sha256'] == EXPECTED_ROM_SHA and record['symbols_sha256'] == EXPECTED_SYMBOLS_SHA,
         'Genuine passed actual512 readback and matching compiled identities required')
    R = module(READER, '_gengar_actual_private512_readback_for_exact_startup_constructor')
    need((R.EXPECTED_BUILD_SHA, R.EXPECTED_ROM_SHA, R.EXPECTED_SYMBOLS_SHA)
         == (EXPECTED_BUILD_SHA, EXPECTED_ROM_SHA, EXPECTED_SYMBOLS_SHA),
         'Actual typed reader pins differ from this exact constructor')
    view = R.load_subject(CAPTURE, EXPECTED_ROM_SHA, EXPECTED_SYMBOLS_SHA)
    tree, hits = R.constructor_tree(view)
    original = ast.parse(R.ENGINE.read_bytes())
    def cpu_calls(t):
        return [ast.dump(n) for n in ast.walk(t) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                and n.func.value.id == 'q']
    need(cpu_calls(tree) == cpu_calls(original) and len(cpu_calls(tree)) == 75,
         'All75 original engine q.* native initialization expressions must remain exact')
    ns = dict(__name__='_gengar_actual_private512_constructor_only',
        __file__=str(R.ENGINE), _gengar_view=view)
    exec(compile(tree, str(R.ENGINE)+'::<actual-private512-metadata-only>', 'exec'), ns)
    original_argv = sys.argv
    protected = {str(p): sha(p) for p in (Path(__file__).absolute(), READER, OBSERVER,
        READBACK, CAPTURE/'build.json', R.ENGINE, R.BASE)}
    try:
        sys.argv = [str(R.ENGINE), '--capture', str(CAPTURE), '--output', str(args.output),
            '--rom-sha256', EXPECTED_ROM_SHA, '--symbols-sha256', EXPECTED_SYMBOLS_SHA,
            '--observer', str(OBSERVER), '--observer-sha256', EXPECTED_OBSERVER_SHA]
        ns['main']()
        context_path = args.output/'native-battle-context.json'
        context = json.loads(context_path.read_bytes())
        need(context['passed'] and all(context['protections'].values())
             and context['observation']['passed'], 'Actual direct native constructor/observer did not pass')
        note = dict(schema='gengar-private512-exact-constructor-entry-v1', passed=True,
            actual_build_SHA256=EXPECTED_BUILD_SHA, actual_readback_SHA256=EXPECTED_READBACK_SHA,
            actual_ROM_SHA256=EXPECTED_ROM_SHA, actual_symbols_SHA256=EXPECTED_SYMBOLS_SHA,
            actual_source_role=R.SOURCE_SCHEMA, native_context_SHA256=sha(context_path),
            observer_SHA256=EXPECTED_OBSERVER_SHA, metadata_AST=hits,
            all75_native_initialization_calls_unchanged=True,
            direct_API_only=True, Man_or_postGC_draw_floor_GPU_gameplay_accepted=False)
        (args.output/'exact-private512-constructor-entry.json').write_text(json.dumps(note, indent=2)+'\n')
    finally:
        sys.argv = original_argv
        need(all(sha(Path(p)) == h for p, h in protected.items()),
             'Exact constructor/readback/observer/engine inputs changed')


if __name__ == '__main__':
    main()
