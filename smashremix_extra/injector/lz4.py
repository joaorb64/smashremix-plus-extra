"""LZ4 block encoder/decoder for the files the game loads mid-match.

VPK0 (the game's own format) is a bit-by-bit Huffman decoder: too slow for the
fighter animations, which load whenever a fighter changes action. LZ4 decodes
with byte copies only. appender/extra_imports/LZ4.asm hooks
syDmaReadVpk0 and decodes files that start with the header below.

File layout (stored with the table's "compressed" flag set):
    "lz4 "          4 bytes magic
    decompressed    4 bytes big-endian, size in bytes
    total           4 bytes big-endian, length of the whole stored file, a
                    multiple of 8 (this is what the game reads from the ROM)
    offset          4 bytes big-endian, where the LZ4 block starts (16 + pad)
    padding         zeros, so that the block ENDS exactly at "total"
    LZ4 block       standard LZ4 block format (token, literals, 16-bit LE
                    offset, match), the last sequence is literals only

The game decodes in place (see LZ4.asm): the stored file is read into the end of
the destination buffer so its last byte lands at the buffer end (rounded up to 8,
the allocator leaves that padding) and is decoded forwards from there. Fighter
animations load from small game-object threads whose stacks have no room for
the 0x418 byte stream buffer VPK0 uses, and a stack buffer would also have to
be refilled from the ROM every 1 KB. in_place_ok() checks that the output never
overtakes the unread input for a given file; files that fail stay uncompressed.
"""

MAGIC = b"lz4 "
MIN_MATCH = 4
MAX_OFFSET = 0xFFFF
CHAIN_DEPTH = 48


def _match_len(data: bytes, a: int, b: int, limit: int) -> int:
    n = 0
    # compare in chunks, then bytewise (a < b, overlap allowed)
    while n + 8 <= limit and data[a + n:a + n + 8] == data[b + n:b + n + 8]:
        n += 8
    while n < limit and data[a + n] == data[b + n]:
        n += 1
    return n


def _emit(out: bytearray, lits: bytes, offset: int, match_len: int) -> None:
    lit_len = len(lits)
    token = (min(lit_len, 15) << 4) | (min(match_len - MIN_MATCH, 15) if match_len else 0)
    out.append(token)
    if lit_len >= 15:
        rest = lit_len - 15
        while rest >= 255:
            out.append(255)
            rest -= 255
        out.append(rest)
    out += lits
    if match_len:
        out += offset.to_bytes(2, "little")
        if match_len - MIN_MATCH >= 15:
            rest = match_len - MIN_MATCH - 15
            while rest >= 255:
                out.append(255)
                rest -= 255
            out.append(rest)


def compress_block(data: bytes) -> bytes:
    """Greedy-with-lazy LZ4 block."""
    n = len(data)
    out = bytearray()
    heads = {}
    anchor = 0
    pos = 0
    # standard LZ4 wants the last 5 bytes as literals and the last match to
    # start 12 bytes before the end. The in-game decoder stops when the output
    # is full, so matches may reach the end and the empty closing token is left
    # out: that last byte of slack is what makes in-place decoding work.
    last_match_start = n - 4
    limit_end = n

    def best_at(p):
        if p > last_match_start or p + MIN_MATCH > n:
            return 0, 0
        key = data[p:p + 4]
        best_len = 0
        best_off = 0
        chain = heads.get(key)
        if chain:
            tried = 0
            for start in reversed(chain):
                off = p - start
                if off > MAX_OFFSET:
                    break
                length = _match_len(data, start, p, limit_end - p)
                if length > best_len:
                    best_len, best_off = length, off
                tried += 1
                if tried >= CHAIN_DEPTH or best_len >= 255 + 15:
                    break
        return best_len, best_off

    def insert(p):
        if p + 4 <= n:
            lst = heads.setdefault(data[p:p + 4], [])
            lst.append(p)
            if len(lst) > 4 * CHAIN_DEPTH:
                del lst[:2 * CHAIN_DEPTH]

    while pos <= last_match_start:
        length, off = best_at(pos)
        if length >= MIN_MATCH:
            # lazy: is the next position clearly better?
            insert(pos)
            l2, o2 = best_at(pos + 1)
            if l2 > length + 1:
                pos += 1
                continue
            _emit(out, data[anchor:pos], off, length)
            for p in range(pos + 1, pos + length):
                insert(p)
            pos += length
            anchor = pos
        else:
            insert(pos)
            pos += 1
    if anchor < n:
        _emit(out, data[anchor:], 0, 0)
    return bytes(out)


HEADER = 16


def compress(data: bytes) -> bytes:
    """Whole file: header + padding + block."""
    block = compress_block(bytes(data))
    offset = HEADER + (-(HEADER + len(block))) % 8
    total = offset + len(block)
    return (MAGIC + len(data).to_bytes(4, "big") + total.to_bytes(4, "big")
            + offset.to_bytes(4, "big") + bytes(offset - HEADER) + block)


def in_place_ok(blob: bytes) -> bool:
    """True if LZ4.asm can decode this file inside its destination buffer: the
    stored file ends at the buffer end rounded up to 8 and the output must never
    write over input that has not been read yet."""
    size = int.from_bytes(blob[4:8], "big")
    total = int.from_bytes(blob[8:12], "big")
    offset = int.from_bytes(blob[12:16], "big")
    end = ((size + 7) & ~7)             # buffer offset where the stored file ends
    start = end - total                 # buffer offset of blob[0]
    if start < 0:
        return False
    pos = offset
    out = 0
    while pos < total:
        token = blob[pos]
        pos += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = blob[pos]
                pos += 1
                lit += b
                if b != 255:
                    break
        # literal bytes are copied forwards one at a time: out must not pass in
        if out > start + pos:
            return False
        pos += lit
        out += lit
        if pos >= total:
            break
        pos += 2
        m = token & 15
        if m == 15:
            while True:
                b = blob[pos]
                pos += 1
                m += b
                if b != 255:
                    break
        m += MIN_MATCH
        out += m
        if out > start + pos:           # the match must not write over unread input
            return False
    return True


def decompress(blob: bytes) -> bytes:
    """Reference decoder, step for step what LZ4.asm does."""
    assert blob[:4] == MAGIC
    size = int.from_bytes(blob[4:8], "big")
    src = int.from_bytes(blob[12:16], "big")
    out = bytearray()
    while len(out) < size:
        token = blob[src]
        src += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = blob[src]
                src += 1
                lit += b
                if b != 255:
                    break
        out += blob[src:src + lit]
        src += lit
        if len(out) >= size:
            break
        offset = blob[src] | (blob[src + 1] << 8)
        src += 2
        m = token & 15
        if m == 15:
            while True:
                b = blob[src]
                src += 1
                m += b
                if b != 255:
                    break
        m += MIN_MATCH
        start = len(out) - offset
        for i in range(m):
            out.append(out[start + i])
    return bytes(out[:size])
