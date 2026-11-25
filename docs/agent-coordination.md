# Simple character coordination

Use NEW_CHARACTERS.md for new fighter ideas, CHARACTER_PRIORITIES.md for
existing-fighter fixes, and agent-worklog.md for progress. New builds use the
character skill's new-character checklist. Keep tentative ideas tentative. Ask
about an ambiguity when it affects implementation; continue clear, independent
work meanwhile.

1. The parent agent picks a small task and delegates independent character work
   to subagents. Use at most two workers initially. Give each exact writable
   paths so they do not overwrite each other. The parent handles shared files
   and commits.
2. Light editing and inspection can happen in parallel. Blender, model export,
   rendering, ROM builds, and expensive tests take turns through the existing
   resource helper. Do not nest resource wrappers. All character builds share
   src/, build/, ROM, and log outputs, so different characters cannot build at
   the same time.
3. Preserve each character's scene, rig, and separate export pipeline. Install
   model, animation, and move data as a matched set. Use existing dependencies.
4. After a useful step, record what changed, what was checked, any remaining
   issue, and the exact next action. Commit stable source checkpoints. Keep
   ROMs, logs, and other generated evidence in ignored artifacts.
5. The user runs Project64 manually. Keep offline/build results separate from
   live gameplay acceptance. Do not interrupt their emulator or another chat's
   processes.
6. If a job times out, inspect its logs and owned process state before retrying.
   Preserve partial work, avoid duplicate jobs, and never kill another chat's
   job just to free resources. Record enough detail for the next agent.

When context gets large, a new chat reads AGENTS.md, NEW_CHARACTERS.md,
CHARACTER_PRIORITIES.md, and agent-worklog.md, checks Git status, and continues
from the saved next step.

The user's preference is simple delegation and saved notes. The earlier
launcher/scheduler proposal is superseded; do not make an infrastructure project
a prerequisite for these character changes. Fix a concrete coordination problem
when it actually blocks the work.
