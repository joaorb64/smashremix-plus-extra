"""Shrinkler files for data that is loaded once on a screen change and never mid-match
(1P clear / victory images and the like). Best ratio of the codecs here (about 17 %
smaller than aPLib) but by far the slowest decoder (adaptive binary range coder, a few
hundred cycles per byte) and it needs 2 KB of context probabilities on the stack, so it
is only for files loaded from threads with a large stack.

appender/extra_imports/Shrinkler.asm is reached from the LZ4.asm hook ("shr " magic) and
decodes in place like the other codecs: the whole stored file is read to the end of the
destination buffer and decoded forwards (only single bytes are written, so the output
never writes past a match). The stream is made by Aske Simon Christensen's Shrinkler
(prebuilt for Linux and Windows x86-64 in appender/tools/shrinkler, with its licence,
parity context 1); the decoder in Shrinkler.asm follows libdragon's shrinkler_dec_fast.S.

File layout, same as lz4.py / aplib_codec.py:
    "shr "          4 bytes magic
    decompressed    4 bytes big-endian
    total           4 bytes big-endian, length of the stored file, multiple of 8
    offset          4 bytes big-endian, where the stream starts (multiple of 4)
    padding         zeros, so that the stream ENDS exactly at "total"
    stream          Shrinkler stream (32-bit words) + 8 zero bytes: the decoder reads
                    whole words ahead of what it uses
"""

import os
import subprocess
import tempfile

MAGIC = b"shr "
HEADER = 16
LEVEL = 3                       # libdragon's compression level 3
_SRC = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", "..", "tools", "shrinkler"))
_EXE = os.path.join(_SRC, "shrinkler.exe" if os.name == "nt" else "shrinkler")

NUM_CONTEXTS = 1 + 4 * 256
CONTEXT_KIND = 1
CONTEXT_REPEATED = 0
CONTEXT_GROUP_OFFSET = (2 << 8) + 1
CONTEXT_GROUP_LENGTH = (3 << 8) + 1
ADJUST_SHIFT = 4


def available() -> bool:
    """The prebuilt encoder exists and runs (Linux / Windows x86-64)."""
    if not os.path.isfile(_EXE):
        return False
    try:
        subprocess.run([_EXE], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def compress_stream(data: bytes, level: int = LEVEL) -> bytes:
    """Raw Shrinkler stream of `data`, padded to 4 bytes, plus 8 zero bytes."""
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, "in"), os.path.join(tmp, "out")
        with open(src, "wb") as f:
            f.write(data)
        subprocess.run([_EXE, str(level), src, dst], capture_output=True, check=True)
        with open(dst, "rb") as f:
            stream = f.read()
    return stream + bytes(-len(stream) % 4) + bytes(8)


def pack(size: int, stream: bytes) -> bytes:
    offset = HEADER + (-(HEADER + len(stream))) % 8
    total = offset + len(stream)
    return (MAGIC + size.to_bytes(4, "big") + total.to_bytes(4, "big")
            + offset.to_bytes(4, "big") + bytes(offset - HEADER) + stream)


def compress(data: bytes, level: int = LEVEL) -> bytes:
    return pack(len(data), compress_stream(bytes(data), level))


def _decode(blob: bytes, start: int = 0, check: bool = False, junk: int = 0):
    """Reference decoder, step for step Shrinkler.asm. With check: returns False when an
    output byte would be written over input that is not read yet (`start` = buffer offset
    of blob[0]). `junk` is the byte value read past the end of the stored file."""
    size = int.from_bytes(blob[4:8], "big")
    pos = int.from_bytes(blob[12:16], "big")
    total = len(blob)
    mask64 = (1 << 64) - 1
    pad_at = start + total - 8          # the last 8 bytes are zero padding, see below

    def word(p):
        if p + 4 <= total:
            return int.from_bytes(blob[p:p + 4], "big")
        return (junk * 0x01010101) & 0xFFFFFFFF

    out = bytearray()
    ctx = [0x8000] * (NUM_CONTEXTS + 8)
    st = {"pos": pos + 4, "size": 0x8000, "val": (word(pos) << 31) & mask64, "nbits": 1}

    def decode(idx):
        isz = (st["size"] << 16) & 0xFFFFFFFF
        prob = ctx[idx]
        val, nbits, p = st["val"], st["nbits"], st["pos"]
        if not isz & 0x80000000:
            while True:
                if nbits == 0:
                    val |= word(p)
                    p += 4
                    nbits = 31
                else:
                    nbits -= 1
                isz = (isz << 1) & 0xFFFFFFFF
                val = (val << 1) & mask64
                if isz & 0x80000000:
                    break
        hi = (isz * prob) >> 32
        at = (val >> 48) - hi
        isz >>= 16
        adj = prob >> ADJUST_SHIFT
        if at < 0:
            st["size"] = hi
            ctx[idx] = prob - adj + (0xFFFF >> ADJUST_SHIFT)
            bit = 1
        else:
            st["size"] = isz - hi
            val = (val - (hi << 48)) & mask64
            ctx[idx] = prob - adj
            bit = 0
        st["val"], st["nbits"], st["pos"] = val, nbits, p
        return bit

    def number(c):
        n = 0
        while True:
            c += 2
            bit = decode(c)
            n += 1
            if not bit:
                break
        v = 1
        c -= 1
        while True:
            v = (v << 1) | decode(c)
            n -= 1
            if n == 0:
                break
            c -= 2
        return v

    parity = CONTEXT_KIND * 2
    match_off = 0
    prev_match = False
    literal = True
    ok = True
    while True:
        if not literal and decode(parity // 2):
            repeat = 0 if prev_match else decode(CONTEXT_REPEATED)
            off = match_off if repeat else number(CONTEXT_GROUP_OFFSET) - 2
            if off == 0:
                break
            match_off = off
            length = number(CONTEXT_GROUP_LENGTH)
            parity ^= (length & 1) << 9
            prev_match = True
            for _ in range(length):
                if check and start + st["pos"] <= len(out) < pad_at:
                    ok = False
                out.append(out[-match_off])
            continue
        prev_match = False
        v = 1
        base = parity // 2
        for _ in range(8):
            v = (v << 1) | decode(base + v)
        parity ^= 0x200
        if check and start + st["pos"] <= len(out) < pad_at:
            ok = False
        out.append(v & 0xFF)
        literal = False
    if check:
        return ok, bytes(out[:size])
    return bytes(out)


def decompress(blob: bytes) -> bytes:
    assert blob[:4] == MAGIC
    size = int.from_bytes(blob[4:8], "big")
    return _decode(blob)[:size]


def in_place_ok(blob: bytes, data: bytes) -> bool:
    """True if Shrinkler.asm decodes this file to `data` inside its destination buffer (the
    stored file ends at the buffer end rounded up to 8): no output byte is written over
    stream bytes that are not read yet. The trailing padding may be overwritten, which is
    fine because the result must not depend on it (junk is read there and past the end)."""
    size = int.from_bytes(blob[4:8], "big")
    total = int.from_bytes(blob[8:12], "big")
    start = ((size + 7) & ~7) - total
    if start < 0:
        return False
    ok, out = _decode(blob, start, check=True, junk=0xA5)
    return ok and out == data
