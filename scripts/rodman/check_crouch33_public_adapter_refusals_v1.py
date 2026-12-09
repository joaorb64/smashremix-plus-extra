"""Host-only pending-pin refusal controls; no ROM/native/build work is allowed."""
import argparse
import importlib.util
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman import crouch33_public_codec_v1 as CODEC


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.absolute()
    if os.path.lexists(output) or not output.is_relative_to(ROOT/'artifacts/rodman'):
        raise ValueError('Fresh Rodman artifact report required')
    if CODEC.NATIVE_SHA is not None or CODEC.ROOT_REVIEW_SHA is not None:
        raise ValueError('This historical pending-pin control requires the real pending None pins')
    before = C.inventory(ROOT/'extra_characters/Rodman')
    if len(before) != 63:
        raise ValueError('Actual current predecessor63 required')
    modules = {}
    for name in ('build_crouch33_public_v1', 'verify_crouch33_public_heap_v1'):
        path = ROOT/'scripts/rodman'/(name+'.py')
        spec = importlib.util.spec_from_file_location('_rodman_host_'+name, path)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        modules[name] = module
    full = ROOT/'artifacts/rodman/defensive-crouch-source33-v7'
    capture = ROOT/'artifacts/rodman/builds/20261128-081437-256159'
    targets = {name: output.with_name(name+'-must-remain-absent') for name in modules}
    if any(os.path.lexists(p) for p in targets.values()):
        raise FileExistsError('Fresh refusal outputs required')
    armed = False; reads = []; writes = []; calls = []
    def audit(event, values):
        if not armed:
            return
        writing = event in {'os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.link', 'os.symlink', 'os.chmod', 'os.truncate'}
        if event == 'open':
            path, mode, flags = values
            if isinstance(path, (str, bytes)):
                reads.append(os.fsdecode(path))
            writing = ((type(mode) is str and any(c in mode for c in 'wax+')) or
                       (type(flags) is int and bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC|os.O_EXCL))))
        if writing:
            writes.append(dict(event=event, arguments=repr(values)))
            raise AssertionError('Early adapter refusal attempted a filesystem write')
    sys.addaudithook(audit)
    def forbidden(*args, **kwargs):
        calls.append('forbidden-resource-or-native-boundary')
        raise AssertionError('Pending pins reached path/ROM reader/native boundary')
    rows = []
    for name, module in modules.items():
        if name.startswith('build_'):
            argv = [str(Path(module.__file__)), '--package', str(ROOT/'extra_characters/Rodman'),
                '--repeat', str(full/'matched-export-v1/crouch-export.json'), '--repeat-sha256',
                'f0a55b59fde09437de0d5d852dde0bfa7a52a405a95a92692e9e28761974af69',
                '--baseline-capture', str(capture), '--output', str(targets[name])]
            boundary = 'real'
        else:
            argv = [str(Path(module.__file__)), '--capture', str(capture), '--output', str(targets[name])]
            boundary = 'CapturedCrouch33Public75'
        for lease_flag in (False, True):
            read_start, call_start = len(reads), len(calls)
            env = dict(os.environ)
            env.pop('BLITZ_HEAVY_LOCK_HELD', None)
            if lease_flag:
                # Refusal-only test stimulus; this does not acquire a lease.
                # The forbidden boundary/write audit makes heavy work impossible.
                env['BLITZ_HEAVY_LOCK_HELD'] = '1'
            armed = True
            try:
                with patch.dict(os.environ, env, clear=True), patch.object(sys, 'argv', argv), patch.object(module, boundary, forbidden):
                    module.main()
                raise AssertionError('Pending adapter unexpectedly accepted')
            except (RuntimeError, ValueError) as error:
                expected = 'Actual native/root review remains pending' if lease_flag else 'Existing sole root lease required'
                if expected not in str(error):
                    raise
                if reads[read_start:] or calls[call_start:] or writes:
                    raise AssertionError('Refusal performed resource reads/writes or native calls')
                rows.append(dict(adapter=name, host_gate_flag_supplied=lease_flag,
                    actual_resource_lease_acquired=False, refused=True, reason=str(error),
                    input_or_ROM_files_opened=[], native_or_reader_boundary_calls=[], outputs_created=False))
            finally:
                armed = False
    if C.inventory(ROOT/'extra_characters/Rodman') != before or any(os.path.lexists(p) for p in targets.values()):
        raise AssertionError('Refusal changed current63 or created an output')
    result = dict(schema='rodman-c33-public-adapters-pending-host-refusals-v1', passed=True,
        rows=rows, cases=4, helper_sha256=C.sha(__file__),
        adapter_helpers_RAW={name:C.sha(module.__file__) for name,module in modules.items()},
        actual_pending_pins=[CODEC.NATIVE_SHA,CODEC.ROOT_REVIEW_SHA],
        no_files_opened_while_adapters_executed=True, filesystem_write_attempts=writes,
        reader_native_or_export_calls=calls, current63_RAW_unchanged=True,
        outputs_absent={name:str(path) for name,path in targets.items()},
        source_or_native_archives_decoded=False, build_or_native_accepted=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as stream:
        stream.write(C.encode(result))
    print(C.encode(dict(passed=True,cases=4,report=str(output),report_sha256=C.sha(output),
        helper_sha256=C.sha(__file__),adapter_helpers_RAW=result['adapter_helpers_RAW'])).decode())


if __name__ == '__main__':
    main()
