"""Six actual compiled-entry gates; native File/body/root/initializer stay real.

Explicit boundaries: GC DObj/XObj pools, resource DMA setup, earlier status
loading, GC display-queue IO, and unrelated damage/KO/respawn body resources.
Native reset/hidden cleanup executes after NEWstatus for those departures.
No car/audio/rumble/GPU service may be reached by the new quiet entry.
"""
import argparse,json,math,os,struct,sys,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.entrance_data import ENTRY,NATIVE_FLAGS
from scripts.scorpion.entrance_contract import NATIVE_SHA
from scripts.scorpion.motion_contract import json_record
from scripts.scorpion.audit_specials import matrix
from scripts.scorpion.source_contract import sha
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from blitz_mips import signed
CONFIG=None
TESTS=('test_01_actual_four_entry_rows_two_Files_flags_events_and_native_callbacks',
       'test_02_actual_right_native90_30_Idle_body_anchor_and_cleanup',
       'test_03_actual_left_native90_30_Idle_body_anchor_and_cleanup',
       'test_04_actual_compiled_begin_five_reciprocal_ownership_controls',
       'test_05_native_NEWstatus_damage_KO_respawn_cleanup_and_reentry',
       'test_06_actual_Size_both_facings_neutral_root_and_body_once_scale')
DISCOVERY_TESTS=('test_compiled_four_rows_two_files_and_native_callbacks',
                 'test_actual_right90_30_Idle_body_anchor_cleanup',
                 'test_actual_left90_30_Idle_body_anchor_cleanup',
                 'test_compiled_begin_five_reciprocal_ownership_controls',
                 'test_NEWstatus_damage_KO_respawn_cleanup_and_reentry',
                 'test_native_Size_both_facings_root_and_once_scale')
ROLES={a:'ENTRY_'+hex(a)[2:].upper()for a in range(0xE0,0xE4)}


