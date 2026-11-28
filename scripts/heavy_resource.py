"""Run one bounded heavy job using the shared cross-chat resource lease."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--task', required=True)
    ap.add_argument('--timeout', type=int, default=7200)
    ap.add_argument('--resource', choices=('smashremix-heavy','project64'), default='smashremix-heavy')
    ap.add_argument('command', nargs=argparse.REMAINDER)
    args = ap.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        ap.error('Supply a command after --')
    root = Path(os.environ['USERPROFILE']) / '.codex/resource-locks'
    root.mkdir(parents=True, exist_ok=True)
    lease = root / f'{args.resource}.lock'
    owner = root / f'{args.resource}.owner.json'
    deadline = time.monotonic() + args.timeout
    handle = None
    waiting_message = False
    while handle is None:
        if time.monotonic() >= deadline:
            raise TimeoutError('Timed out waiting for shared heavy resource; no job was terminated')
        try:
            candidate = lease.open('a+b')
            candidate.seek(0, 2)
            if candidate.tell() == 0:
                candidate.write(b'\0'); candidate.flush()
            candidate.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(candidate.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(candidate.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            handle = candidate
        except OSError:
            if 'candidate' in locals():
                candidate.close()
            if not waiting_message:
                print('Waiting for shared heavy-resource lease; other job is preserved.', flush=True)
                waiting_message = True
            time.sleep(1)
    metadata = dict(owner='Blitz', task=args.task, pid=os.getpid(),
                    started_utc=datetime.now(timezone.utc).isoformat(), cwd=os.getcwd())
    try:
        owner.write_text(json.dumps(metadata, indent=2)+'\n')
        environment = dict(os.environ, OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2',
                           MKL_NUM_THREADS='2', NUMEXPR_NUM_THREADS='2',
                           BLITZ_HEAVY_LOCK_HELD='1', PYTHONDONTWRITEBYTECODE='1')
        if Path(command[0]).name.lower() == 'blender.exe' and '--threads' not in command:
            command = [command[0], '--threads', '2', *command[1:]]
        flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0
        print(f'Acquired heavy-resource lease: {args.task}', flush=True)
        started = time.monotonic()
        process = subprocess.Popen(command, env=environment, creationflags=flags, stdout=sys.stdout, stderr=sys.stderr)
        if os.name == 'nt':
            import ctypes
            # Limit only our child; descendants inherit this affinity.
            ctypes.windll.kernel32.SetProcessAffinityMask(int(process._handle), 3)
        metadata['child_pid'] = process.pid
        owner.write_text(json.dumps(metadata, indent=2)+'\n')
        try:
            result = process.wait(timeout=max(1, deadline-time.monotonic()))
        except subprocess.TimeoutExpired:
            # Only the process tree created by this lease may be stopped.
            if os.name == 'nt':
                subprocess.run(['taskkill.exe','/PID',str(process.pid),'/T','/F'], capture_output=True)
            else:
                process.terminate()
            process.wait(timeout=15)
            raise TimeoutError(f'Owned job exceeded {args.timeout}s: {args.task}')
        print(f'Heavy job finished: {args.task}, exit={result}, seconds={time.monotonic()-started:.1f}', flush=True)
        raise SystemExit(result)
    finally:
        try:
            if json.loads(owner.read_text()).get('pid') == os.getpid():
                owner.unlink()
        except (OSError, ValueError):
            pass
        handle.close()


if __name__ == '__main__':
    main()
