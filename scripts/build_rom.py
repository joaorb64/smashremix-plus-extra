#!/usr/bin/env python3
"""Assemble main.asm with bass into the ROM, sizing the MIDI bank window, then fix the CRC.

usage: build_rom.py BASS_EXECUTABLE [ROM]

Run from the content directory (where main.asm and src/ were generated). The MIDI bank
sits after the code with a window measured from the previous build (see layout.py and
midi_window.py); if the code outgrew it, or on a first build, the window is rewritten in
src/midi.asm and bass runs once more. Same on Linux and Windows.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import midi_window  # noqa: E402
sys.path.insert(0, os.path.join(HERE, ".."))
from smashremix_extra import buildlog  # noqa: E402
import n64crc       # noqa: E402

LOG = "output.log"


def run_bass(bass, rom):
    open(rom, "wb").close()
    print(f'Building "{rom}" with {bass}...', flush=True)
    with open(LOG, "wb") as log:
        return subprocess.run([bass, "-o", rom, "main.asm", "-sym", "logfile.log"],
                              stdout=log, stderr=subprocess.STDOUT).returncode


def main(bass, rom="ssb64asm_extra.z64"):
    ok = False
    for _ in range(3):
        ok = run_bass(bass, rom) == 0
        if midi_window.main(LOG) == 10:
            continue
        break
    if not ok:
        print("BUILD FAILED\n\n==== Last 10 lines of %s ====" % LOG)
        print("".join(open(LOG, errors="replace").readlines()[-10:]), end="")
        return 1
    buildlog.split_bass(LOG)        # warnings per character / stage / item -> bass.log
    if any(r['warnings'] or r['errors'] for r in buildlog.results.values()):
        print(buildlog.summary())
    print("BUILD SUCCESS")
    with open(LOG, "a") as log:
        stdout, sys.stdout = sys.stdout, log
        try:
            rc = n64crc.main(["-u", rom])
        finally:
            sys.stdout = stdout
    if rc:
        print("CRC UPDATE FAILED")
        return 1
    print(f'Build log exported to "{LOG}"')
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
