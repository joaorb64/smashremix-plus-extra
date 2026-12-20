"""aPLib files for the data the game loads mid-match (animations and the like).

Same idea as lz4.py: appender/extra_imports/LZ4.asm hooks syDmaReadVpk0 and
decodes the files below in place, with a tiny stack frame. aPLib is about 20 %
smaller than LZ4 on this data and still decodes with only bit tests and byte
copies. The stream is compressed by apultra (Emmanuel Marty, zlib licence, source
in appender/tools/apultra, compiled on first use); the in-game decoder is our own.

File layout (stored with the table's "compressed" flag set), same as lz4.py:
    "apl "          4 bytes magic
    decompressed    4 bytes big-endian
    total           4 bytes big-endian, length of the stored file, multiple of 8
    offset          4 bytes big-endian, where the aPLib stream starts
    padding         zeros, so that the stream ENDS exactly at "total"
    stream          aPLib as written by apultra (first byte literal, bit tokens
                    interleaved with bytes, ends with the 0x00 end marker)

Backward variant ("aplb"): the data is reversed, compressed, and the stream reversed
again, so the game decodes it from the END of the stream and writes the output from the
END of the buffer downwards. The game reads just the stream (file offset 16 on) into the
START of the destination; the "offset" field holds the stream length and "total" is
16 + stream length rounded up to 8. It covers files that
compress best at their end, which fail the forward in-place check.

Stream tokens (bits are taken MSB first from bytes that are read on demand):
    0                     literal byte
    10 + gamma2(hi) ...   hi - follows_literal >= 0: offset = (hi-fl)<<8 | byte,
                          length = gamma2 (+2 if offset < 128 or >= 32000,
                          +1 if offset >= 1280); otherwise "repeat last offset"
                          with length = gamma2
    110 + byte            byte 0 = end; else offset = byte>>1, length = 2 + (byte&1)
    111 + 4 bits          one byte from 'offset' back (0 = zero byte)
(follows_literal is 3 after a literal / short match and 2 after a normal match).
"""

import os
import shutil
import subprocess
import sys
import tempfile

from smashremix_extra import cache

MAGIC = b"apl "
MAGIC_B = b"aplb"
HEADER = 16
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.normpath(os.path.join(_HERE, "..", "..", "tools", "apultra"))
# tools/apultra/apultra (Linux x86-64, static) and apultra.exe (Windows x86-64) are shipped
# prebuilt; on any other system (macOS, ARM) it is compiled once into apultra.local.
_PREBUILT = os.path.join(_SRC, "apultra.exe" if os.name == "nt" else "apultra")
_LOCAL = os.path.join(_SRC, "apultra.local" + (".exe" if os.name == "nt" else ""))
_EXE = _PREBUILT
_BUILD_FAILED = False


def _runs(exe: str) -> bool:
    """True when the executable exists and can run on this machine (no arguments: it prints
    its usage and exits)."""
    if not os.path.isfile(exe):
        return False
    try:
        subprocess.run([exe], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def _build() -> bool:
    """The prebuilt apultra, else compile tools/apultra once. Returns False when neither
    works (no C compiler)."""
    global _BUILD_FAILED, _EXE
    for exe in (_PREBUILT, _LOCAL):
        if _runs(exe):
            _EXE = exe
            return True
    if _BUILD_FAILED:
        return False
    cc = next((c for c in (os.environ.get("CC"), "cc", "gcc", "clang") if c and shutil.which(c)), None)
    if cc is None:
        _BUILD_FAILED = True
        return False
    src = os.path.join(_SRC, "src")
    files = [os.path.join(src, f) for f in ("apultra.c", "expand.c", "matchfinder.c", "shrink.c")]
    lib = os.path.join(src, "libdivsufsort", "lib")
    files += [os.path.join(lib, f) for f in ("divsufsort.c", "divsufsort_utils.c", "sssort.c", "trsort.c")]
    cmd = [cc, "-O3", "-fomit-frame-pointer", "-I" + os.path.join(src, "libdivsufsort", "include"),
           "-I" + src] + files + ["-o", _LOCAL]
    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except (subprocess.CalledProcessError, OSError):
        _BUILD_FAILED = True
        return False
    _EXE = _LOCAL
    return os.path.isfile(_EXE)


def available() -> bool:
    return _build()


def _stream(raw: bytes) -> bytes:
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "in"), os.path.join(d, "out")
        with open(a, "wb") as f:
            f.write(raw)
        subprocess.run([_EXE, a, b], check=True, capture_output=True)
        with open(b, "rb") as f:
            return f.read()


# ---------------------------------------------------------------- decoder

