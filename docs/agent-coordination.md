# Simple character coordination

Use NEW_CHARACTERS.md for new fighter ideas, CHARACTER_PRIORITIES.md for
existing-fighter fixes, and agent-worklog.md for progress. New builds use the
character skill's new-character checklist. Keep tentative ideas tentative. Ask
about an ambiguity when it affects implementation; continue clear, independent
work meanwhile.

1. One parent coordinator reads both priority lists and the latest work log,
   checks existing worker/job ownership, and selects concrete actionable tasks.
   Honor the user's latest explicit priority, then the order within each list.
   Keep both existing-fighter fixes and new-character passes moving when ready;
   a task waiting for manual gameplay or a missing asset does not block the rest.
2. Maintain at most two active workers across the entire agent tree, including
   descendants. Give each exact writable paths and an observable finish condition.
   One worker owns each character's complete source/export set; splitting files
   inside the same package does not make concurrent exports safe. The parent
   handles shared files, review and commits.
3. Light editing and inspection can happen in parallel. Blender, model export,
   rendering, ROM builds, and expensive tests take turns through the existing
   resource helper. Do not nest resource wrappers. All character builds share
   src/, build/, ROM, and log outputs, so different characters cannot build at
   the same time.
4. Preserve each character's scene, rig, and separate export pipeline. Install
   model, animation, and move data as a matched set. Use existing dependencies.
5. After a worker finishes, inspect the actual result and relevant evidence,
   fix issues, and commit a stable checkpoint. Refill that free worker slot with
   the next independent actionable task immediately; do not wait for both
   workers to finish or end the run after one pair. Continue subsequent moves,
   animation, refinement and presentation passes using the character checklist.
   A successful build or a baseline model does not finish the remaining kit.
   Include the dedicated [motion quality pass](../.codex/skills/develop-smash-remix-character/references/motion-quality.md)
   in finishing work: review artistic quality across combat, everyday movement,
   and transitions, with explicit action coverage. The parent checks the actual
   motion and verdict before accepting a polish result; a sample clears only
   the actions and contexts actually reviewed. Re-review relevant motion after
   changes, preserving existing ownership and heavy-job turns.
6. After a useful step, record what changed, what was checked, any remaining
   issue, and the exact next action. Commit stable source checkpoints. Keep
   ROMs, logs, and other generated evidence in ignored artifacts.
7. The user runs Project64 manually. Keep offline/build results separate from
   live gameplay acceptance. Do not interrupt their emulator or another chat's
   processes.
8. If a job times out, inspect its logs and owned process state before retrying.
   Preserve partial work, avoid duplicate jobs, and never kill another chat's
   job just to free resources. Record enough detail for the next agent.
9. Keep working until all actionable requested items are implemented and checked,
   the user stops the run, or every remaining item needs specific unavailable
   input/resources or manual acceptance. Record each remaining gate honestly;
   do not mark it done or invent new polish tasks just to keep the pool occupied.
   Ask about the particular blocked item while continuing independent work.

For bounded Windows jobs that must survive loss of a tool session, start the
existing resource helper or public build wrapper with hidden
`CREATE_BREAKAWAY_FROM_JOB` process creation, per-job stdout/stderr files and
recorded PID/UTC/argv. The coordinator verified this on the Achilles packed
retry after an interrupted tool-owned process tree. This changes how the same
job is launched; it adds no scheduler or service and does not bypass the shared
lease. Check the actual lease owner and process tree before resuming. A lost
monitor handle or missing exit receipt is an interrupted/unknown result until
the saved evidence establishes otherwise; preserve partial output and use a
fresh output directory for a retry.

When context gets large, a new chat reads AGENTS.md, NEW_CHARACTERS.md,
CHARACTER_PRIORITIES.md, and agent-worklog.md, checks Git status, and continues
from the saved next step.

For a new chat in this same repository, use this kickoff prompt:

> Continue the character queue. Read AGENTS.md, NEW_CHARACTERS.md,
> CHARACTER_PRIORITIES.md and docs/agent-worklog.md. Check for existing active
> workers/jobs before taking over. Keep at most two workers active, refill each
> free slot with the next actionable task, and continue through successive
> passes until the actionable work is done. Serialize heavy jobs through the
> existing lease, preserve each character's source/rig/move work, commit stable
> checkpoints, and give me animation previews. Don't stop after one pair.

These files preserve instructions and progress; they do not execute work by
themselves. An active coordinator performs the rolling work. If a chat has
ended or timed out, a new prompt or an explicitly configured app follow-up
must start the next run. Use only one coordinator chat for this checkout;
stop or transfer its existing follow-up before moving coordination to another.

The user's preference is simple delegation and saved notes. The earlier
launcher/scheduler proposal is superseded; do not make an infrastructure project
a prerequisite for these character changes. Fix a concrete coordination problem
when it actually blocks the work.
