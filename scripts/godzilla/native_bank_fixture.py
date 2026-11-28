"""Declared Godzilla28/32 construction around real native status loader/player.

Uses each actual flag-dependent setup/hidden tree. The native SetStatus neutral
reset/load/TransN-detach/animlock fragment and real player execute; DObj/FTParts/
preallocated original AObj construction is a service, not a constructor claim.
Aliases have no AObj lists. No render/physics/contact branch is trapped.
"""
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import shieldpose as SP
from scripts.rodman.kit_native_fixture import KitRom, KitMips

O, FP, TOP = 0x81000000, 0x81001000, 0x81007000
NODES, AOBJS, PARTS = 0x81100000, 0x81110000, 0x81120000
SCRIPT, COMMON, DESC, MAIN = 0x81200000, 0x81240000, 0x81241000, 0x81A00000
TRS = (0x30, 0x34, 0x38, 0x1C, 0x20, 0x24, 0x40, 0x44, 0x48)
ALIASES = {32: 5, 33: 6, 34: 7, 35: 8}  # Game IDs; source originals1..4 +native common start4.
NULL_ANIMATION = 0xFF7FFFFF


def need(value, message):
    if not value:
        raise ValueError(message)


def native_main_memory(fighter, tree_data, aliases):
    data = bytearray(fighter.main)
    for field, target in fighter.main_int.items():
        struct.pack_into('>I', data, field, MAIN + target)
    # Required pointers are internal in the actual Giga template. Do not guess
    # an external shield/modelpart resource; those paths are not executed here.
    for off in (0x29C, 0x2A0):
        pointer = fighter.ptr_main(fighter.attr + off)
        need(pointer is not None and pointer[0] == 'main', 'Actual internal setup/animlock table required')
    if aliases:
        for off in (0x29C, 0x2A0):
            pointer = fighter.ptr_main(fighter.attr + off)[1]
            word0, word1 = struct.unpack_from('>2I', data, pointer)
            for game in ALIASES:
                body = game - 4
                if body < 32:
                    word0 |= 1 << (31 - body)
                else:
                    word1 |= 1 << (63 - body)
            struct.pack_into('>2I', data, pointer, word0, word1)
    struct.pack_into('>I', data, fighter.attr + 0x2D4, COMMON)
    need(fighter.ptr_main(fighter.attr + 0x324) is None, 'Actual no-translate-scales giant contract required')
    return data


