"""Read actual constructor graphs against descriptor/native hidden-part policy.

The old setup policy stays unchanged. This successor validates all links rather
than requiring every alias to remain the last sibling after hidden creation.
No native state, descriptor, mask, Main or animation bank is written here.
"""
import struct

from scripts.godzilla.alias_setup import (
    ALIAS_IDS, ALIAS_PARENT, O, FP, need, snapshot, draw_order)

HIDDEN = ((2, 0, 1, 3), (1, 0, 0, 3), (3, 2, 1, 0),
          (31, 4, 1, 0), (9, 7, 1, 0))
STAGES = ('initial_constructor', 'pre_loader', 'post_native_detach_and_locks')
FLAG_CLASSES = (0, 1, 0x10000000, 0x10000001, 0x18000001, 0x40000000,
                0x40000001, 0x40000009, 0x50000000, 0x80000000, 0xA0000000)


def graph_policy(fighter, descriptors):
    """Decode the exact real setup mask, descriptor depths and hidden table."""
    from scripts.godzilla.alias_setup import masks
    need(len(descriptors) == 32 * 44 + 4 and
         struct.unpack_from('>I', descriptors, 32 * 44)[0] == 18,
         'Actual complete32 descriptor/sentinel required for graph policy')
    depths = [struct.unpack_from('>I', descriptors, i * 44)[0] for i in range(32)]
    need(all(0 <= d < 18 for d in depths), 'Unexpected native descriptor depth')
    pointer = fighter.ptr_main(fighter.attr + 0x2D0)
    need(pointer is not None and pointer[0] == 'main', 'Actual internal hidden-part table required')
    hidden = tuple(struct.unpack_from('>4i', fighter.main, pointer[1] + i * 16) for i in range(5))
    need(hidden == HIDDEN, 'Actual five original hidden-part records changed')
    setup = masks(fighter)['setup']
    return dict(descriptor_depths=depths, setup_words=list(setup),
        selected_setup_game_depths=[[i + 4, d] for i, d in enumerate(depths)
            if setup[i // 32] >> (31 - i % 32) & 1],
        actual_hidden_records=[list(r) for r in hidden], hidden_table_Main_offset=pointer[1],
        actual_bounded_motion_flag_classes=list(FLAG_CLASSES),
        native_rule_sources=dict(setup=hex(0x800C8DB4), hidden_create=hex(0x800E69C4),
            retained_TransN_reparent=hex(0x800E6CE0), hidden_eject=hex(0x800E6E00),
            post_loader_TransN_detach=hex(0x800E7808)))


def expected_links(policy, flags, stage):
    """Independent graph-only primary rules; never fill guest nodes or flags.

    All selected classes in this bounded study enter from zero, repeat once,
    then eject to zero. Retained TransN is rewrapped before the loader, and its
    actual post-loader detach makes it the body's next sibling afterward.
    """
    need(stage in STAGES, 'An explicit native constructor/transition stage is required')
    need(flags in policy['actual_bounded_motion_flag_classes'], 'Unknown motion class outside actual11 bank policy')
    need(stage != 'initial_constructor' or flags == 0, 'Initial constructor has no motion flags')
    children, last = {0: []}, {}
    for game, depth in policy['selected_setup_game_depths']:
        parent = 0 if depth == 0 else last.get(depth - 1)
        need(parent in children and game not in children, 'Actual selected setup depth has no native parent')
        children[parent].append(game)
        children[game] = []
        last[depth] = game
    if stage != 'initial_constructor':
        for index, (root, parent, part, kind) in enumerate(policy['actual_hidden_records']):
            if not flags >> (31 - index) & 1:
                continue
            need(parent in children and root not in children, 'Actual hidden-part creation has invalid ownership')
            siblings = children[parent]
            if kind == 0:
                siblings.append(root)
                children[root] = []
            elif kind == 1:
                siblings.insert(0, root)
                children[root] = []
            elif kind == 2:
                need(len(siblings) >= 2, 'Native kind2 requires existing first/second child')
                siblings.insert(1, root)
                children[root] = []
            else:
                need(kind == 3, 'Unknown actual hidden insertion kind')
                children[root] = list(siblings)
                children[parent] = [root]
        if stage == 'post_native_detach_and_locks' and flags & 0x40000000:
            # Exact native fragment: the one body child is promoted and TransN
            # becomes its next sibling. This is not descriptor-depth parenting.
            root, parent, _, kind = policy['actual_hidden_records'][1]
            need(root == 1 and kind == 3 and children[parent] == [root] and
                 len(children[root]) == 1, 'Unsupported actual TransN detach domain')
            children[parent] = [children[root][0], root]
            children[root] = []
    links = {game: dict(parent='GObj-root' if game == 0 else None,
        child=kids[0] if kids else None, next=None, prev=None) for game, kids in children.items()}
    for parent, kids in children.items():
        for i, game in enumerate(kids):
            need(links[game]['parent'] is None, 'Expected native graph has duplicate ancestry')
            links[game].update(parent=parent, prev=kids[i - 1] if i else None,
                next=kids[i + 1] if i + 1 < len(kids) else None)
    need(all(row['parent'] is not None for row in links.values()), 'Expected native graph has an unattached node')
    return links


def validate_graph(state, policy, stage):
    """Validate complete observed membership and reciprocal descriptor policy."""
    order = draw_order(state)
    expected = expected_links(policy, state['motion_flags'], stage)
    actual = {game: {name: row[name] for name in ('parent', 'child', 'next', 'prev')}
              for game, row in state['nodes'].items()}
    need(actual == expected, 'Actual native graph differs from descriptor/hidden/TransN policy: ' +
         str(dict(stage=stage, flags=hex(state['motion_flags']),
             missing=sorted(expected.keys() - actual.keys()), extra=sorted(actual.keys() - expected.keys()),
             changed={game: dict(actual=actual[game], expected=expected[game]) for game in actual.keys() & expected.keys()
                      if actual[game] != expected[game]})))
    return dict(native_stage=stage, motion_flags=state['motion_flags'],
        actual_TopN_draw_order=order, actual_all_links_equal_descriptor_hidden_policy=True)


def display_nodes(cpu, pools, descriptor_pairs, require_aliases, policy, stage):
    """Inspect real pointers plus independent full-graph policy; no display call."""
    state = snapshot(cpu, pools)
    validation = validate_graph(state, policy, stage)
    pointers = {g: cpu.read(FP + 0x8E8 + g * 4) for g in state['present_game_joints']}
    need(len(set(pointers.values())) == len(pointers), 'Actual native node ownership is not unique')
    need(cpu.read(O + 0x84) == FP and cpu.read(FP + 4) == O and
         cpu.read(O + 0x74) == pointers[0], 'Actual GObj/FTStruct/TopN ownership differs')
    need(set(ALIAS_IDS) <= pointers.keys() if require_aliases else not set(ALIAS_IDS) & pointers.keys(),
         'Actual native constructor alias membership differs from selected masks')
    rows, dl_rows = state['nodes'], {}
    for game, pointer in pointers.items():
        need(cpu.read(pointer + 4) == O, 'Native node belongs to a foreign GObj')
        if game >= 4:
            pair = cpu.read(pointer + 0x50)
            need(pair == descriptor_pairs[game - 4], 'Native drawing pair differs from actual relocated descriptor')
            dl_rows[game] = dict(actual_node_address=hex(pointer), actual_pair_address=hex(pair),
                parent=rows[game]['parent'], child=rows[game]['child'], next=rows[game]['next'], prev=rows[game]['prev'],
                flags=rows[game]['flags'], native_transform_mode=rows[game]['native_transform_mode'], XObjs=rows[game]['XObjs'])
    if require_aliases:
        for game in ALIAS_IDS:
            pointer, row = pointers[game], rows[game]
            need(row['parent'] == ALIAS_PARENT[game], 'Actual alias chain ancestry differs from emitted descriptor')
            need(row['native_transform_mode'] == 0 and row['XObjs'][0]['state'] == 0,
                 'Alias incorrectly received a native animation lock')
            need(cpu.read(pointer + 0x6C) == 0 and cpu.read(pointer + 0x70) == 0 and
                 cpu.read(pointer + 0x74) == 0xFF7FFFFF and cpu.read(cpu.read(pointer + 0x84) + 0xE, 1) == 0,
                 'Actual constructor/transition created an alias animation program or AObj')
    return dict(actual_present_game_joints=sorted(pointers),
        actual_TopN_draw_order=validation['actual_TopN_draw_order'], full_graph_validation=validation,
        actual_body_descriptors_present=[g - 4 for g in sorted(pointers) if g >= 4],
        withheld_original_helpers_absent=[g for g in (9, 31) if g not in pointers],
        body_and_alias_DL_rows=dl_rows, actual_original_root_parent=rows[4]['parent'],
        all_node_and_parent_addresses_read_from_real_constructor=True,
        native_display_executed=False, static32_fixture_used=False)
