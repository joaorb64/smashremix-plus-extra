"""Fresh matched269 compiled arrival Files/begin/native lifecycle; two cases.

No actual actor-constructor, terrain/world geometry or GPU credit is implied.
The 142 predecessor IDs continue in their existing source/native phases.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.drmundo import arrival_entry_capture_v1 as A

CONFIG=None


@unittest.skipUnless(CONFIG,'Requires a fresh actual matched269 --capture')
class MundoArrivalCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case=A.Case();cls.case.fault=None;cls.cpu=None
        cls.mapping=cls.case.prepare_capture(CONFIG.capture,CONFIG.output.parent/'expected-own-begin')
        cls.controls=[];cls.cases=[];cls.rows=cls.terminals=cls.updates=cls.natural_waits=0

    def test_01_actual219_File_rows_dynamic_guarded_begin_and_five_owner_controls(self):
        case=self.case;M,N=A.M,A.N
        self.assertEqual(len(case.entry_original),4)
        for mode in('valid','foreign_kind','FP_owner','GObj_FP','invalid_saved_LR'):
            c=case.fixture(-1);type(self).cpu=c
            c.r[16],c.r[17]=M.FP,M.O;c.write(M.FP+0xB1C,-1);c.write(M.FP+0xB24,1);c.write(M.FP+0x44,0)
            if mode=='foreign_kind':c.write(M.FP+8,case.own_id+1)
            elif mode=='FP_owner':c.write(M.FP+4,M.O+0x100)
            elif mode=='GObj_FP':c.write(M.O+0x84,M.FP+0x100)
            elif mode=='invalid_saved_LR':c.write(M.FP+0xB1C,0)
            stack=c.r[29];c.r[31]=A.STOP;before=len(c.writes)
            c.run(case.compiled_begin,stop_at=N.V.CONTINUE,limit=1000)
            writes=c.writes[before:]
            self.assertEqual(writes,[(M.FP+0x44,4),(M.FP+0xB24,4)]if mode=='valid'else[])
            self.assertEqual((c.r[29],c.r[31],c.r[16],c.r[17]),(stack,A.STOP,M.FP,M.O))
            self.controls.append(dict(mode=mode,writes=writes,actual_compiled_begin=case.compiled_begin))
        self.assertEqual(len(self.controls),5)

    def test_02_full90_30_both_facings_real_hidden_native_END_and_natural_Wait(self):
        case=self.case;M,N=A.M,A.N
        for facing in(-1,1):
            c=case.fixture(facing);type(self).cpu=c;case.map_retained_Idle(c)
            anchor=(900.,135.,0.);heap=c.read(M.FP+0x9D0)
            for axis,value in enumerate(anchor):c.float_at(M.TOP+0x1C+axis*4,value)
            c.write(M.FP+0xEC,73);c.run(0x8013DBE0,a0=M.O,limit=400000)
            rows=[];transitions=[];terminals=[]
            for tick in range(121):
                if tick:
                    previous=c.read(M.FP+0x24)
                    c.run(0x800E0830,a0=M.O,limit=160000);type(self).updates+=1
                    if tick in(90,120):
                        slot='ENTRANCE_ARRIVE'if tick==90 else'ENTRANCE_SETTLE'
                        terminals.append(A.pose(case,c,slot,90 if tick==90 else 30,facing,anchor,heap))
                        self.assertEqual(c.read(M.O+0x78),0)
                    callbacks=N.CALLBACKS[previous]
                    c.run(callbacks[2],a0=M.O,limit=160000);c.run(callbacks[0],a0=M.O,limit=300000)
                    if c.read(M.FP+0x24)!=previous:transitions.append([tick,previous,c.read(M.FP+0x24)])
                slot='ENTRANCE_ARRIVE'if tick<90 else'ENTRANCE_SETTLE'if tick<120 else'IDLE'
                local=tick if tick<90 else tick-90 if tick<120 else 0
                status=(0xE0 if facing==1 else 0xE1)if tick<90 else(0xE2 if facing==1 else 0xE3)if tick<120 else 0xA
                self.assertEqual(c.read(M.FP+0x24),status)
                rows.append(A.pose(case,c,slot,local,facing,anchor,heap));type(self).rows+=1
            self.assertEqual(transitions,[[90,0xE0 if facing==1 else 0xE1,0xE2 if facing==1 else 0xE3],
                [120,0xE2 if facing==1 else 0xE3,0xA]])
            self.assertEqual([r['action']for r in c.entry_requests],[transitions[0][1],transitions[0][2],0xA])
            self.assertTrue(all(r['actual_compiled_File'] and not r['native_File_DMA_lookup_executed']for r in c.entry_requests))
            self.assertEqual([r['kind']for r in c.entry_topology],['GC_DObj_allocate_service','FTParts_free_service',
                'GC_DObj_free_service_after_native_eject'])
            names=('initializer','owned_begin','common_begin','hidden_create','hidden_reparent','hidden_eject','End_setter','Wait')
            self.assertEqual({key:c.entry_native_counts[key]for key in names},{key:1 for key in names})
            self.assertEqual((c.entry_native_counts['Start_main'],c.entry_native_counts['End_main']),(90,30))
            self.assertEqual([r['opcode']for r in c.entry_events],[2,23,0,0,47,0])
            self.assertEqual([r['AObjs_reset']for r in c.entry_resource_resets],[260,260,250])
            type(self).terminals+=len(terminals);type(self).natural_waits+=1
            self.cases.append(dict(facing=facing,rows=rows,terminals=terminals,transitions=transitions,
                actual_requests=c.entry_requests,actual_native_entries=c.entry_native_counts,
                actual_native_events=c.entry_events,resource_resets=c.entry_resource_resets,
                service_callers=c.entry_service_callers,topology=c.entry_topology,
                actual_heap_before_after=[heap,c.read(M.FP+0x9D0)]))
        self.assertEqual((len(self.cases),self.rows,self.terminals,self.updates,self.natural_waits),(2,242,4,240,2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a,rest=p.parse_known_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Root existing shared heavy lease required')
    if a.output.exists():raise FileExistsError('Preserve first compiled entry receipt')
    CONFIG=a;MundoArrivalCompiledTests.__unittest_skip__=False
    started=time.perf_counter();result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result
    T=MundoArrivalCompiledTests;case=getattr(T,'case',None);cpu=getattr(T,'cpu',None)
    record=dict(schema='drmundo-actual-matched269-compiled-entry-v1',pass_all=result.wasSuccessful()and result.testsRun==2 and not result.skipped,
        checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),
        seconds=time.perf_counter()-started,mapping=getattr(T,'mapping',None),controls=getattr(T,'controls',[]),
        cases=getattr(T,'cases',[]),body_rows=getattr(T,'rows',0),terminal_rows=getattr(T,'terminals',0),ordinary_updates=getattr(T,'updates',0),
        actual_natural_Wait_calls=getattr(T,'natural_waits',0),helper_sha256=A.K.sha(__file__),
        successful_ids=unittest.defaultTestLoader.getTestCaseNames(T) if result.wasSuccessful()else[],
        role_observations=25*(getattr(T,'rows',0)+getattr(T,'terminals',0)),
        complete_actor_constructor_native_File_DMA_world_cache_terrain_GPU_or_live_accepted=False,
        fault_before_any_restore=None if case is None else case.fault)
    if cpu is not None and not record['pass_all']:record.update(final_PC=cpu.pc,final_registers=cpu.r)
    if case is not None and hasattr(case,'capture_before'):
        record['captured269_inputs_unchanged']=A.K.inventory(case.package)==case.capture_before
        record['pass_all']=record['pass_all'] and record['captured269_inputs_unchanged']
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(A.K.encode(record))
    raise SystemExit(0 if record['pass_all']else 1)
