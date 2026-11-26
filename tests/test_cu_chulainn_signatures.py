"""Owned geometry plus captured real native lifetime/hit-position/hurtbox ABI.

Allocation, status/animation loading, stage queries, native rendering and the
identity zero-angle vector math call are explicit engine boundaries. Native
weapon facing/lifetime/hit offsets and fighter hurtbox modify/reset execute.
Offline callbacks are not emulator or manual acceptance evidence.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from scripts.cu_chulainn.native_props import spear_bytes
from scripts.cu_chulainn.native_audit import display_triangles,constrained_sphere,coverage
from scripts.cu_chulainn.signature_data import TIMINGS,move_data
from scripts.blitz_humanoid.profile import target
from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
from blitz_mips import CompiledRom,Mips,symbols,float_word,signed

CONFIG=None
O,FP,W,WP,HAND,ROOT_NODE,TOP,WTOP,ATTR,OTHER,OFP=(0x81000000,0x81001000,0x81003000,0x81004000,
    0x81005000,0x81006000,0x81007000,0x81008000,0x81009000,0x8100a000,0x8100b000)


class CuMips(Mips):
    """Only add real abs.s and bit-preserving native FPU stack save/restore."""
    def ordinary(self,pc):
        word=self.read(pc,instruction=True);op=word>>26;rs=(word>>21)&31;rt=(word>>16)&31
        if op in (0x35,0x3d):
            self.pc=pc;address=(self.r[rs]+signed(word&65535,16))&0xffffffff
            if address%8 or rt%2:raise AssertionError('Native ldc1/sdc1 pair alignment differs')
            if op==0x35:self.f[rt],self.f[rt+1]=self.read(address),self.read(address+4)
            else:self.write(address,self.f[rt]);self.write(address+4,self.f[rt+1])
        elif op==17 and rs==16 and word&63==5:
            self.pc=pc;self.f[(word>>6)&31]=self.f[(word>>11)&31]&0x7fffffff
        else:super().ordinary(pc)


def native_floor_fixture(cpu,height,*,moving=(0.,0.)):
    """Actual native collision globals, one room/line/two real signed vertices."""
    geo,line,yaks,node,info,data,ids,links=(0x81010000+i*0x100 for i in range(8))
    cpu.map(0x80131300,bytes(0x80))
    for global_address,value in ((0x80131368,geo),(0x80131304,yaks),(0x8013136c,info),
        (0x80131370,data),(0x80131374,ids),(0x80131378,links)):cpu.write(global_address,value)
    cpu.write(geo,1,2);cpu.write(geo+0x10,line);cpu.write(line,0,2);cpu.write(line+2,0,2);cpu.write(line+4,1,2)
    cpu.write(yaks,node);cpu.write(node+0x84,0);cpu.write(node+0x70,1 if any(moving) else 0)
    cpu.float_at(node+0x1c,moving[0]);cpu.float_at(node+0x20,moving[1])
    cpu.write(info+4,height,2);cpu.write(links,0,2);cpu.write(links+2,2,2)
    cpu.write(ids,0,2);cpu.write(ids+2,1,2)
    for i,x in enumerate((-2000,2000)):
        cpu.write(data+i*6,x,2);cpu.write(data+i*6+2,height,2);cpu.write(data+i*6+4,0,2)
    return geo


class CuDataTests(unittest.TestCase):
    def test_physical_spear_real_cache_relocations_and_whole_mesh_map_bounds(self):
        triangles=[[((-120,-8,-2),(80,40,10,255)),((460,-8,2),(180,180,180,255)),((460,8,0),(180,180,180,255))]]
        data,report=spear_bytes(triangles,(450,0,0),20);actual=display_triangles(data,target(data,0))
        self.assertEqual(actual,triangles);fields=decode_wpattributes_bitfields(data)
        self.assertEqual((fields['damage'],fields['element'],fields['can_absorb']),(12,0,0))
        self.assertEqual((fields['can_reflect'],fields['can_shield'],fields['can_hop']),(1,1,0))
        top,center,bottom,width=struct.unpack_from('>4h',data,0x1c)
        self.assertEqual((center,width),(0,480))
        for tri in actual:
            for point,color in tri:
                height=top if point[1]>=0 else -bottom
                self.assertLessEqual(abs(point[0])/width+abs(point[1])/height,1)
        damaged=bytearray(data);display=target(data,0)
        struct.pack_into('>I',damaged,display+32,0x0101f03e)
        with self.assertRaises(ValueError):display_triangles(damaged,display)
        with self.assertRaises(ValueError):spear_bytes([[((0,0,0),(0,0,0,255))]*3],(0,0,0),1)

    def test_constrained_native_body_spheres_cover_real_points_behind_sweetspot(self):
        cloud=[(-30,-100,-100),(30,100,-100),(-40,80,400),(40,-60,480),(0,200,330)]
        center,radius=constrained_sphere(cloud,540)
        self.assertLessEqual(coverage(cloud,[(center,radius)]),0)
        self.assertLessEqual(center[2]+radius,543)
        with self.assertRaises(ValueError):constrained_sphere(cloud,480)

    def test_native_events_reject_mismatched_saved_markers(self):
        clips={slot:dict(report=dict(duration_ticks=n,source_fps=60,source_start=0,loop=slot=='FALL_SPECIAL'),markers=list(markers.items()))
            for slot,(n,markers) in TIMINGS.items()}
        clips['SPEAR_AIR']['markers']=[('SPEAR_RELEASE',13)]
        with self.assertRaisesRegex(ValueError,'SPEAR_AIR'):move_data(clips,{})


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class CuCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build=json.loads((CONFIG.rom.parent/'build.json').read_text(encoding='utf-8-sig'))
        for path,key in ((CONFIG.rom,'rom_sha256'),(CONFIG.symbols,'symbols_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest().lower()!=build[key].lower():raise AssertionError('Captured Cu identity differs')
        cls.rom=CompiledRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols);cls.package=ROOT/'extra_characters/CuChulainn'
        if hashlib.sha256((cls.package/'source-manifest.json').read_bytes()).hexdigest()!=build['source_manifest_sha256']:
            raise AssertionError('Captured source/export manifest differs from installed package')
        cls.manifest=json.loads((cls.package/'source-manifest.json').read_text());cls.props=cls.manifest['props']
        character=cls.labels['Character.CUCHULAINN_character_struct'];cls.own_id=cls.rom.fighter_id(character)
        cls.model_slot=cls.rom.word(character+0x34)
        table=cls.labels['Character.CUCHULAINN_file_table']
        if not table<=cls.model_slot<table+32 or cls.model_slot%4:raise AssertionError('Published Cu model slot differs')
        cls.action_table=cls.labels['Character.CUCHULAINN_action_array'];params=cls.labels['Character.CUCHULAINN_param_array']
        candidates=[]
        for i in range(64):
            row=cls.action_table+i*20
            if cls.rom.word(row+4)==cls.labels['CuSpecials.mount_main_']:
                parameter=params+(cls.rom.word(row)>>22)*12
                if cls.rom.word(parameter+4)==cls.labels['CuMovesData.charge_moveset']:candidates.append(i+0xdc)
        if len(candidates)!=1:raise AssertionError('Real native charge action is not unique')
        cls.run_action=candidates[0];cls.end_action=cls.run_action+1;cls.air_end_action=cls.run_action+2
        for action in (cls.end_action,cls.air_end_action):
            row=cls.action_table+(action-0xdc)*20
            if cls.rom.word(row+4)!=cls.labels['CuSpecials.mount_main_'] or cls.rom.word(row+16)!=cls.labels['CuSpecials.mount_collision_']:
                raise AssertionError('Captured added mount dismount binding differs')
        continuation=cls.labels['CuSpecials.initial_script_._continue'];jump=cls.rom.word(continuation)
        if jump>>26!=2:raise AssertionError('Initial continuation is not native tail jump')
        cls.native_initial=((continuation+4)&0xf0000000)|((jump&0x3ffffff)<<2)

    def label(self,name):return self.labels['CuSpecials.'+name]

    def fixture(self):
        cpu=CuMips(self.rom);cpu.map(O,bytes(0x20000));cpu.map(self.model_slot,struct.pack('>I',0x81200000))
        cpu.write(O+0x84,FP);cpu.write(O+0x74,TOP);cpu.write(FP+4,O);cpu.write(FP+8,self.own_id)
        cpu.write(FP+0x928,HAND);cpu.write(FP+0x8f8,ROOT_NODE);cpu.write(FP+0x8e8,TOP);cpu.write(FP+0x9c8,ATTR);cpu.write(ATTR+0x64,2)
        cpu.write(FP+0x44,1);cpu.float_at(FP+0xfc,1);cpu.write(W+0x84,WP);cpu.write(W+0x74,WTOP)
        cpu.write(WP+8,O);cpu.write(WP+0x18,1);cpu.write(WP+0x150,1)
        cpu.write(OTHER+0x84,OFP);cpu.write(OFP+0x44,-1)
        for address in (TOP,WTOP):
            for offset in (0x40,0x44,0x48):cpu.float_at(address+offset,self.props['default_actor_scale'] if address==TOP else 1)
        # Real native reset/modify uses11records at5BC,stride44 and attr104,stride36.
        for i,joint in enumerate((5,6,12,14,8,15,9,25,20,26,21)):
            cpu.write(ATTR+0x104+i*36,joint);cpu.write(ATTR+0x104+i*36+4,1);cpu.write(ATTR+0x104+i*36+8,1)
            for k,value in enumerate((1.,2.,3.,40.,60.,80.)):cpu.float_at(ATTR+0x104+i*36+12+k*4,value+i)
            cpu.write(FP+0x8e8+joint*4,ROOT_NODE if joint!=16 else HAND)
        cpu.run(0x800E8B00,a0=O)
        cpu.statuses=[];cpu.floor_queries=[];cpu.wall_queries=[];cpu.ends=[];cpu.allocations=[]
        def status(c):
            actor=c.r[4];fp=c.read(actor+0x84);action=c.r[5];frame=c.r[6];old=c.read(fp+0xa0c)
            c.statuses.append((action,frame,c.r[7]));c.write(fp+0x24,action);c.write(actor+0x78,frame)
            # Native status reset is an explicit loader boundary; execute its
            # actual reset service and old bounded cleanup, then install no hook.
            c.run(0x800E8B00,a0=actor)
            if old:c.run(old,a0=actor)
            c.write(fp+0xa0c,0)
        cpu.traps[0x800E6F24]=status
        cpu.traps[0x800DEE54]=lambda c:c.ends.append('wait_or_fall')
        cpu.traps[0x801438F0]=lambda c:c.ends.append(('helpless',tuple(c.r[4:8]),c.read(c.r[29]+0x14)))
        cpu.traps[0x800D8BB4]=lambda c:None;cpu.traps[0x800D90E0]=lambda c:None
        def floor(c):
            c.floor_queries.append(tuple(c.float_at(c.r[4]+k*4) for k in range(3)))
            self.assertEqual((c.r[5],c.r[7],c.read(c.r[29]+0x10)),(0,0,0))
            c.float_at(c.r[6],-40*self.props['default_actor_scale']);c.r[2]=1
        def wall(c):
            c.wall_queries.append((tuple(c.float_at(c.r[4]+k*4) for k in range(3)),tuple(c.float_at(c.r[5]+k*4) for k in range(3))))
            self.assertEqual((c.r[6],c.r[7],c.read(c.r[29]+0x10),c.read(c.r[29]+0x14)),(0,0,0,0));c.r[2]=0
        cpu.traps[0x800F9348]=floor;cpu.traps[0x800F7F00]=wall;cpu.traps[0x800F6B58]=wall
        def zero_z(c):
            self.assertEqual((c.r[5],c.r[6]),(4,0),'Only the actual identity Z-axis math boundary is trapped')
        cpu.traps[0x800192D0]=zero_z
        def muzzle(c):
            self.assertEqual(c.r[4],HAND)
            actual=[c.float_at(c.r[5]+4*i) for i in range(3)]
            for a,b in zip(actual,self.props['spear']['hand_grip_native']):self.assertAlmostEqual(a,b,places=4)
            for i,value in enumerate((100.,200.,-10.)):c.float_at(c.r[5]+i*4,value)
        cpu.traps[0x800EDF24]=muzzle
        def constructor(c):
            self.assertEqual((c.r[4],c.r[5],c.r[7]),(O,self.label('spear_projectile'),0x80000000))
            pos=[c.float_at(c.r[6]+i*4) for i in range(3)];self.assertEqual(pos,[100.,200.,-10.])
            c.allocations.append(pos);c.write(WP+0x18,c.read(FP+0x44));c.write(WP+8,O)
            for i,value in enumerate(pos):c.float_at(WTOP+0x1c+i*4,value)
            c.r[2]=W
        cpu.traps[0x801655C8]=constructor
        return cpu

    def start(self,cpu,name):cpu.run(self.label(name),a0=O)
    def frame(self,cpu,name,frame):cpu.float_at(O+0x78,frame);cpu.run(self.label(name),a0=O)

    def test_published_input_tables_original_initializer_and_true_attribute_offset(self):
        for table,entry in (('ground_nsp','spear_ground_'),('air_nsp','spear_air_'),('ground_dsp','mount_ground_'),
            ('air_dsp','mount_air_'),('ground_usp','sword_ground_'),('air_usp','sword_air_')):
            self.assertEqual(self.rom.word(self.labels['Character.'+table+'.table']+self.own_id*4),self.label(entry))
        self.assertEqual(self.native_initial,self.rom.word(self.labels['Character.initial_script.table']+7*4))
        struct_address=self.labels['Character.CUCHULAINN_character_struct']
        actual_offset=self.rom.word(struct_address+0x60);main=(self.package/'main.bin').read_bytes()
        self.assertEqual(actual_offset,self.props['spear']['default_size_source']['main_attributes_offset'])
        self.assertEqual(struct.unpack_from('>f',main,actual_offset)[0],self.props['default_actor_scale'])
        self.assertNotEqual(actual_offset,len(main)-840)

    def test_initial_display_hook_preserves_other_drawers_and_native_initialization(self):
        for drawer in (0x800F293C,0x80112230):
            cpu=self.fixture();seen=[];cpu.r[3]=FP;cpu.write(O+0x2c,drawer)
            cpu.traps[self.native_initial]=lambda c:seen.append(c.r[3])
            self.start(cpu,'initial_script_')
            self.assertEqual(seen,[FP]);self.assertEqual(cpu.read(O+0x2c),self.label('display_') if drawer==0x800f293c else drawer)

    def test_initial_zero_terminal_zero_negative_eof_and_stale_actor_are_distinct(self):
        for initial,main,end in (('spear_ground_','spear_main_','wait_or_fall'),('sword_air_','sword_main_','helpless'),('mount_air_','mount_main_','wait_or_fall')):
            cpu=self.fixture();self.start(cpu,initial);self.frame(cpu,main,0);self.assertEqual(cpu.ends,[])
            self.frame(cpu,main,1);self.frame(cpu,main,0)
            self.assertEqual(cpu.ends[-1] if end!='helpless' else cpu.ends[-1][0],end)
            cpu=self.fixture();self.start(cpu,initial);self.frame(cpu,main,-1);self.assertTrue(cpu.ends)
            cpu=self.fixture();self.start(cpu,initial);cpu.write(FP+0x24,0x28);self.frame(cpu,main,35)
            self.assertEqual((cpu.ends,cpu.allocations),([],[]))
            cpu.write(FP+0x24,0xe4);cpu.write(FP+8,self.own_id^1);self.frame(cpu,main,35)
            self.assertEqual((cpu.ends,cpu.allocations),([],[]))

    def test_spear_is_consumed_once_including_allocation_failure_and_kinetic_changes(self):
        for fail in (False,True):
            cpu=self.fixture();self.start(cpu,'spear_air_')
            if fail:cpu.traps[0x801655C8]=lambda c:(c.allocations.append('failed'),c.r.__setitem__(2,0))
            for frame in (0,1,12,12,20,30):self.frame(cpu,'spear_main_',frame)
            self.assertEqual(len(cpu.allocations),1);self.assertEqual(cpu.read(FP+0x17c),1)
            for callback in ('depart_','land_'):
                self.start(cpu,callback);self.assertEqual(cpu.read(FP+0x17c),1)
            self.frame(cpu,'spear_main_',31);self.assertEqual(len(cpu.allocations),1)

    def test_actual_native_spear_hit_refresh_matches_visual_y_facing_scale_and_blade_roll(self):
        for facing in (-1,1):
            for scales in ((self.props['default_actor_scale'],)*3,(.9,1.2,1.4)):
                cpu=self.fixture();self.start(cpu,'spear_ground_');cpu.write(FP+0x44,facing);cpu.r[17]=0x12345678
                for off,value in zip((0x40,0x44,0x48),scales):cpu.float_at(TOP+off,value)
                for i in range(20,24):cpu.f[i]=0xabcdef00+i
                self.frame(cpu,'spear_main_',12)
                self.assertEqual(cpu.r[17],0x12345678);self.assertEqual(cpu.read(WP+0x268),48)
                ratio=(scales[2]/self.props['default_actor_scale'],scales[1]/self.props['default_actor_scale'],scales[0]/self.props['default_actor_scale'])
                for off,value in zip((0x40,0x44,0x48),ratio):self.assertAlmostEqual(cpu.float_at(WTOP+off),value,places=5)
                self.assertAlmostEqual(cpu.float_at(WTOP+0x34),0 if facing==1 else math.pi,places=5)
                self.assertEqual((cpu.read(WTOP+0x30),cpu.read(WTOP+0x38)),(0,0))
                center=self.props['spear']['attack_center']
                expected=(100+center[0]*ratio[0]*facing,200+center[1]*ratio[1],-10+center[2]*ratio[2]*facing)
                for i,value in enumerate(expected):self.assertAlmostEqual(cpu.float_at(WP+0x154+i*4),value,places=3)
                self.assertAlmostEqual(cpu.float_at(WP+0x128),self.props['spear']['attack_radius']*max(ratio),places=4)
                for i,value in enumerate(self.props['spear']['native_map_bounds']):self.assertAlmostEqual(cpu.float_at(WP+0x64+i*4),value*(ratio[0] if i==3 else ratio[1]),places=3)
                self.assertEqual([cpu.f[i] for i in range(20,24)],[0xabcdef00+i for i in range(20,24)])

    def test_native_reflection_updates_owner_facing_offsets_without_scale_or_lifetime_reset(self):
        cpu=self.fixture();self.start(cpu,'spear_ground_');self.frame(cpu,'spear_main_',12)
        cpu.write(WP+8,OTHER);cpu.write(WP+0x268,17);cpu.float_at(WTOP+0x40,1.3)
        # The real Remix reflect-direction hook reads the current reflector
        # descriptor. Supply its captured native perfect-shield descriptor.
        cpu.write(OFP+0x850,self.labels['PerfectShield.reflect_hitbox_struct'])
        cpu.run(self.label('spear_reflect_'),a0=W)
        self.assertEqual(cpu.read(WP+8),OTHER);self.assertEqual(cpu.float_at(WP+0x20),-58)
        self.assertEqual(cpu.read(WP+0x268),17);self.assertAlmostEqual(cpu.float_at(WTOP+0x40),1.3)
        self.assertAlmostEqual(cpu.float_at(WTOP+0x34),math.pi,places=5)
        self.assertLess(cpu.float_at(WP+0x110),0);self.assertEqual(cpu.r[2],0)

    def test_native_projectile_lifetime_and_physical_callback_table_are_finite(self):
        cpu=self.fixture();cpu.write(WP+0x268,2);cpu.float_at(WP+0x20,58)
        cpu.run(self.label('spear_projectile_main_'),a0=W);self.assertEqual((cpu.r[2],cpu.read(WP+0x268)),(0,1))
        cpu.run(self.label('spear_projectile_main_'),a0=W);self.assertEqual((cpu.r[2],cpu.read(WP+0x268)),(1,0))
        base=self.label('spear_projectile');self.assertEqual(self.rom.word(base+20),self.label('spear_projectile_main_'));self.assertEqual(self.rom.word(base+24),0x80167c04)
        for offset in (28,32,36,40,48):self.assertEqual(self.rom.word(base+offset),self.label('remove_'))
        self.assertEqual(self.rom.word(base+44),self.label('spear_reflect_'))
        cpu.run(self.label('remove_'),a0=W);self.assertEqual(cpu.r[2],1)

    def test_sword_commits_jumps_single_launch_both_facings_then_helpless_and_landing(self):
        for facing in (-1,1):
            cpu=self.fixture();cpu.write(FP+0x44,facing);self.start(cpu,'sword_ground_');self.assertEqual(cpu.read(FP+0x148,1),2)
            self.frame(cpu,'sword_main_',5);self.assertEqual((cpu.float_at(FP+0x48),cpu.float_at(FP+0x4c)),(15*facing,80))
            self.assertEqual(cpu.read(FP+0x148,1),2,'Actual native SetAir must not leave a spare jump')
            cpu.float_at(FP+0x4c,33);self.frame(cpu,'sword_main_',8);self.assertEqual(cpu.float_at(FP+0x4c),33)
            self.frame(cpu,'sword_main_',44);self.assertEqual(cpu.ends[-1][0],'helpless')
            self.assertEqual(cpu.ends[-1][1],(O,float_word(.6),0,1));self.assertEqual(cpu.ends[-1][2],float_word(.7))
            self.start(cpu,'sword_land_');self.assertEqual(cpu.read(FP+0x24),0x3b);self.assertEqual(cpu.read(FP+0x14c),0)
            self.assertEqual(cpu.read(FP+0x148,1),0,'Only actual native grounded landing resets jumps')

    def test_mount_start_run_vulnerable_end_and_air_whiff_use_real_hurtbox_reset(self):
        cpu=self.fixture();original=bytes(cpu.region(FP+0x5bc,44)[0][FP+0x5bc-O:FP+0x5bc-O+44])
        self.start(cpu,'mount_ground_');self.frame(cpu,'mount_main_',5);self.assertEqual(cpu.read(FP+0x184),0)
        self.frame(cpu,'mount_main_',6);self.assertEqual(cpu.read(FP+0x184),1);self.assertTrue(cpu.read(FP+0x18c)&0x20000000)
        for i,value in enumerate(self.props['vehicle']['pelvis_hurt_size']):self.assertAlmostEqual(cpu.float_at(FP+0x5bc+0x20+i*4),value/2,places=3)
        self.frame(cpu,'mount_main_',20);self.assertEqual(cpu.read(FP+0x24),self.run_action)
        self.frame(cpu,'mount_main_',36);self.assertEqual(cpu.read(FP+0x24),self.end_action)
        self.assertEqual(cpu.read(FP+0x184),1);self.frame(cpu,'mount_main_',8)
        self.assertEqual(cpu.read(FP+0x184),0);self.assertFalse(cpu.read(FP+0x18c)&0x20000000)
        self.assertEqual([cpu.float_at(FP+0x5bc+0x20+i*4) for i in range(3)],[20.,30.,40.])
        self.frame(cpu,'mount_main_',24);self.assertEqual(cpu.ends,['wait_or_fall'])
        cpu=self.fixture();self.start(cpu,'mount_air_');self.frame(cpu,'mount_main_',19)
        self.assertEqual(cpu.read(FP+0x184),0);self.assertFalse(cpu.read(FP+0x18c)&0x20000000)

    def test_charge_queries_actual_scaled_footprint_without_ecb_or_armor_writes(self):
        for facing in (-1,1):
            cpu=self.fixture();cpu.write(FP+0x44,facing);self.start(cpu,'mount_ground_');self.frame(cpu,'mount_main_',20)
            # Native ground transfer executes with its actual floor-angle ABI.
            before=bytes(cpu.region(FP+0x78,0xd0)[0][FP+0x78-O:FP+0x78-O+0xd0]);cpu.floor_queries.clear();cpu.wall_queries.clear();cpu.writes.clear()
            self.start(cpu,'mount_physics_')
            self.assertEqual(cpu.float_at(FP+0x60),52);self.assertEqual(cpu.float_at(FP+0x48),52*facing)
            self.assertEqual(len(cpu.floor_queries),3);self.assertEqual(len(cpu.wall_queries),12)
            scale=self.props['default_actor_scale'];distances=self.props['vehicle']['probe_distances']
            self.assertAlmostEqual(cpu.floor_queries[-1][0],(distances[-1]*scale+52)*facing,places=3)
            after=bytes(cpu.region(FP+0x78,0xd0)[0][FP+0x78-O:FP+0x78-O+0xd0]);self.assertEqual(before,after)
            self.assertFalse(any(FP+0x18c<=a<FP+0x194 for a,size in cpu.writes))

    def test_actual_native_project_floor_sign_and_symmetric_scaled_step_limits(self):
        # ProjectFloor returns floorY-probeY and accepts only floors below the
        # probe. A +40 probe and abs distance<=80 therefore admits ±40steps.
        for height,expected in ((-43,False),(-42,True),(0,True),(42,True),(43,False)):
            cpu=self.fixture();cpu.traps.pop(0x800F9348);native_floor_fixture(cpu,height)
            cpu.r[5]=0;cpu.run(self.label('terrain_clear_'),a0=O)
            self.assertEqual(bool(cpu.r[2]),expected,(height,cpu.r[2]))
        cpu=self.fixture();cpu.traps.pop(0x800F9348);native_floor_fixture(cpu,10,moving=(100.,20.))
        pos=0x81011000;distance=pos+16
        for off,value in ((0,100.),(4,42.),(8,0.)):cpu.float_at(pos+off,value)
        cpu.r[5]=0;cpu.r[6]=distance;cpu.r[7]=0;cpu.write(cpu.r[29]+0x10,0)
        cpu.run(0x800F9348,a0=pos)
        self.assertEqual(cpu.r[2],1);self.assertAlmostEqual(cpu.float_at(distance),-12.)

    def test_wall_drop_and_missing_floor_abort_to_finite_dismount(self):
        for reason in ('wall','missing','drop'):
            cpu=self.fixture();self.start(cpu,'mount_ground_');self.frame(cpu,'mount_main_',20)
            if reason=='wall':cpu.traps[0x800F7F00]=lambda c:c.r.__setitem__(2,1)
            elif reason=='missing':cpu.traps[0x800F9348]=lambda c:c.r.__setitem__(2,0)
            else:cpu.traps[0x800F9348]=lambda c:(c.float_at(c.r[6],-200),c.r.__setitem__(2,1))
            self.start(cpu,'mount_physics_');self.assertEqual(cpu.read(FP+0x24),self.end_action)
            self.assertEqual(cpu.float_at(FP+0x60),16);self.frame(cpu,'mount_main_',24);self.assertEqual(cpu.ends,['wait_or_fall'])
        cpu=self.fixture();self.start(cpu,'mount_ground_');cpu.traps[0x800F9348]=lambda c:c.r.__setitem__(2,0)
        self.frame(cpu,'mount_main_',6);self.assertEqual((cpu.read(FP+0x24),cpu.float_at(O+0x78)),(self.end_action,8))
        self.assertEqual(cpu.read(FP+0x184),0)

    def test_ledge_loss_interruption_ko_and_reused_actor_restore_without_resummon(self):
        for status in (0x28,0,0x35):
            cpu=self.fixture();self.start(cpu,'mount_ground_');self.frame(cpu,'mount_main_',20)
            self.start(cpu,'mount_depart_');self.assertEqual(cpu.read(FP+0x24),self.air_end_action)
            self.assertEqual(cpu.read(FP+0x14c),1);self.assertEqual(cpu.read(FP+0x184),0)
            self.start(cpu,'land_');self.assertEqual(cpu.read(FP+0x24),self.air_end_action)
            self.frame(cpu,'mount_main_',24);self.assertEqual(cpu.ends,['wait_or_fall'])
            cpu.r[4]=O;cpu.r[5]=status;cpu.r[6]=0;cpu.r[7]=float_word(1);cpu.run(0x800E6F24,a0=O)
            self.assertFalse(cpu.read(FP+0x18c)&0x20000000);self.assertEqual(cpu.read(FP+0x184),0)
            states=list(cpu.statuses);self.start(cpu,'mount_depart_');self.frame(cpu,'mount_main_',30)
            self.assertEqual(cpu.statuses,states)

    def test_render_variants_are_state_timed_and_both_joint_displays_restore_synchronously(self):
        cpu=self.fixture();base=0x81200000;cpu.write(ROOT_NODE+0x50,0x12340000);cpu.write(HAND+0x50,0x56780000);seen=[]
        cpu.traps[0x800F293C]=lambda c:seen.append((c.read(ROOT_NODE+0x50),c.read(HAND+0x50)))
        variants=self.props['variants']
        for action,frame,hurt,vehicle,hand in ((0xe6,5,0,None,'hand_lance'),(0xe6,6,1,'vehicle_1','hand_lance'),
            (self.run_action,8,1,'vehicle_2','hand_lance'),(self.end_action,7,1,'vehicle_1','hand_lance'),
            (self.end_action,8,0,None,None),(self.air_end_action,0,0,None,None),
            (0xe4,11,0,None,None),(0xe4,12,0,None,'hand_empty'),(0xeb,9,0,None,'hand_sword'),(0x28,12,1,None,None)):
            cpu.write(FP+0x24,action);cpu.write(FP+0x184,hurt);cpu.float_at(O+0x78,frame);self.start(cpu,'display_')
            self.assertEqual(seen[-1],(base+variants[vehicle]['display'] if vehicle else 0x12340000,base+variants[hand]['display'] if hand else 0x56780000))
            self.assertEqual((cpu.read(ROOT_NODE+0x50),cpu.read(HAND+0x50)),(0x12340000,0x56780000))
        cpu.write(FP+8,self.own_id^1);cpu.write(FP+0x928,0);cpu.write(FP+0x8f8,0);cpu.reads.clear();self.start(cpu,'display_')
        self.assertNotIn(FP+0x928,cpu.reads);self.assertNotIn(FP+0x8f8,cpu.reads)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--rom',type=Path);ap.add_argument('--symbols',type=Path);args,remaining=ap.parse_known_args()
    if args.rom and args.symbols:CONFIG=args;CuCompiledTests.__unittest_skip__=False
    unittest.main(argv=[sys.argv[0],*remaining])
