"""Serialize heavy character jobs across local Smash Remix checkouts.

Uses the shared Windows FileShare.None lease agreed with the Boris/Blitz chats.
The lock file persists; the open handle is the lease. Never remove a lock to
steal ownership. Child processes run below normal priority with bounded thread
counts, and a timeout terminates only the launched job's process tree.
"""
from __future__ import annotations
import argparse
import ctypes
from ctypes import wintypes
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def acquire(path: Path, wait: float):
    if os.name != "nt":
        raise RuntimeError("the shared FileShare.None resource lease requires Windows")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    deadline, reported = time.monotonic() + wait, False
    while True:
        handle = kernel.CreateFileW(str(path), 0xC0000000, 0, None, 4, 0x80, None)
        if handle != ctypes.c_void_p(-1).value:
            return kernel, handle
        error = ctypes.get_last_error()
        if error not in (32, 33):
            raise ctypes.WinError(error)
        if not reported:
            print(f"Waiting for shared Smash Remix resource lease: {path}", flush=True)
            reported = True
        if time.monotonic() >= deadline:
            raise TimeoutError("shared resource remains leased; no ownership was stolen")
        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--wait", type=float, default=900)
    parser.add_argument("--owner", default="Gengar animation and flight implementation")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("a child command is required after --")
    directory = Path.home() / ".codex/resource-locks"
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / "smashremix-heavy.lock"
    owner_path = directory / "smashremix-heavy.owner.json"
    kernel, handle = acquire(lock, args.wait)
    owner = dict(owner=args.owner, phase=args.phase, pid=os.getpid(), cwd=str(Path.cwd()),
                 acquired_utc=dt.datetime.now(dt.timezone.utc).isoformat(), command=command)
    child = None
    try:
        owner_path.write_text(json.dumps(owner, indent=2) + "\n")
        env = dict(os.environ)
        for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            env[key] = "2"
        child = subprocess.Popen(command, env=env, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        owner["child_pid"] = child.pid
        owner_path.write_text(json.dumps(owner, indent=2) + "\n")
        print(f"Leased heavy resources for {args.phase}, child PID {child.pid}", flush=True)
        try:
            code = child.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill.exe", "/PID", str(child.pid), "/T", "/F"], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            child.wait()
            raise TimeoutError(f"{args.phase} exceeded {args.timeout:g}s; its process tree was stopped")
        raise SystemExit(code)
    finally:
        if child is not None and child.poll() is None:
            subprocess.run(["taskkill.exe", "/PID", str(child.pid), "/T", "/F"], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Keep the last owner's phase as a diagnostic, clearly mark release.
        owner["released_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        owner_path.write_text(json.dumps(owner, indent=2) + "\n")
        kernel.CloseHandle(handle)


if __name__ == "__main__":
    main()
