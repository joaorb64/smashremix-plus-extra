"""Six actual69 captured gates; each reads the real new File/event bindings."""
import math
import struct
import numpy as np
from SSB import N64,SSBtbl
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.blitz_humanoid.profile import target
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.tilt_native_player import NEW_ACTIONS,STICKS
from scripts.rodman.kit_native_fixture import O,FP,TOP,NODES,body_pose
from scripts.rodman import probe_tilt_contacts as CONTACT

MODEL_BASE=0x81800000


def constructors(case):
    x=case.player
    for facing in(-1,1):
        for action,sx,sy in STICKS:
            slot=NEW_ACTIONS[action];c=case.fixture(facing=facing)
            c.write(FP+0x1C2,sx&255,1);c.write(FP+0x1C3,sy&255,1)
            c.run(0x8014FA50 if action==0xC7 else 0x8014F760,a0=O,limit=240000)
            error=max(abs(v-w)for i,values in enumerate(body_pose(c))for v,w in zip(values,unpack_pose(x.tracks[slot][i].sample(1))))
            case.assertEqual([r['action']for r in c.status_requests],[action]);case.assertEqual(c.current['file'],case.context.files['RODMAN_ANIM_'+slot])
            case.assertEqual(c.float_at(O+0x78),1.);case.assertEqual(c.read(FP+0x198),0);case.assertLessEqual(error,1e-4)
            case.assertEqual(tuple(c.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4)),case.context.tilt_rows[action]['callbacks'])
            case.rows.append(dict(facing=facing,action=action,slot=slot,actual_native_constructor=True,statuses=c.status_requests,actual25_TRS_error=error))
    case.assertEqual(len(case.rows),12)


def body_input_endpoints(case):
    x=case.player;counts=dict(input=0,body=0,end=0)
    for facing in(-1,1):
        for action,sx,sy in STICKS:
            slot=NEW_ACTIONS[action];row=TILTS[slot]
            for control,tap,held in(('fresh_A',0x8000,0),('held_A_only',0,0x8000),('wrong_tap',0x4000,0),('none',0,0)):
                c=case.fixture(facing=facing);c.write(FP+0x1C2,(sx*facing)&255,1);c.write(FP+0x1C3,sy&255,1)
                c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2);c.run(0x8014FB1C if action==0xC7 else 0x8014F8C0,a0=O,limit=240000)
                wanted=[action]if control=='fresh_A'else[]
                case.assertEqual([r['action']for r in c.status_requests],wanted);case.assertEqual(bool(c.r[2]),bool(wanted))
                case.rows.append(dict(group='actual_input',facing=facing,action=action,control=control,statuses=c.status_requests));counts['input']+=1
            c=case.fixture(action,facing);on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
            for tick in range(row['duration']+1):
                if tick:x.advance(c,callbacks=False)
                expected=np.asarray([unpack_pose(x.tracks[slot][i].sample(tick))for i in range(25)])
                error=float(np.abs(np.asarray(body_pose(c))-expected).max());case.assertLessEqual(error,1e-4)
                hits=[bool(c.read(FP+0x294+i*0xC4))for i in range(4)]
                case.assertEqual(hits,[on<=tick<off]*len(row['sides'])+[False]*(4-len(row['sides'])))
                case.rows.append(dict(group='actual_body_events',facing=facing,action=action,tick=tick,actual25_TRS_error=error,actual_hitboxes=hits));counts['body']+=1
            for control,tap,held in(('fresh_A',0x8000,0),('held_A_only',0,0x8000),('none',0,0)):
                c=case.fixture(action,facing)
                for tick in range(1,row['duration']+3):
                    x.advance(c,tap=tap,held=held)
                    if c.status_requests:break
                # Actual V14: main reaches Idle0, then the newly reloaded Idle
                # interrupt consumes a fresh A in the same native dispatch.
                wanted=[0xA,0xBE]if control=='fresh_A'else[0xA]
                case.assertEqual([r['action']for r in c.status_requests],wanted);case.assertEqual(tick,row['duration'])
                idle=c.status_requests[0]
                case.assertEqual(idle['previous'],action);case.assertEqual(idle['native_loaded_first_clock'],0.)
                expected_idle=np.asarray([unpack_pose(x.tracks['IDLE'][i].sample(0))for i in range(25)])
                idle_error=float(np.abs(np.asarray(idle['native_loaded_first_pose'])-expected_idle).max())
                case.assertLessEqual(idle_error,1e-4)
                if control=='fresh_A':
                    jab=c.status_requests[1];init=jab['pending_status_lifecycle']
                    case.assertEqual(jab['previous'],0xA);case.assertEqual(jab['native_caller'],'0x8014ea84')
                    case.assertEqual(jab['source_clock_before'],0.);case.assertEqual(jab['native_loaded_first_clock'],0.)
                    case.assertEqual(jab['source_pose_before'],idle['native_loaded_first_pose'])
                    case.assertEqual(init['actual_pending_callback'],'0x8014ea04')
                    case.assertTrue(init['actual_callback_returned_and_cleared']and init['anim_heap_9D0_unchanged'])
                    case.assertTrue(init['actual_A0C_JALR_and_return_clear_executed']and init['actual_initializer_was_untrapped'])
                    case.assertEqual(init['actual_native_status'],0xBE)
                    case.assertEqual(init['source_clock_before'],init['source_clock_after'])
                    case.assertEqual(c.read(FP+0xA0C),0);case.assertEqual(c.read(FP+0x24),0xBE)
                    # Labels belong to this actual capture, never old63 addresses.
                    callbacks=[x.labels['RodmanKit.main_'],x.labels['RodmanKit.queue_interrupt_'],0x800D8BB4,0x800DDF44]
                    case.assertEqual(jab['actual_callbacks_after_compiled_hook'],callbacks)
                    case.assertEqual(c.float_at(O+0x78),1.)
                    loaded=np.asarray([unpack_pose(x.tracks['JAB_1'][i].sample(0))for i in range(25)])
                    post=np.asarray([unpack_pose(x.tracks['JAB_1'][i].sample(1))for i in range(25)])
                    case.assertLessEqual(float(np.abs(np.asarray(jab['native_loaded_first_pose'])-loaded).max()),1e-4)
                    case.assertLessEqual(float(np.abs(np.asarray(body_pose(c))-post).max()),1e-4)
                else:
                    case.assertEqual(c.read(FP+0x24),0xA);case.assertEqual(c.float_at(O+0x78),0.)
                case.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))
                case.rows.append(dict(group='actual_finite_endpoint',facing=facing,action=action,control=control,end_tick=tick,statuses=c.status_requests,
                    actual_Idle0_before_optional_same_tick_Jab1=True,actual_Idle0_native25_error=idle_error,
                    same_tick_fresh_A_Jab1=control=='fresh_A'));counts['end']+=1
    case.assertEqual(counts,dict(input=48,body=392,end=36))


