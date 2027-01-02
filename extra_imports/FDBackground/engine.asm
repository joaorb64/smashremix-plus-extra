// === AUTO-GENERATED: OVL65 sc1pgameboss wallpaper engine (label-relocated, contiguous) ===
// Internal refs use real labels via lui %hi / op %lo, so this packs tight at OS.align(0x10).

OS.align(0x10)
sc1pgameboss_base:
func_ovl65_801910B0:
    addiu   sp, sp, -0x20
    sw      ra, 0x1c(sp)
    sw      s1, 0x18(sp)
    sw      s0, 0x14(sp)
    li      a0, sSC1PGameBossWallpaperGObj
    jal     0x8000B2B8  // gcResumeGObjProcessAll
    lw      a0, 0x0000(a0)
    lui     s0, 0x8004
    lw      s0, 0x6724(s0)
    addiu   s1, r0, 0x3ff
    beql    s0, r0, _L80191104
    lw      ra, 0x1c(sp)
    lw      t6, 0x0000(s0)
_L801910E4:
    bnel    s1, t6, _L801910F8
    lw      s0, 4(s0)
    jal     0x8000B2B8  // gcResumeGObjProcessAll
    or      a0, s0, r0
    lw      s0, 4(s0)
_L801910F8:
    bnel    s0, r0, _L801910E4
    lw      t6, 0x0000(s0)
    lw      ra, 0x1c(sp)
_L80191104:
    lw      s0, 0x14(sp)
    lw      s1, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x20
sc1PGameBossSetChangeWallpaper:
    li      at, sSC1PGameBossMain
    jr      ra
    sw      r0, 0x0000(at)
sc1PGameBossMakeCamera:
    addiu   sp, sp, -0x58
    lui     v0, 0x8001
    sw      ra, 0x44(sp)
    addiu   v0, v0, 0x7ec0
    addiu   t6, r0, 0x28
    addiu   t8, r0, 0
    addiu   t9, r0, 0x20
    addiu   t7, r0, 1
    addiu   t0, r0, 1
    addiu   t1, r0, 1
    addiu   t2, r0, 1
    sw      s1, 0x40(sp)
    sw      s0, 0x3c(sp)
    sw      t2, 0x30(sp)
    sw      t1, 0x28(sp)
    sw      t0, 0x24(sp)
    sw      t7, 0x20(sp)
    sw      t9, 0x1c(sp)
    sw      t8, 0x18(sp)
    sw      t6, 0x14(sp)
    sw      v0, 0x10(sp)
    sw      v0, 0x4c(sp)
    sw      r0, 0x2c(sp)
    sw      r0, 0x34(sp)
    addiu   a0, r0, 0x3ef
    or      a1, r0, r0
    addiu   a2, r0, 9
    jal     0x8000B93C  // gcMakeCameraGObj
    lui     a3, 0x8000
    lui     s1, 0x8013
    addiu   s1, s1, 0x14b0
    lw      t3, 0x20(s1)
    lw      t4, 0x24(s1)
    lw      t5, 0x28(s1)
    lw      t6, 0x2c(s1)
    mtc1    t3, f4
    mtc1    t4, f6
    mtc1    t5, f8
    mtc1    t6, f10
    cvt.s.w f4, f4
    lw      s0, 0x74(v0)
    addiu   a0, s0, 8
    cvt.s.w f6, f6
    mfc1    a1, f4
    cvt.s.w f8, f8
    mfc1    a2, f6
    cvt.s.w f16, f10
    mfc1    a3, f8
    jal     0x80007080  // syRdpSetViewport
    swc1    f16, 0x10(sp)
    lw      t8, 0x28(s1)
    lw      t9, 0x20(s1)
    lw      t0, 0x2c(s1)
    lw      t1, 0x24(s1)
    subu    t7, t8, t9
    mtc1    t7, f18
    subu    t2, t0, t1
    mtc1    t2, f6
    cvt.s.w f4, f18
    mtc1    r0, f0
    lw      t3, 0x80(s0)
    lui     at, 0x44fa
    mtc1    at, f16
    cvt.s.w f8, f6
    ori     t4, t3, 4
    sw      t4, 0x80(s0)
    swc1    f0, 0x50(s0)
    swc1    f0, 0x4c(s0)
    swc1    f0, 0x48(s0)
    div.s   f10, f4, f8
    swc1    f0, 0x40(s0)
    swc1    f0, 0x3c(s0)
    swc1    f16, 0x44(s0)
    addiu   t2, r0, 1
    addiu   t1, r0, 1
    addiu   t0, r0, 1
    addiu   t7, r0, 2
    addiu   t9, r0, 0x20
    addiu   t8, r0, 0
    addiu   t6, r0, 0x3c
    addiu   a0, r0, 0x3ef
    or      a1, r0, r0
    addiu   a2, r0, 9
    lui     a3, 0x8000
    swc1    f10, 0x24(s0)
    lw      t5, 0x4c(sp)
    sw      r0, 0x34(sp)
    sw      t2, 0x30(sp)
    sw      r0, 0x2c(sp)
    sw      t1, 0x28(sp)
    sw      t0, 0x24(sp)
    sw      t7, 0x20(sp)
    sw      t9, 0x1c(sp)
    sw      t8, 0x18(sp)
    sw      t6, 0x14(sp)
    jal     0x8000B93C  // gcMakeCameraGObj
    sw      t5, 0x10(sp)
    lw      t3, 0x20(s1)
    lw      t4, 0x24(s1)
    lw      t5, 0x28(s1)
    lw      t6, 0x2c(s1)
    mtc1    t3, f18
    mtc1    t4, f6
    mtc1    t5, f4
    mtc1    t6, f8
    cvt.s.w f18, f18
    lw      s0, 0x74(v0)
    addiu   a0, s0, 8
    cvt.s.w f6, f6
    mfc1    a1, f18
    cvt.s.w f4, f4
    mfc1    a2, f6
    cvt.s.w f10, f8
    mfc1    a3, f4
    jal     0x80007080  // syRdpSetViewport
    swc1    f10, 0x10(sp)
    lw      t8, 0x28(s1)
    lw      t9, 0x20(s1)
    lw      t0, 0x2c(s1)
    lw      t1, 0x24(s1)
    subu    t7, t8, t9
    mtc1    t7, f16
    subu    t2, t0, t1
    mtc1    t2, f6
    cvt.s.w f18, f16
    mtc1    r0, f0
    lw      t3, 0x80(s0)
    lui     at, 0x44fa
    mtc1    at, f10
    cvt.s.w f4, f6
    ori     t4, t3, 4
    sw      t4, 0x80(s0)
    swc1    f0, 0x50(s0)
    swc1    f0, 0x4c(s0)
    swc1    f0, 0x48(s0)
    div.s   f8, f18, f4
    swc1    f0, 0x40(s0)
    swc1    f0, 0x3c(s0)
    swc1    f10, 0x44(s0)
    swc1    f8, 0x24(s0)
    lw      ra, 0x44(sp)
    lw      s1, 0x40(sp)
    lw      s0, 0x3c(sp)
    jr      ra
    addiu   sp, sp, 0x58
