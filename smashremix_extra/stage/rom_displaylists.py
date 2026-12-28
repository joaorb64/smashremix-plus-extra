"""Display list cleanup (displaylist.py) for the stages already in the base ROM: vanilla and
Smash Remix. Extra stages are cleaned as they are built (processor.py)."""
import os
import re
import struct

from smashremix_extra import ge_bin
from smashremix_extra.stage import displaylist

VANILLA_TABLE = 0xA7D20          # 41 {header file id, MPGroundData offset}, see Stages.asm
VANILLA_STAGES = 41


def header_ids(rom, file_asm, stages_asm):
    """{header file id: (is vanilla, MPGroundData offset or None)}"""
    out = {}
    for i in range(VANILLA_STAGES):
        file_id, offset = struct.unpack_from(">II", rom, VANILLA_TABLE + 8 * i)
        out[file_id] = (True, offset)
    with open(file_asm, encoding="utf-8") as f:
        ids = re.findall(r"constant\s+STG_\w+_HEADER\s*\(\s*(0x[0-9A-Fa-f]+)", f.read())
    with open(stages_asm, encoding="utf-8") as f:
        text = f.read()
    start = text.index("scope header {")
    ids += re.findall(r"constant\s+\w+\s*\(\s*(0x[0-9A-Fa-f]+)",
                      text[start:text.index("\n    }", start)])
    for file_id in ids:
        out.setdefault(int(file_id, 16), (False, None))
    return out


def _chain(data, head):
    if head is None:
        return []
    return [(n.field, n.target) for n in ge_bin.walk_chain(data, head)]


def layer_files(entries, headers):
    """{geometry file id: (is vanilla, file offsets of its DObjDesc lists)}"""
    out = {}
    for header_id, (vanilla, offset) in sorted(headers.items()):
        if not 0 < header_id < len(entries):
            continue
        entry = entries[header_id]
        data = bytes(entry.extract("data"))
        # the n-th pointer of the external chain goes into the n-th file of the reqlist
        external = {}
        for i, (field, target) in enumerate(_chain(data, entry.res)):
            external[field] = (struct.unpack_from(">H", entry.idx, 2 * i)[0], target)
        if offset is None:       # break the targets / platforms start the file, others at 0x14
            offset = 0 if 0 in external else 0x14
        for layer in range(4):
            if offset + 0x10 * layer in external:
                file_id, target = external[offset + 0x10 * layer]
                was_vanilla, roots = out.get(file_id, (False, set()))
                roots.add(target)
                # a file a vanilla stage shares with a Remix stage counts as vanilla
                out[file_id] = (was_vanilla or vanilla, roots)
    return out


def optimize_rom_stages(injector, file_asm, stages_asm, vanilla=False, remix=False):
    """Clean the display lists of the base ROM's stage files in `injector`."""
    files = layer_files(injector.entries, header_ids(injector.n64.rom, file_asm, stages_asm))
    updates = []
    totals = {"files": 0, "failed": 0, "commands": [0, 0], "vertices": [0, 0]}
    for file_id, (is_vanilla, roots) in sorted(files.items()):
        if not (vanilla if is_vanilla else remix):
            continue
        entry = injector.entries[file_id]
        data = bytes(entry.extract("data"))
        head = ge_bin.CHAIN_END if entry.tbl is None else entry.tbl
        external = ge_bin.CHAIN_END if entry.res is None else entry.res
        try:
            res = displaylist.optimize(data, head, sorted(roots), external)
        except (ValueError, IndexError, struct.error) as e:
            print(f"display lists: file 0x{file_id:X} left as it was: {e}")
            totals["failed"] += 1
            continue
        totals["files"] += 1
        for i in range(2):
            totals["commands"][i] += res.commands[i]
            totals["vertices"][i] += res.vertices[i]
        if res.data != data:
            updates.append((file_id, res.data, None if entry.tbl is None else res.head))
    injector.replace_data(updates)
    return totals
