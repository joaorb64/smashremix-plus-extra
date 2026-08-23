# Project64 validation

Tested setup: Project64 3.0.1.5664-2df3434 at
`C:\Program Files (x86)\Project64 3.0\Project64.exe`.

Run `scripts/project64.ps1` with `launch`, `stop`, `status`, `capture`, `input`,
or `select-character`. `launch` restarts the emulator so it cannot retain an
older ROM.

```powershell
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 launch
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 input -Button Start
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 capture -Name title
& .codex/skills/develop-smash-remix-character/scripts/project64.ps1 select-character -Character Gengar
```

Bindings: arrows = analog stick, Enter = Start, X = A, C = B, Z = Z,
A = L, S = R, Home/End/PageDown/Delete = C buttons.

SendInput scan codes are reliable only after the DirectInput render surface has
focus; foregrounding Project64's top-level window is not sufficient. The
repository `scripts/control_project64.ps1` now brings the window forward,
clicks inside the emulated framebuffer, and then sends the scan codes. Do not
remove that click or replace the helper with `.NET SendKeys`.

An ignored title input allows attract mode to start. Inputs intended for a menu
then act on the tutorial, which can look like random navigation or a crash.
Prefer a clean restart over trying to recover an ambiguous attract-mode state,
and stop all existing `Project64` processes first so an orphan window cannot
steal focus.

Wait for each transition, capture the emulator window, inspect it, and only
then send the next input. The Remix boot path requires Start at `PRESS START`,
the Remix notice, a return to `PRESS START`, and then a second Start. On Mode
Select use diagonal down-left to reach VS; cardinal down can land on Options.
CSS cursor movement is analog and frame-polled: one-millisecond pulses can be
missed and long blind sequences can overshoot.

For the focused Gengar CSS visual check, use the checked end-to-end launcher:

```powershell
& .\scripts\launch_gengar_css.ps1
```

It clean-launches Project64, navigates to CSS, captures the player panel, and
does not report success until the Gengar model is detected. It does not enter a
VS match.

Prefer `select-character` over manually reproducing its inputs. The command
requires exactly one responsive Project64 window, bounds the complete run,
verifies the Gengar panel, and writes a diagnostic screenshot on failure. If it
fails, inspect that screenshot and restart cleanly; never keep sending inputs
to recover an unknown screen.

Validate progressively:

1. fresh ROM boots;
2. current-ID fighter spawns without an exception;
3. walk/run and the character's expected jumps;
4. normals/aerials/grab/throws;
5. neutral-B/up-B/down-B;
6. damage/death/respawn;
7. remove any harness and rebuild a clean ROM.

For a temporary screen harness, trigger on
`Global.current_screen_frame_count == 120`, not `>= 120`, and preserve `t4`
because the controller hook uses it for Y-axis input. Restore the source by
copying `smashremix/src/InputDelay.asm` over `src/InputDelay.asm`, verify the
files match, and rebuild.
