"""Uninstalled raw-TRS alias refresh on actual allocated native DObj graphs.

No flag, drawing pair, animation program, AObj or native mode is overwritten.
The native EB648 subtree operation performs cache invalidation. The four
aliases remain trueNULL; existing original six locks are never modified.
"""
import re

PAIRS = ((5, 32), (6, 33), (7, 34), (8, 35))
TRS = (0x1C, 0x20, 0x24, 0x30, 0x34, 0x38, 0x40, 0x44, 0x48)
OPTIONAL = {1: 0x40000000, 2: 0x80000000, 3: 0x20000000,
            9: 0x08000000, 31: 0x10000000}


def assembly(full_pairs, expected_attributes, expected_common, expected_descriptor, character='GODZILLA'):
    if not re.fullmatch('[A-Z][A-Z0-9_]*', character):
        raise ValueError('Literal own character symbol required')
    if len(full_pairs) != 32 or any(p & 3 or not 0x80000000 <= p < 0x82000000 for p in
            (*full_pairs, expected_attributes, expected_common, expected_descriptor)):
        raise ValueError('Exact actual relocated own32 model/attribute addresses required')
    L = ['// STUDY: actual setup/loader positives, native execution and source600 draw proof required.',
        'scope GodzillaAliasRefresh {',
        ' constant REFRESH_SUBTREE(0x800EB648)', ' constant NATIVE_DISPLAY(0x800F293C)',
        ' // owned_: a0=DObj,a1=GObj,a2=FP. Read-only; clobbers t0..t5.',
        ' scope owned_: {', '  or v0,r0,r0', '  beqz a0,_end', '  nop',
        '  andi t0,a0,3', '  bnez t0,_end', '  nop',
        '  lui t0,0x8000', '  sltu t1,a0,t0', '  bnez t1,_end', '  nop',
        '  lui t0,0x8200', '  sltu t1,a0,t0', '  beqz t1,_end', '  nop',
        '  lw t0,4(a0)', '  bne t0,a1,_end', '  nop',
        '  lw t0,0x84(a0)', '  beqz t0,_end', '  nop',
        '  andi t1,t0,3', '  bnez t1,_end', '  nop',
        '  lui t1,0x8000', '  sltu t2,t0,t1', '  bnez t2,_end', '  nop',
        '  lui t1,0x8200', '  sltu t2,t0,t1', '  beqz t2,_end', '  nop',
        '  lbu t1,0xD(t0)', '  sltiu t2,t1,37', '  beqz t2,_end', '  nop',
        '  sll t2,t1,2', '  addu t2,t2,a2', '  lw t2,0x8E8(t2)',
        '  bne t2,a0,_end', '  nop', '  lbu t1,0xC(t0)', '  andi t1,t1,0xF',
        '  lli t2,1', '  bne t1,t2,_end', '  nop', '  lli v0,1',
        '  _end:', '  jr ra', '  nop', ' }',
        ' // refresh_: a0=GObj, v0=1 only after complete read-only guard then raw-TRS copy.',
        ' scope refresh_: {', '  addiu sp,sp,-0x80', '  sw ra,0x14(sp)']
    for i in range(8):
        L.append(f'  sw s{i},0x{0x18 + 4 * i:X}(sp)')
    L += ['  or s0,a0,r0', '  beqz s0,_fail', '  nop', '  lw s1,0x84(s0)',
        '  beqz s1,_fail', '  nop', '  lw t0,4(s1)', '  bne t0,s0,_fail', '  nop',
        '  lw t0,8(s1)', f'  lli t1,Character.id.{character}', '  bne t0,t1,_fail', '  nop',
        '  lw t0,0x9C8(s1)', f'  li t1,0x{expected_attributes:X}', '  bne t0,t1,_fail', '  nop',
        '  lw t0,0x2D4(t0)', f'  li t1,0x{expected_common:X}', '  bne t0,t1,_fail', '  nop',
        '  lbu t0,0xE(s1)', '  sltiu t1,t0,1', '  bnez t1,_fail', '  nop',
        '  sltiu t1,t0,3', '  beqz t1,_fail', '  nop', '  addiu t0,t0,-1', '  sll t0,t0,4',
        f'  li t1,0x{expected_common:X}', '  addu t1,t1,t0', '  lw t0,0(t1)',
        f'  li t1,0x{expected_descriptor:X}', '  bne t0,t1,_fail', '  nop',
        '  lw t0,0x978(s1)', '  bnez t0,_fail', '  nop',
        '  // Original modes, animation programs, drawing pairs and flags are read-only.']
    # Every expected present node is real, tagged, uniquely owned and reciprocal.
    for game in range(37):
        L += [f'  lw s3,0x{0x8E8 + 4 * game:X}(s1)']
        if game == 36:
            L += ['  bnez s3,_fail', '  nop']
            continue
        if game in OPTIONAL:
            L += ['  lw t0,0x198(s1)', f'  li t1,0x{OPTIONAL[game]:X}', '  and t0,t0,t1',
                f'  bnez t0,_present_{game}', '  nop', '  bnez s3,_fail', '  nop',
                f'  b _next_{game}', '  nop', f'  _present_{game}:']
        L += ['  or a0,s3,r0', '  or a1,s0,r0', '  jal owned_', '  or a2,s1,r0',
            '  beqz v0,_fail', '  nop', '  lw t0,0x84(s3)', '  lbu t1,0xD(t0)',
            f'  lli t2,{game}', '  bne t1,t2,_fail', '  nop']
        if game >= 4:
            L += ['  lw t0,0x50(s3)', f'  beqz t0,_pair_ok_{game}', '  nop',
                f'  li t1,0x{full_pairs[game - 4]:X}', '  bne t0,t1,_fail', '  nop', f'  _pair_ok_{game}:']
        L += ['  lw s4,0x14(s3)', '  lw s5,8(s3)', '  lw s6,0xC(s3)', '  lw s7,0x10(s3)']
        if game == 0:
            L += ['  lli t0,1', '  bne s4,t0,_fail', '  nop', '  or t0,s5,s6',
                '  bnez t0,_fail', '  nop', '  lw t0,0x74(s0)', '  bne t0,s3,_fail', '  nop']
        else:
            L += ['  or a0,s4,r0', '  or a1,s0,r0', '  jal owned_', '  or a2,s1,r0',
                '  beqz v0,_fail', '  nop', f'  bnez s6,_has_prev_{game}', '  nop',
                '  lw t0,0x10(s4)', '  bne t0,s3,_fail', '  nop', f'  _has_prev_{game}:']
        for name, reg, reciprocal in [('child', 's7', 0x14), ('next', 's5', 0xC), ('prev', 's6', 8)]:
            L += [f'  beqz {reg},_no_{name}_{game}', '  nop', f'  or a0,{reg},r0',
                '  or a1,s0,r0', '  jal owned_', '  or a2,s1,r0', '  beqz v0,_fail', '  nop',
                f'  lw t0,0x{reciprocal:X}({reg})', '  bne t0,s3,_fail', '  nop']
            if name == 'child':
                L += [f'  lw t0,0xC({reg})', '  bnez t0,_fail', '  nop']
            else:
                L += [f'  lw t0,0x14({reg})', '  bne t0,s4,_fail', '  nop']
            L += [f'  _no_{name}_{game}:']
        if game:
            L += ['  or t6,s3,r0', '  lli t7,37', f'  _ancestry_{game}:',
                '  lw t0,0x8E8(s1)', f'  beq t6,t0,_ancestry_ok_{game}', '  nop',
                '  addiu t7,t7,-1', '  beqz t7,_fail', '  nop', '  lw t6,0x14(t6)',
                '  or a0,t6,r0', '  or a1,s0,r0', '  jal owned_', '  or a2,s1,r0',
                '  beqz v0,_fail', '  nop', f'  b _ancestry_{game}', '  nop', f'  _ancestry_ok_{game}:']
        L += [f'  _next_{game}:']
    # The alias chain has one genuine child each; hidden31 may be its root's next sibling.
    for i, (source, alias) in enumerate(PAIRS):
        L += [f'  lw t0,0x{0x8E8 + alias * 4:X}(s1)',
            f'  lw t1,0x{0x8E8 + (4 if i == 0 else alias - 1) * 4:X}(s1)',
            '  lw t2,0x14(t0)', '  bne t2,t1,_fail', '  nop',
            '  lw t2,0x84(t0)', '  lw t3,0(t2)', '  sltiu t4,t3,2', '  beqz t4,_fail', '  nop',
            '  lbu t3,0xE(t2)', '  bnez t3,_fail', '  nop', '  lw t3,0x6C(t0)',
            '  lw t4,0x70(t0)', '  or t3,t3,t4', '  bnez t3,_fail', '  nop',
            '  lw t3,0x74(t0)', '  li t4,0xFF7FFFFF', '  bne t3,t4,_fail', '  nop']
        if i < 3:
            L += [f'  lw t1,0x{0x8E8 + (alias + 1) * 4:X}(s1)',
                '  lw t2,0x10(t0)', '  bne t2,t1,_fail', '  nop']
        else:
            L += ['  lw t2,0x10(t0)', '  bnez t2,_fail', '  nop']
        if i:
            L += ['  lw t2,8(t0)', '  bnez t2,_fail', '  nop']
        # Source chain and alias chain must have the same actual local ancestry.
        L += [f'  lw t0,0x{0x8E8 + source * 4:X}(s1)',
            f'  lw t1,0x{0x8E8 + (4 if i == 0 else source - 1) * 4:X}(s1)',
            '  lw t2,0x14(t0)', '  bne t2,t1,_fail', '  nop']
    L += ['  // First writes: only the four actual alias nine-word local TRS channels.']
    for source, alias in PAIRS:
        L += [f'  lw t0,0x{0x8E8 + source * 4:X}(s1)', f'  lw t1,0x{0x8E8 + alias * 4:X}(s1)']
        for offset in TRS:
            L += [f'  lw t2,0x{offset:X}(t0)', f'  sw t2,0x{offset:X}(t1)']
    L += ['  jal REFRESH_SUBTREE', '  lw a0,0x968(s1)', '  lli v0,1', '  b _end', '  nop',
        '  _fail:', '  or v0,r0,r0', '  _end:']
    for i in range(8):
        L.append(f'  lw s{i},0x{0x18 + 4 * i:X}(sp)')
    L += ['  lw ra,0x14(sp)', '  jr ra', '  addiu sp,sp,0x80', ' }',
        ' scope display_: {', '  addiu sp,sp,-0x28', '  sw ra,0x14(sp)', '  sw a0,0x18(sp)',
        '  jal refresh_', '  nop', '  sw v0,0x1C(sp)', '  jal NATIVE_DISPLAY', '  lw a0,0x18(sp)',
        '  lw v0,0x1C(sp)', '  lw ra,0x14(sp)', '  jr ra', '  addiu sp,sp,0x28', ' }', '}', '']
    return '\n'.join(L).encode('ascii')
