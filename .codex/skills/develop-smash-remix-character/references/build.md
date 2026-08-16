# Scoped build workflow

## Build

Use `scripts/build-character.ps1`. `build_single_character.bat` prompts with
`set /p`; passing the character as a normal command-line argument does not
select it.

The wrapper validates the package and ROM, refuses to build over a modified
`src/InputDelay.asm` by default, supplies the prompt input, enforces a timeout,
terminates its process tree on timeout, and parses the current fighter ID.
Its redirected logs live outside `build/` because the appender recreates that
directory at startup.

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
