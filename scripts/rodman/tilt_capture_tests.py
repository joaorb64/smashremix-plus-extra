"""Six actual69 native methods; no source/prospective or skip fallback."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.rodman import tilt_contract as C
from scripts.rodman.tilt_compiled import CapturedTilts
from scripts.rodman.tilt_captured_player import CapturedTiltPlayer
from scripts.rodman import tilt_capture_checks as CHECK
from scripts.rodman.kit_native_fixture import fault_context

CONFIG=None
RESULT=dict(pass_all=False,rows={})


class CapturedTiltTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONFIG is None:raise RuntimeError('Explicit actual compiled69 capture required; no discovery acceptance')
        cls.context=CapturedTilts(CONFIG.capture);cls.player=CapturedTiltPlayer(cls.context)
        p=cls.context.profile;f=MF.load(cls.context.package/'main.bin',cls.context.package/'character.bin',main_int_head=p['donor']['main']['table_head'],main_ext_head=p['donor']['main']['resource_head'],char_int_head=p['donor']['character']['table_head'])
        hi=f.details['hi'];g,_=MF.decode_model(f,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        if len(g.tris)!=1992:raise ValueError('Actual photographed1992 actor required')
        cls.clouds={}
        for t in g.tris:
            for corner in t.corners:cls.clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        cls.clouds={j:np.asarray(sorted(q),float)for j,q in cls.clouds.items()}
        RESULT.update(source_sha256=C.SOURCE,rom_sha256=cls.context.build['rom_sha256'],symbols_sha256=cls.context.build['symbols_sha256'],
                      fighter_id=hex(cls.context.own_id),all19_actual_resources=cls.context.resource_rows,actual_source_Actions=25,actual_native_clips=16,
                      original34_cases_required_separately=True,compiled69_Source_inputs=cls.context.build['source69_RAW'],live_gameplay_verified=False)

    def setUp(self):self.cpu=None;self.rows=[]
    def tearDown(self):
        RESULT['rows'][self.id()]=self.rows
        if self.cpu is not None:RESULT['last_native_context']=getattr(self.cpu,'actual_fault_context',None)or fault_context(self.cpu,'last actual captured tilt state; not necessarily a fault')
        (CONFIG.output/'native-tilt-capture.json').write_bytes(C.encode(RESULT))
    def fixture(self,*args,**kwargs):
        self.cpu=self.player.fixture(*args,**kwargs);return self.cpu

    def test_01_actual19_Files_and12_native_angle_constructor_bodies(self):
        self.assertEqual(len(self.context.resource_rows),19);self.assertEqual(len(self.context.binding_rows),12);self.assertEqual(len(self.context.tilt_rows),6)
        CHECK.constructors(self)
    def test_02_actual48_inputs_392_body_events_and36_finite_Idle_joins(self):CHECK.body_input_endpoints(self)
    def test_03_actual144_hand_Size_point_cloud_and_damage_coefficients(self):CHECK.hand_Size(self)
    def test_04_actual78_victim_sweep_damage_statistics_and_pair_group_once(self):CHECK.victims(self)
    def test_05_actual60_empty_hand_draws_and24_unrelated_hook_guards(self):CHECK.ordinary_display_and_hook(self)
    def test_06_actual24_native_ground_physics_map_and_Fall_transitions(self):CHECK.physics_map(self)


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing coordinator sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    CONFIG.output=CONFIG.output.resolve();CONFIG.output.mkdir(parents=True,exist_ok=False)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(CapturedTiltTests);ids=[t.id()for t in suite]
    try:
        run=unittest.TextTestRunner(verbosity=2).run(suite)
        RESULT.update(pass_all=run.wasSuccessful()and run.testsRun==len(ids)==6 and not run.skipped,actual_case_ids=ids,actual_cases=run.testsRun,
                      actual_skips=len(run.skipped),actual_errors=len(run.errors),actual_failures=len(run.failures),helper_sha256=C.sha(__file__),
                      actual_new_compiled69_native6_complete=run.wasSuccessful()and run.testsRun==6 and not run.skipped,
                      boundaries=['Actual full69/File19/resource16 native body/input/constructor/hand/Size/victim/group/display-delegate/physics/map gates only',
                                  'DObj/status resource construction, decoded matrix caches, stock0 one-unit hurtbox/controlled sweep and coincident pair, fresh stale and verified original AV devices are supplied services',
                                  'Terrain classification is supplied for ground/map controls; actual native callback, Fall constructor/body and SetAir effects execute',
                                  'No new GPU draw/VI, knockback/whole battle or manual gameplay acceptance'])
        if not RESULT['pass_all']:raise RuntimeError('Actual complete new six captured native gates failed/incomplete')
    except BaseException:
        RESULT['exception']=traceback.format_exc();raise
    finally:(CONFIG.output/'native-tilt-capture.json').write_bytes(C.encode(RESULT))


if __name__=='__main__':main()
