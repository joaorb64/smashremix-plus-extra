"""One genuine post-capture native destructor prefix, without GC suffix.

Called only with the live CPU/cohort from a successful281 consumer control.
Observers are host bookkeeping; native destructor/Remove/Return code executes.
"""
from pathlib import Path
import json
import os

DESTROY, FREE_FP = 0x800D78E8, 0x800D75EC
GET, ATTACH, RETURN, REMOVE = 0x80007E04, 0x80007E80, 0x80007EB0, 0x80008EE4
HOOKS = {DESTROY:'destroy', FREE_FP:'free_FP', GET:'Get_AObj',
         ATTACH:'Attach_AObj', RETURN:'Return_AObj', REMOVE:'Remove_DObj_AObjs'}


def need(value, text):
    if not value:
        raise ValueError(text)


def inventory(q):
    """Native global lists only; no actor contents are read here."""
    def walk(head, step, fields):
        rows=[]; seen=set(); at=q.read(head)
        while at:
            need(at not in seen and len(seen)<8192 and q.region(at,0x20) is not None,
                 'Cyclic/unmapped native object/process inventory')
            seen.add(at); rows.append(dict(address=at,**{n:q.read(at+o)for n,o in fields.items()}));at=q.read(at+step)
        return rows
    return dict(GObj_links=[walk(0x800466F0+i*4,4,{})for i in range(33)],
        process_queues=[walk(0x800466D0+i*4,8,dict(owner=0x18,execute=0x1C))for i in range(6)])


