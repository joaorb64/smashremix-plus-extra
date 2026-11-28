"""Six actual captured42 gates; full heap/boot/GPU qualification is separate.

Reads actual captured source-inputs/processed package/ROM/File definitions.
No prospective code, source-fit model or ignored animation fallback is used.
Native initializer tail/DObj construction is an explicit service, matching
the retained legacy tests; new and old initializer code execute before it.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn.hurley_runtime_context_v7 import CapturedHurley
from scripts.cu_chulainn import hurley_contract as C
from scripts.cu_chulainn import hurley_captured_audio_v4 as H
from scripts.rodman.kit_native_fixture import O,FP,fault_context

CONFIG=None


@unittest.skipUnless(CONFIG,'Requires actual fresh complete42 capture and native baseline')
class FreshCapturedHurleyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows={};cls.subject=CapturedHurley(CONFIG.capture,CONFIG.baseline);cls.raw=C.inventory(cls.subject.package)

    def test_01_actual19_Files_source27_and_native12_constructor_bodies(self):
        s=self.subject;self.assertEqual(len(s.resource_rows),19);rows=s.actual_constructor_rows();self.assertEqual(len(rows),12)
        self.assertEqual({(r['facing'],r['actual_native_action'])for r in rows},{(face,a)for face in(-1,1)for a in(0xC1,0xC2,0xC3,0xC4,0xC5,0xC7)})
        self.assertTrue(s.model_processing['comparison']['all_other_bytes_exact']);self.assertTrue(s.main_processing['all_other_bytes_exact']);self.rows[self._testMethodName]=dict(pass_all=True,actual_constructor_rows=rows,actual19_resources=s.resource_rows,actual_model_processing=s.model_processing,actual_Main_processing=s.main_processing)

    def test_02_own_initializer_delegates_old_and_native_tail_preserving_foreign_drawers(self):
        s=self.subject;entry=s.labels['CuHurley.initial_script_'];cell=s.labels['Character.initial_script.table']+s.own_id*4;self.assertEqual(s.rom.word(cell),entry)
        continuation=s.labels['CuSpecials.initial_script_._continue'];word=s.rom.word(continuation)
        self.assertEqual(word>>26,2);native=((continuation+4)&0xF0000000)|((word&0x3FFFFFF)<<2);self.assertEqual(native,s.rom.word(s.labels['Character.initial_script.table']+7*4));rows=[]
        for port in range(4):
            for drawer in(0x800F293C,s.labels['CuSpecials.display_'],0x80112230):
                c=s.fixture(0xA,1);c.write(FP+0xD,port,1);c.write(O+0x2C,drawer);c.r[3]=FP;seen=[]
                def native_tail(state):
                    if state.r[3]!=FP:raise ValueError('Native initializer tail received wrong actual FP')
                    seen.append(state.r[3])
                c.traps[native]=native_tail;c.run(entry,limit=160000);wanted=s.labels['CuHurley.display_']if drawer in(0x800F293C,s.labels['CuSpecials.display_'])else drawer
                self.assertEqual(seen,[FP]);self.assertEqual(c.read(O+0x2C),wanted);self.assertEqual(c.read(O+0x84),FP);self.assertEqual(c.read(FP+4),O)
                rows.append(dict(port=port,prior_drawer=hex(drawer),actual_drawer=hex(wanted),actual_native_tail_FP=hex(seen[0]),compiled_new_and_old_initializers_executed=True,native_tail_DObj_construction_supplied=True))
        self.assertEqual(len(rows),12);self.rows[self._testMethodName]=dict(pass_all=True,initializer_rows=rows,exact_actual_own_table_cell=hex(cell))

    def test_03_full_body_parser_Size_physical_contact_and_group(self):
        self.run_check(H.physical)

    def test_04_reflector_world_geometry_and_owner_lifetime(self):
        self.run_check(H.reflector)

    def test_05_projectile_manager_capabilities_and_overload(self):
        self.run_check(H.routes)

    def test_06_real_victim_damage_priority_group_once_and_miss(self):
        self.run_check(H.victim)

    def run_check(self,function):
        row={};self.rows[self._testMethodName]=row
        try:
            function(self.subject,row);self.assertTrue(row['pass_all'])
        except BaseException:
            cpu=getattr(self.subject,'capture_cpu',None)
            row.update(pass_all=False,exception=traceback.format_exc(),actual_case=getattr(self.subject,'capture_active',None),actual_native_context=None if cpu is None else getattr(cpu,'actual_fault_context',fault_context(cpu,'Actual captured '+function.__name__)))
            raise

    @classmethod
    def tearDownClass(cls):
        if C.inventory(cls.subject.package)!=cls.raw:raise ValueError('Read-only captured checks changed immutable42 inputs')


def main():
    global CONFIG
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing coordinator sole lease required for actual native captured tests')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);CONFIG=a;FreshCapturedHurleyTests.__unittest_skip__=False;start=time.monotonic();result=dict(pass_all=False,complete_hurley_native_qualification=False,source_saved=False)
    try:
        run=unittest.TextTestRunner(stream=sys.stderr,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(FreshCapturedHurleyTests));subject=getattr(FreshCapturedHurleyTests,'subject',None);rows=getattr(FreshCapturedHurleyTests,'rows',{})
        passed={n:r for n,r in rows.items()if r.get('pass_all')};complete=run.wasSuccessful()and run.testsRun==6 and not run.skipped and len(passed)==6
        context=subject.runtime_context_report()if complete else None
        if complete and not context['pass_all']:raise ValueError('Actual production native context must pass')
        result['native_context_v7']=context
        result.update(pass_all=complete,complete_hurley_native_qualification=complete,actual_named_native_cases=sorted('hurley_capture_tests.FreshCapturedHurleyTests.'+n for n in passed),actual_attempted_native_cases=sorted(rows),tests_run=run.testsRun,errors=len(run.errors),failures=len(run.failures),skipped=len(run.skipped),rows=rows,helper_sha256=C.sha(__file__),seconds=time.monotonic()-start)
        if subject is not None:result.update(rom_sha256=subject.build['rom_sha256'],symbols_sha256=subject.build['symbols_sha256'],fighter_id=hex(subject.own_id),source42_RAW=subject.raw,source_sha256=C.SOURCE,actual_resources=19)
        if not complete and subject is not None:
            cpu=getattr(subject,'capture_cpu',None);result.update(last_actual_case=getattr(subject,'capture_active',None),last_actual_native_context=None if cpu is None else fault_context(cpu,'Actual captured hurley gate failure'))
        result['remaining_compiled_gates']=['Actual original29 source/native checks, full heap/boot/resource reconciliation; GPU/VI/live gameplay remain separate']
        result['qualification_scope']='Six bounded actual captured19-File methods only; no whole-game, heap/boot, GPU or manual acceptance from these methods alone'
        (out/'native-hurley-capture.json').write_bytes(C.encode(result))
        if not result['pass_all']:raise ValueError('All six actual captured19/constructor/initializer/combat methods must complete without skips')
    except BaseException:
        result.update(pass_all=False,exception=traceback.format_exc());(out/'native-hurley-capture.json').write_bytes(C.encode(result));(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
