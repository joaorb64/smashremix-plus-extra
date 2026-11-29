"""Real native constructor-coupled contact setup; cold samples stay separate.

No pending callback, motion/stat tag, source pose or post-clock is assigned.
Only controller inputs and declared fixture resources are supplied.
"""
import copy
import numpy as np
from scripts.mises.normals_native_context_v3 import CONSTRUCTORS,ROUTES,ATTACKS
from scripts.mises.normal_status_lifecycle import require_record
from scripts.rodman.kit_native_fixture import O,FP,body_pose

WORD_WITNESS='8e377de5eb04556af36c9930a17c1e52cc0e38a468b8c6374886f31949f0c08f'
HIT=FP+0x294
WORDS={0x800EA5F4:0x0C03A96F,0x800EA5F8:0xAC850288,0x800EA600:0xA5E2028C,
    0x800EA790:0x0C03A9D3,0x800EA794:0xA499028E,0x800EA79C:0xA5020290,
    0x8014EA10:0x24050001,0x8014EA14:0x0C03A97A,0x8014EA20:0x0C03A9DE,
    0x8014FCD8:0x24050008,0x8014FCE4:0x0C03A97A,0x8014FCF0:0x0C03A9DE,
    0x800DF534:0x8E2E0288,0x800DF550:0xAD0E003C,0x800DF554:0x962F028C,
    0x800DF560:0xA50F0040,0x800DF56C:0x0C03A953,0x8014329C:0x27BDFFD8}
SCENARIOS={
    'JAB_1':('JAB_1',0xBE,0,0),'JAB_2':('JAB_2',0xBF,0,0),
    'FTILT_HIGH':('FTILT',0xC1,64,60),'FTILT':('FTILT',0xC3,64,0),
    'FTILT_LOW':('FTILT',0xC4,64,-20),'UTILT':('UTILT',0xC7,0,80),
    'DTILT':('DTILT',0xC9,0,-80)}


def need(ok,message):
    if not ok:raise ValueError(message)


def no_contact_status(state):
    raise RuntimeError('Unexpected native constructor after contact startup: '+hex(state.r[5]))


def fields(c):
    return dict(motion_attack_id=c.read(FP+0x288),motion_count=c.read(FP+0x28C,2),
        stat_flags=c.read(FP+0x28E,2),stat_count=c.read(FP+0x290,2))


def hit_tags(c):
    return dict(motion_attack_id=(c.read(HIT+0x3C)>>15)&63,motion_count=c.read(HIT+0x40,2))


def check_hit_tags(c):
    actual=hit_tags(c);owner=fields(c)
    need(actual=={k:owner[k]for k in actual},'Actual parsed hit/stale tags must equal the real native constructor tags')
    return actual


def cold_component(player,slot,facing,factor):
    """Preserve original loaded0..on body evidence without physical claims."""
    action=next(a for a,s in ROUTES.items()if s==slot);c=player.fixture(action,facing,factor);samples=[]
    for tick in range(ATTACKS[slot]['on']+1):
        if tick:player.advance(c,callbacks=False)
        error=float(np.abs(np.asarray(body_pose(c))-player.expected_pose(slot,tick)).max())
        need(error<=1e-4,'Original cold resource-body sample changed')
        samples.append(dict(tick=tick,actual_native25_error=error,actual_clock=c.float_at(O+0x78)))
    need(not c.status_requests and not c.status_lifecycle,'Cold component unexpectedly became a constructed lifecycle proof')
    return dict(slot=slot,facing=facing,Size=factor,actual_native_samples=len(samples),samples=samples,
        cold_owner_tags=fields(c),cold_parsed_hit_tags=hit_tags(c),actual_constructor_calls=0,
        physical_stale_or_gameplay_acceptance=False)


def construct(player,slot,facing,factor):
    need(all(player.rom.word(pc)==word for pc,word in WORDS.items()),'Actual motion/stat/parsed-hit tag ABI changed')
    family,action,sx,sy=SCENARIOS[slot];c=player.fixture(0xA,facing,factor)
    c.write(FP+0x1C2,sx*facing&255,1);c.write(FP+0x1C3,sy&255,1)
    if slot=='JAB_2':c.run(CONSTRUCTORS['JAB_1'],a0=O,limit=300000)
    elif slot=='DTILT':
        need(player.rom.word(0x8014329C)==0x27BDFFD8,'Actual CrouchWait constructor entry differs')
        c.run(0x8014329C,a0=O,limit=300000)
    c.run(CONSTRUCTORS[family],a0=O,limit=300000)
    wanted=([0xBE]if slot=='JAB_2'else[0x1D]if slot=='DTILT'else[])+[action]
    need([r['action']for r in c.status_requests]==wanted and c.current['slot']==slot,
        'Actual native prerequisite/selected constructor route differs')
    for row in c.status_requests:require_record(row)
    request=c.status_requests[-1];initial=c.float_at(O+0x78)
    need(request['native_loaded_first_clock']==0. and initial==1.,'Actual loaded0/post1 constructor clocks changed; never rewind')
    need(np.array_equal(np.asarray(request['native_loaded_first_pose']),player.expected_pose(slot,0)),
        'Actual constructor load0 source pose differs')
    error=float(np.abs(np.asarray(body_pose(c))-player.expected_pose(slot,1)).max())
    need(error<=1e-4,'Actual post1 source body pose differs')
    actual=fields(c)
    if slot in('JAB_1','DTILT'):
        immediate=player.rom.word(0x8014EA10 if slot=='JAB_1' else 0x8014FCD8)&65535
        need(actual['motion_attack_id']==immediate,'Real native pending initializer did not assign its own decoded attack ID')
    c.traps[0x800E6F24]=no_contact_status
    record=dict(slot=slot,facing=facing,Size=factor,actual_constructor_requests=copy.deepcopy(c.status_requests),
        actual_constructor_calls=len(c.status_requests),actual_loaded0_clock=0.,actual_final_postconstructor_clock=initial,
        actual_owner_tags=actual,maximum_post1_native25_error=error,explicit_postconstructor_advance_calls=0,
        no_pending_callback_or_tag_or_clock_supplied=True)
    return c,record


def advance_to(player,c,record,tick):
    before=c.float_at(O+0x78)
    need(before==int(before)and tick>=before,'Native contact clock cannot be rewound or fractional')
    for _ in range(tick-int(before)):
        player.advance(c,callbacks=False);record['explicit_postconstructor_advance_calls']+=1
    need(c.float_at(O+0x78)==tick and c.current['slot']==record['slot'],'Native contact startup changed clock/status')
    need(fields(c)==record['actual_owner_tags'],'Parser-only startup changed constructor motion/stat tags')
    return check_hit_tags(c)


def stale_record(c):
    from scripts.mises.battle_stale_environment import BATTLE,STALE_OFFSET,STALE_BYTES
    return dict(index=c.read(BATTLE+STALE_OFFSET),entries=[dict(
        motion_attack_id=c.read(BATTLE+0x80+i*4,2),motion_count=c.read(BATTLE+0x82+i*4,2))for i in range(5)],
        actual_typed24_hex=bytes(c.read(BATTLE+STALE_OFFSET+i,1)for i in range(STALE_BYTES)).hex())


def require_physical_stale_result(c,tags,control,before):
    after=stale_record(c)
    if control=='miss':need(after==before,'A real miss unexpectedly changed the actor stale queue')
    else:
        need(tags in after['entries'],'Actual constructed hit/sweep did not enqueue its real parsed motion pair')
        need(after['index']==1,'The repeated group0 searches must insert only once into a real empty queue')
    return after
