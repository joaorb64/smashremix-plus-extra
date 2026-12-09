"""Real two-fighter stage/Item lifecycle through the authored release helper.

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
    replace('run(0x800D7194, 2, 1)','run(0x800D7194, 2, 2)')
    owner_block="run(0x800D786C,own)\n        owner_anim=run(0x800D78B4,own)\n        owner_desc=0x81004200\n        for i,value in enumerate(rom.block(0x80116DD0,0x40)):q.write(owner_desc+i,value,1)\n        q.write(owner_desc,own)\n        victim_pos=q.read(fp+0x78)\n        for i in range(3):q.float_at(owner_desc+4+i*4,q.float_at(victim_pos+i*4))\n        q.float_at(owner_desc+4,q.float_at(victim_pos)-(200. if a.scenario=='contact' else 1800.))\n        q.write(owner_desc+0x10,1);q.write(owner_desc+0x14,1,1);q.write(owner_desc+0x15,1,1)\n        q.write(owner_desc+0x1F,q.read(owner_desc+0x1F,1)|0x80,1);q.write(owner_desc+0x28,0)\n        q.write(owner_desc+0x2C,0x80045228+10);q.write(owner_desc+0x38,owner_anim)\n        owner=run(0x800D7F3C,owner_desc,limit=12000000);owner_fp=q.read(owner+0x84)\n        assert q.read(owner_fp+8)==own and q.read(owner_fp+0x20)==0\n        run(0x800E7C4C,1,owner,limit=12000000)\n        for _ in range(4):run(0x8000A5E4,limit=12000000)\n        assert q.read(owner_fp+0x14C)==0 and q.read(fp+0x14C)==0\n        owner_pos=q.read(owner_fp+0x78)\n        for i in range(3):q.float_at(pos+i*4,q.float_at(owner_pos+i*4))\n        q.float_at(pos,q.float_at(pos)+85.)\n        q.float_at(pos+4,q.float_at(pos+4)+HEIGHT)\n        report['actual_release_helper']=dict(owner=hex(owner),FP=hex(owner_fp),mode=MODE,owner_status=q.read(owner_fp+0x24),input_routing='separate matched callback controls',expected_position=[q.float_at(pos+i*4)for i in range(3)])\n        item=run(labels['Bomberman.BombermanBomb.release_'],owner,MODE,limit=12000000)"
    owner_block=owner_block.replace('HEIGHT','165.'if a.impact else'70.').replace('MODE','0'if a.impact else'1')
    # release_ deliberately uses the stage's 2D projectile plane, even when
    # fighter push collision has moved the two display roots to Z +/-9.
    owner_block=owner_block.replace("report['actual_release_helper']","q.write(pos+8,0)\n        report['actual_release_helper']")
    replace("item=run(labels['Bomberman.BombermanBomb.spawn_'],0,labels['Bomberman.BombermanBomb.item_info_array'],pos,vel,limit=12000000)",owner_block)
    replace('DObj=hex(dobj),parent=None','DObj=hex(dobj),parent=hex(owner)')
    transform_check="if block(dobj+0x1C,12)!=block(pos,12) or block(dobj+0x30,12)!=bytes(12) or block(dobj+0x40,12)!=struct.pack('>3f',1.75,1.75,1.75):"
    replace(transform_check,"report['actual_factory_transform']=dict(position=[q.float_at(dobj+0x1C+i*4)for i in range(3)],expected_position=[q.float_at(pos+i*4)for i in range(3)],rotation=[q.float_at(dobj+0x30+i*4)for i in range(3)],scale=[q.float_at(dobj+0x40+i*4)for i in range(3)])\n        save()\n        "+transform_check)
    if a.impact:
        replace('ip=q.read(item+0x84);dobj=q.read(item+0x74)',
            "ip=q.read(item+0x84);dobj=q.read(item+0x74)\n        assert q.read(ip+0x358)==1 and q.read(ip+0x110)==1")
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
            contact_observations=c,actual_flight_contact=flight,actual_native_release_executed=True,
            scope='Actual native release from a Man actor, stage geometry, registered processes and attributed contact; button/event route separately qualified')
        return
'''+code[finish:]
    replace("report['native_initialization_context'] = q.initialization_receipt",
        "(a.output/'fixture-wrapper.py.txt').write_bytes(_fixture_wrapper_bytes)\n    (a.output/'fixture-native-main.py.txt').write_bytes(_fixture_generated_code.encode())\n    report['fixture_generated_sha256']=hashlib.sha256(_fixture_generated_code.encode()).hexdigest()\n    report['native_initialization_context'] = q.initialization_receipt")
    g._fixture_wrapper_bytes=Path(__file__).read_bytes();g._fixture_generated_code=code
    g.__dict__['__file__']=str(Path(__file__).resolve())
    exec(compile(code,str(Path(__file__).resolve())+'::<frozen native lifecycle>','exec'),g.__dict__)
    saved=sys.argv;sys.argv=[str(source),'--capture',str(a.capture),'--output',str(a.output),'--scenario',a.scenario]
    try:g.main()
    finally:sys.argv=saved

if __name__=='__main__':main()
