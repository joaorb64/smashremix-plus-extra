"""Captured compiled teleport/flame checks; no emulator or stage-play claim.

Native SetAir/Ground, event parser, head transform, WP attribute construction
and lifetime code execute. GC/render scheduling/stale-stat and stage geometry
services are explicit boundaries; the weapon constructor itself is not trapped.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from blitz_mips import CompiledRom,Mips,symbols,float_word,word_float
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.audit_specials import matrix,worlds,transform,joint_cloud
from scripts.blitz_humanoid.animation import decode_tracks

CONFIG=None
O,FP,TOP,HEAD,HAND,PARTS,ATTR=0x81000000,0x81001000,0x81003400,0x81004000,0x81004200,0x81005000,0x81007000


class ScorpionMips(Mips):
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==17 and (word>>21)&31==16 and word&63 in (5,36):
            self.pc=pc;source=self.f[(word>>11)&31]
            self.f[(word>>6)&31]=source&0x7fffffff if word&63==5 else round(word_float(source))&0xffffffff
        else:super().ordinary(pc)


class ScorpionRom(CompiledRom):
    @staticmethod
    def offset(address):
        # Actual resident gcParse/PlayDObjAnimJoint/gcPlayAnimAll and their
        # immutable float constants. Native resident text loads ROM1000 at
        # RAM80000400. Do not silently map unrelated mutable work RAM.
        if 0x8000BFE8<=address<0x8000E008 or 0x8003DDE0<=address<0x8003E000:return address-0x80000000+0xC00
        return CompiledRom.offset(address)


@unittest.skipUnless(CONFIG,'Requires a fresh captured Scorpion ROM/symbol/input set')
class ScorpionSpecialRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture=CONFIG.capture.resolve();build=json.loads((cls.capture/'build.json').read_text());cls.package=cls.capture/'inputs';cls.manifest=verify(cls.package)
        cls.rom=ScorpionRom(cls.capture/'ssb64asm_extra.z64');cls.labels=symbols(cls.capture/'symbols.log');cls.profile=json.loads((cls.package/'profile.json').read_text());cls.contract=json.loads((cls.package/'signature-contract.json').read_text())
        for path,key in ((cls.capture/'ssb64asm_extra.z64','rom_sha256'),(cls.capture/'symbols.log','symbols_sha256'),(cls.capture/'File.asm','file_definitions_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=build[key].lower():raise ValueError('Captured identity differs: '+key)
        raw=json.loads((cls.capture/'source-inputs.json').read_text())
        if any(hashlib.sha256((cls.package/n).read_bytes()).hexdigest()!=h for n,h in raw.items()):raise ValueError('Captured raw input changed')
        cls.struct=cls.labels['Character.SCORPION_character_struct'];cls.own_id=cls.rom.fighter_id(cls.struct)
        from SSB import N64,SSBtbl
        cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.main=bytes(cls.table[cls.rom.word(cls.struct)].extract('data'));cls.attrs=cls.rom.word(cls.struct+0x60);cls.size=struct.unpack_from('>f',cls.main,cls.attrs)[0]

    def label(self,name,scope='ScorpionSpecial'):
        rows=[v for k,v in self.labels.items() if k.endswith('.'+scope+'.'+name)]
        self.assertEqual(len(rows),1,(scope,name));return rows[0]

    def fixture(self,action=0xEB,*,air=False,facing=1,port=0,size=1.):
        c=ScorpionMips(self.rom);c.map(O,bytes(0x10000));c.map(0x800466FC,struct.pack('>I',O));c.map(0x80130000,bytes(0x5000))
        c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0xD,port,1);c.write(FP+0x24,action);c.write(FP+0x44,facing);c.write(FP+0x14C,int(air));c.write(FP+0x9C8,ATTR);c.write(FP+0x78,TOP+0x1C)
        c.map(ATTR,self.main[self.attrs:self.attrs+0x348]);c.float_at(TOP+0x78,1)
        for i in range(30):c.write(FP+0x8E8+i*4,0x81006000+i*0x40)
        c.write(FP+0x8E8,TOP);c.write(FP+0x918,HEAD);c.write(FP+0x928,HAND)
        c.write(FP+0x5BB,1,1)
        if action in (0xEB,0xEE,0xE6,0xE7):c.write(FP+0xA0C,self.label('cleanup_'))
        c.map(self.label('epochs','ScorpionFlame'),struct.pack('>4I',5,5,5,5));c.map(self.labels['Size.multiplier_table'],struct.pack('>4f',*((size,)*4)))
        return c

    def status_services(self,c):
        changes=[]
        def cleanup(cpu):
            callback=cpu.read(FP+0xA0C)
            if callback:
                cpu.run(callback,a0=O);cpu.write(FP+0xA0C,0)
        def native_reset(cpu,action):
            # Actual ftMainSetStatus stores NEWstatus first, clears ordinary
            # visibility/hit status, then invokes proc_status before nulling it.
            cpu.write(FP+0x24,action);cpu.write(FP+0x18D,cpu.read(FP+0x18D,1)&0xFE,1);cpu.write(FP+0x5BB,1,1)
        def status(cpu):
            action,start,speed,preserve=cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)
            native_reset(cpu,action);cleanup(cpu);cpu.float_at(O+0x78,word_float(start));changes.append(('status',action,start,speed,preserve))
        def helpless(cpu):
            changes.append(('helpless',word_float(cpu.r[5]),cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10),word_float(cpu.read(cpu.r[29]+0x14)),cpu.read(cpu.r[29]+0x18)))
            native_reset(cpu,0x3A);cleanup(cpu);cpu.write(FP+0x14C,1);cpu.write(FP+0x148,1,1)
        def idle(cpu):native_reset(cpu,0xA);cleanup(cpu);changes.append(('idle/fall',))
        c.traps[0x800E6F24]=status;c.traps[0x801438F0]=helpless;c.traps[0x800DEE54]=idle;return changes

    def constructor_services(self,c,*,exhausted=False):
        """Only GC/render/stat/map services are boundaries; native WP code runs."""
        allocated=[];projections=[]
        def allocate(cpu):
            if exhausted:cpu.r[2]=0;return
            base=0x81008000+len(allocated)*0x1000;allocated.append(base);cpu.r[2]=base+0x100
        def gobj(cpu):cpu.r[2]=allocated[-1]
        def nodes(cpu):
            self.assertEqual(cpu.r[4],allocated[-1]);self.assertEqual(cpu.r[5],self.label('nodes','ScorpionFlameData'))
            base=allocated[-1];cpu.write(base+0x74,base+0x500);cpu.write(base+0x500+0x10,base+0x650)
            for index,dobj in enumerate((base+0x500,base+0x650)):
                source=self.label('nodes','ScorpionFlameData')+index*44
                cpu.write(dobj+4,base);cpu.write(dobj+0x14,1 if index==0 else base+0x500)
                self.assertEqual(self.rom.word(0x8003DDE0),0xFF7FFFFF)
                cpu.write(dobj+0x74,0xFF7FFFFF) # actual native AOBJ_ANIM_NULL; source has no animation/MObj tables
                for offset in range(0,36,4):cpu.write(dobj+0x1C+offset,cpu.read(source+8+offset))
                # DObj stores angle at30 and scale at40, not contiguous with
                # native descriptor's translate/rotate/scale rows.
                for i in range(3):
                    cpu.write(dobj+0x30+i*4,cpu.read(source+20+i*4));cpu.write(dobj+0x40+i*4,cpu.read(source+32+i*4))
        c.traps[0x80165558]=allocate;c.traps[0x80009968]=gobj;c.traps[0x8000F590]=nodes
        c.traps[0x800EA470]=lambda cpu:cpu.f.__setitem__(0,float_word(1.)) # native stale-stat service
        c.traps[0x80009DF4]=lambda cpu:None # display submission boundary
        c.weapon_processes=[]
        c.traps[0x80008188]=lambda cpu:c.weapon_processes.append((cpu.r[4],cpu.r[5],cpu.r[6],cpu.r[7])) # record actual scheduled native processes
        c.traps[0x800DF09C]=lambda cpu:projections.append(tuple(cpu.r[4:7])) # actual ctor stage projection service boundary
        c.traps[0x80165F60]=lambda cpu:None # native render/cache hit-position initialization
        return allocated,projections

    def set_head(self,c,slot,frame,facing,size):
        tracks=decode_tracks((self.package/'animations'/f'{slot}.bin').read_bytes(),26)
        actual=self.actor_size(c,size)
        world=matrix((0,facing*math.pi/2,0,900,400,20,*actual))@worlds(tracks,frame,self.profile)[8]
        c.write(HEAD+4,O);c.write(HEAD+0x84,PARTS);c.write(PARTS+5,1,1)
        for r in range(4):
            for column in range(4):c.float_at(PARTS+0x50+(column*4+r)*4,float(world[r,column]))
        return world

    def actor_size(self,c,size):
        address=self.labels['Size.multiplier_table'];c.map(address,self.rom.block(address,0x60))
        for name in ('KirbyHats.magic_hat_on','KirbyHats.taunt_loses_power','KirbyHats.spawn_with_hat'):c.map(self.labels[name],bytes(16))
        c.r[3]=FP;c.r[10]=0x8100F000;c.f[0]=float_word(self.size);c.run(self.labels['Size.initialize_base_multiplier_table_'])
        c.float_at(address,size);c.r[17]=FP;c.r[25]=FP+0x80;c.run(self.labels['Size.adjust_top_joint_and_ecb_'])
        actual=tuple(c.float_at(TOP+0x40+i*4) for i in range(3))
        for value in actual:self.assertAlmostEqual(value,self.size*size,places=5)
        self.assertEqual(self.rom.word(0x800D7CB8),0xC4C00000)
        return actual

    def test_four_inputs_dispatch_owned_callbacks_and_no_catch(self):
        for family in ('usp','dsp'):
            for side in ('ground','air'):
                table=self.labels[f'Character.{side}_{family}.table'];self.assertEqual(self.rom.word(table+self.own_id*4),self.label(f'initial_{family}_{side}_'))
        for action,family in ((0xEB,'usp'),(0xEE,'usp'),(0xE6,'dsp'),(0xE7,'dsp')):
            record=struct.unpack('>5I',self.rom.block(self.labels['Character.SCORPION_action_array']+(action-0xDC)*20,20))
            self.assertEqual(record[1:],(self.label(family+'_main_'),0,self.label('physics_'),self.label(family+'_collision_')))

    def test_valid_initial_zero_and_positive_terminal_zero(self):
        for family,action in (('usp',0xEB),('dsp',0xE6)):
            c=self.fixture(0xA);changes=self.status_services(c);c.run(self.label(f'initial_{family}_ground_'),a0=O);changes.clear()
            c.run(self.label(family+'_main_'),a0=O);self.assertEqual(changes,[]);self.assertEqual(c.read(FP+0x184),0)
            c.float_at(O+0x78,1);c.run(self.label(family+'_main_'),a0=O);self.assertEqual(c.read(FP+0x184),1)
            c.float_at(O+0x78,0);c.run(self.label(family+'_main_'),a0=O);self.assertEqual(len(changes),1)

    def test_direction_transport_is_finite_and_consumes_after_actual_set_air(self):
        for x,y in ((0,0),(80,0),(-80,0),(60,60),(0,-80)):
            c=self.fixture();self.status_services(c);c.write(FP+0x1C2,x,1);c.write(FP+0x1C3,y,1);c.float_at(O+0x78,12)
            c.run(self.label('usp_main_'),a0=O);self.assertEqual(c.read(FP+0x14C),1);self.assertEqual(c.read(FP+0x148,1),c.read(ATTR+0x64))
            vector=(c.float_at(FP+0x48),c.float_at(FP+0x4C));self.assertAlmostEqual(math.hypot(*vector),96,places=4)
            if x==y==0:self.assertEqual(vector,(0.,96.))
            self.assertEqual(c.read(FP+0xB20),1);self.assertTrue(c.read(FP+0x18D,1)&1);self.assertEqual(c.read(FP+0x5BB,1),3)
            for frame in range(12,24):c.float_at(O+0x78,frame);c.run(self.label('usp_main_'),a0=O);c.run(self.label('physics_'),a0=O);self.assertEqual((c.float_at(FP+0x48),c.float_at(FP+0x4C)),vector)
            self.assertEqual((c.float_at(TOP+0x1C),c.float_at(TOP+0x20)),(0.,0.)) # no raw destination writes
            c.float_at(O+0x78,24);c.run(self.label('usp_main_'),a0=O);self.assertEqual((c.float_at(FP+0x48),c.float_at(FP+0x4C)),(0.,0.));self.assertEqual(c.read(FP+0xB20),0)
            c.float_at(FP+0x4C,-3);c.run(self.label('usp_main_'),a0=O);self.assertEqual(c.float_at(FP+0x4C),-3.)

    def test_cleanup_restores_only_owned_visibility_and_hurt_and_cancels_epoch(self):
        c=self.fixture();self.status_services(c);c.write(FP+0x18D,0xA4,1);c.write(FP+0x5BB,2,1);c.float_at(O+0x78,12);c.run(self.label('usp_main_'),a0=O)
        c.run(self.label('cleanup_'),a0=O);self.assertEqual(c.read(FP+0x18D,1),0xA4);self.assertEqual(c.read(FP+0x5BB,1),2);self.assertEqual(c.read(self.label('epochs','ScorpionFlame')),6)
        self.assertEqual(tuple(c.read(FP+i) for i in (0x17C,0x180,0x184,0xB20)),(0,0,0,0))

    def test_stale_or_foreign_callbacks_cannot_launch_hide_emit_or_finish_new_state(self):
        names=('usp_main_','dsp_main_','physics_','usp_collision_','dsp_collision_','launch_','reappear_','depart_','usp_land_','dsp_land_','emit_ready_')
        for foreign in (False,True):
            for name in names:
                c=self.fixture(0xEB if foreign else 0x28);events=self.status_services(c)
                if foreign:c.write(FP+8,self.own_id+1)
                c.float_at(O+0x78,12);c.write(FP+0x17C,1);before=bytes(c.read(FP+i,1) for i in range(0xC00));c.run(self.label(name),a0=O)
                self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)),(foreign,name));self.assertEqual(events,[])

    def test_late_cleanup_cannot_reinterpret_new_status_union_or_erase_new_flags(self):
        c=self.fixture(0x28);c.write(FP+0xA0C,0x12345678);c.write(FP+0xB20,1);c.write(FP+0xB24,1);c.write(FP+0xB28,2)
        c.write(FP+0x17C,9);c.write(FP+0x184,7);c.write(FP+0x18D,0xA4,1);c.write(FP+0x5BB,3,1)
        before=bytes(c.read(FP+i,1) for i in range(0xC00));epoch=c.read(self.label('epochs','ScorpionFlame'));c.run(self.label('cleanup_'),a0=O)
        self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)));self.assertEqual(c.read(self.label('epochs','ScorpionFlame')),epoch)

    def test_registered_cleanup_runs_when_native_status_id_has_already_changed(self):
        c=self.fixture();changes=self.status_services(c);c.float_at(O+0x78,12);c.run(self.label('usp_main_'),a0=O);self.assertEqual(c.read(FP+0xB20),1)
        epoch=c.read(self.label('epochs','ScorpionFlame'));c.r[5]=0x28;c.r[6]=0;c.r[7]=float_word(1.);c.write(c.r[29]+0x10,0);c.run(0x800E6F24,a0=O)
        self.assertEqual(c.read(FP+0x24),0x28);self.assertEqual(c.read(FP+0xA0C),0);self.assertEqual(c.read(FP+0xB20),0)
        self.assertFalse(c.read(FP+0x18D,1)&1);self.assertEqual(c.read(FP+0x5BB,1),1);self.assertEqual(c.read(self.label('epochs','ScorpionFlame')),epoch+1)

    def test_native_collision_route_stops_at_wall_or_ceiling_and_up_lands_owned(self):
        for mask in (0,0x20,0x400,0x800):
            c=self.fixture(0xEE,air=True);self.status_services(c);c.float_at(O+0x78,12);c.run(self.label('usp_main_'),a0=O);calls=[]
            def stage(cpu):calls.append(cpu.r[5]);cpu.write(FP+0xCE,mask,2)
            c.traps[0x800DE80C]=stage;c.run(self.label('usp_collision_'),a0=O);self.assertEqual(calls,[self.label('usp_land_')]);self.assertEqual(c.read(FP+0xB2C),int(bool(mask)))
            c.run(self.label('physics_'),a0=O)
            if mask:self.assertEqual((c.float_at(FP+0x48),c.float_at(FP+0x4C)),(0.,0.))
        c=self.fixture(0xEE,air=True);changes=self.status_services(c);c.run(self.label('usp_land_'),a0=O);self.assertEqual(c.read(FP+0x14C),0);self.assertEqual(changes[0][1],0x3B)

    def test_helpless_no_cancel_and_walkoff_jump_consumption(self):
        c=self.fixture(0xEE,air=True);events=self.status_services(c);c.write(FP+0x184,1);c.float_at(O+0x78,44);c.run(self.label('usp_main_'),a0=O)
        self.assertEqual(events,[('helpless',word_float(float_word(.65)),0,1,1,1.,0)]);self.assertEqual(c.read(FP+0x148,1),c.read(ATTR+0x64))
        c=self.fixture();c.run(self.label('depart_'),a0=O);self.assertEqual(c.read(FP+0x148,1),c.read(ATTR+0x64))

    def test_finite_emissions_claim_once_even_if_allocation_fails_and_landing_keeps_cursor(self):
        c=self.fixture(0xE6);self.constructor_services(c,exhausted=True);c.traps[0x800EDF24]=lambda cpu:None
        for frame,cursor in ((0,0),(12,1),(12,1),(18,2),(24,3),(35,3)):
            c.float_at(O+0x78,frame);c.run(self.label('dsp_main_'),a0=O);self.assertEqual(c.read(FP+0x17C),cursor)
        c.run(self.label('dsp_land_'),a0=O);self.assertEqual(c.read(FP+0x17C),3);self.assertEqual(c.read(FP+0x24),0xE6)

    def test_actual_native_punch_window_joint_and_all_packed_fist_vertices(self):
        model=bytes(self.table[self.rom.word(self.struct+0xC)].extract('data'));points=joint_cloud(model,self.profile,12)
        for facing in (-1,1):
            for size in (.5,1.,2.):
                for slot in ('USP_GROUND','USP_AIR'):
                    c=self.fixture(0xEB if slot.endswith('GROUND') else 0xEE,facing=facing,size=size)
                    for name,length in (('hitbox_direction_.apply_direction_.hitbox_dir_table',80),('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table',48),('set_hitbox_hitlag_mul.player_table',48),('set_hitbox_di_mul.player_table',48)):
                        address=self.labels['Command.'+name];c.map(address,self.rom.block(address,length))
                    c.traps[0x800269C0]=lambda cpu:None;c.traps[0x800EA54C]=lambda cpu:cpu.r.__setitem__(2,cpu.r[5]);c.float_at(FP+0x868,1);c.write(FP+0x86C,self.label('USP_moveset','ScorpionSpecialData'))
                    actual=self.actor_size(c,size);tracks=decode_tracks((self.package/'animations'/f'{slot}.bin').read_bytes(),26)
                    toggle=self.labels.get('PokemonAnnouncer.toggle_announcer_')
                    if toggle:c.traps[toggle]=lambda cpu:cpu.r.__setitem__(2,1)
                    for frame in range(45):
                        c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O);hit=FP+0x294;self.assertEqual(bool(c.read(hit)),28<=frame<32)
                        if 28<=frame<32:
                            self.assertEqual(c.read(hit+0x14),HAND);self.assertEqual(c.float_at(hit+0x24),34*size)
                            world=matrix((0,facing*math.pi/2,0,0,0,0,*actual))@worlds(tracks,frame,self.profile)[12]
                            c.write(HAND+4,O);c.write(HAND+0x84,PARTS);c.write(PARTS+5,1,1)
                            for r in range(4):
                                for column in range(4):c.float_at(PARTS+0x50+(column*4+r)*4,float(world[r,column]))
                            for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                            c.r[5]=hit+0x44;c.run(0x800EDF24,a0=HAND);center=np.array([c.float_at(hit+0x44+i*4) for i in range(3)])
                            self.assertLessEqual(float(np.linalg.norm(transform(points,world)-center,axis=1).max()),c.float_at(hit+0x24))

    def test_real_native_constructor_head_transform_visible_cloud_and_size_once(self):
        for facing in (-1,1):
            for size in (.5,1.,2.):
                c=self.fixture(0xE6,facing=facing,size=size);allocated,projections=self.constructor_services(c);world=self.set_head(c,'DSP_GROUND',12,facing,size);c.r[17]=0x12345678
                c.run(self.label('emit_','ScorpionFlame'),a0=O);self.assertEqual(c.r[17],0x12345678);self.assertEqual(len(allocated),1);self.assertEqual(len(projections),1)
                base=allocated[0];wp=base+0x100;dobj=base+0x500;actual=np.array([c.float_at(dobj+0x1C+i*4) for i in range(3)]);expected=transform(np.array([self.contract['mouth']['local_native']]),world)[0]
                np.testing.assert_allclose(actual,expected,atol=.001);self.assertEqual(c.read(wp+0x104),3);self.assertEqual(c.read(wp+0x10C),1);self.assertAlmostEqual(c.float_at(wp+0x128),124*size)
                self.assertEqual(tuple(c.float_at(dobj+0x40+i*4) for i in range(3)),(facing*size,size,size));self.assertEqual(c.read(wp+0x268),12)
                points=np.array([v for part in self.contract['flame']['geometry'].values() for v in part['vertices']],float);points*=np.array((facing*size,size,size));self.assertLessEqual(float(np.linalg.norm(points,axis=1).max()),c.float_at(wp+0x128))

    def test_flame_lifetime_epoch_interruption_foreign_owner_and_all_contact_cleanup(self):
        c=self.fixture(0xE6);allocated,_=self.constructor_services(c);self.set_head(c,'DSP_GROUND',12,1,1);c.run(self.label('emit_','ScorpionFlame'),a0=O);base=allocated[0]
        for index in range(12):c.run(self.label('update_','ScorpionFlame'),a0=base);self.assertEqual(bool(c.r[2]),index==11)
        c.run(self.label('cleanup_'),a0=O);c.run(self.label('update_','ScorpionFlame'),a0=base);self.assertEqual(c.r[2],1)
        for offset in range(8):self.assertEqual(self.rom.word(self.label('projectile','ScorpionFlame')+20+offset*4),self.label('update_' if offset==0 else 'map_' if offset==1 else 'destroy_','ScorpionFlame'))
        before=bytes(c.read(FP+i,1) for i in range(0xC00));c.run(self.label('destroy_','ScorpionFlame'),a0=base);self.assertEqual(c.r[2],1);self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)))

    def test_actual_scheduled_native_weapon_process_moves_the_visible_root(self):
        c=self.fixture(0xE6);allocated,_=self.constructor_services(c);self.set_head(c,'DSP_GROUND',12,1,1);c.run(self.label('emit_','ScorpionFlame'),a0=O);base=allocated[0]
        self.assertEqual(len(c.weapon_processes),3);process=next(row[1] for row in c.weapon_processes if row[3]==3)
        self.assertEqual(process,0x801662BC);self.assertEqual(self.rom.word(0x801662E0),0x0C0037CD) # native gcPlayAnimAll before physics
        stage=0x8100E000;c.write(0x80131300,stage)
        for offset,value in ((0x74,12000),(0x76,-12000),(0x78,12000),(0x7A,-12000)):c.write(stage+offset,value,2)
        self.assertEqual(self.rom.word(0x80166444),0x844A0076) # actual ground-data lower-bound field
        c.traps[0x80167A58]=lambda cpu:cpu.write(base+0x100+0x82,0,2) # open stage-geometry service only; real native process/physics/map wrapper execute
        before=[c.float_at(base+0x500+0x1C+i*4) for i in range(3)];c.run(process,a0=base)
        after=[c.float_at(base+0x500+0x1C+i*4) for i in range(3)];np.testing.assert_allclose(np.array(after)-before,(24,0,0),atol=.001)

    def test_real_flame_rejects_old_epoch_reused_status_foreign_owner_and_off_list_owner(self):
        for failure in ('epoch','foreign','off_list','status','port'):
            c=self.fixture(0xE6);allocated,_=self.constructor_services(c);self.set_head(c,'DSP_GROUND',12,1,1);c.run(self.label('emit_','ScorpionFlame'),a0=O);base=allocated[0]
            if failure=='epoch':c.run(self.label('cleanup_'),a0=O) # even a new same Down action cannot reuse an old puff
            elif failure=='foreign':c.write(FP+8,self.own_id+1)
            elif failure=='off_list':c.write(0x800466FC,0)
            elif failure=='status':c.write(FP+0x24,0x28)
            else:c.write(FP+0xD,1,1)
            c.run(self.label('update_','ScorpionFlame'),a0=base);self.assertEqual(c.r[2],1,failure)

    def test_port_epochs_are_isolated_and_respawn_chain_keeps_original_spear_init(self):
        c=self.fixture(port=1);epochs=self.label('epochs','ScorpionFlame');c.run(self.label('cleanup_'),a0=O)
        self.assertEqual([c.read(epochs+i*4) for i in range(4)],[5,6,5,5])
        c.write(epochs+4,0xffffffff);c.run(self.label('bump_epoch_'),a0=O);self.assertEqual(c.read(epochs+4),1)
        calls=[];c.traps[self.label('initial_script_','ScorpionSpear')]=lambda cpu:calls.append((cpu.r[3],cpu.r[31]))
        c.r[3]=FP;c.run(self.label('initial_script_'));self.assertEqual(c.read(epochs+4),2);self.assertEqual(len(calls),1);self.assertEqual(calls[0][0],FP)

    def test_actual_compiled_flame_cloud_colors_and_cull_flags_in_both_facings(self):
        count=0
        for role,source in self.contract['flame']['geometry'].items():
            vertices=self.label(role+'_vertices','ScorpionFlameData');display=self.label(role+'_display','ScorpionFlameData');commands=[]
            for address in range(display,display+2048,8):
                words=struct.unpack('>II',self.rom.block(address,8));commands.append(words)
                if words[0]>>24==0xDF:break
            self.assertIn((0xD9FDF9FF,5),commands);actual=[struct.unpack('>hhhHhhBBBB',self.rom.block(vertices+i*16,16)) for i in range(len(source['vertices']))]
            self.assertEqual([list(v[:3]) for v in actual],source['vertices']);self.assertEqual([list(v[6:]) for v in actual],[source['color']]*len(actual))
            for facing in (-1,1):
                geometry=0x20000|0x600
                for first,second in commands:
                    if first>>24==0xD9:geometry=(geometry&(first&0xffffff))|second
                    elif first>>24 in (5,6):self.assertEqual(geometry&0x20600,0);count+=1
        self.assertEqual(count,46)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);CONFIG=p.parse_args();ScorpionSpecialRuntimeTests.__unittest_skip__=False
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result;report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful(),fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (CONFIG.capture/'special-runtime-summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
