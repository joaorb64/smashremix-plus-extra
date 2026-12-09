"""Small host-only C33 route refusals; never opens a native/source proof archive."""
import argparse
import ast
import builtins
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_public_pipeline_v1 as ROUTE
from scripts.rodman import crouch33_public_codec_v1 as CODEC
from scripts.rodman import crouch33_contract_v1 as C

LEGACY_COMMIT = '89c70aa85512b405e4422a11ce4b0c1dc54e6d93'
LEGACY_BLOB = '26f70ffc2df435ef647df85964548a09392491ff'
LEGACY_SHA256 = 'd137e93d6bf5c7f86e0692eac34925db26974f0c1b7bfe46259a7c5db2183b91'


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def module_file(name):
    stem = ROOT.joinpath(*name.split('.'))
    for candidate in (stem.with_suffix('.py'), stem/'__init__.py'):
        if candidate.is_file():
            return candidate
    return None


def import_closure(roots):
    """Literal local Python imports only; do not import their runtime bodies."""
    pending = list(roots); found = {}
    while pending:
        name = pending.pop()
        path = module_file(name)
        if path is None or path in found:
            continue
        imports = set()
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
            if isinstance(node, ast.Import):
                imports.update(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    parent = name.split('.') if path.name == '__init__.py' else name.split('.')[:-1]
                    parent = parent[:len(parent)-node.level+1]
                    base = '.'.join(parent + ([node.module] if node.module else []))
                else:
                    base = node.module or ''
                if base:
                    imports.add(base)
                    imports.update(base+'.'+a.name for a in node.names if a.name != '*')
        local = sorted({n for n in imports if module_file(n) is not None})
        found[path] = local
        pending.extend(local)
    return {p.relative_to(ROOT).as_posix(): dict(sha256=C.sha(p), local_imports=names)
            for p, names in sorted(found.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    scratch, output = a.scratch.absolute(), a.output.absolute()
    need(not os.path.lexists(scratch) and not os.path.lexists(output), 'Fresh scratch/report required')
    need(scratch.is_relative_to(ROUTE.ARTIFACTS) and output.is_relative_to(ROUTE.ARTIFACTS), 'Rodman artifacts only')
    need(not output.is_relative_to(scratch), 'Report must be outside scratch')
    pipeline_path = ROOT/'scripts/rodman_pipeline.py'
    current = pipeline_path.read_bytes()
    legacy_ref = LEGACY_COMMIT+':scripts/rodman_pipeline.py'
    head = subprocess.run(['git', 'show', legacy_ref], cwd=ROOT,
                          check=True, stdout=subprocess.PIPE).stdout
    blob = subprocess.run(['git', 'rev-parse', legacy_ref], cwd=ROOT, check=True,
                          text=True, stdout=subprocess.PIPE).stdout.strip()
    need(blob == LEGACY_BLOB and hashlib.sha256(head).hexdigest() == LEGACY_SHA256,
         'Pinned original legacy pipeline blob/RAW identity differs')
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, check=True,
                            text=True, stdout=subprocess.PIPE).stdout.strip()
    inserted = (b'    from scripts.rodman.crouch33_public_pipeline_v1 import preflight as c33_preflight\n'
                b'    if c33_preflight(args, PACKAGE) is not None:\n'
                b'        from scripts.rodman.crouch33_public_pipeline_v1 import run as c33_run\n'
                b'        return c33_run(args, PACKAGE)\n')
    normalized = current.replace(b'\r\n', b'\n')
    need(normalized.count(inserted) == 1, 'Exact one early C33 hook required')
    stripped = normalized.replace(inserted, b'', 1)
    need(stripped == head.replace(b'\r\n', b'\n'), 'Removing only hook must reproduce pinned legacy source')
    current_ast, head_ast = ast.parse(current), ast.parse(head)
    run_node = next(n for n in current_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
    need(isinstance(run_node.body[0], ast.ImportFrom) and isinstance(run_node.body[1], ast.If), 'Expected early import/if')
    reduced = copy.deepcopy(current_ast)
    next(n for n in reduced.body if isinstance(n, ast.FunctionDef) and n.name == 'run').body[:2] = []
    need(ast.dump(reduced, include_attributes=False) == ast.dump(head_ast, include_attributes=False), 'Legacy entire-module AST differs')
    spec = importlib.util.spec_from_file_location('_rodman_c33_host_hook', pipeline_path)
    shared = importlib.util.module_from_spec(spec); spec.loader.exec_module(shared)
    actual_before = C.inventory(ROUTE.PACKAGE)
    need(len(actual_before) == 63, 'Actual current63 subject required')
    scratch.mkdir(parents=True, exist_ok=False)
    defaults = dict(create=False, author_signatures=False, kit_study=None, kit_native_proof=None,
                    tilt_install_staged=None, tilt_backup63=None, crouch_backup63=None,
                    source=ROUTE.DEFAULT_SOURCE, stage_only=True, result_output=None)
    private = scratch/'raw-private33'; private.mkdir()
    (private/'source-manifest.json').write_bytes(C.encode(dict(blend_sha256=C.SOURCE, editable_source_Action_count=33)))
    (private/'crouch-source.json').write_bytes(C.encode(dict(schema=C.SCHEMA, source_sha256=C.SOURCE)))
    public = scratch/'pending-public33'; public.mkdir()
    (public/'source-manifest.json').write_bytes(C.encode(dict(public_source=dict(schema=ROUTE.PUBLIC_MARKER))))
    (public/'crouch-source.json').write_bytes(C.encode(dict(schema=CODEC.SCHEMA)))
    stale = scratch/'stale-native-marker33'; stale.mkdir()
    (stale/'source-manifest.json').write_bytes(C.encode(dict(public_source=dict(schema=ROUTE.PUBLIC_MARKER, native_sha256='0'*64))))
    (stale/'crouch-source.json').write_bytes(C.encode(dict(schema=CODEC.SCHEMA, full_native_sha256='0'*64)))
    fixtures = {p.relative_to(scratch).as_posix(): C.sha(p) for p in scratch.rglob('*') if p.is_file()}
    armed = False; write_attempts = []
    def audit(event, values):
        if not armed:
            return
        writes = event in {'os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.link', 'os.symlink', 'os.chmod', 'os.truncate'}
        if event == 'open':
            mode, flags = values[1:3]
            writes = ((type(mode) is str and any(c in mode for c in 'wax+')) or
                      (type(flags) is int and bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC|os.O_EXCL))))
        if writes:
            write_attempts.append(dict(event=event, arguments=repr(values)))
            raise AssertionError('Preflight attempted a filesystem write')
    sys.addaudithook(audit)
    original_import = builtins.__import__
    legacy = {'scripts.rodman.tilt_pipeline', 'scripts.rodman.visual_pipeline',
              'scripts.rodman.kit_pipeline', 'scripts.rodman.signature_pipeline'}
    cases = [('actual-current63', ROUTE.PACKAGE, {}, False),
             ('raw-private33', private, {}, True), ('pending-public33', public, {}, True),
             ('stale-native-marker33-pending-pins', stale, {}, True)]
    for key in ('create', 'author_signatures', 'kit_study', 'kit_native_proof', 'tilt_install_staged', 'tilt_backup63', 'crouch_backup63', 'source'):
        value = True if key in ('create', 'author_signatures') else scratch/'never-read-override'
        cases.append(('override-'+key, public, {key: value}, True))
    rows = []
    for name, package, changes, refuses in cases:
        calls = []
        def guarded_import(module, globals=None, locals=None, fromlist=(), level=0):
            if module in legacy:
                calls.append(module)
                stub = types.ModuleType(module)
                stub.run = lambda args: dict(legacy_route=module, native_or_export_executed=False)
                return stub
            return original_import(module, globals, locals, fromlist, level)
        fn = types.FunctionType(shared.run.__code__, dict(shared.run.__globals__, PACKAGE=package))
        args = types.SimpleNamespace(**dict(defaults, **changes))
        armed = True
        try:
            with patch('builtins.__import__', guarded_import):
                result = fn(args)
            need(not refuses and result['native_or_export_executed'] is False, 'C33 refusal fell through')
            need(calls == ['scripts.rodman.visual_pipeline'], 'Actual63 legacy route changed')
            rows.append(dict(case=name, refused=False, legacy_imports=calls, filesystem_write_attempts=0))
        except ValueError as exc:
            need(refuses and not calls, 'Public/private C33 reached a legacy route')
            rows.append(dict(case=name, refused=True, reason=str(exc), legacy_imports=calls, filesystem_write_attempts=0))
        finally:
            armed = False
    need(not write_attempts and C.inventory(ROUTE.PACKAGE) == actual_before, 'Input/write protection differs')
    need({p.relative_to(scratch).as_posix(): C.sha(p) for p in scratch.rglob('*') if p.is_file()} == fixtures, 'Minimal negative fixtures changed')
    tracked = set(subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout.decode().split('\0'))
    tiers = {
        'preflight_and_normal_repeat': ['scripts.rodman.crouch33_public_pipeline_v1'],
        'stage_and_owned_export': ['scripts.rodman.stage_crouch33_public_v1', 'scripts.rodman.export_crouch33_public_v1'],
        'later_static_compiled23_reader': ['scripts.rodman.crouch33_public_compiled_v1'],
    }
    closures = {name: import_closure(roots) for name, roots in tiers.items()}
    result = dict(schema='rodman-c33-public-preflight-host-refusals-v2', passed=True,
        helper_sha256=C.sha(__file__), pipeline_hook_sha256=C.sha(pipeline_path),
        legacy_HEAD=LEGACY_COMMIT, current_HEAD=commit, legacy_pipeline_blob=LEGACY_BLOB,
        legacy_pipeline_RAW_sha256=LEGACY_SHA256,
        removing_only_hook_reproduces_pinned_legacy_source_and_entire_AST=True, cases=rows,
        cases_count=len(rows), filesystem_write_attempts=write_attempts, current63_RAW_unchanged=True,
        minimal_refusal_fixture_RAW=fixtures, positive_public75_pins_or_qualification_fabricated=False,
        stale_native_marker_refusal_boundary='Current actual native/root pins remain pending; no post-pin stale-authority semantic credit.',
        actual_native_and_root_pins=[CODEC.NATIVE_SHA, CODEC.ROOT_REVIEW_SHA],
        large_source_or_native_archives_decoded=False, native_Blender_ROM_or_export_executed=False,
        literal_project_import_closures=closures,
        required_untracked_by_tier={k: sorted(n for n in v if n not in tracked) for k, v in closures.items()},
        import_closure_scope='Literal local Python imports and relative imports; external locked dependencies are not source files. Dynamic file-loader paths are not an owned-public direct import and remain separately frozen native35.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as stream: stream.write(C.encode(result))
    print(C.encode(dict(passed=True, rows=len(rows), report=str(output), report_sha256=C.sha(output),
        helper_sha256=C.sha(__file__), hook_sha256=C.sha(pipeline_path), required_untracked_by_tier=result['required_untracked_by_tier'])).decode())


if __name__ == '__main__':
    main()