SC1PGameBossWallpaper0ProcDisplay:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      t6, 0x74(a0)
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 4(v1)
    lw      t7, 0x10(t6)
    lw      t3, 0x84(a0)
    addiu   t8, v0, 8
    lw      a1, 0x84(t7)
    sw      t8, 4(v1)
    lui     t9, 0xe700
    sw      t9, 0x0000(v0)
    sw      r0, 4(v0)
    lw      v0, 4(v1)
    lui     t6, 0x50
    lui     t5, 0xe200
    addiu   t4, v0, 8
    sw      t4, 4(v1)
    ori     t5, t5, 0x1c
    ori     t6, t6, 0x41c8
    sw      t6, 4(v0)
    sw      t5, 0x0000(v0)
    lw      v0, 4(v1)
    addiu   at, r0, -0x100
    andi    t1, t3, 0xff
    addiu   t7, v0, 8
    sw      t7, 4(v1)
    or      t9, t1, at
    lui     t8, 0xfa00
    sw      t8, 0x0000(v0)
    sw      t9, 4(v0)
    lw      v0, 4(v1)
    lui     t5, 0xfb00
    li      t6, dSC1PGameBossCometEnvColorB
    addiu   t4, v0, 8
    sw      t4, 4(v1)
    addu    t6, t6, a1
    sw      t5, 0x0000(v0)
    lbu     t6, 0x0000(t6)
    li      t9, dSC1PGameBossCometEnvColorR
    addu    t9, t9, a1
    andi    t7, t6, 0xff
    sll     t8, t7, 8
    li      t7, dSC1PGameBossCometEnvColorG
    lbu     t4, 0x0000(t9)
    addu    t7, t7, a1
    lbu     t7, 0x0000(t7)
    sll     t5, t4, 0x18
    or      t6, t8, t5
    andi    t9, t7, 0xff
    sll     t4, t9, 0x10
    or      t8, t6, t4
    or      t5, t8, t1
    jal     0x80014768  // gcDrawDObjTreeDLLinksForGObj
    sw      t5, 4(v0)
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 4(v1)
    lui     t9, 0xe200
    lui     t6, 0x50
    addiu   t7, v0, 8
    sw      t7, 4(v1)
    ori     t6, t6, 0x49d8
    ori     t9, t9, 0x1c
    sw      t9, 0x0000(v0)
    sw      t6, 4(v0)
    lw      v0, 4(v1)
    lui     t8, 0xe700
    addiu   t4, v0, 8
    sw      t4, 4(v1)
    sw      r0, 4(v0)
    sw      t8, 0x0000(v0)
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper1ProcDisplay:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      v0, 0x74(a0)
    lui     v1, 0x8004
    lw      a1, 0x84(a0)
    lw      v0, 0x10(v0)
    addiu   v1, v1, 0x65b0
    lui     t8, 0xe700
    beqz    v0, _L801914D4
    lui     t2, 0xe300
    lw      t6, 0x80(v0)
_L801914C4:
    sb      a1, 0x5b(t6)
    lw      v0, 0x10(v0)
    bnel    v0, r0, _L801914C4
    lw      t6, 0x80(v0)
_L801914D4:
    lw      v0, 4(v1)
    ori     t2, t2, 0xa01
    lui     t3, 0x10
    addiu   t7, v0, 8
    sw      t7, 4(v1)
    sw      r0, 4(v0)
    sw      t8, 0x0000(v0)
    lw      v0, 4(v1)
    lui     t5, 0xe200
    lui     t6, 0xc18
    addiu   t9, v0, 8
    sw      t9, 4(v1)
    sw      t3, 4(v0)
    sw      t2, 0x0000(v0)
    lw      v0, 4(v1)
    ori     t6, t6, 0x41c8
    ori     t5, t5, 0x1c
    addiu   t4, v0, 8
    sw      t4, 4(v1)
    sw      t6, 4(v0)
    sw      t5, 0x0000(v0)
    lw      v0, 4(v1)
    andi    t9, a1, 0xff
    lui     t8, 0xfa00
    addiu   t7, v0, 8
    sw      t7, 4(v1)
    sw      t9, 4(v0)
    jal     0x80014768  // gcDrawDObjTreeDLLinksForGObj
    sw      t8, 0x0000(v0)
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 4(v1)
    lui     t3, 0xe300
    ori     t3, t3, 0xa01
    addiu   t2, v0, 8
    sw      t2, 4(v1)
    sw      r0, 4(v0)
    sw      t3, 0x0000(v0)
    lw      v0, 4(v1)
    lui     t5, 0xe200
    lui     t6, 0x50
    addiu   t4, v0, 8
    sw      t4, 4(v1)
    ori     t6, t6, 0x49d8
    ori     t5, t5, 0x1c
    sw      t5, 0x0000(v0)
    sw      t6, 4(v0)
    lw      v0, 4(v1)
    lui     t8, 0xe700
    addiu   t7, v0, 8
    sw      t7, 4(v1)
    sw      r0, 4(v0)
    sw      t8, 0x0000(v0)
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper2ProcDisplay:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      v0, 0x74(a0)
    lw      a1, 0x84(a0)
    lui     t7, 0xe700
    beqz    v0, _L801915F0
    lui     t9, 0xe200
    lw      v1, 0x80(v0)
_L801915D8:
    beql    v1, r0, _L801915E8
    lw      v0, 0x10(v0)
    sb      a1, 0x5b(v1)
    lw      v0, 0x10(v0)
_L801915E8:
    bnel    v0, r0, _L801915D8
    lw      v1, 0x80(v0)
_L801915F0:
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 4(v1)
    lui     t1, 0x50
    ori     t1, t1, 0x41c8
    addiu   t6, v0, 8
    sw      t6, 4(v1)
    sw      r0, 4(v0)
    sw      t7, 0x0000(v0)
    lw      v0, 4(v1)
    ori     t9, t9, 0x1c
    andi    t4, a1, 0xff
    addiu   t8, v0, 8
    sw      t8, 4(v1)
    sw      t1, 4(v0)
    sw      t9, 0x0000(v0)
    lw      v0, 4(v1)
    addiu   at, r0, -0x100
    or      t5, t4, at
    addiu   t2, v0, 8
    sw      t2, 4(v1)
    lui     t3, 0xfa00
    sw      t3, 0x0000(v0)
    jal     0x80014768  // gcDrawDObjTreeDLLinksForGObj
    sw      t5, 4(v0)
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 4(v1)
    lui     t7, 0xe200
    lui     t8, 0x50
    addiu   t6, v0, 8
    sw      t6, 4(v1)
    ori     t8, t8, 0x49d8
    ori     t7, t7, 0x1c
    sw      t7, 0x0000(v0)
    sw      t8, 4(v0)
    lw      v0, 4(v1)
    lui     t1, 0xe700
    addiu   t9, v0, 8
    sw      t9, 4(v1)
    sw      r0, 4(v0)
    sw      t1, 0x0000(v0)
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper3ProcDisplay0:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      v0, 0x74(a0)
    lw      a1, 0x84(a0)
    lui     t7, 0xe700
    beqz    v0, _L801916E0
    lui     t9, 0xe200
    lw      v1, 0x80(v0)
_L801916C8:
    beql    v1, r0, _L801916D8
    lw      v0, 0x10(v0)
    sb      a1, 0x5b(v1)
    lw      v0, 0x10(v0)
_L801916D8:
    bnel    v0, r0, _L801916C8
    lw      v1, 0x80(v0)
