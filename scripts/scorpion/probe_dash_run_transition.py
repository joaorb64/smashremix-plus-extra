"""Prospective ordinary DASH->RUN native status load: actual reset/load/play, no tween assumption."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_attacks_runtime as attacks
import test_scorpion_special_runtime as special
from scripts.scorpion.probe_run_world import RunRom,Case
from scripts.scorpion.source_contract import sha
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.scorpion.audit_specials import worlds,joint_cloud,transform


class TransitionRom(RunRom):
    @staticmethod
    def offset(address):
        if 0x800C86E8<=address<0x800C88AC or 0x800D5E80<=address<0x800D5E84:return address-0x80084620
        if 0x8000BD1C<=address<0x8000BD54 or 0x8003DDD0<=address<0x8003DDD4:return address-0x7FFFF400
        return RunRom.offset(address)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve earlier transition receipt')
    attacks.CONFIG=SimpleNamespace(capture=args.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(Case);Case.rom=TransitionRom(args.capture/'ssb64asm_extra.z64');case=Case();O,FP,TOP,ATTR=special.O,special.FP,special.TOP,special.ATTR;author=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate'])
    if sha(source)!=author['candidate_sha256']or any(sha(case.package/n)!=h for n,h in author['canonical_package_sha256'].items()):raise ValueError('Reviewed uninstalled source/qualified139 capture differs')
    dash=decode_tracks((args.study_dir/'animations/DASH.bin').read_bytes(),26);binary=(args.study_dir/'animations/RUN.bin').read_bytes();run=decode_tracks(binary,26);native_frame=case.rom.word(0x8013EF40);case.assertEqual(native_frame,0xC4620070);motion=case.rom.word(0x80128DD8+0x10*20)>>22
    case.assertEqual(case.rom.word(0x800E77D4),0x08000000|((case.labels['StaticPart.lbCommonAddFighterPartsFigatree_extra_arg_']>>2)&0x3FFFFFF))
    case.assertEqual(case.rom.word(0x8000BD30),0xA0400005);case.assertEqual(case.rom.word(0x8003DDD0),0xFEFFFFFF);case.assertEqual(case.rom.word(0x800D5E80),0xFF7FFFFF)
    nodes,parts,aobjs,scripts,array,common,descriptors=0x81008000,0x8100C000,0x81100000,0x81200000,0x81210000,0x81220000,0x81221000
    model=(case.package/'character.bin').read_bytes();clouds={}
    for j in case.profile['joints'][:25]:
        ptr=struct.unpack_from('>I',model,case.profile['descriptor']['high_offset']+j['index']*44+4)[0]
        if ptr:
            cloud=joint_cloud(model,case.profile,j['index'])
            if len(cloud):clouds[j['index']]=cloud
    rows=[];active=None
    try:
        for facing in (-1,1):
            for frame,stick in ((15.,80),(15.99,80),(16.,49),(16.,50),(16.5,80),(16.999,80),(17.,80)):
                c=attacks.ScorpionAttackRuntimeTests.fixture(case,0xF,facing=facing);c.rom=case.rom;actual_size=special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);c.write(FP+0x1C2,stick*facing,1);c.float_at(TOP+0x34,facing*np.pi/2);c.float_at(O+0x78,frame);case.assertEqual(c.float_at(ATTR+0x70),16.)
                c.map(aobjs,bytes(25*10*0x24));c.map(scripts,binary);c.map(array,bytes(26*4));c.map(common,bytes(32));c.map(descriptors,bytes(26*44));c.map(0x80130100,case.rom.block(0x80130100,0x74));c.write(FP+0xE,1,1);c.write(ATTR+0x2D4,common);c.write(common,descriptors);c.write(descriptors+25*44,0x12)
                c.write(TOP+0x10,nodes);c.write(TOP+4,O);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.write(TOP+0x6C,0);c.write(FP+0x8E8,TOP)
                for i in (1,2,3,29):c.write(FP+0x8E8+i*4,0)
                children={}
                for j in case.profile['joints'][:25]:children.setdefault(j['parent'],[]).append(j['index'])
                for i,j in enumerate(case.profile['joints'][:25]):
                    node=nodes+i*0x100;first=aobjs+i*10*0x24;cache=parts+i*0x40;c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
                    parent=j['parent'];siblings=children[parent];position=siblings.index(i);c.write(node+0x14,TOP if parent is None else nodes+parent*0x100);c.write(node+0xC,0 if position==0 else nodes+siblings[position-1]*0x100);c.write(node+8,nodes+siblings[position+1]*0x100 if position+1<len(siblings)else 0);c.write(node+0x10,nodes+children[i][0]*0x100 if children.get(i)else 0)
                    values=unpack_pose(dash[i].sample(frame));bind=j['bind_local']
                    for off,v in zip((0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48),values):c.float_at(node+off,v)
                    c.write(descriptors+i*44,i%18)
                    for off,v in zip(range(8,44,4),(*bind['translation'],*bind['rotation_radians'],*bind['scale'])):c.float_at(descriptors+i*44+off,v)
                    c.write(array+i*4,scripts+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
                    for track in range(10):
                        a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
                c.traps[0x800EB648]=lambda cpu:None # cache rebuild; native25 parser/player executes
                events=[];active=dict(facing=facing,frame=frame,stick_forward=stick,native_dash_to_run=c.float_at(ATTR+0x70),requested_statuses=events)
                def status(cpu):
                    case.assertEqual((cpu.r[4],cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(O,0x10,0,special.float_word(1.),0));events.append('RUN at0/rate1/preserveNone')
                    saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
                    try:
                        cpu.r[29]-=0x100;cpu.r[17]=FP;cpu.write(cpu.r[29]+0x84,ATTR);cpu.write(cpu.r[29]+0x90,O);cpu.write(cpu.r[29]+0x98,0);cpu.float_at(cpu.r[29]+0x9C,1.);cpu.write(FP+0x24,0x10);cpu.write(FP+0x28,motion);cpu.write(FP+0x198,1);cpu.write(FP+0x9CC,array)
                        cpu.run(0x800E766C,stop_at=0x800E780C,limit=120000)
                        kinds=[cpu.read(aobjs+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)];case.assertEqual(set(kinds),{0});active['native_gc_add_cleared_all250_old_aobj_kinds']=True
                        reset_error=max(abs(cpu.float_at(nodes+i*0x100+off)-v)for i,j in enumerate(case.profile['joints'][:25])for off,v in zip((0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48),(*j['bind_local']['rotation_radians'],*j['bind_local']['translation'],*j['bind_local']['scale'])));case.assertLess(reset_error,1e-5);active['actual_status_reset_to_bind_max_error']=reset_error
                        # The real zero-frame SetStatus tail calls EventsAll.
                        # Retain its body parser; empty event-script provider is
                        # a declared resource boundary for this blend witness.
                        cpu.write(FP+0x86C,0);cpu.float_at(FP+0x868,1.);cpu.run(0x800E0830,a0=O,limit=120000)
                        error=max(abs(cpu.float_at(nodes+i*0x100+off)-v)for i in range(25)for off,v in zip((0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48),unpack_pose(run[i].sample(0))));case.assertLess(error,1e-5);active['actual_first_run_pose_max_error']=error;active['actual_first_run_clock']=cpu.float_at(O+0x78);case.assertEqual(active['actual_first_run_clock'],0.)
                    finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
                c.traps[0x800E6F24]=status;c.run(0x8013EF2C,a0=O,limit=160000);expected=16<=frame<17 and stick>=50;case.assertEqual(bool(events),expected)
                if expected:
                    case.assertEqual(c.float_at(FP+0x60),75.);old=worlds(dash,frame,case.profile);new=worlds(run,0,case.profile);delta={case.profile['joints'][i]['name']:float(np.linalg.norm(transform(q,old[i])-transform(q,new[i]),axis=1).max())*actual_size[0]for i,q in clouds.items()};active.update(first_run_pose_replaces_old_pose_without_tween=True,raw_same_actor_position_vertex_delta_native=delta,maximum_same_actor_position_delta_native=max(delta.values()))
                rows.append(active);active=None
        result=dict(pass_all=True,rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),symbols_sha256=sha(args.capture/'symbols.log'),candidate_sha256=sha(source),prospective_uninstalled_resource_provider=True,rows=rows,actual_native_functions=['8013EF2C','8013EEE8','800E766C..800E780C','StaticPart.lbCommonAddFighterPartsFigatree_extra_arg_','800C87F4','8000BD1C','800E0830','800E07D4','800EC238','gcPlayDObjAnimJoint'],explicit_boundaries=['earlier SetStatus cleanup/stat/resource lookup and descriptor installation','prospective RUN ordinary26 resource injection; actual compiled binding remains inherited','DObj/FTParts/AObj construction','empty motion-event provider only for this blend witness','transform-cache refresh'],top_n_world_motion_not_advanced=True,live_gameplay_verified=False)
    except Exception:
        result=dict(pass_all=False,rows=rows,active_case=active);args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');raise
    if sha(source)!=author['candidate_sha256']:raise ValueError('Native read-only probe changed source')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=True,cases=len(rows),transitions=sum(bool(r['requested_statuses'])for r in rows),actual_threshold=16.,native_blend=False)))


if __name__=='__main__':main()
