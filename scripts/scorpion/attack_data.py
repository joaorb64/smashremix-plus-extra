"""Original Smash punch/kick tuning, using MK4's named basic move direction."""
ATTACKS={
    'JAB_1':dict(duration=20,on=4,off=7,combo=12,limb='hand.L',damage=3,angle=70,bkb=12,kbg=35),
    'JAB_2':dict(duration=26,on=6,off=10,limb='hand.R',damage=5,angle=45,bkb=22,kbg=75),
    'FTILT_HIGH':dict(duration=32,on=10,off=14,limb='foot.R',damage=8,angle=45,bkb=24,kbg=90,height=1.52),
    'FTILT':dict(duration=32,on=10,off=14,limb='foot.R',damage=8,angle=35,bkb=24,kbg=90,height=1.28),
    'FTILT_LOW':dict(duration=32,on=10,off=14,limb='foot.R',damage=8,angle=25,bkb=24,kbg=90,height=1.00),
    'UTILT':dict(duration=32,on=8,off=13,limb='hand.R',damage=10,angle=88,bkb=28,kbg=90),
    'DTILT':dict(duration=34,on=10,off=14,limb='foot.R',damage=7,angle=75,bkb=22,kbg=70),
}


def markers(slot):
    row=ATTACKS[slot];result=dict(HIT_ON=row['on'],HIT_OFF=row['off'])
    if 'combo' in row:result['COMBO_ON']=row['combo']
    return result


def move_data(reports,geometry):
    lines=['// Generated from actual saved A Actions and packed fist/boot vertices.','scope ScorpionAttacksData {']
    for slot,row in ATTACKS.items():
        report=reports[slot]
        if report['loop'] or report['duration_ticks']!=row['duration'] or report['markers']!=markers(slot):raise ValueError('Actual saved attack timing differs: '+slot)
        box=geometry['physical_bounds'][row['limb']];center=[int(v) for v in box['center_local_native']];radius=box['radius_native'];joint=box['engine_joint']
        if box['minimum_native_margin']<4 or not box['default_actor_size_baked_into_radius_once']:raise ValueError('Physical sphere must cover actual limb/default size once')
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot.startswith('JAB_'):lines.append('    dw 0x58000000 // native motion flag1: finite two-punch chain')
        lines.extend((f"    Moveset.WAIT({row['on']})",'    Moveset.SFX(0x002B)',
            f"    Moveset.HITBOX({joint},0,0,{center[0]},{center[1]},{center[2]},{radius},1,1,{row['damage']},0,0,1,{row['bkb']},0,{row['kbg']},{row['angle']},{1 if row['limb'].startswith('foot.') else 0},1)",
            f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        if 'combo' in row:lines.extend((f"    Moveset.WAIT({row['combo']-row['off']})",'    dw 0x58000001 // jab1->jab2 only, after exact saved stance endpoint'))
        lines.append('    Moveset.END()')
    lines.extend(('    inactive:','    Moveset.END_HITBOXES()','    Moveset.END()','}'))
    return ('\n'.join(lines)+'\n').encode()


def integration_source():
    actions={'JAB_1':('Action.Jab1',),'JAB_2':('Action.Jab2',),'FTILT_HIGH':('Action.FTiltHigh','Action.FTiltMidHigh'),
        'FTILT':('Action.FTilt',),'FTILT_LOW':('Action.FTiltMidLow','Action.FTiltLow'),'UTILT':('Action.UTilt',),'DTILT':('Action.DTilt',)}
    lines=['// Original finite punch/kick A group. Common native attack input and kinetics remain.',
        'include "./attacks_data.asm"']
    # Character.edit_action conditionally inspects callback values while
    # assembling. Define this function before invoking that macro; a forward
    # label is insufficient even though ordinary jal/dw relocations permit it.
    lines.extend(('scope ScorpionAttacks {','    scope inactive_main_: {','        lw t0,0x84(a0)','        lw t1,8(t0)',
        '        lli t2,Character.id.SCORPION','        bne t1,t2,_end','        nop','        lw t1,4(t0)','        bne t1,a0,_end','        nop',
        '        lw t1,0x24(t0)','        addiu t1,t1,-0xDC','        sltiu t1,t1,4','        beqz t1,_end','        nop',
        '        j 0x800DEE54','        nop','        _end:','        jr ra','        nop','    }','}'))
    for slot,ids in actions.items():
        for action in ids:lines.append(f'Character.edit_action_parameters(SCORPION,{action},File.SCORPION_ANIM_{slot},ScorpionAttacksData.{slot.lower()},0x1)')
    for table in ('jab_3','rapid_jab'):lines.extend((f'Character.table_patch_start({table},Character.id.SCORPION,4)',f'dw Character.{table}.DISABLED','OS.patch_end()'))
    # Normal input cannot reach the donor third/rapid states. Defensive empty
    # bindings also remove Falcon acting/hit scripts if a stale engine route
    # explicitly enters one; the guarded fallback finishes without an attack.
    for action in range(0xDC,0xE0):
        lines.extend((f'Character.edit_action_parameters(SCORPION,0x{action:X},File.SCORPION_ANIM_JAB_2,ScorpionAttacksData.inactive,0x1)',
            f'Character.edit_action(SCORPION,0x{action:X},0x12,ScorpionAttacks.inactive_main_,0,0x800D8C14,0x800DDF44)'))
    return ('\n'.join(lines)+'\n').encode()