_L801916E0:
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 0x0000(v1)
    lui     t1, 0x50
    ori     t1, t1, 0x41c8
    addiu   t6, v0, 8
    sw      t6, 0x0000(v1)
    sw      r0, 4(v0)
    sw      t7, 0x0000(v0)
    lw      v0, 0x0000(v1)
    ori     t9, t9, 0x1c
    andi    t4, a1, 0xff
    addiu   t8, v0, 8
    sw      t8, 0x0000(v1)
    sw      t1, 4(v0)
    sw      t9, 0x0000(v0)
    lw      v0, 0x0000(v1)
    addiu   at, r0, -0x100
    or      t5, t4, at
    addiu   t2, v0, 8
    sw      t2, 0x0000(v1)
    lui     t3, 0xfa00
    sw      t3, 0x0000(v0)
    jal     0x80014038  // gcDrawDObjTreeForGObj
    sw      t5, 4(v0)
    lui     v1, 0x8004
    addiu   v1, v1, 0x65b0
    lw      v0, 0x0000(v1)
    lui     t7, 0xe200
    lui     t8, 0x55
    addiu   t6, v0, 8
    sw      t6, 0x0000(v1)
    ori     t8, t8, 0x2078
    ori     t7, t7, 0x1c
    sw      t7, 0x0000(v0)
    sw      t8, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t1, 0xe700
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    sw      r0, 4(v0)
    sw      t1, 0x0000(v0)
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     
sc1PGameBossProcDisplayFadeAlpha:
    lui     at, 0x437f
    mtc1    at, f2
    li      v0, sSC1PGameBossWallpaperStepRGBA
    lui     at, 0x3f80
    mtc1    at, f6
    lwc1    f4, 0x0000(v0)
    lui     v1, 0x8004
    lui     t6, 0xe300
    add.s   f8, f4, f6
    sw      a0, 0x0000(sp)
    addiu   v1, v1, 0x65b0
    lui     t8, 0xe700
    swc1    f8, 0x0000(v0)
    lwc1    f0, 0x0000(v0)
    ori     t6, t6, 0xa01
    c.lt.s  f2, f0
    nop     
    bc1fl   _L801917F4
    lw      v0, 0x0000(v1)
    swc1    f2, 0x0000(v0)
    lwc1    f0, 0x0000(v0)
    lw      v0, 0x0000(v1)
_L801917F4:
    trunc.w.s f10, f0
    addiu   at, r0, -0x100
    addiu   t7, v0, 8
    sw      t7, 0x0000(v1)
    sw      r0, 4(v0)
    sw      t8, 0x0000(v0)
    lw      v0, 0x0000(v1)
    lui     t8, 0xfcff
    ori     t8, t8, 0xffff
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    sw      r0, 4(v0)
    sw      t6, 0x0000(v0)
    lw      v0, 0x0000(v1)
    lui     t9, 0xfffd
    ori     t9, t9, 0xf6fb
    addiu   t7, v0, 8
    sw      t7, 0x0000(v1)
    sw      t9, 4(v0)
    sw      t8, 0x0000(v0)
    lw      v0, 0x0000(v1)
    lui     t8, 0x50
    lui     t7, 0xe200
    addiu   t6, v0, 8
    sw      t6, 0x0000(v1)
    ori     t7, t7, 0x1c
    ori     t8, t8, 0x41c8
    sw      t8, 4(v0)
    sw      t7, 0x0000(v0)
    lw      v0, 0x0000(v1)
    mfc1    t5, f10
    lui     t6, 0xfa00
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    andi    t7, t5, 0xff
    or      t8, t7, at
    sw      t8, 4(v0)
    sw      t6, 0x0000(v0)
    lw      v0, 0x0000(v1)
    lui     t6, 0xf64d
    lui     t7, 2
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    ori     t7, t7, 0x8028
    ori     t6, t6, 0x8398
    sw      t6, 0x0000(v0)
    sw      t7, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t9, 0xe700
    lui     t7, 0xe200
    addiu   t8, v0, 8
    sw      t8, 0x0000(v1)
    sw      r0, 4(v0)
    sw      t9, 0x0000(v0)
    lw      v0, 0x0000(v1)
    lui     t8, 0x55
    ori     t8, t8, 0x2078
    addiu   t6, v0, 8
    sw      t6, 0x0000(v1)
    ori     t7, t7, 0x1c
    sw      t7, 0x0000(v0)
    sw      t8, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t6, 0xe700
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    sw      r0, 4(v0)
    jr      ra
    sw      t6, 0x0000(v0)
sc1PGameBossProcDisplayFadeColor:
    li      v0, sSC1PGameBossWallpaperStepRGBA
    li      at, RO_80192F70
    lwc1    f6, 0x0000(at)
    lwc1    f4, 0x0000(v0)
    mtc1    r0, f2
    addiu   sp, sp, -0x30
    sub.s   f8, f4, f6
    lui     v1, 0x8004
    sw      a0, 0x30(sp)
    addiu   v1, v1, 0x65b0
    swc1    f8, 0x0000(v0)
    lwc1    f0, 0x0000(v0)
    lui     t8, 0xe700
    lui     t6, 0xe300
    c.lt.s  f0, f2
    nop     
    bc1fl   _L80191960
    lw      v0, 0x0000(v1)
    swc1    f2, 0x0000(v0)
    lwc1    f0, 0x0000(v0)
    lw      v0, 0x0000(v1)
_L80191960:
    ori     t6, t6, 0xa01
    trunc.w.s f10, f0
    addiu   t7, v0, 8
    sw      t7, 0x0000(v1)
    sw      t8, 0x0000(v0)
    sw      r0, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t8, 0xfcff
    ori     t8, t8, 0xffff
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    sw      t6, 0x0000(v0)
    sw      r0, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t9, 0xfffd
    ori     t9, t9, 0xf6fb
    addiu   t7, v0, 8
    sw      t7, 0x0000(v1)
    sw      t8, 0x0000(v0)
    sw      t9, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t8, 0x50
    lui     t7, 0xe200
    addiu   t6, v0, 8
    sw      t6, 0x0000(v1)
    ori     t7, t7, 0x1c
    ori     t8, t8, 0x41c8
    sw      t8, 4(v0)
    sw      t7, 0x0000(v0)
    mfc1    t5, f10
    lw      v0, 0x0000(v1)
    lui     t6, 0xfa00
    andi    a0, t5, 0xff
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    sll     t7, a0, 0x18
    sll     t8, a0, 0x10
    sw      t6, 0x0000(v0)
    sll     t6, a0, 8
    or      t9, t7, t8
    or      t7, t9, t6
    ori     t8, t7, 0xff
    sw      t8, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t7, 2
    lui     t6, 0xf64d
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    ori     t6, t6, 0x8398
    ori     t7, t7, 0x8028
    sw      t7, 4(v0)
    sw      t6, 0x0000(v0)
    lw      v0, 0x0000(v1)
    lui     t9, 0xe700
    lui     t7, 0xe200
    addiu   t8, v0, 8
    sw      t8, 0x0000(v1)
    sw      t9, 0x0000(v0)
    sw      r0, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t8, 0x55
    ori     t8, t8, 0x2078
    addiu   t6, v0, 8
    sw      t6, 0x0000(v1)
    ori     t7, t7, 0x1c
    sw      t7, 0x0000(v0)
    sw      t8, 4(v0)
    lw      v0, 0x0000(v1)
    lui     t6, 0xe700
    addiu   t9, v0, 8
    sw      t9, 0x0000(v1)
    sw      v0, 4(sp)
    sw      t6, 0x0000(v0)
    lw      t8, 4(sp)
    addiu   sp, sp, 0x30
    jr      ra
    sw      r0, 4(t8)
sc1PGameBossUpdateWallpaperColorID:
    lui     v0, 0x8004
    lw      v0, 0x6724(v0)
    li      a1, sSC1PGameBossMain
    beqz    v0, _L80191AE4
    addiu   a2, r0, -1
    addiu   a0, r0, 0x3ff
    lw      t6, 0x0000(v0)
_L80191AB4:
    bnel    a0, t6, _L80191ADC
    lw      v0, 4(v0)
    lw      t7, 0x10(a1)
    lw      t9, 0x74(v0)
    lw      v1, 0x14(t7)
    multu   v1, a2
    mflo    t8
    sw      t8, 0x84(t9)
    nop     
    lw      v0, 4(v0)
