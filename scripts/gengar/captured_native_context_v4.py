"""Constructor-only entrypoint for the reviewed actual R3 Gengar KneeBend observer.

V1/V2 and native engine845 remain immutable. This entrypoint only authorizes the
exact accepted captured readback, prior Dash case and observer; V2's existing adapted V1 tree
still supplies all input/readback guards and the metadata-only constructor path.
The case is directAPI evidence, never Man/controller/terrain acceptance.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
V2 = Path(__file__).with_name('captured_native_context_v2.py')
V2_SHA = '877f9049a3972ab754edac13cba3d302ba05bda98173563514f88265bc9e2b68'
READBACK = ROOT/'artifacts/gengar-current-full29-captured-readback-20261210-v2/captured-Gengar-readback.json'
READBACK_SHA = '1c60c1c46eaca782f1e90bb0181706b268ab01922df3d36a734f1441f1c3b025'
OBSERVER = ROOT/'artifacts/gengar-native-clock-preparation-20261210-v1/observe_native_kneebend_jump_clock_direct_v1.py'
OBSERVER_SHA = 'c2a2378aeedd1495f10224e6d22c0152bbe6c8116d522a4073dd1b2af676b997'
CAPTURE = ROOT/'artifacts/near-completion-full29-20261210-r3'
DASH = ROOT/'artifacts/gengar-current-native-Dash-first-clock-20261210-v1'
DASH_RECEIPT = DASH/'dash-direct-first-clock/native-Dash-first-clock.json'
DASH_SHA = '6f3b31458726fd467280865f4261180a34d731a6c94a4d58e1bb25ce8be11450'
DASH_CONTEXT = DASH/'native-battle-context.json'
DASH_CONTEXT_SHA = '182538416ba31a15cf43ba27ea26cd04c78cef077eaae8ba36ce2b46bb7e8866'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    # No readback-only switch exists here; no arbitrary observer is accepted.
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('capture', 'authority', 'output', 'observer'):
        p.add_argument('--'+name, type=Path, required=True)
    for name in ('rom-sha256', 'symbols-sha256', 'observer-sha256'):
        p.add_argument('--'+name, required=True)
    a = p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    need(sha(V2) == V2_SHA and sha(READBACK) == READBACK_SHA,
         'Frozen V2 and actual accepted readback required')
    need(a.capture.absolute() == CAPTURE and a.authority.absolute() == CAPTURE/'Gengar-capture-authority.json',
         'Only exact accepted R3 capture/authority can construct this case')
    need(a.observer.absolute() == OBSERVER and a.observer_sha256 == OBSERVER_SHA == sha(OBSERVER),
         'Only exact reviewed enabled direct KneeBend observer is authorized')
    readback = json.loads(READBACK.read_bytes())
    need(readback['passed'] and readback['captured_inputs_unchanged']
         and readback['constructor_or_observer_executed'] is False
         and readback['ROM_sha256'] == a.rom_sha256
         and readback['symbols_sha256'] == a.symbols_sha256,
         'Actual passed readback and matching ROM/symbol identities required')
    need(sha(DASH_RECEIPT) == DASH_SHA and sha(DASH_CONTEXT) == DASH_CONTEXT_SHA,
         'Exact passed prior direct Dash actor/observer evidence required')
    dash, context = json.loads(DASH_RECEIPT.read_bytes()), json.loads(DASH_CONTEXT.read_bytes())
    need(dash['passed'] and context['passed'] and all(context['protections'].values())
         and dash['readback_SHA256'] == READBACK_SHA and dash['ROM_sha256'] == a.rom_sha256
         and context['ROM_sha256'] == a.rom_sha256 and context['observation']['receipt_sha256'] == DASH_SHA,
         'Prior direct Dash context/observer/readback identity or protections differ')
    spec = importlib.util.spec_from_file_location('_gengar_immutable_actual_authority_v2', V2)
    v2 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = v2
    spec.loader.exec_module(v2)
    need(v2.AUTHORITY_SHA == v2.EARNED_AUTHORITY_SHA == readback['authority_SHA256'],
         'Exact actual Root authority pin required')
    tree, hits = v2.adapted_tree()
    ns = dict(__name__='_gengar_constructor_only_exact_direct_KneeBend_v4',
              __file__=str(Path(__file__).absolute()), _reviewed_authority_pin=v2.AUTHORITY_SHA,
              _actual_parent_pins=v2.PARENTS, _validate_actual_authority=v2.validate_actual_authority,
              _actual_rom_name=v2.rom_name, _actual_file_ids=v2.file_ids)
    exec(compile(tree, str(v2.V1)+'::<actual-R3-constructor-only-exact-observer>', 'exec'), ns)
    original_argv = sys.argv
    try:
        # Reconstruct a clean CLI rather than forwarding unspecified switches.
        sys.argv = [str(Path(__file__).absolute()), '--capture', str(a.capture),
                    '--authority', str(a.authority), '--output', str(a.output),
                    '--rom-sha256', a.rom_sha256, '--symbols-sha256', a.symbols_sha256,
                    '--observer', str(OBSERVER), '--observer-sha256', OBSERVER_SHA]
        ns['main']()
    finally:
        sys.argv = original_argv
        need(sha(V2) == V2_SHA and sha(v2.V1) == v2.V1_SHA
             and sha(READBACK) == READBACK_SHA and sha(OBSERVER) == OBSERVER_SHA
             and sha(DASH_RECEIPT) == DASH_SHA and sha(DASH_CONTEXT) == DASH_CONTEXT_SHA,
             'Frozen constructor/readback/observer changed')


if __name__ == '__main__':
    main()