def _decode(stream: bytes, trace=None) -> bytes:
    """Reference decoder, same read order as the MIPS one. trace(r, w_before, n)
    is called before every write of n bytes with r = index of the next unread
    stream byte."""
    pos = 0
    out = bytearray()
    bitbuf = 0       # value with a sentinel: see getbit
    state = {"p": 0, "q": 0x80000000}

    def getbit():
        q = state["q"]
        bit = q >> 31
        q = (q << 1) & 0xFFFFFFFF
        if q == 0:
            b = stream[state["p"]]
            state["p"] += 1
            q = (b << 24) | 0x00800000
            bit = q >> 31
            q = (q << 1) & 0xFFFFFFFF
        state["q"] = q
        return bit

    def gamma():
        v = 1
        while True:
            v = (v << 1) + getbit()
            if not getbit():
                return v

    def byte():
        b = stream[state["p"]]
        state["p"] += 1
        return b

    def write(chunk_len):
        if trace:
            trace(state["p"], len(out), chunk_len)

    b = byte()
    write(1)
    out.append(b)
    fl = 3
    offset = 0
    while True:
        if not getbit():
            b = byte()
            write(1)
            out.append(b)
            fl = 3
            continue
        if not getbit():
            hi = gamma() - fl
            if hi >= 0:
                offset = (hi << 8) | byte()
                n = gamma()
                if offset < 128 or offset >= 32000:
                    n += 2
                elif offset >= 1280:
                    n += 1
            else:
                n = gamma()
            fl = 2
        elif not getbit():
            c = byte()
            if c == 0:
                return bytes(out)
            offset = c >> 1
            n = (c & 1) + 2
            fl = 2
        else:
            s = (getbit() << 3) | (getbit() << 2) | (getbit() << 1) | getbit()
            write(1)
            out.append(out[-s] if s else 0)
            fl = 3
            continue
        write(n)
        for _ in range(n):
            out.append(out[-offset])


def _split(blob: bytes):
    size = int.from_bytes(blob[4:8], "big")
    total = int.from_bytes(blob[8:12], "big")
    off = int.from_bytes(blob[12:16], "big")
    return size, total, off


def decompress(blob: bytes) -> bytes:
    size, total, off = _split(blob)
    if blob[:4] == MAGIC_B:
        out = _decode(blob[HEADER:HEADER + off][::-1])[::-1]
    else:
        out = _decode(blob[off:total])
    assert len(out) == size
    return out


_INPLACE_FINGERPRINT = cache.fingerprint(__file__)


def in_place_ok(blob: bytes) -> bool:
    """Cached on disk (decoding it in Python is slow): see _in_place_ok."""
    if not cache.enabled():
        return _in_place_ok(blob)
    key = cache.digest("aplib-inplace", _INPLACE_FINGERPRINT, blob)
    hit = cache.get("aplib-inplace", key)
    if hit is not None:
        return hit == b"1"
    ok = _in_place_ok(blob)
    cache.put("aplib-inplace", key, b"1" if ok else b"0")
    return ok


def _in_place_ok(blob: bytes) -> bool:
    """Forward: the game reads the file into the END of the destination (output end
    rounded up to 8) and decodes forwards: no write may reach unread input.
    Backward: the file is at the START and decoding runs from the end downwards."""
    size, total, off = _split(blob)
    end = (size + 7) & ~7
    bad = []
    if blob[:4] == MAGIC_B:
        clen = off
        if ((clen + 7) & ~7) > end:
            return False

        def trace(r, w, n):
            # unread stream is [0, clen - r), written output is [size - w - n, size)
            if w + n > size - (clen - r) and w + n < size:
                bad.append(1)
        stream = blob[HEADER:HEADER + clen][::-1]
    else:
        if total > end:
            return False
        start = end - total + off          # where the stream sits, in output coordinates

        def trace(r, w, n):
            # the last write may run over the unread end marker: the decoder stops
            # as soon as the output is full and never reads it
            if w + n > start + r and w + n < size:
                bad.append(1)
        stream = blob[off:total]
    try:
        out = _decode(stream, trace)
    except IndexError:
        return False
    return not bad and len(out) == size


def compress(raw: bytes, backward: bool = False) -> bytes:
    """Container for raw, or b"" when apultra is missing / the result is not usable."""
    if not _build() or len(raw) < 2:
        return b""
    if backward:
        stream = _stream(raw[::-1])[::-1]
        total = HEADER + ((len(stream) + 7) & ~7)
        blob = (MAGIC_B + len(raw).to_bytes(4, "big") + total.to_bytes(4, "big")
                + len(stream).to_bytes(4, "big") + stream + bytes(total - HEADER - len(stream)))
    else:
        stream = _stream(raw)
        total = (HEADER + len(stream) + 7) & ~7
        off = total - len(stream)
        blob = (MAGIC + len(raw).to_bytes(4, "big") + total.to_bytes(4, "big") + off.to_bytes(4, "big")
                + bytes(off - HEADER) + stream)
    if decompress(blob) != raw:
        return b""
    return blob