_L80191ADC:
    bnel    v0, r0, _L80191AB4
    lw      t6, 0x0000(v0)
_L80191AE4:
    jr      ra
    nop     
SC1PGameBossWallpaper3ProcUpdate0:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      v0, 0x74(a0)
    lw      t6, 0x84(a0)
    lw      t7, 0x84(v0)
    addu    v1, t6, t7
    bgez    v1, _L80191B1C
    sw      v1, 0x84(a0)
    jal     0x80009A84  // gcEjectGObj
    nop     
    b       _L80191B38
    lw      ra, 0x14(sp)
_L80191B1C:
    slti    at, v1, 0x100
    bnez    at, _L80191B2C
    addiu   t9, r0, 0xff
    sw      t9, 0x84(a0)
_L80191B2C:
    jal     0x8000DF34  // gcPlayAnimAll
    nop     
    lw      ra, 0x14(sp)
_L80191B38:
    addiu   sp, sp, 0x18
    jr      ra
    nop     
func_ovl65_80191B44:
    addiu   sp, sp, -0x38
    sw      ra, 0x14(sp)
    lw      a2, 0x74(a0)
    sw      r0, 0x24(sp)
    addiu   a0, r0, 2
    jal     0x80018994  // syUtilsRandIntRange
    sw      a2, 0x34(sp)
    lui     a1, 0x8013
    addiu   a1, a1, 0x1308
    lui     at, 0x44fa
    mtc1    at, f12
    lwc1    f0, 0x2c(a1)
    sll     a0, v0, 4
    subu    a0, a0, v0
    c.lt.s  f0, f12
    sll     a0, a0, 1
    addiu   a0, a0, 0x1e
    lw      v1, 0x24(sp)
    bc1f    _L80191BA0
    lw      a2, 0x34(sp)
    sub.s   f14, f0, f12
    b       _L80191BA4
    neg.s   f14, f14
_L80191BA0:
    sub.s   f14, f0, f12
_L80191BA4:
    lwc1    f4, 0x28(a1)
    mtc1    r0, f18
    lui     v0, 0x8013
    add.s   f0, f4, f12
    c.lt.s  f0, f18
    nop     
    bc1fl   _L80191BD0
    mov.s   f2, f0
    b       _L80191BD0
    neg.s   f2, f0
    mov.s   f2, f0
_L80191BD0:
    lw      v0, 0x1300(v0)
    add.s   f16, f2, f14
    lh      t6, 0x74(v0)
    mtc1    t6, f6
    nop     
    cvt.s.w f0, f6
    c.lt.s  f0, f12
    nop     
    bc1fl   _L80191C08
    sub.s   f14, f0, f12
    sub.s   f14, f0, f12
    b       _L80191C08
    neg.s   f14, f14
    sub.s   f14, f0, f12
_L80191C08:
    lh      t7, 0x76(v0)
    mtc1    t7, f8
    nop     
    cvt.s.w f10, f8
    add.s   f0, f10, f12
    c.lt.s  f0, f18
    nop     
    bc1fl   _L80191C38
    mov.s   f2, f0
    b       _L80191C38
    neg.s   f2, f0
    mov.s   f2, f0
_L80191C38:
    sw      v1, 0x24(sp)
    sw      a0, 0x28(sp)
    sw      a2, 0x34(sp)
    swc1    f2, 0x20(sp)
    swc1    f14, 0x1c(sp)
    jal     0x80018948  // syUtilsRandFloat
    swc1    f16, 0x30(sp)
    lwc1    f16, 0x30(sp)
    lui     a1, 0x8013
    addiu   a1, a1, 0x1308
    lui     at, 0x44fa
    mul.s   f4, f0, f16
    mtc1    at, f12
    lwc1    f6, 0x2c(a1)
    lw      a2, 0x34(sp)
    sub.s   f8, f6, f12
    add.s   f10, f4, f8
    jal     0x80018948  // syUtilsRandFloat
    swc1    f10, 0x1c(a2)
    lui     t8, 0x8013
    lw      t8, 0x1300(t8)
    lwc1    f2, 0x20(sp)
    lwc1    f14, 0x1c(sp)
    lh      t9, 0x76(t8)
    lui     at, 0x44fa
    add.s   f6, f2, f14
    mtc1    t9, f8
    mtc1    at, f12
    lw      a2, 0x34(sp)
    cvt.s.w f10, f8
    mul.s   f4, f0, f6
    mtc1    r0, f16
    lw      v1, 0x24(sp)
    lw      a0, 0x28(sp)
    addiu   at, r0, 1
    add.s   f6, f10, f12
    lwc1    f10, 0x1c(a2)
    c.lt.s  f10, f16
    add.s   f8, f4, f6
    bc1f    _L80191CE0
    swc1    f8, 0x20(a2)
    addiu   v1, r0, 2
_L80191CE0:
    lwc1    f4, 0x20(a2)
    c.lt.s  f4, f16
    nop     
    bc1f    _L80191CF8
    nop     
    addiu   v1, v1, 1
_L80191CF8:
    beql    v1, r0, _L80191D2C
    addiu   a0, a0, 0x10e
    beq     v1, at, _L80191D18
    addiu   at, r0, 3
    beq     v1, at, _L80191D20
    nop     
    b       _L80191D30
    mtc1    a0, f6
_L80191D18:
    b       _L80191D2C
    addiu   a0, a0, 0xb4
_L80191D20:
    b       _L80191D2C
    addiu   a0, a0, 0x5a
    addiu   a0, a0, 0x10e
_L80191D2C:
    mtc1    a0, f6
_L80191D30:
    li      at, RO_80192F74
    lwc1    f10, 0x0000(at)
    cvt.s.w f8, f6
    lui     at, 0x4334
    mtc1    at, f6
    mul.s   f4, f8, f10
    div.s   f8, f4, f6
    swc1    f8, 0x38(a2)
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x38
    jr      ra
    nop     
SC1PGameBossWallpaper0ProcUpdate:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    jal     SC1PGameBossWallpaper3ProcUpdate0
    sw      a0, 0x18(sp)
    lw      a0, 0x18(sp)
    mtc1    r0, f4
    lwc1    f6, 0x78(a0)
    c.le.s  f6, f4
    nop     
    bc1fl   _L80191D98
    lw      ra, 0x14(sp)
    jal     func_ovl65_80191B44
    nop     
    lw      ra, 0x14(sp)
_L80191D98:
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper1ProcUpdate:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      v0, 0x74(a0)
    addiu   at, r0, -1
    lw      t6, 0x84(v0)
    bnel    t6, at, _L80191DF4
    lw      t7, 0x84(a0)
    lwc1    f4, 0x78(v0)
    li      at, RO_80192F78
    ldc1    f8, 0x0000(at)
    cvt.d.s f6, f4
    add.d   f10, f6, f8
    cvt.s.d f16, f10
    swc1    f16, 0x78(v0)
    lw      a1, 0x78(v0)
    jal     0x8000BB4C  // gcSetAllAnimSpeed
    sw      a0, 0x18(sp)
    b       _L80191E10
    lw      a0, 0x18(sp)
    lw      t7, 0x84(a0)
_L80191DF4:
    slti    at, t7, 0xff
    beqz    at, _L80191E10
    li      at, RO_80192F80
    lwc1    f4, 0x0000(at)
    lwc1    f18, 0x20(v0)
    add.s   f6, f18, f4
    swc1    f6, 0x20(v0)
