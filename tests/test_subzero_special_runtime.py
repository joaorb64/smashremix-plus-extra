"""Captured physical specials: real parser/Size/stale, SetAir/Ground and helpless.

Animation/resource status loading and geometric terrain queries are explicit
boundaries. Native event interpretation, hitbox reset, kinetic transitions and
native helpless initialization execute; no frozen-projectile hook is replaced.
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import unittest
from tests import test_subzero_ice as ice
from tests.blitz_mips import word_float,STACK
from scripts.subzero.special_data import SPECIALS

O,FP,TOP,ATTR=ice.GOBJ,ice.PLAYER,ice.FT_TOP,ice.FT_ATTR
BATTLE,SCRIPT=0x8100D000,0x8100E000


class SpecialMips(ice.IceMips):
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==17 and (word>>21)&31==16 and word&63==36:
            self.pc=pc;self.f[(word>>6)&31]=round(word_float(self.f[(word>>11)&31]))&0xffffffff
        else:super().ordinary(pc)


@unittest.skipUnless(ice.ROM and ice.SYMBOLS,'Set matching SUBZERO_ICE_ROM and SUBZERO_ICE_SYMBOLS')
class SubZeroSpecialCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ice.IceCompiledTests.setUpClass.__func__(cls)
        cls.package=Path(ice.ROM).parent/'source-inputs'
        if not cls.package.is_dir():raise unittest.SkipTest('Historical capture has no frozen physical-kit source inputs')
        cls.manifest=json.loads((cls.package/'export-manifest.json').read_text())
        if not cls.manifest.get('own_specials'):raise unittest.SkipTest('Capture predates physical specials')
        build=json.loads((Path(ice.ROM).parent/'build.json').read_text(encoding='utf-8-sig'))
        for path,key in [(Path(ice.ROM),'rom_sha256'),(Path(ice.SYMBOLS),'symbols_sha256'),(cls.package/'export-manifest.json','source_manifest_sha256')]:
            if hashlib.sha256(path.read_bytes()).hexdigest()!=build[key]:raise AssertionError('Captured physical-kit identity changed: '+key)
        cls.labels['SubZeroSpecials.main_'] # required, never silently skip a missing new runtime

    def label(self,name):return self.labels['SubZeroSpecials.'+name]

    def fixture(self):
        # Reuse the ice fixture's exact native attributes and declared writable
        # per-port Command tables. Extend only actual Size/stale data touched.
        old=ice.IceMips;ice.IceMips=SpecialMips
        try:c=ice.IceCompiledTests.fixture(self)
        finally:ice.IceMips=old
        c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(self.labels['Size.multiplier_table'],struct.pack('>4f',1,1,1,1))
        toggle=self.labels['Toggles.entry_charged_smashes'];c.map(toggle,self.rom.block(toggle,8));c.write(toggle+4,0)
        c.write(FP+0x24,0xE);c.write(FP+0xA0C,0);c.write(FP+0x184,0);c.write(FP+0x44,1)
        c.float_at(FP+0xFC,1.) # actual flat floor normal Y; not a zero-vector terrain fixture
        for engine in range(4,30):c.write(FP+0x8E8+engine*4,ice.DOBJ)
        c.statuses=[];c.map_routes=[];c.physics_routes=[]
        def status(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);action=cpu.r[5];frame=cpu.r[6];old=cpu.read(fp+0xA0C)
            cpu.write(fp+0x24,action) # actual NEW status before old proc_status
            cpu.write(actor+0x78,frame)
            if old:cpu.run(old,a0=actor)
            cpu.run(0x800E8518,a0=actor);cpu.write(fp+0xA0C,0)
            if action in (0xE6,0xE7,0xEB,0xEE,0x3A,0x3B):
                script=self.script(action);cpu.write(fp+0x86C,script);cpu.float_at(fp+0x868,1.)
                cpu.run(0x800E02A8,a0=actor) # actual captured own frame0 interpreter
            c.statuses.append(action)
        def finish(cpu):
            fp=cpu.read(cpu.r[4]+0x84);cpu.r[5]=0x1D if cpu.read(fp+0x14C)else 0xE;cpu.r[6]=0;status(cpu)
        c.traps[0x800E6F24]=status;c.traps[0x800DEE54]=finish
        c.traps[0x800E9814]=lambda cpu:None # native helpless color AV only
        c.traps[0x80165024]=lambda cpu:None # native public helpless reaction AV only
        return c

    def record(self,action):return (0x80128DD8+action*20)if action<0xDC else self.labels['Character.SUBZERO_action_array']+(action-0xDC)*20
    def script(self,action):return self.rom.word(self.labels['Character.SUBZERO_param_array']+(self.rom.word(self.record(action))>>22)*12+4)
    def tick(self,c,tick,parse=False):
        c.float_at(O+0x78,tick)
        if parse:c.run(0x800E02A8,a0=O)
        c.run(self.label('main_'),a0=O)
    def interrupt(self,c,action=0x34):c.r[5]=action;c.r[6]=0;c.run(0x800E6F24,a0=O)

    def test_actual_initial_zero_terminal_zero_and_finite_slide_airwhiff(self):
        for init,action,end,ga in [('slide_ground_',0xE6,40,0),('slide_air_',0xE7,20,1)]:
            c=self.fixture();c.write(FP+0x14C,ga);c.run(self.label(init),a0=O);self.tick(c,0)
            self.assertEqual(c.statuses,[action]);self.tick(c,1);self.tick(c,0)
            self.assertEqual(c.read(FP+0x24),0x1D if ga else 0xE);self.assertEqual(c.read(FP+0x184),0)
            previous=list(c.statuses);self.tick(c,end+100);self.assertEqual(c.statuses,previous)

    def test_slide_speed_facing_once_brake_and_skipped_end_do_not_launch_late(self):
        for facing in (-1,1):
            c=self.fixture();c.write(FP+0x44,facing&0xffffffff);c.run(self.label('slide_ground_'),a0=O)
            for tick in (0,1,5):self.tick(c,tick);self.assertEqual(c.float_at(FP+0x60),0.)
            self.tick(c,6);self.assertEqual(c.float_at(FP+0x60),42.)
            c.run(self.label('physics_'),a0=O) # actual native friction + local-to-world facing transfer
            self.assertTrue(0<c.float_at(FP+0x60)<42);self.assertAlmostEqual(c.float_at(FP+0x48),facing*c.float_at(FP+0x60))
            c.float_at(FP+0x60,17);self.tick(c,6);self.assertEqual(c.float_at(FP+0x60),17.)
            self.tick(c,18);self.assertEqual(c.float_at(FP+0x60),0.);self.tick(c,40);self.assertEqual(c.read(FP+0x24),0xE)
        c=self.fixture();c.run(self.label('slide_ground_'),a0=O);self.tick(c,99)
        self.assertEqual(c.float_at(FP+0x60),0.);self.assertEqual(c.read(FP+0x24),0xE)

    def test_real_setair_after_recovery_launch_and_floor_loss_consumes_jump_byte(self):
        for initializer,ga in [('up_ground_',0),('up_air_',1)]:
            for maximum in (2,5):
                c=self.fixture();c.write(ATTR+0x64,maximum);c.write(FP+0x14C,ga)
                for off,value in ((0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+off,value,1)
                c.run(self.label(initializer),a0=O);self.tick(c,0);self.assertEqual(c.read(FP+0x148,1),maximum)
                c.run(self.label('depart_'),a0=O);self.assertEqual(c.read(FP+0x148,1),maximum)
                self.tick(c,6);self.assertEqual((c.float_at(FP+0x48),c.float_at(FP+0x4C)),(13.,60.))
                self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(1,maximum))
                c.float_at(FP+0x4C,17);self.tick(c,7);self.assertEqual(c.float_at(FP+0x4C),17.)
                self.assertEqual([c.read(FP+o,1)for o in (0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3])

    def test_actual_floor_loss_clears_slide_contact_and_never_launches_airslide(self):
        c=self.fixture();c.run(self.label('slide_ground_'),a0=O)
        for t in range(1,7):self.tick(c,t,True)
        self.assertTrue(c.read(FP+0x294));c.run(self.label('depart_'),a0=O)
        self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C)),(0xE7,1));self.assertEqual(c.read(FP+0x294),0)
        self.assertEqual((c.float_at(FP+0x48),c.float_at(FP+0x60)),(0.,0.));self.tick(c,6)
        self.assertEqual(c.read(FP+0x17C),0);self.tick(c,20);self.assertEqual(c.read(FP+0x24),0x1D)

    def test_actual_native_helpless_and_genuine_landing_reset(self):
        c=self.fixture();c.run(self.label('up_ground_'),a0=O);self.tick(c,38)
        self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C),c.read(FP+0x148,1)),(0x3A,1,c.read(ATTR+0x64)))
        c=self.fixture();c.write(FP+0x14C,1);c.run(self.label('up_air_'),a0=O);c.write(FP+0x148,5,1)
        c.write(FP+0xB18,0x12345678)
        for off,value in ((0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+off,value,1)
        c.run(self.label('land_'),a0=O)
        self.assertEqual((c.read(FP+0x24),c.read(FP+0x14C),c.read(FP+0x148,1)),(0x3B,0,0));self.assertEqual(c.read(FP+0x294),0)
        self.assertEqual(c.read(FP+0xB18),0) # real native landing initializer prevents inherited early interrupts
        self.assertEqual([c.read(FP+o,1)for o in (0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3])

    def test_native_parser_physical_windows_size_once_stale_and_no_freeze(self):
        for action,slot in ((0xE6,'SLIDE_GROUND'),(0xEB,'USP_GROUND'),(0xEE,'USP_AIR')):
            for size in (.7,1.,1.3):
                c=self.fixture();c.float_at(self.labels['Size.multiplier_table'],size)
                c.run(self.label('slide_ground_'if action==0xE6 else'up_air_'if action==0xEE else'up_ground_'),a0=O)
                row=SPECIALS[slot];box=self.manifest['special_geometry']['slide_foot'if action==0xE6 else'rising_hand']
                for t in range(1,row['off']+1):
                    c.run(0x800E02A8,a0=O);active=row['on']<=t<row['off'];self.assertEqual(bool(c.read(FP+0x294)),active,(slot,t,size))
                    if active:
                        base=row['damage']if size==1 else round(row['damage']*word_float(0x3f330000 if size<1 else 0x3fa60000))
                        self.assertEqual(c.read(FP+0x2A0),base);self.assertEqual(c.read(FP+0x2A4),0)
                        self.assertEqual(c.float_at(FP+0x2B8),math.trunc(box['radius']*2*size)/2)
                        self.assertEqual(c.read(FP+0x29C),box['engine_joint']);self.assertEqual(c.read(FP+0x298),0)
                self.assertNotIn(0x800EA54C,c.traps)
        c=self.fixture();c.write(BATTLE+0x80+4*4,1,2);c.write(BATTLE+0x82+4*4,8,2)
        c.r[4:8]=[0,10,1,9];c.run(0x800EA54C);self.assertEqual(c.r[2],8)

    def test_native_map_dispatch_has_finite_callbacks_and_no_persistent_ecb_change(self):
        for init,ga,flags in [('slide_ground_',0,0),('slide_air_',1,0),('up_ground_',0,0),('up_air_',1,1)]:
            c=self.fixture();c.write(FP+0x14C,ga);c.run(self.label(init),a0=O)
            def terrain(cpu):
                c.map_routes.append(tuple(cpu.r[4:8]));cpu.r[2]=int(not ga)
            c.traps[0x800DA034]=terrain # geometric sweep only; actual native wrappers execute
            before=bytes(c.region(FP+0x78,0xAC)[0][c.region(FP+0x78,0xAC)[1]:c.region(FP+0x78,0xAC)[1]+0xAC])
            c.run(self.label('map_'),a0=O);self.assertEqual(c.map_routes,[(FP+0x78,0x800DE45C if ga else 0x800DDC50,O,flags)])
            data,offset=c.region(FP+0x78,0xAC);self.assertEqual(bytes(data[offset:offset+0xAC]),before)
            self.assertEqual(len(c.statuses),1) # floor retained / air has no contact
        # Actual ground wrapper invokes floor-loss once; actual cliff wrapper
        # chooses landing versus ledge based on its real native mask at FP+D2.
        c=self.fixture();c.run(self.label('slide_ground_'),a0=O)
        c.traps[0x800DA034]=lambda cpu:cpu.r.__setitem__(2,0)
        c.run(self.label('map_'),a0=O);self.assertEqual(c.statuses,[0xE6,0xE7])
        for cliff in (False,True):
            c=self.fixture();c.write(FP+0x14C,1);c.run(self.label('up_air_'),a0=O)
            c.write(FP+0xD2,0x1000 if cliff else 0,2);c.traps[0x800DA034]=lambda cpu:cpu.r.__setitem__(2,1)
            def cliff_status(cpu):
                cpu.r[5]=0x54;cpu.r[6]=0;cpu.run(0x800E6F24,a0=O)
            c.traps[0x80144C24]=cliff_status # ledge status/joint animation loading boundary
            c.run(self.label('map_'),a0=O)
            self.assertEqual(c.read(FP+0x24),0x54 if cliff else 0x3B);self.assertEqual(c.read(FP+0x184),0)

    def test_interruption_foreign_stale_callback_and_same_group_cleanup_are_safe(self):
        for init in ('slide_ground_','up_air_'):
            c=self.fixture();c.run(self.label(init),a0=O);self.interrupt(c)
            c.write(FP+0x17C,0x12345678);c.float_at(FP+0x4C,23.)
            for callback in ('main_','cleanup_','depart_','land_','physics_','map_'):
                self.tick(c,99)if callback=='main_'else c.run(self.label(callback),a0=O)
            self.assertEqual((c.read(FP+0x24),c.read(FP+0x17C),c.float_at(FP+0x4C)),(0x34,0x12345678,23.))
        for callback in ('slide_ground_','up_air_','main_','cleanup_'):
            c=self.fixture();c.write(FP+8,0);c.write(FP+0x17C,0x87654321);c.run(self.label(callback),a0=O)
            self.assertEqual(c.read(FP+0x17C),0x87654321);self.assertEqual(c.statuses,[])
        c=self.fixture();c.run(self.label('slide_ground_'),a0=O);c.run(self.label('up_air_'),a0=O)
        c.run(self.label('cleanup_'),a0=O);self.tick(c,6);self.assertEqual(c.float_at(FP+0x4C),60.)
        self.assertEqual(c.r[29],STACK)

    def test_captured_four_routes_and_common_fall_landing_use_exact_owned_events(self):
        for action,slot in ((0xE6,'SLIDE_GROUND'),(0xE7,'SLIDE_AIR_WHIFF'),(0xEB,'USP_GROUND'),(0xEE,'USP_AIR'),(0x3A,'FALL_SPECIAL'),(0x3B,'LANDING_SPECIAL')):
            row=self.record(action)
            if action>=0xDC:self.assertEqual([self.rom.word(row+i*4)for i in range(1,5)],[self.label('main_'),0,self.label('physics_'),self.label('map_')])
            self.assertEqual(self.script(action),self.labels['SubZeroSpecialData.'+slot.lower()])
            param=self.labels['Character.SUBZERO_param_array']+(self.rom.word(row)>>22)*12
            self.assertEqual(self.rom.word(param+8),1)
        for name in ('ground_dsp','air_dsp','ground_usp','air_usp'):
            routine=dict(ground_dsp='slide_ground_',air_dsp='slide_air_',ground_usp='up_ground_',air_usp='up_air_')[name]
            self.assertEqual(self.rom.word(self.labels['Character.'+name+'.table']+self.own_id*4),self.label(routine))

    def test_native_service_actor_replacement_cannot_receive_post_call_writes(self):
        replacement=0x81002000
        for callback,native in [('depart_',0x800DEEC8),('launch_',0x800DEEC8),('land_',0x800DEE98)]:
            c=self.fixture();c.write(FP+0x14C,1 if callback=='land_'else 0);c.run(self.label('up_air_'if callback=='land_'else'up_ground_'),a0=O)
            observed=[]
            def service(cpu):
                del cpu.traps[native];cpu.run(native,a0=FP) # actual original FP kinetic operation
                data,off=cpu.region(FP,0x1000);snapshot=bytearray(data[off:off+0x1000]);snapshot[0x148]=0x77
                cpu.map(replacement,snapshot);cpu.write(O+0x84,replacement);observed.append(bytes(snapshot))
            c.traps[native]=service;c.run(self.label(callback),a0=O)
            self.assertEqual(len(observed),1);data,off=c.region(replacement,0x1000)
            self.assertEqual(bytes(data[off:off+0x1000]),observed[0],callback)
            self.assertNotIn(0x3B,c.statuses);self.assertEqual(c.r[29],STACK)


if __name__=='__main__':unittest.main(verbosity=2)
