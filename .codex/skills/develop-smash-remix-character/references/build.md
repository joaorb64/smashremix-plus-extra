# Scoped build workflow

## Build

Use the package's documented scoped build entry point with the existing locked
environment. `scripts/build-boris.ps1`, `scripts/build-skellington.ps1`, and
`scripts/build-blitz.ps1` use `.venv/Scripts/python.exe` without installation;
`-SkipExport` compiles an existing matched package. A new package should have
its own recorded entry point and package defaults.

The older skill wrapper `scripts/build-character.ps1` invokes
`build_single_character.bat`, which prompts for input and calls `build.bat`.
That batch path upgrades/installs dependencies, so do not use it for routine
work under the repository's locked-dependency policy. Its useful checks are
still required: canonical InputDelay, timeout, checked exit status, fresh outputs,
and current fighter-ID parsing.

For a package without an appropriate wrapper, the underlying scoped steps are
the existing environment's Python running `character_appender.py --single_character
<name>`, followed by `patch_extra.bat`. Run them as one serialized heavy job,
check each exit code, enforce a deadline, and capture logs outside `build/`.
Do not nest resource wrappers; the appender recreates `build/` at startup.
Do not assemble after a failed append.

After success, verify `Added Character: <NAME>` and `<NAME> ID: 0x..` in the
fresh log. Character IDs depend on the enabled set.

## Resource-list hang

`ImportFile.validate_reqlist()` follows a linked list until `0x3FFFC`. If a
no-list character uses offset `0000` and its first entry is zero, validation
loops at address zero while consuming one CPU core. Use `3FFFC` as the
no-resource sentinel.

If aborting an old manual build, inspect the complete `character_appender.py`
process tree. Stopping only the parent command shell can leave Python children
running and make later builds appear much slower.

## Acceptance

A build gate passes only when the wrapper exits zero, reports the current ID,
and the output ROM is newer than the build start. It does not establish that a
fighter can spawn or execute actions.

## Native donor baseline

Use `scripts/extract-native-donor.py` to create a matched pair from the locally
owned Remix ROM. Pass explicit main and character resource IDs, then copy the
printed table/resource offsets into the package config. The script rewrites
both dependency lists and uses the no-resource sentinel for the character.