_L80191E10:
    jal     SC1PGameBossWallpaper3ProcUpdate0
    nop     
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper2ProcUpdate0:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      t6, 0x84(a0)
    lw      v0, 0x74(a0)
    bnez    t6, _L80191E58
    nop     
    mtc1    r0, f0
    nop     
    swc1    f0, 0x48(v0)
    swc1    f0, 0x44(v0)
    swc1    f0, 0x40(v0)
_L80191E58:
    jal     update_progress
    nop
    li      t1, FD_progress
    lw      t1, 0x0000(t1)
    nop
    nop
    nop
    nop
    nop
    nop
    slti    at, t1, 0x10f
    bnel    at, r0, _L80191EC0
    lw      t2, 0x84(a0)
    lwc1    f4, 0x78(v0)
    li      at, RO_80192F88
    ldc1    f8, 0x0000(at)
    cvt.d.s f6, f4
    add.d   f10, f6, f8
    cvt.s.d f16, f10
    swc1    f16, 0x78(v0)
    lw      a1, 0x78(v0)
    jal     0x8000BB4C  // gcSetAllAnimSpeed
    sw      a0, 0x18(sp)
    b       _L80191F10
    lw      a0, 0x18(sp)
    lw      t2, 0x84(a0)
_L80191EC0:
    slti    at, t2, 0xff
    beqz    at, _L80191F10
    nop     
    lwc1    f18, 0x40(v0)
    li      at, RO_80192F90
    ldc1    f0, 0x0000(at)
    cvt.d.s f4, f18
    lwc1    f10, 0x44(v0)
    add.d   f6, f4, f0
    cvt.d.s f16, f10
    cvt.s.d f8, f6
    lwc1    f6, 0x48(v0)
    add.d   f18, f16, f0
    swc1    f8, 0x40(v0)
    cvt.d.s f8, f6
    cvt.s.d f4, f18
    add.d   f10, f8, f0
    swc1    f4, 0x44(v0)
    cvt.s.d f16, f10
    swc1    f16, 0x48(v0)
_L80191F10:
    jal     SC1PGameBossWallpaper3ProcUpdate0
    nop     
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper2ProcUpdate1:
    addiu   sp, sp,-0x0018
    sw      ra, 0x0014(sp)
    jal     update_progress
    nop
    li      t0, FD_progress
    lw      t0, 0x0000(t0)
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    addiu   t1, r0, 1
    slti    at, t0, 0x10f
    bnel    at, r0, _L80191F80
    sw      t1, 0x7c(a0)
    jal     SC1PGameBossWallpaper3ProcUpdate0
    sw      r0, 0x7c(a0)
    b       _L80191F84
    lw      ra, 0x14(sp)
    sw      t1, 0x7c(a0)
_L80191F80:
    lw      ra, 0x14(sp)
_L80191F84:
    addiu   sp, sp, 0x18
    jr      ra
    nop     
SC1PGameBossWallpaper3ProcUpdate1:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    lw      t6, 0x74(a0)
    li      at, RO_80192F98
    lwc1    f4, 0x0000(at)
    lw      v1, 0x10(t6)
    lwc1    f6, 0x74(v1)
    c.eq.s  f4, f6
    nop     
    bc1f    _L80192060
    nop     
    lw      v0, 0x2c(a0)
    li      a1, sc1PGameBossProcDisplayFadeAlpha
    beq     a1, v0, _L80191FF8
    li      t7, sc1PGameBossProcDisplayFadeColor
    beq     t7, v0, _L80191FF8
    lui     at, 0x4366
    mtc1    at, f8
    addiu   t8, r0, 0x64
    li      at, sSC1PGameBossWallpaperStepRGBA
    swc1    f8, 0x0000(at)
    sw      t8, 0x84(v1)
    b       _L80192068
    sw      a1, 0x2c(a0)
_L80191FF8:
    lw      t9, 0x84(v1)
    addiu   t0, t9, -1
    bnez    t0, _L80192068
    sw      t0, 0x84(v1)
    lw      v0, 0x2c(a0)
    li      a2, sc1PGameBossProcDisplayFadeColor
    bne     a1, v0, _L80192038
    lui     at, 0x437f
    mtc1    at, f10
    addiu   t2, r0, 0x64
    li      at, sSC1PGameBossWallpaperStepRGBA
    swc1    f10, 0x0000(at)
    sw      t2, 0x84(v1)
    b       _L80192068
    sw      a2, 0x2c(a0)
_L80192038:
    bnel    a2, v0, _L8019206C
    lw      ra, 0x14(sp)
    jal     0x80113854  // ifCommonBattleEndSetBossDefeat
    nop     
    lui     a0, 0x8011
    addiu   a0, a0, 0x3638
    jal     0x8000AF58  // gcFuncGObjAll
    or      a1, r0, r0
    b       _L8019206C
    lw      ra, 0x14(sp)
_L80192060:
    jal     SC1PGameBossWallpaper3ProcUpdate0
    nop     
_L80192068:
    lw      ra, 0x14(sp)
_L8019206C:
    addiu   sp, sp, 0x18
    jr      ra
    nop     
sc1PGameBossSetupBackgroundDObjs:
    addiu   sp, sp, -0xa8
    sw      s8, 0x38(sp)
    sw      s7, 0x34(sp)
    sw      s4, 0x28(sp)
    sw      s3, 0x24(sp)
    or      s3, a1, r0
    or      s4, a2, r0
    or      s7, a0, r0
    andi    s8, a3, 0xff
    sw      ra, 0x3c(sp)
    sw      s6, 0x30(sp)
    sw      s5, 0x2c(sp)
    sw      s2, 0x20(sp)
    sw      s1, 0x1c(sp)
    sw      s0, 0x18(sp)
    sw      a3, 0xb4(sp)
    sw      r0, 0x50(sp)
    sw      r0, 0x54(sp)
    addiu   v0, sp, 0x58
    addiu   v1, sp, 0x98
_L801920C8:
    addiu   v0, v0, 0x10
    sw      r0, -0xc(v0)
    sw      r0, -8(v0)
    sw      r0, -4(v0)
    bne     v0, v1, _L801920C8
    sw      r0, -0x10(v0)
    lw      v0, 0x0000(s3)
    addiu   s6, r0, 0x12
    addiu   s5, sp, 0x50
    andi    v0, v0, 0xfff
    beql    s6, v0, _L80192210
    lw      ra, 0x3c(sp)
_L801920F8:
    beqz    v0, _L8019211C
    sll     t6, v0, 2
    addu    s0, s5, t6
    lw      a0, -4(s0)
    jal     0x800093F4  // gcAddChildForDObj
    lw      a1, 4(s3)
    sw      v0, 0x0000(s0)
    b       _L80192130
    or      s2, v0, r0
_L8019211C:
    or      a0, s7, r0
    jal     0x800092D0  // gcAddDObjForGObj
    lw      a1, 4(s3)
    sw      v0, 0x50(sp)
    or      s2, v0, r0
_L80192130:
    lw      v0, 0x0000(s3)
    or      a2, r0, r0
    or      a0, s2, r0
    andi    v0, v0, 0xf000
    beqz    v0, _L8019216C
    andi    a1, s8, 0xff
    or      a0, s2, r0
    jal     0x80008CC0  // gcAddXObjForDObjFixed
    addiu   a1, r0, 0x1b
    or      a0, s2, r0
    addiu   a1, r0, 0x2e
    jal     0x80008CC0  // gcAddXObjForDObjFixed
    or      a2, r0, r0
    b       _L80192178
    lw      t8, 8(s3)
_L8019216C:
    jal     0x80008CC0  // gcAddXObjForDObjFixed
    or      a2, r0, r0
    lw      t8, 8(s3)
