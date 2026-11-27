"""Read-only captured menu0..5 native body/event/terminal observations.

This first witness authors nothing and does not prescribe a loop duration.
The existing native descriptor/resource fixture supplies each captured menu
row; actual menu setter/Sonic hook, screen updater,25 body scripts and event
parser execute. Color animation and sound IO are declared visual boundaries.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback
from types import SimpleNamespace
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.source_contract import sha
from scripts.blitz_humanoid.profile import chain
import model_files as MF
import figatree as FT

FIXTURE_SHA='69edb876b8e7beb1b9fa4fb93410263ba634fc69ea7a4b54fa84cf55587cac16'
EXPECTED_FILES=(0x5E8,0x1AD,0x1AE,0x1AF,0x1AF,0x1B0)
EXPECTED_EVENTS=(None,[0x08000054,0x38000161,0],[0x08000002,0x38000162,0x08000036,0x38000159,0],[0x08000002,0x38000162,0x08000036,0x38000161,0],[0x08000002,0x38000162,0x08000036,0x38000161,0],[0])
EXPECTED_AUDIO=([],[(84.,353)],[(2.,354),(54.,345)],[(2.,354),(54.,353)],[(2.,354),(54.,353)],[])
CALLBACK=0x81770000


class MenuRom(A.MotionRom):
    @staticmethod
    def offset(address):
        if 0x80390000<=address<0x80400000:return address-0x80288A20
        return A.MotionRom.offset(address)


class Case(A.NativeAirChecks):
    @classmethod
    def setUpClass(cls):
        super().setUpClass();cls.rom=MenuRom(cls.capture/'ssb64asm_extra.z64')
        if not cls.manifest.get('own_taunt')or len(cls.manifest['animations'])!=52:raise ValueError('Use the fresh installed52-clip taunt capture')
        selected=re.findall(r'^\s*select_pose:\s*(\d+)\s*$',(cls.package/'config.yaml').read_text(encoding='utf-8'),re.M)
        if selected!=['4']:raise ValueError('Actual captured selected-pose config changed')
        cls.selected_slot=int(selected[0])
        cls.menu=cls.rom.word(cls.struct+0x68);count_address=cls.rom.word(cls.struct+0x70);cls.menu_count=cls.rom.word(count_address)
        if cls.menu_count!=15:raise ValueError('Actual native menu allocation is not15')
        cls.menu_rows=[dict(slot=i,file=cls.rom.word(cls.menu+i*12),event=cls.rom.word(cls.menu+i*12+4),flags=cls.rom.word(cls.menu+i*12+8))for i in range(15)]
        if tuple(r['file']for r in cls.menu_rows[:6])!=EXPECTED_FILES or any(r['flags']for r in cls.menu_rows[:6]):raise ValueError('Unchanged inherited menu0..5 subject differs')
        if cls.menu_rows[3]|{'slot':4}!=cls.menu_rows[4]:raise ValueError('Actual menu3/4 resource/event alias changed')
        # These are the real screen player and callback dispatch instructions.
        expected={0x80390594:0x0C03820C,0x8039059C:0x0C038472,0x803905A8:0x8DE209D4,0x803905AC:0x50400004,0x803905B4:0x0040F809,0x803905B8:0x8FA40020,0x803905D4:0xAFA00010,0x803905D8:0x24060000}
        for address,word in expected.items():
            if cls.rom.word(address)!=word:raise ValueError('Captured native screen/setter instruction differs: '+hex(address))
        sonic=cls.labels['Sonic.handle_select_anim_'];actual_jump=cls.rom.word(0x803905DC)
        if actual_jump!=0x08000000|((sonic>>2)&0x3FFFFFF)or cls.rom.word(0x803905E0)!=0:raise ValueError('Existing Sonic selection hook changed')
        cls.sonic_hook=sonic;cls.current_input_hashes=json.loads((cls.capture/'source-inputs.json').read_text(encoding='utf-8'))

    def slot(self,action):return'MENU_'+str(action-0x10000)if 0x10000<=action<0x10006 else super().slot(action)

    def binding(self,slot,action=None):
        if not slot.startswith('MENU_'):return super().binding(slot,action)
        index=int(slot[5:]);self.assertIn(index,range(6));row=self.menu_rows[index];self.assertIn(action,(None,0x10000+index));binary=bytes(self.table[row['file']].extract('data'));command=row['event']
        expected=EXPECTED_EVENTS[index]
        if expected is None:self.assertEqual(command,0x80000000)
        else:self.assertEqual([self.rom.word(command+i*4)for i in range(len(expected))],expected)
        return dict(slot=slot,action=0x10000+index,index=index,file=row['file'],command=command if command==0x80000000 else command-A.MOTION,flags=row['flags'],binary=binary,callbacks=[])

    def load(self,c,slot,**kwargs):
        if not slot.startswith('MENU_'):return super().load(c,slot,**kwargs)
        index=int(slot[5:]);status,callback=[self.rom.word(0x80390BE8+index*8+i*4)for i in range(2)];self.assertEqual((status,callback),(0x10000+index,0))
        self.assertEqual(c.read(A.FP+0x20),3) # actual nFTPlayerKindDemo
        super().load(c,slot,**kwargs)
        # Resource/earlier status initialization remains the qualified fixture
        # boundary. The actual generic demo descriptor supplies proc_update;
        # no common gameplay Main/Idle callback is invented for menu statuses.
        c.write(A.FP+0x9D4,callback);c.menu_loads.append(dict(slot=index,status=status,file=self.menu_rows[index]['file'],proc_update=callback,source_descriptor=0x80390BE8+index*8))

    def fixture(self,facing=1):
        c=super().fixture(facing);c.write(A.FP+0x20,3);c.menu_loads=[];c.menu_services=[]
        def color(cpu):self.assertEqual(cpu.r[4],A.O);cpu.menu_services.append(dict(kind='color_animation',clock=cpu.float_at(A.O+0x78)))
        def sound(cpu):cpu.menu_services.append(dict(kind='sound_IO',clock=cpu.float_at(A.O+0x78),fgm=cpu.r[4]));cpu.r[2]=0
        c.traps[0x800E11C8]=color;c.traps[0x800269C0]=sound
        return c


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve all first observations')
    if sha(A.__file__)!=FIXTURE_SHA:raise ValueError('Qualified full-body helper changed')
    A.CONFIG=SimpleNamespace(capture=args.capture);Case.setUpClass();case=Case('test_01_actual11_common_parameter_files_flags_and_callbacks');rows=[];active=None;c=None;error=None
    try:
        fighter=MF.load(case.package/'main.bin',case.package/'character.bin',main_int_head=case.profile['donor']['main']['table_head'],main_ext_head=case.profile['donor']['main']['resource_head'],char_int_head=case.profile['donor']['character']['table_head'])
        for index in range(6):
            active=dict(slot=index,phase='static_duration');row=case.menu_rows[index];resource=case.table[row['file']];binary=bytes(resource.extract('data'));decoded=FT.load(fighter,binary,resource.tbl,row['flags']);frames=decoded['frames'];case.assertLessEqual(frames,360);case.assertGreater(frames,1);case.assertEqual(FT.joint_order(fighter,row['flags']),list(range(4,29)))
            c=case.fixture();active['phase']='actual_screen_setter';c.r[5]=0x10000+index;c.run(0x803905CC,a0=A.O,limit=250000);case.assertEqual(c.read(A.FP+0x24),0x10000+index);case.assertEqual(c.status_requests,[dict(action=0x10000+index,slot='MENU_'+str(index),start=0.,speed=1.,preserve=0)]);case.assertEqual(c.read(A.FP+0x9D4),0)
            clocks=[];first_zero=None;first_pose=[c.float_at(A.NODES+i*0x100+off)for i in range(25)for off in A.TRS]
            clocks.append(dict(update=0,clock=c.float_at(A.O+0x78),status=c.read(A.FP+0x24),proc_update=0,maximum_delta_from_initial=0.))
            active['phase']='actual_screen_full_body_player'
            for update in range(1,frames+3):
                active['update']=update;c.run(0x80390584,a0=A.O,limit=250000);clock=c.float_at(A.O+0x78);pose=[c.float_at(A.NODES+i*0x100+off)for i in range(25)for off in A.TRS];case.assertTrue(math.isfinite(clock)and all(math.isfinite(v)for v in pose));case.assertEqual(c.read(A.FP+0x24),0x10000+index);case.assertEqual(c.read(A.FP+0x9D4),0)
                if clock==0. and first_zero is None:first_zero=update
                clocks.append(dict(update=update,clock=clock,status=c.read(A.FP+0x24),proc_update=0,maximum_delta_from_initial=max(abs(a-b)for a,b in zip(pose,first_pose)),first_body_aobj_wait=hex(c.read(A.AOBJS+8))))
            actual_audio=[(r['clock'],r['fgm'])for r in c.menu_services if r['kind']=='sound_IO']
            for request in actual_audio:case.assertIn(request,EXPECTED_AUDIO[index])
            # Do not assume a resource's terminal clock makes every later
            # asynchronous event reachable. Preserve that finding explicitly.
            unseen=[dict(clock=tick,fgm=fgm)for tick,fgm in EXPECTED_AUDIO[index]if(tick,fgm)not in actual_audio]
            rows.append(dict(slot=index,file_id=row['file'],file_sha256=hashlib.sha256(binary).hexdigest(),native_flags=row['flags'],actual_native_order=list(range(4,29)),resource_parser_frames=frames,resource_parser_loop=decoded['loop'],resource_parser_note=decoded['note'],native_initial_clock=clocks[0]['clock'],first_native_clock_zero_update=first_zero,actual_update_rows=clocks,actual_loads=c.menu_loads,actual_sound_requests=[dict(clock=tick,fgm=fgm)for tick,fgm in actual_audio],declared_commands_not_observed_in_bounded_trace=unseen,actual_screen_proc_update_is_NULL=True,resource_load_and_earlier_status_boundary=True))
        # Positive control proves the actual optional callback branch, in
        # contrast with all six real generic descriptors being NULL.
        active=dict(phase='actual_optional_callback_positive_control');c=case.fixture();c.r[5]=0x10000;c.run(0x803905CC,a0=A.O,limit=250000);calls=[];c.write(A.FP+0x9D4,CALLBACK)
        def callback(cpu):case.assertEqual(cpu.r[4],A.O);calls.append(dict(argument=cpu.r[4],clock=cpu.float_at(A.O+0x78)))
        c.traps[CALLBACK]=callback;c.run(0x80390584,a0=A.O,limit=250000);case.assertEqual(len(calls),1);rows.append(dict(group='optional_screen_callback_positive_control',calls=calls,only_control_replaces_NULL_callback=True))
        case.assertEqual({n:sha(case.package/n)for n in case.current_input_hashes},case.current_input_hashes);active=None
    except Exception as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),active_case=active,pc=None if c is None else hex(c.pc),ra=None if c is None else hex(c.r[31]),arguments=None if c is None else[hex(c.r[i])for i in range(4,8)])
    result=dict(pass_all=error is None,helper_sha256=sha(__file__),qualified_full_body_fixture_sha256=sha(A.__file__),rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(case.package/'source-manifest.json'),actual_menu_count=case.menu_count,actual_menu_table=hex(case.menu),actual_menu_rows=case.menu_rows,actual_selected_slot_from_current_config=case.selected_slot,existing_sonic_hook=hex(case.sonic_hook),aliased3_and4=True,rows=rows,error=error,source_saved=False,production_changed=False,explicit_boundaries=['qualified fighter/GC/descriptor/resource fixture construction','captured menu-row lookup and earlier unrelated SetStatus bookkeeping; actual screen setter and existing Sonic hook execute','generic demo proc_update initialized from actual captured80390BE8 descriptors','actual screen body/events and optional proc_update branch execute; color animation and sound allocation IO are visual services','no screen scheduler, audible device, rendered body/menu acceptance or automatic gameplay Idle transition claim','opening roots E0/E1 and demo9/A are excluded'])
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=result['pass_all'],menu_samples=len(rows),error=error)));raise SystemExit(0 if error is None else 1)


if __name__=='__main__':main()
