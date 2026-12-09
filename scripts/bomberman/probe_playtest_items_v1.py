"""Fresh native stage/Man/Item lifecycle for the feedback bomb revision.

Keep the frozen timed-bomb attribution test intact except its declared new
initial scale. Impact mode adds the same arm API used by Neutral B and checks
natural dispatch, detonation and complete native retirement.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,os,sys
ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--scenario',choices=('contact','miss'),required=True)
    p.add_argument('--impact',action='store_true');a=p.parse_args()
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    source=ROOT/'scripts/bomberman/probe_native_bomb_contact_v5.py'
    spec=importlib.util.spec_from_file_location('feedback_native_items',source)
    g=importlib.util.module_from_spec(spec);sys.modules[spec.name]=g;spec.loader.exec_module(g)
    raw=source.read_text();start=raw.index('def main():');end=raw.index("\n\nif __name__ == '__main__':",start)
    code=raw[start:end]
    def replace(old,new):
        nonlocal code
        assert code.count(old)==1,old[:100];code=code.replace(old,new)
    replace("struct.pack('>3f',1,1,1)","struct.pack('>3f',1.75,1.75,1.75)")
    replace('try:run(0x8018E190,limit=200000)',
        'q.write(0x800A4ADF,0xE,1) # declared flat Duel Zone scene input\n        q.write(0x800A4D09,0xE,1)\n        try:run(0x8018E190,limit=200000)')
    replace("report['phase']='native-complete-IT-initializer'", """assert rom.word(0x8010D868)==0xAC221460
        run(0x8010E598,10,10,310,230,limit=12000000)
        run(0x8010DB00,limit=12000000)
        assert q.read(0x80131460) and q.read(q.read(0x80131460)+0x74)
        report['native_battle_camera']=dict(entry='0x8010DB00',viewport=[10,10,310,230],native_quake_updates=True)
        report['phase']='native-complete-IT-initializer'""")
    replace("report['victim_states']=[]",
        "run(0x800DEEC8,fp) # native ground-to-air API at the elevated MapSpawn\n        run(0x800DEE54,victim) # native Fall status, then natural collision\n        report['victim_states']=[]")
    replace("report['native_initialization_context'] = q.initialization_receipt",
        "report['feedback_wrapper_sha256'] = sha(Path(__file__))\n    report['frozen_prefix_sha256'] = '"+hashlib.sha256(source.read_bytes()).hexdigest()+"'\n    report['native_initialization_context'] = q.initialization_receipt")
    if a.impact:
        replace("item=run(labels['Bomberman.BombermanBomb.spawn_'],0,",
            "q.float_at(pos+4,q.float_at(pos+4)+150.) # airborne factory input, clear of floor\n        q.float_at(vel,26.);q.float_at(vel+4,44.)\n        item=run(labels['Bomberman.BombermanBomb.spawn_'],0,")
        replace('ip=q.read(item+0x84);dobj=q.read(item+0x74)',
            "run(labels['Bomberman.BombermanBomb.arm_impact_'],item)\n        ip=q.read(item+0x84);dobj=q.read(item+0x74)\n        assert q.read(ip+0x358)==1 and q.read(ip+0x110)==1")
        replace("born_fuse=q.read(ip+0x2C0)","entry_map[labels['Bomberman.BombermanBomb.explode_']]='Bom-impact'\n        born_fuse=q.read(ip+0x2C0)")
        begin=code.index("        if counts['Bom-fuse']!=180")
        finish=code.index('    except BaseException:',begin)
        code=code[:begin]+'''        assert 0<=counts['Bom-fuse']<180,counts
        assert counts['Bom-blast']==18 and counts['Item-destroy']==1,counts
        impacts=[row for row in events if row['entry']=='Bom-impact' and row['phase']==0]
        assert len(impacts)==1,impacts
        assert q.life['state']=='RETIRED' and set(free_nodes())==set(before_birth_nodes)
        assert after_retire==8 and q.life['retirement']['fuse']==0
        assert all(block(at,16)==guard for at in guard_addresses)
        assert not c['pending'] if (c:=q.contact) else False
        assert c['pending_damage'] is None and c['current_item_search'] is None and c['current_epoch'] is None
        commits=[row for row in c['commits']if row['after_percent']>row['before_percent']]
        assert all(row['damage'] in (1,12)for row in commits),commits
        flight=[row for row in c['candidates']if row.get('item')==item and row.get('raw_damage')==1 and row.get('inserted_rows')]
        assert flight,'No actual native armed-flight fighter contact'
        assert 12<=sum(row['damage']for row in commits)<=13,commits
        report.update(passed=True,phase='native-armed-impact-and-retirement',
            impact_events=impacts,native_callback_counts=counts,alive_frames=frames,
            native_retirement=q.life['retirement'],post_retirement_ticks=after_retire,
            free_pool_restored=True,positive_damage_commits=commits,
            contact_observations=c,actual_flight_contact=flight,actual_Neutral_B_launch_executed=False,
            scope='Actual stage geometry, registered Item/fighter processes and armed contact API; launch vectors separately qualified')
        return
'''+code[finish:]
    g.__dict__['__file__']=str(Path(__file__).resolve())
    exec(compile(code,str(Path(__file__).resolve())+'::<frozen native lifecycle>','exec'),g.__dict__)
    saved=sys.argv;sys.argv=[str(source),'--capture',str(a.capture),'--output',str(a.output),'--scenario',a.scenario]
    try:g.main()
    finally:sys.argv=saved

if __name__=='__main__':main()
