#!/usr/bin/env python3
"""Measure the assembled code and fix the MIDI bank window (see layout.py).

usage: midi_window.py LOG [SRC_MIDI_ASM]

Reads the "LAYOUT code_start=.. code_end=.. midi_bank=.." line main.asm prints.
Updates the window cache (layout.py). Exit status:
  0  nothing to do
  10 the build must be rerun (src/midi.asm was rewritten with the new window)
  1  no layout line found
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from smashremix_extra import layout  # noqa: E402


def main(log, midi_asm="src/midi.asm"):
    text = open(log, errors="replace").read()
    m = None
    for m in re.finditer(r"LAYOUT code_start=([0-9A-Fa-f]+) code_end=([0-9A-Fa-f]+) "
                         r"midi_bank=([0-9A-Fa-f]+)", text):
        pass
    if not m:
        print("midi_window: no LAYOUT line in", log)
        return 1
    start, end, bank = (int(g, 16) for g in m.groups())
    size, window = end - start, bank - start
    needed = layout.window_for(size)
    overrun = end > bank
    first = not os.path.exists(layout._cache_path())
    print(f"Code 0x{size:X} bytes, MIDI window 0x{window:X}, "
          f"free 0x{window - size:X}" if not overrun else
          f"Code 0x{size:X} bytes overruns the MIDI window 0x{window:X}")
    # Rebuild when the window is too small, or on a first build (4MB default) when
    # a much smaller window would save space. Otherwise just remember it.
    rebuild = overrun or (first and window - needed >= layout.ALIGN)
    layout.write_window(needed if (rebuild or first or window - needed > 0)
                        else window)
    if not rebuild:
        return 0
    src = open(midi_asm).read()
    new = re.sub(r"constant MIDI_BANK\(0x[0-9A-Fa-f]+\)",
                 f"constant MIDI_BANK(0x{start + needed:07X})", src, count=1)
    open(midi_asm, "w").write(new)
    print(f"Rebuilding with MIDI window 0x{needed:X}")
    return 10


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
