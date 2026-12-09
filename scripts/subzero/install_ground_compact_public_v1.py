"""Protected public104 adoption with seven owned writes and a default repeat.

The coordinator must first qualify the public owned repeat and whole ROM/symbol
parity. The historical eight-write entry adopter remains unchanged. Rollback
touches only this transaction's successfully replaced package paths.
"""
import argparse
import ast
import importlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero import ground_compact_public_contract_v1 as LP

Q, C, OLD = LP.Q, LP.C, LP.Q.P
OWNED = Q.OVERLAYS | Q.ADDITIONS
MANIFEST = 'export-manifest.json'


def real(value, missing=False):
    value = Path(value).absolute()
    for parent in reversed([value, *value.parents]):
        try:
            info = parent.lstat()
        except FileNotFoundError:
            if missing:
                continue
            raise
        if parent.is_symlink() or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Owned regular path required: ' + str(parent))
    return value


def owned_target(canonical, name):
    if name not in OWNED:
        raise ValueError('Transaction cannot write an undeclared package path')
    path = real(canonical / name, missing=True)
    if not path.is_relative_to(canonical):
        raise ValueError('Owned target escapes canonical package')
    return path


def atomic(path, raw, on_replaced=None):
    path = real(path, missing=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=path.name + '.', suffix='.installing', dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
        if on_replaced is not None:
            on_replaced()
    finally:
        temp.unlink(missing_ok=True)


def pipeline_eligibility(source, canonical):
    """Check the real early dispatcher without replacing module PACKAGE."""
    module = importlib.import_module('scripts.subzero_pipeline')
    names = ('ground_compact_preflight', 'entry_low_ready_preflight', 'run_articulated_preflight')
    if (any(not callable(getattr(module, name, None)) for name in names)
            or not callable(getattr(module, 'export_ground_compact', None))):
        raise ValueError('Root-owned ground104 dispatcher must exist before adoption')
    main = ast.parse(inspect.getsource(module.main)).body[0]
    branches = {}
    for index, node in enumerate(main.body):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Call) and isinstance(node.test.func, ast.Name):
            name = node.test.func.id
            if name in names:
                if name in branches:
                    raise ValueError('Ambiguous duplicate owned dispatcher branch')
                branches[name] = (index, node)
    if set(branches) != set(names) or not (
            branches[names[0]][0] < branches[names[1]][0] < branches[names[2]][0]):
        raise ValueError('Actual main must dispatch ground104 before entry102 and RUN97')
    branch = branches[names[0]][1]
    if (len(branch.body) != 2 or not isinstance(branch.body[0], ast.Expr)
            or not isinstance(branch.body[0].value, ast.Call)
            or not isinstance(branch.body[0].value.func, ast.Name)
            or branch.body[0].value.func.id != 'export_ground_compact'
            or not isinstance(branch.body[1], ast.Return)):
        raise ValueError('Ground104 dispatcher must export and return before legacy guards')
    args = SimpleNamespace(stage_only=True, create_if_missing=False, source_candidate=None,
        install_staged=None, author_ice_shot=False, replace_ice_shot=False, grab_runtime=None,
        motion_audit=None, air_evidence=None, taunt_evidence=None, menu_evidence=None)
    if (module.ground_compact_preflight(args, package=source) is not True
            or module.ground_compact_preflight(args, package=canonical) is not False
            or module.entry_low_ready_preflight(args, package=canonical) is not True):
        raise ValueError('Dispatcher must select public104 and preserve the current public102 route')
    return module