def run_teardown(q, subject, prefix, output):
    """Actual800D78E8 only; target identity/cohort derives from the live run."""
    from scripts.bomberman.captured_tuck_matched_contract_v2 import chain
    own=subject.__class__.__module__  # Diagnostic label only, never an import.
    need(prefix['passed'] is True and prefix['native_CUBIC_kind_observed'] is True,
         'An actual successful new281 consumer prefix is required')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    need(not q.native_pending and not q.alignment_pending and not q.tuck_consumer.pending,
         'All preceding native return tokens must be closed')
    out=chain(output,True); need(not out.exists(),'Fresh destructor evidence directory required')
    root=Path(__file__).absolute().parents[2]
    need(out.is_relative_to(root/'artifacts/bomberman')
        and not out.is_relative_to(subject.capture) and not subject.capture.is_relative_to(out),
        'Destructor output must be a disjoint own artifact')
    c=q.capture; fp=c['target_FP']; gobj=q.read(fp+4); top=q.read(gobj+0x74)
    need(q.read(gobj+0x84)==fp and q.read(top+4)==gobj,'Actual target identity changed')
    need(all(q.read(p+o)==0 for p in (fp,c['owner_FP'])for o in (0x840,0x844)),
         'Destructor prefix must follow actual native abort/link cleanup')
    identity=dict(FP=fp,GObj=gobj,TopN=top,player_num=q.read(fp+0x18))
    nodes={}; todo=[top]
    while todo:
        at=todo.pop()
        if not at:continue
        need(at not in nodes and len(nodes)<64 and q.region(at,0x88) is not None
             and q.read(at+4)==gobj,'Actual target DObj tree is cyclic/foreign/unbounded')
        nodes[at]=dict(parent=q.read(at+0x14),child=q.read(at+0x10),sibling=q.read(at+8))
        todo.extend(n for n in (nodes[at]['child'],nodes[at]['sibling'])if n)
    cohort={}
    for node in nodes:
        at=q.read(node+0x6C); seen=set()
        while at:
            need(at not in seen and len(seen)<64 and at not in cohort and q.region(at,0x24) is not None,
                 'Actual target AObj lists alias/cycle or exceed the bounded track domain')
            seen.add(at); gen=q.tuck_consumer.generations.get(at)
            need(gen is not None and gen['live'] is True and gen['DObj']==node,
                 'Target AObj lacks its actual observed allocation generation')
            cohort[at]=dict(DObj=node,generation=gen['generation'],track=q.read(at+4,1),kind=q.read(at+5,1))
            at=q.read(at)
    live={(a,g['generation'])for a,g in q.tuck_consumer.generations.items()if g['live']and g['DObj']in nodes}
    need(live=={(a,g['generation'])for a,g in cohort.items()},'Observed target generation set differs from actual attached AObj lists')
    before=inventory(q)
    need(any(r['address']==gobj for rows in before['GObj_links']for r in rows)
        and any(r['owner']==gobj for rows in before['process_queues']for r in rows),'Target is not a live registered process owner')
    for pc in HOOKS:
        need(pc not in q.traps and q.read(pc,instruction=True)==q.rom.word(pc),'Required native destructor/AObj entry is trapped or incorrectly mapped')
    report=dict(schema='bomberman-actual281-native-DObj-AObj-destructor-prefix-v1',passed=False,
        subject_module=own,subject_ROM_sha256=subject.report['rom_sha256'],identity=identity,
        subject_qualification_sha256=subject.report['compiled_qualification_sha256'],
        actual_consumed_CUB_File_id=prefix['selected_File_id'],
        target_DObj_tree=nodes,target_AObj_generations=cohort,before_inventory=before,
        events=[],committed_stores=[],scheduler_suffix_executed=False,
        scheduler_8GC_retirement_or_Sprite_or_Egg177_or_GPU_qualified=False,
        host_FP_or_roster_or_pool_or_geometry_writes=False)
    pending=[];returned=set(); freed_FP=False
    pool=lambda:dict(head=q.read(0x80046A20),checked_out=q.read(0x80046A24))
    def observe(pc):
        nonlocal freed_FP
        while pending and pc==pending[-1]['return_pc']and q.r[29]==pending[-1]['SP']:
            e=pending.pop();e.update(returned=True,result=q.r[2],pool_after=pool(),
                callee_after=list(q.r[16:24])+[q.r[30]],RA_after=q.r[31],SP_after=q.r[29])
            if e['kind']=='Return_AObj':
                at=e['args'][0]
                need(e['pool_after']['head']==at and e['pool_after']['checked_out']+1==e['pool_before']['checked_out'],
                     'Actual native Return did not commit one freehead/count transition')
                if at in cohort:
                    need(at not in returned,'Target AObj generation returned twice');returned.add(at)
            elif e['kind']=='Get_AObj':
                need(e['pool_after']['checked_out']==e['pool_before']['checked_out']+1,'Actual global Get count changed unexpectedly')
            elif e['kind']=='Remove_DObj_AObjs'and e['args'][0]in nodes:
                # This is the live Remove caller boundary, before DObj freeing.
                need(q.read(e['args'][0]+0x6C)==0,'Native Remove returned with an attached target list')
        kind=HOOKS.get(pc)
        if kind is None:return
        args=list(q.r[4:8])
        if kind=='free_FP'and args[0]==fp:freed_FP=True
        e=dict(id=len(report['events']),kind=kind,PC=pc,args=args,SP=q.r[29],return_pc=q.r[31],
            returned=False,pool_before=pool(),ancestry=[r['id']for r in pending],
            callee_before=list(q.r[16:24])+[q.r[30]],RA_before=q.r[31])
        if kind=='Return_AObj'and args[0]in cohort:e['sealed_target_generation']=cohort[args[0]]
        report['events'].append(e);pending.append(e)
    old_observer=q.native_entry_observer; old_write=q.write
    had_write='write'in q.__dict__; stored_write=q.__dict__.get('write')
    old_consumer=q.tuck_consumer; old_facing=getattr(q,'target_facing_observer',None)
    class Quiet:
        def before_write(self,*_):return None
        def after_write(self,*_):return None
        def observe(self,*_):return None
    def write(address,value,size=4):
        row=dict(serial=len(report['committed_stores']),PC=q.pc,address=address,size=size,
            before=q.read(address,size),written=int(value)&((1<<(8*size))-1),
            ancestry=[r['id']for r in pending])
        result=old_write(address,value,size)
        row['committed']=q.read(address,size)
        need(row['committed']==row['written'],'Native destructor store did not commit')
        report['committed_stores'].append(row);return result
    out.mkdir(parents=True,exist_ok=False)
    try:
        # The first receipt is sealed. Its live-FP observers must not interpret
        # that FP after native freeing. Replace host observers, never callbacks.
        object.__setattr__(q,'native_entry_observer',observe)
        object.__setattr__(q,'target_facing_observer',None)
        object.__setattr__(q,'tuck_consumer',Quiet())
        object.__setattr__(q,'write',write)
        q.r[5:8]=[0,0,0]
        q.run(DESTROY,a0=gobj,limit=12000000)
        if q.pc==0x8FFFFFFC:observe(q.pc)
        need(not pending and all(e['returned']for e in report['events']),'Native destructor return tokens incomplete')
        destroy=[e for e in report['events']if e['kind']=='destroy'and e['args'][0]==gobj]
        need(len(destroy)==1 and destroy[0]['callee_before']==destroy[0]['callee_after']
            and destroy[0]['RA_before']==destroy[0]['RA_after'],'Native destructor ABI/callee/RA mismatch')
        need(freed_FP and len([e for e in report['events']if e['kind']=='free_FP'and e['args'][0]==fp])==1,
             'Actual native target FP-free API was not observed exactly once')
        need(returned==set(cohort),'Not every actual target AObj generation returned natively')
        for e in report['events']:
            if e['kind']=='Return_AObj'and e['args'][0]in cohort:
                need(destroy[0]['id']in e['ancestry'],'Target generation returned outside actual destructor ancestry')
        after=inventory(q)
        need(not any(r['address']==gobj for rows in after['GObj_links']for r in rows)
            and not any(r['owner']==gobj for rows in after['process_queues']for r in rows),
             'Native destructor did not unlink the target GObj and processes')
        report.update(passed=True,after_inventory=after,final_native_AObj_pool=pool(),
            every_sealed_target_AObj_returned_once=True,actual_target_FP_free_API_once=True,
            actual_GObj_and_process_unlink=True,sealed_generation_addresses_not_read_as_live_after_free=True)
        object.__setattr__(q,'captured_tuck_target_retired',identity)
    except BaseException as e:
        report.update(exception=repr(e),fault_PC=q.pc,pending=pending)
        raise
    finally:
        object.__setattr__(q,'native_entry_observer',old_observer)
        object.__setattr__(q,'target_facing_observer',old_facing)
        object.__setattr__(q,'tuck_consumer',old_consumer)
        if had_write:object.__setattr__(q,'write',stored_write)
        else:object.__delattr__(q,'write')
        (out/'native-destructor-prefix.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return report
