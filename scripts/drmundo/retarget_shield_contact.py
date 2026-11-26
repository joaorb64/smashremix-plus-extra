"""Preserve donor shield boot contact with body-root translation only.

Original hidden orb lookup/scripts, radius, drain and native aiming callback
remain unchanged. Audits intermediate stick strength as well as eight sectors.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
from SSB import N64,SSBtbl
import model_files as MF
import shieldpose as SP
import jointanim as JA
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.retarget_inherited_bank import CHANNELS,values
from scripts.drmundo.audit_ground_contact import foot_cloud,world,heights


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('shield','stage','old-profile','profile','donor','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease')
    if a.output_dir.exists() or not a.output_dir.resolve().is_relative_to((ROOT/'artifacts/drmundo').resolve()):raise ValueError('Fresh ignored shield-contact stage required')
    old=json.loads(a.old_profile.read_text());new=json.loads(a.profile.read_text());report=json.loads((a.shield/'shield-retarget.json').read_text());data=(a.shield/'shield_pose.bin').read_bytes()
    table=SSBtbl.fromROM(N64((ROOT/'smashremix/roms/original.z64').read_bytes()));source=table[report['source_resource']]
    def load(folder,p):return MF.load(folder/'main.bin',folder/'character.bin',main_int_head=p['donor']['main']['table_head'],main_ext_head=p['donor']['main']['resource_head'],char_int_head=p['donor']['character']['table_head'])
    before=SP.load(load(a.donor,old),bytes(source.extract('data')),source.tbl);current=SP.load(load(a.stage,new),data,report['table_head'])
    if before['order']!=current['order']:raise ValueError('Guard contact changed native joint ordering')
    original_cloud=foot_cloud(a.donor,old);classic_cloud=foot_cloud(a.stage,new);root=current['order'].index(4)
    def poses(guard,sector=None,frame=0):
        return {j:dict(zip(CHANNELS,(*guard['lookup'][i]['r'],*guard['lookup'][i]['t'],*guard['lookup'][i]['s']))) if sector is None else
            {k:guard['poses'][sector][i][frame][t] for k,t in zip(CHANNELS,(0,1,2,4,5,6,7,8,9))} for i,j in enumerate(guard['order'])}
    def lowest(profile,pose,cloud):return min(heights(cloud,world(profile,pose,JA.matrix(pose[2])),1))
    neutral_old=poses(before);neutral_new=poses(current);delta=lowest(old,neutral_old,original_cloud)-lowest(new,neutral_new,classic_cloud)
    offset=np.linalg.solve(JA.matrix(neutral_new[2])[:3,:3],np.array([0,delta,0]));new_neutral=dict(neutral_new[4])
    for key,value in zip(('tx','ty','tz'),offset):new_neutral[key]+=float(value)
    out=bytearray(data);struct.pack_into('>3f',out,root*44+8,*(new_neutral[k] for k in ('tx','ty','tz')))
    pointers={f:target(data,f) for f in chain(data,report['table_head'])};corrections=[];rows_by_sector=[]
    for sector in range(8):
        rows=[];offsets=[]
        for frame in range(46):
            old_pose=poses(before,sector,frame);new_pose=poses(current,sector,frame);shift=lowest(old,old_pose,original_cloud)-lowest(new,new_pose,classic_cloud)
            local=np.linalg.solve(JA.matrix(new_pose[2])[:3,:3],np.array([0,shift,0]));row=dict(new_pose[4])
            for key,value in zip(('tx','ty','tz'),local):row[key]+=float(value)
            rows.append(row);offsets.append(shift)
        script,links,_=JA.build(dict(frames=45,loop=False,samples={k:[r[k] for r in rows] for k in CHANNELS}),new_neutral,keep_tracks=CHANNELS)
        if script is None or links:raise ValueError('Unexpected guard root control flow')
        pointers[report['new_main_guard_pointer_targets'][sector+1]+root*4]=len(out);out.extend(script);out.extend(bytes(-len(out)%4))
        rows_by_sector.append(rows);corrections.append(dict(sector=sector,world_y_range_native=[min(offsets),max(offsets)]))
    fields=sorted(pointers)
    for i,f in enumerate(fields):struct.pack_into('>HH',out,f,fields[i+1]//4 if i+1<len(fields) else 65535,pointers[f]//4)
    result=bytes(out)
    if len(result)>=0x3fffc or chain(result,fields[0])!=fields:raise ValueError('Guard contact resource/relocation overflow')
    for hidden in (2,3):
        index=current['order'].index(hidden)
        if result[index*44:(index+1)*44]!=data[index*44:(index+1)*44]:raise ValueError('Contact changed hidden orb lookup')
        for array in report['new_main_guard_pointer_targets'][1:]:
            field=array+index*4
            if field in pointers and target(result,field)!=target(data,field):raise ValueError('Contact changed hidden orb script target')
    # Re-load actual output with the same main offsets; no guessed editor pose.
    adjusted=SP.load(load(a.stage,new),result,fields[0]);maximum=0;by_strength={};samples=[]
    for strength in (0,.25,.5,.75,1):
        error=0
        for sector in range(8):
            for frame in range(45):
                old_full=poses(before,sector,frame);new_full=poses(adjusted,sector,frame);new_base=poses(adjusted)
                old_pose={j:{k:neutral_old[j][k]+strength*(old_full[j][k]-neutral_old[j][k]) for k in CHANNELS} for j in before['order']}
                new_pose={j:{k:new_base[j][k]+strength*(new_full[j][k]-new_base[j][k]) for k in CHANNELS} for j in adjusted['order']}
                discrepancy=abs(lowest(old,old_pose,original_cloud)-lowest(new,new_pose,classic_cloud));error=max(error,discrepancy)
        by_strength[str(strength)]=error;maximum=max(maximum,error)
    # Full aim/neutral source trajectory must fit packing. Intermediate native
    # Euler interpolation error is reported separately, never silently clamped.
    if max(by_strength['0'],by_strength['1'])>.5:raise ValueError('Actual full-strength shield root contact exceeds native packing tolerance')
    a.output_dir.mkdir(parents=True);(a.output_dir/'shield_pose.bin').write_bytes(result)
    updated=dict(report,bytes=len(result),sha256=hashlib.sha256(result).hexdigest(),table_head=fields[0],
        contact_root_translation_only=True,original_hidden_orb_behavior_unchanged=True,neutral_root_world_y_offset_native=delta,
        contact_corrections=corrections,maximum_foot_trajectory_error_by_stick_strength=by_strength,
        intermediate_stick_contact_error_native=maximum,source_shield_v2_sha256=hashlib.sha256(data).hexdigest(),
        native_radius_and_aim_callbacks_untouched=True)
    (a.output_dir/'shield-retarget.json').write_text(json.dumps(updated,indent=2)+'\n');print(json.dumps(dict(bytes=len(result),neutral_shift=delta,errors_by_strength=by_strength)))


if __name__=='__main__':main()
