"""Disabled two-context native rate2-at-JAB2-clock2 counterexample control.

Original129 and private131 reach the same point through real raw-A input.
One real gcSetAnimSpeed call is the only additional API input. No clock,
status, FP, pose, rate field or native resource is written by the host.
"""
import argparse
from collections import Counter,deque
import hashlib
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
from scripts.boris.probe_native_jab_blend_private_v3 import (
    PrivateObserve,BaselineObserve,additional_state,callback_fields)
from scripts.boris.private_jab_blend_observer_v3 import PrivateManContext,scrubbed_banks
from scripts.boris.probe_native_jab_chain_v4 import state,controller,code_readset
from scripts.boris.probe_native_tween_primitive_v2 import body_pool,fp_guard
from scripts.boris import native_jab_man_v2 as M

SMOKE='a5d9a85c69fc426916952a5747f4a3cac2f480ddf8bd10d8657c3cf29d3e0a9d'
SPEED=0x8000BB04
SPEED_SHA='47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'


def snapshot(ctx):
    value=state(ctx);value.update(additional_state(ctx))
    value['body_cursor_words']=[ctx.q.read(n+0x70) for n in ctx.body]
    return value


def pose_words(ctx):
    return {str(n):[ctx.q.read(n+o) for o in M.N.TRS] for n in [ctx.top,*ctx.body]}


def invoke_speed_with_complete_writes(ctx,out):
    """Observe only this native API with no bounded-history eviction."""
    q=ctx.q;history=q.writes
    need(type(history)is deque and history.maxlen==8192,'Actual inherited8192-write history differs')
    prior=tuple(history);interval=deque()
    observation=dict(original_type='collections.deque',original_maxlen=history.maxlen,
        original_length=len(prior),interval_type='collections.deque',interval_maxlen=None,
        interval_initial_length=0,marker='Fresh unbounded append-only container from immediately before native API')
    out['API_write_observation']=observation
    q.writes=interval;returned=False
    try:
        ctx.invoke(SPEED,ctx.actor,0x40000000)
        returned=True
    finally:
        intact=q.writes is interval and interval.maxlen is None
        q.writes=history
        history.extend(interval)
        observation.update(native_call_returned=returned,interval_container_unchanged=intact,
            complete_interval_count=len(interval),actual_writes=list(interval),
            original_history_restored=q.writes is history,
            original_bounded_tail_exact=list(history)==list((*prior,*interval))[-history.maxlen:])
    need(intact and observation['original_history_restored'] and observation['original_bounded_tail_exact'],
         'Native API write interval or original bounded-history restoration differs')
    return list(interval)


def cleanup(ctx):
    """Native cleanup also works if the diagnostic stops with a tween subset."""
    own,pool=body_pool(ctx);need(pool['body_AObjs']<=225,'Unexpected body AObj extent')
    mark=len(ctx.q.events);ctx.restore_controller();ctx.invoke(0x800D78E8,ctx.actor)
    ctx.actor_alive=False
    returned=[r['args'][0] for r in ctx.q.events[mark:] if r['name']=='AObj_return']
    need(Counter(returned)==Counter(own),'Native destruction did not return exactly its current owned body lifetimes')
    after=ctx.q.read(M.N.AOBJ_ACTIVE)
    need(after==pool['global_active']-len(own),'Native teardown active count differs')
    fp=ctx.invoke(0x800D7594);need(fp==ctx.fp,'Actual FP free-pool roundtrip differs')
    ctx.invoke(0x800D75EC,fp);ctx.check()
    return dict(native_destroy=True,current_body_AObjs_returned_once=len(own),
        global_active_after=after,FP_pool_roundtrip=True,whole_scene_teardown=False)