def restore_written(canonical, backup, before, written):
    """Restore only written owned files; retain unrelated files/directories."""
    rows = []
    order = [name for name in reversed(written) if name != MANIFEST]
    if MANIFEST in written:
        order.append(MANIFEST)
    for name in order:
        row = dict(path=name, restored=False)
        try:
            target = owned_target(canonical, name)
            if name in before:
                raw = C.safe(backup, name).read_bytes()
                if C.digest(raw) != before[name]:
                    raise ValueError('Exact owned backup changed')
                atomic(target, raw)
                row['restored'] = C.sha(target) == before[name]
            else:
                if os.path.lexists(target):
                    if not target.is_file():
                        raise ValueError('New owned path became nonregular')
                    target.unlink()
                row['restored'] = not os.path.lexists(target)
        except BaseException as error:
            row['error'] = repr(error)
        rows.append(row)
    # Leave empty directories and every unrelated addition in place.
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'capture', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Existing sole heavy lease required')
    source, capture = real(args.package), real(args.capture)
    canonical = real(ROOT / 'extra_characters/SubZero')
    out = LP.fresh_output(args.output, [source, capture, canonical])
    selected = LP.guard(source)
    parity = LP.require_public_compile(capture, source)
    metadata = C.read(C.safe(capture, 'build.json'))
    before = OLD.guard(canonical)['RAW']
    if before != selected['profile']['predecessor102_RAW'] or len(before) != 102:
        raise ValueError('Actual complete canonical public102 predecessor required')
    changed = sorted(name for name, digest in selected['RAW'].items() if before.get(name) != digest)
    if set(changed) != OWNED or len(changed) != 7:
        raise ValueError('Only five overlays and two owned source additions may change')
    for name in Q.ADDITIONS:
        if os.path.lexists(canonical / name):
            raise ValueError('Do not overwrite a preexisting untracked addition: ' + name)
    delays = {name: C.sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if delays != metadata['canonical_InputDelay_SHA'] or len(set(delays.values())) != 1:
        raise ValueError('InputDelay differs from the actual public parity capture')
    pipeline_eligibility(source, canonical)
    protected = {str(path.resolve()): C.sha(path) for path in (
        Path(__file__), Path(LP.__file__), Path(Q.__file__), Path(OLD.__file__),
        ROOT / 'scripts/subzero_pipeline.py', ROOT / 'scripts/subzero/export_ground_compact_public_v1.py',
        capture / 'build.json', ROOT / 'src/InputDelay.asm', ROOT / 'smashremix/src/InputDelay.asm')}
    shared = {name: C.sha(ROOT / 'smashremix/roms' / name)
        if (ROOT / 'smashremix/roms' / name).is_file() else None
        for name in ('original_extra.z64', 'filename_overrides_extra.txt')}
    out.mkdir(parents=True, exist_ok=False)
    backup = out / 'before102'
    backup.mkdir()
    for name, digest in before.items():
        target = backup / name
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = C.safe(canonical, name).read_bytes()
        if C.digest(raw) != digest:
            raise ValueError('Canonical changed during complete102 backup')
        with target.open('xb') as stream:
            stream.write(raw)
    if OLD.guard(backup)['RAW'] != before:
        raise ValueError('Exact complete public102 backup failed')
    report = dict(schema='subzero-ground-compact-public104-protected-adoption-v1', passed=False,
        installed=False, backup=str(backup), before102_RAW=before, selected104_RAW=selected['RAW'],
        changed_paths=changed, compiled_public_capture=parity, root_review_sha256=LP.ROOT_REVIEW_SHA,
        full_SetStatus_GC_File_actor_terrain_scheduler_8Mi_RSP_GPU_or_manual_accepted=False)
    journal = dict(schema='subzero-ground-compact-seven-path-journal-v1', before102_RAW=before,
        selected104_RAW=selected['RAW'], order=[name for name in changed if name != MANIFEST] + [MANIFEST],
        written=[])
    written = []
    failure = None
    atomic(out / 'journal.json', C.encode(journal))
    try:
        if OLD.guard(canonical)['RAW'] != before or LP.guard(source)['RAW'] != selected['RAW']:
            raise ValueError('Source/predecessor changed before transaction')
        for name in journal['order']:
            raw = C.safe(source, name).read_bytes()
            if C.digest(raw) != selected['RAW'][name]:
                raise ValueError('Selected owned source changed')
            def replaced(name=name):
                written.append(name)
                journal['written'].append(name)
            atomic(owned_target(canonical, name), raw, replaced)
            atomic(out / 'journal.json', C.encode(journal))
        if LP.guard(canonical)['RAW'] != selected['RAW']:
            raise ValueError('Installed104 differs from the actually compiled public source')
        argv = [sys.executable, '-B', str(ROOT / 'scripts/subzero_pipeline.py'), '--stage-only']
        report['normal_pipeline_argv'] = argv
        started = time.time_ns()
        flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0
        with (out / 'pipeline.stdout.log').open('wb') as stdout, (out / 'pipeline.stderr.log').open('wb') as stderr:
            proc = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, creationflags=flags)
        report['normal_pipeline_exit_code'] = proc.returncode
        if proc.returncode:
            raise ValueError('Actual normal owned pipeline repeat failed; preserved logs')
        lines = (out / 'pipeline.stdout.log').read_text().splitlines()
        returned = json.loads(next(line for line in reversed(lines) if line.startswith('{')))
        repeat = real(returned['stage'])
        receipt = real(repeat.parent / 'export.json')
        if (not repeat.is_relative_to(ROOT / 'artifacts/subzero/exports')
                or returned['source_blend_sha256'] != Q.SOURCE
                or returned['matched_files'] != 104 or returned['active_clips'] != 61
                or receipt.stat().st_mtime_ns < started):
            raise ValueError('Actual ground104 pipeline must return a fresh nested package/receipt')
        exported = C.read(receipt)
        if (exported['schema'] != 'subzero-ground-compact-public104-matched-export-v1'
                or exported['passed'] is not True or exported['mode'] != 'owned-public104-repeat'
                or exported['root_review_sha256'] != LP.ROOT_REVIEW_SHA
                or exported['complete104_RAW_repeat_exact'] is not True
                or exported['input104_RAW'] != selected['RAW']
                or exported['complete104_RAW'] != selected['RAW'] or exported['inputs_unchanged'] is not True
                or LP.guard(repeat)['RAW'] != selected['RAW'] or LP.guard(canonical)['RAW'] != selected['RAW']):
            raise ValueError('Actual normal canonical pipeline did not reproduce every104 physical file')
        nested = exported['protected_readset_RAW']
        if type(nested) is not dict or any(C.sha(Path(path)) != digest for path, digest in nested.items()):
            raise ValueError('Default repeat consumed readset changed')
        if (OLD.guard(backup)['RAW'] != before or LP.guard(source)['RAW'] != selected['RAW']
                or LP.require_public_compile(capture, source) != parity
                or any(C.sha(Path(path)) != digest for path, digest in protected.items())
                or any((C.sha(ROOT / 'smashremix/roms' / name)
                    if (ROOT / 'smashremix/roms' / name).is_file() else None) != digest
                    for name, digest in shared.items())):
            raise ValueError('Backup/source/helper/InputDelay/capture/shared output changed')
        report.update(passed=True, installed=True, routine_pipeline_repeat=returned,
            routine_pipeline_receipt_sha256=C.sha(receipt), routine_complete104_RAW_exact=True,
            protected97_old_paths_RAW_exact=True, source65_sha256=Q.SOURCE,
            protected_inputs_RAW=protected, routine_repeat_readset_RAW=nested,
            shared_generated_outputs_unchanged=True)
    except BaseException as error:
        failure = error
        report.update(passed=False, installed=False,
            error=dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc()))
        report['rollback'] = restore_written(canonical, backup, before, written)
        report['rollback_owned_paths_restored'] = all(row['restored'] for row in report['rollback'])
        try:
            after = C.inventory(canonical)
            report['restored_complete102_after_failure'] = after == before
            report['unrelated_paths_observed_after_failure'] = {name: digest for name, digest in after.items() if name not in OWNED}
            report['unrelated_original_paths_unchanged'] = all(after.get(name) == digest for name, digest in before.items() if name not in OWNED)
            report['unrelated_additional_paths_left_intact'] = {name: digest for name, digest in after.items() if name not in before and name not in OWNED}
        except BaseException as restore_error:
            report['rollback_inventory_error'] = repr(restore_error)
    finally:
        report['written_paths'] = written
        journal['result_passed'] = report['passed']
        journal['rollback'] = report.get('rollback', [])
        atomic(out / 'journal.json', C.encode(journal))
        with (out / 'installation.json').open('xb') as stream:
            stream.write(C.encode(report))
    if failure is not None:
        raise failure
    print(C.encode(dict(passed=True, installed=True, files=104, changed=changed,
        source65_sha256=Q.SOURCE, full_actor_GPU_or_manual_accepted=False)).decode())


if __name__ == '__main__':
    main()