def install(rom, fighter, joints, tree_data, binary, head, flags, aliases=False):
    c = KitMips(rom)
    kids = SP.tree_from_data(tree_data, flags & 0xFFFFFFE0)
    top = kids.get(0, [])
    need(len(top) == 1, 'Actual flag tree must have one pre-load TopN child')
    order = SP.walk(kids, top[0])
    array, pointers = __import__('figatree').pointer_array(binary, head)
    need(len(array) == len(order), 'Exact native parser tree/array role count required')
    present = set(order) | {0}
    need(max(present) < 37 and (set(ALIASES) <= present if aliases else not set(ALIASES) & present),
         'Actual37-entry native joint-array bound/alias membership required')
    c.map(O, bytes(0x10000))
    c.map(NODES, bytes(37 * 0x100))
    c.map(AOBJS, bytes(37 * 10 * 0x24))
    c.map(PARTS, bytes(37 * 0xE0))
    c.map(MAIN, native_main_memory(fighter, tree_data, aliases))
    c.map(COMMON, bytes(32))
    desc = b''.join(struct.pack('>II9f', j.depth, 0, *j.t, *j.r, *j.s) for j in joints)
    c.map(DESC, desc + (0x12).to_bytes(4, 'big') + bytes(40))
    relocated = bytearray(binary)
    for field, target in pointers.items():
        struct.pack_into('>I', relocated, field, SCRIPT + target)
    c.map(SCRIPT, relocated)
    c.map(0x80130100, rom.block(0x80130100, 0x74))
    c.write(O + 0x84, FP)
    c.write(O + 0x74, TOP)
    c.write(FP + 4, O)
    c.write(FP + 8, 0x35)  # Captured native Giga identity; not a newly compiled Godzilla ID.
    c.write(FP + 0xE, 1, 1)
    c.write(FP + 0x24, 10)
    c.write(FP + 0x28, 0)
    c.write(FP + 0x44, 1)
    c.write(FP + 0x198, flags)
    c.write(FP + 0x9C8, MAIN + fighter.attr)
    c.write(FP + 0x9CC, SCRIPT)
    c.float_at(FP + 0xF8, 0.)
    c.float_at(FP + 0xFC, 1.)
    c.write(COMMON, DESC)
    c.write(FP + 0x8E8, TOP)
    c.write(TOP + 4, O)
    c.write(TOP + 0x14, 1)
    c.write(TOP + 0x10, NODES + top[0] * 0x100)
    c.write(TOP + 0x74, NULL_ANIMATION)
    c.float_at(TOP + 0x78, 1.)
    c.float_at(TOP + 0x40, 1.)
    c.float_at(TOP + 0x44, 1.)
    c.float_at(TOP + 0x48, 1.)
    parents = {child: parent for parent, children in kids.items() for child in children}
    for game in order:
        node, parts = NODES + game * 0x100, PARTS + game * 0xE0
        parent = parents[game]
        siblings = kids[parent]
        at = siblings.index(game)
        c.write(FP + 0x8E8 + game * 4, node)
        c.write(node + 4, O)
        c.write(node + 8, NODES + siblings[at + 1] * 0x100 if at + 1 < len(siblings) else 0)
        c.write(node + 0xC, NODES + siblings[at - 1] * 0x100 if at else 0)
        c.write(node + 0x10, NODES + kids[game][0] * 0x100 if kids[game] else 0)
        c.write(node + 0x14, TOP if parent == 0 else NODES + parent * 0x100)
        c.write(node + 0x84, parts)
        c.write(parts + 0xC, 1, 1)
        c.write(parts + 0xD, game, 1)
        c.write(parts + 0xE, 0, 1)
        c.float_at(node + 0x78, 1.)
        c.write(node + 0x74, NULL_ANIMATION)
        if game >= 4:
            joint = joints[game - 4]
            values = (*joint.r, *joint.t, *joint.s)
        else:
            # Existing native export lists TransN/XRotN/YRotN without any TRS;
            # glTF identity defaults match native SetStatus root neutral reset.
            values = (0., 0., 0., 0., 0., 0., 1., 1., 1.)
        for off, value in zip(TRS, values):
            c.float_at(node + off, float(value))
        if game not in ALIASES:
            first = AOBJS + game * 10 * 0x24
            c.write(node + 0x6C, first)
            for track in range(10):
                obj = first + track * 0x24
                c.write(obj, obj + 0x24 if track < 9 else 0)
                c.write(obj + 4, track + 1, 1)
                c.write(obj + 5, 0, 1)
    saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition
    try:
        c.r[29] -= 0x100
        c.r[17] = FP
        c.write(c.r[29] + 0x84, MAIN + fighter.attr)
        c.write(c.r[29] + 0x90, O)
        c.write(c.r[29] + 0x98, 0)
        c.float_at(c.r[29] + 0x9C, 1.)
        # Same real loader fragment as the established ordinary25 fixture,
        # now with actual per-flag roots and full28/32 own descriptors.
        c.run(0x800E766C, stop_at=0x800E780C, limit=240000)
    finally:
        c.r[:], c.f[:], c.hi, c.lo, c.condition = saved
    c.run(0x800E07D4, a0=O, limit=240000)  # First native frame, without attack/event scripts.
    return c, dict(present=sorted(present), pre_load_parser_order=order,
                   post_load_parents={g: c.read(NODES + g * 0x100 + 0x14) for g in order})


def state(c, present, delta=0):
    rows = {}
    for game in present:
        node = TOP if game == 0 else NODES + game * 0x100
        pointer = c.read(node + 0x70)
        normalized_pointer = pointer - SCRIPT - delta if SCRIPT <= pointer < SCRIPT + 0x40000 else pointer
        rows[game] = dict(TRS_words=[c.read(node + off) for off in TRS], flags=c.read(node + 0x54, 1),
            script_cursor=normalized_pointer, wait_word=c.read(node + 0x74), frame_word=c.read(node + 0x7C),
            is_have_anim=c.read(PARTS + game * 0xE0 + 0xE, 1) if game else 0)
    return dict(joints=rows, GObj_frame_word=c.read(O + 0x78), motion_flags=c.read(FP + 0x198),
                previous_TransN_words=[c.read(FP + off) for off in (0x19C, 0x1A0, 0x1A4)])


def alias_null(c):
    for game in ALIASES:
        node = NODES + game * 0x100
        need(c.read(node + 0x6C) == 0 and c.read(node + 0x70) == 0 and
             c.read(node + 0x74) == NULL_ANIMATION and c.read(PARTS + game * 0xE0 + 0xE, 1) == 0,
             'Native trueNULL alias unexpectedly acquired an AObj/program/clock')