def context(view,private):
    ctx=(PrivateManContext if private else M.ManContext)(view,1)
    obs=(PrivateObserve if private else BaselineObserve)(ctx)
    out=dict(role='private131' if private else 'baseline129',facing=1,frames=[],events=obs.events,
        inputs=[],actor=ctx.actor,FP=ctx.fp,body_domain_proof=ctx.body_domain_proof,
        animation_heap=dict(base=ctx.anim,bytes=ctx.anim_size),native_sizing=ctx.own_sizes)
    failure=None;settled=0;started=False;second=False
    try:
        for tick in range(32):
            obs.tick=tick;before=state(ctx,False);held=0
            if not started and settled==3:held=0x8000;started=True
            elif started and not second and before['status']==0xBE and before['clock']==9:
                held=0x8000;second=True
            out['inputs'].append(dict(iteration=tick,**controller(ctx,held)))
            ctx.invoke(0x8000A5E4);row=snapshot(ctx);row['iteration']=tick;out['frames'].append(row)
            need(row['kinetics']==0 and row['floor_line']==1 and row['percent']==0 and not any(row['jostle']),
                 'Controlled reach has stage/damage/air interference')
            if private:scrubbed_banks(ctx);callback_fields(ctx,row)
            ctx.check()
            if not started:settled=settled+1 if row['status']==0xA else 0
            if row['status']==0xBF and row['clock']==2:break
        else:raise ValueError('Real raw-A JAB2 clock2 was not reached within32GC')
        need([r['iteration'] for r in out['inputs'] if r['tap']==0x8000]==[3,12],
             'Actual baseline-compatible raw-A schedule differs')
        need(not obs.pending,'Reach leaves an unmatched native callback')
        if private:
            need(not obs.fallbacks and all(x==0 for x in row['body_cursor_words']) and
                 all(b['anim_wait_word']==0x40000000 and b['anim_frame']==2 and b['anim_speed']==1 for b in row['body']),
                 'Actual prerequisite temporary NULL/wait2/frame2/rate1 signature differs')
        q=ctx.q;out['before_API']=snapshot(ctx)
        words=pose_words(ctx);fp=ctx.block(ctx.fp,0xB20);guard=fp_guard(ctx)
        records=scrubbed_banks(ctx) if private else None
        own,pool=body_pool(ctx);events=len(q.events);mallocs=len(q.malloc_rows);sp=q.r[29]
        text=ctx.block(0x8000BAA0,0xAC)
        need(text==ctx.rom.block(0x8000BAA0,0xAC) and hashlib.sha256(text).hexdigest()==SPEED_SHA,
             'Entire actual speed/traversal API text differs')
        actual_writes=invoke_speed_with_complete_writes(ctx,out)
        rows=q.events[events:];api=[r for r in rows if r['name']=='speed_API']
        speed_addresses={n+0x78 for n in [ctx.top,*ctx.body]}
        need(q.pc==M.STOP and q.r[29]==sp and len(api)==1 and api[0]['args'][:2]==[ctx.actor,0x40000000],
             'One native GObj/a1bits speed2 API entry/return required')
        need(len(q.malloc_rows)==mallocs and all(r['name']=='speed_API' for r in rows),
             'Speed API unexpectedly allocated/returned native objects')
        for at,n in actual_writes:
            need(n==4 and at in speed_addresses or sp-0x28<=at and at+n<=sp,
                 'Native speed API wrote outside its26 speed fields/exact40B stack')
        need({at for at,n in actual_writes if at in speed_addresses}==speed_addresses and
             all(q.read(at)==0x40000000 for at in speed_addresses),'Native API did not set exactly all26 speeds to2')
        need(pose_words(ctx)==words and ctx.block(ctx.fp,0xB20)==fp and fp_guard(ctx)==guard and
             q.read(ctx.actor+0x78)==out['before_API']['clock_word'] and body_pool(ctx)==(own,pool),
             'Speed API changed FP/scripts/pose/global clock/AObj ownership')
        if private:need(scrubbed_banks(ctx)==records,'Speed API mutated synchronous snapshot rows')
        out['API']=dict(entry=SPEED,args=[ctx.actor,0x40000000],return_PC=q.pc,return_SP=q.r[29],
            native_entry=api[0],actual_writes=actual_writes,actual_speed_addresses=sorted(speed_addresses),
            full_FP_0_through_B1F_unchanged=True,pose_clock_script_AObj_unchanged=True)
        out['after_API']=snapshot(ctx);out['post_API_event_sequence_start']=len(obs.events)
        for step in range(4):
            obs.tick=tick+1+step;out['inputs'].append(dict(iteration=obs.tick,**controller(ctx,0)))
            ctx.invoke(0x8000A5E4);row=snapshot(ctx);row.update(iteration=obs.tick,post_API_step=step+1)
            out['frames'].append(row)
            need(row['kinetics']==0 and row['floor_line']==1 and row['percent']==0 and not any(row['jostle']),
                 'Post-API diagnostic left controlled native floor')
            if private:scrubbed_banks(ctx);callback_fields(ctx,row)
            body_pool(ctx);ctx.check()
        need(not obs.pending and all(r['returned'] for r in obs.events),'Native diagnostic return coverage incomplete')
        out.update(completed=True,post_API_frames=out['frames'][-4:],
            fallback_conditional_decisions=getattr(obs,'branch_decisions',[]),
            actual_taken_fallbacks=getattr(obs,'fallbacks',[]),mallocs=ctx.q.malloc_rows,
            actual_AObj_and_API_events=ctx.q.events)
    except BaseException as e:
        failure=e;out.update(completed=False,error=repr(e),traceback=traceback.format_exc(),
            fault=dict(PC=ctx.q.pc,RA=ctx.q.r[31],SP=ctx.q.r[29],GPR=list(ctx.q.r),pending=obs.pending))
    finally:
        ctx.q.native_entry_observer=None;ctx.q.movement_close_returns=None
        try:
            out['cleanup']=cleanup(ctx)
            if private:out['records_after_destroy']=scrubbed_banks(ctx)
        except BaseException as e:
            out.update(completed=False,cleanup_error=repr(e))
            if failure is None:failure=e
        ctx.restore_controller()
    if failure:failure.rate_partial=out;raise failure
    return out


