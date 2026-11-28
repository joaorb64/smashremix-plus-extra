"""Prospective own32 setup policy and read-only actual native DObj reader.

Only four alias setup bits change in a private Main copy. Original animlocks,
hidden table, descriptor bytes, motion flags and native initialization remain.
This is not a production Main writer or a replacement display implementation.
"""
import copy
import hashlib
from pathlib import Path
import struct

from scripts.godzilla.constructor_fixture_v3 import (
    ALIAS_IDS, O, FP, CHARACTER, need, snapshot)

CONSTRUCTOR_SHA = '1882b88e2d4e581fecc6b76a6b788ef30981f2dbd7e3fa3a6dba353279f905b2'
EMITTED_SHA = '79217763213a7a9eb313c385b55ee3a3df0ab4824db99794ee5cd606146384fa'
EXPANDED_SHA = 'a08bc0ca22359c910521596d553f7ef47cccf249a61a0cdcb2530b9551f3734f'
BANK_SHA = 'b6d504e1a56f3af3aa3dc1829f51b6de0f355dfd5a85f67c138693253c74da53'
ROM_SHA = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
MAIN_SHA = '5960e52d9a41b1303bf5b7f9b5e2313cafce52871eb473a8752efb101da085eb'
ORIGINAL_SETUP = (4227858400, 0)
ORIGINAL_LOCKS = (35670592, 0)
ALIAS_SOURCE = {32: 5, 33: 6, 34: 7, 35: 8}
ALIAS_PARENT = {32: 4, 33: 32, 34: 33, 35: 34}
# Unlike EB528, this native operation resets mode1 on every descendant.
# It still leaves mode3 intact. Actual playback/display proof remains pending.
PROPOSED_ALIAS_REFRESH = 0x800EB648


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def masks(fighter):
    result = {}
    for name, field in [('setup', 0x29C), ('animlock', 0x2A0)]:
        target = fighter.ptr_main(fighter.attr + field)
        need(target is not None and target[0] == 'main', 'Actual internal native mask table required')
        result[name] = struct.unpack_from('>2I', fighter.main, target[1])
    return result


def prospective_fighter(fighter):
    """Declare alias setup, never manufacture nodes or overwrite native flags."""
    before = masks(fighter)
    need(before == {'setup': ORIGINAL_SETUP, 'animlock': ORIGINAL_LOCKS},
         'Exact actual original setup/lock masks required')
    target = fighter.ptr_main(fighter.attr + 0x29C)[1]
    new_setup = (ORIGINAL_SETUP[0] | 0xF, ORIGINAL_SETUP[1])
    data = bytearray(fighter.main)
    struct.pack_into('>2I', data, target, *new_setup)
    changed = [i for i, (a, b) in enumerate(zip(fighter.main, data)) if a != b]
    need(changed == [target + 3] and (fighter.main[target + 3] ^ data[target + 3]) == 0xF,
         'Only original clear descriptor28..31 setup bits may change')
    result = copy.deepcopy(fighter)
    result.main = bytes(data)
    need(masks(result) == {'setup': new_setup, 'animlock': ORIGINAL_LOCKS},
         'Alias setup must leave all original animlock bits unchanged')
    return result, dict(original_setup=list(ORIGINAL_SETUP), proposed_setup=list(new_setup),
        original_and_proposed_animlock=list(ORIGINAL_LOCKS), changed_Main_byte_offsets=changed,
        changed_bits='Only setup descriptors28..31/game32..35 become1',
        original_Main_RAW_sha256=hashlib.sha256(fighter.main).hexdigest(),
        prospective_private_Main_RAW_sha256=hashlib.sha256(result.main).hexdigest(),
        alias_animlock_bits=False, source_bytes_written=False)


