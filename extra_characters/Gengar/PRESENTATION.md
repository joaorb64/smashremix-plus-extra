# Gengar presentation resources

`presentation.bin` is an immutable, package-owned file-6 resource. It contains
eight articulated costumes and four eye expressions: grin, focused, laugh and
hurt. The original teeth/grin geometry stays on the real body island; expressions
replace the two actual eye texture materials, rather than animating empty face
bones. The skin recolor preserves the red tongue, orange eyes, black pupils and
white teeth. Team red/blue/green use slots 3/4/6; yellow uses slot 5.

Regenerate it and both native-size nameplates with the project Python:

```powershell
& C:/Users/jack/.virtualenvs/smashremix-plus-extra-hIQ-FUNF/Scripts/python.exe scripts/build_gengar_presentation.py
& C:/Users/jack/.virtualenvs/smashremix-plus-extra-hIQ-FUNF/Scripts/python.exe scripts/build_gengar_main.py
```

The generator checks the canonical character hash and texture layout, then
copies its self-contained display lists. Vertex/unchanged texture references
remain external links into `character.bin`; recolor palettes and expression
tiles are internal links. The GPR1 header points to 8 × 4 × 14 relocated display
pointers. It includes the default/reset variant, high/low model geometry is
unchanged, and every tongue variant retains its hidden `G_ENDDL` command and
visible display at +8. `assets/presentation.json` inventories the offsets,
hashes, costume colors and relocation counts.

`main.bin` appends one external pointer at 0x890 (FTAttributes + 0x348), with
`${FILE_6}` at the corresponding end of `main_reqlist.txt`. That dependency
loads the presentation in CSS and other menu models as well as battles. File 6
depends only on the canonical character, which has no external dependencies;
there is no resource cycle. The canonical model and its ABI pins are unchanged.
The engine assigns `fp->attr` directly into the loaded main file at fighter
creation; it does not copy a fixed-size attribute allocation. See
[ftManagerMakeFighter](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftmanager.c#L649).

`GengarPresentation.asm` reads the dependency through each fighter's attributes,
checks its RAM range and GPR1 signature, then selects that actor's costume and
expression. It changes only that actor's DObjDLLink pointers, never a shared
palette or command stream. The common battle/menu render hook refreshes all 14
visible parts for human and CPU fighters, including after model-part changes.
It bypasses the old Mewtwo head-cache path. Forward-air actively selects the
visible tongue display for its complete action, including from the hidden
default and across costume/expression switches. Down B also reveals it from
animation frame 6 through just before frame 26, covering extension and
retraction. Every other action restores the hidden display. The selector reads
the owning GObj's current animation frame and preserves all FPU registers;
ground/air transitions and hitlag therefore keep the correct visibility.
This uses the existing common render hook because the
character action editor cannot replace common forward-air's update callback.

Normal attacks/specials use focused eyes; both shadow-emergence entry actions
explicitly retain the grin; taunt uses the closed laughing eyes;
damage/tumble, shield stun and shield-break/stun states use hurt eyes. Other
states restore the grin. Action changes have no global or port-indexed face
state, so simultaneous different expressions/costumes remain independent.

The render wrapper preserves the integer caller registers it touches, including
the `t1` continuation, `a2` environment-color pointer and `t6` alpha-selection
state. It does not touch FPU/HI/LO/saved registers. The costume wrapper retains
the existing `v1 = fighter`, `a0 = old costume` caller contract. Shared default
environment color selection remains intact. Additional translucent ghost
particles, cloak-specific display modes and live sorting/performance validation
remain separate from this resource; no untested particle emitter is installed.

CSS uses `GENGAR` at 72×16 with the bundled Rodin font and dark offset shadow.
The 1P `Gengar` texture uses the bundled Gothic font at 48×12, with visible width
45 in the single-player config, preventing I8 row shear and padded spacing.
Results/debug text already uses Gengar through the package's config/name.

The normal and flash 32×32 portraits now use the final upright hover/grin pose
and costume-0 palettes. They were inspected at native size and in an enlarged
pixel preview. Regenerate them with `scripts/update_gengar_portraits.py`; the
transparent input render and hash provenance are retained under `assets/` for
reproducibility. A new source can be supplied with `--source PATH`. The original
user-supplied 16×16 stock icon is retained.

Offline resource/relocation and source-contract tests do not establish live
gameplay appearance, alpha sorting or heap headroom. Those gates remain pending
until a coordinated runtime session is available.

## Audio assets left pending

No new announcer or Gengar voice recording was supplied. Audio integration is
intentionally deferred: no missing sound-file references or unrelated character
calls were introduced. The inherited “bonus character” selection call will
remain until the Gengar announcer recording is available.

Future input needed: one clean announcer “Gengar!” clip, and optionally Gengar's
cry/laugh, short exertions, damage/KO and crowd clips. Separate 16-bit PCM WAVs,
preferably mono and without background music, are sufficient; the repository
handles trimming, level adjustment and N64 audio conversion. There is no
additional model, coding or animation task for the user.