def compare_contexts(old,new):
    differences=[]
    fields=('status','motion','clock','rate','ground_velocity','air_velocity','kinetics','motion_flag1',
            'native_jab_input_count','jumps_used','status_total_tics')
    for index,(a,b) in enumerate(zip(old['post_API_frames'],new['post_API_frames']),1):
        for field in fields:
            if a[field]!=b[field]:differences.append(dict(step=index,field=field,baseline=a[field],private=b[field]))
    def hit_roles(row):
        owners={b['DObj']:b['source_joint'] for b in row['body']};out=[]
        for h in row['hitboxes']:
            need(h['joint']==0 or h['joint'] in owners,'Hitbox references a foreign/unrecorded body node')
            out.append(dict(state=h['state'],source_joint=None if h['joint']==0 else owners[h['joint']],
                            damage=h['damage'],radius=h['radius']))
        return out
    for index,(a,b) in enumerate(zip(old['post_API_frames'],new['post_API_frames']),1):
        x,y=hit_roles(a),hit_roles(b)
        if x!=y:differences.append(dict(step=index,field='actual_hitboxes_normalized_body_owner',baseline=x,private=y))
    players=[];motion_events=[]
    for c in(old,new):
        players.append([r for r in c['events'] if r['sequence']>=c['post_API_event_sequence_start'] and r['kind']=='PlayAnim'])
        motion_events.append([r for r in c['events'] if r['sequence']>=c['post_API_event_sequence_start'] and r['kind']=='motion_events'])
    need(all(players),'Actual next ordinary native player coverage is absent')
    if len(motion_events[0])!=len(motion_events[1]):
        differences.append(dict(field='native_motion_event_call_count',baseline=len(motion_events[0]),private=len(motion_events[1])))
    return dict(baseline_equivalent=not differences,differences=differences,
        equivalence_scope='Observed4-GC timing/status/physics/jump fields, normalized actual hitboxes and motion-event count only; not all gameplay/rates.',
        first_player_after_API=[dict(role=c['role'],status=p[0]['after']['status'],clock=p[0]['after']['clock'],
            body_waits=sorted({b['anim_wait_word'] for b in p[0]['after']['body']})) for c,p in zip((old,new),players)],
        script_hit_and_pose_records_retained_in_events=True,full_rate_domain_or_public_accepted=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('capture','package','baseline-capture','baseline-package','baseline-readiness','smoke','readiness','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();started=time.monotonic();ready=load(a.readiness)
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole heavy lease required')
    need(ready['schema']=='boris-private131-rate2-control-readiness-v2' and ready['Root_rate_test_authorized'] is True,
         'DISABLED: Root two-context native rate control review pending')
    need(sha(a.smoke)==SMOKE==ready['smoke_sha256'],'Actual whole normal-rate smoke prerequisite differs')
    cap,package,base,oldpackage,out=map(safe,(a.capture,a.package,a.baseline_capture,a.baseline_package,a.output))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris') and
         all(not out.is_relative_to(p) for p in(cap,package,base,oldpackage)),'Fresh separate report required')
    protected={str(safe(p)):sha(p) for p in(a.readiness,a.smoke,a.baseline_readiness)}
    for group in('consumed_code_RAW','primary_evidence_RAW'):
        for relative,h in ready[group].items():
            need(sha(ROOT/relative)==h,'Frozen rate-control code/primary input differs: '+relative);protected[str(ROOT/relative)]=h
    need(sha(a.baseline_readiness)==ready['baseline_readiness_sha256'],'Exact original129 capture role required')
    smoke=load(a.smoke);need(smoke['passed'] is True and smoke['protections']['all_inputs_unchanged'] is True,
                           'Whole protected smoke required')
    need(sha(cap/'compiled-reader-v2.json')==ready['static_reader_sha256'] and
         load(cap/'compiled-reader-v2.json')['passed'] is True,'Actual current compiled/static role required')
    private=CapturedBoris131Private(cap,package,ready);baseline=CapturedBoris129(base,oldpackage,load(a.baseline_readiness))
    need(baseline.capture==private.baseline and smoke['source131_RAW']==private.RAW and
         sha(private.rom_path)==ready['rom_sha256']==smoke['ROM_sha256'],'Explicit matched baseline/private roles differ')
    closure=code_readset();need(closure==ready['consumed_code_RAW'],'Actual rate-control import closure differs')
    prior=dict(closure);prior.pop(Path(__file__).relative_to(ROOT).as_posix())
    need(prior==smoke['input_helpers_RAW'],'New probe must preserve whole existing23-code native closure')
    inputs={str(p):inventory(p) for p in(cap,package,base,oldpackage)}
    report=dict(schema='boris-private131-native-rate2-clock2-control-v2',passed=False,diagnostic_completed=False,
        contexts=[],private_ROM_sha256=sha(private.rom_path),baseline_ROM_sha256=sha(baseline.rom_path),
        source131_RAW=private.RAW,source129_RAW=baseline.RAW,helpers_RAW=closure,normal_smoke_sha256=SMOKE,
        no_host_FP_pose_clock_rate_or_pointer_writes=True,explicit_control='Real8000BB04 GObj/a1F32 speed2 once',
        actor_GPU_manual_public_or_all_rates_accepted=False)
    failure=None
    try:
        for view,own in((baseline,False),(private,True)):report['contexts'].append(context(view,own))
        comparison=compare_contexts(*report['contexts'])
        report.update(comparison=comparison,diagnostic_completed=True,passed=comparison['baseline_equivalent'],
            counterexample_confirmed=not comparison['baseline_equivalent'])
    except BaseException as e:
        failure=e
        if hasattr(e,'rate_partial'):report['contexts'].append(e.rate_partial)
        report.update(error=repr(e),traceback=traceback.format_exc(),native_fault=getattr(e,'native_man_fault',None))
    finally:
        checks={p:inventory(Path(p))==h for p,h in inputs.items()};checks['code_and_evidence']=all(sha(p)==h for p,h in protected.items())
        report.update(protections=checks,all_inputs_unchanged=all(checks.values()),
            passed=report['passed'] and all(checks.values()),elapsed_seconds=time.monotonic()-started)
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:f.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out),SHA=sha(out),passed=report['passed'],
        diagnostic_completed=report['diagnostic_completed'],counterexample=report.get('counterexample_confirmed'))))
    if failure:raise failure
    need(report['passed'],'Native rate-control counterexample/readset failure; retain both actual contexts')


if __name__=='__main__':main()
