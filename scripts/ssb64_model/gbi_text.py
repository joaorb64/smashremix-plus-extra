"""Display list commands as readable GBI macros (gbi.h names) and back.

A material's n64_state is "command; command; ...", each command a macro such as
gsDPSetRenderMode(...) or gsDPSetCombineLERP(...). Two raw hex words ("w0 w1") are
read too (older .blends; commands with no macro here are written that way).
`command_text(w0, w1)` only writes a macro that reads back as exactly those words.
"""
import re

CC_A = {'COMBINED': 0, 'TEXEL0': 1, 'TEXEL1': 2, 'PRIM': 3, 'SHADE': 4, 'ENV': 5, '1': 6, 'NOISE': 7, '0': 15}
CC_B = {'COMBINED': 0, 'TEXEL0': 1, 'TEXEL1': 2, 'PRIM': 3, 'SHADE': 4, 'ENV': 5, 'CENTER': 6, 'K4': 7, '0': 15}
CC_C = {'COMBINED': 0, 'TEXEL0': 1, 'TEXEL1': 2, 'PRIM': 3, 'SHADE': 4, 'ENV': 5, 'SCALE': 6,
        'COMBINED_ALPHA': 7, 'TEXEL0_ALPHA': 8, 'TEXEL1_ALPHA': 9, 'PRIM_ALPHA': 10, 'SHADE_ALPHA': 11,
        'ENV_ALPHA': 12, 'LOD_FRACTION': 13, 'PRIM_LOD_FRAC': 14, 'K5': 15, '0': 31}
CC_D = {'COMBINED': 0, 'TEXEL0': 1, 'TEXEL1': 2, 'PRIM': 3, 'SHADE': 4, 'ENV': 5, '1': 6, '0': 7}
AC_ABD = {'COMBINED': 0, 'TEXEL0': 1, 'TEXEL1': 2, 'PRIM': 3, 'SHADE': 4, 'ENV': 5, '1': 6, '0': 7}
AC_C = {'LOD_FRACTION': 0, 'TEXEL0': 1, 'TEXEL1': 2, 'PRIM': 3, 'SHADE': 4, 'ENV': 5, 'PRIM_LOD_FRAC': 6, '0': 7}


def encode_cc(c1, a1, c2, a2):
    """Color combiner (two cycles), each (a, b, c, d) = (a - b) * c + d -> (w0, w1)."""
    w0 = (0xFC << 24 | CC_A[c1[0]] << 20 | CC_C[c1[2]] << 15 | AC_ABD[a1[0]] << 12 | AC_C[a1[2]] << 9 |
          CC_A[c2[0]] << 5 | CC_C[c2[2]])
    w1 = (CC_B[c1[1]] << 28 | CC_B[c2[1]] << 24 | AC_ABD[a2[0]] << 21 | AC_C[a2[2]] << 18 | CC_D[c1[3]] << 15 |
          AC_ABD[a1[1]] << 12 | AC_ABD[a1[3]] << 9 | CC_D[c2[3]] << 6 | AC_ABD[a2[1]] << 3 | AC_ABD[a2[3]])
    return w0, w1


# gbi.h spells these out
_LONG = {'PRIM': 'PRIMITIVE', 'ENV': 'ENVIRONMENT', 'PRIM_ALPHA': 'PRIMITIVE_ALPHA', 'ENV_ALPHA': 'ENVIRONMENT_ALPHA'}
_SHORT = {v: k for k, v in _LONG.items()}

GEOMETRY = {'G_ZBUFFER': 0x1, 'G_SHADE': 0x4, 'G_CULL_FRONT': 0x200, 'G_CULL_BACK': 0x400, 'G_FOG': 0x10000,
            'G_LIGHTING': 0x20000, 'G_TEXTURE_GEN': 0x40000, 'G_TEXTURE_GEN_LINEAR': 0x80000,
            'G_SHADING_SMOOTH': 0x200000, 'G_CLIPPING': 0x800000}
RM_FLAGS = {'AA_EN': 0x8, 'Z_CMP': 0x10, 'Z_UPD': 0x20, 'IM_RD': 0x40, 'CLR_ON_CVG': 0x80,
            'CVG_DST_WRAP': 0x100, 'CVG_DST_FULL': 0x200, 'ZMODE_INTER': 0x400, 'ZMODE_XLU': 0x800,
            'CVG_X_ALPHA': 0x1000, 'ALPHA_CVG_SEL': 0x2000, 'FORCE_BL': 0x4000, 'TEX_EDGE': 0x8000}
