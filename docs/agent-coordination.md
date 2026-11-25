# Local character agent coordination

Use one coordinator to turn `CHARACTER_PRIORITIES.md` into small, resumable
tasks. Delegate independent source edits to at most two workers, and serialize
the expensive local programs. The goal is to reduce resource contention and
recover from interruptions without losing work or launching duplicate jobs.

Status on November 25, 2026: the priority intake and operating rules are saved.
The existing resource helpers remain unchanged. A durable queue runner and
automatic pickup still need implementation; this plan does not install them.

## What needs coordination

The four projects now share one checkout. Their builds write the same `src/`,
`build/`, root assembly, ROM, and log files. The appender recreates `build/`.
Different character names do not make simultaneous builds safe.

The current code has these gaps:

- Boris and Skellington take separate package locks, which do not exclude one
  another from the common build outputs. Gengar's scoped wrapper has no shared
  build lock. Blitz alone enters `heavy_resource.py` automatically.
- `heavy_resource.py` and `with_smashremix_resources.py` use the same lock path
  with different Windows locking mechanisms. Their interoperability needs a
  test. Nesting the older wrapper around Blitz can make Blitz wait on its own
  ancestor because the older wrapper does not pass Blitz's reentry flag.
- A wrapper killed unexpectedly can release its lease while descendants remain
  alive. `heavy_resource.py` also lacks general child cleanup after an exception.
- The heavy wrapper combines lock waiting and execution in one timeout budget,
  labels every job as Blitz, and treats every lock acquisition error as busy.
- Boris and Skellington do not explicitly bound Blender's thread count.
  Gengar's batch build route can upgrade or install dependencies, contrary to
  routine-build policy.

These are concrete scheduling risks. They do not establish the cause of the
reported workspace timeouts. Record the exact timeout message and matching
process/resource logs before attributing a failure to contention.

## Files and ownership

| File or directory | Purpose | Writer |
| --- | --- | --- |
| `CHARACTER_PRIORITIES.md` | User requests and their global priority order | User; coordinator records requested changes faithfully |
| `docs/agent-worklog.md` | Task status, decisions, validation, commit, next action | Coordinator |
| `artifacts/coordination/<task-id>/<run-id>/` | Logs, heartbeat, process identity, input hashes, stage results | Owned job runner |
| Character package, its scripts, and its tests | Implementation for one assigned task | One assigned worker |
| Shared build tools, queue state, and Git index | Integration and commits | Coordinator only |

Keep using this checkout. Each assignment lists exact writable paths, acceptance
criteria, and a checkpoint. Boris's `scripts/humanoid`, Skellington's
`scripts/skellington_humanoid`, and Blitz's `scripts/blitz_humanoid` remain
separate. Workers do not create additional character repos, change shared tools,
or commit another worker's work. The coordinator stages explicit paths after the
owning worker reaches a stable checkpoint.

## Resource rules

| Resource | Initial limit | Rule |
| --- | --- | --- |
| Queue coordinator | One active coordinator for this checkout | A second invocation reports the existing owner and exits |
| Light editing and inspection | Two workers | Separate character/file ownership; no expensive subprocesses |
| Blender, model export, rendering, ROM work, large test suites | One machine-wide heavy job | Shared OS-held lease, at most two CPU threads, below-normal priority |
| Common generated outputs | One writer per checkout | Hold the checkout build lease across export, append, assembly, verification, and evidence capture |
| Character source and generated package | One writer per character | Export model, animation, and move data together; no edits during snapshot/build |
| Project64 | User-owned manual session | Agents do not launch, drive, reset, or terminate it |

The launcher must take locks in one documented order: coordinator ownership
when applicable, character ownership, machine heavy lease, then checkout build
lease. Acquire and release as one operation; never stack the two legacy wrappers.
Read-only workers must not hold a heavy lease while doing ordinary analysis.
Separate chats must adopt the same launcher to participate; rules in a file
cannot govern unrelated processes automatically.

Keep heavy work out of an active manual gameplay test. Treat an already-open
emulator as user-owned and preserve it. Record whether it is being used for a
manual test; do not infer permission to control it from a lock or process entry.

## Coordinator loop

1. Read `AGENTS.md`, priorities, work log, Git status, and existing job state.
   Reconcile live owned processes before resuming. A stale timestamp or owner
   JSON is not permission to steal a lease or restart a job.
