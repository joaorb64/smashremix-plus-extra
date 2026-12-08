"""Independent replay of the actual206-generation destructor prefix."""
import argparse
import hashlib
import json
from pathlib import Path

SHA='28b729d35df26458e329d4e0588a2218d028e480d95ae72e3b580a5b1756f8e4'


def need(value,text):
    if not value:raise ValueError(text)


def audit(r):
    need(r['passed'] is True and r['scheduler_suffix_executed'] is False
        and r['host_FP_or_roster_or_pool_or_geometry_writes'] is False,'Actual bounded native destructor prefix required')
    identity=r['identity'];gobj,fp=identity['GObj'],identity['FP']
    nodes={int(n)for n in r['target_DObj_tree']};cohort={int(a):v for a,v in r['target_AObj_generations'].items()}
    need(all(v['DObj']in nodes for v in cohort.values()),'Sealed generation refers to another DObj')
    events=r['events'];by_id={e['id']:e for e in events}
    need(len(by_id)==len(events)and all(e['returned']for e in events),'Native destructor token ledger incomplete')
    destroy=[e for e in events if e['kind']=='destroy'];free=[e for e in events if e['kind']=='free_FP']
    need(len(destroy)==len(free)==1 and destroy[0]['args'][0]==gobj and free[0]['args'][0]==fp
        and destroy[0]['id']in free[0]['ancestry'],'Native target destructor/FP-free lineage differs')
    need(destroy[0]['callee_before']==destroy[0]['callee_after']and destroy[0]['RA_before']==destroy[0]['RA_after'],
         'Native destructor callee/RA preservation differs')
    returns=[e for e in events if e['kind']=='Return_AObj'];returned=set();count=destroy[0]['pool_before']['checked_out']
    for e in returns:
        at=e['args'][0]
        need(at in cohort and at not in returned and e['sealed_target_generation']==cohort[at]
            and destroy[0]['id']in e['ancestry'],'Target AObj generation returned twice/outside native destructor')
        need(e['pool_before']['checked_out']==count and e['pool_after']['checked_out']==count-1
            and e['pool_after']['head']==at,'Native Return head/count replay differs')
        need(e['return_pc']==0x800095A8,'Actual DObj teardown Return caller changed')
        count-=1;returned.add(at)
    need(returned==set(cohort)and count==r['final_native_AObj_pool']['checked_out'],
         'Native destructor did not close exactly the sealed live target cohort')
    need(not any(e['kind']in('Get_AObj','Attach_AObj','Remove_DObj_AObjs')for e in events),
         'Receipt differs from the actually observed direct Return path')
    stores=r['committed_stores']
    need([e['serial']for e in stores]==list(range(len(stores)))and all(e['committed']==e['written']for e in stores),
         'Native destructor committed-store ledger differs')
    before,after=r['before_inventory'],r['after_inventory']
    need(sum(e['address']==gobj for row in before['GObj_links']for e in row)==1
        and not any(e['address']==gobj for row in after['GObj_links']for e in row),'Actual GObj unlink differs')
    processes=[e for row in before['process_queues']for e in row if e['owner']==gobj]
    need(processes and not any(e['owner']==gobj for row in after['process_queues']for e in row),
         'Actual native target process unlink differs')
    return dict(passed=True,native_destructor_API_prefix=True,actual_DObjs=len(nodes),
        sealed_AObj_generations=len(cohort),native_Returns=len(returns),
        initial_checked_out=destroy[0]['pool_before']['checked_out'],final_checked_out=count,
        target_processes_unlinked=len(processes),committed_stores=len(stores),
        actual_Return_caller_PC=0x800095A0,actual_Return_RA=0x800095A8,
        Remove80008EE4_executed=False,native_Get_or_Attach_executed=False,
        native_FP_free_once=True,GObj_process_unlink=True,
        scheduler_8GC_or_Sprite_or_global_capacity_or_177_or_GPU_qualified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--receipt',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=a.receipt.read_bytes();need(hashlib.sha256(raw).hexdigest()==SHA,'Exact actual native destructor receipt required')
    result=audit(json.loads(raw));result.update(schema='bomberman-actual206-AObj-destructor-independent-replay-v1',
        native_receipt_sha256=SHA,helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        native_or_geometry_reexecution=False)
    need(not a.output.exists(),'Fresh independent receipt required');a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8')as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result))


if __name__=='__main__':main()
