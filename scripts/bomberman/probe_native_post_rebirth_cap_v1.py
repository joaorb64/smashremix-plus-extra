"""Actual post-rebirth bomb creation/cap and optional native lifetime continuation."""
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import probe_native_stock_cycle_v1 as STOCK


def run_post_rebirth(c,lifetime):
    q,run,block,owner,report,labels=(c[n]for n in('q','run','block','owner','report','labels'))
    g,fp=owner['gobj'],owner['FP'];nodes=set(c['nodes']);out=c['a'].output
    if not report['passed']or report['native_stock_cycle']['cross_stock_cap']is not None:raise ValueError('Completed stock prefix with early retired Items required')
    prior=(json.dumps(report,indent=2)+'\n').encode();path=out/'stock-prefix.json';path.write_bytes(prior)
    report['native_stock_cycle']=copy.deepcopy(report['native_stock_cycle'])
    report.update(passed=False,phase='native-post-rebirth-three-births-and-fourth-refusal')
    p=dict(schema='bomberman-native-post-rebirth-cap-and-lifetime-v1',passed=False,cap_passed=False,stock_prefix_sha256=hashlib.sha256(prior).hexdigest(),helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),births=[],frames=[],callbacks=[],native_free_head_stores=[],natural_full_fuse_blast_accepted=False,surviving_old_stock_cap_or_self_hit_or_GPU_accepted=False)
    report['post_rebirth_bombs']=p
    def save():c['save']()
    def free_chain():
        result=[];at=q.read(0x8018D094)
        while at:
            if at not in nodes or at in result:raise ValueError('Invalid/cyclic native Item free chain')
            result.append(at);at=q.read(at)
        return result
    def live_chain():
        result=[];at=q.read(0x80046700)
        while at:
            if at in result or len(result)>=len(nodes):raise ValueError('Invalid/cyclic native Item GObj list')
            result.append(at);at=q.read(at+4)
        return result
    def inventory():
        result={obj:(q.read(obj+0x84),q.read(obj+0x74))for obj in live_chain()};free=free_chain()
        ips=[x[0]for x in result.values()]
        if any(not dobj or ip not in nodes for ip,dobj in result.values())or len(set(ips))!=len(ips)or set(ips)&set(free)or set(ips)|set(free)!=nodes:raise ValueError('Native live/free Item inventory differs from actual pool')
        return result,free
    def guards():
        if q.read(g+0x84)!=fp or any(block(a,16)!=c['guard']for a in c['guard_addresses']):raise ValueError('Current actor/File guard changed')
    initial,initial_free=inventory()
    if initial or set(initial_free)!=nodes:raise ValueError('Old Item generations remain before new births')
    ft_data=q.read(0x80116E10+owner['kind']*4);file_cell=q.read(ft_data+0x3C)
    if not file_cell or not q.read(file_cell):raise ValueError('Post-init owned bomb File publication is NULL')
    p.update(owner_before=c['state'](owner),native_player_num=q.read(fp+0x18),initial_free_slots=initial_free,owned_File_base=hex(q.read(file_cell)))
    release=labels['Bomberman.BombermanBomb.release_'];descriptor=labels['Bomberman.BombermanBomb.item_info_array'];main=labels['Bomberman.BombermanBomb.main_'];blast=labels['Bomberman.BombermanBomb.blast_main_']
    # This bootstrap CPU has the actual factory implementation but no factory
    # observer enabled. Add read-only dispatch/return records here; do not
    # import the older CPU class or substitute its scene/initialization.
    q.factory_calls=[];q.factory_pending=[]
    def observe_factory(pc):
        if q.factory_pending and pc==q.factory_pending[-1]['return_pc']and q.r[29]==q.factory_pending[-1]['sp']:
            event=q.factory_pending.pop();event.update(returned=True,result=q.r[2])
        if pc==0x8016E174:
            if pc in q.traps or q.read(pc,instruction=True)!=c['rom'].word(pc):raise ValueError('Actual matching native factory dispatch required')
            event=dict(ordinal=len(q.factory_calls),parent=q.r[4],descriptor=q.r[5],position=block(q.r[6],12).hex(),velocity=block(q.r[7],12).hex(),flags=q.read(q.r[29]+0x10),return_pc=q.r[31],sp=q.r[29],returned=False)
            q.factory_calls.append(event);q.factory_pending.append(event)
    original_stock_observer=q.native_entry_observer
    q.native_entry_observer=observe_factory
    previous,previous_free=initial,initial_free
    for sequence in range(1,4):
        mark=len(q.factory_calls);result=run(release,g,1,limit=12000000);calls=q.factory_calls[mark:];current,free=inventory();added=set(current)-set(previous)
        if len(calls)!=1 or not calls[0]['returned']or q.factory_pending or calls[0]['parent']!=g or calls[0]['descriptor']!=descriptor or calls[0]['result']!=result:raise ValueError('Post-rebirth birth did not complete one matching actual factory call')
        if not result or added!={result}or len(current)!=len(previous)+1 or any(current[k]!=v for k,v in previous.items()):raise ValueError('Post-rebirth birth changed the wrong live identities')
        ip,dobj=current[result]
        if set(previous_free)-set(free)!={ip}or set(free)-set(previous_free):raise ValueError('Birth did not consume precisely its native slot')
        if q.read(ip+8)!=g or q.read(ip+0x354)!=fp or q.read(ip+0x378)!=main or q.read(ip+0x2C0)!=180 or q.read(ip+0x350)!=0:raise ValueError('Post-rebirth born bomb identity/fuse/phase differs')
        p['births'].append(dict(sequence=sequence,GObj=result,IT=ip,DObj=dobj,native_player_num=q.read(fp+0x18),factory=copy.deepcopy(calls[0])))
        previous,previous_free=current,free;guards();save()
    if any(len({b[k]for b in p['births']})!=3 for k in('GObj','IT','DObj')):raise ValueError('Concurrent post-rebirth bombs alias storage')
    def snapshots(items):return {obj:dict(GObj_header=block(obj,0x88).hex(),native_Item=block(ip,c['stride']).hex(),DObj_header=block(dobj,0xA0).hex())for obj,(ip,dobj)in items.items()}
    before=snapshots(previous);factory_mark=len(q.factory_calls);alloc_mark=len(q.alloc_calls);fourth=run(release,g,1,limit=12000000);after,after_free=inventory()
    if fourth or len(q.factory_calls)!=factory_mark or q.factory_pending or len(q.alloc_calls)!=alloc_mark or after!=previous or after_free!=previous_free or snapshots(after)!=before:raise ValueError('Fourth post-rebirth placement did not refuse before factory/allocation or changed live state')
    guards();p.update(cap_passed=True,fourth_return=fourth,refusal_preserved_full_Item_bytes=True,refusal_factory_and_malloc_calls=0,free_after_three=after_free);save()
    if not lifetime:
        p.update(passed=True,scope='Post-rebirth native three births/fourth refusal; three Items remain live')
        report.update(passed=True,phase='complete-native-post-rebirth-cap-prefix');return
    report['phase']='native-post-rebirth-natural-Item-lifetime'
    births={b['GObj']:b for b in p['births']};retired={};freed_slots=set();pending=[];tick=-1;serial=0
    old_observer=q.native_entry_observer;old_write=q.write
    def observe(pc):
        nonlocal serial
        observe_factory(pc)
        if pending and pc==pending[-1]['return_PC']and q.r[29]==pending[-1]['SP']:
            serial+=1;e=pending.pop();e.update(returned=True,result=q.r[2],return_tick=tick,return_serial=serial)
        if pc in(main,blast)and q.r[4]in births:
            obj=q.r[4];b=births[obj]
            if b['IT']in freed_slots or obj in retired or obj not in live_chain()or q.read(obj+0x84)!=b['IT']:raise ValueError('Stale/wrong-generation Bomberman callback')
            e=dict(tick=tick,GObj=obj,IT=b['IT'],kind='fuse'if pc==main else'blast',PC=hex(pc),return_PC=q.r[31],SP=q.r[29],fuse=q.read(b['IT']+0x2C0),phase=q.read(b['IT']+0x350),returned=False)
            p['callbacks'].append(e);pending.append(e)
    def write(address,value,size=4):
        nonlocal serial
        event=None
        if address==0x8018D094 and value in{b['IT']for b in births.values()}:
            word=q.read(q.pc,instruction=True)
            if size!=4 or word>>26!=43:raise ValueError('Item return did not use an actual native SW')
            if value in freed_slots:raise ValueError('Born Item slot returned twice')
            event=dict(tick=tick,PC=hex(q.pc),word=hex(word),before=q.read(address),after=value)
        result=old_write(address,value,size)
        if event is not None:
            if q.read(address)!=value:raise ValueError('Native free-head SW did not commit')
            serial+=1;event.update(committed=True,serial=serial);p['native_free_head_stores'].append(event);freed_slots.add(value)
        return result
    q.native_entry_observer=observe;q.write=write
    try:
        for tick in range(280):
            run(0x8000A5E4,limit=12000000);current,free=inventory();rows=[]
            for obj,b in births.items():
                if obj in current:
                    if obj in retired or current[obj]!=(b['IT'],b['DObj']):raise ValueError('Born Item generation changed/reappeared')
                    rows.append(dict(GObj=obj,live=True,fuse=q.read(b['IT']+0x2C0),phase=q.read(b['IT']+0x350)))
                else:
                    # Read only live-list membership and free-slot links once
                    # retired. Never interpret freed Item/DObj fields.
                    if b['IT']not in free:raise ValueError('Unlinked Item slot was not restored')
                    if obj not in retired:
                        stores=[e for e in p['native_free_head_stores']if e['after']==b['IT']]
                        decisions=[e for e in p['callbacks']if e['GObj']==obj and e.get('returned')and e['result']==1]
                        if len(stores)!=1 or not decisions or decisions[-1]['return_serial']>=stores[0]['serial']:raise ValueError('Retirement lacks preceding native callback decision and one committed slot return')
                        retired[obj]=dict(tick=tick,native_free=stores[0],destruction_decision=decisions[-1])
                    rows.append(dict(GObj=obj,live=False))
            p['frames'].append(dict(tick=tick,items=rows,free_slots=len(free)));guards()
            if tick%32==0:print(json.dumps(dict(post_rebirth_tick=tick,live_bombs=sum(x['live']for x in rows))),flush=True);save()
            if len(retired)==3 and tick>=max(x['tick']for x in retired.values())+8:break
        else:raise ValueError('Post-rebirth natural lifetime exceeded its bound')
        if pending or q.factory_pending or len(q.factory_calls)!=3 or not all(x['returned']for x in q.factory_calls)or not p['callbacks']or not all(x['returned']for x in p['callbacks']):raise ValueError('Native callback/factory ledger incomplete or unexpected new Item context')
        final,free=inventory()
        if final or set(free)!=set(initial_free):raise ValueError('Post-rebirth Item live/free slot sets did not restore')
        for obj in births:
            fuse=[e['fuse']for e in p['callbacks']if e['GObj']==obj and e['kind']=='fuse']
            blast_rows=[e for e in p['callbacks']if e['GObj']==obj and e['kind']=='blast']
            if fuse!=list(range(180,0,-1))or[e['fuse']for e in blast_rows]!=list(range(18,0,-1))or blast_rows[-1]['result']!=1 or any(e['result']for e in p['callbacks']if e['GObj']==obj and(e['kind']=='fuse'or e is not blast_rows[-1])):raise ValueError('Actual full fuse/blast sequence differs; retain early-path evidence')
        p.update(passed=True,natural_full_fuse_blast_accepted=True,retirements=retired,final_free_slots=free,clean_suffix=8,scope='Post-rebirth API cap, native full fuse/blast, unlink and Item-slot restoration; other allocators/GPU unqualified')
        report.update(passed=True,phase='complete-native-post-rebirth-cap-and-natural-Item-lifetime');save()
    finally:q.native_entry_observer=original_stock_observer;q.write=old_write


def main():
    if '--native-ko'not in sys.argv:raise ValueError('Declared native constructor-boundary KO required')
    cap_only='--cap-only'in sys.argv
    if cap_only:sys.argv.remove('--cap-only')
    original=STOCK.run_cycle
    def combined(c):original(c);run_post_rebirth(c,not cap_only)
    STOCK.run_cycle=combined;STOCK.main()


if __name__=='__main__':main()
