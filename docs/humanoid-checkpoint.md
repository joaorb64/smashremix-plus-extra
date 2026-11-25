# Humanoid checkpoint — 2026-09-19

This is the historical checkpoint record inherited by Boris. The paths below
describe the separate humanoid checkout or the tagged commit, not Boris's
renamed package. For current work use `docs/boris-validation.md`.

Saved before starting the separate Boris character repository. The Git tag
`humanoid-foundation-checkpoint-2026-09-19` identifies this checkpoint on
`codex/humanoid-foundation`. This is a reproducible development checkpoint,
not a claim of completed runtime qualification.

## What is preserved

- `extra_characters/Humanoid/humanoid.blend`: the authored rigid mannequin,
  26-joint armature, `USER_IDLE` and `ARTICULATION` Actions.
- The donor-derived `profile.json`, matched main/model dependency lists,
  generated binaries, animation bindings and package-local Falcon effect fixes.
- The export/build pipeline and format, model, Blender and compiled-runtime
  checks. The existing dependency lock and pinned upstream submodule are retained.
- Authoring instructions at `extra_characters/Humanoid/README.md` in the tag,
  [design boundaries](humanoid-foundation.md), and
  [validation evidence](humanoid-validation.md).

The source Blender SHA-256 is
`5E14D17175DFDF29D4B7B4F81C9F9EBE9499201E2E245D0096AD9CE5C078A676`.
The runtime repair is commit `3a31a47`; no BORIS_WALK or Boris-specific source
changes are included in this base.

## Validation at handoff

The 23 Python tests pass. The five compiled-ROM selector/resource checks passed
against the special-move repair build. Blender integration and reproducibility
checks are recorded in the validation document. The user has observed the
mannequin in a match; live retesting of the special-move fix and the full
lifecycle checklist remain pending. The skeleton profile stays `candidate`.

The latest base test ROM remains local at
`artifacts/humanoid/builds/20260919-180249-208-Humanoid/Humanoid.z64`, SHA-256
`CBDE48BD02025F3CFCF30AF0C0673DAEC8A8E37DB872D2D94F39B7298E604964`.
Its matching manifest and symbols are in the same directory. ROMs, diagnostic
artifacts, virtual environments and incoming ZIPs are intentionally not Git
sources. Existing local evidence is retained; nothing was deleted to make the
working tree appear clean.

## Boris boundary

The new repository is `C:/Users/jack/smashremix-boris`. It begins from this
checkpoint with independent Git storage and the same pinned runtime. Character
identity, the returned Blender scene and BORIS_WALK integration belong there.
The shared humanoid rig/format contract remains the starting point; changing
the skeleton is not required to add this Action.

The incoming archive is `boris-walk-smash-handoff.zip`, SHA-256
`3EEFFF9FE12757B4B808B9C6FD0E40C88949CF09B55627FA85B9E1B2B3017F6C`.
Its supplied scripts were inspected as reference material, not executed.
The base checkout and its existing build artifacts remain available separately.
