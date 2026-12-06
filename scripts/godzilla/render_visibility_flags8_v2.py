"""Uninstalled flags8-only actual-graph visibility/preload successor.

All tables passed here are immutable own-model data. Saved flags/DLs, selected
electric entries and the attribute override are call-private stack storage.
The old full32 wrapper and its actual BASS failure stay unchanged. Only the
observed empty leaves9/31 may be absent; no helper is invented. Source/model,
programs, locks and the original outer800F293C remain native/unmodified.
This generator does not install a fighter or establish constructor/GPU proof.
"""
import re

ALIASES = {28: 1, 29: 2, 30: 3, 31: 4}
TRS = (0x1C, 0x20, 0x24, 0x30, 0x34, 0x38, 0x40, 0x44, 0x48)
FRAME = 0x780
NODE, DL, FLAGS, HIDDEN = 0x40, 0xC0, 0x140, 0x1C0
ATTR, OUTER, SKELETON = 0x300, 0x650, 0x660
ABSENT = (5, 27)  # body indices; actual games9/31, NOT arbitrary NULL nodes


def topology(parents):
    if len(parents) != 32 or any(p is not None and not 0 <= p < i for i, p in enumerate(parents)):
        raise ValueError('Actual32 parent-first descriptor topology required')
    if any(p in ABSENT for p in parents):
        raise ValueError('Only measured empty leaves may be absent')
    present = {0, *(i+4 for i in range(32) if i not in ABSENT)}
    children = {g: [] for g in present}
    for i, parent in enumerate(parents):
        if i not in ABSENT:
            children[0 if parent is None else parent+4].append(i+4)
    links = {0: dict(parent='GObj-root', child=children[0][0], prev=None, next=None)}
    for game in sorted(present-{0}):
        parent = parents[game-4]
        parent = 0 if parent is None else parent+4
        siblings = children[parent]; at = siblings.index(game)
        links[game] = dict(parent=parent, child=children[game][0] if children[game] else None,
            prev=siblings[at-1] if at else None,
            next=siblings[at+1] if at+1<len(siblings) else None)
    return links


def validate_saved_graph(graph, parents, pair_targets):
    """Exact saved-record controls, separately from runtime native execution."""
    if set(pair_targets) != {9,31} or any(pair_targets[g] != (None,None) for g in pair_targets):
        raise ValueError('Both recorded helper pointers must truly be NULL, not internal target0')
    links = topology(parents); nodes = graph['nodes']
    if any(str(int(k)) != k for k in nodes) or graph['motion_flags'] != 8:
        raise ValueError('Only canonical-node measured flags8 records supported')
    if set(map(int,nodes)) != set(links) or graph['present_game_joints'] != sorted(links):
        raise ValueError('Actual flags8 membership/cardinality differs')
    for g, expected in links.items():
        row = nodes[str(g)]
        if any(row[k] != value for k,value in expected.items()):
            raise ValueError('Actual parent/child/next/prev reciprocity differs')
        if g and row['FTParts_flags'] & 15 != 1:
            raise ValueError('Actual paired-DL mode required')
        if g >= 32 and (row['AObjs'] or row['script_cursor'] or row['wait_word'] != 0xFF7FFFFF or row['is_have_anim']):
            raise ValueError('Actual alias trueNULL/no-AObj/inactive contract differs')
    return True


