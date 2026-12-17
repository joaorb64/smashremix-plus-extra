#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Python is managed by uv (https://docs.astral.sh/uv/): it creates .venv and fetches the right Python if needed.
if command -v uv >/dev/null 2>&1; then
    PY=(uv run --project "$SCRIPT_DIR" python)
else
    echo "uv not found, falling back to python3 (install uv for a managed environment: https://docs.astral.sh/uv/)"
    PY=(python3)
fi

"${PY[@]}" "$SCRIPT_DIR/character_appender.py" "$@"

# A native bass is used when there is one ($BASS, the one bundled in tools/linux-x86_64/ or bass in PATH);
# otherwise the bundled bass.exe runs through wine (patch_extra.bat). The CRC fix is native (scripts/n64crc.py).
BASS="${BASS:-}"
if [ -z "$BASS" ] && [ "$(uname -s)" = "Linux" ]; then
    for candidate in "$SCRIPT_DIR/tools/linux-x86_64/bass" "$(command -v bass || true)"; do
        if [ -n "$candidate" ] && [ -f "$candidate" ] && [ -x "$candidate" ] && { [ "$(uname -m)" = "x86_64" ] || [ "$candidate" != "$SCRIPT_DIR/tools/linux-x86_64/bass" ]; }; then
            BASS="$candidate"
            break
        fi
    done
fi

if [ -z "$BASS" ]; then
    wine "$SCRIPT_DIR/patch_extra.bat"
    exit $?
fi

ROM=ssb64asm_extra.z64
LOG=output.log
ASM="$SCRIPT_DIR/smashremix/assembler"

# Assemble with bass; the MIDI bank window is sized and the CRC fixed by build_rom.py
# (same script on Windows).
"${PY[@]}" "$SCRIPT_DIR/scripts/build_rom.py" "$BASS" "$ROM" || exit 1
