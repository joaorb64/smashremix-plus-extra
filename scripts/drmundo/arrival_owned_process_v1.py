"""One retained child per existing Mundo phase, never a launcher or scheduler.

Only the exact retained Popen PID/tree may be stopped. Cleanup/report failures
annotate the original exception; no inventory or process-name targeting exists.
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


def _record(path,value):
    Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def run_owned(command,*,cwd,stdout,stderr,timeout,creationflags,ledger,env=None,check=False):
    child=None;code=None;started=time.monotonic()
    try:
        child=subprocess.Popen(command,cwd=cwd,stdout=stdout,stderr=stderr,env=env,creationflags=creationflags)
        # This write belongs INSIDE the guardian. A ledger failure after spawn
        # cannot abandon a live child before the first wait.
        _record(ledger,dict(schema='drmundo-retained-owned-phase-v1',argv=[str(x)for x in command],
            retained_owned_pid=child.pid,returncode=None,timeout_seconds=timeout))
        code=child.wait(timeout=timeout)
        result=subprocess.CompletedProcess(command,code)
        if check:result.check_returncode()
        return result
    except BaseException as primary:
        if child is not None:
            cleanup=dict(schema='drmundo-retained-owned-failure-cleanup-v1',retained_owned_pid=child.pid,
                primary_exception=repr(primary),taskkill_returncode=None,tree_kill_command_succeeded=False,
                owned_root_closed_after_bounded_wait=False,owned_tree_external_review_required=True)
            try:
                cleanup['owned_root_poll_before_cleanup']=child.poll()
                if child.poll()is None:
                    if os.name!='nt':raise RuntimeError('Owned-tree cleanup requires Windows taskkill')
                    cleanup['taskkill_argv']=['taskkill.exe','/PID',str(child.pid),'/T','/F']
                    killed=subprocess.run(cleanup['taskkill_argv'],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                        creationflags=creationflags,timeout=30)
                    cleanup['taskkill_returncode']=killed.returncode
                    cleanup['tree_kill_command_succeeded']=killed.returncode==0
                else:cleanup['tree_kill_skipped_owned_root_already_exited']=True
            except BaseException:
                cleanup['cleanup_exception']=traceback.format_exc()
                primary.add_note('Retained owned-tree cleanup failed: '+traceback.format_exc())
            try:
                cleanup['owned_root_returncode']=child.wait(timeout=15)
                cleanup['owned_root_closed_after_bounded_wait']=child.poll()is not None
            except BaseException:
                cleanup['bounded_wait_exception']=traceback.format_exc()
                primary.add_note('Retained owned root did not reap within bounded15 seconds')
            try:_record(str(ledger)+'.cleanup.json',cleanup)
            except BaseException:primary.add_note('Could not save retained cleanup: '+traceback.format_exc())
        raise
    finally:
        primary=sys.exc_info()[1]
        try:
            stdout.flush();stderr.flush()
            _record(ledger,dict(schema='drmundo-retained-owned-phase-v1',argv=[str(x)for x in command],
                retained_owned_pid=None if child is None else child.pid,returncode=code,
                timeout_seconds=timeout,seconds=time.monotonic()-started,
                stdout_sha256=hashlib.sha256(Path(stdout.name).read_bytes()).hexdigest(),
                stderr_sha256=hashlib.sha256(Path(stderr.name).read_bytes()).hexdigest(),
                helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                check_requested=check,source_native_or_build_qualified=False))
        except BaseException:
            if primary is None:raise
            primary.add_note('Could not save retained phase ledger: '+traceback.format_exc())