def assembly(parents, full_pairs, preload_pairs, skeleton_hook, *, pair_targets, character='GODZILLA'):
    if not re.fullmatch('[A-Z][A-Z0-9_]*', character):
        raise ValueError('Literal own character symbol required')
    if len(parents) != 32 or len(full_pairs) != 32 or len(preload_pairs) != 32:
        raise ValueError('Actual complete32 own descriptor/pair tables required')
    if any(p is not None and not 0 <= p < i for i, p in enumerate(parents)):
        raise ValueError('Actual parent-first own topology required')
    if [parents[i] for i in range(28, 32)] != [0, 28, 29, 30]:
        raise ValueError('Measured alias subtree changed')
    links = topology(parents)
    if set(pair_targets) != {9,31} or any(pair_targets[g] != (None,None) for g in pair_targets):
        raise ValueError('Actual two NULL/NULL leaf-pair bytes required before assembly')
    if any(p & 3 or not 0x80000000 <= p < 0x82000000 for p in (*full_pairs, *preload_pairs)):
        raise ValueError('Actual relocated immutable own pair addresses required')
    if not 0x80400000 <= skeleton_hook < 0x80800000 or skeleton_hook & 3:
        raise ValueError('Actual compiled Skeleton.asm mode hook required')
    lines = [
        '// STUDY ONLY: native construction/NULL clocks/all forms/GPU still pending.',
        'scope GodzillaVisibility {',
        ' constant NATIVE_DISPLAY(0x800F293C)',
        ' constant INVALIDATE_SUBTREE(0x800EB528)',
        f' constant SKELETON_MODE_HOOK(0x{skeleton_hook:X})',
        ' scope install_display_: {',
        '  or v0,r0,r0', '  beqz a0,_end', '  nop',
        '  lw t0,0x84(a0)', '  beqz t0,_end', '  nop',
        '  lw t1,4(t0)', '  bne t1,a0,_end', '  nop',
        '  lw t1,8(t0)', f'  lli t2,Character.id.{character}',
        '  bne t1,t2,_end', '  nop', '  lw t1,0x2C(a0)',
        '  li t2,display_', '  beq t1,t2,_ours', '  nop',
        '  li t2,NATIVE_DISPLAY', '  bne t1,t2,_end', '  nop',
        '  li t1,display_', '  sw t1,0x2C(a0)',
        '  _ours:', '  lli v0,1', '  _end:', '  jr ra', '  nop', ' }',
        ' scope display_: {', f'  addiu sp,sp,-0x{FRAME:X}',
        '  sw ra,0x14(sp)', '  sw a0,0x18(sp)', '  sw r0,0x30(sp)',
        '  lw t0,0x84(a0)', '  beqz t0,_native', '  nop',
        '  lw t1,4(t0)', '  bne t1,a0,_native', '  nop',
        '  lw t1,8(t0)', f'  lli t2,Character.id.{character}',
        '  bne t1,t2,_native', '  nop', '  sw t0,0x1C(sp)',
        '  lw t1,0x74(a0)', '  beqz t1,_native', '  nop',
        '  sw t1,0x24(sp)', '  lw t2,4(t1)', '  bne t2,a0,_native', '  nop',
        '  lw t1,0x9C8(t0)', '  beqz t1,_native', '  nop', '  sw t1,0x20(sp)',
        '  // Only measured flags8 topology; all absent pointers must really be NULL.',
        '  lw t1,0x198(t0)', '  lli t2,8', '  bne t1,t2,_native', '  nop'
    ]
    for game in (1,2,3,9,31,36):
        lines += [f'  lw t1,0x{0x8E8+game*4:X}(t0)', '  bnez t1,_native', '  nop']
    # TopN is a genuine constructor node, not a synthetic body-table slot.
    lines += ['  lw t1,0x24(sp)', '  lw t2,0x8E8(t0)', '  bne t1,t2,_native', '  nop',
        '  lw t2,0x14(t1)', '  lli t3,1', '  bne t2,t3,_native', '  nop',
        '  lw t2,8(t1)', '  lw t3,0xC(t1)', '  or t2,t2,t3', '  bnez t2,_native', '  nop',
        '  lw t2,0x10(t1)', '  lw t3,0x8F8(t0)', '  bne t2,t3,_native', '  nop']
    for i, parent in enumerate(parents):
        if i in ABSENT:
            # Nonempty helper pairs are never exempted, including target0
            # after relocation: both actual pointer words must equal zero.
            lines += [f'  li t1,0x{full_pairs[i]:X}', '  lw t2,0(t1)', '  lw t3,4(t1)',
                '  or t2,t2,t3', '  bnez t2,_native', '  nop',
                f'  li t1,0x{preload_pairs[i]:X}', '  lw t2,0(t1)', '  lw t3,4(t1)',
                '  or t2,t2,t3', '  bnez t2,_native', '  nop']
            lines += [f'  sw r0,0x{slot+i*4:X}(sp)' for slot in (NODE,DL,FLAGS,HIDDEN)]
            continue
        lines += [f'  lw t1,0x{0x8E8 + (i + 4) * 4:X}(t0)',
                  '  beqz t1,_native', '  nop', '  andi t2,t1,3', '  bnez t2,_native', '  nop',
                  '  lw t2,4(t1)', '  bne t2,a0,_native', '  nop',
                  f'  sw t1,0x{NODE + i * 4:X}(sp)',
                  f'  lw t2,0x{0x24 if parent is None else NODE + parent * 4:X}(sp)',
                  '  lw t3,0x14(t1)', '  bne t3,t2,_native', '  nop',
                  '  lw t2,0x84(t1)', '  beqz t2,_native', '  nop',
                  '  lbu t3,0xD(t2)', f'  lli t4,{i + 4}', '  bne t3,t4,_native', '  nop',
                  '  lbu t3,0xC(t2)', '  andi t3,t3,0xF', '  lli t4,1',
                  '  bne t3,t4,_native', '  nop',
                  '  lw t2,0x50(t1)', f'  sw t2,0x{DL + i * 4:X}(sp)',
                  f'  beqz t2,_null_{i}', '  nop', f'  li t3,0x{full_pairs[i]:X}',
                  '  bne t2,t3,_native', '  nop', f'  _null_{i}:',
                  '  lbu t2,0x54(t1)', f'  sw t2,0x{FLAGS + i * 4:X}(sp)',
                  '  andi t3,t2,2']
        if parent is not None:
            lines += [f'  lw t4,0x{HIDDEN + parent * 4:X}(sp)', '  or t3,t3,t4']
        lines += [f'  sw t3,0x{HIDDEN + i * 4:X}(sp)']
        for field, offset in (('child',0x10),('next',8),('prev',0xC)):
            target = links[i+4][field]
            lines += [f'  lw t2,0x{offset:X}(t1)']
            lines += ['  or t3,r0,r0'] if target is None else [f'  lw t3,0x{0x8E8+target*4:X}(t0)']
            lines += ['  bne t2,t3,_native', '  nop']
        if i >= 28:
            lines += ['  lw t2,0x6C(t1)', '  lw t3,0x70(t1)', '  or t2,t2,t3',
                '  bnez t2,_native', '  nop', '  lw t2,0x74(t1)', '  li t3,0xFF7FFFFF',
                '  bne t2,t3,_native', '  nop', '  lw t2,0x84(t1)',
                '  lbu t2,0xE(t2)', '  bnez t2,_native', '  nop']
    lines += [
        '  // Obtain actual Remix skeleton-mode bits, including its per-port toggle.',
        '  jal SKELETON_MODE_HOOK', '  lw a1,0x1C(sp)',
        '  sll t0,v1,3', '  srl t0,t0,30', '  sw t0,0x28(sp)',
        '  sw r0,0x2C(sp)', '  beqz t0,_default_selected', '  nop',
        '  lw t1,0x20(sp)', '  lw t2,0x344(t1)', '  beqz t2,_default_selected', '  nop',
        '  sll t3,t0,2', '  addu t3,t2,t3', '  lw t4,0(t3)',
        '  beqz t4,_default_selected', '  nop',
        '  lw t3,0(t2)', '  sltiu t5,t3,36', '  beqz t5,_native', '  nop',
        '  lw t5,0x1C(sp)', '  sll t3,t3,2', '  addu t3,t3,t5',
        '  lw t3,0x8E8(t3)', '  beqz t3,_default_selected', '  nop',
        '  lw t3,0x50(t3)', '  beqz t3,_default_selected', '  nop',
        '  sw t4,0x2C(sp)',
        '  // Active electric form must contain only the actual own32 pair schema.'
    ]
    for i in range(32):
        lines += [f'  lw t1,0x{i * 8:X}(t4)', f'  beqz t1,_electric_null_{i}', '  nop',
                  f'  li t2,0x{full_pairs[i]:X}', '  bne t1,t2,_native', '  nop',
                  f'  _electric_null_{i}:', f'  lbu t1,0x{i * 8 + 4:X}(t4)', '  andi t1,t1,0xF',
                  '  lli t2,1', '  bne t1,t2,_native', '  nop']
    lines += ['  _default_selected:', '  guards_complete_:',
        '  // Copy attributes into this invocation, never a shared model/FTSkeleton table.',
        '  lw t0,0x20(sp)', f'  addiu t1,sp,0x{ATTR:X}', '  lli t2,0x348',
        '  _copy_attr:', '  lw t3,0(t0)', '  sw t3,0(t1)', '  addiu t0,t0,4',
        '  addiu t1,t1,4', '  addiu t2,t2,-4', '  bnez t2,_copy_attr', '  nop',
        f'  sw r0,0x{ATTR + 0x344:X}(sp)',
        '  lw t0,0x2C(sp)', '  beqz t0,_select_nodes', '  nop',
        f'  addiu t1,sp,0x{OUTER:X}',
        '  sw r0,0(t1)', '  sw r0,4(t1)', '  sw r0,8(t1)', '  sw r0,12(t1)',
        '  lw t2,0x28(sp)', '  sll t2,t2,2', '  addu t2,t1,t2',
        f'  addiu t3,sp,0x{SKELETON:X}', '  sw t3,0(t2)',
        '  // Own descriptor0 is native gamejoint4; its selected pair is non-NULL.',
        '  lli t2,4', '  sw t2,0(t1)', f'  sw t1,0x{ATTR + 0x344:X}(sp)',
        '  _select_nodes:',
        '  // All failure branches precede this first mutation.', '  lli t0,1', '  sw t0,0x30(sp)']
    for i in range(32):
        if i in ABSENT:
            # Keep the private electric table complete; no absent node stores.
            lines += [f'  sw r0,0x{SKELETON+i*8:X}(sp)',
                f'  sw r0,0x{SKELETON+i*8+4:X}(sp)', '  lli t4,1',
                f'  sb t4,0x{SKELETON+i*8+4:X}(sp)']
            continue
        source = ALIASES.get(i, i)
        lines += [f'  lw t1,0x{NODE + i * 4:X}(sp)',
                  f'  lw t2,0x{FLAGS + i * 4:X}(sp)', '  andi t2,t2,0xFC', '  sb t2,0x54(t1)',
                  f'  li t2,0x{preload_pairs[i]:X}',
                  f'  lw t3,0x{HIDDEN + source * 4:X}(sp)', f'  bnez t3,_selected_{i}', '  nop',
                  f'  lw t3,0x{FLAGS + source * 4:X}(sp)', '  andi t3,t3,1',
                  f'  bnez t3,_selected_{i}', '  nop',
                  '  lw t3,0x2C(sp)', f'  bnez t3,_electric_visible_{i}', '  nop',
                  f'  lw t3,0x{DL + source * 4:X}(sp)', f'  beqz t3,_selected_{i}', '  nop',
                  f'  b _full_{i}', '  nop', f'  _electric_visible_{i}:',
                  f'  lw t3,0x{source * 8:X}(t3)', f'  beqz t3,_selected_{i}', '  nop',
                  f'  _full_{i}:', f'  li t2,0x{full_pairs[i]:X}', f'  _selected_{i}:',
                  '  sw t2,0x50(t1)', f'  sw t2,0x{SKELETON + i * 8:X}(sp)',
                  '  lw t3,0x2C(sp)', '  lli t4,1', f'  beqz t3,_electric_flag_{i}', '  nop',
                  f'  lbu t4,0x{i * 8 + 4:X}(t3)', f'  _electric_flag_{i}:',
                  f'  sw r0,0x{SKELETON + i * 8 + 4:X}(sp)',
                  f'  sb t4,0x{SKELETON + i * 8 + 4:X}(sp)']
        if i in ALIASES:
            # Aliases also retain direct flags, while following their semantic
            # original owner. Insert these guards before either full selection.
            marker = lines.index(f'  _full_{i}:')
            guards = [f'  lw t3,0x{HIDDEN + i * 4:X}(sp)', f'  bnez t3,_selected_{i}', '  nop',
                      f'  lw t3,0x{FLAGS + i * 4:X}(sp)', '  andi t3,t3,1',
                      f'  bnez t3,_selected_{i}', '  nop',
                      '  lw t3,0x2C(sp)', f'  bnez t3,_own_electric_{i}', '  nop',
                      f'  lw t3,0x{DL + i * 4:X}(sp)', f'  beqz t3,_selected_{i}', '  nop',
                      f'  b _own_visible_{i}', '  nop', f'  _own_electric_{i}:',
                      f'  lw t3,0x{i * 8:X}(t3)', f'  beqz t3,_selected_{i}', '  nop',
                      f'  _own_visible_{i}:']
            # Both paths branch to _full_i, so guards must follow that label.
            lines[marker + 1:marker + 1] = guards
    for alias, source in ALIASES.items():
        lines += [f'  lw t1,0x{NODE + source * 4:X}(sp)', f'  lw t2,0x{NODE + alias * 4:X}(sp)']
        for off in TRS:
            lines += [f'  lw t3,0x{off:X}(t1)', f'  sw t3,0x{off:X}(t2)']
    lines += [
        '  lw t0,0x1C(sp)', f'  addiu t1,sp,0x{ATTR:X}', '  sw t1,0x9C8(t0)',
        '  jal INVALIDATE_SUBTREE', f'  lw a0,0x{NODE + 28 * 4:X}(sp)',
        '  _native:', '  lw a0,0x18(sp)', '  jal NATIVE_DISPLAY', '  nop',
        '  lw t0,0x30(sp)', '  beqz t0,_end', '  nop',
        '  lw t0,0x1C(sp)', '  lw t1,0x20(sp)', '  sw t1,0x9C8(t0)']
    for i in range(32):
        if i in ABSENT:
            continue
        lines += [f'  lw t1,0x{NODE + i * 4:X}(sp)', f'  lw t2,0x{DL + i * 4:X}(sp)',
                  '  sw t2,0x50(t1)', f'  lw t2,0x{FLAGS + i * 4:X}(sp)', '  sb t2,0x54(t1)']
    lines += ['  _end:', '  lw ra,0x14(sp)', '  jr ra', f'  addiu sp,sp,0x{FRAME:X}', ' }', '}', '']
    return '\n'.join(lines).encode('ascii')