RM_PAIRS = {'CVG_DST_SAVE': 0x300, 'ZMODE_DEC': 0xC00}                       # both bits of a field
BL_COLOR = ['G_BL_CLR_IN', 'G_BL_CLR_MEM', 'G_BL_CLR_BL', 'G_BL_CLR_FOG']
BL_A = ['G_BL_A_IN', 'G_BL_A_FOG', 'G_BL_A_SHADE', 'G_BL_0']
BL_B = ['G_BL_1MA', 'G_BL_A_MEM', 'G_BL_1', 'G_BL_0']
# one-field othermode macros: w0 -> (macro, {name: value})
OTHER = {
    0xE2001E01: ('gsDPSetAlphaCompare', {'G_AC_NONE': 0, 'G_AC_THRESHOLD': 1, 'G_AC_DITHER': 3}),
    0xE3001201: ('gsDPSetTextureFilter', {'G_TF_POINT': 0, 'G_TF_BILERP': 0x2000, 'G_TF_AVERAGE': 0x3000}),
    0xE3001001: ('gsDPSetTextureLUT', {'G_TT_NONE': 0, 'G_TT_RGBA16': 0x8000, 'G_TT_IA16': 0xC000}),
    0xE3000A01: ('gsDPSetCycleType', {'G_CYC_1CYCLE': 0, 'G_CYC_2CYCLE': 0x100000}),
}
COLOR_CMDS = {0xFB: 'gsDPSetEnvColor', 0xF9: 'gsDPSetBlendColor', 0xF8: 'gsDPSetFogColor'}
L, H = 'G_SETOTHERMODE_L', 'G_SETOTHERMODE_H'


def _flags(value, table):
    names = []
    for name, bits in table:
        if bits and value & bits == bits:
            names.append(name)
            value &= ~bits
    if value:
        names.append(f'0x{value:X}')
    return ' | '.join(names) or '0'


def _macro(w0, w1):
    op = w0 >> 24
    rgba = [(w1 >> s) & 255 for s in (24, 16, 8, 0)]
    if op == 0xFC:
        inv = lambda d: {v: k for k, v in d.items()}  # noqa: E731
        a, b, c, d, aa, ac = (inv(t) for t in (CC_A, CC_B, CC_C, CC_D, AC_ABD, AC_C))
        v = [a.get((w0 >> 20) & 15, '0'), b.get((w1 >> 28) & 15, '0'), c.get((w0 >> 15) & 31, '0'), d[(w1 >> 15) & 7],
             aa[(w0 >> 12) & 7], aa[(w1 >> 12) & 7], ac[(w0 >> 9) & 7], aa[(w1 >> 9) & 7],
             a.get((w0 >> 5) & 15, '0'), b.get((w1 >> 24) & 15, '0'), c.get(w0 & 31, '0'), d[(w1 >> 6) & 7],
             aa[(w1 >> 21) & 7], aa[(w1 >> 3) & 7], ac[(w1 >> 18) & 7], aa[w1 & 7]]
        return 'gsDPSetCombineLERP', [_LONG.get(x, x) for x in v]
    if w0 == 0xE200001C:
        flags = _flags(w1 & 0xFFFF, list(RM_PAIRS.items()) + list(RM_FLAGS.items()))
        blend = []
        for cyc, (p, a, m, b) in enumerate(((30, 26, 22, 18), (28, 24, 20, 16)), 1):
            blend.append(f'GBL_c{cyc}({BL_COLOR[(w1 >> p) & 3]}, {BL_A[(w1 >> a) & 3]}, '
                         f'{BL_COLOR[(w1 >> m) & 3]}, {BL_B[(w1 >> b) & 3]})')
        return 'gsDPSetRenderMode', [flags, ' | '.join(blend)]
    if w0 in OTHER:
        name, values = OTHER[w0]
        for k, v in values.items():
            if v == w1:
                return name, [k]
    if op in (0xE2, 0xE3):
        length = (w0 & 0xFF) + 1
        shift = 32 - ((w0 >> 8) & 0xFF) - length
        return 'gsSPSetOtherMode', [L if op == 0xE2 else H, str(shift), str(length), f'0x{w1:08X}']
    if op == 0xD9:
        clear, names = ~w0 & 0xFFFFFF, list(GEOMETRY.items())
        if not clear:
            return 'gsSPSetGeometryMode', [_flags(w1, names)]
        if not w1:
            return 'gsSPClearGeometryMode', [_flags(clear, names)]
        return 'gsSPGeometryMode', [_flags(clear, names), _flags(w1, names)]
    if op == 0xFA:
        return 'gsDPSetPrimColor', [str((w0 >> 8) & 255), str(w0 & 255)] + [str(x) for x in rgba]
    if op in COLOR_CMDS:
        return COLOR_CMDS[op], [str(x) for x in rgba]
    if op == 0xDB and (w0 >> 16) & 255 == 0x0A:
        return 'gsMoveWd', ['G_MW_LIGHTCOL', f'0x{w0 & 0xFFFF:04X}', f'0x{w1:08X}']
    if op == 0xD7:
        return 'gsSPTexture', [f'0x{w1 >> 16:04X}', f'0x{w1 & 0xFFFF:04X}', str((w0 >> 11) & 7),
                               str((w0 >> 8) & 7), 'G_ON' if (w0 >> 1) & 127 else 'G_OFF']
    if op == 0xE7:
        return 'gsDPPipeSync', []
    return None


