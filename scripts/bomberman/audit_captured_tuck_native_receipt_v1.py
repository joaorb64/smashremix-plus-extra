"""Independent host replay of the completed922e consumer/AObj/surface receipts."""
import argparse
import hashlib
import json
from pathlib import Path

CONTROL_SHA='9d5ebb5692b8686c4f49d23337e33d9f354fcbf5eec591a496f3d9e7ed160bdd'
SURFACE_SHA='ac6de67eac37dcee985c446fd15ae64f9e59751bc7ee875ea1b92035e083642c'
ROM='922e11ab57b45d564744f44a1245b463a024c35edfcd5b812cafbe909a080a0e'


def need(value,text):
    if not value:raise ValueError(text)


def audit(control,surface,actor):
    need(control['passed'] is True and actor['passed'] is True
        and control['status']=='POSITIVE_NATIVE_R30_CAPTURE_HOLD_ABORT'
        and control['subject']['rom_sha256']==ROM,'Actual complete922e prefix required')
    c=control['actual_captured_tuck_consumer'];a=c['native_pool_and_AObj_ledger']
    need(c['passed'] is True and c['target171_FP_status_preserved'] is True
        and (c['target171_private_lookup'],c['target171_descriptor'],c['selected_File_id'])==(230,205,5658)
        and c['target172_no_new_File_minus2_preserved'] is True,'Actual selected171/172 lineage differs')
    need(control['alignment_transaction']['actual_callbacks']==8
        and len(control['alignment_transaction']['one_extra_alignment'])==1
        and control['isolated_guard_controls']['passed'] is True,'Existing callback/negative guards incomplete')
    events=actor.get('events')or actor['native_capture_hold']['events'];by_id={r['id']:r for r in events}
    need(len(by_id)==len(events)and all(r['returned']for r in events),'Actor return ledger incomplete')
    load=by_id[c['selected_File_load_event']]
    need(load['kind']=='FileLoad'and load['args'][0]==5658
        and load['result']==c['actual_native_File_base']and any(by_id[i]['kind']=='SetStatus'
        and by_id[i]['args'][1]==171 for i in load['ancestry']),'New CUBIC File load is not causal')
    native={r['id']:r for r in a['events']}
    need(len(native)==len(a['events'])and not a['pending']and all(r['returned']for r in native.values()),'Native parser/AObj tokens incomplete')
    selected=[native[i]for i in c['actual_native16_selected_parser_events']]
    base=c['actual_native_File_base'];domain=[2,*range(4,28)]
    need(selected and len({r['id']for r in selected})==len(selected)
        and all(r['kind']=='parser16'and r['DObj_before']['status']==171
        and r['DObj_before']['motion']==205 and base<=r['DObj_before']['anim_joint']<base+4920 for r in selected),
        'Actual selected parser events do not match the new native resource')
    observed=sorted({r['DObj_before']['game']for r in selected})
    need(observed==domain==c['actual_selected_game_joints']and any(
        t['kind']==3 for r in selected for t in r['DObj_after']['aobjs']),'Actual25-index visits/CUBIC states missing')
    need(all(w['committed']==w['written']for w in a['committed_writes']),'Uncommitted AObj/pool store')
    first=a['postGC'][0];need(first['tick']==0,'Initial live target cache snapshot missing')
    generations={t['address']:dict(generation=t['generation'],DObj=j['DObj'],live=True)
        for j in first['joints']for t in j['aobjs']}
    need(len(generations)==sum(len(j['aobjs'])for j in first['joints']),'Initial target AObjs alias')
    count=a['initial_pool']['checked_out'];gets=returns=attaches=empty_gets=0
    for e in a['events']:
        kind=e['kind'];at=e['args'][0]
        if kind=='Get_AObj':
            need(e['pool_before']['checked_out']==count and e['pool_after']['checked_out']==count+1,'Native Get count replay differs')
            count+=1;gets+=1;empty_gets+=int(e['pool_before']['head']==0);at=e['result']
            need(at not in generations or not generations[at]['live'],'Get reused a live tracked generation')
            if e['pool_before']['head']:need(at==e['pool_before']['head'],'Nonempty native Get did not pop actual head')
            generations[at]=dict(generation=e['generation'],DObj=None,live=True)
        elif kind=='Attach_DObj_AObj':
            attaches+=1;at=e['args'][1];g=generations.get(at)
            need(g is not None and g['live']and g['generation']==e['generation'],'Attach lacks current Get generation')
            g['DObj']=e['args'][0]
        elif kind=='Return_AObj':
            need(e['pool_before']['checked_out']==count and e['pool_after']['checked_out']==count-1
                and e['pool_after']['head']==at,'Native Return count/head replay differs')
            count-=1;returns+=1
            if at in generations:
                need(generations[at]['live']and generations[at]['generation']==e['generation'],'Generation returned twice or mislabeled')
                generations[at]['live']=False
    need(count==a['final_pool']['checked_out'],'Final actual global checked-out count does not replay')
    last=a['postGC'][-1];need(last['tick']==28,'Actual eight-update abort suffix snapshot missing')
    target_nodes={j['DObj']for j in last['joints']};attached={t['address']:t['generation']for j in last['joints']for t in j['aobjs']}
    live_target={at:g['generation']for at,g in generations.items()if g['live']and g['DObj']in target_nodes}
    need(attached==live_target,'Final actual target lists differ from observed live generation cohort')
    need(surface['passed'] is True and surface['actual_ROM_sha256']==ROM
        and surface['native_control_sha256']==CONTROL_SHA and surface['final_protection']['all_exact'] is True,
        'Exact actual native surface receipt differs')
    rows=surface['rows'];need([r['tick']for r in rows]==[6,7,17,18,20],'Five actual native samples missing')
    for r in rows:
        s=r['actual_native_helmet_surfaces']
        need(s['triangle_pair_count']==7744 and s['transverse_surface_crossing_pairs']==0
            and s['touching_or_intersecting_surface_pairs_at1e6']==0 and s['minimum_triangle_surface_distance']>0,
            'Actual native helmet surface intersection')
    minimum=min(r['actual_native_helmet_surfaces']['minimum_triangle_surface_distance']for r in rows)
    need(minimum==surface['minimum_native_surface_distance'],'Native surface minimum differs')
    return dict(passed=True,actual_selected_game_joints=observed,selected_parser_visits=len(selected),
        actual_global_Get=gets,actual_global_Attach=attaches,actual_global_Return=returns,
        observed_empty_head_Get=empty_gets,initial_checked_out=a['initial_pool']['checked_out'],
        final_checked_out=count,initial_target_cached_AObjs=sum(len(j['aobjs'])for j in first['joints']),
        post_abort_target_live_cached_AObjs=len(attached),minimum_actual_native_helmet_distance=minimum,
        target_cache_is_not_full_retirement=True,complete25_script_publication_or_quarter_native_pose_qualified=False,
        full_AObj_retirement_or_177_or_GPU_or_gameplay_qualified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('control','surfaces','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();raw=a.control.read_bytes();surf=a.surfaces.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==CONTROL_SHA and hashlib.sha256(surf).hexdigest()==SURFACE_SHA,'Exact completed first922e receipts required')
    control=json.loads(raw);actor_raw=(a.control.parent/'actor.json').read_bytes()
    need(hashlib.sha256(actor_raw).hexdigest()==control['actor_sha256'],'Actor receipt changed')
    result=audit(control,json.loads(surf),json.loads(actor_raw))
    result.update(schema='bomberman-first922e-native-consumer-independent-replay-v1',
        control_sha256=CONTROL_SHA,surface_sha256=SURFACE_SHA,
        helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        native_or_geometry_reexecution=False)
    need(not a.output.exists(),'Fresh independent receipt required')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8')as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result))


if __name__=='__main__':main()
