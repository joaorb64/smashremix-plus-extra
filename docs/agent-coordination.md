# Resuming character work

Start with the current pointer at the top of [the work log](agent-worklog.md). Confirm who owns each fighter, the active heavy job and the latest user priority. The [repository instructions](../AGENTS.md) cover worker limits, matched exports, motion review and commits.

A new chat can start with “Continue the character queue.” An active coordinator or a configured follow-up runs the work. Check for an existing coordinator or follow-up before taking over.

## Recovering an interrupted job

Read its logs and the owner record under `~/.codex/resource-locks`. Check that the recorded process and child belong to that job. A missing exit result leaves the outcome open. Preserve partial evidence, and use a fresh output directory if a retry is needed.

For bounded Windows jobs that must survive a disconnected tool session, launch the existing resource helper or public build wrapper hidden with `CREATE_BREAKAWAY_FROM_JOB`. Record the process ID, UTC start, command and output paths. The Achilles retry exercised this route.
