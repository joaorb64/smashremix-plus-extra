#!/usr/bin/env python3
"""Generates extra_imports/APL.asm: the in-game decoder for aplib_codec.py files.

Run:  python3 scripts/gen_apl_asm.py     (do not edit APL.asm by hand)

Entered from the LZ4.asm hook (hook frame already allocated: ra/a0/a1 saved,
t0 = header buffer, t1 = first header word). Like the LZ4 path it reads the whole
file to the end of the destination and decodes forwards in place, only temporaries,
no stack beyond the hook frame.

Registers:  t0 input   t2 output   t3 output end   t4 bit queue   t9 0x00800000
            t1 last match offset   t5 "follows literal" (3 or 2)
            t6 bit   v0 gamma / length   a1 copy source   t7 a0 a3 temps
Bit queue: left aligned bits followed by a 1 sentinel. 0x80000000 = empty.
"""
import os

L = []
_n = [0]
BACK = [False]


def e(s=""):
    L.append(s)


def ins(s):
    L.append("    " + s)


def lab(name):
    L.append("    %s:" % name)


def uniq(p):
    _n[0] += 1
    return "_%s%d" % (p, _n[0])


def rd(reg):
    """reg = next stream byte (backward: the one below the read pointer)"""
    if BACK[0]:
        ins("lbu     %s, -1(t0)" % reg)
        ins("addiu   t0, t0, -1")
    else:
        ins("lbu     %s, 0(t0)" % reg)
        ins("addiu   t0, t0, 1")


def put(reg):
    """write reg to the output (backward: below the write pointer)"""
    if BACK[0]:
        ins("addiu   t2, t2, -1")
        ins("sb      %s, 0(t2)" % reg)
    else:
        ins("sb      %s, 0(t2)" % reg)
        ins("addiu   t2, t2, 1")


def getbit(dst="t6"):
    """dst = next bit (inline)."""
    ok = uniq("gb")
    ins("srl     %s, t4, 31" % dst)
    ins("sll     t4, t4, 1")
    ins("bnez    t4, %s" % ok)
    ins("nop")
    rd("t4")
    ins("sll     t4, t4, 24")
    ins("or      t4, t4, t9")
    ins("srl     %s, t4, 31" % dst)
    ins("sll     t4, t4, 1")
    lab(ok)


def gamma():
    """v0 = gamma2 value"""
    loop = uniq("g")
    ins("addiu   v0, r0, 1")
    lab(loop)
    getbit()
    ins("sll     v0, v0, 1")
    ins("addu    v0, v0, t6")
    getbit()
    ins("bnez    t6, %s" % loop)
    ins("nop")


