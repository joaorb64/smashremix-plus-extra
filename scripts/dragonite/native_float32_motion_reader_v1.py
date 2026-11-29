"""Raw native32 quarter reader; native16 packed values are never accepted here."""
import math
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.blitz_humanoid.animation import CHANNELS
from scripts.godzilla import motion_samples as Q
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D


class RawFloat32Track:
    def __init__(self,rows,duration):
        self.rows=rows;self.duration=duration;self.loop=True

    def sample(self,tick):
        D.need(type(tick)in(int,float) and math.isfinite(tick) and 0<=tick<=2*self.duration and tick*4==round(tick*4),
            'Raw native32 reader accepts only actual nonnegative quarters within two periods')
        row=self.rows[round(tick*4)]
        return tuple(row.get(JA.NAMES.index(k))for k in CHANNELS)


def decode_clip(binary,duration):
    array,ptrs=FT.pointer_array(binary,0);D.need(len(array)==30 and array[0]==120,'Real30 relocated native32 array required')
    tracks={};period=duration*4
    for slot,start in enumerate(array):
        if start is None:continue
        rows,loop=Q.sample32(binary,ptrs,start,2*period+1,step=.25)
        integer,_=MF.simulate_anim(binary,ptrs,start,2*duration+1)
        D.need(len(rows)==2*period+1 and loop==period and all(rows[i]==rows[period+i]for i in range(period+1)),
            'Both actual native32 scalar periods must be exact')
        D.need(all(rows[4*i]==r for i,r in enumerate(integer)),'Independent existing native32 integer parity failed')
        D.need(all(k in(0,1,2,4,5,6,7,8,9) and math.isfinite(v)for row in rows for k,v in row.items()),
            'Only finite ordinary TRS channels, no translation paths')
        tracks[slot]=RawFloat32Track(rows,duration)
    D.need(0 in tracks,'Real root clock program required')
    return tracks


def decoded_worlds(fit,tracks,tick):
    order=S.traversal(fit);by_joint={joint:slot for slot,joint in enumerate(order)};world=[]
    for row in fit['joints']:
        i,parent=row['index'],row['parent'];values={k:float(np.float32(v))for k,v in row['bind_local_values'].items()}
        slot=by_joint.get(i)
        if slot in tracks:
            for key,raw in zip(CHANNELS,tracks[slot].sample(tick)):
                if raw is not None:values[key]=raw
        local=S.matrix(values);world.append(local if parent is None else world[parent]@local)
    return np.asarray(world)


def assert_player_clocks(cpu,pointers,info,tick,duration):
    expected=float(tick%duration)
    for game in info['actual_parser_order']:
        if game in info['actual_NULL_program_games']:continue
        D.need(cpu.float_at(pointers[game]+0x7C)==expected,
            'Actual scripted DObj clock differs from ordinary SetAnim14 quarter period')
    # GObj frame remains observed data only; do not synthesize it from tick.
