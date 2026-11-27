"""Own blue MK4 native hidden-root and air-phase preflight; no source writes.

Only captured root programs play here. Full selected-body FK is a rest-cloud
pivot witness, not prospective authored-body playback. Real common setters,
root parser/topology/facing/physics and jump-byte/landing logic execute with
explicit resource, graphics/GC and terrain boundaries.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import numpy as np
import model_files as MF
import figatree as FT
from tests import test_subzero_dash_runtime as dash
from tests import test_subzero_ice as ice
from tests import test_subzero_special_runtime as native
from tests.blitz_mips import signed,float_word,word_float
from tests.test_subzero_motions_runtime import StatusRom
from scripts.subzero.native_specials import local
from scripts.blitz_humanoid.profile import target

O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
HNODE,HPART,XOBJ,BODY=0x81020000,0x81020400,0x81020800,0x81021000
HIDDEN,COMMON,PARAM,AOBJS,SCRIPT,MOTION=0x81200000,0x81201000,0x81202000,0x81203000,0x81204000,0x81310000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class AirRom(StatusRom):
    @staticmethod
    def offset(address):
        if 0x800C8A58<=address<0x800C8B28:return address-0x80084620
        # Actual resident default translation/Euler/scale vectors read by
        # Root2's real ovl0 initializer, not mutable work RAM or new defaults.
        if any(start<=address<start+12 for start in(0x8003B8E0,0x8003B908,0x8003B918)):return address-0x7FFFF400
        return StatusRom.offset(address)


class Case(dash.SubZeroDashCompiledTests):pass


def basic(case,facing):
    c=case.fixture(facing,1.);c.rom=case.rom;c.actual_top_scale=case.actor_size(c,1.);c.write(FP+0xA0C,0);c.write(FP+0xB1C,0);c.requests=[];c.phase_service_calls=[]
    def status(cpu):
        actor=cpu.r[4];case.assertEqual(actor,O);state=cpu.r[5];frame=word_float(cpu.r[6]);rate=word_float(cpu.r[7]);preserve=cpu.read(cpu.r[29]+0x10)
        case.assertEqual(cpu.rom.word(0x800E6F9C),0xAE2B0024);saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
        try:cpu.r[17]=FP;cpu.r[11]=state;cpu.ordinary(0x800E6F9C)
        finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
        cpu.float_at(O+0x78,frame);cpu.requests.append(dict(state=state,start=frame,rate=rate,preserve=preserve))
    c.traps[0x800E6F24]=status
    c.traps[0x800E0830]=lambda cpu:cpu.phase_service_calls.append('resource/body_play_boundary')
    c.traps[0x800F3794]=lambda cpu:cpu.r.__setitem__(2,0) # passive public display check
    return c


def selector(case,c,row,flags):
    case.assertEqual([c.rom.word(a)for a in(0x800E75A8,0x800E75AC,0x800E75B0)],[0x8E2B09CC,0x8FAE0024,0x00008025])
    c.write(FP+0x28,row['index']);c.write(FP+0x9CC,SCRIPT);c.write(PARAM+8,flags);c.write(c.r[29]+0x24,PARAM);c.r[17]=FP;c.run(0x800E75A8,stop_at=0x800E766C,limit=200000)


def root_actor(case,row,program,facing):
    for address,expected in((0x8003B8E0,bytes(12)),(0x8003B908,bytes(12)),(0x8003B918,bytes.fromhex('3f8000003f8000003f800000'))):case.assertEqual(case.rom.block(address,12),expected)
    c=basic(case,facing);c.map(HNODE,bytes(0x300));c.map(HPART,bytes(0x300));c.map(XOBJ,bytes(0x100));c.map(BODY,bytes(0x100));c.map(PARAM,bytes(12));c.map(AOBJS,bytes(10*0x24));c.map(SCRIPT,program)
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x10,BODY);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.write(TOP+0x6C,0);c.float_at(TOP+0x34,facing*math.pi/2)
    c.write(BODY+4,O);c.write(BODY+0x14,TOP);c.write(BODY+0x74,0xFF7FFFFF);c.float_at(BODY+0x78,1.)
    for off in(0x40,0x44,0x48):c.float_at(BODY+off,1.)
    c.write(FP+0x24,row['action']);c.write(FP+0x198,0);c.write(FP+0x14C,0);c.write(FP+0xE,1,1);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    hidden=target(case.main,case.attrs+0x2D0);common=target(case.main,case.attrs+0x2D4);case.assertLessEqual(hidden+0x100,len(case.main));case.assertLessEqual(common+32,len(case.main));c.map(HIDDEN,case.main[hidden:hidden+0x100]);c.map(COMMON,case.main[common-4:common+32]);c.write(ATTR+0x2D0,HIDDEN);c.write(ATTR+0x2D4,COMMON+4)
    case.assertEqual([case.rom.word(a)for a in(0x800EC3F0,0x80130128,0x8013012C,0x80130130,0x80130170)],[0x8C290134,0xFF7FFFFF,0xFEFFFFFF,0xFEAAAAAA,0xFEAAAAAA]);c.map(0x80130100,case.rom.block(0x80130100,0x74));c.root_events=[];c.matrix_allocations=[];c.graphics=[]
    def create(cpu):
        case.assertEqual((cpu.r[4],cpu.r[5]),(O,0));cpu.write(HNODE+4,O);cpu.write(HNODE+0xC,TOP);cpu.write(TOP+8,HNODE);cpu.write(HNODE+0x14,1);cpu.write(HNODE+0x74,0xFF7FFFFF);cpu.float_at(HNODE+0x78,1.)
        for off in(0x40,0x44,0x48):cpu.float_at(HNODE+off,1.)
        cpu.r[2]=HNODE;cpu.root_events.append(('create',HNODE))
    def matrix(cpu):
        case.assertEqual((cpu.r[4],cpu.r[5],cpu.r[6]),(HNODE,0x4B,cpu.read(FP+0x149,1)));cpu.write(HNODE+0x58,XOBJ);cpu.write(XOBJ+4,0x4B,1);cpu.write(XOBJ+5,0,1);cpu.r[2]=XOBJ;cpu.matrix_allocations.append(dict(kind=0x4B,constructor_argument=cpu.r[6]))
    c.traps[0x800092D0]=create;c.traps[0x800D7604]=lambda cpu:cpu.r.__setitem__(2,HPART);c.traps[0x800D767C]=lambda cpu:cpu.root_events.append(('parts_free',cpu.r[4]));c.traps[0x8000948C]=lambda cpu:cpu.root_events.append(('eject',cpu.r[4]));c.traps[0x80008CC0]=matrix;c.traps[0x800EB648]=lambda cpu:None
    c.write(TOP+0x84,HPART+0x100);c.write(HPART+0x100,3);c.write(TOP+0x58,HPART+0x200);c.write(HPART+0x200+5,1,1)
    selector(case,c,row,row['flags']);engine=row['hidden_roots'][0]['engine_joint'];case.assertEqual(c.read(FP+0x8E8+engine*4),HNODE);case.assertEqual(len(c.matrix_allocations),int(engine==2));case.assertEqual((c.read(TOP+0x10),c.read(HNODE+0x10),c.read(BODY+0x14)),(HNODE,BODY,HNODE))
    if engine==1:
        c.r[17]=FP;c.run(0x800E7808,stop_at=0x800E7844,limit=200000);case.assertEqual((c.read(TOP+0x10),c.read(BODY+0x14),c.read(HNODE+0x10)),(BODY,TOP,0))
    for i in range(10):node=AOBJS+i*0x24;c.write(node,node+0x24 if i<9 else 0);c.write(node+4,i+1,1)
    c.write(HNODE+0x6C,AOBJS);c.write(HNODE+0x70,SCRIPT);c.write(HNODE+0x74,0xFEFFFFFF);c.float_at(HNODE+0x7C,0.);c.write(FP+0x198,row['flags'])
    def graphic(cpu):
        clock=cpu.float_at(O+0x78);case.assertEqual(row['action'],0x13);case.assertEqual((cpu.r[31],cpu.r[4]),(0x800DFBC4,O));case.assertLess(cpu.r[6],30);case.assertGreaterEqual(clock,0.);case.assertLessEqual(clock,row['duration_ticks']);cpu.graphics.append(dict(clock=clock,effect=cpu.r[5],joint=cpu.r[6],native_event_parser_executed=True));cpu.r[2]=0
    c.traps[0x800EABDC]=graphic
    return c


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Keep every prior native attempt')
    reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));build=json.loads((a.capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['captured_rom']);symbols=Path(build['symbols'])
    roots=[];phases=[];active=None;c=None;error=None;case=None
    try:
        if rom.parent.resolve()!=a.capture.resolve()or symbols.parent.resolve()!=a.capture.resolve()or sha(rom)!=build['rom_sha256'].lower()or sha(symbols)!=build['symbols_sha256'].lower():raise ValueError('Exact own captured ROM/symbol paths and physical hashes required')
        if not reference['pass_all']or len(reference['canonical72_files'])!=72 or len(reference['all43_native_reexports'])!=43 or len(reference['all43_action_curves'])!=43 or reference['actual_native_faces']!=741 or len(reference['routes'])!=11:raise ValueError('Complete own72/43/43/741/11 source reference required')
        ice.ROM,ice.SYMBOLS=str(rom),str(symbols);Case.setUpClass();case=Case();case.rom=AirRom(rom)
        if sha(rom)!=reference['rom_sha256']or sha(symbols)!=reference['symbols_sha256']or any(sha(case.package/n)!=h or sha(ROOT/'extra_characters/SubZero'/n)!=h for n,h in reference['canonical72_files'].items()):raise ValueError('Exact own reference/72 capture and current inputs required')
        case.assertEqual(case.own_id,int(reference['fighter_id'],16));case.assertAlmostEqual(case.size,reference['actual_attribute_size'],places=7)
        from SSB import N64,SSBtbl
        table=SSBtbl.fromROM(N64(case.rom.data));motion=bytes(table[case.rom.word(case.labels['Character.SUBZERO_character_struct']+4)].extract('data'))
        case.assertEqual(motion,(a.reference_dir/'original-mainmotion.bin').read_bytes())
        fighter=MF.load(case.package/'main.bin',case.package/'character.bin',main_int_head=case.profile['donor']['main']['table_head'],main_ext_head=case.profile['donor']['main']['resource_head'],char_int_head=case.profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']]);case.assertEqual(len(geometry.tris),741);world=[]
        for j in case.profile['joints']:
            b=j['bind_local'];m=np.asarray(local((*b['rotation_radians'],*b['translation'],*b['scale'])));world.append(m if j['parent']is None else world[j['parent']]@m)
        for tri in geometry.tris:
            for corner in tri.corners:
                ancestor=corner[0]
                while ancestor not in(1,None):ancestor=case.profile['joints'][ancestor]['parent']
                case.assertEqual(ancestor,1,'Prospective pelvis compensation must move every actual rendered source point')
        rest_points=np.asarray([np.asarray(corner[1])@world[corner[0]][:3,:3].T+world[corner[0]][:3,3]for tri in geometry.tris for corner in tri.corners])
        for slot in('RUN_TURN','JUMP_B','AIR_JUMP_B'):
            row=reference['routes'][slot];case.assertEqual(len(row['hidden_roots']),1);hidden=row['hidden_roots'][0];case.assertIn(hidden['engine_joint'],(1,2));case.assertEqual(row['native_joint_order'],[hidden['engine_joint'],*range(4,29)]);program=bytes.fromhex(hidden['program']['executed_hex']);case.assertEqual(hidden['program']['terminal_kind'],'END');expected=FT.simulate16(program,0,row['duration_ticks']+1)[0]
            for facing in(-1,1):
                active=dict(group='root_setup',slot=slot,facing=facing);c=root_actor(case,row,program,facing);previous=0.;travel=0.;ends=[];c.map(MOTION,motion);c.write(FP+0x86C,MOTION+row['command']);c.float_at(FP+0x868,1.)
                def run_status(cpu):
                    case.assertEqual((cpu.r[4],cpu.r[5],cpu.r[6],cpu.r[7],cpu.read(cpu.r[29]+0x10)),(O,0x10,0,float_word(1.),0));saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
                    try:cpu.r[17]=FP;cpu.r[11]=0x10;cpu.ordinary(0x800E6F9C);cpu.run(0x800E7178,stop_at=0x800E719C);ends.append(dict(state=cpu.read(FP+0x24),top_yaw=cpu.float_at(TOP+0x34),next_RUN_body_not_loaded=True))
                    finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
                if slot=='RUN_TURN':c.traps[0x800E6F24]=run_status
                for tick in range(row['duration_ticks']+1):
                    active=dict(group='root',slot=slot,facing=facing,tick=tick);c.run(0x800E07D4,a0=O,limit=200000);trs=tuple(c.float_at(HNODE+off)for off in TRS);want=tuple(expected[tick].get(i,0. if i<7 else 1.)for i in(0,1,2,4,5,6,7,8,9));error_root=max(abs(x-y)for x,y in zip(trs,want));case.assertLess(error_root,.003)
                    record=dict(slot=slot,tick=tick,initial_facing=facing,original_parameter_flags=row['flags'],actual_root_trs=trs,root_parser_error=error_root,native_clock=c.float_at(O+0x78),actual_top_yaw=c.float_at(TOP+0x34),body_parent=c.read(BODY+0x14),root_child=c.read(HNODE+0x10),matrix_allocations=c.matrix_allocations.copy())
                    if slot=='RUN_TURN':
                        c.run(0x800E02A8,a0=O);flag=c.read(FP+0x180);prior_lr=signed(c.read(FP+0x44))
                        if tick:c.run(row['callbacks'][0],a0=O,limit=200000)
                        lr=signed(c.read(FP+0x44));case.assertEqual(lr,-prior_lr if tick and flag else prior_lr);case.assertEqual(c.read(FP+0x180),0 if tick else flag);velocity=None
                        if tick<row['duration_ticks']:
                            case.assertEqual([case.rom.word(x)for x in(0x800D8C80,0x800D8C88,0x800D8C8C)],[0x8C990074,0x460A3402,0x4612803C]);mirror=-1 if lr*c.float_at(TOP+0x34)<0 else 1;c.run(0x800D8C14,a0=O);velocity=c.float_at(FP+0x48);case.assertAlmostEqual(velocity,(trs[5]-previous)*c.actual_top_scale[2]*lr*mirror,delta=.004);travel+=velocity
                        else:case.assertEqual(len(ends),1);case.assertEqual(ends[0]['state'],0x10);case.assertAlmostEqual(ends[0]['top_yaw'],-facing*math.pi/2,delta=1e-6)
                        case.assertIn(lr,(-1,1));record.update(flag_before_update=flag,actual_facing=lr,post_callback_top_yaw=c.float_at(TOP+0x34),actual_velocity_x=velocity,cumulative_native_velocity_x=travel,terminal_resource_sample_only=tick==row['duration_ticks'],next_status_requests=ends.copy(),graphics_requests=c.graphics.copy());previous=trs[5]
                    else:
                        case.assertEqual((c.read(BODY+0x14),c.read(HNODE+0x10)),(HNODE,BODY));h=np.asarray(local(trs));pivot=np.asarray(trs[3:6]);compensation=np.eye(4);compensation[:3,3]=-pivot;composed=h@compensation;actual=rest_points@composed[:3,:3].T+composed[:3,3];rotation=h[:3,:3];target_points=(rest_points-pivot)@rotation.T+pivot;point_error=float(np.linalg.norm(actual-target_points,axis=1).max());case.assertLess(point_error,1e-9);record.update(prospective_pelvis_translation_native=(-pivot).tolist(),actual_source_compensation_not_authored=True,all_rest_point_count=len(rest_points),pivot_composition_error_native=point_error,root_rotation_not_cancelled=True,actual_world_motion_omitted=True)
                    roots.append(record)
                if slot=='RUN_TURN':case.assertEqual(sum(bool(r['flag_before_update'])for r in roots if r['slot']==slot and r['initial_facing']==facing),1)
                allocations=sum(r[0]=='create'for r in c.root_events);selector(case,c,row,row['flags']);case.assertEqual(sum(r[0]=='create'for r in c.root_events),allocations);selector(case,c,row,0);case.assertEqual(c.read(FP+0x8E8+hidden['engine_joint']*4),0);case.assertEqual(c.read(BODY+0x14),TOP)
        for facing in(-1,1):
            for action,setter in((0x14,0x8013F408),(0x15,0x8013F42C)):
                active=dict(group='squat',action=action,facing=facing);c=basic(case,facing);c.write(FP+0x1C3,70,1);c.r[5]=1;c.run(setter,a0=O);case.assertEqual(c.requests[-1]['state'],action);case.assertEqual(c.float_at(FP+0xB1C),0.);requests=[];c.traps[0x8013F880]=lambda cpu:requests.append(cpu.float_at(FP+0xB1C));length=c.float_at(ATTR+0x34)
                for update in range(1,math.ceil(length)+1):c.run(0x8013F2A0,a0=O);phases.append(dict(group='private_squat_updates',action=action,facing=facing,update=update,actual_private_count=c.float_at(FP+0xB1C),attribute_length=length,launch_requests=requests.copy(),animation_scheduler_cut_not_claimed=True))
                case.assertEqual(len(requests),1)
            for stick in(-70,70):
                active=dict(group='ground_jump',facing=facing,stick=stick);c=basic(case,facing);c.write(FP+0x1C2,stick,1);c.float_at(FP+0xB18,70.);c.write(FP+0xB20,1);c.write(FP+0xB24,0);c.write(FP+0x148,0x00112233);c.run(0x8013F880,a0=O,limit=200000);case.assertEqual(c.requests[-1]['state'],0x16 if stick*facing>-9 else 0x17);case.assertEqual(c.read(FP+0x148,1),1);case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],[0x11,0x22,0x33]);phases.append(dict(group='ground_jump',facing=facing,stick=stick,request=c.requests[-1],jumps_used_byte=1,velocity=[c.float_at(FP+0x48),c.float_at(FP+0x4C)]))
                active['group']='air_jump';c=basic(case,facing);c.write(FP+0x14C,1);c.write(FP+0x1C2,stick,1);c.write(FP+0x148,0x01112233);c.float_at(TOP+0x34,facing*math.pi/2);yaw=c.read(TOP+0x34);c.r[5]=1;c.run(0x8013FD74,a0=O,limit=200000);case.assertEqual(c.requests[-1]['state'],0x18 if stick*facing>=0 else 0x19);case.assertEqual(c.read(FP+0x148,1),2);case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],[0x11,0x22,0x33]);case.assertEqual(c.read(TOP+0x34),yaw);phases.append(dict(group='air_jump',facing=facing,stick=stick,request=c.requests[-1],jumps_used_byte=2,top_yaw_unchanged=True,velocity=[c.float_at(FP+0x48),c.float_at(FP+0x4C)]))
            for jumps in(1,2):
                active=dict(group='fall',facing=facing,jumps=jumps);c=basic(case,facing);c.write(FP+0x14C,1);c.write(FP+0x148,jumps,1);c.run(0x8013F9E0,a0=O,limit=200000);case.assertEqual(c.requests[-1]['state'],0x1B if jumps>=c.read(ATTR+0x64)else 0x1A);phases.append(dict(group='fall',facing=facing,jumps_used=jumps,request=c.requests[-1],no_automatic_fall_aerial_progression_claimed=True))
            for heavy in(False,True):
                active=dict(group='landing',facing=facing,heavy=heavy);c=basic(case,facing);c.write(FP+0x14C,1);c.write(FP+0x148,0x02112233);c.write(FP+0x18C,0x80000 if heavy else 0);c.float_at(FP+0x4C,-c.float_at(ATTR+0x60)-1 if heavy else-1);c.run(0x80142D9C,a0=O,limit=200000);case.assertEqual(c.requests[-1]['state'],0x20 if heavy else 0x1F);case.assertEqual(c.requests[-1]['rate'],.5 if heavy else 1.);case.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(0,0));case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],[0x11,0x22,0x33]);phases.append(dict(group='landing',facing=facing,heavy=heavy,request=c.requests[-1],native_jump_reset_byte=0,actual_allow_interrupt=c.read(FP+0xB18)))
    except Exception as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),active_case=active,pc=None if c is None else hex(c.pc),ra=None if c is None else hex(c.r[31]),arguments=None if c is None else[hex(c.r[i])for i in range(4,8)])
    expected_roots=sum((reference['routes'][slot]['duration_ticks']+1)*2 for slot in('RUN_TURN','JUMP_B','AIR_JUMP_B'));expected_phases=4*math.ceil(reference['actual_attribute_floats']['0x34'])+16
    complete=error is None and len(roots)==expected_roots and len(phases)==expected_phases
    if error is None and not complete:error=dict(type='IncompleteOwnNativeReference',message='Missing measured per-route root/phase rows')
    result=dict(pass_all=complete,helper_sha256=sha(__file__),rom_sha256=sha(rom),symbols_sha256=sha(symbols),reference_sha256=sha(a.reference_dir/'reference.json'),root_rows=roots,phase_rows=phases,error=error,expected_root_rows=expected_roots,expected_phase_rows=expected_phases,schema='subzero-mk4-native-air-phase-reference-v1',actual_native_faces=741,source_saved=False,production_changed=False,explicit_boundaries=['own72-source/current blue MK4 main/profile/GC/FTParts/XObj construction','root scripts play natively; authored25-body playback not yet present; body node is a topology witness','status resource/earlier cleanup and body playback are services; native NEWstatus store and RunTopYaw reset execute','ParamMakeEffect graphics output is a bounded service after actual event opcode/arguments; native event/control flag/root/facing/physics execute','actual jump/Fall/landing initializers and SetAir/SetGround execute; terrain/world integration omitted','squat private count measured; animation-scheduler source cut is not claimed; later author should hold shared3..4 bridge if length4','Root2 pivot composition is a prospective all-selected-rest-point witness; no source/body compensation yet'],live_gameplay_verified=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=result['pass_all'],roots=len(roots),phases=len(phases),error=error)));raise SystemExit(0 if result['pass_all']else 1)


if __name__=='__main__':main()
