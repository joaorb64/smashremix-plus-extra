"""Three actual captured51 native gates; all old26 checks stay separate.

Only actual compiled File/event bindings feed the retained native loops. No
private ASM mapping, old capture9 package, source-study or resource fallback.
"""
import argparse,json,os
from pathlib import Path
import sys,traceback,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.zangief.punch_captured_v3 import CapturedPunch
from scripts.zangief import punch_native_loops_v2 as L
from scripts.zangief import punch_contract_v2 as C
from scripts.rodman.kit_native_fixture import fault_context
CONFIG=None;RESULT={}


class ZangiefPunchCapturedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONFIG is None:raise ValueError('Actual immutable complete51 capture arguments required')
        cls.context=CapturedPunch(CONFIG.capture,CONFIG.baseline)

    def test_01_actual25_Files_complete51_and_all23_bindings(self):
        x=self.context;self.assertEqual(len(x.resource_rows),25);self.assertEqual(len(x.raw),51);self.assertEqual(len(x.tracks),23)
        old_slots=set(json.loads(x.proof['ground_source_RAW'])['animations']);legacy=[r for r in x.resource_rows if r['name']in{'ZANGIEF_MAIN','ZANGIEF_CHARACTER',*('ZANGIEF_ANIM_'+s for s in old_slots)}]
        self.assertEqual(len(legacy),19);self.assertEqual(len(x.resource_rows)-len(legacy),6)
        RESULT[self._testMethodName]=dict(pass_all=True,complete25_resource_rows=x.resource_rows,legacy19_explicit_subset=legacy,actual_source51_RAW=x.raw,actual_fighter_id=hex(x.own_id),private_ASM_overlay=False)

    def test_02_actual_constructor_all_bodies_input_and_two_PauseScript_loops(self):
        r=dict(pass_all=False,constructors=[],body_rows=[],input_rows=[],rapid_rows=[],audio_rows=[]);RESULT[self._testMethodName]=r;L.playback(self.context,r,save)
        self.assertEqual(tuple(len(r[k])for k in('constructors','body_rows','input_rows','rapid_rows')),(12,270,20,2));self.assertTrue(r['pass_all'])

    def test_03_actual_hand_Size_contact_sweep_victim_and_group_once(self):
        r=dict(pass_all=False,contact_rows=[],victim_rows=[]);RESULT[self._testMethodName]=r;L.contacts(self.context,r,save)
        self.assertEqual((len(r['contact_rows']),len(r['victim_rows'])),(138,48));self.assertTrue(r['pass_all'])


def save():
    if CONFIG is not None:
        (CONFIG.output/'native-punch-captured.json').write_bytes(C.encode(dict(pass_all=False,cases=RESULT,actual_capture=str(CONFIG.capture),compiled_resources_only=True,live_gameplay_verified=False)))


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args();CONFIG.output.mkdir(parents=True,exist_ok=False)
    run=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ZangiefPunchCapturedTests));report=dict(schema='zangief-actual51-current-context-A0C-stale24-captured3-v3',pass_all=run.wasSuccessful()and run.testsRun==3 and not run.skipped,cases=RESULT,actual_cases=run.testsRun,skipped=run.skipped,helper_sha256=C.sha(__file__),current_context_short_sha256=C.E.SHORT,current_execution_ready_sha256=C.E.READY_SHA,stock0_one_box_victim_scope=True,own11_victim_scope=False,live_gameplay_verified=False)
    x=getattr(ZangiefPunchCapturedTests,'context',None)
    if x is not None:report.update(actual25_resource_rows=x.resource_rows,source51_RAW=x.raw,actual_fighter_id=hex(x.own_id),actual_ROM_sha256=x.build['rom_sha256'],actual_symbols_sha256=x.build['symbols_sha256'])
    if not report['pass_all']and x is not None and hasattr(x,'last_cpu'):report['native_fault_context']=getattr(x.last_cpu,'actual_fault_context',fault_context(x.last_cpu,'actual compiled51 punch failure'))
    (CONFIG.output/'native-punch-captured.json').write_bytes(C.encode(report))
    if not report['pass_all']:raise RuntimeError('Actual captured punch3 failed; preserve all direct evidence')


if __name__=='__main__':main()