def command_text(w0, w1):
    m = _macro(w0, w1)
    if m:
        text = f'{m[0]}({", ".join(m[1])})'
        try:
            if parse_command(text) == (w0, w1):
                return text
        except ValueError:
            pass
    return f'{w0:08X} {w1:08X}'


def _number(x, table=()):
    """'A | B | 0x10' with names from table."""
    table = dict(table)
    v = 0
    for part in x.split('|'):
        part = part.strip()
        v |= table[part] if part in table else int(part, 0)
    return v


def parse_command(text):
    """One macro (or "w0 w1" hex words) -> (w0, w1); ValueError if it can't be read."""
    text = text.strip()
    if '(' not in text:
        words = text.replace(',', ' ').split()
        if len(words) != 2:
            raise ValueError(f'not a display list command: {text!r}')
        return int(words[0], 16), int(words[1], 16)
    m = re.fullmatch(r'(\w+)\s*\((.*)\)', text, re.S)
    if not m:
        raise ValueError(f'not a display list command: {text!r}')
    name, body = m[1], m[2]
    args, depth, cur = [], 0, ''
    for ch in body:
        depth += (ch == '(') - (ch == ')')
        if ch == ',' and not depth:
            args.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        args.append(cur.strip())
    try:
        return _parse(name, args)
    except (KeyError, IndexError, ValueError) as e:
        raise ValueError(f'can\'t read {text!r}: {e}') from None


def _parse(name, a):
    if name == 'gsDPSetCombineLERP':
        v = [_SHORT.get(x, x) for x in a]
        if len(v) != 16:
            raise ValueError('16 inputs expected')
        return encode_cc(v[0:4], v[4:8], v[8:12], v[12:16])
    if name == 'gsDPSetRenderMode':
        w1 = _number(a[0], {**RM_FLAGS, **RM_PAIRS})
        for part in re.finditer(r'GBL_c([12])\(([^)]*)\)', a[1]):
            p, al, mm, b = (x.strip() for x in part[2].split(','))
            shifts = (30, 26, 22, 18) if part[1] == '1' else (28, 24, 20, 16)
            for value, sh in zip((BL_COLOR.index(p), BL_A.index(al), BL_COLOR.index(mm), BL_B.index(b)), shifts):
                w1 |= value << sh
        return 0xE200001C, w1
    for w0, (macro, values) in OTHER.items():
        if name == macro:
            return w0, _number(a[0], values)
    if name == 'gsSPSetOtherMode':
        op = {L: 0xE2, H: 0xE3}[a[0]]
        shift, length = _number(a[1]), _number(a[2])
        return op << 24 | (32 - shift - length) << 8 | (length - 1), _number(a[3])
    if name in ('gsSPSetGeometryMode', 'gsSPClearGeometryMode', 'gsSPGeometryMode'):
        if name == 'gsSPSetGeometryMode':
            clear, set_ = 0, _number(a[0], GEOMETRY)
        elif name == 'gsSPClearGeometryMode':
            clear, set_ = _number(a[0], GEOMETRY), 0
        else:
            clear, set_ = _number(a[0], GEOMETRY), _number(a[1], GEOMETRY)
        return 0xD9000000 | (~clear & 0xFFFFFF), set_
    rgba = lambda v: sum((_number(x) & 255) << s for x, s in zip(v, (24, 16, 8, 0)))  # noqa: E731
    if name == 'gsDPSetPrimColor':
        return 0xFA000000 | _number(a[0]) << 8 | _number(a[1]), rgba(a[2:6])
    for op, macro in COLOR_CMDS.items():
        if name == macro:
            return op << 24, rgba(a[:4])
    if name == 'gsMoveWd' and a[0] == 'G_MW_LIGHTCOL':
        return 0xDB0A0000 | _number(a[1]), _number(a[2])
    if name == 'gsSPTexture':
        on = {'G_ON': 1, 'G_OFF': 0}[a[4]]
        return 0xD7000000 | _number(a[2]) << 11 | _number(a[3]) << 8 | on << 1, _number(a[0]) << 16 | _number(a[1])
    if name == 'gsDPPipeSync':
        return 0xE7000000, 0
    raise ValueError(f'unknown macro {name}')


def to_text(cmds):
    return '; '.join(command_text(a, b) for a, b in cmds)


def from_text(text, strict=False):
    """n64_state -> [(w0, w1)]; strict: a command that can't be read raises ValueError."""
    out = []
    for part in str(text).split(';'):
        if part.strip():
            try:
                out.append(parse_command(part))
            except ValueError:
                if strict:
                    raise
    return out
