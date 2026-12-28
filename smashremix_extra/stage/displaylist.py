"""Lossless cleanup of the display lists in a model file (stage.bin, item models).

Exporters leave work in the display lists that changes nothing on screen but that the
RSP / RDP still do on every frame. For each display list this removes:

  * render state (othermode, geometry mode, combiner, colors, G_TEXTURE) set to the value
    it already has, or overwritten before anything uses it
  * pipe syncs with nothing drawn or loaded since the previous one
  * vertices that no triangle uses: a G_VTX only loads what is used, into the same slots

The draw order, the triangles, the textures and the state each list leaves behind are the
same as before. Every list is rewritten inside its own space (the rest is zero filled): the
file keeps its size and nothing else moves, so offsets written in hazards.asm stay valid
unless they point at a command inside a display list. Each result is simulated against the
original, and a list that isn't equivalent, or that has commands this doesn't know, is left
as it was.
"""
import os
import struct
from collections import namedtuple

from smashremix_extra import ge_bin

G_VTX, G_TRI1, G_TRI2, G_DL, G_ENDDL = 0x01, 0x05, 0x06, 0xDE, 0xDF
G_TEXTURE, G_GEOMETRYMODE = 0xD7, 0xD9
G_OTHERMODE_L, G_OTHERMODE_H = 0xE2, 0xE3
G_PIPESYNC, G_LOADTLUT, G_LOADBLOCK, G_LOADTILE = 0xE7, 0xF0, 0xF3, 0xF4
G_SETCOLORS = (0xF8, 0xF9, 0xFA, 0xFB)       # fog, blend, prim, env
G_SETCOMBINE = 0xFC
STATE = (G_TEXTURE, G_GEOMETRYMODE, G_OTHERMODE_L, G_OTHERMODE_H, G_SETCOMBINE) + G_SETCOLORS
LOADS = (G_LOADTLUT, G_LOADBLOCK, G_LOADTILE)
# passed through: tile setup, texture image, load / tile sync, segment / light writes
PLAIN = (0xF2, 0xF5, 0xFD, 0xE6, 0xE8, 0xDB, 0xDC)
KNOWN = STATE + LOADS + PLAIN + (G_VTX, G_TRI1, G_TRI2, G_DL, G_ENDDL, G_PIPESYNC)

# An unused gap this long inside a vertex load is worth a second G_VTX (when there is room)
SPLIT_GAP = 4

Cmd = namedtuple("Cmd", "w0 w1 ptr")         # ptr: file offset w1 points at, or None
Result = namedtuple("Result", "data head lists skipped commands vertices")


def _effect(c):
    """{state bit or register: value} the state command sets."""
    op = c.w0 >> 24
    if op in (G_OTHERMODE_L, G_OTHERMODE_H):
        length = (c.w0 & 0xFF) + 1
        shift = 32 - (c.w0 >> 8 & 0xFF) - length
        return {(op, i): c.w1 >> i & 1 for i in range(shift, shift + length)}
    if op == G_GEOMETRYMODE:
        # cleared where w0's bit is 0, then w1's bits set
        return {(op, i): c.w1 >> i & 1 for i in range(24)
                if c.w1 >> i & 1 or not c.w0 >> i & 1}
    return {op: (c.w0, c.w1)}


def _vtx(c):
    """(count, first slot) of a G_VTX."""
    count = c.w0 >> 12 & 0xFF
    return count, (c.w0 >> 1 & 0x7F) - count


