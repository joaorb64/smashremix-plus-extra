"""Finite original heavy-punch/cleaver normals; no League attack timing claim."""
ATTACKS={
    'JAB_1':dict(duration=24,on=6,off=9,damage=5,angle=65,kbg=45,bkb=25,combo=14,contact='fist_left',sound=0),
    'JAB_2':dict(duration=32,on=10,off=14,damage=9,angle=40,kbg=80,bkb=30,contact='cleaver',sound=5),
    'FTILT_HIGH':dict(duration=34,on=10,off=15,damage=11,angle=50,kbg=90,bkb=30,contact='cleaver',sound=5),
    'FTILT':dict(duration=34,on=10,off=15,damage=11,angle=40,kbg=90,bkb=30,contact='cleaver',sound=5),
    'FTILT_LOW':dict(duration=34,on=10,off=15,damage=11,angle=30,kbg=90,bkb=30,contact='cleaver',sound=5),
    'UTILT':dict(duration=36,on=11,off=17,damage=12,angle=90,kbg=90,bkb=35,contact='cleaver',sound=5),
    'DTILT':dict(duration=32,on=9,off=13,damage=9,angle=75,kbg=75,bkb=25,contact='cleaver',sound=5),
}


def markers(slot):
    row=ATTACKS[slot];result=dict(HIT_ON=row['on'],HIT_OFF=row['off'],END=row['duration'])
    result['FIST_CONTACT'if row['contact']=='fist_left'else'CLEAVER_CONTACT']=row['on']
    if 'combo'in row:result['COMBO_ON']=row['combo']
    return result


def move_data(clips,geometry):
    lines=['// Original finite heavy-punch/cleaver jabs and tilts; physical damage.','scope DrMundoAttacksData {']
    for slot,row in ATTACKS.items():
        clip=clips[slot];r=clip['report'];found=dict(clip['markers'])
        if r['duration_ticks']!=row['duration']or r['source_fps']!=60 or r['loop']:raise ValueError('Owned Mundo attack timing differs: '+slot)
        if any(found.get(name)!=r['source_start']+tick for name,tick in markers(slot).items()):raise ValueError('Owned Mundo attack markers differ: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot.startswith('JAB'):lines.append('    dw 0x58000000 //native motion flag1; third/rapid jab disabled')
        box=geometry[row['contact']];lines.extend((f"    Moveset.WAIT({row['on']})",
            '    Moveset.HITBOX(%d,0,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,%d,2)'%(box['engine_joint'],*box['center'],box['radius'],row['damage'],row['bkb'],row['kbg'],row['angle'],row['sound']),
            f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        if 'combo'in row:lines.extend((f"    Moveset.WAIT({row['combo']-row['off']})",'    dw 0x58000001 //Jab2 enabled only after exact source rest endpoint'))
        lines.append('    Moveset.END()')
    return ('\n'.join((*lines,'}',''))).encode('ascii')


def bindings():
    rows=[('Jab1','JAB_1'),('Jab2','JAB_2'),('FTiltHigh','FTILT_HIGH'),('FTiltMidHigh','FTILT_HIGH'),('FTilt','FTILT'),('FTiltMidLow','FTILT_LOW'),('FTiltLow','FTILT_LOW'),('UTilt','UTILT'),('DTilt','DTILT')]
    lines=['// Generated finite two-jab chain/cleaver tilts; native common callbacks remain.','include "./attacks_data.asm"']
    for action,slot in rows:lines.append(f'Character.edit_action_parameters(DRMUNDO,Action.{action},File.DRMUNDO_ANIM_{slot},DrMundoAttacksData.{slot.lower()},0x1)')
    for table in ('jab_3','rapid_jab'):lines.extend((f'Character.table_patch_start({table},Character.id.DRMUNDO,4)',f'dw Character.{table}.DISABLED','OS.patch_end()'))
    return ('\n'.join(lines)+'\n').encode('ascii')
