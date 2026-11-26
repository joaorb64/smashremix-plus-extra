"""Native ice-shot format and bounded compiled callback/freeze checks."""
import os
import math
import struct
import unittest
from pathlib import Path
from scripts.subzero.ice_move import projectile_bytes,move_data,HITBOX,SLOTS,DURATION,RELEASE
from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
from scripts.blitz_humanoid.profile import chain,target


class IceDataTests(unittest.TestCase):
    def test_native_weapon_bytes_have_real_freezing_type_and_qualifying_knockback(self):
        data=projectile_bytes();fields=decode_wpattributes_bitfields(data)
        self.assertEqual(fields['element'],5);self.assertEqual(fields['damage'],8)
        self.assertEqual(fields['knockback_scale'],0)
        self.assertGreater(fields['knockback_base'],43.75)
        self.assertTrue(all(fields[name] for name in ('can_shield','can_reflect','can_absorb')))
        self.assertEqual(chain(data,0),[0,target(data,0)+36])

    def test_events_reject_looped_missing_or_divergent_source_markers(self):
        def fixture():return {slot:dict(report=dict(loop=False,duration_ticks=44,source_fps=60,source_start=0),
            markers=[('ICE_RELEASE',16)]) for slot in SLOTS}
        self.assertIn(b'RELEASE_FRAME(16)',move_data(fixture()))
        for change in ('loop','release','duration'):
            data=fixture()
            if change=='loop':data[SLOTS[0]]['report']['loop']=True
            elif change=='release':data[SLOTS[1]]['markers']=[('ICE_RELEASE',17)]
            else:data[SLOTS[0]]['report']['duration_ticks']=43
            with self.assertRaises(ValueError):move_data(data)


ROM=os.getenv('SUBZERO_ICE_ROM');SYMBOLS=os.getenv('SUBZERO_ICE_SYMBOLS')
from tests.blitz_mips import CompiledRom,Mips,symbols,float_word
GOBJ,PLAYER,WP_GOBJ,WP,DOBJ,REFLECTOR,REFLECTOR_FP,REFLECT_HITBOX=(0x81000000,0x81001000,0x81004000,0x81005000,0x81006000,0x81008000,0x81009000,0x8100A000)
FT_TOP,FT_ATTR=0x8100B000,0x8100C000


class IceMips(Mips):
    def ordinary(self,pc):
        ins=self.read(pc,instruction=True)
        if ins>>26==0 and ins&63==27:
            a,b=self.r[ins>>21&31],self.r[ins>>16&31]
            if not b:raise AssertionError('Division by zero')
            self.lo,self.hi=a//b,a%b;return
        return super().ordinary(pc)


