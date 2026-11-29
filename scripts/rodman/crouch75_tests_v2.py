"""Nine nonstub captured75 methods; original34 public intents run separately."""
import argparse
import os
from pathlib import Path
import sys
import traceback
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.rodman import crouch75_contract as C
from scripts.rodman.crouch75_compiled import CapturedCrouch75
from scripts.rodman.crouch75_player_v2 import CapturedCrouch75Player
from scripts.rodman import crouch75_checks as CHECK
from scripts.rodman import tilt_capture_checks as TILT
from scripts.rodman import crouch_native_checks_v2 as OWN
from scripts.rodman.kit_native_fixture import fault_context

CONFIG=None
RESULT=dict(pass_all=False,rows={})
METHOD_COUNTS=(35,476,144,78,140,40,82,482,258)


class CapturedCrouch75Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONFIG is None:raise RuntimeError('Actual complete75 capture required; no discovery fallback')
        cls.context=CapturedCrouch75(CONFIG.capture);cls.player=CapturedCrouch75Player(cls.context)
        p=cls.context.profile
        f=MF.load(cls.context.package/'main.bin',cls.context.package/'character.bin',
            main_int_head=p['donor']['main']['table_head'],main_ext_head=p['donor']['main']['resource_head'],
            char_int_head=p['donor']['character']['table_head'])
        hi=f.details['hi'];g,_=MF.decode_model(f,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        if len(g.tris)!=1992:raise ValueError('Actual photographed1992 actor required')
        cls.clouds={}
        for tri in g.tris:
            for corner in tri.corners:cls.clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        if not set(cls.clouds)<=set(range(25)):raise ValueError('Actual25 actor owner domain changed')
        cls.clouds={j:np.asarray(sorted(v),float)for j,v in cls.clouds.items()}
        RESULT.update(source_sha256=C.SOURCE,rom_sha256=cls.context.build['rom_sha256'],
            symbols_sha256=cls.context.build['symbols_sha256'],fighter_id=hex(cls.context.own_id),
            all23_actual_resources=cls.context.resource_rows,actual_source_Actions=29,actual_native_clips=20,
            original34_cases_required_separately=True,compiled75_Source_inputs=cls.context.build['source75_RAW'],
            live_gameplay_verified=False)

    def setUp(self):self.cpu=None;self.rows=[]
    def tearDown(self):
        RESULT['rows'][self.id()]=self.rows
        if self.cpu is not None:RESULT['last_native_context']=getattr(self.cpu,'actual_fault_context',None)or fault_context(self.cpu,'last actual compiled75 state; not necessarily a fault')
        (CONFIG.output/'native-crouch75-capture.json').write_bytes(C.encode(RESULT))
    def fixture(self,*args,**kwargs):
        self.cpu=self.player.fixture(*args,**kwargs);return self.cpu

    def test_01_actual23_Files_and12_native_tilt_constructor_bodies(self):CHECK.constructors(self)
    def test_02_retained48_inputs392_body36_finite_Idle_joins(self):TILT.body_input_endpoints(self)
    def test_03_retained144_hand_Size_point_damage_rows(self):TILT.hand_Size(self)
    def test_04_retained78_stock_victim_sweep_and_pair_group_once(self):TILT.victims(self)
    def test_05_actual100_empty_hand_draws40_owner_guards(self):
        OWN.all_display_and_hook(self);self.assertEqual(len(self.rows),140)
    def test_06_actual40_native_physics_map_Fall_routes(self):
        OWN.all_physics_map(self);self.assertEqual(len(self.rows),40)
    def test_07_actual20_compiled_clip_samples22_parameter_bindings(self):CHECK.all_compiled_clips_and_bindings(self)
    def test_08_actual10_crouch_ctors14_inputs426_body6_end26_Wait_rows(self):CHECK.crouch(self)
    def test_09_actual168_hand_Size90_full11_victim_rows(self):CHECK.hand_and_own11(self)


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing sole coordinator lease required')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--smoke-proof',type=Path,required=True);p.add_argument('--smoke-sha256',required=True)
    CONFIG=p.parse_args();CONFIG.output=CONFIG.output.resolve();CONFIG.output.mkdir(parents=True,exist_ok=False)
    smoke=C.read(CONFIG.smoke_proof)
    from scripts.rodman.crouch75_smoke_v2 import SCOPE
    if(C.sha(CONFIG.smoke_proof)!=CONFIG.smoke_sha256 or not smoke['pass_bounded_smoke']
            or smoke['schema']!='rodman-actual75-short-captured-smoke-v1'
            or smoke['actual_scope']!=SCOPE or smoke['full_native9_qualified'] is not False
            or smoke['player_sha256']!=C.sha(ROOT/'scripts/rodman/crouch75_player_v2.py')
            or smoke['reader_sha256']!=C.sha(ROOT/'scripts/rodman/crouch75_compiled.py')
            or smoke['helper_sha256']!=C.sha(ROOT/'scripts/rodman/crouch75_smoke_v2.py')):
        raise ValueError('Actual same-capture short smoke required before full captured9')
    build=C.read(CONFIG.capture/'build.json')
    if smoke['rom_sha256']!=build['rom_sha256']or smoke['symbols_sha256']!=build['symbols_sha256']or smoke['source75_RAW']!=build['source75_RAW']:
        raise ValueError('Actual short smoke does not belong to this capture')
    RESULT['actual_short_smoke_sha256']=CONFIG.smoke_sha256
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(CapturedCrouch75Tests);ids=[t.id()for t in suite]
    try:
        ran=unittest.TextTestRunner(verbosity=2).run(suite)
        good=ran.wasSuccessful()and ran.testsRun==len(ids)==9 and not ran.skipped
        RESULT.update(pass_all=good,actual_cases=ran.testsRun,actual_skips=len(ran.skipped),
            actual_errors=len(ran.errors),actual_failures=len(ran.failures),actual_case_ids=ids,
            helper_sha256=C.sha(__file__),actual_new_compiled75_native9_complete=good,
            boundaries=['All actual23 resources/20clips/22bindings, six retained tilt intents and three complete crouch/resource/own11 scopes.',
                'Actual constructor/player/parser/callback/input/physics/collision/search/stat/group paths; supplied status resource/DObj, decoded caches, terrain/AV/GPU-sink boundaries remain explicit.',
                'NULL pending-status branch remains an explicit resource-service branch as in the reviewed prospective71/73; nonzero C9 native JALR/clear executes.',
                'No GPU/VI/full-battle/knockback/manual gameplay acceptance.'])
        if not good:raise RuntimeError('Actual captured75 native9 incomplete/failed')
    except BaseException:
        RESULT['exception']=traceback.format_exc();(CONFIG.output/'exception.txt').write_text(RESULT['exception'],encoding='utf-8',newline='\n');raise
    finally:(CONFIG.output/'native-crouch75-capture.json').write_bytes(C.encode(RESULT))


if __name__=='__main__':main()