2. Turn clear requests into stable tasks with a measurable outcome. Preserve
   user order and dependencies. Split large work into source editing, export,
   offline tests, build verification, and manual gameplay acceptance.
3. Assign up to two independent editing/inspection tasks. Workers report the
   files they changed, checks, unresolved issues, and exact next action. Shared
   changes return to the coordinator.
4. Queue heavy stages. Checkpoints and input hashes are recorded before launch.
   A busy resource produces `waiting_for_resource`, allowing other light work
   to continue; it is not a test failure or a reason to kill the owner.
5. Inspect results, run checks appropriate to the change, and commit a stable
   source checkpoint. Capture ROMs with matching symbols, logs, source hashes,
   and current fighter IDs in the task's ignored artifacts before another build.
6. Re-read priorities at stage boundaries. Apply new ordering to pending work;
   finish or checkpoint an active matched export before switching tasks.
7. If live validation is needed, record `awaiting_manual_test` with the exact
   candidate and controls for the user. Continue independent tasks. Mark a task
   done only when its acceptance criteria are satisfied.

Use the states `ready`, `active`, `waiting_for_resource`, `awaiting_manual_test`,
`needs_input`, `needs_diagnosis`, and `done`. A source commit or successful build
alone does not establish gameplay acceptance.

## Timeouts and recovery

The planned runner gives resource acquisition and execution separate deadlines.
Use short acquisition attempts so the coordinator can report a wait and return
to other work. Execution budgets are specific to each stage and based on actual
durations; avoid rerunning a known long job under an arbitrarily short timeout.

During a job, write a heartbeat and timestamped output at least every 30 seconds.
Return a job ID to the agent promptly, then inspect bounded status updates instead
of blocking one tool call for the entire build. Record PID and creation identity,
job ownership, resource names, command, task, stage, input hashes, log location,
start time, deadline, and last progress. Collect memory/CPU observations to help
distinguish saturation from an idle or failed process.

The hardened Windows launcher should own descendants with a Job Object so
supervisor failure cannot silently free a lease while its child tree continues.
Timeout/cancellation cleanup is restricted to that owned job. Never terminate
processes by application name or delete a lock file to bypass its owner. Lock
files may persist; the open OS handle is the authority, and JSON is diagnostic.

On restart, inspect the work log, Git diff, live job identity, and last completed
stage. Attach to a still-running owned job rather than duplicating it. For a dead
job, retain partial logs, verify source/package integrity, and resume from the last
valid checkpoint. Repeated timeout or integrity failure becomes `needs_diagnosis`;
do not loop indefinitely or treat an interrupted export as a completed package.

Checkpoints make work recoverable; they cannot prevent every app, connection,
machine, or session timeout. This plan follows the persisted plan/runbook/status
pattern described in [OpenAI's long-running Codex guidance](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex).

## Implementation order

1. **Unify resource handling.** Harden one launcher and make the other a
   compatibility entry point. Add checkout-wide output serialization, verified
   reentry, explicit thread limits, separate wait/run budgets, accurate ownership,
   heartbeat, and owned-process cleanup. Route all four build paths and Blender
   entry points through it. Reuse locked dependencies, including Gengar's builds.
2. **Prove exclusion and recovery with synthetic jobs.** Demonstrate that two
   heavy jobs never overlap, different-character builds cannot race, legacy
   callers cannot deadlock, and a killed supervisor leaves no owned child behind.
   Exercise wait timeout versus run timeout, genuine acquisition errors, input
   changes, partial outputs, and an unrelated process that must survive cleanup.
   Do not use the user's emulator as a test fixture.
3. **Add durable task state.** Implement single-coordinator ownership, atomic
   stage/result writes, a visible status command, checkpoint recovery, and bounded
   retries. Verify recovery after restarting the coordinator before enabling it
   to dispatch character changes unattended.
4. **Pilot one real request.** Run one character task through editing, serialized
   export/build, offline verification, source commit, and manual-test handoff.
   Inspect actual peak resource use before raising concurrency.
5. **Add automatic pickup if requested.** A scheduled coordinator can inspect
   the priority file and resume eligible work, exiting if another coordinator is
   active. Choose its schedule explicitly. Local scheduled work requires the
   computer to be on and the app running, per [official scheduled-task documentation](https://learn.chatgpt.com/docs/automations?surface=app).

The practical first milestone is the hardened shared launcher. Adding more
simultaneous agents before that would leave the current build-output races intact.