_L80192178:
    sw      t8, 0x1c(s2)
    lw      t7, 0xc(s3)
    sw      t7, 0x20(s2)
    lw      t8, 0x10(s3)
    sw      t8, 0x24(s2)
    lw      t0, 0x14(s3)
    sw      t0, 0x30(s2)
    lw      t9, 0x18(s3)
    sw      t9, 0x34(s2)
    lw      t0, 0x1c(s3)
    sw      t0, 0x38(s2)
    lw      t2, 0x20(s3)
    sw      t2, 0x40(s2)
    lw      t1, 0x24(s3)
    sw      t1, 0x44(s2)
    lw      t2, 0x28(s3)
    beqz    s4, _L801921F8
    sw      t2, 0x48(s2)
    lw      v0, 0x0000(s4)
    beql    v0, r0, _L801921F8
    addiu   s4, s4, 4
    lw      s1, 0x0000(v0)
    or      s0, v0, r0
    beqz    s1, _L801921F4
    or      a0, s2, r0
_L801921DC:
    jal     0x800090DC  // gcAddMObjForDObj
    or      a1, s1, r0
    lw      s1, 4(s0)
    addiu   s0, s0, 4
    bnel    s1, r0, _L801921DC
    or      a0, s2, r0
_L801921F4:
    addiu   s4, s4, 4
_L801921F8:
    lw      v0, 0x2c(s3)
    addiu   s3, s3, 0x2c
    andi    v0, v0, 0xfff
    bne     s6, v0, _L801920F8
    nop     
    lw      ra, 0x3c(sp)
_L80192210:
    lw      s0, 0x18(sp)
    lw      s1, 0x1c(sp)
    lw      s2, 0x20(sp)
    lw      s3, 0x24(sp)
    lw      s4, 0x28(sp)
    lw      s5, 0x2c(sp)
    lw      s6, 0x30(sp)
    lw      s7, 0x34(sp)
    lw      s8, 0x38(sp)
    jr      ra
    addiu   sp, sp, 0xa8
sc1PGameBossSetWallpaperTranslate:
    li      v1, sSC1PGameBossMain + 0x10
    lw      v1, 0x0000(v1)
    addiu   sp, sp, -0x20
    sw      ra, 0x14(sp)
    lw      t6, 0x20(v1)
    addiu   at, r0, 1
    lw      v0, 0x74(a0)
    bne     t6, at, _L8019229C
    sll     t2, a1, 2
    sw      v0, 0x1c(sp)
    jal     func_ovl65_80191B44
    sw      a1, 0x24(sp)
    lw      a1, 0x24(sp)
    li      t7, sSC1PGameBossMain + 0x10
    lw      t7, 0x0000(t7)
    lw      v0, 0x1c(sp)
    sll     t9, a1, 2
    lw      t8, 0x2c(t7)
    subu    t9, t9, a1
    sll     t9, t9, 3
    addu    t0, t8, t9
    lwc1    f4, 0x14(t0)
    b       _L801922C4
    swc1    f4, 0x24(v0)
_L8019229C:
    lw      t1, 0x2c(v1)
    subu    t2, t2, a1
    sll     t2, t2, 3
    addu    t3, t1, t2
    lw      t5, 0xc(t3)
    sw      t5, 0x1c(v0)
    lw      t4, 0x10(t3)
    sw      t4, 0x20(v0)
    lw      t5, 0x14(t3)
    sw      t5, 0x24(v0)
_L801922C4:
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x20
    jr      ra
    nop     
sc1PGameBossMakeWallpaperEffect:
    addiu   sp, sp, -0x58
    li      t6, sSC1PGameBossMain + 0x10
    lw      t6, 0x0000(t6)
    sw      ra, 0x24(sp)
    sw      s0, 0x20(sp)
    sw      a0, 0x58(sp)
    sw      a1, 0x5c(sp)
    sw      a2, 0x60(sp)
    lw      t7, 0x10(t6)
    sw      r0, 0x40(sp)
    addiu   a2, r0, 0xd
    or      a1, r0, r0
    addiu   a0, r0, 0x3ff
    lui     a3, 0x8000
    jal     0x80009968  // gcMakeGObjSPAfter
    sw      t7, 0x3c(sp)
    bnez    v0, _L80192324
    or      s0, v0, r0
    b       _L801924CC
    or      v0, r0, r0
_L80192324:
    li      t2, sSC1PGameBossMain
    lw      t8, 0xc(t2)
    lw      v0, 0x10(t2)
    lw      t1, 0x58(sp)
    sw      t8, 0x4c(sp)
    lw      t9, 0x24(v0)
    sll     t1, t1, 4
    lw      t5, 0x60(sp)
    addu    v1, t9, t1
    lw      t3, 0xc(v1)
    sll     t6, t5, 2
    subu    t6, t6, t5
    sw      t3, 0x48(sp)
    lw      t4, 0x2c(v0)
    sll     t6, t6, 3
    lw      a1, 4(v1)
    addu    t0, t4, t6
    lw      t7, 8(t0)
    lbu     a2, 4(t0)
    sw      t1, 0x30(sp)
    or      a0, s0, r0
    lui     a3, 0x8000
    jal     0x80009DF4  // gcAddGObjDisplay
    sw      t7, 0x10(sp)
    lw      v0, 0x48(sp)
    or      a2, r0, r0
    beqz    v0, _L801923A4
    lw      t8, 0x4c(sp)
    b       _L801923A4
    addu    a2, t8, v0
_L801923A4:
    li      t9, sSC1PGameBossMain + 0x10
    lw      t9, 0x0000(t9)
    lw      t5, 0x30(sp)
    lw      t7, 0x4c(sp)
    lw      t3, 0x24(t9)
    or      a0, s0, r0
    addiu   a3, r0, 0x1c
    addu    t4, t3, t5
    lw      t6, 8(t4)
    jal     sc1PGameBossSetupBackgroundDObjs
    addu    a1, t6, t7
    lw      v0, 0x5c(sp)
    li      t8, sSC1PGameBossMain + 0x10
    lw      t8, 0x0000(t8)
    addu    at, v0, r0
    sll     v0, v0, 2
    lw      t9, 0x28(t8)
    subu    v0, v0, at
    sll     v0, v0, 2
    addu    t3, t9, v0
    lw      a1, 8(t3)
    sw      v0, 0x2c(sp)
    jal     0x8000BB4C  // gcSetAllAnimSpeed
    or      a0, s0, r0
    li      t5, sSC1PGameBossMain + 0x10
    lw      t5, 0x0000(t5)
    lw      t6, 0x30(sp)
    or      a0, s0, r0
    lw      t4, 0x24(t5)
    addiu   a2, r0, 1
    addiu   a3, r0, 1
    addu    t7, t4, t6
    jal     0x80008188  // gcAddGObjProcess
    lw      a1, 0x0000(t7)
    lw      t8, 0x74(s0)
    li      t9, sSC1PGameBossMain + 0x10
    lw      t9, 0x0000(t9)
    sw      t8, 0x50(sp)
    lw      t5, 0x2c(sp)
    lw      t3, 0x28(t9)
    lw      t4, 0x48(sp)
    addiu   a3, r0, 0
    addu    v1, t3, t5
    beqz    t4, _L8019245C
    lw      a0, 0x0000(v1)
    lw      v0, 4(v1)
    sw      v0, 0x40(sp)
_L8019245C:
    bnez    a0, _L8019246C
    lw      v0, 0x40(sp)
    beqz    v0, _L801924A4
    nop     
_L8019246C:
    beqz    a0, _L80192480
    or      a1, r0, r0
    lw      t6, 0x4c(sp)
    b       _L80192480
    addu    a1, t6, a0
