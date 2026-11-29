"""Retained owned child for the two Mises export boundaries only.

Timeout cleanup targets only the retained live Popen root and its tree. No
process inventory, name matching, background service or fake native result.
"""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback


def run_owned_export(command,*,cwd,stdout,stderr,timeout,creationflags,ledger,check=False):
    """Preserve CompletedProcess/check behavior and the primary exception."""
    child=None;code=None;begin=time.monotonic()
    try:
        child=subprocess.Popen(command,cwd=cwd,stdout=stdout,stderr=stderr,creationflags=creationflags)
        try:
            child.wait(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            cleanup=dict(schema='mises-owned-export-timeout-cleanup-v1',owned_root_pid=child.pid,
                command=[str(x)for x in command],timeout_seconds=timeout,
                original_timeout_exception=traceback.format_exc(),started_utc=datetime.now(timezone.utc).isoformat(),
                taskkill_returncode=None,owned_root_returncode=None,tree_kill_command_succeeded=False,
                further_heavy_work_requires_coordinator_owned_descendant_review=True)
            try:
                with Path(str(ledger)+'.cleanup.stdout.log').open('w')as out,Path(str(ledger)+'.cleanup.stderr.log').open('w')as err:
                    cleanup['owned_root_poll_before_cleanup']=child.poll()
                    if child.poll()is None:
                        if os.name!='nt':raise RuntimeError('Owned-tree timeout cleanup requires Windows taskkill')
                        cleanup['taskkill_argv']=['taskkill.exe','/PID',str(child.pid),'/T','/F']
                        killed=subprocess.run(cleanup['taskkill_argv'],cwd=cwd,stdout=out,stderr=err,
                            creationflags=creationflags,timeout=30)
                        cleanup['taskkill_returncode']=killed.returncode
                        cleanup['tree_kill_command_succeeded']=killed.returncode==0
                    else:cleanup['tree_kill_skipped_owned_root_already_exited']=True
            except BaseException:
                cleanup['cleanup_exception']=traceback.format_exc()
                error.add_note('Owned export cleanup failed; review only its retained process tree: '+traceback.format_exc())
            try:cleanup['owned_root_returncode']=child.wait(timeout=15)
            except BaseException:
                cleanup['bounded_owned_root_wait_exception']=traceback.format_exc()
                error.add_note('Owned export root did not reap within bounded15 seconds')
            cleanup['owned_root_closed_after_bounded_wait']=child.poll()is not None
            cleanup['finished_utc']=datetime.now(timezone.utc).isoformat()
            try:Path(str(ledger)+'.timeout-cleanup.json').write_text(json.dumps(cleanup,indent=2)+'\n',encoding='utf-8')
            except BaseException:error.add_note('Could not save owned export cleanup JSON: '+traceback.format_exc())
            raise
        code=child.returncode
        result=subprocess.CompletedProcess(command,code)
        if check:result.check_returncode()
        return result
    finally:
        primary=sys.exc_info()[1]
        try:
            stdout.flush();stderr.flush()
            row=dict(schema='mises-owned-export-process-ledger-v1',argv=[str(x)for x in command],
                owned_root_pid=None if child is None else child.pid,returncode=code,
                timeout_seconds=timeout,seconds=time.monotonic()-begin,
                stdout_sha256=hashlib.sha256(Path(stdout.name).read_bytes()).hexdigest(),
                stderr_sha256=hashlib.sha256(Path(stderr.name).read_bytes()).hexdigest(),
                helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                check_requested=check,source_native_or_build_qualified=False)
            Path(ledger).write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8')
        except BaseException:
            if primary is None:raise
            primary.add_note('Could not save owned export process ledger: '+traceback.format_exc())
