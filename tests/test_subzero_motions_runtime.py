"""Own captured seven-motion native load/clock/physics/phase/event checks.

Construction, resource selection, FTParts graphics-cache refresh and terrain
after the actual native position stores are explicit service boundaries.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
from types import SimpleNamespace
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_subzero_dash_runtime as dash
from tests import test_subzero_ice as ice
from tests import test_subzero_special_runtime as native
from tests.blitz_mips import signed,STOP,float_word,word_float
from scripts.subzero.probe_motion_reference import MotionRom
from scripts.subzero.motion_data import SLOTS
from scripts.subzero.native_specials import local,triangles
from scripts.blitz_humanoid.profile import target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

CONFIG=None


class StatusRom(MotionRom):
    @staticmethod
    def offset(address):
        # Native status-load reset/parser and ordinary matrix helpers; these
        # resident/ovl0 aliases differ from the generic battle-text delta.
        if 0x8000BD1C<=address<0x8000BD54 or 0x8003DDD0<=address<0x8003DDD4:return address-0x7FFFF400
        if 0x800C86E8<=address<0x800C88AC or 0x800D5E80<=address<0x800D5E84:return address-0x80084620
        return MotionRom.offset(address)
O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
NODES,AOBJS,PARTS,SCRIPT,ARRAY,COMMON,DESC=0x81008000,0x81100000,0x81110000,0x81200000,0x81210000,0x81220000,0x81221000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


def ordinary(case,slot,facing=1,factor=1.,clock_only=False):
    c=dash.SubZeroDashCompiledTests.fixture(case,facing,factor);c.__class__=dash.DashMips;c.rom=case.rom;binding=case.binding(slot)
    c.actual_top_scale=case.actor_size(c,factor)
    binary=binding['binary'];count=1 if clock_only else 25
    c.map(AOBJS,bytes(count*10*0x24));c.map(PARTS,bytes(count*0x80));c.map(SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32))
    descriptor=case.descriptor[:count*44]+(0x12).to_bytes(4,'big')+bytes(40)
    c.map(DESC,descriptor);c.map(0x80130100,case.rom.block(0x80130100,0x74));c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.float_at(TOP+0x34,facing*math.pi/2)
    c.write(FP+0x24,case.tuning[slot]['action']);c.write(FP+0x28,binding['index']);c.write(FP+0x198,binding['flags']);c.write(FP+0x9CC,ARRAY);c.write(FP+0x14C,0);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    children={}
    for joint in case.profile['joints'][:count]:children.setdefault(joint['parent'],[]).append(joint['index'])
    for i,joint in enumerate(case.profile['joints'][:count]):
        node=NODES+i*0x100;first=AOBJS+i*10*0x24;cache=PARTS+i*0x80;parent=joint['parent'];siblings=children[parent];at=siblings.index(i)
        c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
        c.write(node+0x14,TOP if parent is None else NODES+parent*0x100);c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0);c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0)
        c.write(ARRAY+i*4,SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
        for offset in TRS:c.float_at(node+offset,999.+i)
        for track in range(10):
            a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    c.traps[0x800EB648]=lambda cpu:None # Actual FTParts transform-cache refresh only.
    c.motion_count=count;c.motion_slot=slot
    return c


def load(case,c):
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x100;c.r[17]=FP;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.)
        case.assertEqual(case.rom.word(0x800E6F9C),0xAE2B0024);c.r[11]=case.tuning[c.motion_slot]['action'];c.ordinary(0x800E6F9C)
        c.run(0x800E766C,stop_at=0x800E780C,limit=120000)
        case.assertEqual({c.read(AOBJS+(i*10+t)*0x24+5,1)for i in range(c.motion_count)for t in range(10)},{0})
        c.write(FP+0x86C,0);c.float_at(FP+0x868,1.);c.run(0x800E0830,a0=O,limit=120000)
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def actual_world(case,c):
    result=[]
    for i,joint in enumerate(case.profile['joints'][:c.motion_count]):
        matrix=np.asarray(local(tuple(c.float_at(NODES+i*0x100+offset)for offset in TRS)))
        result.append(matrix if joint['parent']is None else result[joint['parent']]@matrix)
    return result


@unittest.skipUnless(CONFIG,'Requires this matching own captured --rom and --symbols')
class SubZeroMotionsCompiledTests(unittest.TestCase):
    actor_size=dash.SubZeroDashCompiledTests.actor_size
    label=native.SubZeroSpecialCompiledTests.label
    script=native.SubZeroSpecialCompiledTests.script
    record=native.SubZeroSpecialCompiledTests.record

    @classmethod
    def setUpClass(cls):
        ice.ROM,ice.SYMBOLS=str(CONFIG.rom),str(CONFIG.symbols)
        dash.SubZeroDashCompiledTests.setUpClass.__func__(cls);cls.rom=StatusRom(CONFIG.rom)
        if not cls.manifest.get('own_motions'):raise AssertionError('Requires the own43clip ground-motion capture')
        cls.motion_author=cls.manifest['motion_authoring'];cls.tuning=cls.motion_author['motion_tuning'];cls.struct=cls.labels['Character.SUBZERO_character_struct']
        model=(cls.package/'character.bin').read_bytes();start=cls.profile['descriptor']['high_offset'];cls.descriptor=model[start:start+27*44]
        if int.from_bytes(cls.descriptor[26*44:26*44+4],'big')!=0x12:raise AssertionError('Actual26descriptor/end boundary differs')
        cls.files={n:int(v,16)for n,v in re.findall(r'constant SUBZERO_ANIM_([A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(CONFIG.rom.parent/'File.asm').read_text(encoding='utf-8'))}
        from SSB import N64,SSBtbl
        cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.rows=[];cls.walk_world_rows=[];cls.clock_rows=[];cls.phase_rows=[];cls.turn_rows=[];cls.transition_rows=[];cls.binding_rows=[]

    def binding(self,slot):
        row=self.tuning[slot];record=[self.rom.word(0x80128DD8+row['action']*20+i*4)for i in range(5)];index=record[0]>>22
        array=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(array+index*12+i*4)for i in range(3)];binary=bytes(self.table[file].extract('data'))
        self.assertEqual((index,file,command,flags),(row['index'],self.files[slot],row['command'],1));self.assertEqual(record[1:],row['callbacks'])
        self.assertEqual(binary,(self.package/'animations'/f'{slot}.bin').read_bytes());self.assertEqual(hashlib.sha256(binary).hexdigest(),self.motion_author['actions'][slot]['sha256'])
        self.assertEqual((self.table[file].tbl,self.table[file].res),(0,None))
        return dict(index=index,file=file,command=command,flags=flags,binary=binary)

    def test_01_actual_seven_files_native_commands_callbacks_and_old_owned_idle(self):
        if self.manifest.get('own_taunt'):
            from scripts.subzero.taunt_stage import outer_guard as taunt_guard
            taunt_guard(self.package)
        if self.manifest.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(self.package)
        self.assertEqual((len(self.manifest['animations']),len(self.motion_author['original_native_clips']),len(self.motion_author['original_pose_markers'])),(59 if self.manifest.get('own_original_menus') else 54 if self.manifest.get('own_taunt') else 53 if self.manifest.get('own_air_motions') else 43,36,36))
        original_commands=bytes(self.table[self.rom.word(self.struct+4)].extract('data'))
        for slot in SLOTS:
            binding=self.binding(slot);self.binding_rows.append(dict(slot=slot,**{k:v for k,v in binding.items()if k!='binary'}))
            preview=bytes.fromhex(self.tuning[slot]['command_preview_hex']);offset=binding['command']
            self.assertEqual(original_commands[offset:offset+len(preview)],preview,(slot,'retained command/footstep/Turn words'))
        for slot,expected in self.motion_author['original_native_clips'].items():self.assertEqual(hashlib.sha256((self.package/'animations'/f'{slot}.bin').read_bytes()).hexdigest(),expected)
        self.assertEqual(self.manifest['motion_authoring']['model_sha256'],hashlib.sha256((self.package/'character.bin').read_bytes()).hexdigest())
        # Primary ftparam.c:648..672 / fttypes.h:594..603. Execute the actual
        # reset, not a Python substitute: offsets remain full-sized, only the
        # three size components are halved, using distinct actual owned DObjs.
        c=ordinary(self,'RUN');raw=self.main[self.attrs+0x104:self.attrs+0x104+11*36]
        for i in range(11):
            for off in range(4,44,4):c.write(FP+0x5BC+i*44+off,0xDEADBEEF)
        c.run(0x800E8B00,a0=O)
        for i in range(11):
            joint,placement,grab,*values=struct.unpack_from('>3i6f',raw,i*36);at=FP+0x5BC+i*44
            self.assertEqual((c.read(at+4),c.read(at+8),c.read(at+12),c.read(at+16)),
                             (joint,c.read(FP+0x8E8+joint*4),placement,grab))
            for axis,value in enumerate(values[:3]):self.assertEqual(c.float_at(at+20+axis*4),value)
            for axis,value in enumerate(values[3:]):self.assertEqual(c.float_at(at+32+axis*4),value*.5)

    def test_02_all_seven_initial_poses_actual_native_reset_load_and25_node_play(self):
        for slot in SLOTS:
            c=ordinary(self,slot);load(self,c);tracks=decode_tracks(self.binding(slot)['binary'],26)
            self.assertEqual(c.read(FP+0x95C),0);self.assertEqual(c.float_at(O+0x78),0.)
            for i in range(25):self.assertLess(max(abs(c.float_at(NODES+i*0x100+off)-v)for off,v in zip(TRS,unpack_pose(tracks[i].sample(0)))),1e-5,(slot,i))

    def test_03_actual_root_script_native_clocks_loops_and_finite_completion(self):
        for slot,row in self.tuning.items():
            c=ordinary(self,slot,clock_only=True);load(self,c);finishes=[];c.traps[0x8013E1C8]=lambda cpu:finishes.append('wait')
            for tick in range(row['duration_ticks']+2):
                if tick:c.run(0x800E07D4,a0=O,limit=120000)
                end=row['duration_ticks'];expected=tick%end if row['loop']else tick if tick<end else 0.
                self.assertAlmostEqual(c.float_at(O+0x78),expected,delta=1e-5,msg=(slot,tick))
                self.clock_rows.append(dict(slot=slot,tick=tick,native_clock=c.float_at(O+0x78),single_actual_root_script=True))
                if slot in('DASH','RUN_BRAKE')and tick in(1,end):
                    c.float_at(FP+0x60,80.);c.run(0x8013EA40 if slot=='DASH'else 0x800D94C4,a0=O);self.assertEqual(finishes,[]if tick==1 else['wait'])

    def test_04_actual_run_physics_size_and_actual_packed_boot_world_plants(self):
        model=(self.package/'character.bin').read_bytes();profile=self.profile;head=profile['donor']['character']['table_head'];start=profile['descriptor']['high_offset'];stride=profile['descriptor']['stride_bytes']
        clouds={i:np.asarray(sorted({tuple(p)for face in triangles(model,target(model,start+i*stride+4),head)for p,color in face}),float)for i in(19,24)}
        for facing in(-1,1):
            for factor in(.5,1.,2.):
                c=ordinary(self,'RUN',facing,factor);requests=[]
                def status(cpu):
                    self.assertEqual((cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(0x10,0,float_word(1.),0));load(self,cpu);requests.append(1)
                c.traps[0x800E6F24]=status;c.run(0x8013EEE8,a0=O);self.assertEqual(requests,[1])
                multiplier=word_float(self.rom.word(self.labels['Size.running_speed_multiplier']));speed=75*(1+multiplier*(factor-1));self.assertAlmostEqual(c.float_at(FP+0x60),speed,delta=.0001)
                c.write(FP+0x9E0,0x800D8B94);contacts={};c.map(0x81310000,bytes(0x300))
                for tick in range(21):
                    if tick:
                        c.run(0x800E07D4,a0=O,limit=120000);saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
                        try:c.run(0x800E2048,a0=O,stop_at=0x800E2290,limit=120000)
                        finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
                    self.assertAlmostEqual(c.float_at(TOP+0x1C),facing*tick*speed,delta=.003);self.assertAlmostEqual(c.float_at(O+0x78),tick%20,delta=1e-5)
                    matrices=actual_world(self,c);prefix=np.asarray(local(tuple(c.float_at(TOP+off)for off in TRS)));slips={}
                    for side,first,last,index in(('L',4,6,19),('R',14,16,24)):
                        if first<=tick<=last:
                            matrix=prefix@matrices[index];points=clouds[index]@matrix[:3,:3].T+matrix[:3,3]
                            # GPU/FTParts cache refresh is an explicit service:
                            # cache this actual native prefix/body matrix, then
                            # execute the real nonzero joint-point API on an
                            # actual minimum-sole boot vertex as an affine check.
                            cache=0x81310100+(0 if side=='L'else 0x100);node=NODES+index*0x100;c.write(node+0x84,cache);c.write(cache+5,1,1);c.write(cache+0xD,index+4,1)
                            for r in range(4):
                                for col in range(4):c.float_at(cache+0x50+(col*4+r)*4,float(matrix[r,col]))
                            exact_cache=np.asarray([[c.float_at(cache+0x50+(col*4+r)*4)for col in range(4)]for r in range(4)])
                            point=clouds[index][int(np.argmin(points[:,1]))]
                            for axis,value in enumerate(point):c.float_at(0x81310000+axis*4,float(value))
                            c.r[5]=0x81310000;c.run(0x800EDF24,a0=node)
                            actual=np.asarray([c.float_at(0x81310000+axis*4)for axis in range(3)]);expected=exact_cache[:3,:3]@point+exact_cache[:3,3]
                            gamma=7*2**-24/(1-7*2**-24);bound=gamma*(np.abs(exact_cache[:3,:3])@np.abs(point)+np.abs(exact_cache[:3,3]))+1e-5
                            self.assertTrue(np.all(np.abs(actual-expected)<=bound),(side,tick,actual,expected,bound))
                            if tick==first:contacts[side]=points
                            slip=float(np.linalg.norm(points-contacts[side],axis=1).max());slips[side]=slip
                            if factor==1.:self.assertLessEqual(slip,2.,(side,facing,tick))
                    self.rows.append(dict(slot='RUN',tick=tick,facing=facing,optional_size=factor,actual_speed=speed,position=[c.float_at(TOP+o)for o in(0x1C,0x20,0x24)],actual_boot_cloud_world_slip=slips,default_stance_bound_applied=factor==1.))
        # Representative walk inputs retain their actual native physics and
        # world position integration. The source/native audit supplies complete
        # packed body poses here; only the root clock/player runs per walk tick.
        # All25 initial poses and the complete25-node Run are tested above.
        guides={(g['slot'],g['frame']):g for g in self.motion_author['source_support_guides']}
        for slot in ('WALK_SLOW','WALK_MEDIUM','WALK_FAST'):
            row=self.tuning[slot];tracks=decode_tracks(self.binding(slot)['binary'],26)
            for facing in (-1,1):
                c=ordinary(self,slot,facing,1.,clock_only=True);load(self,c);c.write(FP+0x1C2,row['representative_stick']*facing,1)
                c.write(FP+0x9E0,0x800D8B94);contacts={};speed=row['representative_speed_native']
                for tick in range(row['duration_ticks']+1):
                    if tick:
                        c.run(0x800E07D4,a0=O,limit=120000)
                        c.run(row['callbacks'][2],a0=O)
                        saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
                        try:c.run(0x800E2048,a0=O,stop_at=0x800E2290,limit=120000)
                        finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
                    self.assertAlmostEqual(c.float_at(O+0x78),tick%row['duration_ticks'],delta=1e-5)
                    self.assertAlmostEqual(c.float_at(TOP+0x1C),facing*tick*speed,delta=.01)
                    body=[]
                    for j in self.profile['joints']:
                        m=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))))
                        body.append(m if j['parent']is None else body[j['parent']]@m)
                    prefix=np.asarray(local(tuple(c.float_at(TOP+off)for off in TRS)));slips={}
                    for side,index in(('L',19),('R',24)):
                        if side not in guides[slot,tick]['support']:
                            contacts.pop(side,None);continue
                        matrix=prefix@body[index];points=clouds[index]@matrix[:3,:3].T+matrix[:3,3]
                        if side not in contacts:contacts[side]=points
                        slip=float(np.linalg.norm(points-contacts[side],axis=1).max());slips[side]=slip
                        self.assertLessEqual(slip,2.,(slot,side,facing,tick,'actual world walking plant'))
                    self.walk_world_rows.append(dict(slot=slot,tick=tick,facing=facing,native_clock=c.float_at(O+0x78),
                        actual_world_position=[c.float_at(TOP+o)for o in(0x1C,0x20,0x24)],actual_native_speed=c.float_at(FP+0x60),
                        decoded_packed_boot_cloud_world_slip=slips,body_pose_source='independently audited packed body; native root clock plus real physics/position',
                        gpu_and_terrain_after_position_omitted=True))

    def test_05_actual_walk_phase_transfer_and_original_turn_event_once(self):
        for old in(0xB,0xC,0xD):
            for new,stick in((0xB,10),(0xC,40),(0xD,70)):
                for facing in(-1,1):
                    for fraction in(0.,.25,.5,.75):
                        c=dash.SubZeroDashCompiledTests.fixture(self,facing);lengths={}
                        for state,expected in((0xB,85.),(0xC,95.),(0xD,64.)):
                            c.r[5]=state;c.run(0x8013E2E0,a0=FP);lengths[state]=word_float(c.f[0]);self.assertEqual(lengths[state],expected)
                        c.write(FP+0x24,old);frame=lengths[old]*fraction;c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1);c.r[16]=O;c.write(c.r[29]+0x2C,FP);c.write(c.r[29]+0x1C,STOP);requests=[]
                        c.traps[0x8013E580]=lambda cpu:requests.append((cpu.r[4],word_float(cpu.r[5])));c.run(0x8013E4B0,stop_at=0x8013E538)
                        self.assertEqual(requests,[]if old==new else[(O,float(int(frame/lengths[old]*lengths[new])))])
                        self.phase_rows.append(dict(old=old,new=new,facing=facing,fraction=fraction,native_requests=requests))
        motion=bytes(self.table[self.rom.word(self.struct+4)].extract('data'));offset=self.tuning['TURN']['command'];self.assertEqual(motion[offset:offset+16],bytes.fromhex('bc000003080000045800000100000000'))
        for facing in(-1,1):
            c=ordinary(self,'TURN',facing,clock_only=True);load(self,c);c.map(0x81240000,motion);c.write(FP+0x86C,0x81240000+offset);c.float_at(FP+0x868,1.);c.float_at(FP+0x60,20.);finishes=[];c.traps[0x8013E1C8]=lambda cpu:finishes.append(1)
            for tick in range(13):
                if tick:c.run(0x800E07D4,a0=O,limit=120000)
                c.run(0x800E02A8,a0=O);before=c.read(FP+0x180)
                if tick:c.run(0x8013E690,a0=O)
                self.assertEqual(signed(c.read(FP+0x44)),facing if tick<4 else-facing);self.assertEqual(c.float_at(FP+0x60),20. if tick<4 else-20.);self.assertEqual(c.read(FP+0x180),0)
                if tick==4:self.assertEqual(before,1);c.run(0x8013E690,a0=O);self.assertEqual(signed(c.read(FP+0x44)),-facing)
                self.assertEqual(finishes,[]if tick<12 else[1])
                self.turn_rows.append(dict(tick=tick,initial_facing=facing,actual_clock=c.float_at(O+0x78),actual_facing=signed(c.read(FP+0x44)),event_before=before,finish_count=len(finishes)))

    def test_06_real_dash_run_threshold_overwrites_aliased_and_poisoned_old_poses(self):
        old=decode_tracks(self.binding('DASH')['binary'],26);run=decode_tracks(self.binding('RUN')['binary'],26)
        for facing in(-1,1):
            for poison in(False,True):
                for frame,stick in((15.,80),(15.99,80),(16.,49),(16.,50),(16.5,80),(16.999,80),(17.,80)):
                    c=ordinary(self,'RUN',facing);c.write(FP+0x24,0xF);c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1);requests=[]
                    for i in range(25):
                        for off,v in zip(TRS,unpack_pose(old[i].sample(frame))):c.float_at(NODES+i*0x100+off,999.+i if poison else v)
                    def status(cpu):
                        self.assertEqual((cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(0x10,0,float_word(1.),0));load(self,cpu);requests.append(1)
                    c.traps[0x800E6F24]=status;c.run(0x8013EF2C,a0=O,limit=160000);expected=16<=frame<17 and stick>=50;self.assertEqual(bool(requests),expected)
                    if expected:
                        self.assertEqual(c.read(FP+0x24),0x10);self.assertEqual(c.float_at(O+0x78),0.);self.assertEqual(c.float_at(FP+0x60),75.)
                        for i in range(25):self.assertLess(max(abs(c.float_at(NODES+i*0x100+off)-v)for off,v in zip(TRS,unpack_pose(run[i].sample(0)))),1e-5)
                    self.transition_rows.append(dict(facing=facing,poison_old_pose=poison,frame=frame,stick_forward=stick,actual_transition=bool(requests),native_clock=c.float_at(O+0x78)))


if __name__=='__main__':
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the coordinator existing heavy lease')
    parser=argparse.ArgumentParser();parser.add_argument('--rom',type=Path,required=True);parser.add_argument('--symbols',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    CONFIG,rest=parser.parse_known_args();SubZeroMotionsCompiledTests.__unittest_skip__=False
    output=CONFIG.output or CONFIG.rom.parent/'motions-runtime.json'
    if output.exists():raise FileExistsError('Preserve earlier native movement receipts; use a fresh --output')
    result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result
    output.write_text(json.dumps(dict(pass_all=result.wasSuccessful(),checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        rom_sha256=hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        actual_native_run_rows=getattr(SubZeroMotionsCompiledTests,'rows',[]),native_clock_rows=getattr(SubZeroMotionsCompiledTests,'clock_rows',[]),
        walk_world_rows=getattr(SubZeroMotionsCompiledTests,'walk_world_rows',[]),
        bindings=getattr(SubZeroMotionsCompiledTests,'binding_rows',[]),walk_phase_rows=getattr(SubZeroMotionsCompiledTests,'phase_rows',[]),
        turn_rows=getattr(SubZeroMotionsCompiledTests,'turn_rows',[]),transition_rows=getattr(SubZeroMotionsCompiledTests,'transition_rows',[]),
        explicit_boundaries=['actual DObj/FTParts/AObj construction from captured descriptors','resource selection/relocation and earlier status cleanup',
            'FTParts graphics-cache refresh, with actual nonzero native joint-point API affine checks','terrain/blast-zone work after actual native position stores',
            'single actual root script clock witness; full25-node initial loads and complete Run are checked separately'],
        optional_size_non_linear_running_speed_and_existing_slip_reported=True,source_curves_changed=False,live_gameplay_verified=False),indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful()else 1)
