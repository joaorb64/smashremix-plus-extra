# Gengar validation

Treat each gate separately. A later gate does not pass because an earlier one
passed, and a successful build is not gameplay evidence.

## Automated gates

1. Confirm `src/InputDelay.asm` matches `smashremix/src/InputDelay.asm`.
2. Run the focused build documented in `README.md`.
3. Require exit code zero, `Added Character: GENGAR`, the current fighter ID,
   and a newly written 65,536,000-byte ROM.
4. Run `python scripts/build_gengar_recolors.py --output <temporary-file>` and
   require SHA-256
   `C0368D89F5FCC3F19489900494C1642191C5D0B0449F093318CFC454A17E8B44`.

The Project64 launchers are navigation aids. `launch_gengar_css.ps1` verifies
the character-select panel only. `launch_gengar_vs.ps1` can stop before a
match, so its exit code never proves VS spawn or move behavior.

## Manual emulator checklist

Restart Project64 with the newly built ROM and have the user confirm:

- Gengar loads on CSS and is centered on the spotlight.
- All eight costumes cycle and visibly differ.
- A VS match reaches `GO!` with Gengar and another fighter.
- Walk, run, jump, normals and aerials remain responsive.
- Shadow Ball, Teleport and Disable execute without an exception.
- Damage, interruption, death and respawn complete normally.
- A completed match reaches the results screen.

Record failures precisely: screen, current action if known, input, exception
PC/address, active binary hashes and whether the emulator remained responsive.
Do not infer an action from a screenshot showing only the fighter's position.

## Still requiring targeted coverage

- grab and both throws;
- shield, rolls, ledges and item use;
- unobstructed Shadow Ball release/travel;
- Kirby copy and tag-team swap;
- team and mirror-match costume behavior;
- data screen and broader CPU behavior;
- live confirmation of the owned idle-facing correction.

The accepted rigid milestone was user-verified through CSS, VS spawn,
movement, ten repeated jabs, CPU damage/interruption, four deaths/respawns,
results, projectile creation, representative Up-B/Down-B input and costume
cycling. This is evidence for that tested build, not blanket proof of the
untested cases above.
