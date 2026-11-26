"""Original close-range catch/toss timing; MK4 manual p15 identity only."""
GRABS={
    'GRAB':dict(duration=24,on=7,off=10),
    'GRAB_PULL':dict(duration=14),
    'THROW_F':dict(duration=36,release=16,damage=8,angle=45,kbg=85,bkb=45,direction=1),
    'THROW_B':dict(duration=40,release=18,damage=9,angle=45,kbg=90,bkb=45,direction=2),
}
FLAGS=0x10000001


def markers(slot):
    row=GRABS[slot];result={'END':row['duration']}
    for field,name in (('on','SEARCH_ON'),('off','SEARCH_OFF'),('release','RELEASE')):
        if field in row:result[name]=row[field]
    if slot=='GRAB_PULL':result['HELD_TERMINAL_POSE']=row['duration']
    return result
