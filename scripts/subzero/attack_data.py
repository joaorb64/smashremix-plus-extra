"""Original finite MK4-inspired Smash punches/kicks; physical normals only."""
import hashlib

ATTACKS={
    'JAB_1':dict(duration=22,on=4,off=7,combo=11,damage=3,angle=65,kbg=45,bkb=20,limb='hand.L',sound=0),
    'JAB_2':dict(duration=28,on=7,off=11,damage=5,angle=45,kbg=70,bkb=25,limb='hand.R',sound=0),
    'FTILT_HIGH':dict(duration=34,on=10,off=15,damage=9,angle=55,kbg=85,bkb=30,limb='foot.R',sound=1,height=1.45),
    'FTILT':dict(duration=34,on=10,off=15,damage=9,angle=40,kbg=85,bkb=30,limb='foot.R',sound=1,height=1.10),
    'FTILT_LOW':dict(duration=34,on=10,off=15,damage=9,angle=30,kbg=85,bkb=30,limb='foot.R',sound=1,height=.75),
    'UTILT':dict(duration=36,on=11,off=16,damage=12,angle=90,kbg=90,bkb=35,limb='hand.R',sound=0),
    'DTILT':dict(duration=32,on=9,off=14,damage=8,angle=70,kbg=70,bkb=25,limb='foot.R',sound=1),
}


def artifact_digest(name,data):
    if name.endswith(('.asm','.txt')):data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def markers(slot):
    r=ATTACKS[slot];result=dict(HIT_ON=r['on'],HIT_OFF=r['off'],END=r['duration'])
    result['PUNCH_CONTACT'if r['sound']==0 else'KICK_CONTACT']=r['on']
    if 'combo'in r:result['COMBO_ON']=r['combo']
    return result


def move_data(clips,geometry):
    lines=['// Original finite physical punch/kick normals; no added ice/freeze.','scope SubZeroAttacksData {']
    for slot,r in ATTACKS.items():
        clip=clips[slot];report=clip['report'];found=dict(clip['markers'])
        if report['duration_ticks']!=r['duration']or report['source_fps']!=60 or report['loop']:raise ValueError('Owned SubZero attack timing differs: '+slot)
        if any(found.get(n)!=report['source_start']+t for n,t in markers(slot).items()):raise ValueError('Owned SubZero attack marker differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot.startswith('JAB'):lines.append('    dw 0x58000000 // native motion flag1; finite two-punch chain')
        box=geometry[r['limb']];lines.extend((f"    Moveset.WAIT({r['on']})",
            '    Moveset.HITBOX(%d,0,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,%d,2)'%(box['engine_joint'],*box['center'],box['radius'],r['damage'],r['bkb'],r['kbg'],r['angle'],r['sound']),
            f"    Moveset.WAIT({r['off']-r['on']})",'    Moveset.END_HITBOXES()'))
        if 'combo'in r:lines.extend((f"    Moveset.WAIT({r['combo']-r['off']})",'    dw 0x58000001 // second punch after source rest endpoint'))
        lines.append('    Moveset.END()')
    return ('\n'.join((*lines,'}',''))).encode('ascii')


def bindings():
    rows=[('Jab1','JAB_1'),('Jab2','JAB_2'),('FTiltHigh','FTILT_HIGH'),('FTiltMidHigh','FTILT_HIGH'),('FTilt','FTILT'),('FTiltMidLow','FTILT_LOW'),('FTiltLow','FTILT_LOW'),('UTilt','UTILT'),('DTilt','DTILT')]
    lines=['// Generated original two-punch chain/roundhouse/uppercut/sweep bindings.','include "./attacks_data.asm"']
    for action,slot in rows:lines.append(f'Character.edit_action_parameters(SUBZERO,Action.{action},File.SUBZERO_ANIM_{slot},SubZeroAttacksData.{slot.lower()},0x1)')
    for table in ('jab_3','rapid_jab'):lines.extend((f'Character.table_patch_start({table},Character.id.SUBZERO,4)',f'dw Character.{table}.DISABLED','OS.patch_end()'))
    return ('\n'.join(lines)+'\n').encode('ascii')