def hand_Size(case):
    x=case.player;proof=case.context.tilt_records
    for facing in(-1,1):
        for factor in(.5,1.,2.):
            for slot,row in TILTS.items():
                c=case.fixture(row['native_actions'][0],facing,factor)
                for tick in range(row['markers']['HIT_OFF']):
                    if tick:x.advance(c,callbacks=False)
                    if tick<row['markers']['HIT_ON']:continue
                    for sphere in proof['new_hand_contacts'][slot]:
                        center,radius,outside=CONTACT.point(x,c,slot,tick,sphere,case.clouds[sphere['joint']-4])
                        coefficient=1. if factor==1 else struct.unpack('>f',struct.pack('>I',0x3F330000 if factor<1 else 0x3FA60000))[0]
                        damage=round(float(np.float32(sphere['damage'])*np.float32(coefficient)))
                        case.assertEqual(c.read(FP+0x294+sphere['index']*0xC4+0xC),damage)
                        case.assertAlmostEqual(radius,math.trunc(sphere['radius']*2*factor)/2,places=4)
                        case.rows.append(dict(facing=facing,Size=factor,slot=slot,tick=tick,side=sphere['side'],actual_point=center.tolist(),actual_radius=radius,actual_damage=damage,maximum_outside=outside))
    case.assertEqual(len(case.rows),144)


def victims(case):
    x=case.player;proof=case.context.tilt_records
    table=SSBtbl.fromROM(N64(x.rom.data));stock=struct.unpack_from('>I',x.rom.data,0x92610)[0]
    main=bytes(table[x.rom.word(stock)].extract('data'));off=x.rom.word(stock+0x60);attributes=main[off:off+0x348]
    case.assertEqual(len(attributes),0x348)
    for facing in(-1,1):
        for factor in(.5,1.,2.):
            for slot,row in TILTS.items():
                for control in('hit','miss','sweep',*(['group_overlap']if len(row['sides'])==2 else [])):
                    c=case.fixture(row['native_actions'][0],facing,factor)
                    for _ in range(row['markers']['HIT_ON']):x.advance(c,callbacks=False)
                    fitted=[CONTACT.point(x,c,slot,row['markers']['HIT_ON'],s,case.clouds[s['joint']-4])for s in proof['new_hand_contacts'][slot]]
                    record=CONTACT.victim_case(x,c,[r[0]for r in fitted],[r[1]for r in fitted],control,attributes)
                    case.rows.append(dict(facing=facing,Size=factor,slot=slot,**record))
    case.assertEqual(len(case.rows),78)


