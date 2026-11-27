"""Read-only captured hidden-root and common air phase preflight.

The three original cubic programs execute in the native parser/player. Native
hidden-node creation/reuse/ejection, TransN detachment/physics, jump setters,
jump byte, knee private clock, Fall selector and landing initializer execute.
GC/FTParts allocation, status resource loading and graphics-cache refresh are
explicit boundaries. The prospective pelvis pivot is an algebraic witness
using actual played root TRS and every selected-model point, not a new motion.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import test_scorpion_special_runtime as special
import test_scorpion_attacks_runtime as attacks
from scripts.scorpion.probe_dash_run_transition import TransitionRom
from scripts.scorpion.dash_native_fixture import root_fixture,hidden_transition,detach_transn,TRANS,PARTS,AOBJS,SCRIPT
from scripts.scorpion.audit_specials import matrix,transform,joint_cloud
from scripts.scorpion.source_contract import sha,display_triangles
from blitz_mips import signed
import figatree as FT

O,FP,TOP,ATTR=special.O,special.FP,special.TOP,special.ATTR
BODY=0x81008600
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


class Case(unittest.TestCase):
    def label(self,name,scope='ScorpionSpecial'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)


class AirRom(TransitionRom):
    @staticmethod
    def offset(address):
        if 0x800C8A58<=address<0x800C8B28:return address-0x80084620
        if any(start<=address<start+12 for start in(0x8003B8E0,0x8003B908,0x8003B918)):return address-0x7FFFF400
        return TransitionRom.offset(address)


def root_actor(case,row,program,facing):
    c=attacks.ScorpionAttackRuntimeTests.fixture(case,row['action'],facing=facing);scale=special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);c.float_at(TOP+0x34,facing*math.pi/2)
    effect=case.labels['Accessibility.ParamMakeEffect.gobj'];case.assertEqual(case.rom.word(effect),0);c.map(effect,case.rom.block(effect,4))
    # Native ParamMakeEffect save/clear and native position selection execute.
    # Classify from THIS captured ROM's actual effect-ID dispatch table, not
    # assumed enum sequence:16 selects reversed heavy dust,11 light dust.
    case.assertEqual(case.rom.word(0x8012FF64+16*4),0x800EAFD4);case.assertEqual(case.rom.word(0x800EAFDC),0x0C03FC9E)
    case.assertEqual(case.rom.word(0x8012FF64+11*4),0x800EAF5C);case.assertEqual(case.rom.word(0x800EAF64),0x0C03FC12)
    # Returning NULL is each visual constructor's documented exhausted result.
    # Native ParamMakeEffect owner save/clear and all event/root code remain.
    c.visual_effects=[]
    def graphic(cpu,name,tick,effect_id):
        case.assertEqual(row['slot'],'RUN_TURN');case.assertEqual(cpu.float_at(O+0x78),float(tick))
        case.assertEqual(cpu.param_effect_requests[-1]['arguments'][1],effect_id);case.assertEqual(cpu.read(effect),FP)
        cpu.visual_effects.append(dict(kind=name,native_effect_id=effect_id,clock=cpu.float_at(O+0x78),param_hook_owner=cpu.read(effect),allocation_result='NULL'));cpu.r[2]=0
    c.traps[0x800FF048]=lambda cpu:graphic(cpu,'dust_light',19,11)
    c.param_effect_requests=[];ordinary=c.ordinary
    def trace(pc):
        if pc==0x800EABDC:c.param_effect_requests.append(dict(clock=c.float_at(O+0x78),arguments=list(c.r[4:8]),caller=hex(c.r[31])))
        return ordinary(pc)
    c.ordinary=trace
    def visual_allocate(cpu):
        cpu.graphics_diagnostic=dict(pc='0x80009968',caller=hex(cpu.r[31]),arguments=[hex(v)for v in cpu.r[4:8]],frame=cpu.float_at(O+0x78),last_native_calls=[hex(v)if isinstance(v,int)else str(v)for v in cpu.calls[-18:]],actual_param_effect_requests=cpu.param_effect_requests.copy(),native_event_cursor=hex(cpu.read(FP+0x86C)))
        case.assertEqual(cpu.r[31],0x800FF2A0);case.assertEqual(cpu.r[4:8],[0x3F3,0,6,0x80000000]);case.assertEqual([case.rom.word(a)for a in(0x800FF2A0,0x800FF2A8,0x800FF2AC)],[0x14400003,0x10000031,0x00001025]);graphic(cpu,'dust_heavy_reverse_native_NULL_branch',0,16)
    c.traps[0x80009968]=visual_allocate
    events=root_fixture(case,c,case.main,case.attrs,O=O,FP=FP,TOP=TOP,root_script=program)
    c.write(FP+0x28,row['motion_index']);c.air_matrix_allocations=[]
    def matrix_allocate(cpu):
        case.assertEqual((cpu.r[4],cpu.r[5],cpu.r[6]),(TRANS,0x4B,cpu.read(FP+0x149,1)));address=0x81008700;cpu.write(TRANS+0x58,address);cpu.write(address+4,0x4B,1);cpu.write(address+5,0,1);cpu.r[2]=address;cpu.air_matrix_allocations.append(dict(dobj=TRANS,matrix_kind=0x4B,constructor_argument=cpu.r[6],xobj=address))
    c.traps[0x80008CC0]=matrix_allocate
    case.assertEqual(case.rom.word(0x800C8A58),0x27BDFFE0);case.assertEqual(case.rom.word(0x800C8A7C),0x0C002330)
    c.write(TOP+0x10,BODY);c.write(BODY+4,O);c.write(BODY+0x14,TOP);c.write(BODY+0x74,0xFF7FFFFF);c.float_at(BODY+0x78,1.)
    for off in (0x40,0x44,0x48):c.float_at(BODY+off,1.)
    c.traps[0x800EB648]=lambda cpu:None
    hidden_transition(case,c,FP,row['proposed_own_flags']);engine=row['hidden_root']['engine_joint'];case.assertEqual(c.read(FP+0x8E8+engine*4),TRANS)
    case.assertEqual(len(c.air_matrix_allocations),int(engine==2))
    case.assertEqual((c.read(TOP+0x10),c.read(TRANS+0x10),c.read(BODY+0x14)),(TRANS,BODY,TRANS))
    if engine==1:detach_transn(case,c,FP,TOP,BODY)
    c.write(TRANS+0x74,0xFEFFFFFF);c.float_at(TRANS+0x7C,0.);c.write(TRANS+0x70,SCRIPT);c.write(TRANS+0x6C,AOBJS)
    c.write(FP+0x198,row['proposed_own_flags']);return c,events,scale


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve earlier native preflight')
    attacks.CONFIG=SimpleNamespace(capture=args.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(Case);Case.rom=AirRom(args.capture/'ssb64asm_extra.z64');case=Case();reference=json.loads((args.reference_dir/'probe.json').read_text(encoding='utf-8'))
    if sha(args.capture/'ssb64asm_extra.z64')!=reference['capture_rom_sha256']or any(sha(case.package/n)!=h for n,h in reference['canonical_package_sha256'].items()):raise ValueError('Current qualified capture/reference identity differs')
    roots=[];phase=[];active=None;rows={r['slot']:r for r in reference['routes']};motion=bytes(case.table[case.rom.word(case.struct+4)].extract('data'));all_points=[];body=[];null_descriptors=[];faces=0
    case.assertEqual(case.model,(case.package/'character.bin').read_bytes())
    for i,j in enumerate(case.profile['joints'][:25]):
        word=struct.unpack_from('>I',case.model,case.profile['descriptor']['high_offset']+i*44+4)[0]
        if word==0:null_descriptors.append(i);q=np.empty((0,3))
        else:
            faces+=len(display_triangles(case.model,(word&65535)*4));q=joint_cloud(case.model,case.profile,i)
        b=j['bind_local'];local=matrix((*b['rotation_radians'],*b['translation'],*b['scale']));body.append(local if j['parent']is None else body[j['parent']]@local)
        if len(q):all_points.extend(transform(q,body[-1]))
    all_points=np.asarray(all_points);case.assertEqual(faces,741);case.assertIn(0,null_descriptors)
    try:
        for slot in ('RUN_TURN','JUMP_B','AIR_JUMP_B'):
            row=rows[slot];program=(args.reference_dir/(slot.lower()+'-root-program.bin')).read_bytes();case.assertEqual(sha(args.reference_dir/(slot.lower()+'-root-program.bin')),row['hidden_root']['executed_program_sha256']);expected=FT.simulate16(program,0,row['duration_ticks']+1)[0]
            for facing in (-1,1):
                c,events,scale=root_actor(case,row,program,facing);previous=0.;total=0.;finishes=[]
                def run_resource_provider(cpu):
                    case.assertEqual(tuple(cpu.r[4:8]),(O,0x10,0,special.float_word(1.)));case.assertEqual(cpu.read(cpu.r[29]+0x10),0)
                    saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
                    try:
                        # Native NEWstatus and real facing store execute;
                        # loading/resetting the next RUN25 body is separate.
                        case.assertEqual(cpu.rom.word(0x800E6F9C),0xAE2B0024);cpu.r[17]=FP;cpu.r[11]=0x10;cpu.ordinary(0x800E6F9C);case.assertEqual(cpu.rom.word(0x800E7198),0xE5CA0034);cpu.run(0x800E7178,stop_at=0x800E719C);finishes.append(dict(state=cpu.read(FP+0x24),new_top_yaw=cpu.float_at(TOP+0x34),next_RUN_body_not_loaded=True))
                    finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
                c.traps[0x800E6F24]=run_resource_provider;c.map(0x81260000,motion);c.write(FP+0x86C,0x81260000+row['moveset']);c.float_at(FP+0x868,1.)
                for tick in range(row['duration_ticks']+1):
                    active=dict(group='root',slot=slot,facing=facing,tick=tick)
                    c.run(0x800E07D4,a0=O,limit=120000);trs=tuple(c.float_at(TRANS+off)for off in TRS);want=tuple(expected[tick].get(i,0. if i<7 else 1.)for i in (0,1,2,4,5,6,7,8,9));error=max(abs(a-b)for a,b in zip(trs,want));case.assertLess(error,.003)
                    result=dict(slot=slot,frame=tick,initial_facing=facing,actual_root_trs=trs,native_parser_max_error=error,root_parent=c.read(TRANS+0x14),body_parent=c.read(BODY+0x14),body_child=c.read(TRANS+0x10),native_clock=c.float_at(O+0x78),actual_motion_index=c.read(FP+0x28),matrix_kind_allocations=c.air_matrix_allocations.copy())
                    if slot=='RUN_TURN':
                        c.run(0x800E02A8,a0=O);flag=c.read(FP+0x180);case.assertEqual(c.read(case.labels['Accessibility.ParamMakeEffect.gobj']),0)
                        before=dict(root=tuple(c.read(TRANS+off)for off in TRS),previous=tuple(c.read(FP+off)for off in(0x19C,0x1A0,0x1A4)),f8_fc=(c.read(FP+0xF8),c.read(FP+0xFC)),tracks=bytes(c.read(AOBJS+i,1)for i in range(10*0x24)),top_yaw=c.float_at(TOP+0x34))
                        if tick:c.run(0x8013F170,a0=O)
                        after=dict(root=tuple(c.read(TRANS+off)for off in TRS),previous=tuple(c.read(FP+off)for off in(0x19C,0x1A0,0x1A4)),f8_fc=(c.read(FP+0xF8),c.read(FP+0xFC)),tracks=bytes(c.read(AOBJS+i,1)for i in range(10*0x24)),top_yaw=c.float_at(TOP+0x34));case.assertEqual({k:v for k,v in before.items()if k!='top_yaw'},{k:v for k,v in after.items()if k!='top_yaw'})
                        lr=signed(c.read(FP+0x44));velocity=None
                        if tick<28:
                            case.assertEqual(before['top_yaw'],after['top_yaw']);case.assertEqual([c.rom.word(a)for a in(0x800D8C80,0x800D8C88,0x800D8C8C)],[0x8C990074,0x460A3402,0x4612803C]);mirror=-1 if lr*after['top_yaw']<0 else 1;c.run(0x800D8C14,a0=O);velocity=c.float_at(FP+0x48);case.assertAlmostEqual(velocity,(trs[5]-previous)*scale[2]*lr*mirror,delta=.004);total+=velocity
                        else:
                            case.assertEqual(finishes[0]['state'],0x10);case.assertAlmostEqual(finishes[0]['new_top_yaw'],-facing*math.pi/2,delta=1e-6);case.assertEqual(c.float_at(FP+0x60),75.)
                        previous=trs[5];case.assertEqual((c.read(BODY+0x14),c.read(TRANS+0x10)),(TOP,0));result.update(flag_before_update=flag,actual_facing=lr,actual_top_yaw_before_callback=before['top_yaw'],actual_top_yaw_after_callback=after['top_yaw'],root_AObj_previous_fields_unchanged_by_callback=True,actual_ground_speed=c.float_at(FP+0x60),actual_world_x_velocity=velocity,cumulative_native_velocity_x=total,old_root_physics_executed=tick<28,terminal_resource_sample_only=tick==28,terminal_RUN_requests=finishes.copy(),visual_allocation_requests=c.visual_effects.copy())
                        case.assertEqual(lr,facing if tick<19 else-facing);case.assertEqual(len(finishes),int(tick==28))
                    else:
                        case.assertEqual((c.read(BODY+0x14),c.read(TRANS+0x10)),(TRANS,BODY));h=matrix(trs);pivot=np.asarray(trs[3:6]);compensation=np.eye(4);compensation[:3,3]=-pivot;rotation=h.copy();rotation[:3,3]=0.;target=np.eye(4);target[:3,3]=pivot;target=target@rotation@compensation
                        actual_points=transform(all_points,h@compensation);expected_points=(all_points-pivot)@rotation[:3,:3].T+pivot;point_error=float(np.linalg.norm(actual_points-expected_points,axis=1).max());case.assertLess(point_error,1e-9)
                        # This compensation only translates the allowed pelvis;
                        # native body4 is empty and all selected render nodes
                        # descend from5. It cannot cancel the inherited angle.
                        case.assertLess(float(np.max(np.abs((h@compensation)[:3,:3]-h[:3,:3]))),1e-12)
                        uncompensated=transform(all_points,h);result.update(proposed_pelvis_translation_native=(-pivot).tolist(),composed_pivot_point_error_native=point_error,uncompensated_translation_difference_native=float(np.linalg.norm(actual_points-uncompensated,axis=1).max()),root_rotation_preserved_exact=True,all_selected_points=len(all_points),world_motion_omitted=True)
                    roots.append(result)
                allocations=sum(e[0]=='gc_allocate'for e in events);hidden_transition(case,c,FP,row['proposed_own_flags']);case.assertEqual(sum(e[0]=='gc_allocate'for e in events),allocations);hidden_transition(case,c,FP,1);case.assertEqual(c.read(FP+0x8E8+row['hidden_root']['engine_joint']*4),0);case.assertEqual(c.read(BODY+0x14),TOP);case.assertEqual(events[-1],('gc_eject',TRANS))
        for facing in (-1,1):
            for action,setter in ((0x14,0x8013F408),(0x15,0x8013F42C)):
                c=attacks.ScorpionAttackRuntimeTests.fixture(case,0xA,facing=facing);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c);c.write(FP+0x1C3,70,1);c.r[5]=1;c.run(setter,a0=O);case.assertEqual(changes[-1][1],action);case.assertEqual(c.float_at(FP+0xB1C),0.);launched=[];c.traps[0x8013F880]=lambda cpu:launched.append(cpu.float_at(FP+0xB1C));length=c.float_at(ATTR+0x34);case.assertEqual(length,4.)
                for tick in range(1,5):
                    active=dict(group='kneebend',action=action,facing=facing,tick=tick);c.run(0x8013F2A0,a0=O);case.assertEqual(launched,[]if tick<4 else[4.]);phase.append(dict(group='kneebend',action=action,frame=tick,private_frame=c.float_at(FP+0xB1C),attr_length=length,native_launch_requests=launched.copy(),source_clip_duration=11))
            for stick in (-70,70):
                c=attacks.ScorpionAttackRuntimeTests.fixture(case,0x14,facing=facing);special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c);c.write(FP+0x1C2,stick,1);c.float_at(FP+0xB18,70.);c.write(FP+0xB20,1);c.write(FP+0xB24,0);c.write(FP+0x148,0x00112233);active=dict(group='ground_jump',stick=stick,facing=facing);c.run(0x8013F880,a0=O);state=0x16 if stick*facing>-9 else 0x17;case.assertEqual(changes[-1][1],state);case.assertEqual(c.read(FP+0x14C),1);case.assertEqual(c.read(FP+0x148,1),1);case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],[0x11,0x22,0x33]);phase.append(dict(group='ground_jump',stick=stick,facing=facing,state=state,jumps_used_byte=c.read(FP+0x148,1),velocity=[c.float_at(FP+0x48),c.float_at(FP+0x4C)]))
                c=attacks.ScorpionAttackRuntimeTests.fixture(case,0x16,facing=facing);special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c);c.write(FP+0x14C,1);c.write(FP+0x1C2,stick,1);c.write(FP+0x148,0x01112233);c.float_at(TOP+0x34,facing*math.pi/2);yaw=c.read(TOP+0x34);c.r[5]=1;active=dict(group='aerial_jump',stick=stick,facing=facing);c.run(0x8013FD74,a0=O);state=0x18 if stick*facing>=0 else 0x19;case.assertEqual(changes[-1][1],state);case.assertEqual(c.read(FP+0x148,1),2);case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],[0x11,0x22,0x33]);case.assertEqual(c.read(FP+0xB20),0);case.assertEqual(c.read(TOP+0x34),yaw);phase.append(dict(group='aerial_jump',stick=stick,facing=facing,state=state,jumps_used_byte=2,native_turn_tics=0,top_yaw_unchanged=True,velocity=[c.float_at(FP+0x48),c.float_at(FP+0x4C)]))
            for jumps in (1,2):
                c=attacks.ScorpionAttackRuntimeTests.fixture(case,0x16,facing=facing);c.write(FP+0x14C,1);c.write(FP+0x148,jumps,1);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c);c.traps[0x800F3794]=lambda cpu:cpu.r.__setitem__(2,0);active=dict(group='fall',jumps=jumps,facing=facing);c.run(0x8013F9E0,a0=O);state=0x1B if jumps>=c.read(ATTR+0x64)else 0x1A;case.assertEqual(changes[-1][1],state);phase.append(dict(group='fall_selector',jumps_used=jumps,state=state,automatic_fall_to_fall_aerial_transition=False))
            for heavy in (False,True):
                c=attacks.ScorpionAttackRuntimeTests.fixture(case,0x1B,facing=facing);c.write(FP+0x14C,1);c.write(FP+0x148,0x02112233);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c);case.assertEqual(case.rom.word(0x80142DB4),0x000EC300);c.write(FP+0x18C,0x00080000 if heavy else 0);c.float_at(FP+0x4C,-c.float_at(ATTR+0x60)-1 if heavy else-1);active=dict(group='landing',heavy=heavy,facing=facing);c.run(0x80142D9C,a0=O);state=0x20 if heavy else 0x1F;case.assertEqual(changes[-1][1],state);case.assertEqual(c.read(FP+0x14C),0);case.assertEqual(c.read(FP+0x148,1),0);case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],[0x11,0x22,0x33]);case.assertEqual(c.read(FP+0xB18),1);phase.append(dict(group='landing',heavy=heavy,state=state,requested_animation_speed=special.word_float(changes[-1][3]),native_ground_jump_reset_byte=0,is_allow_interrupt=c.read(FP+0xB18)))
        result=dict(pass_all=True,rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),symbols_sha256=sha(args.capture/'symbols.log'),reference_sha256=sha(args.reference_dir/'probe.json'),helper_sha256=sha(__file__),root_rows=roots,phase_rows=phase,actual_native_model_faces=faces,raw_model_equals_processed_resource=True,genuine_null_descriptor_indices=null_descriptors,root_programs_preserved=True,source_saved=False,native_physics_and_inputs_changed=False,prospective_pivot_is_translation_only=True,explicit_boundaries=['native GC/FTParts allocation','status/resource loading and earlier cleanup','graphics transform-cache refresh','effect16 heavy-dust GC allocation80009968 returns NULL only for asserted actual callerFF2A0/args/clock0; real constructor NULL branch executes; effect11 light-dust constructor800FF048 returns NULL atclock19; native ParamMakeEffect owner save/clear execute; particle graphics/RNG omitted','future authored body not yet present; selected model rest-cloud pivot witness','no world position integration for air rows'],live_gameplay_verified=False)
    except Exception:
        result=dict(pass_all=False,root_rows=roots,phase_rows=phase,active_case=active,last_native_pc=hex(c.pc),last_native_ra=hex(c.r[31]),graphics_diagnostic=getattr(c,'graphics_diagnostic',None),actual_param_effect_requests=getattr(c,'param_effect_requests',None));args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');raise
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=True,root_rows=len(roots),phase_rows=len(phase),source_saved=False)))


if __name__=='__main__':main()
