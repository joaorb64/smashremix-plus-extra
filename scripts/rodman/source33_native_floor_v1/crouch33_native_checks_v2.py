"""Combined prospective source29 checks; no new compiled File23 claim."""
import math
import struct
import numpy as np
from scripts.rodman import tilt_capture_checks as OLD
from scripts.rodman import probe_tilt_contacts as CONTACT
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman.crouch33_contract_v1 import TAKES
from scripts.rodman.tilt_data import TILTS
import importlib.util as _local_import
from pathlib import Path
_spec=_local_import.spec_from_file_location('_rodman_c33_check_constants',Path(__file__).with_name('crouch_native_player_av_v15.py'))
_constants=_local_import.module_from_spec(_spec);_spec.loader.exec_module(_constants)
NEW_ACTIONS,TILT_ACTIONS,CROUCH_ACTIONS,STICKS=(_constants.NEW_ACTIONS,_constants.TILT_ACTIONS,_constants.CROUCH_ACTIONS,_constants.STICKS)
from scripts.rodman.crouch_own_victim import own_victim,world_matrices,matrix
from scripts.rodman.kit_native_fixture import O,FP,TOP,NODES,body_pose
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.blitz_humanoid.profile import target

MODEL_BASE=0x81800000
CONSTRUCTORS=[('CROUCH_DOWN',0x80143024,1),('CROUCH_WAIT',0x8014329C,0),
    ('CROUCH_WAIT',0x801432F0,0),('CROUCH_UP',0x801434CC,1),('DOWN_TILT',0x8014FD14,1)]


def pose_error(x,c,slot,tick):
    expected=np.asarray([unpack_pose(x.tracks[slot][i].sample(tick))for i in range(25)])
    return float(np.abs(np.asarray(body_pose(c))-expected).max())


def construct(case,slot,entry,facing=1,factor=1.):
    x=case.player;c=case.fixture(facing=facing,factor=factor)
    c.write(FP+0x1C2,0,1);c.write(FP+0x1C3,(-80)&255,1)
    c.run(entry,a0=O,limit=360000)
    action=next(a for a,s in CROUCH_ACTIONS.items()if s==slot)
    case.assertEqual([r['action']for r in c.status_requests],[action])
    case.assertEqual(c.status_requests[0]['native_loaded_first_clock'],0.)
    case.assertEqual(c.read(FP+0x198),0)
    return c


def all_source_resources(case):
    x=case.player;case.assertEqual(len(x.source_resources),23);case.assertEqual(len(x.tracks),20)
    for slot,row in x.proof['animations'].items():
        action=next(a for a,r in x.rows.items()if r['slot']==slot)
        c=case.fixture(action)
        # The saved source report is the authoritative interval; track lengths
        # may have compressed constant data or native terminator conventions.
        report=case.receipt['animations'][slot]['report'];duration=report['duration_ticks']
        for tick in range(duration+1):
            if tick:x.advance(c,callbacks=False)
            if tick not in (0,1,duration):continue
            error=pose_error(x,c,slot,tick);case.assertLessEqual(error,1e-4)
            case.rows.append(dict(group='actual_source_resource_body',slot=slot,tick=tick,
                actual25_TRS_error=error,source_payload_sha256=row['sha256'],compiled_File=False))
    case.assertEqual({r['slot']for r in case.rows},set(x.proof['animations']))
    case.assertEqual(len(case.rows),60)


def old_tilt_constructors(case):
    x=case.player
    for facing in (-1,1):
        for action,sx,sy in STICKS:
            slot=TILT_ACTIONS[action];c=case.fixture(facing=facing)
            c.write(FP+0x1C2,sx&255,1);c.write(FP+0x1C3,sy&255,1)
            c.run(0x8014FA50 if action==0xC7 else 0x8014F760,a0=O,limit=240000)
            error=pose_error(x,c,slot,1);case.assertEqual([r['action']for r in c.status_requests],[action])
            case.assertEqual(c.float_at(O+0x78),1.);case.assertEqual(c.read(FP+0x198),0);case.assertLessEqual(error,1e-4)
            case.assertEqual(C.digest(c.current['binary']),x.proof['animations'][slot]['sha256'])
            case.rows.append(dict(action=action,slot=slot,facing=facing,actual25_TRS_error=error,statuses=c.status_requests,
                same_source_resource_service=True,new_compiled_File=False))
    case.assertEqual(len(case.rows),12)


