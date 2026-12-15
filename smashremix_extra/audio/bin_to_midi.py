"""N64 compressed sequence (.bin) -> standard MIDI file (.mid).

The reverse of midi_to_bin.py (see there for the format). One MIDI track is
written per sequence track; loops become loopStart / loopEnd markers.

Usage:
  python3 -m smashremix_extra.audio.bin_to_midi song.bin [song.mid]
"""

import os
import struct
import sys


def read_cseq(data: bytes):
    """Return (division, tracks); a track is a list of (tick, order, event).

    Events are SMF bytes; notes come out as a note-on and a note-off.
    """
    offsets = struct.unpack(">16I", data[:64])
    division = struct.unpack(">I", data[64:68])[0]
    tracks = []
    for offset in offsets:
        if not offset:
            continue
        pos = offset
        backup = []  # bytes left of the current back-reference

        def byte():
            nonlocal pos, backup
            if backup:
                return backup.pop(0)
            value = data[pos]
            pos += 1
            if value != 0xFE:
                return value
            high = data[pos]
            pos += 1
            if high == 0xFE:
                return 0xFE
            back, length = (high << 8) | data[pos], data[pos + 1]
            source = pos - 2 - back
            pos += 2
            backup = list(data[source:source + length])
            return backup.pop(0)

        def varlen():
            value = 0
            while True:
                b = byte()
                value = (value << 7) | (b & 0x7F)
                if not b & 0x80:
                    return value

        events = []
        tick = running = 0
        while True:
            tick += varlen()
            status = byte()
            if status == 0xFF:
                running = 0
                meta = byte()
                if meta == 0x2F:
                    break
                if meta == 0x51:
                    events.append((tick, 1, bytes((0xFF, 0x51, 3, byte(), byte(), byte()))))
                elif meta == 0x2E:
                    byte(), byte()
                    events.append((tick, 0, b"\xFF\x06\x09loopStart"))
                elif meta == 0x2D:
                    for _ in range(6):  # count, current count, back offset
                        byte()
                    events.append((tick, 3, b"\xFF\x06\x07loopEnd"))
                else:
                    raise ValueError(f"unknown meta event 0x{meta:02X}")
                continue
            if status & 0x80:
                running = status
                first = byte()
            else:
                if not running:
                    raise ValueError("data byte without running status")
                status, first = running, status
            kind = status & 0xF0
            if kind == 0x90:
                velocity = byte()
                duration = varlen()
                events.append((tick, 2, bytes((status, first, velocity))))
                events.append((tick + duration, -1,
                               bytes((0x80 | (status & 0x0F), first, 0))))
            elif kind in (0xC0, 0xD0):
                events.append((tick, 1, bytes((status, first))))
            else:
                events.append((tick, 1, bytes((status, first, byte()))))
        tracks.append(events)
    return division, tracks


def _varlen(value: int) -> bytes:
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def write_midi(division: int, tracks) -> bytes:
    out = bytearray(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), division))
    for events in tracks:
        body = bytearray()
        last = 0
        for tick, _, event in sorted(events, key=lambda e: (e[0], e[1])):
            body += _varlen(tick - last) + event
            last = tick
        body += b"\x00\xFF\x2F\x00"
        out += b"MTrk" + struct.pack(">I", len(body)) + body
    return bytes(out)


def convert(bin_path: str, midi_path: str) -> None:
    with open(bin_path, "rb") as f:
        data = f.read()
    midi = write_midi(*read_cseq(data))
    with open(midi_path, "wb") as f:
        f.write(midi)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    source = sys.argv[1]
    convert(source, sys.argv[2] if len(sys.argv) == 3 else os.path.splitext(source)[0] + ".mid")