def original_projection(state):
    """Remove just the new subtree when comparing all native original states."""
    rows = state['nodes']
    def skip(game, direction):
        visited = set()
        while game in ALIAS_IDS:
            need(game not in visited, 'Alias link cycle during original projection')
            visited.add(game)
            game = rows[game][direction]
        return game
    normalized = {}
    for game, row in rows.items():
        if game in ALIAS_IDS:
            continue
        copied = copy.deepcopy(row)
        need(copied['parent'] not in ALIAS_IDS, 'Original node reparented into an alias')
        copied['child'] = skip(copied['child'], 'next')
        copied['next'] = skip(copied['next'], 'next')
        copied['prev'] = skip(copied['prev'], 'prev')
        normalized[game] = copied
    return dict(nodes=normalized, present_game_joints=sorted(normalized),
        is_use_animlocks_bit=state['is_use_animlocks_bit'], motion_flags=state['motion_flags'],
        original_hidden_helper_game9_present=state['original_hidden_helper_game9_present'],
        original_hidden_helper_game31_present=state['original_hidden_helper_game31_present'])


def draw_order(state):
    """Walk observed link IDs; useful with saved real native snapshots as well."""
    rows = state['nodes']
    order, visited = [], set()
    def descend(game):
        need(game in rows and game not in visited, 'Actual native draw tree has a foreign/cyclic node')
        visited.add(game)
        order.append(game)
        child, previous = rows[game]['child'], None
        while child is not None:
            need(child in rows and rows[child]['parent'] == game and rows[child]['prev'] == previous,
                 'Actual native child/sibling links are not reciprocal')
            descend(child)
            previous, child = child, rows[child]['next']
    descend(0)
    need(visited == rows.keys(), 'Allocated native node is outside the observed TopN draw tree')
    return order


def display_nodes(cpu, pools, descriptor_pairs, require_aliases):
    """Read real allocations/links, including absent helpers and detached TransN.

    This only inspects the actual constructor's pointers. It does not execute
    display or fill a static32 node table. Returned addresses are observations.
    """
    state = snapshot(cpu, pools)
    pointers = {g: cpu.read(FP + 0x8E8 + g * 4) for g in state['present_game_joints']}
    need(len(set(pointers.values())) == len(pointers), 'Actual native node ownership is not unique')
    need(cpu.read(O + 0x84) == FP and cpu.read(FP + 4) == O and
         cpu.read(O + 0x74) == pointers[0], 'Actual GObj/FTStruct/TopN ownership differs')
    need(set(ALIAS_IDS) <= pointers.keys() if require_aliases else not set(ALIAS_IDS) & pointers.keys(),
         'Actual native constructor alias membership differs from selected masks')
    rows = state['nodes']
    dl_rows = {}
    for game, pointer in pointers.items():
        need(cpu.read(pointer + 4) == O, 'Native node belongs to a foreign GObj')
        if game >= 4:
            pair = cpu.read(pointer + 0x50)
            need(pair == descriptor_pairs[game - 4], 'Native drawing pair differs from actual relocated descriptor')
            dl_rows[game] = dict(actual_node_address=hex(pointer), actual_pair_address=hex(pair),
                parent=rows[game]['parent'], flags=rows[game]['flags'],
                native_transform_mode=rows[game]['native_transform_mode'],
                XObjs=rows[game]['XObjs'])
    # Walk actual child/next links, not descriptor-depth or fabricated addresses.
    order = draw_order(state)
    if require_aliases:
        for game in ALIAS_IDS:
            pointer = pointers[game]
            row = rows[game]
            need(row['parent'] == ALIAS_PARENT[game] and row['next'] is None,
                 'Actual four-alias chain differs from emitted descriptor topology')
            need(row['native_transform_mode'] == 0 and row['XObjs'][0]['state'] == 0,
                 'Alias incorrectly received a native animation lock')
            need(cpu.read(pointer + 0x6C) == 0 and cpu.read(pointer + 0x70) == 0 and
                 cpu.read(pointer + 0x74) == 0xFF7FFFFF and
                 cpu.read(cpu.read(pointer + 0x84) + 0xE, 1) == 0,
                 'Actual constructor/transition created an alias animation program or AObj')
    return dict(actual_present_game_joints=sorted(pointers), actual_TopN_draw_order=order,
        actual_body_descriptors_present=[g - 4 for g in sorted(pointers) if g >= 4],
        withheld_original_helpers_absent=[g for g in (9, 31) if g not in pointers],
        body_and_alias_DL_rows=dl_rows, actual_original_root_parent=rows[4]['parent'],
        all_node_and_parent_addresses_read_from_real_constructor=True,
        native_display_executed=False, static32_fixture_used=False)
