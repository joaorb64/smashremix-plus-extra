"""Independent replay of native contact/miss damage ledgers; no game execution."""
import argparse
import hashlib
import json
from pathlib import Path

ROM='bc805ffb8df621129caf22a3f447084a75355244655d8854f6e88ef93d4f3ed6'


def audit(r,scenario,expected_rom=ROM):
    assert r['passed'] is True and not r.get('exception')
    assert r['rom_sha256']==expected_rom
    assert r['native_initialization_context']['context']=='bomberman-pinned-US-initialized-segments-v3'
    c=r['contact_observations'];item,ip,fp,victim=c['own_gobj'],c['own_ip'],c['fp'],c['gobj']
    assert not c['pending'] and c['pending_damage'] is None and c['current_epoch'] is None and c['current_item_search'] is None
    names=('searches','item_searches','broadphase','geometry','candidates','stats','params','commits')
    ids=[e['id'] for name in names for e in c[name]]
    assert len(ids)==len(set(ids)) and all(e['returned'] for name in names for e in c[name])
    candidates={e['id']:e for e in c['candidates']};params={e['id']:e for e in c['params']}
    value=version=0;positive=[];resets=[]
    for w in c['queue_writes']:
        assert w['before']==value and w['version_before']==version
        if w['after']!=value:
            version+=1
            ancestry={pair[1] for pair in w['ancestry']}
            if w['candidate_id'] is not None:
                candidate=candidates[w['candidate_id']]
                assert candidate['FP']==fp and w['candidate_id'] in ancestry and w['epoch']==candidate['epoch']
                assert w['after']>value
                positive.append(dict(candidate=candidate,delta=w['after']-value,version=version))
            else:
                assert w['after']==0 and w['params_id'] in params and w['params_id'] in ancestry
                resets.append(dict(params_id=w['params_id'],consumed_version=version-1,queue=value,reset_version=version))
        assert w['version_after']==version
        value=w['after']
    assert value==0 and version==c['queue_version']
    own=[e for e in c['candidates'] if e.get('IT')==ip and e.get('item')==item and e.get('victim')==victim]
    geom=[e for e in c['geometry'] if e['IT']==ip and e['attack']==ip+0x10C]
    broad=[e for e in c['broadphase'] if e['IT']==ip and e['attack']==ip+0x10C]
    own_stats=[s for s in c['stats'] if any(row['attacker']==item for row in s['rows'])]
    commits=[e for e in c['commits'] if e['after_percent']>e['before_percent']]
    def eligible(e,hurt=False):
        x=e['eligibility']
        return x['hitstatus']==[1,1,1] and x['timers']==[0,0,0] and x['controller']=='00'*10 and (not hurt or x['hurt_status']==1)
    if scenario=='contact':
        assert len(positive)==len(resets)==len(commits)==len(own_stats)==1
        p=positive[0];e=p['candidate'];commit=commits[0];reset=resets[0]
        assert e in own and p['delta']==12 and e['raw_damage']==12 and eligible(e,True)
        probes=[g for g in geom if g['id']<e['id'] and g['epoch']==e['epoch'] and g['item_search_id']==e['item_search_id'] and (g['attack_id'],g['hurt'])==(e['attack_id'],e['hurt'])]
        g=max(probes,key=lambda row:row['id'])
        assert g['result'] and eligible(g,True)
        inserted=[row for row in e['inserted_rows'] if row['attacker']==item]
        assert len(inserted)==1
        row=inserted[0]
        assert row['object_class']==3 and row['attack']==ip+0x10C and row['attack_id']==e['attack_id'] and row['hurt']==e['hurt']
        stats=own_stats[0]
        assert stats['epoch']==e['epoch'] and sum(x==row for x in stats['rows'])==1
        assert reset['params_id']==commit['params_id'] and reset['consumed_version']==p['version'] and reset['queue']==12
        expected=dict(version=p['version'],queue=12,merges=[dict(candidate_id=e['id'],delta=12,epoch=e['epoch'])])
        assert params[commit['params_id']]['pending_damage']==expected and commit['pending_damage']==expected
        assert commit['queue_version_before']==p['version'] and commit['damage']==12 and commit['after_percent']-commit['before_percent']==12
        assert len(c['completed_damage'])==1
        completed=c['completed_damage'][0]
        assert all(completed[k]==v for k,v in expected.items()) and completed['reset_version']==reset['reset_version']
        chain=dict(geometry=g['id'],candidate=e['id'],epoch=e['epoch'],slot=row['slot'],Stats=stats['id'],Params=commit['params_id'],commit=commit['id'])
    else:
        assert not own and not positive and not resets and not commits and not own_stats and not c['completed_damage']
        assert not any(g['result'] for g in geom)
        assert any(not probe['result'] and eligible(probe) for probe in geom+broad)
        chain=None
    life=r['native_scheduler_lifecycle']
    assert life['callback_counts']['Bom-fuse']==180 and life['callback_counts']['Bom-blast']==18
    assert life['callback_counts']['Item-destroy']==1 and life['post_retirement_scheduler_ticks']==8
    assert life['natural_retirement']['caller']=='0x8016f5a0' and life['natural_retirement']['fuse']==0
    assert r['native_progress_phase_counts']==[3,5,5,3,1,1]
    return dict(passed=True,scenario=scenario,raw_queue_writes=len(c['queue_writes']),positive_queue_writes=len(positive),positive_commits=len(commits),own_geometry_calls=len(geom),own_broadphase_calls=len(broad),chain=chain,KB_source_accepted=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--contact',type=Path,required=True)
    p.add_argument('--miss',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh audit output required')
    contact=json.loads(a.contact.read_bytes());miss=json.loads(a.miss.read_bytes())
    rows=[audit(contact,'contact'),audit(miss,'miss')]
    assert contact['native_item']['native_player0_map_spawn']!=miss['native_item']['native_player0_map_spawn']
    assert contact['native_victim']['submitted_descriptor']==miss['native_victim']['submitted_descriptor']
    report=dict(passed=True,schema='bomberman-independent-native-contact-miss-ledger-v1',ROM_sha256=ROM,rows=rows,
        contact_sha256=hashlib.sha256(a.contact.read_bytes()).hexdigest(),miss_sha256=hashlib.sha256(a.miss.read_bytes()).hexdigest(),
        actual_bomb_MapSpawn_changed=True,victim_constructor_unchanged=True,full_gameplay_GPU_or_hardware_accepted=False)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
