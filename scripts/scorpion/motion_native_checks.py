"""Focused captured41-clip native movement checks; actual engine clock/load/physics execute.

DObj/AObj/FTParts construction, status resource selection, graphics cache and
terrain after native position stores are explicit boundaries. A one-joint clock
witness uses each actual owned root script; all25 native body nodes are separately
loaded/played for every clip and the complete RUN world/contact trace.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_attacks_runtime as attacks
import test_scorpion_special_runtime as special
from scripts.scorpion.probe_dash_run_transition import TransitionRom
from scripts.scorpion.motion_contract import json_record
from scripts.scorpion.motion_data import MOTIONS
from scripts.scorpion.audit_specials import matrix,transform,joint_cloud
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from blitz_mips import signed,STOP

CONFIG=None
O,FP,TOP,ATTR=special.O,special.FP,special.TOP,special.ATTR
NODES,PARTS,AOBJS,SCRIPTS,ARRAY,COMMON,DESC=0x81008000,0x8100C000,0x81100000,0x81200000,0x81210000,0x81220000,0x81221000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


def fixture(case,slot,*,facing=1,clock_only=False):
    action=MOTIONS[slot]['action'];c=attacks.ScorpionAttackRuntimeTests.fixture(case,action,facing=facing);c.rom=case.rom;special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);c.float_at(TOP+0x34,facing*math.pi/2)
    native=case.binding(slot);binary=native['binary'];count=1 if clock_only else 25;c.map(AOBJS,bytes(count*10*0x24));c.map(SCRIPTS,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32));c.map(DESC,bytes((count+1)*44));c.map(0x80130100,case.rom.block(0x80130100,0x74));c.write(DESC+count*44,0x12);c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(FP+0x198,native['flags']);c.write(FP+0x28,native['index']);c.write(FP+0x9CC,ARRAY);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.write(FP+0x14C,0);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    joints=case.profile['joints'][:count];children={}
    for j in joints:children.setdefault(j['parent'],[]).append(j['index'])
    for i,j in enumerate(joints):
        node=NODES+i*0x100;first=AOBJS+i*10*0x24;cache=PARTS+i*0x40;parent=j['parent'];siblings=children[parent];position=siblings.index(i);c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
        c.write(node+0x14,TOP if parent is None else NODES+parent*0x100);c.write(node+0xC,0 if not position else NODES+siblings[position-1]*0x100);c.write(node+8,NODES+siblings[position+1]*0x100 if position+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0)
        c.write(DESC+i*44,i%18);bind=j['bind_local']
        for off,value in zip(range(8,44,4),(*bind['translation'],*bind['rotation_radians'],*bind['scale'])):c.float_at(DESC+i*44+off,value)
        for off in TRS:c.float_at(node+off,999.) # native reset/load must replace all prior pose fields
        c.write(ARRAY+i*4,SCRIPTS+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
        for track in range(10):
            a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    c.traps[0x800EB648]=lambda cpu:None
    c.motion_node_count=count;c.motion_slot=slot;return c


def load(case,c):
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x100;c.r[17]=FP;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.)
        case.assertEqual(c.rom.word(0x800E6F9C),0xAE2B0024);c.r[11]=MOTIONS[c.motion_slot]['action'];c.ordinary(0x800E6F9C) # actual native NEWstatus store; unrelated cleanup/resource work is bounded separately
        c.run(0x800E766C,stop_at=0x800E780C,limit=120000)
        case.assertEqual({c.read(AOBJS+(i*10+t)*0x24+5,1)for i in range(c.motion_node_count)for t in range(10)},{0})
        c.write(FP+0x86C,0);c.float_at(FP+0x868,1.);c.run(0x800E0830,a0=O,limit=120000)
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def actual_world(case,c):
    result=[]
    for i,j in enumerate(case.profile['joints'][:c.motion_node_count]):
        local=matrix(tuple(c.float_at(NODES+i*0x100+off)for off in TRS));result.append(local if j['parent']is None else result[j['parent']]@local)
    return result


class NativeMotionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        attacks.CONFIG=SimpleNamespace(capture=CONFIG.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(cls);cls.rom=TransitionRom(cls.capture/'ssb64asm_extra.z64')
        if not cls.manifest.get('own_major_motions'):raise ValueError('Fresh owned41-clip capture required')
        cls.proof=json.loads((cls.package/'motion-source.json').read_text(encoding='utf-8'));cls.author=json_record(cls.proof,'authoring');cls.clock_rows=[];cls.world_rows=[];cls.binding_rows=[];cls.walk_rows=[];cls.turn_rows=[];cls.transition_rows=[]

    def label(self,name,scope='ScorpionSpecial'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)

    def binding(self,slot):
        row=MOTIONS[slot];record=[self.rom.word(0x80128DD8+row['action']*20+i*4)for i in range(5)];index=record[0]>>22;array=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(array+index*12+i*4)for i in range(3)];data=bytes(self.table[file].extract('data'))
        self.assertEqual(file,self.files['SCORPION_ANIM_'+slot]);self.assertEqual(data,(self.package/'animations'/f'{slot}.bin').read_bytes());self.assertEqual(flags,1);self.assertEqual(record[1:],self.author['captured_native_baseline']['entries'][slot]['callbacks']);return dict(index=index,file=file,command=command,flags=flags,binary=data,callbacks=record[1:])

    def test_01_all8_actual_files_flags_callbacks_and_original_event_offsets(self):
        offsets=dict(zip(MOTIONS,(0x6C,0x74,0x7C,0x84,0x8C,0xA4,0xE4,0x104)))
        for slot in MOTIONS:
            native=self.binding(slot);self.assertEqual(native['command'],offsets[slot]);self.assertEqual(native['index'],self.author['captured_native_baseline']['entries'][slot]['motion_index']);self.binding_rows.append(dict(slot=slot,**{k:v for k,v in native.items()if k!='binary'}))
        self.assertEqual(self.rom.word(self.struct+4),json_record(self.proof,'native_walk_turn')['inherited_mainmotion_file_id'])

    def test_02_every_owned_clip_initial_pose_uses_actual25_node_native_load_and_play(self):
        for slot in MOTIONS:
            c=fixture(self,slot);load(self,c);tracks=decode_tracks(self.binding(slot)['binary'],26);self.assertEqual(c.motion_node_count,25);self.assertEqual(c.read(FP+0x95C),0);self.assertEqual(c.float_at(O+0x78),0.)
            for i in range(25):
                expected=unpack_pose(tracks[i].sample(0));actual=tuple(c.float_at(NODES+i*0x100+off)for off in TRS)
                self.assertLess(max(abs(a-b)for a,b in zip(actual,expected)),1e-5,(slot,i))

    def test_03_actual_root_script_clocks_loop_and_native_finite_completion_order(self):
        for slot,row in MOTIONS.items():
            c=fixture(self,slot,clock_only=True);load(self,c);ends=[];c.traps[0x8013E1C8]=lambda cpu:ends.append('wait')
            for tick in range(row['duration']+2):
                if tick:c.run(0x800E07D4,a0=O,limit=120000)
                expected=tick%row['duration']if row['loop']else tick if tick<row['duration']else 0;clock=c.float_at(O+0x78);self.assertEqual(clock,float(expected),(slot,tick))
                self.clock_rows.append(dict(slot=slot,tick=tick,actual_clock=clock,single_actual_root_script_witness=True))
                if slot in ('DASH','RUN_BRAKE')and tick in(1,row['duration']):
                    c.float_at(FP+0x60,80.);c.run(0x8013EA40 if slot=='DASH'else 0x800D94C4,a0=O);self.assertEqual(ends,[]if tick==1 else['wait'])
                    if tick==row['duration']and slot=='DASH':self.assertEqual(c.float_at(FP+0x60),60.)

    def test_04_actual_run25_node_world_physics_keeps_measured_contacts_both_facings(self):
        model=bytes(self.table[self.rom.word(self.struct+0xC)].extract('data'));clouds={s:joint_cloud(model,self.profile,i)for s,i in(('L',19),('R',24))}
        for facing in(-1,1):
            c=fixture(self,'RUN',facing=facing);calls=[]
            def status(cpu):
                self.assertEqual((cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(0x10,0,special.float_word(1.),0));load(self,cpu);calls.append(1)
            c.traps[0x800E6F24]=status;c.run(0x8013EEE8,a0=O);self.assertEqual(calls,[1]);self.assertEqual(c.float_at(FP+0x60),75.);c.write(FP+0x9E0,0x800D8B94);contacts={}
            for tick in range(21):
                if tick:
                    c.run(0x800E07D4,a0=O,limit=120000);saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
                    try:c.run(0x800E2048,a0=O,stop_at=0x800E2290,limit=120000)
                    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
                self.assertEqual(c.float_at(O+0x78),float(tick%20));position=[c.float_at(TOP+off)for off in(0x1C,0x20,0x24)];self.assertAlmostEqual(position[0],facing*tick*75,places=4);world=actual_world(self,c);prefix=matrix(tuple(c.float_at(TOP+off)for off in TRS));slips={}
                for side,start,end,index in(('L',0,2,19),('R',10,12,24)):
                    if start<=tick<=end:
                        points=transform(clouds[side],prefix@world[index])
                        if tick==start:contacts[side]=points
                        slip=float(np.linalg.norm(points-contacts[side],axis=1).max());self.assertLess(slip,1.,(side,facing,tick));slips[side]=slip
                self.world_rows.append(dict(frame=tick,facing=facing,clock=c.float_at(O+0x78),actual_native_top_position=position,actual_native_ground_speed=c.float_at(FP+0x60),actual25_node_packed_foot_world_slip=slips))

    def test_05_native_walk_phase_conversion_retains_actual85_95_64_lengths(self):
        for old in(0xB,0xC,0xD):
            for new,stick in((0xB,10),(0xC,40),(0xD,70)):
                for facing in(-1,1):
                    for fraction in(0.,.25,.5,.75):
                        c=attacks.ScorpionAttackRuntimeTests.fixture(self,old,facing=facing);lengths={}
                        for state,expected in((0xB,85.),(0xC,95.),(0xD,64.)):
                            c.r[5]=state;c.run(0x8013E2E0,a0=FP);lengths[state]=special.word_float(c.f[0]);self.assertEqual(lengths[state],expected)
                        frame=lengths[old]*fraction;c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1);c.r[16]=O;c.write(c.r[29]+0x2C,FP);c.write(c.r[29]+0x1C,STOP);changes=[];c.traps[0x8013E580]=lambda cpu:changes.append((cpu.r[4],special.word_float(cpu.r[5])));c.run(0x8013E4B0,stop_at=0x8013E538);self.assertEqual(changes,[]if new==old else[(O,float(int(frame/lengths[old]*lengths[new])))]);self.walk_rows.append(dict(old=old,new=new,fraction=fraction,facing=facing,status_requests=changes))

    def test_06_real_turn_script_native_clock_consumes_frame4_flag_once(self):
        motion=bytes(self.table[self.rom.word(self.struct+4)].extract('data'));self.assertEqual(motion[0x104:0x114],bytes.fromhex('BC000003080000045800000100000000'))
        for facing in(-1,1):
            c=fixture(self,'TURN',facing=facing,clock_only=True);load(self,c);c.map(0x81240000,motion);c.write(FP+0x86C,0x81240104);c.float_at(FP+0x868,1.);c.float_at(FP+0x60,20.);ends=[];c.traps[0x8013E1C8]=lambda cpu:ends.append(1)
            for tick in range(13):
                if tick:c.run(0x800E07D4,a0=O,limit=120000)
                c.run(0x800E02A8,a0=O);before=c.read(FP+0x180)
                if tick:c.run(0x8013E690,a0=O)
                self.assertEqual(signed(c.read(FP+0x44)),facing if tick<4 else-facing);self.assertEqual(c.float_at(FP+0x60),20. if tick<4 else-20.);self.assertEqual(c.read(FP+0x180),0)
                if tick==4:self.assertEqual(before,1);c.run(0x8013E690,a0=O);self.assertEqual(signed(c.read(FP+0x44)),-facing)
                self.assertEqual(ends,[]if tick<12 else[1]);self.turn_rows.append(dict(frame=tick,initial_facing=facing,actual_clock=c.float_at(O+0x78),actual_facing=signed(c.read(FP+0x44)),event_before=before,finish_count=len(ends)))

    def test_07_actual_dash_run_threshold_and_native_load_have_zero_current_pose_delta(self):
        dash=decode_tracks(self.binding('DASH')['binary'],26);run=decode_tracks(self.binding('RUN')['binary'],26)
        for facing in(-1,1):
            for frame,stick in((15.,80),(15.99,80),(16.,49),(16.,50),(16.5,80),(16.999,80),(17.,80)):
                c=fixture(self,'RUN',facing=facing);c.write(FP+0x24,0xF);c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1);requests=[]
                for i in range(25):
                    for off,v in zip(TRS,unpack_pose(dash[i].sample(frame))):c.float_at(NODES+i*0x100+off,v)
                def status(cpu):
                    self.assertEqual((cpu.r[5],cpu.r[6],cpu.r[7]),(0x10,0,special.float_word(1.)));load(self,cpu);requests.append(1)
                c.traps[0x800E6F24]=status;c.run(0x8013EF2C,a0=O,limit=160000);expected=16<=frame<17 and stick>=50;self.assertEqual(bool(requests),expected)
                if expected:
                    self.assertEqual(c.read(FP+0x24),0x10)
                    for i in range(25):self.assertEqual(dash[i].sample(frame),run[i].sample(0));self.assertLess(max(abs(c.float_at(NODES+i*0x100+off)-v)for off,v in zip(TRS,unpack_pose(run[i].sample(0)))),1e-5)
                    self.assertEqual(c.float_at(FP+0x60),75.)
                self.transition_rows.append(dict(frame=frame,stick_forward=stick,facing=facing,actual_transition=bool(requests),actual_run_clock=c.float_at(O+0x78)))


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Keep prior captured native results')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NativeMotionChecks));record=dict(pass_all=result.wasSuccessful(),checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),bindings=getattr(NativeMotionChecks,'binding_rows',[]),clock_witness_rows=getattr(NativeMotionChecks,'clock_rows',[]),actual_run_world_rows=getattr(NativeMotionChecks,'world_rows',[]),walk_rows=getattr(NativeMotionChecks,'walk_rows',[]),turn_rows=getattr(NativeMotionChecks,'turn_rows',[]),transition_rows=getattr(NativeMotionChecks,'transition_rows',[]),explicit_boundaries=['DObj/FTParts/AObj construction','status/resource selection and earlier status cleanup','graphics transform-cache refresh','terrain/blast-zone work after actual native position stores','single-real-root-script clock witness; all25 body loads and full RUN are separate checks'],live_gameplay_verified=False)
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if result.wasSuccessful()else 1)


if __name__=='__main__':main()
