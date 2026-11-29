"""Short real stale24/A0C/constructor/combo/first-stock-hit witness only.

No source/native/public/compiled51 full result is earned by these controls.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
from scripts.zangief import punch_contract as C
from scripts.zangief.probe_punch_playback_v2 import Playback,CONSTRUCTORS,O,FP,body_pose
from scripts.zangief.probe_punch_contacts_v2 import point,victim_case
from scripts.zangief.punch_battle_stale_v2 import BATTLE,STALE_OFFSET,STALE_BYTES
from scripts.zangief.punch_status_lifecycle_v2 import require_record
from scripts.zangief.punch_data import PUNCHES
from scripts.rodman.kit_native_fixture import fault_context
from tests.blitz_mips import word_float

SOURCE_EXPORT='1f209a3f290fba298632ebbe0c1495b91e692fca0ddd7cfc7811b6d30e085975'
SCOPE=dict(native_stale_controls=4,actual_constructor_rows=12,jab1_combo_or_finite_rows=2,first_stock0_hit=1)


def need(ok,message):
    if not ok:raise ValueError(message)


def stale_controls(subject,c):
    need(not any(p in c.traps for p in (0x800EA470,0x800EA54C,0x800EA614)), 'Actual staling/queue/damage code must not be trapped')
    toggle=subject.labels['Toggles.entry_move_staling']+4
    need(subject.rom.word(toggle)==0,'This bounded controlled battle uses actual compiled DEFAULT staling, not a forced option')
    records=[]
    def get(motion,label):
        c.r[5],c.r[6]=1,motion;c.run(0x800EA470,a0=0,limit=180000)
        value=word_float(c.f[0]);records.append(dict(control=label,actual_multiplier=value,
            actual_queue=bytes(c.read(BATTLE+STALE_OFFSET+i,1)for i in range(STALE_BYTES)).hex()))
        return value
    need(get(2,'native_empty_queue_fresh')==1.,'Native real empty queue was not fresh')
    c.r[5],c.r[6],c.r[7]=1,1,1;c.run(0x800EA614,a0=0,limit=180000)
    need(c.read(BATTLE+0x7C)==1 and c.read(BATTLE+0x80,2)==1 and c.read(BATTLE+0x82,2)==1,
        'Native actual queue update did not enqueue controlled attack1/motion1')
    need(get(2,'native_same_attack_different_motion_staled')==.75,'Native default previous attack did not stale')
    need(get(1,'native_same_motion_multihit_fresh')==1.,'Native same-motion exemption differs')
    c.r[5],c.r[6],c.r[7]=8,1,2;c.run(0x800EA54C,a0=0,limit=180000)
    need(c.r[2]==6,'Native actual8 damage/.75 staling/truncation differs')
    records.append(dict(control='native_staled_damage',provided_damage=8,actual_damage=c.r[2],native_result_trapped=False))
    return records


def require_witness(path,expected_sha,source_export_sha):
    value=C.read(path)
    need(C.sha(path)==expected_sha and source_export_sha==SOURCE_EXPORT and value['source_export_sha256']==SOURCE_EXPORT,
        'Actual same-source short witness RAW required')
    need(value['schema']=='zangief-short-native-A0C-stale24-v2'and value['pass_all']and value['actual_scope']==SCOPE
        and not value['complete_native_gate']and not value['compiled51_verified'], 'Short scope/schema cannot be inherited from old callbacks/fresh-stale drafts')
    for key,name in [('helper_sha256','probe_punch_stale_lifecycle_v2.py'),
        ('source_player_sha256','probe_punch_playback_v2.py'),('typed_environment_helper_sha256','punch_battle_stale_v2.py'),
        ('lifecycle_helper_sha256','punch_status_lifecycle_v2.py'),('contact_helper_sha256','probe_punch_contacts_v2.py')]:
        need(value[key]==C.sha(ROOT/'scripts/zangief'/name),'Actual same-helper short chain changed: '+name)
    need(tuple(len(value[k])for k in('stale_rows','constructor_rows','combo_rows','victim_rows'))==(4,12,2,1),
        'Actual short records incomplete')
    return value


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('capture','export','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-export-sha256',required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='zangief-short-native-A0C-stale24-v2',pass_all=False,stale_rows=[],constructor_rows=[],combo_rows=[],victim_rows=[],
        complete_native_gate=False,compiled51_verified=False,GPU_or_live_gameplay_verified=False)
    c=None;x=None
    def save():(out/'native-stale-lifecycle-witness.json').write_bytes(C.encode(result))
    try:
        export=a.export.resolve();receipt=C.read(export/'punch-export.json');proof=C.read(export/'punch-proof-base.json');C.validate_base(proof)
        need(a.source_export_sha256==SOURCE_EXPORT and C.sha(export/'punch-export.json')==SOURCE_EXPORT
            and receipt['pass_all']and(receipt['source_Actions'],receipt['native_clips'])==(23,23),'Actual reviewed source23 export required')
        need(all(C.sha(export/n)==r['sha256']for n,r in receipt['files'].items()),'Actual emitted source resources changed')
        before=C.inventory(ROOT/'extra_characters/Zangief');need(before==proof['predecessor43_RAW'],'Actual canonical43 must remain unchanged')
        x=Playback(a.capture.resolve(),export,receipt,proof,out);c=x.fixture(0xA,1)
        result['native_empty_stale_environment']=c.battle_stale_environment;result['stale_rows']=stale_controls(x,c);save()
        for facing in(-1,1):
            for slot,row in PUNCHES.items():
                c=x.fixture(0xA,facing);c.run(CONSTRUCTORS[slot],a0=O,limit=300000)
                need([r['action']for r in c.status_requests]==[row['native_action']],'Actual original constructor route changed')
                actual=require_record(c.status_requests[0])
                result['constructor_rows'].append(dict(slot=slot,facing=facing,actual_statuses=c.status_requests,
                    actual_clock=c.float_at(O+0x78),pending_status_lifecycle=actual,native_ready=c.read(FP+0x180),
                    native_buffer=c.read(FP+0xB18),anim_heap_unchanged=actual['anim_heap9D0_unchanged']))
                save()
        for control in('fresh_A','none'):
            c=x.fixture(0xA,1);c.run(CONSTRUCTORS['JAB_1'],a0=O,limit=300000);first=require_record(c.status_requests[0]);c.status_requests.clear()
            for update in range(PUNCHES['JAB_1']['duration']+4):
                x.advance(c,tap=0x8000 if control=='fresh_A'and update==0 else 0)
                if c.status_requests:break
            need([r['action']for r in c.status_requests]==[0xBF if control=='fresh_A' else 0xA],
                'Actual initialized Jab1 combo/finite route differs')
            transition=c.status_requests[0];require_record(transition)
            need(control!='fresh_A'or transition['actual_ready_before']!=0,'Actual followup preceded parsed ready flag')
            result['combo_rows'].append(dict(control=control,initial_lifecycle=first,actual_updates=update+1,actual_transition=transition));save()
        fighter=MF.load(export/'main.bin',export/'character.bin',main_int_head=x.profile['donor']['main']['table_head'],
            main_ext_head=x.profile['donor']['main']['resource_head'],char_int_head=x.profile['donor']['character']['table_head'])
        hi=fighter.details['hi'];g,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);clouds={}
        need(len(g.tris)==4093,'Actual selected acquired4093-face body required')
        for t in g.tris:
            for corner in t.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        table=SSBtbl.fromROM(N64(x.rom.data));stock=struct.unpack_from('>I',x.rom.data,0x92610)[0]
        stock_main=bytes(table[x.rom.word(stock)].extract('data'));off=x.rom.word(stock+0x60);stock_attrs=stock_main[off:off+0x348]
        need(len(stock_attrs)==0x348,'Actual original stock0 victim attributes required')
        c=x.fixture(0xA,1);c.run(CONSTRUCTORS['JAB_1'],a0=O,limit=300000);initial=require_record(c.status_requests[0])
        on=PUNCHES['JAB_1']['windows'][0][0]
        while c.float_at(O+0x78)<on:x.advance(c,callbacks=False)
        need(c.float_at(O+0x78)==on,'Actual contact tick must follow native playback, no clock assignment')
        sphere=proof['new_hand_contacts']['JAB_1']['source_hand_spheres'][0]
        center,radius,outside=point(x,c,'JAB_1',on,sphere,np.asarray(sorted(clouds[sphere['joint']-4]),float))
        row=victim_case(x,c,center,radius,'hit',stock_attrs)
        result['victim_rows'].append(dict(row,initial_lifecycle=initial,actual_native_clock=on,actual_hand_outside=outside));save()
        need(C.inventory(ROOT/'extra_characters/Zangief')==before,'Read-only short witness changed canonical43')
        result.update(pass_all=True,actual_scope=SCOPE,source_sha256=C.SOURCE,source_export_sha256=SOURCE_EXPORT,
            helper_sha256=C.sha(__file__),source_player_sha256=C.sha(ROOT/'scripts/zangief/probe_punch_playback_v2.py'),
            typed_environment_helper_sha256=C.sha(ROOT/'scripts/zangief/punch_battle_stale_v2.py'),
            lifecycle_helper_sha256=C.sha(ROOT/'scripts/zangief/punch_status_lifecycle_v2.py'),
            contact_helper_sha256=C.sha(ROOT/'scripts/zangief/probe_punch_contacts_v2.py'),
            actual_native_staling_functions_untrapped=True,
            boundary='Four real stale controls, actual12 constructors, two first-jab routes and one stock0 one-box hit only; full304 playback/138+48 contacts/compiled51/heap/boot/GPU remain pending')
        save();print(C.encode(dict(pass_all=True,actual_scope=SCOPE)).decode(),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc()
        actual=getattr(x,'last_fixture_cpu',None)if x is not None else c
        if actual is not None:result['native_error_context']=getattr(actual,'actual_fault_context',None)or fault_context(actual,'Zangief corrected A0C/stale24 short witness')
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
