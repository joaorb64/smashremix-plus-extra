"""Direct native SetStatus/first-animation observations on a real CSS actor.

Called only by the coordinator's matched read-only capture carrier. No actor
construction, ROM mapping, native trap, pose/FP write or physics call is added.
Cases run sequentially with an explicit native source-state initialization;
this does not deepcopy callbacks or claim independent Man/terrain contexts.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from tests.css_native_files import compiled_file_table

SET_STATUS=0x800E6F24
PLAY=0x800E07D4
ENTRIES=(SET_STATUS,PLAY,0x800E82B8,0x800EC238,0x800EB648)
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)
CASES=(
    ('Idle_to_Dash',0x0A,0.,0x0F),
    ('Dash_near_end_to_Run',0x0F,23.,0x10),
    ('Run_phase0_to_Brake',0x10,0.,0x11),
    ('Run_phase8_to_Brake',0x10,8.,0x11),
    ('Run_phase16_to_Brake',0x10,16.,0x11),
    ('Run_phase24_to_Brake',0x10,24.,0x11),
    ('Brake_near_end_to_Idle',0x11,19.,0x0A),
    ('Jump_near_end_to_Fall',0x16,34.,0x1A),
    ('Fall_near_end_to_Landing',0x1A,15.,0x1F),
    ('Landing_near_end_to_Idle',0x1F,11.,0x0A),
    ('LandingSpecial_near_end_to_Idle',0x3B,11.,0x0A),
    ('FallSpecial_to_Fall',0x3A,19.,0x1A))


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def fw(v):return struct.unpack('>I',struct.pack('>f',v))[0]


def wf(v):return struct.unpack('>f',struct.pack('>I',v))[0]


def observe(context):
    q=context['cpu'];rom=context['rom'];labels=context['labels']
    actor=context['actor'];fp=context['fp'];profile=context['profile']
    out=Path(context['output'])/'movement-steps'
    need(not out.exists(),'Fresh movement observer output required');out.mkdir()
    own=sha(Path(__file__).read_bytes())
    need(own==context['observer_sha256'],'Observer bytes differ from carrier pin')
    need(sha(rom.data)==context['ROM_sha256'],'Carrier ROM identity differs')
    need(len(profile['joints'])==26 and [j['index'] for j in profile['joints']]==list(range(26)),
         'Exact native26 profile required')
    need(q.read(actor+0x84)==fp,'Actual GObj/FP join differs')
    need(all(e not in q.traps for e in ENTRIES),'Native animation/status entry must not be trapped')
    table=compiled_file_table(rom)
    old_read=q.read;old_write=q.write
    read_override='read' in q.__dict__;write_override='write' in q.__dict__
    fetches={};writes=[];watched={};phase='preflight'
    report=dict(schema='blitz-real-CSS-actor-native-status-initial-step-v1',passed=False,
        ROM_sha256=context['ROM_sha256'],observer_sha256=own,actor=actor,FP=fp,
        direct_API=True,actual_Man_or_terrain_or_gameplay=False,
        native_pose_or_FP_host_writes=False,native_service_traps_added=False,
        CPU_snapshot_or_roster_repair=False,sequential_source_initialization=True,
        pkind=q.read(fp+0x20),entries={},cases=[],
        limits=['CSS-created actor; ordinary status APIs only, no Man scheduling or terrain.',
                'Source APIs use near-end clocks, not evidence of actual gameplay transition timing.',
                'Only initial/first-update local pose is observed; no DSP initializer/physics/return is executed.',
                'Raw initial rotation comparison covers real setup pose joints, excluding immutable compatibility joints.'])
    for entry in ENTRIES:
        raw=rom.data[entry-0x80084800:entry-0x80084800+32]
        actual=b''.join(old_read(entry+i,1).to_bytes(1,'big') for i in range(32))
        need(raw==actual,'Fresh permanent FT entry mapping differs: '+hex(entry))
        report['entries'][hex(entry)]=dict(first32_SHA256=sha(raw),word=old_read(entry,instruction=True))

    def read(address,size=4,*,instruction=False):
        if instruction:
            need(not 0x8013D930<=address<0x80190000,
                 'CSS context cannot execute battle-only overlay: '+hex(address))
        value=old_read(address,size,instruction=instruction)
        if instruction:
            expected=None
            if 0x800D6FE0<=address<0x80116000:offset=address-0x80084800;expected=rom.data[offset:offset+size]
            elif 0x80000400<=address<0x8003FAD0:offset=address-0x80000400+0x1000;expected=rom.data[offset:offset+size]
            elif 0x80400000<=address<0x80800000:offset=address-0x80400000+0x2C00000;expected=rom.data[offset:offset+size]
            if expected is not None:
                need(len(expected)==size and int.from_bytes(expected,'big')==value,
                     'Fresh instruction mapping differs at '+hex(address))
            fetches[address]=value
            need(len(fetches)<=25000,'Unexpected instruction-domain growth')
        return value

    def write(address,value,size=4):
        old_write(address,value,size)
        if address in watched:
            need(size==4 and q.pc in fetches,'Pose write did not come from a fetched native instruction')
            writes.append(dict(phase=phase,PC=q.pc,instruction=fetches[q.pc],address=address,
                joint=watched[address][0],channel=watched[address][1],
                word=old_read(address),value=wf(old_read(address))))
            need(len(writes)<=30000,'Unexpected pose-write ledger growth')

    def snapshot():
        nonlocal watched
        need(old_read(actor+0x84)==fp,'Native actor identity changed')
        rows=[];new_watch={}
        for j in profile['joints']:
            game=j['engine_id'];need(game==j['index']+profile['engine']['common_start'],'Profile joint mapping differs')
            d=old_read(fp+0x8E8+4*game)
            row=dict(index=j['index'],name=j['name'],game=game,DObj=d,setup=j['setup'])
            if d in (0,1):
                need(not j['setup'],'A required setup joint is absent: '+j['name'])
                row['reason']='Unbound compatibility slot; not a published pose'
            else:
                need(0x80000000<=d<0x80800000 and old_read(d+4)==actor,'DObj does not belong to this actual actor')
                words=[old_read(d+o) for o in TRS]
                need(all(math.isfinite(wf(x)) for x in words),'Nonfinite actual native pose')
                row.update(TRS_words=words,TRS=[wf(x) for x in words],parent=old_read(d+0x14),
                    flags=old_read(d+0x54,1),aobj=old_read(d+0x6C),script=old_read(d+0x70),
                    anim_words=[old_read(d+o) for o in (0x74,0x78,0x7C)])
                for k,o in enumerate(TRS):new_watch[d+o]=(j['index'],k)
            rows.append(row)
        watched=new_watch
        top=old_read(actor+0x74)
        return dict(status=old_read(fp+0x24),motion=old_read(fp+0x28),
            GObj_clock_word=old_read(actor+0x78),GObj_clock=wf(old_read(actor+0x78)),
            animation_callback=old_read(actor+0x7C),pkind=old_read(fp+0x20),ga=old_read(fp+0x14C),
            lr=old_read(fp+0x44),velocity_words=[old_read(fp+o) for o in (0x48,0x4C,0x50,0x60)],
            TopN=top,TopN_TRS_words=[old_read(top+o) for o in TRS],joints=rows)

    def invoke(entry,status=None,frame=0.):
        saved=list(q.r[16:24])+[q.r[29],q.r[30]];f_saved=list(q.f[20:32])
        q.r[4]=actor
        if status is not None:
            q.r[5]=status;q.r[6]=fw(frame);q.r[7]=fw(1.)
            need(q.region(q.r[29]+0x10,4) is not None,'Actual native caller stack unavailable')
            old_write(q.r[29]+0x10,0)
        q.run(entry,limit=2000000)
        need(list(q.r[16:24])+[q.r[29],q.r[30]]==saved,'Native callee-saved GPR/SP changed')
        need(list(q.f[20:32])==f_saved,'Native callee-saved FPU registers changed')

    def expected(snapshot_,tick):
        kind=old_read(fp+8);ft=old_read(0x80116E10+kind*4)
        need(ft==labels['Character.BLITZ_character_struct'],'Actual FTData differs from matching compiled Blitz')
        motion=snapshot_['motion'];need(motion<0x1000,'Invalid actual native motion index')
        params=old_read(ft+0x64);row=[old_read(params+motion*12+i*4) for i in range(3)]
        file_id,_,flags=row;need(0<file_id<len(table) and flags==1,'Unexpected normal26 animation descriptor')
        raw=bytes(table[file_id].extract('data'));tracks=decode_tracks(raw,26)
        differences=[]
        for j in snapshot_['joints']:
            if not j['setup'] or j['index'] in profile['authoring']['immutable_joints'] or 'TRS_words' not in j:continue
            values=unpack_pose(tracks[j['index']].sample(tick))
            for k in range(3):
                wanted=fw(values[k]);actual=j['TRS_words'][k]
                if actual!=wanted:differences.append(dict(joint=j['name'],channel=k,expected_word=wanted,
                    actual_word=actual,error=wf(actual)-wf(wanted)))
        return dict(motion=motion,descriptor=row,File_id=file_id,File_sha256=sha(raw),
            requested_comparison_tick=tick,rotation_differences=differences)

    try:
        q.read=read;q.write=write
        report['initial_actual_actor']=snapshot()
        for name,source,frame,target in CASES:
            phase=name+':source_SetStatus';start=len(writes);invoke(SET_STATUS,source,frame)
            before=snapshot();need(before['status']==source,'Actual source status differs')
            phase=name+':target_SetStatus';invoke(SET_STATUS,target,0.)
            immediate=snapshot();need(immediate['status']==target,'Actual target status differs')
            initial=expected(immediate,0.)
            phase=name+':first_native_PlayAnim';invoke(PLAY)
            after=snapshot();first=expected(after,1.)
            max_delta=max(abs(x-y) for a,b in zip(before['joints'],immediate['joints'])
                if 'TRS' in a and 'TRS' in b for x,y in zip(a['TRS'][:3],b['TRS'][:3]))
            case=dict(name=name,source_API=[source,frame,1.,0],target_API=[target,0.,1.,0],
                before=before,immediately_after_SetStatus=immediate,after_first_PlayAnim=after,
                initial_typed_comparison=initial,first_update_typed_comparison=first,
                maximum_actual_rotation_word_chart_jump=max_delta,native_TRS_writes=writes[start:])
            report['cases'].append(case)
        report['all_initial_setup_rotation_words_exact']=all(not c['initial_typed_comparison']['rotation_differences'] for c in report['cases'])
        report['large_chart_jump_cases']=[c['name'] for c in report['cases'] if c['maximum_actual_rotation_word_chart_jump']>math.pi]
        need(report['all_initial_setup_rotation_words_exact'],'Native initial rotation differs from the complete actual target File')
        need(bool(report['large_chart_jump_cases']),'No nontrivial native chart transition was exercised')
        report.update(passed=True,actual_native_TRS_write_count=len(writes),instruction_PC_count=len(fetches),
            forbidden_battle_instruction_fetches=0,unbound_slots_are_not_pose_claims=True)
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        if read_override:q.read=old_read
        else:q.__dict__.pop('read',None)
        if write_override:q.write=old_write
        else:q.__dict__.pop('write',None)
        report['fetched_instructions']={hex(k):v for k,v in sorted(fetches.items())}
        report['observer_RAW_unchanged']=sha(Path(__file__).read_bytes())==own
        (out/'native-movement-steps.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return dict(passed=report['passed'],schema=report['schema'],cases=len(report['cases']),
        receipt=str(out/'native-movement-steps.json'),receipt_sha256=sha((out/'native-movement-steps.json').read_bytes()),
        direct_API=True,Man_or_terrain_or_gameplay=False)
