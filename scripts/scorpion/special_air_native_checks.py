"""Fresh-ROM full-body entry/end seams, active poses and real seek28.

Uses the qualified native figure/GC fixture. Only the status loader's choice
of normal versus forward event playback is adapted for the existing nonzero
retract seek, matching the captured SetStatus branch. No production hook or
animation byte is substituted.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion.probe_special_air_continuity import Continuity,SPECIALS,A
from scripts.scorpion.special_air_contract import baseline_subject,NATIVE_SHA
from scripts.scorpion.special_air_data import SPECIAL_AIR
from scripts.scorpion.source_contract import sha,display_triangles
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

CONFIG=None
FIXTURE_SHA='69edb876b8e7beb1b9fa4fb93410263ba634fc69ea7a4b54fa84cf55587cac16'
W,WP=0x81720000,0x81721000


class SpecialAirNativeChecks(Continuity):
    @classmethod
    def setUpClass(cls):
        if sha(A.__file__)!=FIXTURE_SHA:raise ValueError('Qualified full-body fixture changed')
        A.CONFIG=SimpleNamespace(capture=CONFIG.capture);super().setUpClass()
        cls.continuity,cls.prior=baseline_subject(cls.package,cls.manifest)
        cls.native_bindings={};cls.rows=[];cls.clouds={};faces=0
        for i in range(25):
            field=struct.unpack_from('>I',cls.model,cls.profile['descriptor']['high_offset']+i*44+4)[0]
            if not field:continue
            tris=display_triangles(cls.model,(field&65535)*4);faces+=len(tris)
            if tris:cls.clouds[i]=np.asarray(sorted({tuple(v[:3])for tri in tris for v in tri}),float)
        if faces!=741:raise ValueError('Actual741-face attribution differs')
        # Actual normal/forward wrappers call the same animation player and
        # distinct native event schedulers. The SetStatus nonzero branch is
        # retained; this fixture supplies its resource-loading boundary.
        expected={0x800E0838:0x0C0381F5,0x800E0840:0x0C0380AA,
                  0x800E0860:0x0C0381F5,0x800E0868:0x0C03811E}
        for address,word in expected.items():
            if cls.rom.word(address)!=word:raise ValueError('Native normal/forward player call differs at '+hex(address))

    def load(self,c,slot,*,action=None,speed=1.,start=0.):
        if start==0:return super().load(c,slot,action=action,speed=speed,start=start)
        actual_run=c.run;calls=[]
        def forward(entry,*args,**kwargs):
            if entry==0x800E0830:
                # Actual SetStatus sets script_wait=anim_speed-frame_begin.
                # Both special programs are empty, but preserve the real ABI.
                c.float_at(A.FP+0x868,speed-start)
                entry=0x800E0858;calls.append(entry)
            return actual_run(entry,*args,**kwargs)
        c.run=forward
        try:super().load(c,slot,action=action,speed=speed,start=start)
        finally:c.run=actual_run
        self.assertEqual(calls,[0x800E0858]);c.seek_tail_executed=0x800E0858

    def test_continuity_01_actual_bindings_and_complete_active_native_channels(self):
        for slot,row in SPECIAL_AIR.items():
            native=self.binding(slot);self.assertEqual(sha(self.package/'animations'/f'{slot}.bin'),NATIVE_SHA[slot]);self.assertEqual(native['flags'],1)
            new=self.tracks(slot);old=decode_tracks(bytes.fromhex(self.continuity['prior_clip_hex'][slot]),26);begin,end=row['preserved_interval']
            for quarter in range(begin*4,end*4+1):
                for i in range(26):self.assertEqual(new[i].sample(quarter/4),old[i].sample(quarter/4),(slot,quarter,i))
            self.rows.append(dict(group='bindings_and_active_channels',slot=slot,actual_file=native['file'],flags=native['flags'],current_clip_sha256=NATIVE_SHA[slot],retained_old_clip_sha256=self.prior['animations'][slot]['sha256'],quarter_frame_samples=(end-begin)*4+1))

    def natural(self,slot,facing,jumps):
        row=SPECIALS[slot];c=self.fixture(facing);c.write(A.FP+0x14C,1);c.write(A.FP+0x148,jumps,1);fall='FALL'if jumps==1 else'FALL_AERIAL';self.load(c,fall);before=self.world(c,False)
        c.run(self.label(row['initial'],row['scope']),a0=A.O,limit=250000);self.assertEqual(c.read(A.FP+0x24),row['action']);self.assert_pose(c,slot,0);entry=self.delta(before,self.world(c,False));self.assertLessEqual(entry['maximum_actual_vertex_delta_native'],.003)
        clocks=[];active=decode_tracks(bytes.fromhex(self.continuity['prior_clip_hex'][slot]),26);begin,end=SPECIAL_AIR[slot]['preserved_interval'];terminal=None
        for tick in range(row['duration']+1):
            if tick:self.advance(c)
            error=self.assert_pose(c,slot,tick)
            if begin<=tick<=end:
                for i in range(25):
                    for offset,value in zip(A.TRS,unpack_pose(active[i].sample(tick))):self.assertLess(abs(c.float_at(A.NODES+i*0x100+offset)-value),.0001,(slot,tick,i))
            if tick==row['duration']:terminal=self.world(c,False)
            clock=c.float_at(A.O+0x78);self.refresh_cache(c);c.run(self.label(row['main'],row['scope']),a0=A.O,limit=250000)
            want=row['action']if tick<row['duration']else 0x1A if jumps==1 else 0x1B;self.assertEqual(c.read(A.FP+0x24),want);clocks.append(dict(frame=tick,actual_animation_clock=clock,status_after=want,maximum_native_trs_error=error))
        self.assert_pose(c,fall,0);seam=self.delta(terminal,self.world(c,False));self.assertLessEqual(seam['maximum_actual_vertex_delta_native'],.003)
        self.assertEqual(c.read(A.FP+0xA0C),0);self.assertEqual(c.read(A.FP+0x8F0),0);self.assertEqual(c.read(A.FP+0x148,1),jumps)
        self.assertEqual([v['clock']for v in c.weapon_attempts],[12.]if slot=='NSP_AIR'else[12.,18.,24.])
        self.rows.append(dict(group='full_natural_entry_completion',slot=slot,facing=facing,jumps_used=jumps,entry=entry,terminal_to_native_fall=seam,clocks=clocks,status_requests=c.status_requests,cleanup_trace=c.cleanup_trace,exhausted_pool_requests=c.weapon_attempts,world_travel_omitted=True))

    def test_continuity_02_real_spear57_clocks_and_fall_neutral_seams(self):self.natural('NSP_AIR',1,1)

    def test_continuity_03_real_flame49_clocks_three_emissions_and_fall_aerial(self):self.natural('DSP_AIR',-1,2)

    def test_continuity_04_root2_cleanup_and_actual_owned_retract_notification_seek28(self):
        for slot,facing,jumps in(('NSP_AIR',-1,2),('DSP_AIR',1,1)):
            row=SPECIALS[slot];c=self.fixture(facing);c.write(A.FP+0x14C,1);c.write(A.FP+0x148,jumps,1);self.load(c,'AIR_JUMP_B');self.assertEqual(c.read(A.FP+0x8F0),A.HNODE)
            c.run(self.label(row['initial'],row['scope']),a0=A.O,limit=250000);self.assertEqual(c.read(A.FP+0x8F0),0);self.assertEqual(c.read(A.NODES+0x14),A.TOP);self.assert_pose(c,slot,0)
            self.rows.append(dict(group='opposite_facing_root2_cleanup',slot=slot,facing=facing,topology_events=c.topology_events,root_after=0,body_parent=c.read(A.NODES+0x14),arbitrary_mid_backflip_blend_claimed=False))
        c=self.fixture(-1);c.write(A.FP+0x14C,1);c.write(A.FP+0x148,2,1);c.run(self.label('air_initial_','ScorpionSpear'),a0=A.O,limit=250000)
        for tick in range(14):
            if tick:self.advance(c)
            self.refresh_cache(c);c.run(self.label('main_','ScorpionSpear'),a0=A.O,limit=250000)
        # Existing weapon construction is an explicit boundary. The actual
        # reciprocal-owner resolver and notification callback execute below.
        c.map(W,bytes(0x100));c.map(WP,bytes(0x300));c.write(W+0x84,WP);c.write(WP+0x29C,A.O);c.write(WP+0x2B0,A.FP);base=self.label('active_by_port','ScorpionSpear');c.write(base,W);c.write(base+16,A.O)
        c.run(self.label('notify_retract_','ScorpionSpear'),a0=W,limit=250000);self.assertEqual(c.read(A.FP+0x180),1)
        attempts=len(c.weapon_attempts);c.run(self.label('main_','ScorpionSpear'),a0=A.O,limit=250000);self.assertEqual(c.seek_tail_executed,0x800E0858);self.assertEqual(c.float_at(A.O+0x78),28.)
        self.assert_pose(c,'NSP_AIR',28);self.assertEqual((c.read(A.FP+0x17C),c.read(A.FP+0x180),c.read(A.FP+0x184)),(1,2,0));self.assertEqual(c.read(A.FP+0xA0C),self.label('cleanup_','ScorpionSpear'));self.assertEqual((c.read(base),c.read(base+16)),(W,A.O));self.assertEqual(len(c.weapon_attempts),attempts)
        self.rows.append(dict(group='actual_owned_retract_seek',actual_native_forward_tail=c.seek_tail_executed,actual_clock=28.,status_requests=c.status_requests,cleanup_trace=c.cleanup_trace,active_handle_retained=True,duplicate_weapon_allocation=False,reciprocal_weapon_construction_boundary=True))


TESTS=[name for name in SpecialAirNativeChecks.__dict__ if name.startswith('test_continuity_')]


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve earlier continuity capture results')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(SpecialAirNativeChecks(name)for name in TESTS))
    cls=SpecialAirNativeChecks;record=dict(pass_all=result.wasSuccessful(),checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),helper_sha256=sha(__file__),qualified_fixture_sha256=sha(A.__file__),rom_sha256=sha(CONFIG.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(CONFIG.capture/'inputs/source-manifest.json'),actual_model_faces=741,actual_native_bindings=getattr(cls,'native_bindings',{}),rows=getattr(cls,'rows',[]),explicit_boundaries=['qualified native fixture allocation/descriptor/resource/cache and bounded GC pool setup','nonzero SetStatus tail selects actual PlayAnimEventsForward; all native figure/material/event parsers execute','weapon pools exhausted after actual attachment query; one reciprocal notification fixture constructs a preexisting weapon','world/terrain/projectile simulation and arbitrary backflip blending not claimed'],live_gameplay_verified=False)
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if result.wasSuccessful()else 1)


if __name__=='__main__':main()