@unittest.skipUnless(ROM and SYMBOLS,'Set matching SUBZERO_ICE_ROM and SUBZERO_ICE_SYMBOLS')
class IceCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=CompiledRom(ROM);cls.labels=symbols(SYMBOLS)
        cls.own_id=cls.rom.fighter_id(cls.labels['Character.SUBZERO_character_struct'])

    def fixture(self):
        cpu=IceMips(self.rom);cpu.map(GOBJ,bytes(0x10000))
        cpu.write(GOBJ+0x84,PLAYER);cpu.write(WP_GOBJ+0x84,WP);cpu.write(WP_GOBJ+0x74,DOBJ)
        cpu.write(GOBJ,0x3E8);cpu.write(GOBJ+0x74,FT_TOP);cpu.write(PLAYER+4,GOBJ)
        cpu.write(PLAYER+8,self.own_id);cpu.write(PLAYER+0x24,0xE4);cpu.write(PLAYER+0x8E8,FT_TOP);cpu.write(PLAYER+0x9C8,FT_ATTR)
        cpu.write(PLAYER+0xA0C,self.labels['SubZeroIce.cleanup_']);cpu.float_at(FT_TOP+0x78,1.)
        cpu.write(PLAYER+0x184,0x535A4943) # owned live-cast marker installed by actual initializer
        import json
        package=Path(ROM).parent/'source-inputs'
        if not package.is_dir():package=Path(__file__).resolve().parents[1]/'extra_characters/SubZero'
        profile=json.loads((package/'profile.json').read_text());offset=profile['engine']['attribute_offset']
        cpu.map(FT_ATTR,(package/'main.bin').read_bytes()[offset:offset+profile['engine']['attribute_size']])
        # Real native hitbox reset/parser reaches these declared mutable
        # per-port arrays. Preserve exact captured initialization, no RAM/code
        # blanket or replacement of actual native reset instructions.
        for name,size in [('Command.hitbox_direction_.apply_direction_.p1_hitbox_dir',64),
            ('Command.set_hitbox_fgm_.apply_fgm_.p1_hitbox_fgm',32),
            ('Command.set_hitbox_hitlag_mul.p1_hitbox',32),('Command.set_hitbox_di_mul.p1_hitbox',32)]:
            address=self.labels[name];cpu.map(address,self.rom.block(address,size))
        cpu.write(PLAYER+0x928,DOBJ);cpu.write(WP+8,GOBJ);cpu.write(WP+0x18,1)
        cpu.map(self.labels['Freeze.entries'],bytes(8*0x3C))
        cpu.map(0x8003B6E4,struct.pack('>I',1000))
        return cpu

    def test_release_is_consumed_once_across_hitlag_and_skipped_frames(self):
        cpu=self.fixture();shots=[]
        cpu.traps[self.labels['SubZeroIce.fire_']]=lambda c:shots.append(c.read(PLAYER+0x17C))
        cpu.traps[0x800DEE54]=lambda c:None
        for frame in (1,15,18,18,19,35,44):
            cpu.float_at(GOBJ+0x78,frame);cpu.run(self.labels['SubZeroIce.main_'],a0=GOBJ)
        self.assertEqual(shots,[1])
        cpu.write(PLAYER+0x24,0xE) # native NEW status is written before proc_status
        cpu.run(self.labels['SubZeroIce.cleanup_'],a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER+0x17C),0)

    def test_real_freeze_hooks_are_installed_in_scoped_rom(self):
        for address,name in ((0x800D79F0,'init_fighter_'),(0x80141560,'damage_status_start_'),(0x800E642C,'damage_processed_')):
            self.assertEqual(self.rom.word(address),0x08000000|((self.labels['Freeze.'+name]>>2)&0x03FFFFFF))
        self.assertIn('Freeze.TEXTURES.FILE.ptr',self.labels)

    def test_launch_constructor_abi_both_facings_and_failed_allocation(self):
        for facing in (-1,1):
            cpu=self.fixture();cpu.write(WP+0x18,facing);cpu.r[17]=0x12345678
            def muzzle(c):
                for offset,value in ((0,400),(4,1300),(8,7)):c.float_at(c.r[5]+offset,value)
            def construct(c):
                self.assertEqual(c.r[17],PLAYER);self.assertEqual(c.r[4],GOBJ)
                self.assertEqual(c.r[5],self.labels['SubZeroIce.projectile']);c.r[2]=WP_GOBJ
            cpu.traps[0x800EDF24]=muzzle;cpu.traps[0x801655C8]=construct
            cpu.run(self.labels['SubZeroIce.fire_'],a0=GOBJ)
            self.assertEqual(cpu.float_at(WP+0x20),facing*75)
            self.assertEqual(cpu.read(WP+0x268),60);self.assertEqual(cpu.r[17],0x12345678)
            cpu.traps[0x801655C8]=lambda c:c.r.__setitem__(2,0)
            cpu.run(self.labels['SubZeroIce.fire_'],a0=GOBJ)

    def test_kinetic_transition_preserves_release_and_native_weapon_lifetime(self):
        cpu=self.fixture();cpu.write(PLAYER+0x17C,1)
        cpu.traps[0x800DEEC8]=lambda c:c.write(c.r[4]+0x14C,1)
        cpu.traps[0x800DEE98]=lambda c:c.write(c.r[4]+0x14C,0)
        for name in ('depart_','land_'):
            cpu.run(self.labels['SubZeroIce.'+name],a0=GOBJ);self.assertEqual(cpu.read(PLAYER+0x17C),1)
        cpu.write(WP+0x268,2)
        cpu.run(self.labels['SubZeroIce.projectile_main_'],a0=WP_GOBJ);self.assertEqual(cpu.r[2],0)
        cpu.run(self.labels['SubZeroIce.projectile_main_'],a0=WP_GOBJ);self.assertEqual(cpu.r[2],1)

    def test_native_reflector_callback_accepts_real_reflector_abi_and_keeps_lifetime(self):
        cpu=self.fixture();cpu.write(REFLECTOR+0x84,REFLECTOR_FP)
        cpu.write(REFLECTOR_FP+0x44,-1);cpu.write(REFLECTOR_FP+0x850,REFLECT_HITBOX)
        cpu.write(WP+8,REFLECTOR);cpu.write(WP+0x268,60);cpu.float_at(WP+0x20,75)
        cpu.traps[0x8001863C]=lambda c:c.f.__setitem__(0,float_word(math.atan2(c.float_at(WP+0x24),c.float_at(WP+0x20))))
        cpu.run(0x80168A14,a0=WP_GOBJ)
        self.assertEqual(cpu.float_at(WP+0x20),-75)
        self.assertEqual(cpu.read(WP+0x268),60);self.assertEqual(cpu.r[2],0)
        # The native contact dispatcher already changed owner/team before this
        # callback. No original-owner or visual-spin state is retained here.
        self.assertEqual(cpu.read(WP+8),REFLECTOR)

    def test_stage_and_interaction_descriptor_use_native_gobj_callbacks(self):
        address=self.labels['SubZeroIce.projectile']
        self.assertEqual(self.rom.word(address+0x18),0x80167C04)
        self.assertEqual(self.rom.word(address+0x2C),0x80168A14)
        self.assertEqual(self.rom.word(address+0x30),self.labels['SubZeroIce.remove_'])
        # Native wpMapTestAllCheckCollEnd reads a weapon GObj and delegates
        # swept stage geometry to wpMapTestAll. Geometry is an explicit boundary.
        for collision in (False,True):
            cpu=self.fixture()
            def sweep(c):
                self.assertEqual(tuple(c.r[4:8]),(WP+0x2C,0x80167B8C,WP_GOBJ,0))
                c.r[2]=int(collision)
            cpu.traps[0x800DA034]=sweep
            cpu.run(0x80167C04,a0=WP_GOBJ)
            self.assertEqual(bool(cpu.r[2]),collision)

    def test_real_freeze_damage_hook_routes_zero_percent_hit_and_respects_immunity(self):
        for blocked in (None,'low_knockback','other_element','captured','immune'):
            cpu=self.fixture();entered=[]
            cpu.write(PLAYER+0x2C,8);cpu.write(PLAYER+0x7F0,8);cpu.write(PLAYER+0x7F8,5)
            cpu.float_at(PLAYER+0x7E0,40 if blocked=='low_knockback' else 60)
            if blocked=='other_element':cpu.write(PLAYER+0x7F8,0)
            if blocked=='captured':cpu.write(PLAYER+0x844,REFLECTOR)
            if blocked=='immune':
                entry=self.labels['Freeze.entries'];cpu.write(entry,PLAYER);cpu.write(entry+0xC,990);cpu.write(entry+0x14,-1)
            cpu.traps[self.labels['Freeze.enter_']]=lambda c:entered.append((c.r[4],c.r[5]))
            cpu.run(self.labels['Freeze.on_damage_'],a0=GOBJ)
            self.assertEqual(entered,[(GOBJ,48)] if blocked is None else [])

    def test_real_freeze_entry_installs_input_lock_physics_and_escape_timer(self):
        cpu=self.fixture();calls=[]
        cpu.traps[0x800E6F24]=lambda c:calls.append(('status',c.r[5],c.r[7]))
        cpu.traps[0x8014E3EC]=lambda c:c.write(c.r[4]+0x26C,c.r[5])
        cpu.traps[0x800E8098]=lambda c:calls.append(('immune',c.r[5]))
        for name in ('make_effect_','apply_spin_'):cpu.traps[self.labels['Freeze.'+name]]=lambda c:None
        cpu.traps[0x800269C0]=lambda c:None;cpu.r[5]=48
        cpu.run(self.labels['Freeze.enter_'],a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER+0x9D4),self.labels['Freeze.frozen_update_'])
        self.assertEqual(cpu.read(PLAYER+0x9E0),self.labels['Freeze.frozen_physics_'])
        self.assertEqual(cpu.read(PLAYER+0x9DC),0);self.assertEqual(cpu.read(PLAYER+0x26C),48)
        self.assertIn(('immune',0x3F),calls);self.assertEqual(calls[0][2],0)

    def test_real_frozen_update_counts_down_mash_and_thaws(self):
        for mash in (False,True):
            cpu=self.fixture();ended=[];cpu.write(PLAYER+0x26C,20 if mash else 1)
            def update(c):
                if mash:c.write(PLAYER+0x26C,18);c.write(PLAYER+0x270,0x100,2)
            cpu.traps[0x8014E400]=update
            cpu.traps[self.labels['Freeze.shatter_']]=lambda c:ended.append('shatter')
            cpu.traps[0x800DEEC8]=lambda c:ended.append('air')
            cpu.traps[0x8013F9E0]=lambda c:ended.append('fall')
            cpu.run(self.labels['Freeze.frozen_update_'],a0=GOBJ)
            if mash:self.assertEqual(cpu.read(PLAYER+0x26C),8);self.assertEqual(ended,[])
            else:self.assertEqual(ended,['shatter','air','fall']);self.assertEqual(cpu.float_at(PLAYER+0x4C),60)


if __name__=='__main__':unittest.main()