def _slots(c):
    """Vertex slots of the triangles in a G_TRI1 / G_TRI2."""
    words = (c.w0, c.w1) if c.w0 >> 24 == G_TRI2 else (c.w0,)
    return [(w >> s & 0xFF) // 2 for w in words for s in (16, 8, 0)]


def _drop_unchanged(cmds):
    known, out = {}, []
    for c in cmds:
        op = c.w0 >> 24
        if op in STATE:
            effect = _effect(c)
            if all(known.get(k) == v for k, v in effect.items()):
                continue
            known.update(effect)
        elif op == G_DL:
            known = {}
        out.append(c)
    return out


def _drop_overwritten(cmds):
    dead, out = set(), []                    # state written again before it is used
    for c in reversed(cmds):
        op = c.w0 >> 24
        if op in STATE:
            effect = _effect(c)
            if dead.issuperset(effect):
                continue
            dead.update(effect)
        elif op != G_PIPESYNC and op not in PLAIN:
            dead = set()                     # draws, loads, vertices (lighting, texgen), calls, end
        out.append(c)
    return out[::-1]


def _drop_syncs(cmds):
    busy, out = True, []                     # what ran before the list is unknown
    for c in cmds:
        op = c.w0 >> 24
        if op == G_PIPESYNC:
            if not busy:
                continue
            busy = False
        elif op in LOADS or op in (G_TRI1, G_TRI2, G_DL):
            busy = True
        out.append(c)
    return out


def _used_vertices(cmds, keep_live):
    """{index of a G_VTX: slots of it that are used}. keep_live: count what is still loaded at
    the end of the list as used (another list may draw with it)."""
    owner, used = {}, {}
    for i, c in enumerate(cmds):
        op = c.w0 >> 24
        if op == G_VTX:
            count, first = _vtx(c)
            used[i] = set()
            owner.update((s, i) for s in range(first, first + count))
        elif op in (G_TRI1, G_TRI2):
            for s in _slots(c):
                if s in owner:
                    used[owner[s]].add(s)
        elif op == G_DL and c.ptr is not None or op == G_ENDDL and keep_live:
            for s, load in owner.items():
                used[load].add(s)
    return used


def _trim_vertices(cmds, keep_live, room):
    """room: commands the list may grow by from splitting a load at an unused gap."""
    used, out = _used_vertices(cmds, keep_live), []
    for i, c in enumerate(cmds):
        if i not in used or c.ptr is None:
            out.append(c)
            continue
        slots = sorted(used[i])
        if not slots:
            room += 1
            continue
        runs = [[slots[0], slots[0]]]
        for s in slots[1:]:
            if s - runs[-1][1] - 1 >= SPLIT_GAP and room > 0:
                runs.append([s, s])
                room -= 1
            else:
                runs[-1][1] = s
        first = _vtx(c)[1]
        for a, b in runs:
            count, ptr = b - a + 1, c.ptr + 16 * (a - first)
            out.append(Cmd(G_VTX << 24 | count << 12 | (b + 1) << 1, None, ptr))
    return out


def _simulate(cmds, keep_live):
    """What the list does: each draw / load / call with the state it runs with, and the state
    and vertices left at the end. A vertex is (where it's loaded from, the state it's
    transformed with)."""
    state, slots, events, setup = {}, {}, [], []
    for c in cmds:
        op = c.w0 >> 24
        if op in STATE:
            state.update(_effect(c))
        elif op == G_VTX:
            count, first = _vtx(c)
            mode = frozenset((k, v) for k, v in state.items()
                             if k == G_TEXTURE or isinstance(k, tuple) and k[0] == G_GEOMETRYMODE)
            base = ("file", c.ptr) if c.ptr is not None else ("segment", c.w1)
            for n in range(count):
                slots[first + n] = (base[0], base[1] + 16 * n, mode, len(setup))
        elif op in (G_TRI1, G_TRI2):
            events.append((op, tuple(slots.get(s, ("before", s)) for s in _slots(c)),
                           frozenset(state.items()), len(setup)))
        elif op == G_DL:
            live = frozenset(slots.items()) if c.ptr is not None else None
            events.append((op, c.w0, c.w1 if c.ptr is None else c.ptr, frozenset(state.items()), live))
            state = {}
        elif op in LOADS or op in PLAIN:
            setup.append((c.w0, c.w1 if c.ptr is None else c.ptr))
            if op in LOADS:
                events.append((op, frozenset(state.items()), len(setup)))
    return events, setup, state, slots if keep_live else None


def _clean(cmds, keep_live):
    out, before = cmds, None
    while out != before:                     # dropping one command can make another one redundant
        before = out
        out = _drop_syncs(_drop_overwritten(_drop_unchanged(out)))
    return _trim_vertices(out, keep_live, len(cmds) - len(out))


def _chain(d, head):
    """[(field, target)] of a relocation chain, in chain order."""
    if head >= ge_bin.CHAIN_END or head + 4 > len(d):
        return []
    return [(n.field, n.target) for n in ge_bin.walk_chain(d, head)]


def optimize(data, head, roots, external_head=ge_bin.CHAIN_END):
    """Clean the display lists of the DObjDesc lists at `roots` (file offsets).
    head: the file's internal relocation chain (config.yaml `offsets`, first value).
    -> Result(data, head, lists, skipped, commands (before, after), vertices (before, after));
    head changes only when its field was inside a display list and moved."""
    d = bytes(data)
    chain = _chain(d, head)
    target = dict(chain)
    external = {f for f, _ in _chain(d, external_head)}
    lists = {}
    skipped = 0
    for dl in ge_bin.find_display_lists(d, head, roots):
        cmds = [Cmd(w0, w1, target.get(o + 4)) for o, w0, w1 in dl.cmds]
        # commands after a G_DL branch aren't part of the list
        for i, c in enumerate(cmds):
            if c.w0 >> 24 == G_DL and c.w0 >> 16 & 0xFF:
                cmds = cmds[:i + 1]
                break
        lists[dl.start] = cmds

    # Vertices left loaded by a list matter only if some list draws with vertices it didn't load
    def foreign(cmds):
        loaded = set()
        for c in cmds:
            op = c.w0 >> 24
            if op == G_VTX:
                count, first = _vtx(c)
                loaded.update(range(first, first + count))
            elif op in (G_TRI1, G_TRI2) and not loaded.issuperset(_slots(c)):
                return True
        return False
    keep_live = any(foreign(cmds) for cmds in lists.values())

    out = bytearray(d)
    moved = {}                               # start of a rewritten list -> [(new field, target)]
    commands, vertices = [0, 0], [0, 0]
    targets = set(target.values())
    for start, cmds in sorted(lists.items()):
        end = start + 8 * len(cmds)
        fields = range(start, end, 4)
        new = cmds
        ok = (all(c.w0 >> 24 in KNOWN for c in cmds)
              and all((o - start) % 8 == 4 for o in fields if o in target)
              and not any(o in external for o in fields)
              and not any(start < t < end for t in targets)         # entered halfway
              and not any(start < s < end for s in lists))
        if ok:
            new = _clean(cmds, keep_live)
            ok = (len(new) <= len(cmds)
                  and _simulate(new, keep_live) == _simulate(cmds, keep_live))
        if not ok:
            skipped += 1
            new = cmds
        for i, seq in enumerate((cmds, new)):
            commands[i] += len(seq)
            vertices[i] += sum(_vtx(c)[0] for c in seq if c.w0 >> 24 == G_VTX)
        if new == cmds:
            continue
        out[start:end] = bytes(end - start)
        moved[start] = (end, [])
        for i, c in enumerate(new):
            o = start + 8 * i
            struct.pack_into(">II", out, o, c.w0, c.w1 if c.ptr is None else 0)
            if c.ptr is not None:
                moved[start][1].append((o + 4, c.ptr))

    if moved:
        inside = {o for start, (end, _) in moved.items() for o in range(start, end, 4)}
        nodes = [(f, t) for f, t in chain if f not in inside]
        for _, new_nodes in moved.values():
            nodes += new_nodes
        # the order doesn't matter inside a file; keep the head's field first if it still exists
        nodes.sort(key=lambda n: (n[0] != head, n[0]))
        for i, (field, tgt) in enumerate(nodes):
            nxt = nodes[i + 1][0] // 4 if i + 1 < len(nodes) else 0xFFFF
            struct.pack_into(">HH", out, field, nxt, tgt // 4)
        if nodes:
            head = nodes[0][0]
    return Result(bytes(out), head, len(lists), skipped, tuple(commands), tuple(vertices))


def stage_roots(header, ground_offset):
    """File offsets in stage.bin of the DObjDesc lists of the four layers (MPGroundData.gr_desc)."""
    fields = dict(_chain(header, ground_offset))
    return [fields[o] for o in range(ground_offset, ground_offset + 0x40, 0x10) if o in fields]


def optimize_file(path, head, roots, external_head=ge_bin.CHAIN_END):
    """optimize() on a file, in place. -> Result"""
    with open(path, "rb") as f:
        data = f.read()
    res = optimize(data, head, roots, external_head)
    if res.data != data:
        tmp = f"{path}.tmp"
        with open(tmp, "wb") as f:
            f.write(res.data)
        os.replace(tmp, path)
    return res