def ordinary_display_and_hook(case):
    x=case.player;ctx=case.context
    hand_index=next(j['index']for j in ctx.profile['joints']if j['name']=='hand.R')
    field=ctx.profile['descriptor']['high_offset']+hand_index*44+4
    actual_hand_dl=MODEL_BASE+target(ctx.model,field)
    for facing in(-1,1):
        for action,slot in NEW_ACTIONS.items():
            row=TILTS[slot]
            for tick in(0,row['markers']['HIT_ON']-1,row['markers']['HIT_ON'],row['markers']['HIT_OFF'],row['duration']):
                c=case.fixture(action,facing);hand=c.read(FP+0x928);case.assertEqual(hand,NODES+hand_index*0x100)
                c.map(MODEL_BASE,ctx.model);c.map(x.model_slot,struct.pack('>I',MODEL_BASE));c.write(hand+0x50,actual_hand_dl)
                c.float_at(O+0x78,tick);seen=[]
                def draw(state):
                    case.assertEqual(state.r[4],O);seen.append(state.read(hand+0x50))
                c.traps[0x800F293C]=draw
                c.run(x.labels['RodmanKit.display_'],a0=O,limit=160000)
                case.assertEqual(seen,[actual_hand_dl]);case.assertEqual(c.read(hand+0x50),actual_hand_dl)
                case.rows.append(dict(group='actual_display_delegate',facing=facing,action=action,tick=tick,actual_empty_hand_DL=actual_hand_dl,held_ball_not_substituted=True))
    for action in NEW_ACTIONS:
        for control in('valid','foreign_kind','broken_FP_backlink','broken_GObj_FP'):
            c=case.fixture(action);before=bytes(c.read(FP+i,1)for i in range(0xC00))
            if control=='foreign_kind':c.write(FP+8,ctx.own_id^1)
            elif control=='broken_FP_backlink':c.write(FP+4,O+0x400)
            elif control=='broken_GObj_FP':c.write(O+0x84,FP+0x800)
            before=bytes(c.read(FP+i,1)for i in range(0xC00))
            c.r[5]=action;c.run(x.labels['RodmanKit.on_action_changed_'],a0=FP,limit=160000)
            case.assertEqual(bytes(c.read(FP+i,1)for i in range(0xC00)),before)
            case.rows.append(dict(group='existing_hook_unrelated_state',action=action,control=control,no_late_old_kit_writes=True))
    case.assertEqual(len(case.rows),84)


def physics_map(case):
    x=case.player
    for action in NEW_ACTIONS:
        for facing in(-1,1):
            for grounded in(False,True):
                c=case.fixture(action,facing);c.float_at(FP+0x60,facing*16.);c.float_at(FP+0x48,facing*16.);c.float_at(FP+0x4C,0.)
                before=c.float_at(FP+0x60);c.run(c.current['callbacks'][2],a0=O,limit=160000);after=c.float_at(FP+0x60)
                case.assertTrue(math.isfinite(after));case.assertLessEqual(abs(after),abs(before)+1e-5)
                seen=[]
                def terrain(state):
                    case.assertEqual(state.r[4],O);seen.append(dict(caller=hex(state.r[31]-8),grounded=grounded));state.r[2]=int(grounded)
                c.traps[0x800DDE50]=terrain
                c.run(c.current['callbacks'][3],a0=O,limit=240000)
                case.assertEqual(len(seen),1)
                if grounded:
                    case.assertFalse(c.status_requests);case.assertEqual(c.read(FP+0x14C),0)
                else:
                    case.assertEqual(len(c.status_requests),1);case.assertIn(c.status_requests[0]['action'],(0x1A,0x1B))
                    case.assertEqual(c.read(FP+0x14C),1);case.assertEqual(c.read(FP+0x148,1),1)
                case.rows.append(dict(action=action,facing=facing,supplied_terrain_grounded=grounded,actual_ground_velocity_before=before,
                                      actual_ground_velocity_after=after,actual_native_map_and_fall_statuses=c.status_requests,terrain_service=seen))
    case.assertEqual(len(case.rows),24)