_L80192480:
    beqz    v0, _L80192494
    or      a2, r0, r0
    lw      t7, 0x4c(sp)
    b       _L80192494
    addu    a2, t7, v0
_L80192494:
    jal     0x800C88AC  // lbCommonAddTreeDObjsAnimAll
    lw      a0, 0x50(sp)
    jal     0x8000DF34  // gcPlayAnimAll
    or      a0, s0, r0
_L801924A4:
    jal     0x80018994  // syUtilsRandIntRange
    addiu   a0, r0, 7
    lw      t8, 0x74(s0)
    lw      t9, 0x10(t8)
    sw      v0, 0x84(t9)
    lw      t5, 0x74(s0)
    lw      t3, 0x3c(sp)
    or      v0, s0, r0
    sw      t3, 0x84(t5)
    sw      r0, 0x84(s0)
_L801924CC:
    lw      ra, 0x24(sp)
    lw      s0, 0x20(sp)
    addiu   sp, sp, 0x58
    jr      ra
    nop     
sc1PGameBossAdvanceWallpaper:
    addiu   sp, sp, -0x38
    sw      s5, 0x2c(sp)
    li      s5, sSC1PGameBossMain
    lw      v0, 0x10(s5)
    sw      ra, 0x34(sp)
    sw      s6, 0x30(sp)
    sw      s4, 0x28(sp)
    sw      s3, 0x24(sp)
    sw      s2, 0x20(sp)
    sw      s1, 0x1c(sp)
    sw      s0, 0x18(sp)
    lw      t6, 0x0000(v0)
    or      s0, r0, r0
    or      s1, r0, r0
    blez    t6, _L801925DC
    or      s3, r0, r0
    or      s2, r0, r0
    addiu   s6, r0, 1
    lw      t7, 0x20(v0)
_L80192530:
    bnel    s6, t7, _L80192580
    lw      t3, 0x2c(v0)
    jal     0x80018994  // syUtilsRandIntRange
    lw      a0, 4(v0)
    lw      t8, 0x10(s5)
    or      s4, v0, r0
    jal     0x80018994  // syUtilsRandIntRange
    lw      a0, 8(t8)
    lw      t9, 0x10(s5)
    or      a1, v0, r0
    lw      t0, 0x2c(t9)
    addu    t1, t0, s2
    lw      t2, 0x0000(t1)
    bnel    s1, t2, _L801925A8
    or      a0, s4, r0
    addiu   s0, s0, 1
    addiu   s2, s2, 0x18
    b       _L801925A4
    or      s1, r0, r0
    lw      t3, 0x2c(v0)
_L80192580:
    or      a1, s3, r0
    or      s4, s3, r0
    addu    t4, t3, s2
    lw      t5, 0x0000(t4)
    bnel    s1, t5, _L801925A8
    or      a0, s4, r0
    addiu   s0, s0, 1
    addiu   s2, s2, 0x18
    or      s1, r0, r0
_L801925A4:
    or      a0, s4, r0
_L801925A8:
    jal     sc1PGameBossMakeWallpaperEffect
    or      a2, s0, r0
    beqz    v0, _L801925C0
    or      a0, v0, r0
    jal     sc1PGameBossSetWallpaperTranslate
    or      a1, s0, r0
_L801925C0:
    lw      v0, 0x10(s5)
    addiu   s3, s3, 1
    addiu   s1, s1, 1
    lw      t6, 0x0000(v0)
    slt     at, s3, t6
    bnel    at, r0, _L80192530
    lw      t7, 0x20(v0)
_L801925DC:
    lw      t7, 4(s5)
    addiu   s6, r0, 1
    sw      s6, 0x0000(s5)
    addiu   t8, t7, 1
    sw      t8, 4(s5)
    lw      t9, 0x18(v0)
    lw      ra, 0x34(sp)
    lw      s6, 0x30(sp)
    sw      t9, 8(s5)
    lw      s5, 0x2c(sp)
    lw      s0, 0x18(sp)
    lw      s1, 0x1c(sp)
    lw      s2, 0x20(sp)
    lw      s3, 0x24(sp)
    lw      s4, 0x28(sp)
    jr      ra
    addiu   sp, sp, 0x38
sc1PGameBossWallpaperProcUpdate:
    li      v0, sSC1PGameBossMain
    lw      t6, 0x0000(v0)
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    bnez    t6, _L80192678
    sw      a0, 0x18(sp)
    jal     sc1PGameBossUpdateWallpaperColorID
    nop     
    li      v0, sSC1PGameBossMain
    lw      t7, 4(v0)
    li      t9, dSC1PGameBossWallpapers
    sll     t8, t7, 2
    subu    t8, t8, t7
    sll     t8, t8, 4
    addu    t0, t8, t9
    jal     sc1PGameBossAdvanceWallpaper
    sw      t0, 0x10(v0)
    li      v0, sSC1PGameBossMain
_L80192678:
    lw      v1, 8(v0)
    addiu   a0, r0, -1
    beq     a0, v1, _L8019268C
    addiu   t1, v1, -1
    sw      t1, 8(v0)
_L8019268C:
    lw      t2, 0x10(v0)
    lw      v1, 0x1c(t2)
    beql    a0, v1, _L801926DC
    lw      t8, 8(v0)
    lw      t4, 0x14(v0)
    jal     update_progress  // recompute FD_progress (was players[boss].stock_damage_all)
    nop
    li      t7, FD_progress
    lw      t7, 0x0000(t7)
    nop
    nop
    nop
    nop
    nop
    slt     at, v1, t7
    beql    at, r0, _L801926EC
    lw      ra, 0x14(sp)
    b       _L801926E8
    sw      r0, 0x0000(v0)
    lw      t8, 8(v0)
_L801926DC:
    bnel    t8, r0, _L801926EC
    lw      ra, 0x14(sp)
    sw      r0, 0x0000(v0)
_L801926E8:
    lw      ra, 0x14(sp)
_L801926EC:
    addiu   sp, sp, 0x18
    jr      ra
    nop     
sc1PGameBossSetBossPlayer:
    lui     v0, 0x800a
    lw      v0, 0x50e8(v0)
    addiu   v1, r0, 0xc
    addiu   t8, r0, 1
    lbu     t6, 0x23(v0)
    addiu   t0, r0, 2
    addiu   t2, r0, 3
    bne     v1, t6, _L80192720
    li      at, sSC1PGameBossMain + 0x14
    sw      r0, 0x0000(at)
_L80192720:
    lbu     t7, 0x97(v0)
    bnel    v1, t7, _L80192738
    lbu     t9, 0x10b(v0)
    li      at, sSC1PGameBossMain + 0x14
    sw      t8, 0x0000(at)
    lbu     t9, 0x10b(v0)
_L80192738:
    bnel    v1, t9, _L8019274C
    lbu     t1, 0x17f(v0)
    li      at, sSC1PGameBossMain + 0x14
    sw      t0, 0x0000(at)
    lbu     t1, 0x17f(v0)
_L8019274C:
    bne     v1, t1, _L8019275C
    nop     
    li      at, sSC1PGameBossMain + 0x14
    sw      t2, 0x0000(at)
_L8019275C:
    jr      ra
    nop     
