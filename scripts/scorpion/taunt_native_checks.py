"""Fresh installed TauntBD body, input, natural-end and positive-voice gates.

Actual current parameters/events,25 native body scripts, native catch/guard
predicates/common terminal callback and bounded real sound cleanup execute.
Resource/GC setup, successful catch/guard constructors, earlier status setup
and sound allocation/stop IO remain explicit services; no audible-play claim.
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

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.source_contract import sha
from scripts.scorpion.taunt_contract import baseline_subject,NATIVE_SHA
from scripts.blitz_humanoid.animation import unpack_pose

CONFIG=None
FIXTURE_SHA='69edb876b8e7beb1b9fa4fb93410263ba634fc69ea7a4b54fa84cf55587cac16'
VOICE,LOOP,MATCH=0x81750000,0x81750100,0x81760000
CALLBACKS=[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8]
EVENTS=[0xBC000003,0x0800000C,0x44000609,0x0800003C,0x58000001,0]


class TauntNativeChecks(A.NativeAirChecks):
    @classmethod
    def setUpClass(cls):
        if sha(A.__file__)!=FIXTURE_SHA:raise ValueError('Qualified full-body fixture changed')
        A.CONFIG=SimpleNamespace(capture=CONFIG.capture);super().setUpClass()
        cls.taunt_proof,cls.prior=baseline_subject(cls.package,cls.manifest)
        cls.rows=[];cls.actual_bindings={}

    def slot(self,action):return'TAUNT'if action==0xBD else super().slot(action)

    def binding(self,slot,action=None):
        if slot!='TAUNT':return super().binding(slot,action)
        self.assertIn(action,(None,0xBD));record=[self.rom.word(0x80128DD8+0xBD*20+i*4)for i in range(5)];index=record[0]>>22;params=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(params+index*12+i*4)for i in range(3)]
        self.assertEqual((index,file,flags),(0xA4,self.files['SCORPION_ANIM_TAUNT'],1));self.assertEqual(record[1:],CALLBACKS);self.assertEqual(command,self.label('taunt','ScorpionTaunt'));self.assertEqual([self.rom.word(command+i*4)for i in range(6)],EVENTS)
        binary=bytes(self.table[file].extract('data'));self.assertEqual(binary,(self.package/'animations/TAUNT.bin').read_bytes());self.assertEqual(hashlib.sha256(binary).hexdigest(),NATIVE_SHA)
        self.actual_bindings[slot]=dict(action=0xBD,index=index,file=file,command=command,flags=flags,callbacks=record[1:],actual_words=EVENTS,sha256=NATIVE_SHA)
        # The qualified fixture adds MOTION to offsets; installed own event
        # data is absolute. Retain its captured address through this adapter.
        return dict(slot=slot,action=0xBD,index=index,file=file,command=command-A.MOTION,flags=flags,binary=binary,callbacks=record[1:])

    def fixture(self,facing=1):
        c=super().fixture(facing);c.map(VOICE,bytes(0x80));c.map(LOOP,bytes(0x80));c.write(VOICE+0x26,1545,2);c.write(LOOP+0x26,7,2);c.voice_events=[];c.normal_cleanup=[]
        def allocation(cpu):
            self.assertEqual(cpu.r[4],1545);cpu.voice_events.append(dict(service='allocate',clock=cpu.float_at(A.O+0x78),fgm=1545,handle=VOICE));cpu.r[2]=VOICE
        def stop(cpu):self.assertIn(cpu.r[4],(VOICE,LOOP));cpu.voice_events.append(dict(service='stop',handle=cpu.r[4]))
        def donor_model(cpu):self.fail('Owned taunt reached donor model swap: '+hex(cpu.r[5]))
        def donor_rumble(cpu):self.fail('Owned taunt reached removed donor rumble')
        c.traps[0x800269C0]=allocation;c.traps[0x80026738]=stop;c.traps[0x800E8C70]=donor_model;c.traps[0x800E806C]=donor_rumble
        c.map(0x800A4AD0,b'\x16');c.map(0x800A50E8,struct.pack('>I',MATCH));c.map(MATCH,bytes(0x40))
        return c

    def normal_cleanup_fragment(self,c,preserve):
        self.assertEqual([self.rom.word(a)for a in(0x800E7240,0x800E72B0,0x800E72B8,0x800E72BC)],[0x320E0800,0x55C00004,0x0C03A079,0x02202025])
        saved=A.snapshot(c)
        try:
            c.r[16]=preserve;c.r[17]=A.FP;c.r[24]=c.read(A.FP+0x191,1);c.r[1]=0;c.run(0x800E7240,stop_at=0x800E72C8,limit=250000)
            c.normal_cleanup.append(dict(preserve=preserve,voice_handle=c.read(A.FP+0xA18),voice_id=c.read(A.FP+0xA1C,2),loop_handle=c.read(A.FP+0xA20)))
        finally:A.restore(c,saved)

    def test_taunt_01_current_parameter_file_event_stream_and_old_callbacks(self):
        self.binding('TAUNT');self.assertEqual(len(self.manifest['animations']),58 if self.manifest.get('own_grounded_entry')else 56 if self.manifest.get('own_menu_presentation')else 52);self.assertEqual(len(self.prior['animations']),51)
        self.assertEqual(self.rom.word(self.labels['Character.on_hit.table']+self.own_id*4),0)
        self.rows.append(dict(group='actual_installed_binding',binding=self.actual_bindings['TAUNT'],callbacks_unchanged=True,no_owned_status_hook=True))

    def test_taunt_02_full61_body_clocks_natural_idle_and_positive_voice(self):
        c=self.fixture();native_status=c.traps[0x800E6F24]
        def status(cpu):
            self.assertEqual(cpu.r[5],0xA);self.normal_cleanup_fragment(cpu,cpu.read(cpu.r[29]+0x10));native_status(cpu)
        c.traps[0x800E6F24]=status;self.load(c,'TAUNT');tracks=self.tracks('TAUNT');idle=self.tracks('IDLE');clocks=[]
        for tick in range(61):
            if tick:self.advance(c)
            error=0.
            for i in range(25):
                values=[c.float_at(A.NODES+i*0x100+off)for off in A.TRS];want=unpack_pose(tracks[i].sample(tick));error=max(error,max(abs(a-b)for a,b in zip(values,want)))
                if tick==0 or tick>=54:self.assertEqual(tracks[i].sample(tick),idle[i].sample(0),(tick,i))
            self.assertLess(error,.0001,(tick,error));before=c.float_at(A.O+0x78)
            # Match the measured stock-clock witness: load0 is recorded,
            # then animation advances before the common update callback.
            # Its terminal-zero predicate is not an initialization service.
            if tick:c.run(0x800D94C4,a0=A.O,limit=250000)
            want_status=0xBD if tick<60 else 0xA;self.assertEqual(c.read(A.FP+0x24),want_status)
            clocks.append(dict(update=tick,actual_resource_clock_before_main=before,status_after=want_status,flag1=c.read(A.FP+0x180),maximum_native_body_trs_error=error))
        self.assertEqual([e for e in c.voice_events if e['service']=='allocate'],[dict(service='allocate',clock=12.,fgm=1545,handle=VOICE)]);self.assertEqual([e for e in c.voice_events if e['service']=='stop'],[])
        self.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(VOICE,1545));self.assertEqual(c.normal_cleanup,[dict(preserve=0,voice_handle=VOICE,voice_id=1545,loop_handle=0)]);self.assertEqual(c.read(A.FP+0xA0C),0)
        self.rows.append(dict(group='installed_full_body_natural60_end',clocks=clocks,native_full_body_count=25,neutral_interval=[54,60],voice_events=c.voice_events,normal_cleanup=c.normal_cleanup,status_requests=c.status_requests,positive_voice_retained_at_actual_terminal_status_request=True))

    def test_taunt_03_actual_flag60_catch_guard_gate_and_no_donor_events(self):
        c=self.fixture(-1);native=self.binding('TAUNT');c.write(A.FP+0x24,0xBD);c.write(A.FP+0x28,0xA4);c.write(A.FP+0x180,0);c.write(A.FP+0x86C,A.MOTION+native['command']);c.float_at(A.FP+0x868,1.);c.float_at(A.TOP+0x78,1.);c.write(A.FP+0x34,60);c.write(A.FP+0x1B4,0x8000,2);c.write(A.FP+0x1B8,0x2000,2)
        requested=[];rows=[]
        def catch(cpu):self.assertEqual(cpu.r[4],A.O);requested.append('catch')
        def guard(cpu):self.assertEqual((cpu.r[4],cpu.r[5]),(A.O,0));requested.append('guard')
        c.traps[0x80149BA8]=catch;c.traps[0x80148BFC]=guard
        for tick in range(62):
            c.float_at(A.O+0x78,float(tick));c.run(0x800E02A8,a0=A.O,limit=250000);flag=c.read(A.FP+0x180);self.assertEqual(flag,int(tick>=60))
            for label,hold,tap,want in(('none',0,0,[]),('guard',0x2000,0,['guard']),('catch',0x2000,0x8000,['catch'])):
                requested.clear();c.write(A.FP+0x1BC,hold,2);c.write(A.FP+0x1BE,tap,2);c.run(0x8014E6A0,a0=A.O,limit=250000);self.assertEqual(requested,want if flag else[]);self.assertEqual(c.read(A.FP+0x24),0xBD)
                rows.append(dict(event_clock=tick,flag1=flag,input=label,requested_status=list(requested)))
        self.assertEqual(c.voice_events,[dict(service='allocate',clock=12.,fgm=1545,handle=VOICE)])
        self.rows.append(dict(group='actual_installed_input_predicates',facing=-1,rows=rows,voice_events=c.voice_events,successful_status_construction_boundary=True,full_game_scheduler_order_not_claimed=True))

    def test_taunt_04_installed_positive_voice_actual_status_damage_and_recycled_handle(self):
        self.assertEqual([self.rom.word(a)for a in(0x800E8114,0x800E8118,0x800E8120,0x800E81C0,0x800E81C4,0x800E81CC)],[0xACC20A18,0x944F0026,0xA4CF0A1C,0xACC20A20,0x94580026,0xA4D80A24])
        for preserve in(0,0x800):
            c=self.fixture();self.load(c,'TAUNT')
            for tick in range(1,13):self.advance(c)
            self.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(VOICE,1545));c.write(A.FP+0xA20,LOOP);c.write(A.FP+0xA24,7,2);self.normal_cleanup_fragment(c,preserve)
            self.assertEqual(c.normal_cleanup, [dict(preserve=preserve,voice_handle=VOICE,voice_id=1545,loop_handle=LOOP if preserve else 0)])
            stack=c.r[29];c.run(0x800E823C,a0=A.O,stop_at=0x800E8254,limit=250000);self.assertEqual(c.r[29],stack-0x20);self.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(0,0));self.assertEqual([e['handle']for e in c.voice_events if e['service']=='stop'],[VOICE]if preserve else[LOOP,VOICE])
            self.rows.append(dict(group='actual_installed_voice_damage',preserve_flags=preserve,voice_events=c.voice_events,normal_cleanup=c.normal_cleanup,actual_onhit_peach_and_voice_stop_executed=True,voice_reference_after_damage=0))
        c=self.fixture();self.load(c,'TAUNT')
        for tick in range(1,13):self.advance(c)
        c.write(VOICE+0x26,1546,2);c.run(0x800E8138,a0=A.FP,limit=250000);self.assertEqual([e for e in c.voice_events if e['service']=='stop'],[]);self.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(0,0));self.rows.append(dict(group='installed_voice_recycled_handle_negative',stopped_handles=[],voice_reference_after=0))


TESTS=[n for n in TauntNativeChecks.__dict__ if n.startswith('test_taunt_')]


def receipt(result):
    return dict(pass_all=result.wasSuccessful()and not result.skipped,checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),helper_sha256=sha(__file__),qualified_full_body_fixture_sha256=sha(A.__file__),rom_sha256=sha(CONFIG.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(CONFIG.capture/'inputs/source-manifest.json'),actual_bindings=getattr(TauntNativeChecks,'actual_bindings',{}),rows=getattr(TauntNativeChecks,'rows',[]),explicit_boundaries=['qualified fighter/resource/GC/descriptor/cache construction','absolute own-event address adapted to existing fixture resource lookup','successful native catch/guard status constructors; predicates and flag parser execute','earlier unrelated SetStatus setup/resource selection; actual normal-cleanup7240..72C8 executes at native terminal request','non-NULL sound allocation/stop IO; no device/sample progression or full scheduler claim','damage entry823C..8254 executes actual OnHit/Peach/voice-stop before separate proc_damage dispatch','terrain/map physics unchanged and separately preserved; not simulated here'],audible_playback_verified=False,live_gameplay_verified=False)


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve every earlier native capture')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(TauntNativeChecks(n)for n in TESTS));record=receipt(result);CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if record['pass_all']else 1)


if __name__=='__main__':main()
