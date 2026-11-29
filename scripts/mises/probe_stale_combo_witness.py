"""Short real stale/get/enqueue/damage and first combo-tail witness.

This must precede a fresh same-helper9 smoke/full18 replay. No body/contact/
compiled/full qualification is earned by these small independent controls.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises.normals_native_context_v3 import NormalPlayer,CONSTRUCTORS,O,FP,sha,need,body_pose,fault_context
from scripts.mises.battle_stale_environment import BATTLE,STALE_OFFSET,STALE_BYTES
from scripts.mises.normal_status_lifecycle import require_record
from tests.blitz_mips import word_float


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


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-native-typed-stale-and-combo-tail-witness-v1',pass_all=False,
        stale_rows=[],combo_rows=[],complete_native_gate=False,physical_contact_complete=False,new_compiled_Files_verified=False)
    c=None
    def save():(out/'native-stale-combo-witness.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        subject=NormalPlayer(out);c=subject.fixture()
        result.update(native_empty_stale_environment=c.battle_stale_environment,
            controlled_port=0,controlled_game_type=0,controlled_is_team=False)
        result['stale_rows']=stale_controls(subject,c);save()
        for tapped in (False,True):
            c=subject.fixture();c.run(CONSTRUCTORS['JAB_1'],a0=O,limit=300000)
            require_record(c.status_requests[0]);initial=c.float_at(O+0x78);c.status_requests.clear()
            for update in range(30):
                before=c.float_at(O+0x78);subject.advance(c,tap=0x8000 if tapped and before==12. else 0)
                if c.status_requests:break
            row=c.status_requests[0]
            need(row['action']==(0xBF if tapped else 0xA)and row['source_clock_before']==(14. if tapped else 0.)
                and update+1==(14 if tapped else 24)-initial,'Actual real first-combo/finite endpoint differs')
            if tapped:need(np.array_equal(np.asarray(row['source_pose_before']),subject.expected_pose('IDLE',0)), 'Actual combo14 Idle join changed')
            result['combo_rows'].append(dict(control='tap13'if tapped else'no_tap',actual_transition=row,
                actual_native_updates=update+1,native_empty_stale_environment=c.battle_stale_environment));save()
        c=subject.fixture();c.run(CONSTRUCTORS['JAB_2'],a0=O,limit=300000);initial=c.float_at(O+0x78);c.status_requests.clear()
        for update in range(31):
            active=c.float_at(O+0x78)<29.;subject.advance(c,tap=0x8000 if active else 0,release=0x8000 if active else 0)
            need(c.read(FP+0x24)in(0xBF,0xA),'Native disabled jab3/rapid route admitted another action')
            if c.status_requests:break
        need(len(c.status_requests)==1 and c.status_requests[0]['action']==0xA and update+1==30-initial,
            'Native finite Jab2 endpoint changed')
        result['combo_rows'].append(dict(control='Jab2_active_tap_release',actual_transition=c.status_requests[0],actual_native_updates=update+1))
        subject.unchanged()
        result.update(pass_all=True,helper_sha256=sha(__file__),source_context_sha256=sha(ROOT/'scripts/mises/normals_native_context_v3.py'),
            stale_environment_helper_sha256=sha(ROOT/'scripts/mises/battle_stale_environment.py'),
            status_lifecycle_sha256=sha(ROOT/'scripts/mises/normal_status_lifecycle.py'),
            all_native_staling_functions_untrapped=True,one_facing_only=True,full_source9_input450_contact_compiled_still_pending=True)
        save();print(json.dumps(dict(pass_all=True,stale_controls=len(result['stale_rows']),combo_controls=len(result['combo_rows']))),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc()
        if c is not None:result['native_error_context']=getattr(c,'actual_fault_context',None)or fault_context(c,'Mises typed-stale/first combo-tail witness')
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
