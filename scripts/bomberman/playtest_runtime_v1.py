"""Reproducible package-only response to December 9 gameplay feedback."""
import math, random, struct

def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Runtime anchor differs: '+old[:70])
    return text.replace(old,new,1)

def runtime(text):
    text=text.replace('\r\n','\n')
    callbacks='dw main_, map_, 0, 0, 0, 0, 0, 0'
    if text.count(callbacks)!=2:raise ValueError('Both factory and flight callback arrays required')
    text=text.replace(callbacks,'dw main_, map_, explode_, explode_, 0, 0, 0, 0')
    text=once(text,'sw r0, 0x354(t0) // creator FT identity stamp; compare only, never deref',
        'sw r0, 0x354(t0) // creator FT identity stamp; compare only, never deref\n        sw r0, 0x358(t0) // impact mode is armed only by Neutral B')
    start=text.index('    scope spawn_:');end=text.index('    // Native Item scheduler',start)
    body=text[start:end]
    body=once(body,'        _end:\n        lw v0, 0x1C(sp)',
        '        _end:\n        jal fuse_visual_\n        lw a0, 0x1C(sp)\n        lw v0, 0x1C(sp)')
    text=text[:start]+body+text[end:]
    start=text.index('    scope main_:');end=text.index('    scope begin_air_:',start)
    body=text[start:end]
    body=once(body,'        lw t1, 0x2C0(t0)\n        blez t1, _explode',
        '        jal fuse_visual_\n        nop\n        lw t1, 0x2C0(t0)\n        blez t1, _explode')
    body=once(body,'        jal 0x80172558\n        lui a2, 0x4210 // terminal36',
        '''        lui a2, 0x4210 // native total-speed cap36 for timed/drop bombs
        lw t1, 0x358(t0)
        beqz t1, _gravity
        nop
        lui a2, 0x4260 // cap56 preserves the deliberate Neutral B lob
        _gravity:
        jal 0x80172558
        nop''')
    text=text[:start]+body+text[end:]
    start=text.index('    scope map_:');end=text.index('    // Fuse detonates',start)
    body=text[start:end]
    body=once(body,'        lhu t1, 0x8E(t0)\n        andi t1, t1, 0x0800',
        '''        lw t2, 0x358(t0)
        beqz t2, _timed_map
        lhu t1, 0x8E(t0)
        andi t1, t1, 0x0C21
        beqz t1, _end
        nop
        jal explode_
        nop
        b _end
        nop
        _timed_map:
        andi t1, t1, 0x0800''')
    text=text[:start]+body+text[end:]
    start=text.index('    scope explode_:');end=text.index('    // Per-object DL',start)
    body=text[start:end]
    body=once(body,'        lli t1, 1\n        sw t1, 0x350(t0)',
        '''        lw t2, 0x74(a0)
        lui t3, 0x3FA0 // 1.25x round blast, independently of fuse pulsing
        sw t3, 0x40(t2)
        sw t3, 0x44(t2)
        sw t3, 0x48(t2)
        sw r0, 0x38(t2)
        lli t1, 1
        sw t1, 0x350(t0)''')
    body=once(body,'lui t1, 0x435C // radius220','li t1, 0x43898000 // radius275, matching the 1.25x visible fireball')
    text=text[:start]+body+text[end:]
    # A more vertical throw traverses a clear arc and detonates at first impact.
    text=once(text,'lui t1, 0x422C //43 horizontal','lui t1, 0x41D0 //26 horizontal: deliberate lob')
    text=once(text,'lui t1, 0x41C0 //24 vertical','lui t1, 0x4230 //44 vertical: visible rising arc')
    text=once(text,'        sw v0, 0x4C(sp)\n        _end:',
        '''        sw v0, 0x4C(sp)
        beqz v0, _end
        nop
        bnez s1, _end // Down B remains timed and kickable
        nop
        jal arm_impact_
        or a0, v0, r0
        _end:''')
    at=text.index('    // a0 fighter GObj, a1 mode0throw')
    table=', '.join(f'0x{struct.unpack(">I",struct.pack(">f",1.60+.15*math.sin(2*math.pi*i/16)))[0]:08X}'for i in range(16))
    helpers='''    // Instance-local transforms only; no File/DL mutation or new effect GObj.
    fuse_scales:; dw TABLE
    scope fuse_visual_: {
        OS.save_registers()
        jal eligible_
        nop
        beqz v0, _return
        nop
        lw t1, 0x350(t0)
        bnez t1, _return
        nop
        lw t2, 0x74(a0)
        beqz t2, _return
        nop
        lw t1, 0x2C0(t0)
        slti t3, t1, 60
        beqz t3, _index
        or t4, t1, r0
        sll t4, t4, 1
        _index:
        andi t4, t4, 15
        sll t4, t4, 2
        li t3, fuse_scales
        addu t3, t3, t4
        lw t3, 0(t3)
        sw t3, 0x40(t2)
        sw t3, 0x44(t2)
        sw t3, 0x48(t2)
        andi t3, t1, 31
        bnez t3, _return
        nop
        jal 0x800269C0
        lli a0, Bomberman.FGM.FUSE_SIZZLE
        _return:
        OS.restore_registers()
        jr ra
        nop
    }

    scope arm_impact_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _return
        nop
        lli t1, 1
        sw t1, 0x358(t0)
        sw t1, 0x110(t0) // light impact, followed by the existing 12-damage blast
        sw t1, 0x160(t0)
        lui t1, 0x3F80
        sw t1, 0x114(t0)
        sw t1, 0x118(t0)
        sw r0, 0x11C(t0)
        lui t1, 0x4240 // radius48: the enlarged visible bomb body
        sw t1, 0x138(t0)
        lli t1, 45
        sw t1, 0x13C(t0)
        sw r0, 0x140(t0)
        sw r0, 0x144(t0)
        sw r0, 0x148(t0)
        sw r0, 0x14C(t0)
        lli t1, 2
        sb t1, 0x158(t0) // shieldable; no reflector, hop, rehit or setoff
        lli t1, 1
        sb t1, 0x154(t0) // fighters only
        sh r0, 0x156(t0)
        jal 0x8017275C
        lw a0, 0x18(sp)
        _return:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

'''.replace('TABLE',table)
    return text[:at]+helpers+text[at:]

def bomb(raw):
    b=bytearray(raw)
    assert struct.unpack_from('>4h',b,0x40+0x2A)==(60,0,-30,30)
    # Bounds enclose the largest fuse pulse, including the previously buried base.
    struct.pack_into('>4h',b,0x40+0x2A,105,-53,-53,53)
    return bytes(b)

def sizzle():
    from smashremix_extra.audio import vadpcm
    rng=random.Random(0xB04B);n=1792;samples=[];previous=0.
    for i in range(n):
        white=rng.uniform(-1,1);high=white-previous*.85;previous=white
        envelope=math.sin(math.pi*i/(n-1))**.7
        crackle=1. if i%241<8 else .23
        samples.append(int(max(-1,min(1,high))*envelope*crackle*2200))
    return vadpcm.encode(samples,16000)
