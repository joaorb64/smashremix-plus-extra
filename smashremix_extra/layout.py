"""ROM layout: where the MIDI bank goes relative to the appended code.

main.asm places the code at `original_size` (end of original_extra.z64) and the
MIDI bank (MIDI_BANK in src/midi.asm) after it. The bank's offsets are baked
into tables while midi.asm is assembled, i.e. before the code size is known,
so the gap between code and bank (the "window") has to be chosen up front.

The window is remembered per project in the build cache (build/ is wiped on every
build), measured from the previous
build (code size + margin). If the code outgrows it, main.asm stops the build
and scripts/midi_window.py rewrites the window so build.sh can rerun bass.
"""
import hashlib
import os

from . import cache


def _cache_path() -> str:
    key = hashlib.sha1(os.path.abspath(os.getcwd()).encode()).hexdigest()[:16]
    return os.path.join(cache.root(), "layout", key + ".txt")


DEFAULT_WINDOW = 0x400000      # used when there is no measurement yet
MARGIN = 0x20000               # headroom over the measured code size
ALIGN = 0x10000                # the boot DMA works in 64KB units


def round_up(value: int, align: int = ALIGN) -> int:
    return (value + align - 1) & ~(align - 1)


def window_for(code_size: int) -> int:
    return round_up(code_size + MARGIN)


def read_window() -> int:
    try:
        with open(_cache_path()) as f:
            return int(f.read().strip(), 0)
    except (OSError, ValueError):
        return DEFAULT_WINDOW


def write_window(window: int) -> None:
    path = _cache_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(f"0x{window:X}\n")
