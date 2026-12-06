"""Root-only unbound Mundo arrival90/settle30/Wait native lifecycle prototype.

This does not install/compile File resources or qualify full SetStatus/actor
construction, graphics caches, world surfaces, terrain, audible output or GPU.
"""
import argparse
import math
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo import arrival_entry_fixture_v2 as N
from scripts.drmundo import probe_retained_Idle_slope_events_v2 as E
from tests.blitz_mips import STOP
F,M = N.F,N.M
BASE = F.BASE/'typed16-entry-carrier-v1'
CARRIER_SHA = '29b4bd5e8a60b26e7551885b17ffcb07221dea92fd14b448ba6b17ae7c8beb05'
CARRIER_ROOT_SHA = 'c38f50ad652aaadd92b76c5213f0661c8b377271fdf3d9a78b31aa4598791905'
CARRIER_ROOT_PATH = BASE/'root-entry-carrier-review-v1.json'
VISUAL = F.SOURCE/'encoded-v1/worker-full-visual-review-v1.json'
VISUAL_SHA = 'e45f2ab501332eeee1fb25fda6bdf869754aee1b1f2da5607fa0fdfa09676018'
WAIT = F.BASE/'direct-Wait-resource-reset-v2/direct-Wait-resource-reset.json'
WAIT_SHA = '7c40265ba18ab62045f8fbe6459f844e2fc30edea024534c395fde82bd3f266d'
WAIT_ROOT = WAIT.parent/'root-direct-Wait-v2-review.json'
WAIT_ROOT_SHA = '92b99096b1303c8f81d571a92c51edb6c1e491343f5663f213a78ac0cc7718ef'


def prerequisites():
    F.need(CARRIER_ROOT_SHA is not None, 'Held for actual carrier root review literal')
    carrier = F.read(BASE/'entry-carrier.json'); review = F.read(CARRIER_ROOT_PATH)
    F.need(F.sha(BASE/'entry-carrier.json') == CARRIER_SHA and F.sha(CARRIER_ROOT_PATH) == CARRIER_ROOT_SHA and
        carrier['completed'] and carrier['pass_source_program_transport_only'] and
        carrier['schema']=='drmundo-source61-typed16-neutral-TransN-carrier-v1' and
        carrier['helper_sha256']==F.sha(N.C.__file__) and carrier['source_sha256']==F.SOURCE_SHA and
        carrier['entry_flags']==N.C.ENTRY_FLAGS and carrier['native_entry_order']==N.C.ENTRY_ORDER and
        review['schema']=='drmundo-root-source61-typed16-entry-carrier-review-v1' and
        review['actual_carrier_sha256']==CARRIER_SHA and
        review['all25_body_spans_and_ordinary26_reconstruction_RAW_exact'] and
        review['own_Main_entry26_independent_reader_and_neutral_root_verified'] and
        review['accepted_for_bounded_unbound_native_entry_lifecycle_only'] and
        not review['compiled_File_or_full_actor_or_GPU_accepted'], 'Exact source-only carrier/root scope required')
    visual,wait,wait_review = F.read(VISUAL),F.read(WAIT),F.read(WAIT_ROOT)
    F.need(F.sha(VISUAL)==VISUAL_SHA and visual['completed'] and
        visual['all16_boards_personally_viewed'] and visual['source_sha256']==F.SOURCE_SHA and
        visual['accepted_for_exact_source_program_entry_transport_preparation_only'] and
        F.sha(WAIT)==WAIT_SHA and wait['completed'] and wait['pass_direct_Wait_request_resource_reset_only'] and
        F.sha(WAIT_ROOT)==WAIT_ROOT_SHA and wait_review['actual_result_sha256']==WAIT_SHA,
        'Actual reviewed source61 visuals and direct Wait prototype prerequisite')
    for slot,row in carrier['resources'].items():
        source = F.SOURCE/'animations'/(slot+'.bin')
        F.need(F.sha(row['path'])==row['sha256'] and F.sha(source)==row['source_sha256'] and
            N.C.derive(source.read_bytes(),row['duration'])==Path(row['path']).read_bytes(),
            'Exact own source-to-serializer carrier, no arbitrary stream override')
    return carrier


