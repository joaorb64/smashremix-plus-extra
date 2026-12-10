"""One genuine grounded spear lifecycle through the native GC/Man scheduler.

Uses the fresh battle fixture. It settles one real actor, unlocks player control
through the native API and invokes the actual character initializer once. No
manual physics, pose, status, velocity, clock, floor or controller write.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import struct

TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def wf(word):return struct.unpack('>f',struct.pack('>I',word))[0]


def observe(context):
    q=context['cpu'];rom=context['rom'];labels=context['labels']
    g=context['actor'];fp=context['fp'];profile=context['profile']
    fresh=context['fresh_battle_context'];out=Path(context['output'])/'tackle-lifecycle'
    need(fresh['initialized'] is True and fresh['schema']=='blitz-fresh-native-battle-actor-status-context-v1'
         and (fresh['actor'],fresh['FP'])==(g,fp),'Actual fresh battle actor required')
    need(not out.exists(),'Fresh lifecycle output required');out.mkdir()
    own=sha(Path(__file__).read_bytes());need(own==context['observer_sha256'],'Observer pin differs')
    need(q.read(g+0x84)==fp and len(profile['joints'])==26,'Actual26 actor join differs')
    names=('initial_ground_','main_','launch_','brake_','physics_','collision_','cleanup_')
    entries={labels['BlitzDSP.'+n]:'DSP_'+n for n in names}
    entries.update({0x800E6F24:'SetStatus',0x800DEE54:'WaitOrFall',0x800E07D4:'PlayAnim'})
    init=labels['BlitzDSP.initial_ground_'];initial=labels['BlitzDSP.initial_']
    need(rom.word(init)==0x08000000|((initial>>2)&0x03FFFFFF)
         and rom.word(init+4)==0x340500E6,'Matching actual ground initializer/E6 ABI differs')
    table=labels['BlitzDSP.event_table']
    need([rom.word(table+i*4) for i in range(4)]==
         [9,labels['BlitzDSP.launch_'],26,labels['BlitzDSP.brake_']],
         'Actual compiled launch/brake dispatch table differs')
    main_words=[rom.word(p) for p in range(labels['BlitzDSP.main_'],labels['BlitzDSP.launch_'],4)]
    need(main_words.count(0x3409002E)==1,'Exact actual duration46 instruction required')
    required=(*entries,0x8000A5E4,0x800E7F68)
    for at in required:
        need(at not in q.traps and bytes(q.read(at+i,1) for i in range(16))==rom.block(at,16),
             'Required actual native entry trapped or mapping differs: '+hex(at))
    old_observer=getattr(q,'native_entry_observer',None);events=[];pending=[];tick=-1;phase='preflight'
    report=dict(schema='blitz-grounded-native-GC-Man-spear-lifecycle-v1',passed=False,
        ROM_sha256=context['ROM_sha256'],observer_sha256=own,actor=g,FP=fp,
        no_host_FP_pose_clock_velocity_or_controller_write=True,manual_physics_calls=False,
        actual_native_GC_and_Man=False,native_GC_returned_calls=0,native_gameplay_or_GPU_accepted=False,
        air_tackle_or_terrain_matrix_accepted=False,frames=[],settling=[],events=events,
        entries={hex(at):name for at,name in entries.items()},
        limits=['One fresh ground actor, Dream Land, actual mapped native Man callbacks.',
            'The initializer is a real character API; controller-input selection of Down+B is not exercised.',
            'Recorded DObj localTRS/Parts caches are unforced post-GC observations; no draw/cache refresh is injected.',
            'Air entry, interruptions, two-facing inputs and live feel remain separate gates.'])

    def block(at,n):
        need(q.region(at,n) is not None,'Actual observation range is unmapped')
        return bytes(q.read(at+i,1) for i in range(n))

    def state(full=False):
        need(q.read(g+0x84)==fp,'Actual actor generation changed')
        top=q.read(g+0x74)
        row=dict(status=q.read(fp+0x24),motion=q.read(fp+0x28),clock_word=q.read(g+0x78),
            clock=wf(q.read(g+0x78)),ga=q.read(fp+0x14C),event_cursor=q.read(fp+0x17C),
            LR=q.read(fp+0x44),TopN=top,TopN_TRS_words=[q.read(top+off) for off in TRS],
            velocity_words=[q.read(fp+off) for off in (0x48,0x4C,0x50,0x60)],
            attack_state_words=[q.read(fp+0x294+i*0xC4) for i in range(4)],
            main_callback=q.read(fp+0x9D4),physics_callback=q.read(fp+0x9E0),
            status_callback=q.read(fp+0xA0C),hurt_collision_RAW=block(fp+0x5BC,0x1E4).hex())
        need(math.isfinite(row['clock']) and all(math.isfinite(wf(w)) for w in row['TopN_TRS_words']),
             'Nonfinite actual actor state')
        if full:
            joints=[]
            for j in profile['joints']:
                game=j['engine_id'];d=q.read(fp+0x8E8+game*4)
                r=dict(index=j['index'],name=j['name'],game=game,DObj=d,setup=j['setup'])
                if d in (0,1):need(not j['setup'],'Required actual setup joint missing')
                else:
                    need(q.read(d+4)==g and q.region(d,0x88) is not None,'DObj ownership/extent differs')
                    parts=q.read(d+0x84)
                    r.update(parent=q.read(d+0x14),TRS_words=[q.read(d+off) for off in TRS],
                        directDL50=q.read(d+0x50),flags54_byte=q.read(d+0x54,1),aobj=q.read(d+0x6C),
                        script=q.read(d+0x70),Parts=parts,
                        Parts_RAW=None if not parts else block(parts,0x90).hex())
                joints.append(r)
            row['joints']=joints
        return row

    def observe_pc(pc):
        if old_observer:old_observer(pc)
        if pending and pc==pending[-1]['return_pc'] and q.r[29]==pending[-1]['SP']:
            r=pending.pop();r.update(returned=True,after=state(),result=q.r[2])
        name=entries.get(pc)
        if name is None or q.r[4]!=g:return
        r=dict(id=len(events),kind=name,tick=tick,phase=phase,PC=pc,
            instruction=q.read(pc,instruction=True),args=list(q.r[4:8]),return_pc=q.r[31],
            SP=q.r[29],before=state(),returned=False,ancestry=[x['id'] for x in pending])
        events.append(r);pending.append(r);need(len(events)<=5000,'Unexpected lifecycle observation growth')

    def run(entry,a0=None):
        need(entry not in q.traps and q.read(entry,instruction=True)==rom.word(entry),'Actual lifecycle entry differs')
        saved=list(q.r[16:24])+[q.r[29],q.r[30]];f_saved=list(q.f[20:32])
        q.run(entry,a0=a0,limit=12000000)
        if q.pc==0x8FFFFFFC:observe_pc(q.pc)
        need(list(q.r[16:24])+[q.r[29],q.r[30]]==saved and list(q.f[20:32])==f_saved,
             'Native callee-saved registers/SP changed')
        if entry==0x8000A5E4:
            report['native_GC_returned_calls']+=1
            report['actual_native_GC_and_Man']=any(r['kind']=='PlayAnim' for r in events)

    try:
        q.native_entry_observer=observe_pc
        report['initial']=state(full=True)
        for tick in range(64):
            phase='neutral_settling';run(0x8000A5E4)
            report['settling'].append(dict(tick=tick,state=state()))
        before=state(full=True)
        need(before['ga']==0 and before['status']==0xA,'No genuine grounded Wait opportunity after64 GC updates')
        controller=block(0x80045228,10);need(controller==bytes(10),'Actual controller is not neutral')
        phase='native_control_unlock';flags=q.read(fp+0x18C)
        run(0x800E7F68,g)
        need(q.read(fp+0x18C)==flags&~2,'Native player-control unlock changed unexpected flag bits')
        phase='actual_character_ground_initializer';tick=-1
        run(init,g);after=state(full=True)
        report['initializer']=dict(before=before,after=after,entry=init)
        need(after['status']==0xE6,'Actual native character initializer did not enter ground spear')
        exited=None
        for tick in range(64):
            phase='native_GC_tackle';pre=state(full=True);run(0x8000A5E4);post=state(full=True)
            report['frames'].append(dict(tick=tick,before=pre,after=post))
            if pre['status']==0xE6 and post['status']!=0xE6 and exited is None:exited=tick
            if exited is not None and tick>=exited+8:break
        relevant=[r for r in events if r['phase']!='neutral_settling']
        counts={name:sum(r['kind']==name for r in relevant) for name in ('DSP_launch_','DSP_brake_','DSP_cleanup_','WaitOrFall')}
        report.update(event_counts=counts,native_exit_tick=exited,all_events_returned=all(r['returned'] for r in events),
            no_pending_native_calls=not pending,controller_unchanged=block(0x80045228,10)==controller)
        need(counts==dict(DSP_launch_=1,DSP_brake_=1,DSP_cleanup_=1,WaitOrFall=1),
             'Actual native spear launch/brake/cleanup/return lifecycle differs')
        need(exited is not None and len(report['frames'])>=exited+9 and not pending
             and report['all_events_returned'] and report['controller_unchanged'],
             'Native lifecycle/suffix did not complete cleanly')
        report.update(passed=True,final=state(full=True))
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e),PC=q.pc,GPR=list(q.r));raise
    finally:
        q.native_entry_observer=old_observer
        report['observer_RAW_unchanged']=sha(Path(__file__).read_bytes())==own
        report['passed']=report['passed'] and report['observer_RAW_unchanged']
        receipt=out/'native-tackle-lifecycle.json';receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return dict(passed=report['passed'],schema=report['schema'],receipt=str(receipt),
        receipt_sha256=sha(receipt.read_bytes()),actual_native_GC_and_Man=report['actual_native_GC_and_Man'],
        air_or_controller_selection_or_live_gameplay_accepted=False)
