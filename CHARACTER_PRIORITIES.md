# Character priorities

Add requests here for Gengar, Boris, Jack Skellington, and NFL Blitz, in the
order you want them handled. Plain language is enough. You can also dictate
several requests in chat and have the coordinator record them here.

The coordinator follows [the coordination plan](docs/agent-coordination.md)
and records progress separately in [the work log](docs/agent-worklog.md).
Keep your requested outcomes here; process IDs, logs, and run details belong
in the work log or local artifacts.

## Requests

No new character feature requests have been recorded yet.

## Ordered queue

The coordinator assigns a stable task ID, character, priority, and acceptance
criteria to each request. P0 is urgent, P1 is next, and P2 is later. Within a
priority, follow the order below. Do not invent requests or infer them from old
planning documents. Ambiguous requests stay in Requests until clarified;
independent, clear requests can proceed.

| ID | Priority | Character | Requested outcome | Done when | Dependencies |
| --- | --- | --- | --- | --- | --- |

## Optional request format

Copy this when useful; freeform requests work too. This is a template, not a
queued task.

```text
Character:
What I want changed:
What it should look or feel like:
Priority compared with the other requests:
Anything to preserve:
```

## Starting work

Tell the coordinator: "Work the character priority queue using the coordination
plan." Changes to this file are picked up at stage boundaries during an active
run. Editing a file alone does not start an agent. Automatic pickup requires
a separately configured runner or scheduled task; none is configured by this
document.

Use one coordinator chat. It can delegate independent work to subagents, with
at most two workers active initially. The user runs the emulator manually.