def native_words(case):
    words = {0x8013DBE0:0x27BDFFC0,0x8013DD68:0x0C037BB2,
             0x8013DD80:0x0C039BC9,0x8013DD88:0x0C04F6EB,
             0x8013E040:0x0C039BC9,0x8013E048:0x0C04F6EB,
             0x8013E224:0x0C039BC9,0x800E6F9C:0xAE2B0024,
             0x800E75A8:0x8E2B09CC,0x800E75AC:0x8FAE0024,0x800E75B0:0x00008025,
             0x800E7810:0x0543000D,0x800E7814:0x8E2E0190,
             0x800E7844:0x8E2E0190,0x800E7848:0x30820001}
    F.need(all(case.rom.word(pc)==word for pc,word in words.items()), 'Actual own-ROM entry/loader opcodes')
    return {hex(pc):hex(word) for pc,word in words.items()}


def pose(case,c,slot,tick,facing,anchor,heap):
    case.assertEqual(c.read(M.FP+8),case.own_id)
    case.assertEqual(c.read(M.FP+4),M.O); case.assertEqual(c.read(M.O+0x84),M.FP)
    case.assertEqual(c.read(M.FP+0x9D0),heap); case.assertEqual(c.read(M.FP+0xA0C),0)
    case.assertEqual([c.float_at(M.TOP+off) for off in (0x1C,0x20,0x24)],list(anchor))
    case.assertEqual(c.read(M.TOP+0x74),0xFF7FFFFF)
    case.assertEqual(c.read(M.O+0x80),0,'No fabricated END animation callback')
    case.assertEqual(N.signed(c.read(M.FP+0x44)),facing)
    case.assertAlmostEqual(c.float_at(M.TOP+0x34),facing*math.pi/2,delta=1e-6)
    case.assertEqual(c.read(M.FP+0xB24),0)
    case.assertEqual(c.read(M.NODES+0x14),M.TOP)
    case.assertEqual(c.read(M.TOP+0x10),M.NODES)
    role_rows=[]; maximum=0.
    terminal = slot!='IDLE' and tick==F.SLOTS[slot]['duration']
    for i in range(25):
        node=c.read(M.FP+0x8E8+(i+4)*4); case.assertEqual(node,M.NODES+i*0x100)
        expected=list(F.unpack_pose(case.decoded[slot][i].sample(tick)))
        actual=[c.float_at(node+off) for off in M.TRS]
        error=max(abs(a-b) for a,b in zip(actual,expected)); maximum=max(maximum,error)
        case.assertLessEqual(error,1e-4)
        case.assertEqual(c.read(node+0x78),0x3F800000)
        case.assertEqual(c.float_at(node+0x7C),0 if terminal else tick)
        if terminal:
            case.assertEqual(c.read(node+0x74),0xFF7FFFFF)
            case.assertEqual(c.read(c.read(node+0x70),2),0)
        role_rows.append(dict(game=i+4,node=node,actual=actual,expected=expected,maximum_scalar_error=error,
            frame_word=c.read(node+0x7C),wait_word=c.read(node+0x74),cursor=c.read(node+0x70),AObj_head=c.read(node+0x6C)))
    trans = c.read(M.FP+0x8EC)
    if slot!='IDLE':
        case.assertEqual(trans,N.HNODE)
        case.assertEqual([c.float_at(trans+off) for off in M.TRS],[0.,0.,0.,0.,0.,0.,1.,1.,1.])
        case.assertEqual(c.read(trans+0x10),0)
        case.assertEqual(c.read(trans+0x14),M.TOP)
        case.assertEqual(c.float_at(trans+0x7C),0 if terminal else tick)
        if terminal:case.assertEqual(c.read(trans+0x74),0xFF7FFFFF)
        case.assertEqual(c.read(M.FP+0x198),N.C.ENTRY_FLAGS)
    else:
        case.assertEqual(trans,0); case.assertEqual(c.read(M.FP+0x198),1)
        case.assertEqual((c.read(M.FP+0x14C),c.read(M.FP+0xEC)),(0,73))
        case.assertEqual(c.read(M.NODES+8),0)  # detached TransN is actually ejected
        case.assertEqual(c.read(M.FP+0x191,1)&0x4F,0)
        case.assertEqual(c.read(M.FP+0x18E,1)&0x90,0)
    return dict(slot=slot,tick=tick,status=c.read(M.FP+0x24),TopN=[c.float_at(M.TOP+o) for o in M.TRS],
        TransN=trans,maximum_body_scalar_error=maximum,roles=role_rows,
        native_GObj_clock_word=c.read(M.O+0x78),saved_entry_LR=N.signed(c.read(M.FP+0xB1C)),
        actual_visibility_bytes=[c.read(M.FP+0x18C+i,1) for i in range(16)])


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1', 'Root existing sole heavy helper only')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(); ready=F.read(args.readiness); F.frozen(ready); carrier=prerequisites()
    F.need(ready['actual_unbound_entry_lifecycle'] is None, 'Fresh unbound native lifecycle only')
    baseline,author,audit,profile=F.authority()
    output=args.output_dir.resolve()
    F.need(output.is_relative_to(F.BASE) and not output.exists() and not output.is_relative_to(F.SOURCE),
           'Fresh disjoint native output; source/package immutable')
    output.mkdir(parents=True); result=dict(schema='drmundo-unbound-source61-native-entry-lifecycle-v2',
        completed=False,cases=[],begin_controls=[],body_rows=0,role_observations=0,ordinary_updates=0,
        natural_Wait_calls=0,compiled_File_or_full_SetStatus_or_actor_accepted=False,
        geometry_cache_world_Size_terrain_audible_camera_GPU_or_install_accepted=False)
    receipt=output/'native-entry-lifecycle.json'; case=c=None; started=time.perf_counter()
    def save():F.write(receipt,result)
    try:
        case=N.Case(); result['actual_mapping']=case.prepare(carrier); result['native_words']=native_words(case)
        code,start_event,end_event=N.assemble(output,case.own_id)
        result['unbound_assembly']=dict(source_sha256=F.sha(output/'unbound-entry.asm'),
            binary_sha256=F.sha(output/'unbound-entry.bin'),base=N.CODE,start_events=start_event,end_events=end_event)
        case.retained_event_base=0x81404000
        for mode in ('valid','foreign_kind','FP_owner','GObj_FP','invalid_saved_LR'):
            c=case.fixture(-1,code,start_event,end_event)
            c.r[16],c.r[17]=M.FP,M.O; c.write(M.FP+0xB1C,-1); c.write(M.FP+0xB24,1); c.write(M.FP+0x44,0)
            if mode=='foreign_kind':c.write(M.FP+8,case.own_id+1)
            elif mode=='FP_owner':c.write(M.FP+4,M.O+0x100)
            elif mode=='GObj_FP':c.write(M.O+0x84,M.FP+0x100)
            elif mode=='invalid_saved_LR':c.write(M.FP+0xB1C,0)
            stack=c.r[29]; c.r[31]=STOP
            before=len(c.writes); c.run(N.CODE,stop_at=N.V.CONTINUE,limit=1000)
            writes=c.writes[before:]; case.assertEqual(writes,[(M.FP+0x44,4),(M.FP+0xB24,4)] if mode=='valid' else [])
            case.assertEqual((c.r[29],c.r[31],c.r[16],c.r[17]),(stack,STOP,M.FP,M.O))
            result['begin_controls'].append(dict(mode=mode,actual_writes=writes,SP=c.r[29],RA=c.r[31]))
        for facing in (-1,1):
            result['active_case']=dict(facing=facing,phase='actual initializer'); save()
            c=case.fixture(facing,code,start_event,end_event)
            retained=E.authority(case); c.map(case.retained_event_base+0x6C,E.SPAN)
            anchor=(900.,135.,0.); heap=c.read(M.FP+0x9D0)
            for axis,value in enumerate(anchor):c.float_at(M.TOP+0x1C+axis*4,value)
            c.write(M.FP+0xEC,73)
            c.run(0x8013DBE0,a0=M.O,limit=400000)
            rows=[]; transitions=[]; terminal_before_initializer=[]
            for tick in range(121):
                result['active_case']=dict(facing=facing,tick=tick,phase='native sequential body/physics/main'); save()
                if tick:
                    previous=c.read(M.FP+0x24)
                    c.run(0x800E0830,a0=M.O,limit=160000); result['ordinary_updates']+=1
                    if tick in (90,120):
                        terminal_slot='ENTRANCE_ARRIVE' if tick==90 else 'ENTRANCE_SETTLE'
                        terminal_tick=90 if tick==90 else 30
                        terminal=pose(case,c,terminal_slot,terminal_tick,facing,anchor,heap)
                        case.assertEqual(c.read(M.O+0x78),0,'Actual finite END precedes natural native main callback')
                        terminal_before_initializer.append(terminal)
                    callbacks=N.CALLBACKS[previous]
                    c.run(callbacks[2],a0=M.O,limit=160000)
                    c.run(callbacks[0],a0=M.O,limit=300000)
                    if c.read(M.FP+0x24)!=previous:transitions.append([tick,previous,c.read(M.FP+0x24)])
                slot='ENTRANCE_ARRIVE' if tick<90 else 'ENTRANCE_SETTLE' if tick<120 else 'IDLE'
                local=tick if tick<90 else tick-90 if tick<120 else 0
                expected_status=(0xE0 if facing==1 else 0xE1) if tick<90 else (0xE2 if facing==1 else 0xE3) if tick<120 else 0xA
                case.assertEqual(c.read(M.FP+0x24),expected_status)
                rows.append(pose(case,c,slot,local,facing,anchor,heap))
                result['body_rows']+=1; result['role_observations']+=25
            case.assertEqual(transitions,[[90,0xE0 if facing==1 else 0xE1,0xE2 if facing==1 else 0xE3],
                                          [120,0xE2 if facing==1 else 0xE3,0xA]])
            case.assertEqual([row['action'] for row in c.entry_requests],[transitions[0][1],transitions[0][2],0xA])
            case.assertEqual(len(terminal_before_initializer),2)
            case.assertEqual([r['kind'] for r in c.entry_topology],['GC_DObj_allocate_service','FTParts_free_service',
                                                                   'GC_DObj_free_service_after_native_eject'])
            case.assertEqual({k:c.entry_native_counts[k] for k in ('initializer','owned_begin','common_begin',
                'hidden_create','hidden_reparent','hidden_eject','End_setter','Wait')},
                dict(initializer=1,owned_begin=1,common_begin=1,hidden_create=1,hidden_reparent=1,
                     hidden_eject=1,End_setter=1,Wait=1))
            result['natural_Wait_calls']+=1
            result['cases'].append(dict(facing=facing,rows=rows,transitions=transitions,actual_requests=c.entry_requests,
                topology=c.entry_topology,service_callers=c.entry_service_callers,resource_resets=c.entry_resource_resets,
                display_queue_service=c.entry_display,retained_Idle_stream=retained,
                actual_native_entries=c.entry_native_counts,actual_native_events=c.entry_events,
                terminal_source_rows_before_real_initializer=terminal_before_initializer,
                graph_hidden_create_reparent_detach_eject_native=True,anim_heap_before_after=[heap,c.read(M.FP+0x9D0)]))
            save()
        F.need((len(result['cases']),len(result['begin_controls']),result['body_rows'],result['role_observations'],
                result['ordinary_updates'],result['natural_Wait_calls'])==(2,5,242,6050,240,2),
               'Complete two-facing unbound90/30/Wait protocol and reciprocal controls')
        F.need(F.S.baseline265()==baseline,'Canonical265/source59/native58 must remain exact')
        F.frozen(ready)
        result.pop('active_case',None)
        result.update(completed=True,pass_unbound_native_entry_lifecycle_only=True,seconds=time.perf_counter()-started,
            source_sha256=F.SOURCE_SHA,carrier_sha256=CARRIER_SHA,helper_sha256=F.sha(__file__),
            explicit_boundaries=N.__doc__)
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc()
        if case is not None:result['fault_before_any_restore']=case.fault
        if c is not None:result['actual_PC']=c.pc;result['actual_registers']=c.r
        try:save()
        except BaseException:error.add_note('Secondary entry diagnostic failure: '+traceback.format_exc())
        raise


if __name__=='__main__':main()
