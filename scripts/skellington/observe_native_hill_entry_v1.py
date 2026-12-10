"""One actual installed105 hill-entry lifecycle, without a rendered-scene claim.

The copied battle prefix deliberately stops before native video/camera setup.
GC/Man and entry callbacks execute continuously. At the hidden54/Wait samples
the real prepare_ early-return path is tested on the native Root4/File6. Visible
Master drawing is not invoked without its real graphics/video/camera context.
"""
import hashlib
import json
import math
from pathlib import Path
import struct

TRS = (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)
SCHEMA = 'skellington-installed105-native-GC-entry-feasibility-v1'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def wf(word):
    return struct.unpack('>f',struct.pack('>I',word))[0]


def observe(context):
    q,rom,labels = context['cpu'],context['rom'],context['labels']
    actor,fp = context['actor'],context['fp']
    fresh = context['fresh_battle_context']
    need(fresh['schema'] == 'skellington-full29-installed105-fresh-battle-entry-feasibility-v1'
         and fresh['initialized'] is True and (fresh['actor'],fresh['FP']) == (actor,fp),
         'Actual own full29/current105 battle constructor context required')
    out = Path(context['output'])/'hill-entry'
    need(not out.exists(),'Fresh hill-entry observation output required')
    out.mkdir()
    own = sha(Path(__file__).read_bytes())
    need(own == context['observer_sha256'],'Exact observer source required')
    root = q.read(fp+0x8F8)
    need(root not in (0,1) and q.read(root+4) == actor,'Actual native commonRoot4 ownership missing')
    ft = q.read(fp+0x9C4)
    fid,cell = q.read(ft+0x14),q.read(ft+0x3C)
    resident = q.read(cell)
    rows = [r for table in context['native_File_status']() for r in table['entries'] if r['file_id'] == fid]
    need(len(rows) == 1 and rows[0]['base'] == resident and q.region(resident,251216) is not None,
         'Own hillFile6 must be actually native-loaded and published')
    source = Path(context['full29_source_package'])
    need(sha((source/'entry_hill.bin').read_bytes()) ==
         '64d5054ee973afbadbac0c9362f96a12534af81cc6de127361b4049e4c2a4398',
         'Exact installed immutable hill source required')
    need(q.read(resident) == 0x48494C32 and q.read(resident+4) == 2
         and q.read(resident+8) == resident+64 and q.read(resident+12) == resident+320
         and q.read(resident+40) == 251216,'Actual resident relocated hill header differs')
    entries = {0x8013DBE0:'appear_initializer',0x800E6F24:'SetStatus',0x800E07D4:'PlayAnim',
        labels['SkellingtonPresentation.entry_main_']:'entry_main',
        labels['SkellingtonPresentation.entry_physics_']:'entry_physics',
        labels['SkellingtonEntry.prepare_']:'entry_prepare'}
    begin = labels['SkellingtonEntry.entry_begin_']
    required = (*entries,begin,0x8000A5E4)
    for at in required:
        need(at not in q.traps and bytes(q.read(at+i,1)for i in range(16)) == rom.block(at,16),
             'Required native entry is trapped or differs: '+hex(at))
    before_observer = getattr(q,'native_entry_observer',None)
    events,pending = [],[]
    tick,phase = -1,'preflight'
    report = dict(schema=SCHEMA,passed=False,ROM_sha256=context['ROM_sha256'],
        observer_sha256=own,actor=actor,FP=fp,Root4=root,File6=fid,actual_resident_hill=resident,
        actual_native_GC_returned=0,entry_begin_points=[],frames=[],samples=[],events=events,
        no_host_FP_Root4_pose_clock_velocity_or_controller_writes=True,
        video_camera_Master_GPU_or_game_start_sequence_accepted=False,
        visible_hill_display_accepted=False,
        scope=['One real battle actor; native appear API and continuousGC/Man updates.',
               'Native VS prefix stops before80007024; video/camera/Master are not initialized or claimed.',
               'Initial/53 visible states are recorded without invoking a missing graphics context.',
               'Native prepare_ hidden54/Wait early returns are tested without a supplied graphics arena.',
               'No real round-start/countdown dispatch or manual gameplay claim.'])

    def block(at,n):
        need(q.region(at,n) is not None,'Actual observed native extent is unmapped')
        return bytes(q.read(at+i,1)for i in range(n))

    def state():
        need(q.read(actor+0x84) == fp and q.read(fp+0x8F8) == root and q.read(root+4) == actor,
             'Actual entry actor/commonRoot4 generation changed')
        top = q.read(actor+0x74)
        clock = wf(q.read(actor+0x78))
        need(math.isfinite(clock),'Native entry clock is nonfinite')
        n = q.read(root+0x56,1)
        need(n <= 5,'Native commonRoot4 matrix-object count invalid')
        xobjs = [q.read(root+0x58+i*4)for i in range(n)]
        return dict(status=q.read(fp+0x24),motion=q.read(fp+0x28),clock_word=q.read(actor+0x78),clock=clock,
            ga=q.read(fp+0x14C),LR=q.read(fp+0x44),flags191=q.read(fp+0x191,1),
            TopN=top,TopN_TRS_words=[q.read(top+off)for off in TRS],
            Root4_TRS_words=[q.read(root+off)for off in TRS],Root4_DL=q.read(root+0x50),
            actual_Root4_XObj_kinds=[q.read(p+4,1)for p in xobjs],
            saved_spawn_words=[q.read(fp+off)for off in (0x854,0x858,0x85C)],
            saved_facing=q.read(fp+0xB1C),saved_floor=q.read(fp+0xB20),floor=q.read(fp+0xEC),
            main_callback=q.read(fp+0x9D4),physics_callback=q.read(fp+0x9E0))

    def observe_pc(pc):
        if before_observer:before_observer(pc)
        while pending and pc == pending[-1]['return_pc'] and q.r[29] == pending[-1]['SP']:
            row = pending.pop()
            row.update(returned=True,after=state(),result=q.r[2])
        if pc == begin:
            report['entry_begin_points'].append(dict(tick=tick,phase=phase,s0=q.r[16],s1=q.r[17]))
        if pc not in entries or q.r[4] != actor:return
        row = dict(id=len(events),kind=entries[pc],tick=tick,phase=phase,PC=pc,
            args=list(q.r[4:8]),return_pc=q.r[31],SP=q.r[29],before=state(),returned=False)
        events.append(row)
        pending.append(row)
        need(len(events) <= 1000,'Unexpected bounded entry-call growth')

    def run(entry,a0=None,a1=0,a2=0,a3=0):
        need(entry not in q.traps and q.read(entry,instruction=True) == rom.word(entry),
             'Required actual native entry differs')
        saved = list(q.r[16:24])+[q.r[29],q.r[30]]
        f_saved = list(q.f[20:32])
        q.r[5:8] = [a1,a2,a3]
        q.run(entry,a0=a0,limit=12000000)
        if q.pc == 0x8FFFFFFC:observe_pc(q.pc)
        need(list(q.r[16:24])+[q.r[29],q.r[30]] == saved and list(q.f[20:32]) == f_saved,
             'Actual entry/GC native callee-saved ABI differs')
        if entry == 0x8000A5E4:report['actual_native_GC_returned'] += 1

    def sample(label,s):
        row = dict(label=label,elapsed_GC_updates=tick,actual=s,visible_Master_draw_driven=False)
        if s['status'] not in (0xE0,0xE1) or s['clock'] >= 54:
            old = q.read(root+0x50)
            scratch = 0x8100D000  # Declared external API output context; never actor/pose data.
            run(labels['SkellingtonEntry.prepare_'],actor,resident,251216,scratch)
            need(q.r[2] == 0 and q.read(scratch+0x14) == 0 and q.read(root+0x50) == old,
                 'Native hidden/inactive prepare path changed Root4 or allocated a draw wrapper')
            row.update(actual_hidden_prepare_return=q.r[2],actual_context_patched=q.read(scratch+0x14),
                       actual_Root4_pointer_unchanged=True)
        else:
            row['visible_draw_boundary'] = 'Not executed until native video/camera/graphics initialization is provided.'
        report['samples'].append(row)

    try:
        q.native_entry_observer = observe_pc
        controller = block(0x80045228,10)
        need(controller == bytes(10),'Actual controller must be neutral')
        report['before_initializer'] = state()
        phase = 'actual_appear_initializer'
        run(0x8013DBE0,actor)
        initial = state()
        report['after_initializer'] = initial
        need(initial['status'] == 0xE0 and initial['clock'] in (0.,1.)
             and initial['main_callback'] == labels['SkellingtonPresentation.entry_main_']
             and initial['physics_callback'] == labels['SkellingtonPresentation.entry_physics_'],
             'Genuine positive-facing entry did not select current owned E0 callbacks')
        need(len(report['entry_begin_points']) == 1,'Owned inline entry-begin hook was not entered once')
        tick = 0
        sample('initial0_actual_clock_recorded',initial)
        seen = set()
        for tick in range(1,62):
            phase = 'actual_native_GC_entry'
            before = state()
            run(0x8000A5E4)
            after = state()
            report['frames'].append(dict(elapsed=tick,before=before,after=after))
            for clock in (53.,54.):
                if after['status'] in (0xE0,0xE1) and after['clock'] == clock and clock not in seen:
                    sample('native_clock_'+str(int(clock)),after)
                    seen.add(clock)
            if tick == 61:sample('elapsed61_Wait',after)
        final = state()
        need(seen == {53.,54.} and final['status'] == 0xA and final['ga'] == 0,
             'Actual entry did not cross53/54 and finish in grounded nativeWait by61')
        need(final['LR'] == initial['saved_facing'] and final['floor'] == initial['saved_floor'],
             'Native entry completion did not restore its actual saved facing/floor')
        counts = {name:sum(r['kind'] == name for r in events)for name in entries.values()}
        need(counts['appear_initializer'] == 1 and counts['entry_main'] > 0
             and counts['entry_physics'] > 0 and counts['PlayAnim'] >= 60
             and all(r['returned'] for r in events) and not pending,
             'Actual GC/entry/player callback lifecycle did not return cleanly')
        need(block(0x80045228,10) == controller,'Native entry changed the actual neutral controller')
        report.update(passed=True,final=final,event_counts=counts,all_events_returned=True,
                      no_pending_native_calls=True,controller_unchanged=True)
    except BaseException as exc:
        report['error'] = dict(type=type(exc).__name__,message=str(exc),PC=q.pc,GPR=list(q.r),pending=pending)
        raise
    finally:
        q.native_entry_observer = before_observer
        report['observer_RAW_unchanged'] = sha(Path(__file__).read_bytes()) == own
        report['passed'] = report['passed'] and report['observer_RAW_unchanged']
        receipt = out/'native-hill-entry.json'
        receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return dict(passed=report['passed'],schema=SCHEMA,receipt=str(receipt),receipt_sha256=sha(receipt.read_bytes()),
                actual_native_GC_entry_callbacks=True,video_camera_Master_GPU_or_game_start_accepted=False)
