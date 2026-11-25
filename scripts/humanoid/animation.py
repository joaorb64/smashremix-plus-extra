"""Small, strict Smash 64 FigaTree codec for sampled rigid-joint animation.

Format reference: ssb-decomp-re/src/ft/ftanim.c (ftAnimParseDObjFigatree,
ftAnimGetTargetValue), src/sys/objanim.c (gcPlayDObjAnimJoint), and
src/sys/objdef.h (AObjEvent16Kind). The emitted subset is a complete initial
pose followed by linear segments, waits, and End or Loop. This decoder does
not pretend to simulate native cubic/spline/event scripts.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import struct
from typing import Mapping, Sequence

# Flag bit 3 is spline translation, deliberately outside this rigid TRS codec.
CHANNELS = ("rx", "ry", "rz", "tx", "ty", "tz", "sx", "sy", "sz")
BITS = (0, 1, 2, 4, 5, 6, 7, 8, 9)
FACTORS = (512.0, 512.0, 512.0, 4.0, 4.0, 4.0, 4096.0, 4096.0, 4096.0)
TRS_FLAGS = 0x3F7


def pack_pose(values: Sequence[float]) -> tuple[int, ...]:
    """Pack absolute local rotation radians, translation units, then scale."""
    if len(values) != 9:
        raise ValueError("A pose must have nine values in rotation/translation/scale order")
    packed = []
    for name, value, factor in zip(CHANNELS, values, FACTORS):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite {name}: {value}")
        item = round(value * factor)
        if not -32768 <= item <= 32767:
            raise ValueError(f"{name}={value} exceeds the signed 16-bit FigaTree range")
        packed.append(item)
    return tuple(packed)


def unpack_pose(values: Sequence[float]) -> tuple[float, ...]:
    if len(values) != 9:
        raise ValueError("A packed pose must have nine values")
    return tuple(value / factor for value, factor in zip(values, FACTORS))


def _command(opcode: int, flags: int = 0, duration: int | None = None) -> bytes:
    out = struct.pack(">H", opcode << 11 | flags << 1 | (duration is not None))
    if duration is not None:
        if not 0 <= duration <= 65535:
            raise ValueError("FigaTree duration exceeds unsigned 16-bit range")
        out += struct.pack(">H", duration)
    return out


def _values(values: Sequence[int]) -> bytes:
    if any(not isinstance(value, int) or not -32768 <= value <= 32767 for value in values):
        raise ValueError("Packed channels must be signed 16-bit integers")
    return struct.pack(">" + "h" * len(values), *values)


def encode_track(samples: Sequence[Sequence[int]], *, loop: bool) -> bytes:
    """Encode N intervals from N+1 packed poses, sampled at integer game ticks.

    Static channels are initialized once. Exact runs of equal integer slopes
    share a segment; this is lossless compression, never a motion correction.
    """
    if len(samples) < 2 or any(len(sample) != 9 for sample in samples):
        raise ValueError("A track needs at least two complete nine-channel samples")
    samples = [tuple(sample) for sample in samples]
    for sample in samples:
        _values(sample)
    if loop and samples[0] != samples[-1]:
        raise ValueError("A looping Action must finish at its initial packed pose")
    payload = bytearray(_command(10, TRS_FLAGS) + _values(samples[0]))
    active = [i for i in range(9) if any(sample[i] != samples[0][i] for sample in samples[1:])]
    if not active:
        remaining = len(samples) - 1
        while remaining:
            duration = min(65535, remaining)
            payload += _command(1, duration=duration)
            remaining -= duration
    else:
        flags = sum(1 << BITS[i] for i in active)
        start = 0
        while start < len(samples) - 1:
            end = start + 1
            slope = tuple(samples[end][i] - samples[start][i] for i in active)
            while end < len(samples) - 1 and end - start < 65535:
                next_slope = tuple(samples[end + 1][i] - samples[end][i] for i in active)
                if next_slope != slope:
                    break
                end += 1
            payload += _command(2, flags, end - start)
            payload += _values([samples[end][i] for i in active])
            start = end
    if loop:
        # Runtime advances to the displacement word, then adds signed bytes/2.
        displacement = -(len(payload) + 2)
        if displacement < -32768:
            raise ValueError("Track exceeds the 32 KiB relative loop range; shorten the Action")
        payload += _command(13) + struct.pack(">h", displacement)
    else:
        payload += _command(0)
    payload += bytes((-len(payload)) % 4)
    return bytes(payload)


def serialize_tracks(tracks: Mapping[int, bytes], pointer_count: int) -> bytes:
    """Build the relocation-linked pointer table, including optional null slots."""
    if not 1 <= pointer_count <= 65535 or 0 not in tracks:
        raise ValueError("A FigaTree needs a bounded pointer table and a track at slot zero")
    if any(not isinstance(index, int) or not 0 <= index < pointer_count for index in tracks):
        raise ValueError("Track index is outside the declared pointer table")
    result = bytearray(pointer_count * 4)
    indices = sorted(tracks)
    for order, index in enumerate(indices):
        track = tracks[index]
        if not track or len(track) % 4:
            raise ValueError("Each track must be nonempty and word aligned")
        if len(result) // 4 > 65535:
            raise ValueError("FigaTree exceeds its 16-bit word-address range")
        successor = indices[order + 1] if order + 1 < len(indices) else 65535
        struct.pack_into(">I", result, index * 4, successor << 16 | len(result) // 4)
        result.extend(track)
    if len(result) > 0x40000:
        raise ValueError("FigaTree exceeds the relocation format's 256 KiB file limit")
    return bytes(result)


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    initial: tuple[float, ...]
    target: tuple[float, ...]


@dataclass(frozen=True)
class Track:
    """Decoded packed-channel timeline; absent channels retain None."""

    segments: tuple[Segment, ...]
    duration: int
    loop: bool
    initial: tuple[float | None, ...]
    final: tuple[float | None, ...]

    def sample(self, frame: float) -> tuple[float | None, ...]:
        if not math.isfinite(frame) or frame < 0:
            raise ValueError("Sample frame must be finite and nonnegative")
        if self.loop:
            frame %= self.duration
        elif frame >= self.duration:
            return self.final
        for segment in self.segments:
            if segment.start <= frame < segment.end:
                amount = (frame - segment.start) / (segment.end - segment.start)
                return tuple(None if a is None else a + (b - a) * amount
                             for a, b in zip(segment.initial, segment.target))
        return self.initial


def decode_track(data: bytes) -> Track:
    """Validate and decode only the linear/step/wait subset used above.

    Checks actual branch targets and elapsed time. A malformed stream never
    becomes a plausible-looking list of clamped samples.
    """
    cursor = elapsed = 0
    current = [None] * 9
    initial = None
    segments = []
    channel_for_bit = dict(zip(BITS, range(9)))

    def word(signed=False):
        nonlocal cursor
        if cursor + 2 > len(data):
            raise ValueError("Truncated FigaTree command or payload")
        value = struct.unpack_from(">h" if signed else ">H", data, cursor)[0]
        cursor += 2
        return value

    while cursor < len(data):
        instruction = cursor
        command = word()
        opcode, flags, toggle = command >> 11, command >> 1 & 0x3FF, command & 1
        if opcode in (0, 13):
            if flags or toggle:
                raise ValueError("End/Loop must not carry channel flags or a duration")
            if initial is None or elapsed <= 0:
                raise ValueError("Animation has no initialized pose or positive duration")
            looping = opcode == 13
            if looping:
                origin = cursor
                displacement = word(signed=True)
                if displacement % 2 or origin + displacement != 0:
                    raise ValueError("Only a word-aligned loop to the initial pose is supported")
                if tuple(current) != initial:
                    raise ValueError("Loop end differs from its initial packed pose")
            if any(data[cursor:]):
                raise ValueError("Unexpected nonzero bytes after terminal instruction")
            return Track(tuple(segments), elapsed, looping, initial, tuple(current))
        if opcode not in (1, 2, 9, 10):
            raise ValueError(f"Unsupported FigaTree opcode {opcode} at byte {instruction}")
        if flags & ~TRS_FLAGS:
            raise ValueError("Spline translation is outside the rigid-joint subset")
        duration = word() if toggle else 0
        if opcode == 1:
            if flags or not duration or initial is None:
                raise ValueError("Wait needs an initialized pose, positive duration, and no channels")
            # A wait after a moving linear segment would extrapolate in-game.
            if segments and segments[-1].initial != segments[-1].target:
                raise ValueError("Wait after moving linear channels would extrapolate")
            segments.append(Segment(elapsed, elapsed + duration, tuple(current), tuple(current)))
            elapsed += duration
            continue
        active = [channel_for_bit[bit] for bit in BITS if flags & (1 << bit)]
        if not active:
            raise ValueError("Value command has no channels")
        target = list(current)
        for index in active:
            target[index] = word(signed=True)
        if opcode in (9, 10):
            if elapsed or duration:
                raise ValueError("This subset supports only instantaneous initial step commands")
            current = target
            initial = tuple(current)
        else:
            if not duration or initial is None or any(current[i] is None for i in active):
                raise ValueError("Linear segment needs initialized channels and positive duration")
            segments.append(Segment(elapsed, elapsed + duration, tuple(current), tuple(target)))
            elapsed += duration
            current = target
    raise ValueError("FigaTree has no End or Loop instruction")


def decode_tracks(data: bytes, pointer_count: int) -> dict[int, Track]:
    if not 1 <= pointer_count <= 65535 or len(data) < pointer_count * 4 or len(data) % 4:
        raise ValueError("Invalid FigaTree size or pointer count")
    pointers = [struct.unpack_from(">I", data, index * 4)[0] for index in range(pointer_count)]
    populated = [index for index, pointer in enumerate(pointers) if pointer]
    if not populated or populated[0] != 0:
        raise ValueError("Relocation chain must begin at slot zero")
    starts = []
    for order, index in enumerate(populated):
        expected = populated[order + 1] if order + 1 < len(populated) else 65535
        if pointers[index] >> 16 != expected:
            raise ValueError("Broken FigaTree relocation chain")
        start = (pointers[index] & 0xFFFF) * 4
        if start < pointer_count * 4 or start >= len(data) or (starts and start <= starts[-1]):
            raise ValueError("Track pointer is outside data or not strictly increasing")
        starts.append(start)
    if starts[0] != pointer_count * 4:
        raise ValueError("Unexpected gap between pointer table and first track")
    tracks = {index: decode_track(data[start:end])
              for index, start, end in zip(populated, starts, starts[1:] + [len(data)])}
    if len({(track.duration, track.loop) for track in tracks.values()}) != 1:
        raise ValueError("All joint tracks must have the same duration and playback mode")
    return tracks
