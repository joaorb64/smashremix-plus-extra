"""Short actual source20 stale24/get/update/damage and own11 first-hit witness."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.rodman import crouch_contract as C
from scripts.rodman.crouch_native_player_stale_v3 import CrouchPlayback
from scripts.rodman.crouch_battle_stale_v3 import BATTLE,STALE_OFFSET,STALE_BYTES
from scripts.rodman.crouch_own_victim import own_victim
from scripts.rodman.probe_tilt_contacts import point
from scripts.rodman.kit_native_fixture import O,FP,body_pose,fault_context
from tests.blitz_mips import word_float


def need(value,message):
    if not value:raise ValueError(message)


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
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('capture','export','reference','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-export-sha256',required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='rodman-source20-typed-stale-own11-short-witness-v1',pass_all=False,
        stale_rows=[],own11_rows=[],complete_native_gate=False,full236_or1690_qualified=False,compiled_Files_verified=False)
    c=None
    def save():(out/'native-stale-own11-witness.json').write_bytes(C.encode(result))
    try:
        exported=a.export.resolve();proof=C.read(exported/'crouch-proof-base.json')
        before=C.inventory(ROOT/'extra_characters/Rodman')
        need(before==proof['predecessor63_RAW'],'Actual current63 must remain the witnessed subject')
        x=CrouchPlayback(a.capture.resolve(),exported,proof,a.reference.resolve(),out,a.source_export_sha256)
        c=x.fixture();result['native_empty_stale_environment']=c.battle_stale_environment
        result['stale_rows']=stale_controls(x,c);save()
        idle=np.asarray(body_pose(x.fixture()))
        f=MF.load(exported/'main.bin',exported/'character.bin',main_int_head=x.profile['donor']['main']['table_head'],
            main_ext_head=x.profile['donor']['main']['resource_head'],char_int_head=x.profile['donor']['character']['table_head'])
        hi=f.details['hi'];g,_=MF.decode_model(f,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        need(len(g.tris)==1992,'Actual photographed actor/source20 model required')
        clouds={}
        for tri in g.tris:
            for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        c=x.fixture();c.write(FP+0x1C2,0,1);c.write(FP+0x1C3,(-80)&255,1);c.run(0x8014FD14,a0=O,limit=360000)
        need([r['action']for r in c.status_requests]==[0xC9]and c.float_at(O+0x78)==1.,'Actual low-hand constructor/clock required')
        for _ in range(9):x.advance(c,callbacks=False)
        need(c.float_at(O+0x78)==10.,'Actual native first-contact tick required, no assigned clock')
        sphere,=proof['new_hand_contacts']['DOWN_TILT']
        cloud=np.asarray(sorted(clouds[sphere['joint']-4]),float)
        center,radius,outside=point(x,c,'DOWN_TILT',10,sphere,cloud)
        record=own_victim(x,c,idle,center,radius,'hit',[(center,radius)])
        result['own11_rows'].append(dict(record,actual_native_clock=10.,maximum_hand_outside=outside,
            native_empty_stale_environment=c.battle_stale_environment,
            actual_post_hit_stale_record=bytes(c.read(BATTLE+STALE_OFFSET+i,1)for i in range(STALE_BYTES)).hex()))
        result.update(pass_all=True,source_sha256=C.SOURCE,source_export_sha256=a.source_export_sha256,
            helper_sha256=C.sha(__file__),source_player_sha256=C.sha(ROOT/'scripts/rodman/crouch_native_player_stale_v3.py'),
            typed_environment_helper_sha256=C.sha(ROOT/'scripts/rodman/crouch_battle_stale_v3.py'),
            actual_native_staling_functions_untrapped=True,one_facing_default_Size_only=True,
            full_new_smoke1690_captured_public_GPU_still_pending=True)
        need(C.inventory(ROOT/'extra_characters/Rodman')==before,'Read-only witness changed current63')
        save();print(C.encode(dict(pass_all=True,stale_controls=len(result['stale_rows']),own11_hits=1)).decode(),flush=True)
    except BaseException:
        result['exception']=traceback.format_exc()
        if c is not None:result['native_error_context']=getattr(c,'actual_fault_context',None)or fault_context(c,'Rodman typed24 native stale and first own11 hit')
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
