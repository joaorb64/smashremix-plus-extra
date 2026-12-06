"""Fresh own-ROM quiet taunt: real25-body parser, events and common callbacks.

Resource/event selection, DObj/AObj construction and successful status
constructors are declared boundaries. No taunt-specific runtime or scratch
state exists; the original common main/interrupt/physics/map stay installed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_drmundo_motions_runtime as M
from tests import test_drmundo_recovery_runtime as R
from tests import test_drmundo_dash_runtime as D
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.taunt_contract import outer_guard,NATIVE_SHA,SOURCE_SHA,sha,json_bytes
from scripts.drmundo.taunt_moves import CALLBACKS,EVENT_WORDS

CONFIG=None


class TauntMips(D.DashMips):
    def write(self,address,value,size=4):
        if address==R.FP+0x180 and value==1 and size==4 and hasattr(self,'taunt_flag_writes'):
            self.taunt_flag_writes.append(dict(pc=hex(self.pc),clock=self.float_at(R.O+0x78)))
        if address==R.FP+0x180 and value==0 and size==4 and hasattr(self,'taunt_flag_resets'):
            self.taunt_flag_resets.append(hex(self.pc))
        return super().write(address,value,size)


@unittest.skipUnless(CONFIG,'Requires a fresh matching quiet-taunt --rom and --symbols capture')
class MundoTauntCompiledTests(unittest.TestCase):
    body_rows=[];input_rows=[];size_rows=[];reset_rows=[];isolation_rows=[]
    actor_size=M.MundoMotionsCompiledTests.actor_size
    label=M.MundoMotionsCompiledTests.label
    old=M.MundoMotionsCompiledTests.old
    script=M.MundoMotionsCompiledTests.script
    record=M.MundoMotionsCompiledTests.record

    @classmethod
    def setUpClass(cls):
        M.CONFIG=CONFIG;M.MundoMotionsCompiledTests.setUpClass.__func__(cls)
        if not cls.manifest.get('own_taunt'):raise AssertionError('Actual newly compiled253 taunt capture required')
        cls.proof=outer_guard(cls.package,cls.manifest)
        from scripts.drmundo.menu_contract import SOURCE as MENU_SOURCE
        if sha(cls.package/'drmundo.blend')!=(__import__('scripts.drmundo.arrival_package_v1',fromlist=['SOURCE']).SOURCE if cls.manifest.get('own_original_arrival') else MENU_SOURCE if cls.manifest.get('own_menu_acting') else SOURCE_SHA):raise AssertionError('Fresh source identity differs')
        cls.tuning=dict(cls.tuning,TAUNT=dict(action=0xBD),IDLE=dict(action=0xA))
        cls.body_rows=[];cls.input_rows=[];cls.size_rows=[];cls.reset_rows=[];cls.isolation_rows=[]

    def binding(self,slot):
        action=self.tuning[slot]['action'];record=[self.rom.word(self.record(action)+i*4) for i in range(5)];index=record[0]>>22
        array=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(array+index*12+i*4) for i in range(3)]
        payload=bytes(self.table[file].extract('data'))
        self.assertEqual(file,self.files[slot]);self.assertEqual(flags,1);self.assertEqual(payload,(self.package/'animations'/f'{slot}.bin').read_bytes());self.assertEqual((self.table[file].tbl,self.table[file].res),(0,None))
        if slot=='TAUNT':
            self.assertEqual(index,0xA4);self.assertEqual(record[1:],list(CALLBACKS));self.assertEqual(command,self.labels['DrMundoTaunt.taunt']);self.assertEqual(hashlib.sha256(payload).hexdigest(),NATIVE_SHA)
        return dict(index=index,file=file,command=command,flags=flags,binary=payload)

    def fixture(self,facing=1,factor=1.):
        c=M.ordinary(self,'TAUNT',facing,factor);c.__class__=TauntMips;c.taunt_flag_writes=[];c.taunt_flag_resets=[];c.write(R.FP+0x34,60)
        for address,label in ((0x800269C0,'FGM'),(0x800E8C70,'donor model'),(0x800E806C,'rumble')):
            def fail(cpu,label=label):self.fail('Quiet actual compiled script reached '+label)
            c.traps[address]=fail
        return c

    def load(self,c):
        M.load(self,c);c.write(R.FP+0x86C,self.binding('TAUNT')['command']);c.float_at(R.FP+0x868,1.);c.run(0x800E02A8,a0=R.O,limit=120000)

    def error(self,c,tracks,tick):
        return max(max(abs(c.float_at(M.NODES+i*0x100+off)-v) for off,v in zip(M.TRS,unpack_pose(tracks[i].sample(tick)))) for i in range(25))

    def test_01_actual_File_BD_binding_quiet_words_and_native_callbacks(self):
        row=self.binding('TAUNT');words=tuple(self.rom.word(row['command']+i*4) for i in range(3));self.assertEqual(words,EVENT_WORDS)
        self.assertEqual((len(self.manifest['animations']),len(self.manifest['generated_files'])+1),(60 if self.manifest.get('own_original_arrival')else 58 if self.manifest.get('own_menu_acting') else 54,265 if self.manifest.get('own_original_arrival')else 261 if self.manifest.get('own_menu_acting')else 255 if self.manifest.get('own_source_hud') else 253));self.assertEqual(len(self.files),219 if self.manifest.get('own_original_arrival')else 217 if self.manifest.get('own_menu_acting') else 213)
        actual=[self.rom.word(self.record(0xBD)+i*4) for i in range(5)]
        # edit_action_parameters changes no ordinary action callback word.
        self.assertEqual(actual[1:],list(CALLBACKS));self.assertEqual(self.manifest['taunt_authoring']['source_export']['duration_ticks'],60)

    def test_02_full25_native_body_both_facings_finite60_real_Wait_target(self):
        tracks=decode_tracks(self.binding('TAUNT')['binary'],26)
        for facing in (-1,1):
            c=self.fixture(facing);self.load(c);finished=[]
            def wait(cpu):self.assertEqual((cpu.r[4],cpu.r[31]),(R.O,0x800D94AC));finished.append(cpu.float_at(R.O+0x78))
            c.traps[0x8013E1C8]=wait
            for tick in range(61):
                if tick:c.run(0x800E07D4,a0=R.O,limit=120000);c.run(0x800E02A8,a0=R.O,limit=120000)
                error=self.error(c,tracks,tick);self.assertLess(error,.0001);self.assertEqual(c.read(R.FP+0x95C),0);self.assertEqual(c.float_at(R.O+0x78),float(tick) if tick<60 else 0.)
                if tick:c.run(CALLBACKS[0],a0=R.O,limit=120000)
                self.assertEqual(len(finished),int(tick==60));self.assertEqual(c.read(R.FP+0x180),int(tick==60))
                self.body_rows.append(dict(facing=facing,tick=tick,actual25_TRS_error=error,native_clock=c.float_at(R.O+0x78),actual_Wait_requests=len(finished)))
            self.assertEqual(len(c.taunt_flag_writes),1)

    def test_03_actual_quiet_events_and_guard_catch_input_open_only_at60(self):
        for facing in (-1,1):
            c=self.fixture(facing);c.write(R.FP+0x180,0);c.write(R.FP+0x86C,self.binding('TAUNT')['command']);c.float_at(R.FP+0x868,1.);c.write(R.FP+0x1B4,0x8000,2);c.write(R.FP+0x1B8,0x2000,2);requests=[]
            def catch(cpu):self.assertEqual(cpu.r[4],R.O);requests.append('catch')
            def guard(cpu):self.assertEqual((cpu.r[4],cpu.r[5]),(R.O,0));requests.append('guard')
            c.traps[0x80149BA8]=catch;c.traps[0x80148BFC]=guard
            for tick in range(62):
                c.float_at(R.O+0x78,float(tick));c.run(0x800E02A8,a0=R.O,limit=120000);self.assertEqual(c.read(R.FP+0x180),int(tick>=60))
                for label,hold,tap,want in (('none',0,0,[]),('guard',0x2000,0,['guard']),('catch',0x2000,0x8000,['catch'])):
                    requests.clear();c.write(R.FP+0x1BC,hold,2);c.write(R.FP+0x1BE,tap,2);c.run(CALLBACKS[1],a0=R.O,limit=120000);self.assertEqual(requests,want if tick>=60 else [])
                    self.input_rows.append(dict(facing=facing,tick=tick,input=label,flag1=c.read(R.FP+0x180),actual_constructor_requests=list(requests)))
            self.assertEqual(len(c.taunt_flag_writes),1)

    def test_04_actual_optional_Size_initial25_loads_and_no_hidden29(self):
        tracks=decode_tracks(self.binding('TAUNT')['binary'],26)
        for facing in (-1,1):
            for factor in (.5,2.):
                c=self.fixture(facing,factor);self.load(c);error=self.error(c,tracks,0);self.assertLess(error,.0001);self.assertEqual(c.read(R.FP+0x95C),0)
                self.size_rows.append(dict(facing=facing,optional_size=factor,local25_TRS_error=error,actual_native_load=True,world_Size_physics_new_claim=False))

    def test_05_real_entry_tail_clears_poison_and_separate_Idle_body_handoff(self):
        idle=self.binding('IDLE');tracks=decode_tracks(idle['binary'],26)
        for facing in (-1,1):
            for clock in (25,60):
                c=self.fixture(facing);c.write(R.FP+0x180,0x12345678);item=self.labels['Item.taunt_spawn_item'];hook=self.labels['Item.taunt_spawn_item_'];raw=self.rom.block(item,16)
                self.assertEqual(raw,bytes(16));self.assertEqual(self.rom.word(hook),0xAC400180);c.map(item,raw)
                requests=[]
                def status(cpu):
                    self.assertEqual((cpu.r[4],cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(R.O,0xBD,0,0x3F800000,0))
                    M.load(self,cpu);cpu.write(R.FP+0x86C,self.binding('TAUNT')['command']);cpu.float_at(R.FP+0x868,1.);requests.append('BD')
                c.traps[0x800E6F24]=status;sp=c.r[29];c.r[29]-=0x40;c.write(c.r[29]+0x24,R.FP);c.r[2]=R.FP;c.r[4]=R.O
                try:c.run(0x8014E734,stop_at=0x8014E754,limit=120000)
                finally:c.r[29]=sp
                self.assertEqual(requests,['BD']);self.assertEqual(c.read(R.FP+0x180),0);self.assertIn(hex(hook),c.taunt_flag_resets)
                c.run(0x800E02A8,a0=R.O,limit=120000);self.assertEqual(c.read(R.FP+0x180),0)
                # AFTER is a per-parser-call countdown at FP+0x868. Changing
                # the visible animation clock does not advance that timer.
                for event_tick in range(1,clock+1):
                    c.float_at(R.O+0x78,float(event_tick));c.run(0x800E02A8,a0=R.O,limit=120000);self.assertEqual(c.read(R.FP+0x180),int(event_tick>=60))
                # Real reset/load slice with the verified compiled Idle body;
                # generic status construction and event-resource selection
                # remain the same explicit fixture boundary as ordinary25.
                c.motion_slot='IDLE';c.map(M.SCRIPT,idle['binary'])
                for i in range(25):c.write(M.ARRAY+i*4,M.SCRIPT+(int.from_bytes(idle['binary'][i*4:i*4+4],'big')&65535)*4)
                c.write(R.FP+0x28,idle['index']);c.write(R.FP+0x198,idle['flags']);M.load(self,c)
                self.assertEqual(c.read(R.FP+0x24),0xA);self.assertEqual(c.read(R.FP+0x86C),0);self.assertLess(self.error(c,tracks,0),.0001)
                flag=c.read(R.FP+0x180);before=len(c.taunt_flag_writes);c.float_at(R.O+0x78,120.);c.run(0x800E02A8,a0=R.O);self.assertEqual(len(c.taunt_flag_writes),before);self.assertEqual(c.read(R.FP+0x180),flag)
                self.reset_rows.append(dict(facing=facing,old_taunt_clock=clock,actual_event_countdown_calls_after_frame0=clock,actual_entrytail_itemhook_clears_poison=True,actual_clear_PC=hex(hook),no_item_table_actual=True,separate_real25_Idle_reset_load=True,old_taunt_event_not_replayed=True,FP180_clear_not_attributed_to_body_loader=True,full_Idle_or_KO_constructor_executed=False))

    def test_06_actual_event_parser_is_actor_local_and_no_new_cleanup_callback(self):
        c=self.fixture();self.load(c);foreign,fp=0x81400000,0x81401000;c.map(foreign,bytes(0x4000));c.write(foreign+0x84,fp);c.write(fp+4,foreign);c.write(fp+8,0);c.write(fp+0x180,0x12345678);c.write(fp+0x86C,0);c.float_at(fp+0x868,1.)
        data,offset=c.region(fp,0x2000);before=bytes(data[offset:offset+0x2000])
        for event_tick in range(1,61):
            c.float_at(R.O+0x78,float(event_tick));c.run(0x800E02A8,a0=R.O);self.assertEqual(c.read(R.FP+0x180),int(event_tick==60))
        self.assertEqual(bytes(data[offset:offset+0x2000]),before)
        c.float_at(foreign+0x78,60.);c.run(0x800E02A8,a0=foreign);self.assertEqual(c.read(fp+0x180),0x12345678);self.assertEqual(c.read(R.FP+0x180),1)
        self.assertEqual([self.rom.word(self.record(0xBD)+i*4) for i in range(1,5)],list(CALLBACKS))
        self.isolation_rows.append(dict(own_event_uses_actual_FP=True,actual_event_countdown_calls_after_frame0=60,foreign_FP_unchanged=True,foreign_empty_event_no_write=True,no_custom_taunt_callback_or_scratch=True,KO_constructor_executed=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);p.add_argument('--symbols',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a,rest=p.parse_known_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    if a.output.exists():raise FileExistsError('Preserve every native result')
    CONFIG=SimpleNamespace(rom=a.rom.resolve(),symbols=a.symbols.resolve());MundoTauntCompiledTests.__unittest_skip__=False
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(MundoTauntCompiledTests);case_ids=[test.id() for test in suite];result=unittest.TextTestRunner(verbosity=2).run(suite)
    passed=result.wasSuccessful() and result.testsRun==6 and not result.skipped
    receipt=dict(pass_all=passed,checks=result.testsRun,case_ids=case_ids,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),rom_sha256=sha(a.rom),symbols_sha256=sha(a.symbols),fixture_sha256=sha(__file__),
                 body_rows=MundoTauntCompiledTests.body_rows,input_rows=MundoTauntCompiledTests.input_rows,size_rows=MundoTauntCompiledTests.size_rows,reset_rows=MundoTauntCompiledTests.reset_rows,isolation_rows=MundoTauntCompiledTests.isolation_rows,
                 boundaries=['Actual compiled File and BD parameter/quiet words independently verified','Captured ordinary25 descriptors with bounded fixture-created DObj/AObj/FTParts; resource/event selection follows verified compiled fields','Actual native reset/load/player and event/input/common-main execute; graphics cache refresh omitted','Successful Wait/guard/catch constructors are observed service sinks; generic Idle/KO constructors and terrain are not executed','No new cleanup, owner tokens, audio handles or scratch state; existing full-kit interruption/KO/TagTeam proofs remain required','No GPU/audio/manual gameplay proof'],gameplay_verified=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(json_bytes(receipt));raise SystemExit(0 if passed else 1)
