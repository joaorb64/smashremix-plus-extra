"""Captured51-clip native load/clock/hidden-root/phase/landing execution gates.

Only status resource selection/earlier unrelated cleanup, GC/FTParts/XObj
allocation, graphics-cache refresh, particle rendering and sound IO are service
boundaries. All25 actual body scripts, original cubic roots, common setters,
native Euler/TRS player, hidden topology and original movement events execute.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_attacks_runtime as attacks
import test_scorpion_special_runtime as special
from scripts.scorpion.probe_air_native import AirRom
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.motion_data import MOTIONS
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.air_layout import split_body
from scripts.scorpion.audit_specials import matrix,transform,joint_cloud
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import chain,target
from blitz_mips import signed

CONFIG=None
O,FP,TOP,ATTR=special.O,special.FP,special.TOP,special.ATTR
NODES,PARTS,AOBJS,SCRIPTS,ARRAY,COMMON,DESC=0x81008000,0x8100C000,0x81100000,0x81200000,0x81210000,0x81220000,0x81221000
HIDDEN,PARAM,MOTION,HNODE,HPART,XOBJ=0x81224000,0x81225000,0x81230000,0x8100F000,0x8100F400,0x8100F800
PART_MAIN,PART_MODEL=0x81400000,0x81410000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


class MotionRom(AirRom):
    @staticmethod
    def offset(address):
        # Same verified resident image mapping as the native heap witness;
        # writes still require explicit fixture allocations/mutable cells.
        if 0x80000400<=address<0x80050000:return address-0x7FFFF400
        if 0x8000BAA0<=address<0x8000BB4C:return address-0x7FFFF400
        # Resident gcRemoveMObjAll: retained jump events reset material lists.
        # Run the real bounded walk (including its NULL-list path), not a trap.
        if 0x800091F4<=address<0x8000926C:return address-0x7FFFF400
        # lbCommonAddMObjForFighterPartsDObj lives in ovl0. Falling through
        # to the fighter-overlay delta reads a different instruction stream.
        if 0x800C8CB8<=address<0x800C8DB4:return address-0x80084620
        return AirRom.offset(address)


def snapshot(c):return c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
def restore(c,s):c.r[:],c.f[:],c.hi,c.lo,c.condition=s


class NativeAirChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        attacks.CONFIG=SimpleNamespace(capture=CONFIG.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(cls);cls.rom=MotionRom(cls.capture/'ssb64asm_extra.z64')
        if not cls.manifest.get('own_air_motions'):raise ValueError('Fresh51-clip air capture required')
        cls.proof=json.loads((cls.package/'air-source.json').read_text(encoding='utf-8'));cls.author=json_record(cls.proof,'authoring');cls.reference={r['action']:r for r in cls.author['measured_native_routes']};cls.audit=json_record(cls.proof,'audit');cls.root_oracle={(r['slot'],r['frame'],r['initial_facing']):r for r in json_record(cls.proof,'native_phase')['root_rows']};cls.motion=bytes(cls.table[cls.rom.word(cls.struct+4)].extract('data'));cls.binding_rows=[];cls.clock_rows=[];cls.root_rows=[];cls.phase_rows=[];cls.seam_rows=[];cls.boundaries=[]

    def label(self,name,scope='ScorpionSpecial'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)

    def slot(self,action):
        if action in(0xA,0x10):return'IDLE'if action==0xA else'RUN'
        for slot,row in AIR_MOTIONS.items():
            if action in row['actions']:return slot
        raise ValueError('Unexpected native status resource request: '+hex(action))

    def binding(self,slot,action=None):
        action=action if action is not None else AIR_MOTIONS[slot]['actions'][0]if slot in AIR_MOTIONS else MOTIONS[slot]['action'];record=[self.rom.word(0x80128DD8+action*20+i*4)for i in range(5)];index=record[0]>>22;params=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(params+index*12+i*4)for i in range(3)];binary=bytes(self.table[file].extract('data'));self.assertEqual(file,self.files['SCORPION_ANIM_'+slot]);self.assertEqual(binary,(self.package/'animations'/f'{slot}.bin').read_bytes())
        if slot in AIR_MOTIONS:
            native=self.reference[action];self.assertEqual((index,command,flags),(native['motion_index'],native['moveset'],AIR_MOTIONS[slot]['flags']));self.assertEqual(record[1:],native['callbacks'])
        else:self.assertEqual(flags,1)
        return dict(slot=slot,action=action,index=index,file=file,command=command,flags=flags,binary=binary,callbacks=record[1:])

    def tracks(self,slot):
        binary=(self.package/'animations'/f'{slot}.bin').read_bytes()
        if slot in self.proof['strict_hidden_body_hex']:return split_body(binary,bytes.fromhex(self.proof['strict_hidden_body_hex'][slot]),bytes.fromhex(self.author['original_hidden_roots'][slot]['original_span_hex']))
        return decode_tracks(binary,26)

    def relocate_modelparts(self,c):
        # The fixture's DMA boundary must resolve the captured resource chain,
        # not expose packed relocation words as native pointers when retained
        # jump events change fist variants. Only the actual model-part graph
        # is needed here; COMMON/DESC remains the actual25-node load fixture.
        main=bytearray(self.main);model=bytearray(self.model)
        internal=chain(self.main,self.profile['donor']['main']['table_head']);external=set(chain(self.main,self.profile['donor']['main']['resource_head']))
        for field in internal:
            destination=target(self.main,field);self.assertLess(destination,len(main));struct.pack_into('>I',main,field,PART_MAIN+destination)
        for field in chain(self.model,self.profile['donor']['character']['table_head']):
            destination=target(self.model,field);self.assertLess(destination,len(model));struct.pack_into('>I',model,field,PART_MODEL+destination)
        for variant in self.profile['visuals']['model_variants']:
            for key in('field','material_field','costume_animation_field','animation_field'):
                field=variant[key]
                if field in external:
                    destination=target(self.main,field);self.assertLess(destination,len(model));struct.pack_into('>I',main,field,PART_MODEL+destination)
                else:self.assertEqual(struct.unpack_from('>I',self.main,field)[0],0)
        field=self.attrs+0x328;self.assertIn(field,internal);container=target(self.main,field);self.assertEqual(container,self.profile['visuals']['model_parts_offset'])
        c.map(PART_MAIN,main);c.map(PART_MODEL,model);c.write(ATTR+0x328,PART_MAIN+container)

    def fixture(self,facing=1):
        self.assertEqual([self.rom.word(a)for a in(0x800091F4,0x8000920C,0x80009250,0x80009264,0x80009268)],[0x27BDFFD8,0x8C920080,0xADE00080,0x03E00008,0x27BD0028])
        self.assertEqual([self.rom.word(a)for a in(0x800C8CB8,0x800C8CBC,0x800C8DAC,0x800C8DB0)],[0x27BDFFC0,0xAFB40038,0x03E00008,0x27BD0040])
        c=attacks.ScorpionAttackRuntimeTests.fixture(self,0xA,facing=facing);special.ScorpionSpecialRuntimeTests.actor_size(self,c,1.);c.float_at(TOP+0x34,facing*math.pi/2);c.map(AOBJS,bytes(26*10*0x24));c.map(ARRAY,bytes(26*4));common=target(self.main,self.attrs+0x2D4);hidden=target(self.main,self.attrs+0x2D0);c.map(COMMON,self.main[common:common+64]);c.write(COMMON,DESC);c.map(DESC,bytes(26*44));c.map(HIDDEN,self.main[hidden:hidden+0x100]);c.map(PARAM,bytes(12));c.map(MOTION,self.motion);c.write(ATTR+0x2D4,COMMON);c.write(ATTR+0x2D0,HIDDEN);c.map(0x80130100,self.rom.block(0x80130100,0x74));c.write(FP+0xE,1,1);c.write(FP+0x198,1);c.write(FP+0x14C,0);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.);c.write(FP+0xA0C,0)
        for i in range(30):c.write(FP+0x8E8+i*4,0)
        c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,NODES);c.write(TOP+0x74,0xFF7FFFFF);c.write(TOP+0x6C,0);c.float_at(TOP+0x78,1.);c.write(DESC+25*44,0x12);children={}
        for j in self.profile['joints'][:25]:children.setdefault(j['parent'],[]).append(j['index'])
        for i,j in enumerate(self.profile['joints'][:25]):
            node=NODES+i*0x100;first=AOBJS+i*10*0x24;cache=PARTS+i*0x40;parent=j['parent'];siblings=children[parent];p=siblings.index(i);c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x14,TOP if parent is None else NODES+parent*0x100);c.write(node+0xC,NODES+siblings[p-1]*0x100 if p else 0);c.write(node+8,NODES+siblings[p+1]*0x100 if p+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0);c.write(node+0x6C,first);c.write(node+0x84,cache);c.float_at(node+0x78,1.);c.write(cache+0xD,i+4,1);c.write(DESC+i*44,i%18);b=j['bind_local']
            for off,value in zip(range(8,44,4),(*b['translation'],*b['rotation_radians'],*b['scale'])):c.float_at(DESC+i*44+off,value)
        for i in range(26):
            for t in range(10):a=AOBJS+(i*10+t)*0x24;c.write(a,a+0x24 if t<9 else 0);c.write(a+4,t+1,1)
        self.relocate_modelparts(c)
        # Actual ftManagerMakeFighter sets a0=1000 for gcMakeGObjSPAfter;
        # preserve the real actor kind used by the native Costumes branch.
        self.assertEqual([self.rom.word(a)for a in(0x800D7F64,0x800D7F68,0x800D7F6C,0x800D7F70,0x800D7F74)],[0x240403E8,0x00002825,0x24060003,0x0C00265A,0x3C078000]);c.write(O,0x3E8)
        image_index=self.labels['Costumes.check_for_custom_costume_.image_index'];self.assertEqual(self.labels['Costumes.check_for_custom_costume_.special_part_index'],image_index+2);self.assertEqual(self.rom.word(image_index),0x0000FFFF);c.map(image_index,self.rom.block(image_index,4))
        self.assertEqual([self.rom.word(a)for a in(0x800090DC,0x800090E8,0x800090EC,0x800091EC,0x800091F0)],[0x27BDFFE8,0x0C001FB7,0xAFA5001C,0x03E00008,0])
        c.topology_events=[];c.graphics_requests=[];c.status_requests=[];c.material_allocations=[]
        # Construct bounded free pools at the GC setup boundary. The real
        # Get/PutAObj and Get/PutMObj routines then execute, including their
        # actual free-head/count globals; none may read uninitialized BSS as
        # ROM. The260 provided body/root AObjs are already allocated.
        self.assertEqual([self.rom.word(a)for a in(0x80007E08,0x80007E1C,0x80007E58,0x80007EB4,0x80007EC0,0x80007EE0,0x80007EF4,0x80007F30,0x80007F5C,0x80007F68)],[0x24C66A20,0x24040024,0x24A56A24,0x24426A20,0x24636A24,0x24C66A28,0x240400A8,0x24A56A2C,0x24426A28,0x24636A2C])
        for address,count,stride in((0x81500000,64,0xA8),(0x81510000,512,0x24)):
            data=bytearray(count*stride)
            for i in range(count-1):struct.pack_into('>I',data,i*stride,address+(i+1)*stride)
            c.map(address,data)
        c.map(0x80046A20,struct.pack('>4I',0x81510000,260,0x81500000,0))
        ordinary=c.ordinary
        def observe_material(pc):
            if pc==0x800090DC:
                self.assertEqual(c.r[31],0x800C8D0C);self.assertIn(c.r[4],[NODES+i*0x100 for i in range(25)]);self.assertEqual(c.read(c.r[4]+4),O);self.assertGreaterEqual(c.r[5],PART_MODEL);self.assertLessEqual(c.r[5]+0x78,PART_MODEL+len(self.model));self.assertLess(c.read(0x80046A2C),64);c.material_allocations.append(dict(address=c.read(0x80046A28),source=c.r[5],dobj=c.r[4],native_return=c.r[31]))
            if pc in(0x80007E04,0x80007EDC):self.assertNotEqual(c.read(0x80046A20 if pc==0x80007E04 else 0x80046A28),0,'Bounded initialized GC pool exhausted')
            return ordinary(pc)
        c.ordinary=observe_material
        def allocate(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5]),(O,0));cpu.map(HNODE,bytes(0x100));cpu.write(HNODE+4,O);cpu.write(HNODE+0xC,TOP);cpu.write(TOP+8,HNODE);cpu.write(HNODE+0x14,1);cpu.write(HNODE+0x74,0xFF7FFFFF);cpu.float_at(HNODE+0x78,1.);cpu.r[2]=HNODE;cpu.topology_events.append(('create',HNODE))
            # Real GC DObj constructor defaults, as independently established
            # by v8. TransN reset does not initialize its scale channels.
            for off in(0x40,0x44,0x48):cpu.float_at(HNODE+off,1.)
        def xobj(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5],cpu.r[6]),(HNODE,0x4B,cpu.read(FP+0x149,1)));cpu.write(HNODE+0x58,XOBJ);cpu.write(XOBJ+4,0x4B,1);cpu.r[2]=XOBJ;cpu.topology_events.append(('matrix4B',HNODE))
        c.traps[0x800092D0]=allocate;c.traps[0x800D7604]=lambda cpu:cpu.r.__setitem__(2,HPART);c.traps[0x800D767C]=lambda cpu:cpu.topology_events.append(('free_parts',cpu.r[4]));c.traps[0x8000948C]=lambda cpu:cpu.topology_events.append(('eject',cpu.r[4]));c.traps[0x80008CC0]=xobj;c.traps[0x800EB648]=lambda cpu:None
        # Explicit noncontact graphics service. Unlike flag/root/parser code,
        # particle object/IO creation is not a fighter animation boundary.
        def graphic(cpu):self.assertEqual(cpu.r[4],O);cpu.graphics_requests.append(dict(status=cpu.read(FP+0x24),clock=cpu.float_at(O+0x78),effect=cpu.r[5],joint=cpu.r[6]));cpu.r[2]=0
        c.traps[0x800EABDC]=graphic;c.traps[0x800F3794]=lambda cpu:cpu.r.__setitem__(2,0)
        def status(cpu):
            action=cpu.r[5];slot=self.slot(action);speed=special.word_float(cpu.r[7]);start=special.word_float(cpu.r[6]);preserve=cpu.read(cpu.r[29]+0x10);cpu.status_requests.append(dict(action=action,slot=slot,start=start,speed=speed,preserve=preserve));self.load(cpu,slot,action=action,speed=speed,start=start)
        c.traps[0x800E6F24]=status;return c

    def load(self,c,slot,*,action=None,speed=1.,start=0.):
        native=self.binding(slot,action);binary=native['binary'];saved=snapshot(c)
        try:
            c.map(SCRIPTS,binary)
            for i in range(26):c.write(ARRAY+i*4,SCRIPTS+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
            c.write(FP+0x9CC,ARRAY);c.write(FP+0x28,native['index']);c.write(PARAM+8,native['flags']);c.r[29]-=0x100;c.r[17]=FP;c.r[16]=O;c.r[11]=native['action'];self.assertEqual(c.rom.word(0x800E6F9C),0xAE2B0024);c.ordinary(0x800E6F9C);c.run(0x800E7178,stop_at=0x800E719C);c.write(c.r[29]+0x24,PARAM);c.run(0x800E75A8,stop_at=0x800E766C,limit=120000)
            if native['flags']&0xC0000000:c.write(HNODE+0x6C,AOBJS+25*10*0x24)
            # The ordinary/XRotN BGEZL skips 7844 and converges at7848;
            # TransN executes the complete real detachment before that point.
            # Stopping at7844 instead runs unrelated callback-table work on
            # the taken branch with an intentionally absent loader-stack+80.
            self.assertEqual([c.rom.word(a)for a in(0x800E7810,0x800E7814,0x800E7844,0x800E7848)],[0x0543000D,0x8E2E0190,0x8E2E0190,0x30820001])
            # Keep the selector's native s0 loop state. The speed call gets
            # its GObj from stack+90, not s0.
            c.r[17]=FP;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.float_at(c.r[29]+0x98,start);c.float_at(c.r[29]+0x9C,speed);c.run(0x800E766C,stop_at=0x800E7848,limit=180000)
            c.write(FP+0x86C,0 if native['command']==0x80000000 else MOTION+native['command']);c.float_at(FP+0x868,speed);c.run(0x800E0830,a0=O,limit=180000);c.air_slot=slot
        finally:restore(c,saved)

    def advance(self,c):c.run(0x800E0830,a0=O,limit=180000)

    def world(self,c,with_top=True):
        body=[]
        for i,j in enumerate(self.profile['joints'][:25]):
            local=matrix(tuple(c.float_at(NODES+i*0x100+off)for off in TRS));body.append(local if j['parent']is None else body[j['parent']]@local)
        hidden=matrix(tuple(c.float_at(HNODE+off)for off in TRS))if c.read(FP+0x198)&0x80000000 else np.eye(4);top=matrix(tuple(c.float_at(TOP+off)for off in TRS))if with_top else np.eye(4);return[top@hidden@m for m in body]

    def test_01_actual11_common_parameter_files_flags_and_callbacks(self):
        for slot,row in AIR_MOTIONS.items():
            for action in row['actions']:
                native=self.binding(slot,action);self.binding_rows.append({k:v for k,v in native.items()if k!='binary'})
        self.assertEqual(len(self.binding_rows),11)

    def test_02_all10_native_full_body_load_and_hidden_topology(self):
        for slot,row in AIR_MOTIONS.items():
            c=self.fixture();self.load(c,slot);tracks=self.tracks(slot)
            for i in range(25):self.assertLess(max(abs(c.float_at(NODES+i*0x100+off)-v)for off,v in zip(TRS,unpack_pose(tracks[i].sample(0)))),1e-5,(slot,i))
            if row['root']=='TransN':self.assertEqual((c.read(FP+0x8EC),c.read(NODES+0x14),c.read(HNODE+0x10)),(HNODE,TOP,0))
            elif row['root']=='XRotN':self.assertEqual((c.read(FP+0x8F0),c.read(NODES+0x14),c.read(HNODE+0x10)),(HNODE,HNODE,NODES));self.assertIn(('matrix4B',HNODE),c.topology_events)
            else:self.assertEqual(c.read(NODES+0x14),TOP)

    def test_03_all10_real_body_script_clocks_and_original_loops(self):
        for slot,row in AIR_MOTIONS.items():
            c=self.fixture();self.load(c,slot);tracks=self.tracks(slot)
            for tick in range(row['duration']+1):
                if tick:self.advance(c)
                self.assertEqual(c.float_at(O+0x78),float(tick if tick<row['duration']else 0),(slot,tick))
                for i in range(25):self.assertLess(max(abs(c.float_at(NODES+i*0x100+off)-v)for off,v in zip(TRS,unpack_pose(tracks[i].sample(tick)))),.0001,(slot,tick,i))
                if row['root']:
                    actual=tuple(c.float_at(HNODE+off)for off in TRS);expected=self.root_oracle[slot,tick,1]['actual_root_trs'];error=max(abs(a-b)for a,b in zip(actual,expected));self.assertLess(error,.003,(slot,tick,actual,expected));self.root_rows.append(dict(slot=slot,frame=tick,actual_root_trs=actual,original_native_v8_root_trs=expected,maximum_native_root_error=error,actual_engine_joint=1 if row['root']=='TransN'else 2,body_parent=c.read(NODES+0x14)))
                self.clock_rows.append(dict(slot=slot,frame=tick,actual_clock=c.float_at(O+0x78),native_full_body_count=25))

    def test_04_private_four_updates_actual_squat_clock_and_setair_byte(self):
        for action,setter in((0x14,0x8013F408),(0x15,0x8013F42C)):
            c=self.fixture();c.write(FP+0x1C2,40,1);c.write(FP+0x1C3,70,1);c.write(FP+0x14A,0x5A,1);c.write(FP+0x14B,0xD3,1);c.r[5]=1;c.run(setter,a0=O,limit=200000);self.assertEqual(c.float_at(FP+0xB1C),0.)
            for tick in range(1,5):
                self.advance(c);before=c.float_at(O+0x78);c.run(0x8013F2A0,a0=O,limit=200000);self.assertEqual(c.read(FP+0x24),action if tick<4 else 0x16);self.phase_rows.append(dict(group='squat',action=action,update=tick,source_clock_before=before,actual_status=c.read(FP+0x24),clock_after=c.float_at(O+0x78)))
            self.assertEqual(c.read(FP+0x148,1),1);self.assertEqual((c.read(FP+0x149,1),c.read(FP+0x14A,1),c.read(FP+0x14B,1)),(0,0x5A,0xD3));self.assertEqual(c.float_at(O+0x78),0.)

    def test_05_native_jump_completion_selects_correct_fall_and_ejects_root2(self):
        for slot in('JUMP_F','JUMP_B','AIR_JUMP_F','AIR_JUMP_B'):
            c=self.fixture();c.write(FP+0x14C,1);air=slot.startswith('AIR_');c.write(FP+0x148,2 if air else 1,1);self.load(c,slot);duration=AIR_MOTIONS[slot]['duration'];callback=0x8013FB00 if air else 0x800D94E8
            for tick in range(1,duration+1):self.advance(c);c.run(callback,a0=O,limit=200000);self.assertEqual(c.read(FP+0x24),AIR_MOTIONS[slot]['actions'][0]if tick<duration else 0x1B if air else 0x1A)
            self.assertEqual(c.read(FP+0x8F0),0);self.assertEqual(c.read(NODES+0x14),TOP);self.phase_rows.append(dict(group='jump_completion',slot=slot,new_status=c.read(FP+0x24),root2_ejected=c.read(FP+0x8F0)==0))

    def test_06_real_runturn19_and28_opposite_top_yaw_fullbody_seam(self):
        clouds={i:joint_cloud(self.model,self.profile,i)for i in(1,2,4,5,6,7,8,10,11,12,16,17,19,21,22,24)}
        for facing in(-1,1):
            c=self.fixture(facing);c.run(0x8013F208,a0=O,limit=200000);before=None
            for tick in range(1,29):
                self.advance(c)
                if tick==28:before=self.world(c)
                c.run(0x8013F170,a0=O,limit=200000);self.assertEqual(signed(c.read(FP+0x44)),facing if tick<19 else-facing)
                if tick<28:self.assertAlmostEqual(c.float_at(TOP+0x34),facing*math.pi/2,delta=1e-6)
            self.assertEqual(c.read(FP+0x24),0x10);self.assertEqual(c.float_at(FP+0x60),75.);self.assertEqual(c.read(FP+0x8EC),0);after=self.world(c);delta=max(float(np.linalg.norm(transform(q,before[i])-transform(q,after[i]),axis=1).max())for i,q in clouds.items());limit=next(r['native_vertex_delta_native']for r in self.audit['composed_pose_joins']if r['name']=='RunTurn_terminal_body_pi_to_RUN0_opposite_TopN')*self.size+.03;self.assertLessEqual(delta,limit);self.seam_rows.append(dict(facing=facing,actual_native_fullbody_vertex_delta=delta,measured_source_native_join_bound=limit,new_yaw=c.float_at(TOP+0x34)))

    def test_07_actual_landing_initializers_half_rate_ground_byte_and_terminal_wait(self):
        for heavy in(False,True):
            c=self.fixture();c.write(FP+0x14C,1);c.write(FP+0x148,2,1);c.write(FP+0x14A,0x5A,1);c.write(FP+0x14B,0xD3,1);self.load(c,'AIR_JUMP_B');c.write(FP+0x18C,0x80000 if heavy else 0);c.float_at(FP+0x4C,-101. if heavy else-1.);c.run(0x80142D9C,a0=O,limit=200000);self.assertEqual(c.read(FP+0x24),0x20 if heavy else 0x1F);self.assertEqual(c.read(FP+0x14C),0);self.assertEqual(c.read(FP+0x148,1),0);self.assertEqual((c.read(FP+0x14A,1),c.read(FP+0x14B,1)),(0x5A,0xD3));self.assertEqual(c.read(FP+0xB18),1);rate=.5 if heavy else 1.;self.assertEqual(c.float_at(TOP+0x78),rate);self.assertEqual(c.read(FP+0x8F0),0)
            for tick in range(1,(22 if heavy else 11)+1):self.advance(c);clock=c.float_at(O+0x78);c.run(0x800D94C4,a0=O,limit=200000);self.assertEqual(c.read(FP+0x24),(0x20 if heavy else 0x1F)if tick<(22 if heavy else 11)else 0xA);self.phase_rows.append(dict(group='landing',heavy=heavy,game_tick=tick,animation_clock=clock,rate=rate,status_after=c.read(FP+0x24)))

    def test_08_stale_owned_special_callbacks_preserve_actual_new_movement_fp(self):
        for slot in AIR_MOTIONS:
            c=self.fixture();self.load(c,slot);before=bytes(c.read(FP+i,1)for i in range(0xC00))
            for scope,name in(('ScorpionSpear','main_'),('ScorpionSpecial','usp_main_'),('ScorpionSpecial','dsp_main_'),('ScorpionAttacks','inactive_main_')):c.run(self.label(name,scope),a0=O);self.assertEqual(bytes(c.read(FP+i,1)for i in range(0xC00)),before,(slot,name))


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Keep first captured failures/results')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NativeAirChecks));record=dict(pass_all=result.wasSuccessful(),checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),bindings=getattr(NativeAirChecks,'binding_rows',[]),clock_rows=getattr(NativeAirChecks,'clock_rows',[]),root_rows=getattr(NativeAirChecks,'root_rows',[]),phase_rows=getattr(NativeAirChecks,'phase_rows',[]),seam_rows=getattr(NativeAirChecks,'seam_rows',[]),explicit_boundaries=['status resource selection/earlier unrelated cleanup','DObj/AObj/FTParts/XObj allocation','graphics transform-cache refresh','particle graphics constructor and sound IO','terrain/map not exercised here; nominal common-air position trace is separate'],live_gameplay_verified=False);CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if result.wasSuccessful()else 1)


if __name__=='__main__':main()
