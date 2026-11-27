"""Owned original catch/throw events and separate native callback template."""
from pathlib import Path
from scripts.scorpion.grab_data import GRABS,markers
from scripts.scorpion.source_contract import PACKAGE


def move_data(reports,geometry):
    lines=['// Actual right-hand source catch; original close-range toss timing.','scope ScorpionGrabsData {']
    for slot,row in GRABS.items():
        report=reports[slot]
        if report['loop']or report['duration_ticks']!=row['duration']or report['markers']!=markers(slot):raise ValueError('Saved grab marker/timing differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot=='GRAB':
            box=geometry['physical_bounds']['hand.R']
            if box['engine_joint']!=16 or box['minimum_native_margin']<4 or not box['default_actor_size_baked_into_radius_once']:raise ValueError('Actual right-hand/default-size grab coverage differs')
            x,y,z=map(int,box['center_local_native'])
            lines.extend(('    Moveset.THROW_DATA(abort_descriptor)',f"    Moveset.WAIT({row['on']})",
                f"    Moveset.HITBOX(16,0,0,{x},{y},{z},{box['radius_native']},1,1,0,0,0,0,0,0,100,281,0,1)",f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        elif slot=='GRAB_PULL':lines.append('    Moveset.THROW_DATA(abort_descriptor)')
        else:lines.extend((f"    Moveset.THROW_DATA(throw_{slot[-1].lower()}_descriptor)",f"    Moveset.WAIT({row['release']})",f"    dw 0x5C00000{row['direction']} // native release latch, no actor-facing flag1"))
        lines.append('    Moveset.END()')
    lines.extend(('    abort_descriptor:','    dw -1,0,361,0,0,20,0','    dw -1,0,361,0,0,20,0'))
    for slot in ('THROW_F','THROW_B'):
        r=GRABS[slot];lines.extend((f'    throw_{slot[-1].lower()}_descriptor:',f"    dw 0x34,{r['damage']},{r['angle']},{r['kbg']},0,{r['bkb']},0",'    dw -1,0,361,0,0,20,0 // interrupted release: no damage'))
    lines.append('}');return ('\n'.join(lines)+'\n').encode()


def integration_source(runtime=None):
    # First installation supplies an explicit reviewed draft. Subsequently the
    # matched canonical runtime is authoritative, including on a fresh clone;
    # ignored experiments and another fighter are never routine prerequisites.
    path=Path(runtime)if runtime is not None else PACKAGE/'ScorpionGrabs.asm'
    if not path.is_file():raise FileNotFoundError('Supply the explicit reviewed Scorpion grab runtime for its first complete stage')
    return path.read_text().replace('\r\n','\n').encode()