def crouch_constructor_input_body_end(case,smoke=False):
    x=case.player;facings=(1,)if smoke else(-1,1)
    for facing in facings:
        for slot,entry,post in CONSTRUCTORS:
            c=construct(case,slot,entry,facing);case.assertEqual(c.float_at(O+0x78),float(post))
            error=pose_error(x,c,slot,post);case.assertLessEqual(error,1e-4)
            if slot=='DOWN_TILT':
                case.assertEqual(c.status_lifecycle[0]['actual_pending_callback'],'0x8014fccc')
                case.assertEqual(c.read(FP+0xA0C),0)
            case.rows.append(dict(group='crouch_constructor',slot=slot,entry=hex(entry),facing=facing,
                loaded_clock=0,actual_post_clock=c.float_at(O+0x78),actual25_TRS_error=error,lifecycle=c.status_lifecycle))
        inputs=[('down_check',0xA,0x8014310C,-80,0,0,0x1C),('no_down',0xA,0x8014310C,0,0,0,None),
            ('held_down',0x1D,0x80143154,-80,0,0,None),('release_down',0x1D,0x80143154,0,0,0,0x1E),
            ('fresh_low_A',0x1D,0x80143154,-80,0x8000,0,0xC9),
            ('held_A_only',0x1D,0x80143154,-80,0,0x8000,None),('wrong_Start_tap',0x1D,0x80143154,-80,0x1000,0,None)]
        for name,initial,entry,y,tap,held,wanted in inputs:
            c=case.fixture(initial,facing);c.write(FP+0x1C2,0,1);c.write(FP+0x1C3,y&255,1)
            c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2);c.run(entry,a0=O,limit=480000)
            case.assertEqual([r['action']for r in c.status_requests],[]if wanted is None else[wanted])
            case.rows.append(dict(group='crouch_input',control=name,facing=facing,statuses=c.status_requests,
                provided_stick_y=y,provided_tap=tap,provided_held=held,no_native_input_result_trapped=True))
        for slot,row in TAKES.items():
            action=next(a for a,s in CROUCH_ACTIONS.items()if s==slot);c=case.fixture(action,facing)
            for tick in range(row['duration']+1):
                if tick:x.advance(c,callbacks=False)
                error=pose_error(x,c,slot,tick);case.assertLessEqual(error,1e-4)
                hits=[bool(c.read(FP+0x294+i*0xC4))for i in range(4)]
                case.assertEqual(hits,[slot=='DOWN_TILT'and 10<=tick<14,False,False,False])
                case.rows.append(dict(group='crouch_native_body_parser',slot=slot,tick=tick,facing=facing,
                    actual_clock=c.float_at(O+0x78),actual25_TRS_error=error,actual_active_hits=hits))
        for slot,entry,post in [r for r in CONSTRUCTORS if r[0]in('CROUCH_DOWN','CROUCH_UP','DOWN_TILT')]:
            c=construct(case,slot,entry,facing);c.write(FP+0x1C3,(-80 if slot!='CROUCH_UP'else 0)&255,1)
            initial=len(c.status_requests)
            for steps in range(TAKES[slot]['duration']+1):
                if len(c.status_requests)>initial:break
                x.advance(c)
            wanted=0xA if slot=='CROUCH_UP' else 0x1D
            case.assertEqual([r['action']for r in c.status_requests[initial:]],[wanted])
            case.assertEqual(c.status_requests[-1]['native_loaded_first_clock'],0.)
            case.assertEqual(c.float_at(O+0x78),0.)
            case.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))
            case.rows.append(dict(group='crouch_finite_endpoint',slot=slot,facing=facing,
                actual_native_steps=steps,statuses=c.status_requests,terminal_clock=c.float_at(O+0x78)))
        checkpoints=(0,1,159,160,161)if smoke else(0,1,159,160,161,319,320,1024)
        c=case.fixture(0x1D,facing);c.write(FP+0x1C3,(-80)&255,1)
        for elapsed in range(max(checkpoints)+1):
            if elapsed:x.advance(c)
            case.assertFalse(c.status_requests)
            if elapsed in checkpoints:
                error=pose_error(x,c,'CROUCH_WAIT',0);case.assertLessEqual(error,1e-4)
                case.rows.append(dict(group='true_unwrapped_Wait_loop',elapsed_native_steps=elapsed,facing=facing,
                    actual_clock=c.float_at(O+0x78),actual_constant_pose_error=error,no_clock_rewind=True))
        # Query repeated/out-of-order checkpoints using fresh real players,
        # never by assigning an expected animation clock or rewinding AObjs.
        scrambled=(1,0,1)if smoke else(161,0,160,1,160)
        for order,elapsed in enumerate(scrambled):
            c=construct(case,'CROUCH_WAIT',0x8014329C,facing)
            for _ in range(elapsed):x.advance(c)
            error=pose_error(x,c,'CROUCH_WAIT',0);case.assertLessEqual(error,1e-4)
            case.assertEqual(len(c.status_requests),1)
            case.rows.append(dict(group='fresh_scrambled_repeated_Wait_check',query_order=order,
                elapsed_native_steps=elapsed,facing=facing,actual_clock=c.float_at(O+0x78),
                actual_constant_pose_error=error,no_clock_assignment_or_rewind=True))


