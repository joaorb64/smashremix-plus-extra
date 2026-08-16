# Project64 validation

Tested setup: Project64 3.0.1.5664-2df3434 at
`C:\Program Files (x86)\Project64 3.0\Project64.exe`.

Run `scripts/project64.ps1` with `launch`, `stop`, `status`, `capture`, or
`input`. `launch` restarts the emulator so it cannot retain an older ROM.

```powershell
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 launch
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 input -Button Start
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 capture -Name title
```

Bindings: arrows = analog stick, Enter = Start, X = A, C = B, Z = Z,
A = L, S = R, Home/End/PageDown/Delete = C buttons.

SendInput scan codes are reliable; `.NET SendKeys` is not. Wait for each menu
transition, capture the emulator window, inspect it, and only then send the
next input. On Mode Select use diagonal down-left to reach VS; cardinal down
can land on Options. Cursor distance varies with frame timing, so do not encode
long blind sequences.

Validate progressively:

1. fresh ROM boots;
2. current-ID fighter spawns without an exception;
3. walk/run and six jumps;
4. normals/aerials/grab/throws;
5. neutral-B/up-B/down-B;
6. damage/death/respawn;
7. remove any harness and rebuild a clean ROM.

For a temporary screen harness, trigger on
`Global.current_screen_frame_count == 120`, not `>= 120`, and preserve `t4`
because the controller hook uses it for Y-axis input. Restore the source by
copying `smashremix/src/InputDelay.asm` over `src/InputDelay.asm`, verify the
files match, and rebuild.