sc1PGameBossInitWallpaper:
    addiu   sp, sp, -0x18
    sw      ra, 0x14(sp)
    addiu   a0, r0, 0x3f0
    or      a1, r0, r0
    addiu   a2, r0, 0xd
    jal     0x80009968  // gcMakeGObjSPAfter
    lui     a3, 0x8000
    li      at, sSC1PGameBossWallpaperGObj
    sw      v0, 0x0000(at)
    beqz    v0, _L801927F0
    or      a0, v0, r0
    li      a1, sc1PGameBossWallpaperProcUpdate
    addiu   a2, r0, 1
    jal     0x80008188  // gcAddGObjProcess
    addiu   a3, r0, 3
    jal     sc1PGameBossMakeCamera
    nop     
    jal     sc1PGameBossSetBossPlayer
    nop     
    li      v0, sSC1PGameBossMain
    sw      r0, 0x0000(v0)
    sw      r0, 4(v0)
    lui     t6, 0x8013
    lw      t6, 0x1300(t6)
    lui     t8, 0
    mtc1    r0, f4
    lw      t7, 0x10(t6)
    addiu   t8, t8, 0x4d48
    sw      r0, 8(v0)
    subu    t9, t7, t8
    sw      t9, 0xc(v0)
    li      at, sSC1PGameBossWallpaperStepRGBA
    swc1    f4, 0x0000(at)
_L801927F0:
    lw      ra, 0x14(sp)
    addiu   sp, sp, 0x18
    jr      ra
    nop     

// --- data ---
dSC1PGameBossCometEnvColorR:
    dw  0xFF0000FF
    dw  0xFF007800
dSC1PGameBossCometEnvColorG:
    dw  0x00FF00FF
    dw  0x00FF7800
dSC1PGameBossCometEnvColorB:
    dw  0x0000FF00
    dw  0xFFFF7800
dSC1PGameBossEffects0:
    dw  SC1PGameBossWallpaper0ProcUpdate
    dw  SC1PGameBossWallpaper0ProcDisplay
    dw  0x00008960
    dw  0x000086D8
dSC1PGameBossAnims0:
    dw  0x00008A40
    dw  0x00008C50
    dw  0x3F000000
    dw  0x00008A40
    dw  0x00008C50
    dw  0x3F800000
    dw  0x00008A40
    dw  0x00008C50
    dw  0x3F333333
    dw  0x00008A40
    dw  0x00008C50
    dw  0x3E800000
dSC1PGameBossPlans0:
    dw  0x0000000A
    dw  0x05000000
    dw  0x00000001
    dw  0x00000000
    dw  0x00000000
    dw  0xC4FA0000
    dw  0x0000000E
    dw  0x05000000
    dw  0x00000002
    dw  0x00000000
    dw  0x00000000
    dw  0xC53B8000
dSC1PGameBossEffects1:
    dw  SC1PGameBossWallpaper1ProcUpdate
    dw  SC1PGameBossWallpaper1ProcDisplay
    dw  0x0000A188
    dw  0x000097B0
dSC1PGameBossAnims1:
    dw  0x0000A340
    dw  0x0000B1B0
    dw  0x3F000000
dSC1PGameBossPlans1:
    dw  0x00000001
    dw  0x05000000
    dw  0x00000002
    dw  0x00000000
    dw  0x45960000
    dw  0xC61C4000
dSC1PGameBossEffects2:
    dw  SC1PGameBossWallpaper2ProcUpdate0
    dw  SC1PGameBossWallpaper2ProcDisplay
    dw  0x0000DD90
    dw  0x0000D470
    dw  SC1PGameBossWallpaper2ProcUpdate1
    dw  SC1PGameBossWallpaper3ProcDisplay0
    dw  0x00011268
    dw  0x00010788
dSC1PGameBossAnims2:
    dw  0x0000DE70
    dw  0x0000DEC0
    dw  0x3F800000
    dw  0x00000000
    dw  0x00011420
    dw  0x3F800000
dSC1PGameBossPlans2:
    dw  0x00000001
    dw  0x05000000
    dw  0x00000002
    dw  0x00000000
    dw  0x00000000
    dw  0x44FA0000
    dw  0x00000001
    dw  0x05000000
    dw  0x00000002
    dw  0x00000000
    dw  0x00000000
    dw  0x447A0000
dSC1PGameBossEffects3:
    dw  SC1PGameBossWallpaper3ProcUpdate0
    dw  SC1PGameBossWallpaper3ProcDisplay0
    dw  0x00011268
    dw  0x00010788
    dw  SC1PGameBossWallpaper3ProcUpdate1
    dw  SC1PGameBossWallpaper2ProcDisplay
    dw  0x00012858
    dw  0x00000000
dSC1PGameBossAnims3:
    dw  0x00000000
    dw  0x000115C0
    dw  0x3F000000
    dw  0x000128E0
    dw  0x00000000
    dw  0x3F800000
dSC1PGameBossPlans3:
    dw  0x00000001
    dw  0x05000000
    dw  0x00000002
    dw  0x00000000
    dw  0x00000000
    dw  0x447A0000
    dw  0x00000001
    dw  0x05000000
    dw  0x00000001
    dw  0x00000000
    dw  0x00000000
    dw  0xC4FA0000
dSC1PGameBossWallpapers:
    dw  0x00000018
    dw  0x00000001
    dw  0x00000004
    dw  0x00000002
    dw  0x00000001
    dw  0x00000001
    dw  0xFFFFFFFF
    dw  0x0000005A
    dw  0x00000001
    dw  dSC1PGameBossEffects0
    dw  dSC1PGameBossAnims0
    dw  dSC1PGameBossPlans0
    dw  0x00000001
    dw  0x00000001
    dw  0x00000001
    dw  0x00000001
    dw  0x00000001
    dw  0x00000001
    dw  0xFFFFFFFF
    dw  0x000000B4
    dw  0x00000000
    dw  dSC1PGameBossEffects1
    dw  dSC1PGameBossAnims1
    dw  dSC1PGameBossPlans1
    dw  0x00000002
    dw  0x00000002
    dw  0x00000002
    dw  0x00000002
    dw  0x00000001
    dw  0x00000003
    dw  0xFFFFFFFF
    dw  0xFFFFFFFF
    dw  0x00000000
    dw  dSC1PGameBossEffects2
    dw  dSC1PGameBossAnims2
    dw  dSC1PGameBossPlans2
    dw  0x00000002
    dw  0x00000002
    dw  0x00000002
    dw  0x00000002
    dw  0x00000005
    dw  0x00000001
    dw  0xFFFFFFFF
    dw  0xFFFFFFFF
    dw  0x00000000
    dw  dSC1PGameBossEffects3
    dw  dSC1PGameBossAnims3
    dw  dSC1PGameBossPlans3
    dw  0x00000000

OS.align(0x10)
// --- rodata (referenced floats get RO labels) ---
RO_80192F70:
    dw  0x40233333  // f32 2.55
RO_80192F74:
    dw  0x40490FDB  // f32 3.14159
RO_80192F78:
    dw  0xBF53A92A  // f32 -0.8268
    dw  0x30553261  // f32 7.75605e-10
RO_80192F80:
    dw  0xC1966666  // f32 -18.8
    dw  0x00000000  // f32 0
RO_80192F88:
    dw  0x3F947AE1  // f32 1.16
    dw  0x47AE147B  // f32 89129
RO_80192F90:
    dw  0x3F70624D  // f32 0.939
    dw  0xD2F1A9FC  // f32 -5.18969e+11
RO_80192F98:
    dw  0xFF7FFFFF  // f32 -3.40282e+38
    dw  0x00000000  // f32 0

// --- bss (packed; zero-init via boot copy) ---
sSC1PGameBossWallpaperGObj:
    fill 0x4, 0x00
sSC1PGameBossMain:
    fill 0x18, 0x00
sSC1PGameBossWallpaperStepRGBA:
    fill 0x4, 0x00
FD_progress:
    fill 0x4, 0x00   // monotonic match-intensity