def all_display_and_hook(case):
    x=case.player;ctx=x.context;hand_index=next(j['index']for j in ctx.profile['joints']if j['name']=='hand.R')
    field=ctx.profile['descriptor']['high_offset']+hand_index*44+4;dl=MODEL_BASE+target(ctx.model,field)
    for facing in (-1,1):
        for action,slot in NEW_ACTIONS.items():
            row=TILTS[slot]if slot in TILTS else TAKES[slot]
            ticks=(0,row['markers']['HIT_ON']-1,row['markers']['HIT_ON'],row['markers']['HIT_OFF'],row['duration'])if slot in TILTS else(0,1,row['duration']//2,row['duration']-1,row['duration'])
            for tick in ticks:
                c=case.fixture(action,facing)
                for _ in range(tick):x.advance(c,callbacks=False)
                hand=c.read(FP+0x928);case.assertEqual(hand,NODES+hand_index*0x100)
                c.map(MODEL_BASE,ctx.model);c.map(x.model_slot,struct.pack('>I',MODEL_BASE));c.write(hand+0x50,dl);seen=[]
                def draw(state):case.assertEqual(state.r[4],O);seen.append(state.read(hand+0x50))
                c.traps[0x800F293C]=draw;c.run(x.labels['RodmanKit.display_'],a0=O,limit=160000)
                case.assertEqual(seen,[dl]);case.assertEqual(c.read(hand+0x50),dl)
                case.rows.append(dict(group='actual_empty_hand_display_delegate',action=action,facing=facing,
                    elapsed_native_steps=tick,actual_clock=c.float_at(O+0x78),actual_source_hand_DL=dl,GPU_draw=False))
    for action in NEW_ACTIONS:
        for control in ('valid','foreign_kind','broken_FP_backlink','broken_GObj_FP'):
            c=case.fixture(action)
            if control=='foreign_kind':c.write(FP+8,ctx.own_id^1)
            elif control=='broken_FP_backlink':c.write(FP+4,O+0x400)
            elif control=='broken_GObj_FP':c.write(O+0x84,FP+0x800)
            before=bytes(c.read(FP+i,1)for i in range(0xC00));c.r[5]=action
            c.run(x.labels['RodmanKit.on_action_changed_'],a0=FP,limit=160000)
            case.assertEqual(bytes(c.read(FP+i,1)for i in range(0xC00)),before)
            case.rows.append(dict(group='existing_hook_reciprocal_owner_guard',action=action,control=control))


# Actual native map families use distinct terrain predicates. These are
# explicit fixture services; neither stage collision geometry nor its result
# is claimed as native evidence. The callback and fall transition execute.
MAP_CLASSIFIERS={0x800DDEC4:0x800DDDA8,0x800DDF44:0x800DDE50}
MAP_NATIVE_WORDS={
  0x800DDEC4:0x27BDFFE8,0x800DDED0:0x0C037777,0x800DDED4:0x24A5F9E0,
  0x800DDDDC:0x27BDFFE8,0x800DDDE8:0x0C03776A,0x800DDDEC:0xAFA5001C,0x800DDDA8:0x27BDFFE8,0x800DDDC4:0x0C03680D,0x800DDDC8:0x24440078,
  0x800DDF44:0x27BDFFE8,0x800DDF4C:0x0C037794,0x800DDF50:0xAFA40018,0x800DDF5C:0x0C04FE78,0x800DDF60:0x8FA40018,
  0x800DDE50:0x27BDFFE8,0x800DDE68:0x24070002,0x800DDE6C:0x0C03680D}

def all_physics_map(case):
    x=case.player
    case.assertEqual({pc:x.rom.word(pc)for pc in MAP_NATIVE_WORDS},MAP_NATIVE_WORDS)
    for action in NEW_ACTIONS:
        for facing in (-1,1):
            for grounded in (False,True):
                c=case.fixture(action,facing);c.float_at(FP+0x60,facing*16.);c.float_at(FP+0x48,facing*16.);c.float_at(FP+0x4C,0.)
                before=c.float_at(FP+0x60);c.run(c.current['callbacks'][2],a0=O,limit=160000);after=c.float_at(FP+0x60)
                case.assertTrue(math.isfinite(after));case.assertLessEqual(abs(after),abs(before)+1e-5);seen=[]
                map_callback=c.current['callbacks'][3]
                if map_callback not in MAP_CLASSIFIERS:raise ValueError('Undeclared native map callback family')
                case.assertEqual(map_callback,x.rows[action]['callbacks'][3])
                case.assertEqual({pc:c.read(pc,instruction=True)for pc in MAP_NATIVE_WORDS},MAP_NATIVE_WORDS)
                classifier=MAP_CLASSIFIERS[map_callback];contexts=[]
                def terrain(state):
                    case.assertEqual(state.r[4],O);seen.append(grounded)
                    contexts.append(dict(entry=hex(classifier),caller=hex(state.r[31]),GObj=hex(state.r[4]),supplied_bool=int(grounded)))
                    state.r[2]=int(grounded)
                def unexpected(state):raise ValueError('Native callback entered the other terrain-classification family')
                other=0x800DDE50 if classifier==0x800DDDA8 else 0x800DDDA8
                c.traps[other]=unexpected;c.traps[classifier]=terrain;c.run(map_callback,a0=O,limit=240000)
                case.assertEqual(len(seen),1)
                if grounded:case.assertFalse(c.status_requests);case.assertEqual(c.read(FP+0x14C),0)
                else:
                    case.assertEqual(len(c.status_requests),1);case.assertIn(c.status_requests[0]['action'],(0x1A,0x1B))
                    case.assertEqual(c.read(FP+0x14C),1);case.assertEqual(c.read(FP+0x148,1),1)
                case.rows.append(dict(action=action,facing=facing,supplied_terrain_grounded=grounded,
                    actual_velocity_before=before,actual_velocity_after=after,statuses=c.status_requests,
                    native_map_callback=hex(map_callback),supplied_terrain_classifier=hex(classifier),
                    classifier_contexts=contexts,stage_collision_geometry_executed=False))


def source_hand_and_own11(case,smoke=False):
    x=case.player;contacts={**x.tilt_proof['new_hand_contacts'],**x.proof['new_hand_contacts']}
    attacks={**TILTS,'DOWN_TILT':dict(native_actions=(0xC9,),duration=31,markers={'HIT_ON':10,'HIT_OFF':14},sides=('R',))}
    idle=case.fixture();idle_values=np.asarray(body_pose(idle));facings=(1,)if smoke else(-1,1);factors=(1.,)if smoke else(.5,1.,2.)
    slots=('DOWN_TILT',)if smoke else tuple(attacks)
    for facing in facings:
        for factor in factors:
            for slot in slots:
                row=attacks[slot];action=row['native_actions'][0]
                def start():
                    if slot=='DOWN_TILT':return construct(case,slot,0x8014FD14,facing,factor)
                    c=case.fixture(facing=facing,factor=factor);a,sx,sy=next(s for s in STICKS if s[0]==action)
                    c.write(FP+0x1C2,sx&255,1);c.write(FP+0x1C3,sy&255,1)
                    c.run(0x8014FA50 if action==0xC7 else 0x8014F760,a0=O,limit=360000);return c
                c=start()
                for tick in range(1,row['markers']['HIT_OFF']):
                    if tick>1:x.advance(c,callbacks=False)
                    if tick<row['markers']['HIT_ON']:continue
                    case.assertLessEqual(pose_error(x,c,slot,tick),1e-4)
                    for sphere in contacts[slot]:
                        center,radius,outside=CONTACT.point(x,c,slot,tick,sphere,case.clouds[sphere['joint']-4])
                        coefficient=1. if factor==1 else struct.unpack('>f',struct.pack('>I',0x3F330000 if factor<1 else 0x3FA60000))[0]
                        damage=round(float(np.float32(sphere['damage'])*np.float32(coefficient)))
                        case.assertEqual(c.read(FP+0x294+sphere['index']*0xC4+0xC),damage)
                        case.assertAlmostEqual(radius,math.trunc(sphere['radius']*2*factor)/2,places=4)
                        source_error=None
                        if slot=='DOWN_TILT':
                            actual=next(r for r in x.proof['strict840_contact_evidence']['active_hand_surface_rows']if r['tick']==tick)
                            prefix=matrix([c.float_at(TOP+off)for off in (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)])
                            world=world_matrices(x.profile,body_pose(c),prefix)[sphere['joint']-4]
                            played=case.clouds[sphere['joint']-4]@world[:3,:3].T+world[:3,3]
                            rotate=matrix([0.,facing*math.pi/2,0.,0.,0.,0.,1.,1.,1.])[:3,:3]
                            source=np.asarray(actual['actual_source_hand_cloud_native'])@(rotate*factor).T+prefix[:3,3]
                            distance=np.linalg.norm(source[:,None,:]-played[None,:,:],axis=2)
                            source_error=float(max(distance.min(axis=0).max(),distance.min(axis=1).max())/factor)
                            case.assertLessEqual(source_error,2.)
                        case.rows.append(dict(group='actual_source_hand_Size_point',slot=slot,tick=tick,facing=facing,Size=factor,
                            side=sphere['side'],actual_point=center.tolist(),radius=radius,maximum_outside=outside,
                            actual_native_Size_damage=damage,
                            default_scale_normalized_source_surface_error=source_error))
                for control in ('hit','miss','sweep'):
                    c=start()
                    for _ in range(row['markers']['HIT_ON']-1):x.advance(c,callbacks=False)
                    points=[CONTACT.point(x,c,slot,row['markers']['HIT_ON'],s,case.clouds[s['joint']-4])for s in contacts[slot]]
                    record=own_victim(x,c,idle_values,points[0][0],points[0][1],control,
                        [(p[0],p[1])for p in points])
                    case.rows.append(dict(group='own11_native_contact',slot=slot,facing=facing,Size=factor,**record))
