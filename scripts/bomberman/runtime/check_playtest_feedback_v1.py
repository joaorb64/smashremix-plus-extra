"""Execute the compiled feedback callbacks with explicit factory/map services.

Native gravity, attack publication, item state changes and visual phases run
captured instructions. These controls do not claim a GPU/gameplay pass.
"""
from pathlib import Path
import argparse,importlib.util,json,os,struct,sys,unittest
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
spec=importlib.util.spec_from_file_location('bom_feedback_base',ROOT/'tests/test_bomberman_runtime.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
# Full29 uses the native Boot DMA source at 0x03C00000 and the explicitly
# identified ED40 SRAM96 header. Preserve SSB's normal revision validation.
from tests.test_css_preview_runtime import CssRom
from tests.css_native_files import compiled_file_table
from scripts.bomberman import bomb_floor, bomb_tilt, bomb_wick
class FeedbackRom(CssRom):
    def offset(self,address):
        # Keep the original callback fixture's overlay/math mappings while
        # deriving the custom-code DMA source from this exact ROM's Boot.
        if 0x8013D930<=address<0x80190000:return address-0x800855C0
        if 0x800C7A00<=address<0x800C7C98:return address-0x80084620
        return super().offset(address)
B.CompiledRom=FeedbackRom
B.SSBtbl=SimpleNamespace(fromROM=lambda image:compiled_file_table(SimpleNamespace(data=bytes(image.rom))))

class Feedback(B.BombermanRuntimeTests):
    __unittest_skip__=False
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        digest = bomb_floor.sha(bytes(cls.table[cls.bomb_id].extract('data')))
        cls.seated = {bomb_floor.R9_BOMB: False, bomb_floor.R10_BOMB: True,
                      bomb_wick.R12_BOMB: True, bomb_tilt.R14_BOMB: True}[digest]
        cls.ground_scale = bomb_floor.GROUND_SCALE if cls.seated else 1.75
        cls.air_scales = (1.16, 1.40) if cls.seated else (1.45, 1.75)
        cls.bounds = bomb_floor.BOUNDS if cls.seated else bomb_floor.R9_BOUNDS
    def test_ground_drop_and_air_drop_vectors_have_no_forward_throw(self):
        for air in (False,True):
            c=self.fixture(air=air);made=self.constructor(c);self.effects(c)
            c.r[5]=1;c.run(self.label('release_','BombermanBomb'),a0=B.O,limit=100000)
            self.assertEqual(made[0]['vel'],(0.,-8.,0.))
            self.assertEqual(made[0]['pos'][1], 72. if self.seated and not air else 140.)
            self.assertEqual(c.read(c.read(c.r[2]+0x84)+0x358),0)
    def test_feedback_real_factory_publishes_contact_callbacks_and_enlarged_bounds(self):
        c=self.fixture();processes=self.native_constructor_services(c);self.effects(c)
        def visible_node(q):
            desc=q.r[5]
            self.assertEqual(q.read(desc),0);self.assertEqual(q.read(desc+4),0)
            self.assertEqual(q.read(desc+44),1);self.assertEqual(q.read(desc+88),0x12)
            desc+=44
            q.write(B.IBASE+0x74,B.DOBJ);q.write(B.DOBJ+4,B.IBASE);q.write(B.DOBJ+0x14,1)
            q.write(B.DOBJ+0x50,q.read(desc+4))
            for i in range(3):
                for dst,src in ((0x1C,8),(0x30,20),(0x40,32)):
                    q.write(B.DOBJ+dst+4*i,q.read(desc+src+4*i))
        c.traps[0x8000F720]=visible_node # GC/node allocation service, not Item construction.
        for i,value in enumerate((180.,250.,0.,26.,44.,0.)):c.float_at(B.TOP+i*4,value)
        c.r[5]=self.label('item_info_array','BombermanBomb');c.r[6]=B.TOP;c.r[7]=B.TOP+12
        c.run(self.label('spawn_','BombermanBomb'),a0=B.O,limit=100000)
        self.assertEqual(c.r[2],B.IBASE);self.assertEqual(c.read(B.IT+0x2D4),B.BOMB+0x40)
        self.assertEqual(c.read(B.IT+0x380),self.label('explode_','BombermanBomb'))
        self.assertEqual(c.read(B.IT+0x384),self.label('explode_','BombermanBomb'))
        self.assertEqual(c.read(B.IT+0x2C0),180);self.assertEqual(len(processes),3)
        self.assertTrue(self.air_scales[0]-1e-5<=c.float_at(B.DOBJ+0x40)<=self.air_scales[1]+1e-5)

    def test_feedback_lob_uses_native_gravity_and_arms_contact_on_both_facings(self):
        for facing in (-1,1):
            c=self.fixture(facing=facing);made=self.constructor(c);self.effects(c)
            c.r[5]=0;c.run(self.label('release_','BombermanBomb'),a0=B.O,limit=100000)
            self.assertEqual(made[0]['vel'],(26.*facing,44.,0.))
            item=c.r[2];ip=c.read(item+0x84)
            self.assertEqual(c.read(ip+0x358),1);self.assertNotEqual(c.read(ip+0x10C),0)
            self.assertEqual(c.read(ip+0x110),1)
            velocities=[]
            for tick in range(40):
                c.run(self.label('main_','BombermanBomb'),a0=item,limit=100000)
                velocities.append(c.float_at(ip+0x30))
            self.assertAlmostEqual(velocities[0],42.5)
            self.assertTrue(any(v>0 for v in velocities)and any(v<0 for v in velocities))
            self.assertEqual(c.read(ip+0x350),0)

    def test_feedback_impact_maps_explode_without_rebound(self):
        for mask in (0x800,0x400,0x1,0x20):
            c=self.fixture();obj,ip,node=self.item(c,ground=False);self.effects(c)
            c.run(self.label('arm_impact_','BombermanBomb'),a0=obj,limit=100000)
            c.traps[0x801737B8]=lambda q:q.write(ip+0x8E,mask,2)
            def rebound(q):raise AssertionError('Neutral B rebounded at impact')
            c.traps[0x801737EC]=rebound
            c.run(self.label('map_','BombermanBomb'),a0=obj,limit=100000)
            self.assertEqual(c.read(ip+0x350),1);self.assertEqual(c.read(ip+0x2C0),18)
            self.assertEqual(c.read(ip+0x110),12);self.assertEqual(c.float_at(ip+0x138),275.)
            self.assertEqual(c.float_at(node+0x40),1.25)

    def test_feedback_down_B_floor_contact_keeps_timed_fuse(self):
        c=self.fixture();obj,ip,node=self.item(c,ground=False);self.effects(c)
        c.traps[0x801737B8]=lambda q:q.write(ip+0x8E,0x800,2)
        c.run(self.label('map_','BombermanBomb'),a0=obj,limit=100000)
        self.assertEqual(c.read(ip+0x350),0);self.assertEqual(c.read(ip+0x2C0),180)
        self.assertEqual(c.read(ip+0x108),0)
        if self.seated:
            self.assertEqual([c.float_at(node+off) for off in (0x40,0x44,0x48)], [self.ground_scale]*3)

    def test_feedback_pulse_and_sizzle_are_instance_local_and_finite(self):
        c=self.fixture();obj,ip,node=self.item(c);sounds=self.effects(c)
        before=bytes(c.read(B.BOMB+i,1)for i in range(len(self.bomb)));scales=[];trace=[]
        for tick in range(179):
            c.run(self.label('main_','BombermanBomb'),a0=obj,limit=100000)
            self.assertEqual(c.read(ip+0x350),0)
            scales.append(c.float_at(node+0x40))
            trace.append(dict(tick=tick,remaining=c.read(ip+0x2C0),scale=scales[-1]))
        self.assertTrue(all(abs(scale-self.ground_scale)<1e-5 for scale in scales))
        self.assertEqual(len(sounds),5)
        c.run(self.label('main_','BombermanBomb'),a0=obj,limit=100000)
        self.assertEqual(len(sounds),6);self.assertEqual(c.float_at(node+0x40),1.25)
        self.assertEqual(c.read(ip+0x350),1)
        outcomes=[];damaging=[];blast=[]
        for tick in range(18):
            damaging.append(c.read(ip+0x10C)!=0)
            blast.append(dict(age=tick,remaining=c.read(ip+0x2C0),scale=c.float_at(node+0x40),
                DL_offset=c.read(node+0x50)-B.BOMB,attack=damaging[-1]))
            c.run(self.label('blast_main_','BombermanBomb'),a0=obj,limit=100000);outcomes.append(c.r[2])
        self.assertEqual(outcomes,[0]*17+[1]);self.assertEqual(sum(damaging),3)
        self.assertEqual(bytes(c.read(B.BOMB+i,1)for i in range(len(self.bomb))),before)
        self.__class__.pulse_trace=trace;self.__class__.blast_trace=blast

    def test_feedback_airborne_fuse_pulse_is_preserved(self):
        c=self.fixture();obj,ip,node=self.item(c,ground=False);self.effects(c);scales=[]
        for _ in range(60):
            c.run(self.label('main_','BombermanBomb'),a0=obj,limit=100000)
            scales.append(c.float_at(node+0x40))
        self.assertAlmostEqual(min(scales),self.air_scales[0],places=5)
        self.assertAlmostEqual(max(scales),self.air_scales[1],places=5)

    def test_feedback_initial_and_state_descriptors_both_have_contact_callbacks(self):
        for scope,offset in [('item_info_array',0x1C),('states',8)]:
            address=self.label(scope,'BombermanBomb')
            self.assertEqual(self.rom.word(address+offset),self.label('explode_','BombermanBomb'))
            self.assertEqual(self.rom.word(address+offset+4),self.label('explode_','BombermanBomb'))
        self.assertEqual(struct.unpack_from('>4h',self.bomb,0x6A), self.bounds)
        self.assertEqual(self.rom.word(self.label('item_info_array','BombermanBomb')+12),
                         0x1C000000 if self.seated else 0x1B000000)

    def test_feedback_both_damage_paths_detonate_only_once(self):
        c=self.fixture();obj,ip,node=self.item(c);sounds=self.effects(c)
        c.run(self.label('arm_impact_','BombermanBomb'),a0=obj,limit=100000)
        self.assertEqual(c.float_at(ip+0x138),96.)
        for _ in range(4):c.run(self.label('explode_','BombermanBomb'),a0=obj,limit=100000)
        self.assertEqual(c.read(ip+0x2C0),18);self.assertEqual(len(sounds),1)
        self.assertEqual(c.read(ip+0x110),12)

def main():
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True)
    p.add_argument('--symbols',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1';B.CONFIG=SimpleNamespace(rom=a.rom,symbols=a.symbols,with_entry=False)
    names=[n for n in dir(Feedback)if n.startswith('test_feedback_')]
    names+=['test_six_inputs_seven_complete_callback_arrays','test_initial_frame_zero_and_terminal_zero_all_six',
        'test_release_once_on_repeated_skipped_and_landing_frames','test_actual_native_event_parser_raises_flag0_at_owned_release_markers',
        'test_pool_failure_consumes_attempt_and_native_constructor_failure',
        'test_ground_drop_and_air_drop_vectors_have_no_forward_throw',
        'test_kick_only_own_grounded_matching_descriptor_preserves_fuse',
        'test_kicked_bomb_fighter_contact_detonates_but_floor_landing_stays_timed',
        'test_down_entry_dry_scan_selects_intentional_kick_without_item_writes',
        'test_selected_kick_whiffs_if_bomb_gone_without_fallback_placement',
        'test_three_bomb_cap_is_per_current_owner_without_persistent_counter',
        'test_jet_launch_steer_thrust_end_and_special_fall_are_finite',
        'test_walkoff_bomb_landing_preserve_release_and_jet_reconsumes_jumps',
        'test_cleanup_actual_native_torso_variant_reset_all_lods_and_interruptions',
        'test_stale_and_foreign_special_callbacks_and_late_cleanup_are_quiet']
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Feedback(n)for n in names))
    a.output.write_text(json.dumps(dict(passed=result.wasSuccessful(),tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),native_callback_evidence=True,
        factory_and_stage_geometry_services_are_boundaries=True,GPU_or_gameplay=False,
        pulse_trace=getattr(Feedback,'pulse_trace',None),blast_trace=getattr(Feedback,'blast_trace',None)),indent=2)+'\n')
    raise SystemExit(not result.wasSuccessful())

if __name__=='__main__':main()
