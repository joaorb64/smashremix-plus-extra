"""Own captured53-clip air bindings, full native bodies, roots and transitions.

Allocation/relocation, earlier unrelated cleanup and graphics cache are declared
services. All selected bytes come from this capture's actual injected files.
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

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests import test_drmundo_recovery_runtime as native
from tests import test_drmundo_dash_runtime as dash
from tests.blitz_mips import float_word,word_float,signed
from scripts.drmundo.probe_air_native import AirRom,HNODE,HPART,XOBJ,AOBJS,PARAM,MOTION
from scripts.drmundo.probe_air_world import body_actor,load_body,actual_body,NODES,BODY_SCRIPT,ARRAY,TRS
from scripts.drmundo.air_stage import outer_guard
from scripts.drmundo.air_data import SLOTS
from scripts.drmundo.air_layout import split_body
from scripts.drmundo.native_recovery import local
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import chain,target
import model_files as MF

CONFIG=None
O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
PART_MAIN,PART_MODEL=0x81400000,0x81410000


class FullAirRom(AirRom):
    @staticmethod
    def offset(address):
        # Actual boot-loaded resident image; mutable GC heads below are
        # initialized separately and writes still require explicit mappings.
        if 0x80000400<=address<0x80050000:return address-0x7FFFF400
        if 0x800C8CB8<=address<0x800C8DB4:return address-0x80084620
        return AirRom.offset(address)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def snapshot(c):return c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
def restore(c,saved):c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


@unittest.skipUnless(CONFIG,'Requires a matching own53-clip --rom and --symbols capture')
class MundoAirCompiledTests(unittest.TestCase):
    fixture=dash.MundoDashCompiledTests.fixture
    actor_size=dash.MundoDashCompiledTests.actor_size
    label=native.MundoRecoveryCompiledTests.label
    old=native.MundoRecoveryCompiledTests.old
    record=native.MundoRecoveryCompiledTests.record
    script=native.MundoRecoveryCompiledTests.script

    @classmethod
    def setUpClass(cls):
        native.CONFIG=dash.CONFIG=CONFIG;dash.MundoDashCompiledTests.setUpClass.__func__(cls);cls.rom=FullAirRom(CONFIG.rom)
        if not cls.manifest.get('own_air_motions'):raise AssertionError('Requires newly installed own53-clip air capture')
        cls.evidence=outer_guard(cls.package,cls.manifest);cls.air=cls.manifest['air_authoring'];cls.ref=cls.evidence['reference'];cls.phase=cls.evidence['phase'];cls.struct=cls.labels['Character.DRMUNDO_character_struct']
        from SSB import N64,SSBtbl
        cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.motion=bytes(cls.table[cls.rom.word(cls.struct+4)].extract('data'));cls.files={n:int(v,16)for n,v in re.findall(r'constant DRMUNDO_ANIM_([A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(CONFIG.rom.parent/'File.asm').read_text(encoding='utf-8'))}
        cls.root_oracle={(r['slot'],r['tick'],r['initial_facing']):r for r in cls.phase['root_rows']};cls.binding_rows=[];cls.load_rows=[];cls.clock_rows=[];cls.root_rows=[];cls.phase_rows=[];cls.seam_rows=[];cls.material_rows=[];cls.root_allocation_rows=[];cls.model=(cls.package/'character.bin').read_bytes()
        fighter=MF.load(cls.package/'main.bin',cls.package/'character.bin',main_int_head=cls.profile['donor']['main']['table_head'],main_ext_head=cls.profile['donor']['main']['resource_head'],char_int_head=cls.profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=5295:raise AssertionError('Actual5295 selected-body faces required')
        clouds={}
        for tri in geometry.tris:
            for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        cls.clouds={i:np.asarray(sorted(points),float)for i,points in clouds.items()}
        model_fields=set(chain(cls.model,cls.profile['donor']['character']['table_head']));start=cls.profile['descriptor']['high_offset'];stride=cls.profile['descriptor']['stride_bytes'];cls.selected_displays={i:PART_MODEL+target(cls.model,start+i*stride+4)if start+i*stride+4 in model_fields else 0 for i in range(25)}
        for variant in cls.profile['visuals']['model_variants']:
            joint=variant['joint'];expected=cls.selected_displays[joint]-PART_MODEL
            if target(cls.main,variant['field'])!=expected or int.from_bytes(cls.main[variant['field']+16:variant['field']+20],'big')!=0:raise AssertionError('Inherited model-part variant selects/hides a different classic surface: '+str(variant))

    def relocate_parts(self,c):
        main=bytearray(self.main);model=bytearray(self.model);internal=chain(self.main,self.profile['donor']['main']['table_head']);external=set(chain(self.main,self.profile['donor']['main']['resource_head']))
        for field in internal:
            destination=target(self.main,field);self.assertLess(destination,len(main));struct.pack_into('>I',main,field,PART_MAIN+destination)
        for field in chain(self.model,self.profile['donor']['character']['table_head']):
            destination=target(self.model,field);self.assertLess(destination,len(model));struct.pack_into('>I',model,field,PART_MODEL+destination)
        for variant in self.profile['visuals']['model_variants']:
            for key in('field','material_field','costume_animation_field','animation_field'):
                field=variant[key]
                if field in external:
                    destination=target(self.main,field);self.assertLess(destination,len(model));struct.pack_into('>I',main,field,PART_MODEL+destination)
                else:self.assertEqual(int.from_bytes(self.main[field:field+4],'big'),0)
        field=self.attrs+0x328;self.assertIn(field,internal);container=target(self.main,field);self.assertEqual(container,self.profile['visuals']['model_parts_offset']);c.map(PART_MAIN,main);c.map(PART_MODEL,model);c.write(ATTR+0x328,PART_MAIN+container)
        # Actual fighter constructor kind and Costumes hook bookkeeping.
        self.assertEqual([self.rom.word(a)for a in(0x800D7F64,0x800D7F68,0x800D7F6C,0x800D7F70,0x800D7F74)],[0x240403E8,0x00002825,0x24060003,0x0C00265A,0x3C078000]);c.write(O,0x3E8)
        scratch=self.labels['Costumes.check_for_custom_costume_.image_index'];self.assertEqual(self.labels['Costumes.check_for_custom_costume_.special_part_index'],scratch+2);self.assertEqual(self.rom.word(scratch),0x0000FFFF);c.map(scratch,self.rom.block(scratch,4))
        self.assertEqual([self.rom.word(a)for a in(0x80007E08,0x80007E1C,0x80007E58,0x80007EB4,0x80007EC0,0x80007EE0,0x80007EF4,0x80007F30,0x80007F5C,0x80007F68)],[0x24C66A20,0x24040024,0x24A56A24,0x24426A20,0x24636A24,0x24C66A28,0x240400A8,0x24A56A2C,0x24426A28,0x24636A2C])
        for address,count,stride in((0x81500000,64,0xA8),(0x81510000,512,0x24)):
            pool=bytearray(count*stride)
            for i in range(count-1):struct.pack_into('>I',pool,i*stride,address+(i+1)*stride)
            c.map(address,pool)
        c.map(0x80046A20,struct.pack('>4I',0x81510000,260,0x81500000,0));ordinary=c.ordinary
        def observe(pc):
            if pc==0x800E8C70:self.material_rows.append(dict(event='actual_native_SetModelPartID',action=c.read(FP+0x24),clock=c.float_at(O+0x78),engine_joint=c.r[5],variant=signed(c.r[6])))
            if pc==0x800090DC:
                self.assertEqual(c.r[31],0x800C8D0C);self.assertIn(c.r[4],[NODES+i*0x100 for i in range(25)]);self.assertGreaterEqual(c.r[5],PART_MODEL);self.assertLessEqual(c.r[5]+0x78,PART_MODEL+len(self.model));self.material_rows.append(dict(event='actual_native_MObj_allocation',engine_joint=4+(c.r[4]-NODES)//0x100,captured_model_source_offset=c.r[5]-PART_MODEL))
            if pc in(0x80007E04,0x80007EDC):self.assertNotEqual(c.read(0x80046A20 if pc==0x80007E04 else 0x80046A28),0,'Bounded actual GC pool exhausted')
            return ordinary(pc)
        c.ordinary=observe
        for i,display in self.selected_displays.items():c.write(NODES+i*0x100+0x50,display)

    def binding(self,slot,action=None):
        action=self.air['motion_tuning'][slot]['native_actions'][0]if action is None and slot in SLOTS else 0x10 if slot=='RUN'else 0xA if action is None else action
        words=[self.rom.word(self.record(action)+i*4)for i in range(5)];index=words[0]>>22;array=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(array+index*12+i*4)for i in range(3)];binary=bytes(self.table[file].extract('data'))
        self.assertEqual(file,self.files[slot]);self.assertEqual(binary,(self.package/'animations'/f'{slot}.bin').read_bytes());self.assertEqual((self.table[file].tbl,self.table[file].res),(0,None))
        if slot in SLOTS:
            original=self.ref['routes']['SHIELD_JUMP_SQUAT']if action==0x15 else self.ref['routes'][slot];self.assertEqual(action,original['action']);self.assertEqual((index,command,flags),(original['index'],original['command'],original['flags']|1));self.assertEqual(words[1:],original['callbacks']);self.assertEqual(hashlib.sha256(binary).hexdigest(),self.air['actions'][slot]['sha256'])
        else:self.assertEqual(flags,1)
        return dict(slot=slot,action=action,index=index,file=file,command=command,flags=flags,binary=binary)

    def body_tracks(self,slot):
        binary=self.binding(slot)['binary']
        return split_body(slot,binary,bytes.fromhex(self.manifest['air_body_animation_hex'][slot]),self.ref)if slot in SLOTS else decode_tracks(binary,26)

    def actor(self,slot,facing=1,action=None):
        # Construct a full25 carrier-capable tree once at the explicit GC
        # boundary. Every requested initial pose then runs the actual native
        # selector/eject/add/reset/load path from this prior TransN state.
        row=self.ref['routes']['RUN_TURN'];binding=self.binding('RUN_TURN');c=body_actor(self,row,self.air['motion_tuning']['RUN_TURN'],binding['binary'],facing);load_body(self,c);c.air_slot='RUN_TURN';c.native_requests=[]
        # Native bit31 creates Root2 BEFORE bit30 ejects old TransN. Keep
        # two bounded DObj/FTParts/XObj/AObj slots distinct while both live.
        c.root_pool={HNODE:(HPART,XOBJ,AOBJS),0x81024000:(0x81024400,0x81024800,0x81205000)}
        for node,(parts,xobj,aobjs)in c.root_pool.items():
            if node==HNODE:continue
            c.map(parts,bytes(0x100));c.map(xobj,bytes(0x100));c.map(aobjs,bytes(10*0x24))
            for track in range(10):
                entry=aobjs+track*0x24;c.write(entry,entry+0x24 if track<9 else 0);c.write(entry+4,track+1,1)
        def allocate(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5]),(O,0));live={cpu.read(FP+0x8E8+engine*4)for engine in(1,2,3)}-{0};free=[node for node in cpu.root_pool if node not in live];self.assertTrue(free,'Bounded two-root constructor pool exhausted');node=free[0];cpu.map(node,bytes(0x100));cpu.write(node+4,O);cpu.write(node+0xC,TOP);cpu.write(TOP+8,node);cpu.write(node+0x14,1);cpu.write(node+0x74,0xFF7FFFFF);cpu.float_at(node+0x78,1.)
            for off in(0x40,0x44,0x48):cpu.float_at(node+off,1.)
            cpu.last_created_root=node;cpu.r[2]=node;cpu.root_events.append(('create',node));self.root_allocation_rows.append(dict(allocated=node,distinct_live_roots_before=sorted(live)))
        def parts(cpu):
            node=cpu.last_created_root;self.assertIn(node,{cpu.read(FP+0x8E8+engine*4)for engine in(1,2,3)});address=cpu.root_pool[node][0];cpu.map(address,bytes(0x80));cpu.r[2]=address
        def matrix(cpu):
            node=cpu.r[4];self.assertIn(node,cpu.root_pool);self.assertEqual((cpu.r[5],cpu.r[6]),(0x4B,cpu.read(FP+0x149,1)));address=cpu.root_pool[node][1];cpu.map(address,bytes(0x100));cpu.write(node+0x58,address);cpu.write(address+4,0x4B,1);cpu.r[2]=address;cpu.matrix_allocations.append(dict(node=node,kind=0x4B,constructor_argument=cpu.r[6]))
        c.traps[0x800092D0]=allocate;c.traps[0x800D7604]=parts;c.traps[0x80008CC0]=matrix
        def graphic(cpu):
            self.assertEqual(cpu.r[4],O);cpu.r[2]=0 # Noncontact graphics constructor/output only.
        c.traps[0x800EABDC]=graphic;c.map(MOTION,self.motion);self.relocate_parts(c)
        def status(cpu):
            action=cpu.r[5];slot=next((s for s in SLOTS if action in self.air['motion_tuning'][s]['native_actions']),None)
            if slot is None:slot={0x10:'RUN',0xA:'IDLE'}[action]
            start=word_float(cpu.r[6]);rate=word_float(cpu.r[7]);preserve=cpu.read(cpu.r[29]+0x10);self.assertEqual(cpu.r[4],O);cpu.native_requests.append(dict(action=action,slot=slot,start=start,rate=rate,preserve=preserve));self.load(cpu,slot,action,start,rate)
        c.traps[0x800E6F24]=status
        for i in range(25):
            for off in TRS:c.float_at(NODES+i*0x100+off,777.+i)
        self.load(c,slot,action)
        return c

    def selected_root(self,c):
        flags=c.read(FP+0x198);engine=2 if flags&0x80000000 else 1 if flags&0x40000000 else None
        if engine is None:return 0
        node=c.read(FP+0x8E8+engine*4);self.assertIn(node,c.root_pool);return node

    def load(self,c,slot,action=None,start=0.,rate=1.):
        binding=self.binding(slot,action);binary=binding['binary'];saved=snapshot(c)
        try:
            c.map(BODY_SCRIPT,binary)
            for i in range(26):c.write(ARRAY+i*4,BODY_SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
            c.write(FP+0x9CC,ARRAY);c.write(FP+0x28,binding['index']);c.write(PARAM+8,binding['flags']);c.r[29]-=0x100;c.r[17]=FP;c.r[11]=binding['action'];self.assertEqual(self.rom.word(0x800E6F9C),0xAE2B0024);c.ordinary(0x800E6F9C);c.run(0x800E7178,stop_at=0x800E719C)
            c.write(c.r[29]+0x24,PARAM);c.run(0x800E75A8,stop_at=0x800E766C,limit=200000)
            if binding['flags']&0xC0000000:
                root=self.selected_root(c);c.write(root+0x6C,c.root_pool[root][2])
            # Preserve the actual selector's S0; ordinary/Root2 BGEZL skips
            # 7844 and converges at7848. TransN performs real detachment.
            self.assertEqual([self.rom.word(a)for a in(0x800E7810,0x800E7848)],[0x0543000D,0x30820001]);c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.float_at(c.r[29]+0x98,start);c.float_at(c.r[29]+0x9C,rate);c.run(0x800E766C,stop_at=0x800E7848,limit=300000)
            if binding['flags']&0xC0000000:
                c.loaded_root_script=c.read(self.selected_root(c)+0x70);self.assertEqual(c.loaded_root_script,BODY_SCRIPT+(int.from_bytes(binary[:4],'big')&65535)*4)
            c.write(FP+0x86C,0 if binding['command']==0x80000000 else MOTION+binding['command']);c.float_at(FP+0x868,rate);c.run(0x800E0830,a0=O,limit=300000);c.air_slot=slot
        finally:restore(c,saved)

    def advance(self,c):c.run(0x800E0830,a0=O,limit=300000)

    def verify_pose(self,c,slot,tick):
        tracks=self.body_tracks(slot);maximum=max(abs(c.float_at(NODES+i*0x100+off)-v)for i in range(25)for off,v in zip(TRS,unpack_pose(tracks[i].sample(tick))))
        self.assertLessEqual(maximum,.0001,(slot,tick,'actual25 native body TRS'));self.clock_rows.append(dict(slot=slot,resource_tick=tick,native_clock=c.float_at(O+0x78),maximum_local_TRS_error=maximum))
        for i in self.clouds:
            self.assertEqual(c.read(NODES+i*0x100+0x50),self.selected_displays[i],(slot,tick,i,'Actual model-part event must retain selected classic DL/textures'))
            self.assertEqual(c.read(NODES+i*0x100+0x54,1)&6,0,(slot,tick,i,'Selected5295 surfaces must not become hidden or untextured'))
        if slot in('RUN_TURN','JUMP_B','AIR_JUMP_B'):
            expected=self.root_oracle[slot,int(tick),1]['actual_root_trs'];actual=[c.float_at(self.selected_root(c)+off)for off in TRS];error=max(abs(a-b)for a,b in zip(actual,expected));self.assertLessEqual(error,.003);self.root_rows.append(dict(slot=slot,tick=tick,actual_hidden_TRS=actual,maximum_error=error,actual_root_node=self.selected_root(c)))

    def world(self,c):
        body=actual_body(self,c);top=np.asarray(local(tuple(c.float_at(TOP+off)for off in TRS)));root=np.asarray(local(tuple(c.float_at(self.selected_root(c)+off)for off in TRS)))if c.read(FP+0x198)&0x80000000 else np.eye(4)
        return {i:points@(top@root@body[i])[:3,:3].T+(top@root@body[i])[:3,3]for i,points in self.clouds.items()}

    def test_01_actual_eleven_bindings_commands_callbacks_and_new_resources(self):
        self.assertEqual((len(self.manifest['animations']),len(self.manifest['generated_files'])+1),(60,265)if self.manifest.get('own_original_arrival')else(58,261)if self.manifest.get('own_menu_acting')else(54,255)if self.manifest.get('own_source_hud')else(54,253)if self.manifest.get('own_taunt')else(53,250))
        for slot in SLOTS:
            for action in self.air['motion_tuning'][slot]['native_actions']:
                b=self.binding(slot,action);self.binding_rows.append({k:v for k,v in b.items()if k!='binary'})
        self.assertEqual(len(self.binding_rows),11)

    def test_02_all22_native_initial_loads_poison_reset_and_actual_hidden_topology(self):
        for slot in SLOTS:
            for action in self.air['motion_tuning'][slot]['native_actions']:
                for facing in(-1,1):
                    c=self.actor(slot,facing,action);self.verify_pose(c,slot,0);hidden=self.ref['routes'][slot]['hidden_roots'];self.assertEqual(c.read(NODES+0x14),self.selected_root(c)if hidden and hidden[0]['engine_joint']==2 else TOP)
                    if hidden:self.assertEqual(c.loaded_root_script,BODY_SCRIPT+(int.from_bytes(self.binding(slot,action)['binary'][:4],'big')&65535)*4)
                    self.load_rows.append(dict(slot=slot,action=action,facing=facing,body_count=25,actual_parent=c.read(NODES+0x14),selected_root=self.selected_root(c)))
        self.assertEqual(len(self.load_rows),22)

    def test_03_complete247_native_body_and_original_hidden_clocks(self):
        for slot in SLOTS:
            c=self.actor(slot);row=self.air['motion_tuning'][slot]
            for tick in range(row['duration_ticks']+1):
                if tick:self.advance(c)
                self.verify_pose(c,slot,tick);self.assertEqual(c.float_at(O+0x78),float(tick if tick<row['duration_ticks']else 0),(slot,tick))
        self.assertTrue(any(r['event']=='actual_native_SetModelPartID'for r in self.material_rows),'Retained model-part commands must actually execute')
        if any(int.from_bytes(self.main[v['material_field']:v['material_field']+4],'big')for v in self.profile['visuals']['model_variants']):self.assertTrue(any(r['event']=='actual_native_MObj_allocation'for r in self.material_rows),'Referenced retained MObj source must execute its actual constructor')

    def test_04_shared_squat_four_private_updates_full_new_launch_and_jump_byte(self):
        for action,setter in((0x14,0x8013F408),(0x15,0x8013F42C)):
            c=self.actor('JUMP_SQUAT',action=action);c.write(FP+0x1C2,40,1);c.write(FP+0x1C3,70,1);c.write(FP+0x14A,0x5A,1);c.write(FP+0x14B,0xD3,1);c.r[5]=1;c.run(setter,a0=O,limit=300000)
            for update in range(1,5):
                self.advance(c);clock=c.float_at(O+0x78);c.run(0x8013F2A0,a0=O,limit=300000);self.assertEqual(c.read(FP+0x24),action if update<4 else 0x16);self.phase_rows.append(dict(group='squat',action=action,update=update,animation_clock_before=clock,status_after=c.read(FP+0x24)))
            self.assertEqual((c.read(FP+0x148,1),c.read(FP+0x14A,1),c.read(FP+0x14B,1)),(1,0x5A,0xD3));self.verify_pose(c,'JUMP_F',0)

    def test_05_four_jump_completions_load_actual_fall_and_eject_root2(self):
        for slot in('JUMP_F','JUMP_B','AIR_JUMP_F','AIR_JUMP_B'):
            c=self.actor(slot);air=slot.startswith('AIR_');c.write(FP+0x14C,int(air));c.write(FP+0x148,1 if air else 0,1);c.write(FP+0x14A,0x5A,1);c.write(FP+0x14B,0xD3,1);c.write(FP+0x1C2,40 if slot.endswith('_F')else-40,1);c.float_at(FP+0xB18,70.);c.write(FP+0xB20,1);c.write(FP+0xB24,0);c.r[5]=1;c.run(0x8013FD74 if air else 0x8013F880,a0=O,limit=300000)
            self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C),c.read(FP+0x148,1)),(self.ref['routes'][slot]['action'],1,c.read(ATTR+0x64)if air else 1));self.assertEqual((c.read(FP+0x14A,1),c.read(FP+0x14B,1)),(0x5A,0xD3));end=self.air['motion_tuning'][slot]['duration_ticks'];callback=self.ref['routes'][slot]['callbacks'][0]
            self.assertEqual(callback,0x8013FB00 if air else 0x800D94E8)
            for tick in range(1,end+1):
                self.advance(c)
                if tick==end:before=self.world(c)
                c.run(callback,a0=O,limit=300000);self.assertEqual(c.read(FP+0x24),self.ref['routes'][slot]['action']if tick<end else 0x1B if air else 0x1A)
            self.assertEqual(c.read(FP+0x8F0),0);self.assertEqual(c.read(NODES+0x14),TOP);self.verify_pose(c,'FALL_AERIAL'if air else'FALL',0);after=self.world(c);delta=max(float(np.linalg.norm(before[i]-after[i],axis=1).max())for i in before)
            name=slot+('_terminal_actual_skin_neutral_with_retained_root'if slot=='AIR_JUMP_B'else'_terminal_actual_mesh_neutral');join=next(r for r in self.evidence['geometry']['actual_skin_and_composed_mesh_joins']if r['name']==name);same_root_join=join['actual_packed_visible_vertex_delta_native']
            # AIR_B's near-zero audit join keeps H*T(-pivot) on BOTH sides.
            # Ejection removes it: compare that actual exit against the
            # separately audited, deliberately retained native2pi residual.
            accepted=self.evidence['geometry']['retained_native_root_terminal_residual']['actual_packed_vertex_native']if slot=='AIR_JUMP_B'else same_root_join
            self.assertEqual(join['unchanged_native_visible_seam_bound'],2.);self.assertLessEqual(delta,join['unchanged_native_visible_seam_bound']);self.assertLessEqual(delta,accepted+.03)
            self.phase_rows.append(dict(group='jump_completion',slot=slot,status=c.read(FP+0x24),root2_ejected=True,actual5295_world_seam_native=delta,accepted_same_root_join_native=same_root_join,accepted_actual_exit_boundary_native=accepted,unchanged_source_seam_bound_native=join['unchanged_native_visible_seam_bound']))

    def test_06_real_runturn19_facing_and28_full5295_mesh_handoff(self):
        for facing in(-1,1):
            c=self.actor('RUN_TURN',facing);c.run(0x8013F208,a0=O,limit=300000)
            for tick in range(1,29):
                self.advance(c)
                if tick==28:before=self.world(c)
                c.run(0x8013F170,a0=O,limit=300000);self.assertEqual(signed(c.read(FP+0x44)),facing if tick<19 else-facing)
            self.assertEqual(c.read(FP+0x24),0x10);self.assertEqual(c.read(FP+0x8EC),0);self.assertAlmostEqual(c.float_at(TOP+0x34),-facing*math.pi/2,delta=1e-6);after=self.world(c);delta=max(float(np.linalg.norm(before[i]-after[i],axis=1).max())for i in before)
            accepted=next(r['actual_packed_visible_vertex_delta_native']for r in self.evidence['geometry']['actual_skin_and_composed_mesh_joins']if r['name']==f'RunTurn28_pre_callback_TopN_vs_loaded_RUN0_facing{facing}');self.assertLessEqual(delta,accepted+.03);self.seam_rows.append(dict(facing=facing,actual5295_vertex_seam_native=delta,accepted_join_native=accepted,next_native_run_speed=c.float_at(FP+0x60)))

    def test_07_landing_setground_byte_heavy23_game_samples_and_real_idle_finish(self):
        for heavy in(False,True):
            c=self.actor('AIR_JUMP_B');c.write(FP+0x14C,1);c.write(FP+0x148,2,1);c.write(FP+0x14A,0x5A,1);c.write(FP+0x14B,0xD3,1);c.write(FP+0x18C,0x80000 if heavy else 0);c.float_at(FP+0x4C,-c.float_at(ATTR+0x60)-1 if heavy else-1);c.run(0x80142D9C,a0=O,limit=300000);slot='LANDING_HEAVY'if heavy else'LANDING_LIGHT';rate=.5 if heavy else 1.;end=22 if heavy else 11
            self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C),c.read(FP+0x148,1)),(0x20 if heavy else 0x1F,0,0));self.assertEqual((c.read(FP+0x14A,1),c.read(FP+0x14B,1)),(0x5A,0xD3));self.assertEqual(c.float_at(TOP+0x78),rate);self.assertEqual(c.read(FP+0x8F0),0)
            for game_tick in range(end+1):
                if game_tick:self.advance(c)
                self.verify_pose(c,slot,game_tick*rate);clock=c.float_at(O+0x78)
                if game_tick:c.run(0x800D94C4,a0=O,limit=300000)
                self.assertEqual(c.read(FP+0x24),(0x20 if heavy else 0x1F)if game_tick<end else 0xA);self.phase_rows.append(dict(group='landing',heavy=heavy,game_tick=game_tick,actual_resource_time=game_tick*rate,clock=clock,rate=rate,status_after=c.read(FP+0x24)))
            self.verify_pose(c,'IDLE',0)

    def test_08_late_owned_special_main_callbacks_leave_new_air_FP_unchanged(self):
        for slot in SLOTS:
            c=self.actor(slot);before=bytes(c.read(FP+i,1)for i in range(0xC00))
            for name in('DrMundoSpecials.throw_main_','DrMundoSpecials.dosage_main_','DrMundoRecovery.main_'):
                c.run(self.labels[name],a0=O,limit=300000);self.assertEqual(bytes(c.read(FP+i,1)for i in range(0xC00)),before,(slot,name))


if __name__=='__main__':
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);p.add_argument('--symbols',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG,rest=p.parse_known_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve first captured air failures; choose a fresh output')
    MundoAirCompiledTests.__unittest_skip__=False;result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result;passed=result.wasSuccessful()and result.testsRun==8 and not result.skipped;record=dict(pass_all=passed,checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),rom_sha256=sha(CONFIG.rom),symbols_sha256=sha(CONFIG.symbols),fixture_sha256=sha(__file__),bindings=getattr(MundoAirCompiledTests,'binding_rows',[]),loads=getattr(MundoAirCompiledTests,'load_rows',[]),clocks=getattr(MundoAirCompiledTests,'clock_rows',[]),roots=getattr(MundoAirCompiledTests,'root_rows',[]),phases=getattr(MundoAirCompiledTests,'phase_rows',[]),seams=getattr(MundoAirCompiledTests,'seam_rows',[]),modelpart_events=getattr(MundoAirCompiledTests,'material_rows',[]),root_allocations=getattr(MundoAirCompiledTests,'root_allocation_rows',[]),explicit_boundaries=['resource selection/relocation and earlier unrelated status cleanup','DObj/AObj/FTParts/XObj construction from captured calibrated5295 body; actual hidden selector/reset/load/player executes','bounded initialized GC pools; actual SetModelPart, removal/allocation, material parse and Costumes hook execute against own relocated main/model','graphics transform-cache refresh and noncontact graphics output; no material/display substitution service trap','audio output/RNG services inherited from own qualified fixture','terrain/map and update-scheduler order beyond explicitly driven status paths; nominal world proof remains separate'],gameplay_verified=False)
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if passed else 1)
