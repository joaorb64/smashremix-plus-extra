# Resuming character work

Start with the current pointer at the top of [the work log](agent-worklog.md). Confirm who owns each fighter, the active heavy job and the latest user priority. The [repository instructions](../AGENTS.md) cover worker limits, matched exports, motion review and commits.

A new chat can start with “Continue the character queue.” An active coordinator or a configured follow-up runs the work. Check for an existing coordinator or follow-up before taking over.

## Daily playtest checkpoint

[Jack’s playtest page](../Playtest/README.md) is the handoff between development and a two-controller test. At the end of a reviewed fighter pass, update its row in plain language with what landed or was held, and the next observable milestone. That review is a natural place to pause and resume. A second stopping point is a qualified full-roster ROM that Jack can play while development continues.

Once each local day, check the latest delivery and what has landed since. Reuse an already qualified ROM for the selected source checkpoint. When a reviewed change is ready to play and still needs a full build, the coordinator queues the existing full-roster build and checks under the shared lease. A scheduled check joins that handoff if a coordinator or build is already active. Record a pending build on the playtest page and finish the handoff when its results arrive.

Publish after the full build passes the existing offline qualification and the relevant checks for the changed gameplay. Check for known play-blocking regressions. Copy the immutable ROM under its versioned filename into `Playtest/` using a temporary file, verify the copy’s SHA256 against the passing receipt, then rename it and update the link. Retain previous versions. The page gives the local date, changes since the previous pick, hardware settings, matching release notes, and one short match to try. If a build fails, is still being qualified, or has nothing new to play, keep the prior pick and record the reason and date in one line.

If Jack reports a crash, record the build, platform and trigger, flag that version on the page and point to a qualified fallback if one is available for that interaction. Record successful emulator or N64 checks against the named build too. Jack can skip any number of days while work continues.

## Recovering an interrupted job

Read its logs and the owner record under `~/.codex/resource-locks`. Check that the recorded process and child belong to that job. A missing exit result leaves the outcome open. Preserve partial evidence, and use a fresh output directory if a retry is needed.

For bounded Windows jobs that must survive a disconnected tool session, launch the existing resource helper or public build wrapper hidden with `CREATE_BREAKAWAY_FROM_JOB`. Record the process ID, UTC start, command and output paths. The Achilles retry exercised this route.
