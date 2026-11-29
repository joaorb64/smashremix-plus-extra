"""Isolated process-lifecycle regression; earns no source/native/build credit."""
import argparse
import ast
import copy
import ctypes
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import time
from types import SimpleNamespace as NS
import uuid


def main():
    if os.name != 'nt' or os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Windows and existing sole coordinator lease required')
    p = argparse.ArgumentParser()
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    source = a.candidate.read_bytes()
    need_hash = 'b338d0b1b21340f3e3480a37ab3eb4cd7f9b1354da8329efa1eda0389d7aad98'
    assert hashlib.sha256(source).hexdigest() == need_hash
    step = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == 'step')
    compiled = compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(step)], type_ignores=[])), str(a.candidate), 'exec')
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
    result = dict(schema='zangief-real-owned-process-cleanup-regression-v3', pass_all=False,
        candidate_sha256=need_hash, helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), source_native_or_build_qualified=False, cases=[])
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateEventW.argtypes = [W.LPVOID, W.BOOL, W.BOOL, W.LPCWSTR]
    kernel.CreateEventW.restype = W.HANDLE
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = W.HANDLE
    kernel.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
    kernel.WaitForSingleObject.restype = W.DWORD
    kernel.CloseHandle.argtypes = [W.HANDLE]
    kernel.CloseHandle.restype = W.BOOL
    handles = []
    owned_processes = []
    def save():
        (a.output / 'process-regression.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    def require(ok,message):
        if not ok:raise ValueError(message)
    def namespace(name, proxy=subprocess, encoder=None):
        folder = a.output / name; folder.mkdir()
        calls = []
        scope = dict(B=NS(assert_frozen=lambda *args: calls.append('freeze')),
            C=NS(encode=encoder or (lambda value: (json.dumps(value, indent=2) + '\n').encode()), sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest(), need=require, PACKAGE=Path.cwd()/'extra_characters/Zangief'),
            PACKAGE=Path.cwd() / 'extra_characters/Zangief', folder=folder, record={}, ROOT=Path.cwd(),
            env=dict(os.environ), flags=flags, os=os, subprocess=proxy, datetime=datetime, timezone=timezone,
            traceback=traceback,time=time,sys=sys,steps=[])
        exec(compiled, scope)
        return scope['step'], folder, calls
    sentinel = None
    try:
        f, folder, calls = namespace('normal0')
        f('phase', [sys.executable, '-u', '-c', "print('owned success',flush=True)"], timeout=3)
        assert len(calls) == 2 and not (folder / 'phase.timeout-cleanup.json').exists()
        result['cases'].append(dict(name='normal0', pass_all=True))
        f, folder, calls = namespace('nonzero7')
        try:
            f('phase', [sys.executable, '-u', '-c', 'import sys;sys.exit(7)'], timeout=3)
            raise AssertionError('Nonzero phase falsely passed')
        except ValueError as error:
            assert 'failed' in str(error) and 'preserve' in str(error)
        assert len(calls) == 2 and not (folder / 'phase.timeout-cleanup.json').exists()
        result['cases'].append(dict(name='nonzero7', pass_all=True))

        # Only these newly created processes belong to this test. No inventory,
        # global name match or existing process is ever targeted.
        sentinel = subprocess.Popen([sys.executable, '-u', '-c', 'import sys;sys.stdin.buffer.read(1)'],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        event_name = 'Local\\ZangiefOwnedRegression_' + uuid.uuid4().hex
        ready = kernel.CreateEventW(None, True, False, event_name); assert ready
        handles.append(ready)
        captured = {}
        child_code = '''import os,sys,subprocess,json,ctypes
from ctypes import wintypes as W
child=subprocess.Popen([sys.executable,'-u','-c',"import os,sys,json;print(json.dumps({'real_pid':os.getpid()}),flush=True);sys.stdin.buffer.read(1)"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
real_child=json.loads(child.stdout.readline())['real_pid']
print(json.dumps({'real_python_pid':os.getpid(),'grandchild_launcher_pid':child.pid,'grandchild_real_pid':real_child}),flush=True)
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.OpenEventW.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];k.OpenEventW.restype=W.HANDLE
k.SetEvent.argtypes=[W.HANDLE];k.SetEvent.restype=W.BOOL
h=k.OpenEventW(2,False,sys.argv[1]);assert h and k.SetEvent(h)
child.wait()
'''
        tree_folder = a.output / 'real_tree'
        def owned_popen(*args, **kwargs):
            proc = subprocess.Popen(*args, **kwargs)
            owned_processes.append(proc)
            original_wait = proc.wait
            first = True
            def synchronized_wait(timeout=None):
                nonlocal first
                if first:
                    first = False
                    assert kernel.WaitForSingleObject(ready, 3000) == 0, 'Owned child startup inconclusive'
                    payload = json.loads((tree_folder / 'phase.stdout.log').read_text().strip())
                    captured.update(payload, retained_root_pid=proc.pid)
                    for pid in set(payload.values()):
                        handle = kernel.OpenProcess(0x00100000 | 0x1000, False, pid)
                        assert handle, 'Cannot retain exact owned child handle'
                        handles.append(handle)
                        captured.setdefault('retained_child_handles', []).append(int(handle))
                return original_wait(timeout=timeout)
            proc.wait = synchronized_wait
            return proc
        proxy = NS(Popen=owned_popen, run=subprocess.run, TimeoutExpired=subprocess.TimeoutExpired)
        f, folder, calls = namespace('real_tree', proxy)
        try:
            f('phase', [sys.executable, '-u', '-c', child_code, event_name], timeout=0.5)
            raise AssertionError('Blocked owned tree falsely passed')
        except subprocess.TimeoutExpired:
            pass
        cleanup = json.loads((folder / 'phase.timeout-cleanup.json').read_text())
        assert cleanup['tree_kill_command_succeeded'] and cleanup['owned_root_closed_after_bounded_wait']
        assert len(calls) == 1 and cleanup['taskkill_argv'] == ['taskkill.exe', '/PID', str(captured['retained_root_pid']), '/T', '/F']
        assert all(kernel.WaitForSingleObject(handle, 3000) == 0 for handle in captured['retained_child_handles'])
        assert sentinel.poll() is None, 'Separate owned sentinel was affected'
        result['cases'].append(dict(name='real_venv_tree_timeout_and_separate_sentinel', pass_all=True,
            owned_pids={k:v for k,v in captured.items() if k != 'retained_child_handles'},
            all_retained_real_child_handles_closed=True, separate_sentinel_alive=True))

        for mode in ('already_exited_race', 'taskkill_nonzero', 'taskkill_raises_and_report_fails'):
            kill_calls = []
            class FakeChild:
                pid = 987654321
                returncode = None
                waits = 0
                def wait(self, timeout=None):
                    self.waits += 1
                    if self.waits == 1 or mode != 'already_exited_race':
                        raise subprocess.TimeoutExpired(['mock-only-no-OS-process'], timeout)
                    return 0
                def poll(self):
                    return 0 if mode == 'already_exited_race' else None
            def fake_run(argv, **kwargs):
                kill_calls.append(argv)
                if mode == 'taskkill_raises_and_report_fails':
                    raise OSError('deliberate mock cleanup failure')
                return NS(returncode=7)
            def broken_encode(value):
                raise OSError('deliberate mock report failure')
            proxy = NS(Popen=lambda *args, **kwargs: FakeChild(), run=fake_run, TimeoutExpired=subprocess.TimeoutExpired)
            f, folder, calls = namespace(mode, proxy, broken_encode if mode.endswith('report_fails') else None)
            try:
                f('phase', ['mock-only-no-OS-process'], timeout=0.5)
                raise AssertionError('Fake timeout falsely passed')
            except subprocess.TimeoutExpired as error:
                if mode.endswith('report_fails'):
                    assert len(error.__notes__) >= 2
            assert len(calls) == 1
            if mode == 'already_exited_race':
                assert not kill_calls
                cleanup = json.loads((folder / 'phase.timeout-cleanup.json').read_text())
                assert cleanup['tree_kill_skipped_owned_root_already_exited']
            elif mode == 'taskkill_nonzero':
                cleanup = json.loads((folder / 'phase.timeout-cleanup.json').read_text())
                assert cleanup['taskkill_returncode'] == 7 and not cleanup['tree_kill_command_succeeded']
                assert not cleanup['owned_root_closed_after_bounded_wait']
            result['cases'].append(dict(name=mode, pass_all=True, no_real_fake_PID_process_call=True))
        assert sentinel.poll() is None
        sentinel.stdin.close(); sentinel.wait(timeout=3)
        assert sentinel.returncode == 0
        result.update(pass_all=True, separate_sentinel_closed_normally=True,
            only_candidate_step_AST_executed=True, freeze_spies_isolated_from_actual_build=True)
        save()
    except BaseException:
        result['exception'] = traceback.format_exc(); save(); raise
    finally:
        # Failure guardian uses only retained Popen objects created by this harness.
        # Candidate cleanup must independently satisfy every unchanged success assertion.
        for proc in owned_processes:
            if proc.poll() is None:
                subprocess.run(['taskkill.exe','/PID',str(proc.pid),'/T','/F'],
                               creationflags=flags, timeout=15, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                proc.wait(timeout=15)
        if sentinel is not None and sentinel.poll() is None:
            sentinel.stdin.close()
            try:
                sentinel.wait(timeout=3)
            except subprocess.TimeoutExpired:
                subprocess.run(['taskkill.exe','/PID',str(sentinel.pid),'/T','/F'], creationflags=flags, timeout=15)
                sentinel.wait(timeout=3)
        for handle in handles:
            kernel.CloseHandle(handle)


if __name__ == '__main__':
    main()
