"""Actual inherited Run clock/physics/position trace versus uninstalled source feet."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import test_scorpion_special_runtime as special
import test_scorpion_attacks_runtime as attacks
from scripts.scorpion.audit_specials import matrix,worlds,transform
from scripts.blitz_humanoid.animation import decode_tracks
import figatree as FT


class RunRom(special.ScorpionRom):
    @staticmethod
    def offset(address):
        if 0x80018FBC<=address<0x80019070:return address-0x7FFFF400 # actual resident Add/Diff Vec3 helpers
        return special.ScorpionRom.offset(address)


class Case(unittest.TestCase):
    def label(self,name,scope='ScorpionSpecial'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Keep previous diagnosis')
    attacks.CONFIG=SimpleNamespace(capture=args.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(Case);Case.rom=RunRom(args.capture/'ssb64asm_extra.z64');case=Case();O,FP,TOP=special.O,special.FP,special.TOP
    params=case.labels['Character.SCORPION_param_array'];motion=case.rom.word(0x80128DD8+0x10*20)>>22;file_id=case.rom.word(params+motion*12);flags=case.rom.word(params+motion*12+8);resource=case.table[file_id];binary=bytes(resource.extract('data'));array,unused=FT.pointer_array(binary,resource.tbl)
    case.assertEqual((file_id,flags,len(array)),(0x5EE,0,25));proposal=(args.study_dir/'animations/RUN.bin').read_bytes();tracks=decode_tracks(proposal,26);rows=[];summaries=[];diagnostics=[]
    try:
        for facing in (-1,1):
            c=attacks.ScorpionAttackRuntimeTests.fixture(case,0x10,facing=facing);c.rom=case.rom;scale=special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);c.float_at(TOP+0x34,facing*np.pi/2);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c)
            c.run(0x8013EEE8,a0=O);case.assertEqual(changes[-1][1:5],(0x10,0,special.float_word(1.),0));speed=c.float_at(FP+0x60);case.assertEqual(speed,c.float_at(special.ATTR+0x30))
            for index in range(30):c.write(FP+0x8E8+index*4,0)
            c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x74,0xFF7FFFFF);c.write(TOP+0x6C,0);c.float_at(TOP+0x78,1.)
            c.write(FP+0x28,motion);c.write(FP+0x198,flags);c.write(FP+0x14C,0);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.);c.write(FP+0x9E0,0x800D8B94)
            nodes,aobjs,scripts=0x81008000,0x81100000,0x81200000;c.map(aobjs,bytes(25*10*0x24));c.map(scripts,binary);c.map(0x80130100,case.rom.block(0x80130100,0x74))
            for i,offset in enumerate(array):
                node=nodes+i*0x100;first=aobjs+i*10*0x24;c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first);c.write(node+0x70,0 if offset is None else scripts+offset);c.write(node+0x74,0xFF7FFFFF if offset is None else 0xFEFFFFFF);c.float_at(node+0x78,1.)
                joint=case.profile['joints'][i]
                for base,values in ((0x1C,joint['bind_local']['translation']),(0x30,joint['bind_local']['rotation_radians']),(0x40,joint['bind_local']['scale'])):
                    for axis,value in enumerate(values):c.float_at(node+base+axis*4,value)
                for track in range(10):address=first+track*0x24;c.write(address,address+0x24 if track<9 else 0);c.write(address+4,track+1,1)
            c.traps[0x800EB648]=lambda cpu:None # transform-cache rebuild only; all25 native parsers/players execute
            counts=Counter();tail=[];ordinary=c.ordinary
            def trace(pc):
                counts[pc]+=1;tail.append(hex(pc));tail[:]=tail[-24:];return ordinary(pc)
            c.ordinary=trace
            local_rows=[]
            for tick in range(21):
                counts.clear();tail.clear()
                # The old12000-step budget covered a root-only tree. This
                # probe executes all25 original body parsers/players. Retain
                # a finite bound and record actual per-tick work before any
                # interpretation of a possible malformed chain/loop.
                try:c.run(0x800E07D4,a0=O,limit=120000)
                finally:diagnostics.append(dict(frame=tick,facing=facing,phase='all25_native_animation_nodes',ordinary_instructions=sum(counts.values()),unique_ordinary_pcs=len(counts),top_ordinary_pcs=[dict(pc=hex(pc),count=count)for pc,count in counts.most_common(12)],last_ordinary_pcs=tail.copy(),last_pc=hex(c.pc),s0=hex(c.r[16]),s1=hex(c.r[17]),step_limit=120000))
                clock=c.float_at(O+0x78)
                if tick:
                    registers=c.r.copy();floats=c.f.copy();state=(c.hi,c.lo,c.condition)
                    try:c.run(0x800E2048,a0=O,stop_at=0x800E2290)
                    finally:c.r[:]=registers;c.f[:]=floats;c.hi,c.lo,c.condition=state
                expected_clock=float(tick%20);case.assertAlmostEqual(clock,expected_clock,delta=1e-5)
                position=[c.float_at(TOP+off)for off in (0x1C,0x20,0x24)];case.assertAlmostEqual(position[0],tick*speed*facing,delta=.01)
                prefix=matrix(tuple(c.float_at(TOP+off)for off in (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)));local=worlds(tracks,tick,case.profile);feet={s:transform(local[i][None,:3,3],prefix)[0].tolist()for s,i in (('L',19),('R',24))}
                row=dict(frame=tick,facing=facing,actual_original_run_clock=clock,actual_top_position_native=position,native_run_speed=speed,native_animation_rate=c.float_at(TOP+0x78),actual_top_scale=list(scale),proposal_foot_world_native=feet,proposal_local_foot_z={s:float(local[i][2,3])for s,i in (('L',19),('R',24))});rows.append(row);local_rows.append(row)
            stance=[]
            for side,start,end in (('L',0,10),('R',10,20)):
                a,b=local_rows[start],local_rows[end];stance.append(dict(side=side,frames=[start,end],actor_forward_travel_native=(b['actual_top_position_native'][0]-a['actual_top_position_native'][0])*facing,foot_forward_world_slip_native=(b['proposal_foot_world_native'][side][0]-a['proposal_foot_world_native'][side][0])*facing,foot_model_excursion_native=b['proposal_local_foot_z'][side]-a['proposal_local_foot_z'][side]))
            summaries.append(dict(facing=facing,actual_world_travel_per20_ticks=local_rows[-1]['actual_top_position_native'][0]*facing,actual_original_clip_loop20=True,stance_windows=stance))
        result=dict(pass_all=True,meaning='Actual inherited native Run clock/physics/flat-plane position stores; proposal feet compared without changing any source/physics/clock',rom_sha256=hashlib.sha256(case.rom.data).hexdigest(),native_resource=file_id,original_animation_sha256=hashlib.sha256(binary).hexdigest(),proposal_animation_sha256=hashlib.sha256(proposal).hexdigest(),frames=rows,summary=summaries,native_execution_diagnostics=diagnostics,
            actual_native_functions=['0x8013EEE8','0x800E07D4','0x800E82B8','0x800EC238','gcPlayDObjAnimJoint','0x800E2048..0x800E2290','0x800D8B94','resident Vec3 Add/Diff'],
            explicit_boundaries=['status/resource loading','DObj/AObj construction','transform-cache refresh','remaining physics/map function after actual position stores: terrain/blast-zone/effects'],new_motion_bindings_not_installed=True,live_gameplay_verified=False)
    except Exception:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(dict(pass_all=False,frames=rows,summary=summaries,native_execution_diagnostics=diagnostics),indent=2)+'\n');raise
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(pass_all=True,summaries=summaries)))


if __name__=='__main__':main()