class NativeEntryChecks(A.NativeAirChecks):
    @classmethod
    def setUpClass(cls):
        A.CONFIG=SimpleNamespace(capture=CONFIG.capture);A.NativeAirChecks.setUpClass.__func__(cls)
        if not cls.manifest.get('own_grounded_entry'):raise ValueError('Fresh compiled181-file entry capture required')
        cls.entry_proof=json.loads((cls.package/'entrance-source.json').read_text(encoding='utf-8'));cls.entry_author=json_record(cls.entry_proof,'authoring');cls.entry_bindings=[];cls.entry_rows=[];cls.entry_controls=[];cls.entry_departures=[];cls.entry_sizes=[]
        matches=[v for n,v in cls.labels.items()if n.endswith('.ScorpionEntrance.begin_')]
        if len(matches)!=1:raise ValueError('Actual compiled own begin label is absent/ambiguous')
        cls.begin=matches[0];cls.expected_tracks={s:decode_tracks(bytes.fromhex(cls.entry_proof['strict_body_hex'][s]),26)for s in ENTRY};cls.expected_tracks['IDLE']=decode_tracks((cls.package/'animations/IDLE.bin').read_bytes(),26)

    def slot(self,action):return ROLES[action]if action in ROLES else super().slot(action)

    def binding(self,slot,action=None):
        if not slot.startswith('ENTRY_'):return super().binding(slot,action)
        action=next(a for a,n in ROLES.items()if n==slot);record=[self.rom.word(self.labels['Character.SCORPION_action_array']+(action-0xDC)*20+i*4)for i in range(5)];index=record[0]>>22;params=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(params+index*12+i*4)for i in range(3)];role='ENTRY_START'if action in(0xE0,0xE1)else'ENTRY_END';binary=bytes(self.table[file].extract('data'));event='start_moves'if role=='ENTRY_START'else'end_moves';events=[v for n,v in self.labels.items()if n.endswith('.ScorpionEntrance.'+event)]
        self.assertEqual(len(events),1);self.assertEqual((index,file,command,flags),(0xC7+action-0xE0,self.files['SCORPION_ANIM_'+role],events[0],NATIVE_FLAGS));self.assertEqual(record[1:],[0x8013DF7C if role=='ENTRY_START'else 0x8013DA94,0,0x8013DB2C,0x800DE348]);self.assertEqual(binary,(self.package/'animations'/f'{role}.bin').read_bytes());self.assertEqual(__import__('hashlib').sha256(binary).hexdigest(),NATIVE_SHA[role]);self.assertEqual(tuple(self.rom.word(command+i*4)for i in range(3 if role=='ENTRY_START'else 1)),(0x08000001,0x5C000001,0)if role=='ENTRY_START'else(0,))
        return dict(slot=slot,role=role,action=action,index=index,file=file,command=command,flags=flags,binary=binary,callbacks=record[1:])

    def load(self,c,slot,*,action=None,speed=1.,start=0.):
        if not slot.startswith('ENTRY_'):return super().load(c,slot,action=action,speed=speed,start=start)
        row=self.binding(slot,action);array,unused=FT.pointer_array(row['binary'],self.table[row['file']].tbl);self.assertEqual(len(array),26);self.assertTrue(all(p is not None for p in array));saved=A.snapshot(c)
        try:
            c.map(A.SCRIPTS,row['binary'])
            for i,pointer in enumerate(array):c.write(A.ARRAY+i*4,A.SCRIPTS+pointer)
            c.write(A.FP+0x9CC,A.ARRAY);c.write(A.FP+0x28,row['index']);c.write(A.PARAM+8,row['flags']);c.r[29]-=0x100;c.r[17]=A.FP;c.r[16]=A.O;c.r[11]=row['action'];self.assertEqual(c.rom.word(0x800E6F9C),0xAE2B0024);c.ordinary(0x800E6F9C);c.run(0x800E7178,stop_at=0x800E719C);c.write(c.r[29]+0x24,A.PARAM);c.run(0x800E75A8,stop_at=0x800E766C,limit=120000);c.write(A.HNODE+0x6C,A.AOBJS+25*10*0x24)
            c.r[17]=A.FP;c.write(c.r[29]+0x84,A.ATTR);c.write(c.r[29]+0x90,A.O);c.float_at(c.r[29]+0x98,start);c.float_at(c.r[29]+0x9C,speed);c.run(0x800E766C,stop_at=0x800E7848,limit=180000)
            # New parameter data contains an actual compiled owned pointer,
            # not an offset into the inherited donor move resource.
            self.assertGreater(row['command'],0x80000000);c.write(A.FP+0x86C,row['command']);c.float_at(A.FP+0x868,speed);c.run(0x800E0830,a0=A.O,limit=180000);c.air_slot=slot
        finally:A.restore(c,saved)

    def reset_flags(self,c,preserve):
        c.r[17]=A.FP;c.r[16]=preserve;c.run(0x800E7110,stop_at=0x800E714C,limit=250000);c.r[24]=c.read(A.FP+0x191,1);c.r[1]=0;c.run(0x800E7240,stop_at=0x800E72C8,limit=250000)

    def fixture(self,facing=1):
        c=super().fixture(facing);original=c.traps[0x800E6F24];match=0x81740000;c.map(0x800A4AD0,b'\x16');c.map(0x800A50E8,match.to_bytes(4,'big'));c.map(match,bytes(0x40));self.assertEqual(self.rom.word(0x800D7EEC),0xA3200016);c.write(A.FP+0x16,0,1);c.entry_cleanup=[];c.entry_display_queue=[]
        def status(cpu):
            saved=A.snapshot(cpu);action=cpu.r[5];preserve=cpu.read(cpu.r[29]+0x10);cpu.write(A.FP+0x24,action)
            try:self.reset_flags(cpu,preserve);cpu.entry_cleanup.append(action)
            finally:A.restore(cpu,saved)
            original(cpu)
        c.traps[0x800E6F24]=status
        def forbidden(cpu):raise AssertionError('Quiet own entry reached donor car/audio/rumble: '+hex(cpu.pc))
        for address in(0x8010356C,0x800269C0,0x80115530):c.traps[address]=forbidden
        def display(cpu):self.assertEqual((cpu.r[4],cpu.r[5],cpu.r[31]),(A.O,9,0x800E829C));cpu.entry_display_queue.append(dict(link=9,clock=cpu.float_at(A.O+0x78),actual_FP_link_store=True))
        c.traps[0x8000A0D0]=display
        return c

    def enter(self,c,anchor=(900.,135.,0.),floor=73):
        for i,value in enumerate(anchor):c.float_at(A.TOP+0x1C+i*4,value)
        c.write(A.FP+0xEC,floor);c.run(0x8013DBE0,a0=A.O,limit=300000)

    def body_error(self,c,role,tick):return max(abs(c.float_at(A.NODES+i*0x100+off)-v)for i in range(25)for off,v in zip(A.TRS,unpack_pose(self.expected_tracks[role][i].sample(tick))))

    def check_chain(self,facing):
        c=self.fixture(facing);self.enter(c);rows=[];transitions=[]
        for tick in range(121):
            if tick:
                old=c.read(A.FP+0x24);self.advance(c);row=self.binding(self.slot(old));c.run(row['callbacks'][2],a0=A.O,limit=300000);c.run(row['callbacks'][0],a0=A.O,limit=300000)
                if c.read(A.FP+0x24)!=old:transitions.append([tick,old,c.read(A.FP+0x24)])
            role='ENTRY_START'if tick<90 else'ENTRY_END'if tick<120 else'IDLE';pose_tick=tick if tick<90 else tick-90 if tick<120 else 0;error=self.body_error(c,role,pose_tick);self.assertLess(error,.0001);self.assertEqual(signed(c.read(A.FP+0x44)),facing);self.assertEqual(c.read(A.FP+0xB24),0);self.assertAlmostEqual(c.float_at(A.TOP+0x34),facing*math.pi/2,delta=1e-6);self.assertEqual([c.float_at(A.TOP+0x1C+i*4)for i in range(3)],[900.,135.,0.])
            if tick<120:self.assertEqual(c.read(A.FP+0x8EC),A.HNODE);self.assertEqual(tuple(c.float_at(A.HNODE+off)for off in A.TRS),(0.,0.,0.,0.,0.,0.,1.,1.,1.))
            else:self.assertEqual((c.read(A.FP+0x8EC),c.read(A.FP+0x14C),c.read(A.FP+0xB20)),(0,0,73));self.assertEqual(c.read(A.FP+0x191,1)&0x4F,0);self.assertEqual(c.read(A.FP+0x18E,1)&0x90,0)
            rows.append(dict(update=tick,role=role,pose_tick=pose_tick,status=hex(c.read(A.FP+0x24)),maximum_body_TRS_error=error,TopN_TRS=[c.float_at(A.TOP+off)for off in A.TRS],saved_LR=signed(c.read(A.FP+0xB1C)),B24=c.read(A.FP+0xB24),TransN=c.read(A.FP+0x8EC),visibility_flags=[c.read(A.FP+0x18C+i,1)for i in range(16)]))
        self.assertEqual(transitions,[[90,0xE0 if facing==1 else 0xE1,0xE2 if facing==1 else 0xE3],[120,0xE2 if facing==1 else 0xE3,10]]);self.entry_rows.append(dict(facing=facing,rows=rows,transitions=transitions,actual_native_flag_reset_actions=c.entry_cleanup,GC_display_queue_IO=c.entry_display_queue))

    def test_01_actual_four_entry_rows_two_Files_flags_events_and_native_callbacks(self):
        self.assertEqual([self.rom.word(self.labels['Character.entry_action.table']+self.own_id*8+i*4)for i in range(2)],[0xE0,0xE1]);self.assertEqual(self.rom.word(self.labels['Character.entry_script.table']+self.own_id*4),self.begin)
        for action,slot in ROLES.items():self.entry_bindings.append({k:v for k,v in self.binding(slot,action).items()if k!='binary'})
        self.assertEqual(len(self.entry_bindings),4);self.assertEqual(len({r['file']for r in self.entry_bindings}),2)

    def test_02_actual_right_native90_30_Idle_body_anchor_and_cleanup(self):self.check_chain(1)
    def test_03_actual_left_native90_30_Idle_body_anchor_and_cleanup(self):self.check_chain(-1)

    def test_04_actual_compiled_begin_five_reciprocal_ownership_controls(self):
        for mode in('none','kind','FP_owner','GObj_FP','saved_LR'):
            c=self.fixture(-1);c.r[16]=A.FP;c.r[17]=A.O;c.write(A.FP+0xB1C,-1);c.write(A.FP+0xB24,1);c.write(A.FP+0x44,0)
            if mode=='kind':c.write(A.FP+8,self.own_id+1)
            elif mode=='FP_owner':c.write(A.FP+4,A.O+0x100)
            elif mode=='GObj_FP':c.write(A.O+0x84,A.FP+0x100)
            elif mode=='saved_LR':c.write(A.FP+0xB1C,0)
            before=len(c.writes);c.run(self.begin,stop_at=0x8013DD68,limit=1000);writes=c.writes[before:];self.assertEqual(writes,[(A.FP+0x44,4),(A.FP+0xB24,4)]if mode=='none'else[]);self.entry_controls.append(dict(mode=mode,actual_writes=writes))

    def test_05_native_NEWstatus_damage_KO_respawn_cleanup_and_reentry(self):
        for action in(0x28,0,7):
            c=self.fixture(-1);self.enter(c);self.advance(c);self.assertEqual(c.read(A.FP+0x8EC),A.HNODE);saved=A.snapshot(c)
            # Execute the real NEWstatus store/reset/hidden-node selector.
            # Loading the unrelated damage/KO/respawn BODY is the boundary.
            try:
                c.r[17]=A.FP;c.r[11]=action;c.ordinary(0x800E6F9C);self.reset_flags(c,0);c.r[17]=A.FP;c.r[16]=A.O;c.r[29]-=0x100;c.write(A.PARAM+8,0);c.write(c.r[29]+0x24,A.PARAM);c.run(0x800E75A8,stop_at=0x800E766C,limit=180000)
            finally:A.restore(c,saved)
            self.assertEqual(c.read(A.FP+0x24),action);self.assertEqual(c.read(A.FP+0x8EC),0);self.assertEqual(c.read(A.FP+0x191,1)&0x4F,0);self.assertEqual(c.read(A.FP+0x18E,1)&0x90,0)
            self.enter(c,anchor=(700.,160.,0.),floor=81);self.assertEqual(c.read(A.FP+0x24),0xE1);self.assertEqual(c.read(A.FP+0x8EC),A.HNODE);self.assertEqual(c.read(A.FP+0xB24),0);self.assertEqual([c.float_at(A.FP+0x854+i*4)for i in range(3)],[700.,160.,0.]);self.entry_departures.append(dict(NEW_status=action,native_reset_and_hidden_cleanup=True,reentry_E1=True,new_anchor=[700.,160.,0.],unrelated_new_body_resource_loading_boundary=True))

    def test_06_actual_Size_both_facings_neutral_root_and_body_once_scale(self):
        for facing in(-1,1):
            for multiplier in(.5,1.,2.):
                c=self.fixture(facing);A.special.ScorpionSpecialRuntimeTests.actor_size(self,c,multiplier);self.enter(c);scale=self.size*multiplier;self.assertEqual([c.float_at(A.TOP+0x1C+i*4)for i in range(3)],[900.,135.,0.]);self.assertLess(self.body_error(c,'ENTRY_START',0),.0001)
                for value in(c.float_at(A.TOP+0x40+i*4)for i in range(3)):self.assertAlmostEqual(value,scale,places=5)
                self.assertEqual(tuple(c.float_at(A.HNODE+off)for off in A.TRS),(0.,0.,0.,0.,0.,0.,1.,1.,1.));actual=self.world(c);body=self.world(c,with_top=False);prefix=matrix((0.,facing*math.pi/2,0.,900.,135.,0.,scale,scale,scale));error=max(float(np.abs(a-prefix@b).max())for a,b in zip(actual,body));self.assertLess(error,.0001);self.entry_sizes.append(dict(facing=facing,multiplier=multiplier,actual_default_Size=self.size,actual_scale=scale,shared_TopN_prefix_error=error,anchor_unscaled=True,neutral_root_unit_scale=True))


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing single lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve all actual captured native results/failures')
    suite=unittest.TestSuite(NativeEntryChecks(name)for name in TESTS);result=unittest.TextTestRunner(verbosity=2).run(suite)
    bindings=getattr(NativeEntryChecks,'entry_bindings',[]);body=getattr(NativeEntryChecks,'entry_rows',[]);controls=getattr(NativeEntryChecks,'entry_controls',[]);departures=getattr(NativeEntryChecks,'entry_departures',[]);sizes=getattr(NativeEntryChecks,'entry_sizes',[]);actual_body_rows=sum(len(r['rows'])for r in body)
    complete=(len(bindings),actual_body_rows,len(controls),len(departures),len(sizes))==(4,242,5,3,6)
    passed=result.wasSuccessful()and result.testsRun==6 and not result.skipped and not result.errors and not result.failures and complete
    record=dict(pass_all=passed,tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),case_ids=[__name__+'.NativeEntryChecks.'+n for n in TESTS],discovery_case_ids=['test_scorpion_entrance_runtime.ScorpionEntranceRuntimeTests.'+n for n in DISCOVERY_TESTS],fixture_sha256=sha(__file__),bindings=bindings,body_rows=body,actual_body_rows=actual_body_rows,controls=controls,departures=departures,Size_rows=sizes,coverage_complete=complete,actual_compiled_entry_and_File_resources=True,explicit_boundaries=__doc__,live_gameplay_terrain_or_GPU_verified=False);CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if passed else 1)


if __name__=='__main__':main()
