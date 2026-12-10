"""V3 Boris131 smoke: conditional-branch fallback observation, same native actor.

The frozen V4 observer/state/controller are imported, not copied or patched.
The cohort earns two fresh baseline129 late chains; historical early traces
cannot stand in for those. Only raw controller bytes are host inputs.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.captured_jab_subject_v2 import CapturedBoris129,need,sha,safe,inventory,load
from scripts.boris.captured_jab_blend_private_v2 import CapturedBoris131Private
from scripts.boris.private_jab_blend_observer_v3 import (
    PrivateManContext,BlendObserve,scrubbed_banks,check_runtime)
from scripts.boris.probe_native_jab_chain_v4 import Observe,state,controller,code_readset
from scripts.boris.probe_native_tween_primitive_v2 import body_pool
from scripts.boris import native_jab_man_v2 as M

MICRO52='a31d6c7d19703e8ce11bad068bd8304c980fb798956a58a7cbbe177669fdc5ba'
BASELINE='2ad2f991d4353381eb292c575a0c7d2ed35b5906556631eea970b99908681f31'
PLANS={'single':(), 'early_chain':((0xBE,9.,'JAB2'),(0xBF,11.,'JAB3')),
       'late_chain':((0xBE,20.,'JAB2'),(0xBF,18.,'JAB3'))}


def additional_state(ctx):
    return dict(jumps_used=ctx.q.read(ctx.fp+0x148,1),status_total_tics=ctx.q.read(ctx.fp+0x1C),
        motion_script_buffers_hex=ctx.block(ctx.fp+0x868,0x80).hex(),
        native_map_callback=ctx.q.read(ctx.fp+0x9E4))


class AdditionalObserve:
    """Only additional observations; inherited V4/BlendObserve semantics stay intact."""
    def close(self,pc):
        waiting=[r for r in self.pending if not r['returned']]
        super().close(pc)
        for row in waiting:
            if row['returned']:row['after_additional']=additional_state(self.ctx)

    def entry(self,pc):
        self.close(pc);first=len(self.events)
        super().entry(pc)
        for row in self.events[first:]:row['before_additional']=additional_state(self.ctx)


class BaselineObserve(AdditionalObserve,Observe):pass
class PrivateObserve(AdditionalObserve,BlendObserve):pass


def callback_fields(ctx,row):
    labels=ctx.view.labels;action=row['status']
    update={0xBE:'jab1_update_',0xBF:'jab2_update_',0xDC:'jab3_update_'}
    interrupt={0xBE:'jab1_interrupt_',0xBF:'jab2_interrupt_'}
    if action in update:
        need(row['actual_callbacks'][0]==labels['BorisJabBlend.'+update[action]],
             'Actual native status lacks the owned update wrapper')
    if action in interrupt:
        need(row['actual_callbacks'][2]==labels['BorisJabBlend.'+interrupt[action]],
             'Actual native status lacks the owned interrupt wrapper')


def one_context(view,facing,scenario,private):
    need(scenario in PLANS,'Explicit single/early/late input domain required')
    ctx=(PrivateManContext if private else M.ManContext)(view,facing)
    obs=(PrivateObserve if private else BaselineObserve)(ctx)
    initial=additional_state(ctx)
    out=dict(facing=facing,scenario=scenario,role='private131' if private else 'baseline129',
        frames=[],events=obs.events,native_caller_witnesses=obs.callsites,controller_inputs=[],
        actual_descriptor=ctx.submitted_descriptor.hex(),default_descriptor=ctx.default_descriptor.hex(),
        actor=ctx.actor,FP=ctx.fp,actual_body_domain=ctx.body_domain,body_domain_proof=ctx.body_domain_proof,
        native_sizing_row=ctx.own_sizes,real_animation_heap=dict(base=ctx.anim,bytes=ctx.anim_size),
        stage=ctx.stage_observation,native_control_boundary=ctx.control_boundary,
        native_processes=ctx.processes,initialization=ctx.q.initialization_receipt,
        constructor_additional_state=initial)
    if private:out['private_static_record_image']=ctx.record_image_boundary
    settled=0;started=False;wait_suffix=0;requested=[];order=[];last_hold=False
    try:
        for tick in range(96):
            obs.tick=tick;before=state(ctx,False);held=0
            if not started and settled>=3:
                held=0x8000;started=True;requested.append('JAB1')
            elif started and not last_hold:
                for action,clock,slot in PLANS[scenario]:
                    if before['status']==action and slot not in requested:
                        need(before['clock']<=clock,'Requested legal handoff clock was skipped; no retimed input')
                        if before['clock']==clock:
                            held=0x8000;requested.append(slot);break
            out['controller_inputs'].append(dict(iteration=tick,**controller(ctx,held)))
            last_hold=bool(held)
            ctx.invoke(0x8000A5E4)
            after=state(ctx);after.update(additional_state(ctx),iteration=tick);out['frames'].append(after)
            if not order or order[-1]!=after['status']:order.append(after['status'])
            need(after['LR']==facing and not after['percent'] and not any(after['jostle']),
                 'Facing/damage/jostle interference invalidates the input scenario')
            need(after['kinetics']==0 and after['floor_line']==1 and after['rate']==1,
                 'Actor left the declared native floor/normal-rate scenario')
            need(after['jumps_used']==initial['jumps_used'],'Grounded jab changed its actual constructor jump count')
            finished=False
            if not started:
                settled=settled+1 if after['status']==10 else 0
                need(tick<29 or settled>=3,'Three neutral native Wait updates were not earned within30')
            elif after['status']==10:
                wait_suffix+=1;finished=wait_suffix==4
            else:
                need(after['status'] in (0xBE,0xBF,0xDC),'Unexpected status in single/early/late jab scenario')
            if private:
                callback_fields(ctx,after)
                after['record_post_GC_hex']=scrubbed_banks(ctx)
            _,pool=body_pool(ctx)
            need(pool['body_AObjs']<=225,'Actor exceeded the ordinary225-body AObj bound')
            ctx.check()
            if finished:break # The final Wait GC receives every check above too.
        else:raise ValueError('Requested jab/Wait suffix did not complete within96 scheduler updates')
        expected=[10,0xBE,10] if scenario=='single' else [10,0xBE,0xBF,0xDC,10]
        need(order==expected and wait_suffix==4 and not obs.pending and all(e['returned'] for e in obs.events),
             'Native jab status sequence/return/Wait suffix incomplete')
        joins=[e for e in obs.events if e['kind']=='SetStatus' and e['after']['status'] in(0xBF,0xDC)]
        clocks=[e['before']['clock'] for e in joins]
        expected_clocks=[] if scenario=='single' else ([10.,12.] if scenario=='early_chain' else [21.,19.])
        need(clocks==expected_clocks,'Actual requested early/late handoff domain was not earned')
        pulses=[r['iteration'] for r in out['controller_inputs'] if r['tap']==0x8000]
        if scenario!='late_chain':need(pulses==([3] if scenario=='single' else [3,12,23]),
            'Existing single/early raw-input schedule drifted')
        if private:check_runtime(ctx,out,obs,scenario)
        _,pool=ctx.actor_aobjs()
        out.update(passed=True,status_order=order,requested_controller_pulses=requested,
            actual_raw_A_iterations=pulses,actual_handoff_clocks=clocks,Wait_suffix=wait_suffix,
            live_native_pool=pool,actual_AObj_and_malloc_events=ctx.q.events,
            real_native_mallocs=ctx.q.malloc_rows,actual_audio_enqueue_service=ctx.device_audio,
            actual_rumble_device_service=ctx.device_rumble,host_controller_writes=ctx.q.host_controller_writes,
            actual_motion_pointer_reads={str(k):sorted(v) for k,v in ctx.q.motion_pointer_reads.items()})
    except BaseException as e:
        out.update(passed=False,error=repr(e),traceback=traceback.format_exc(),fault=dict(
            PC=ctx.q.pc,RA=ctx.q.r[31],SP=ctx.q.r[29],GPR=list(ctx.q.r),
            pending_status_or_callback=obs.pending,native_calls=list(ctx.q.calls)[-30:],
            allocation=ctx.q.allocation_observation),real_native_mallocs=ctx.q.malloc_rows)
        e.jab_partial=out;raise
    finally:
        ctx.q.native_entry_observer=None;ctx.q.movement_close_returns=None;ctx.restore_controller()
    try:
        out['native_destroy']=ctx.destroy()
        if private:out['record_after_destroy_hex']=scrubbed_banks(ctx)
    except BaseException as e:
        out.update(passed=False,cleanup_error=repr(e));e.jab_partial=out;raise
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('capture','package','readiness','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--mode',choices=('smoke','cohort'),required=True)
    for name in('smoke','baseline-capture','baseline-package','baseline-readiness','baseline-native'):
        ap.add_argument('--'+name,type=Path)
    a=ap.parse_args();started=time.monotonic()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole heavy lease required')
    ready=load(a.readiness)
    need(ready['schema']=='boris-private131-native-blend-smoke-readiness-v3' and
         ready['current_stage6_micro52_sha256']==MICRO52,'Current stage6/Micro52 readiness required')
    # Actual capture authorities remain pending until Root's compile/static review.
    for name in('rom_sha256','symbols_sha256','build_sha256','static_reader_sha256'):
        need(type(ready[name]) is str and len(ready[name])==64,'DISABLED: matching capture pin pending: '+name)
    cohort=a.mode=='cohort';baseline_args=(a.baseline_capture,a.baseline_package,a.baseline_readiness,a.baseline_native)
    need((a.smoke is not None)==cohort and (all(p is not None for p in baseline_args) if cohort else
         all(p is None for p in baseline_args)),'Cohort requires actual smoke and all four explicit baseline inputs')
    cap,package,out=map(safe,(a.capture,a.package,a.output))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris') and
         not out.is_relative_to(cap) and not out.is_relative_to(package),'Fresh disjoint artifact report required')
    protected={str(safe(a.readiness)):sha(a.readiness)}
    for group in('consumed_code_RAW','primary_evidence_RAW'):
        for relative,digest in ready[group].items():
            need(sha(ROOT/relative)==digest,'Frozen code/primary input differs: '+relative)
            protected[str(ROOT/relative)]=digest
    need(sha(cap/'compiled-reader-v2.json')==ready['static_reader_sha256'] and
         load(cap/'compiled-reader-v2.json')['passed'] is True,'Actual current static131 readback required')
    view=CapturedBoris131Private(cap,package,ready)
    closure=code_readset();need(closure==ready['consumed_code_RAW'],'Actual imported code closure differs')
    capture_before=inventory(cap);package_before=inventory(package)
    references=[];baseline_view=None;old=None;baseline_before=None;baseline_package_before=None
    if cohort:
        need(sha(a.baseline_native)==BASELINE==ready['baseline_native_sha256'] and
             sha(a.baseline_readiness)==ready['baseline_readiness_sha256'],'Actual baseline reference pins differ')
        old=load(a.baseline_native)
        need(old['passed'] is True and old['mode']=='chain' and
             old['protections']['all_inputs_unchanged'] is True,'Completed original129 reference required')
        baseline_view=CapturedBoris129(a.baseline_capture,a.baseline_package,load(a.baseline_readiness))
        need(baseline_view.capture==view.baseline and old['source129_RAW']==baseline_view.RAW and
             old['ROM_sha256']==sha(baseline_view.rom_path),'Explicit baseline role/source/ROM differs')
        need(not out.is_relative_to(baseline_view.capture) and not out.is_relative_to(baseline_view.package),
             'Report may not mutate baseline inputs')
        baseline_before=inventory(baseline_view.capture);baseline_package_before=inventory(baseline_view.package)
        protected.update({str(safe(p)):sha(p) for p in(a.smoke,a.baseline_native,a.baseline_readiness)})
        prior=load(a.smoke)
        need(prior['passed'] is True and prior['mode']=='smoke' and prior['input_helpers_RAW']==closure and
             prior['ROM_sha256']==sha(view.rom_path) and prior['source131_RAW']==view.RAW and
             prior['protections']['all_inputs_unchanged'] is True,'Actual whole same-closure smoke required')
    report=dict(schema='boris-private131-real-controller-runtime-blend-v3',passed=False,mode=a.mode,
        ROM_sha256=sha(view.rom_path),symbols_sha256=sha(view.symbol_path),fighter_id=view.fighter_id,
        input_helpers_RAW=closure,source131_RAW=view.RAW,contexts=[],baseline_late_contexts=references,
        actual_resource_rows=view.resource_rows,actual_Main_model=view.static_rows,
        actual_status_bindings={k:{x:y for x,y in v.items() if x!='binary'} for k,v in view.bindings.items()},
        current_stage6_micro52_sha256=MICRO52,no_host_FP_action_clock_pose_or_pointer_repairs=True,
        boundaries=['Declared diagnostic Task arena; native sizing/File/Man/scheduler/Map/physics',
            'ROM DMA/VPK/libc transport; audio enqueue NULL and rumble hardware services',
            'Submitted scene descriptor, native skip-entry then genuine UnlockPlayerControl',
            'Raw SYController A/neutral only; gcRunAll iterations are not full scene/video frames'],
        source_scene_or_motion_or_hitbox_or_speed_change=False,private_runtime_changed=True,
        mid_blend_rate_or_skip_or_interruption_accepted=False,
        native_GPU_video_manual_or_full_scene_8Mi_accepted=False,actual_aesthetic_fix_or_public_accepted=False)
    if cohort:report.update(baseline_native_sha256=BASELINE,smoke_sha256=sha(a.smoke),
        baseline_ROM_sha256=old['ROM_sha256'],baseline129_RAW=baseline_view.RAW,
        historical_early_reference_only=True,first_cohort_does_not_cover_all_legal_taps=True,
        comparison_and_visible_join_review_pending=True)
    failure=None
    try:
        if cohort:
            for facing in(-1,1):references.append(one_context(baseline_view,facing,'late_chain',False))
        cases=[(1,'early_chain')] if not cohort else [(f,s) for f in(-1,1) for s in('single','early_chain','late_chain')]
        for facing,scenario in cases:report['contexts'].append(one_context(view,facing,scenario,True))
        report['passed']=True
    except BaseException as e:
        failure=e
        if hasattr(e,'jab_partial'):
            (references if e.jab_partial['role']=='baseline129' else report['contexts']).append(e.jab_partial)
        report.update(error=repr(e),traceback=traceback.format_exc(),native_context_fault=getattr(e,'native_man_fault',None))
    finally:
        checks=dict(capture_unchanged=inventory(cap)==capture_before,source131_unchanged=inventory(package)==package_before,
            helper_and_readiness_unchanged=all(sha(n)==h for n,h in protected.items()))
        if cohort:checks.update(baseline_capture_unchanged=inventory(baseline_view.capture)==baseline_before,
            baseline_source129_unchanged=inventory(baseline_view.package)==baseline_package_before)
        checks['all_inputs_unchanged']=all(checks.values())
        report.update(protections=checks,passed=report['passed'] and checks['all_inputs_unchanged'],
            elapsed_seconds=time.monotonic()-started)
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as stream:stream.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out),sha256=sha(out),passed=report['passed'],
        private_contexts=len(report['contexts']),baseline_late_contexts=len(references),elapsed=report['elapsed_seconds'])))
    if failure:raise failure
    need(report['passed'],'Protected input changed')


if __name__=='__main__':main()
