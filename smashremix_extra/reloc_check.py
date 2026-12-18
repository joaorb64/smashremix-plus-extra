"""Build-time sanity check for relocatable (lbReloc-style) files.

The RDP reads textures with 64-bit DMA: a G_SETTIMG address that isn't 8-byte aligned is
rounded down, so the image shows shifted / garbled on hardware and accurate emulators (HLE
emulators like mupen read the exact address and look fine). Adding a pointer or a few bytes
before the image data in a hand-edited file is enough to break it.

check_texture_alignment() walks the file's pointer chain (each 32-bit cell: next cell's word
index << 16 | target word index, 0xFFFF ends it, head at `head`) and warns about
  * cells that are the operand of a G_SETTIMG (0xFD) whose target isn't 8-byte aligned,
  * arrays of 3+ adjacent pointers spaced >= 0x80 bytes apart (sprite bitmap tables) whose
    targets aren't 8-byte aligned.
It stays silent for files that don't look like such a chain."""
import struct


def _walk(d, head):
    cells, seen, o = [], set(), head
    while True:
        if o % 4 or o < 0 or o + 4 > len(d) or o in seen:
            return None
        seen.add(o)
        w = struct.unpack('>I', d[o:o + 4])[0]
        nxt, tgt = w >> 16, w & 0xFFFF
        if tgt * 4 >= len(d):
            return None
        cells.append((o, tgt * 4))
        if nxt == 0xFFFF:
            return cells
        o = nxt * 4
        if len(cells) > 100000:
            return None


def check_texture_alignment(path, head, name=None):
    """-> list of warning strings (also empty when the file isn't a pointer-chain file)."""
    try:
        d = open(path, 'rb').read()
    except OSError:
        return []
    cells = _walk(d, head) if head is not None else None
    if not cells or len(cells) < 2:
        return []
    out = []
    label = name or path
    for o, t in cells:
        if o >= 4 and d[o - 4] == 0xFD and t % 8:
            out.append(f'{label}: G_SETTIMG at 0x{o - 4:X} points to 0x{t:X} (not 8-byte aligned: '
                       'the texture draws shifted on hardware)')
    by_off = dict(cells)
    for o, t in cells:
        run = [t]
        p = o + 4
        while p in by_off:
            run.append(by_off[p])
            p += 4
        if len(run) >= 3 and o - 4 not in by_off and all(b - a >= 0x80 for a, b in zip(run, run[1:])):
            for i, tt in enumerate(run):
                if tt % 8:
                    out.append(f'{label}: bitmap pointer at 0x{o + 4 * i:X} -> 0x{tt:X} is not 8-byte '
                               'aligned (the image draws shifted on hardware / ares; pad before the image data)')
    return out