def routine(back):
    BACK[0] = back
    P = "b" if back else "f"
    L_ = lambda n: "_%s%s" % (P, n)
    lab("start_back_" if back else "start_")
    if not back:
        ins("lw      t3, 0x0004(t0)                      // decompressed size")
        ins("lw      t4, 0x0008(t0)                      // total length of the stored file")
        ins("lw      t6, 0x000C(t0)                      // offset of the stream")
        ins("lw      a0, 0x0040(sp)                      // rom address")
        ins("lw      t2, 0x003C(sp)                      // output")
        ins("addu    t3, t2, t3                          // output end")
        ins("sw      t3, 0x0034(sp)")
        ins("addiu   t5, t3, 0x0007")
        ins("addiu   t7, r0, -0x0008")
        ins("and     t5, t5, t7                          // output end rounded up to 8")
        ins("subu    t5, t5, t4                          // the file goes to the end of the output")
        ins("addu    t6, t5, t6")
        ins("sw      t6, 0x0030(sp)                      // stream start")
        ins("or      a1, t5, r0")
        ins("or      a2, t4, r0")
        ins("jal     0x80002CA0                          // syDmaReadRom")
        ins("nop")
        ins("lw      t0, 0x0030(sp)")
        ins("lw      t2, 0x003C(sp)")
        ins("lw      t3, 0x0034(sp)")
    else:
        # backward: only the stream (file offset 16 on) is read, to the START of the output
        ins("lw      t3, 0x0004(t0)                      // decompressed size")
        ins("lw      t4, 0x0008(t0)                      // total length of the stored file")
        ins("lw      t6, 0x000C(t0)                      // stream length")
        ins("lw      a0, 0x0040(sp)                      // rom address")
        ins("lw      t2, 0x003C(sp)                      // output start")
        ins("addu    t3, t2, t3                          // output end")
        ins("sw      t3, 0x0034(sp)")
        ins("addu    t6, t2, t6")
        ins("sw      t6, 0x0030(sp)                      // stream end (read pointer start)")
        ins("addiu   a0, a0, 16")
        ins("or      a1, t2, r0")
        ins("addiu   a2, t4, -16")
        ins("jal     0x80002CA0                          // syDmaReadRom")
        ins("nop")
        ins("lw      t0, 0x0030(sp)")
        ins("lw      t3, 0x003C(sp)                      // t3 = lower limit of the output")
        ins("lw      t2, 0x0034(sp)                      // t2 = output end, written downwards")
    ins("lui     t4, 0x8000                          // empty bit queue")
    ins("lui     t9, 0x0080                          // sentinel for a freshly loaded byte")
    rd("t7")
    put("t7")                                          # first byte is a literal
    ins("addiu   t5, r0, 3")
    ins("or      t1, r0, r0")
    e("")
    lab(L_("top"))
    if back:
        ins("sltu    t7, t3, t2")
    else:
        ins("sltu    t7, t2, t3")
    ins("beqz    t7, %s                         // output full" % L_("finish"))
    ins("nop")
    getbit()
    ins("bnez    t6, %s" % L_("not_literal"))
    ins("nop")
    rd("t7")
    put("t7")
    ins("b       %s" % L_("top"))
    ins("addiu   t5, r0, 3")
    e("")
    lab(L_("not_literal"))
    getbit()
    ins("bnez    t6, %s" % L_("b11"))
    ins("nop")
    gamma()
    ins("subu    v0, v0, t5")
    ins("bltz    v0, %s" % L_("rep"))
    ins("nop")
    rd("t7")
    ins("sll     t1, v0, 8")
    ins("or      t1, t1, t7                          // offset")
    gamma()
    ins("sltiu   t7, t1, 1280")
    ins("beqz    t7, %s" % L_("ge1280"))
    ins("nop")
    ins("sltiu   t7, t1, 128")
    ins("bnez    t7, %s" % L_("plus2"))
    ins("nop")
    ins("b       %s                               // 128..1279: length as is" % L_("copy"))
    ins("nop")
    lab(L_("ge1280"))
    ins("sltiu   t7, t1, 32000")
    ins("beqz    t7, %s" % L_("plus2"))
    ins("nop")
    ins("b       %s                               // 1280..31999: length + 1" % L_("copy"))
    ins("addiu   v0, v0, 1")
    lab(L_("plus2"))
    ins("b       %s                               // < 128 or >= 32000: length + 2" % L_("copy"))
    ins("addiu   v0, v0, 2")
    e("")
    lab(L_("rep"))
    gamma()
    ins("b       %s" % L_("copy"))
    ins("nop")
    e("")
    lab(L_("b11"))
    getbit()
    ins("bnez    t6, %s" % L_("b111"))
    ins("nop")
    rd("v0")
    ins("beqz    v0, %s                         // end marker" % L_("finish"))
    ins("nop")
    ins("srl     t1, v0, 1")
    ins("andi    v0, v0, 1")
    ins("b       %s" % L_("copy"))
    ins("addiu   v0, v0, 2")
    e("")
    lab(L_("b111"))
    ins("or      a0, r0, r0                          // 111: one byte, 4 bit offset")
    for _ in range(4):
        getbit()
        ins("sll     a0, a0, 1")
        ins("or      a0, a0, t6")
    ins("or      t7, r0, r0")
    ins("beqz    a0, %s" % L_("put1"))
    ins("nop")
    if back:
        ins("addu    a3, t2, a0")
        ins("lbu     t7, -1(a3)")
    else:
        ins("subu    a3, t2, a0")
        ins("lbu     t7, 0(a3)")
    lab(L_("put1"))
    put("t7")
    ins("b       %s" % L_("top"))
    ins("addiu   t5, r0, 3")
    e("")
    lab(L_("copy"))
    ins("addiu   t5, r0, 2")
    if back:
        ins("addu    a1, t2, t1")
        lab(L_("copy_loop"))
        ins("lbu     t7, -1(a1)")
        ins("addiu   a1, a1, -1")
        ins("addiu   t2, t2, -1")
        ins("addiu   v0, v0, -1")
        ins("bnez    v0, %s" % L_("copy_loop"))
        ins("sb      t7, 0(t2)")
    else:
        ins("subu    a1, t2, t1")
        lab(L_("copy_loop"))
        ins("lbu     t7, 0(a1)")
        ins("addiu   a1, a1, 1")
        ins("sb      t7, 0(t2)")
        ins("addiu   v0, v0, -1")
        ins("bnez    v0, %s" % L_("copy_loop"))
        ins("addiu   t2, t2, 1")
    ins("b       %s" % L_("top"))
    ins("nop")
    e("")
    lab(L_("finish"))
    ins("j       LZ4._done")
    ins("nop")
    e("")


def gen():
    e("// APL.asm  -- GENERATED by scripts/gen_apl_asm.py, do not edit by hand.")
    e("// aPLib decoders for files stored by smashremix_extra/injector/aplib_codec.py:")
    e("// start_ = \"apl \" (forward, file at the end of the output), start_back_ = \"aplb\"")
    e("// (backward, stream at the start of the output).")
    e("// Reached from the LZ4.asm hook (t0 = header buffer, t1 = first header word).")
    e("")
    e("scope APL {")
    routine(False)
    routine(True)
    e("}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "..", "extra_imports", "APL.asm")
    with open(out, "w") as f:
        f.write(gen())
    print("wrote", os.path.normpath(out), len(L), "lines")
