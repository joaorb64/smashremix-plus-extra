"""Preserve original native boot trajectories with model-root translation only.

Every inherited animation, including airborne/entry/roll/menu states, follows
the original donor trajectory rather than a guessed ground clamp. Hidden
TransN physics and all angular/body/scale tracks are carried unchanged.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import model_files as MF
import figatree as FT
import jointanim as JA
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.retarget_inherited_bank import values,CHANNELS,encode16,normalized_blob
from scripts.drmundo.audit_ground_contact import foot_cloud,world,heights


def play_tracks(data,detail,profile,head,duration):
    pointers={f:target(data,f) for f in chain(data,head)};out={}
    for t in detail['tracks']:
        joint=t['engine_joint'];script=pointers.get(t['slot']*4)
        rest=values(profile['joints'][joint-4]['bind_local']) if 4<=joint<30 else dict(zip(CHANNELS,(0,0,0,0,0,0,1,1,1)))
        if script is None:out[joint]={k:[rest[k]]*(duration+1) for k in CHANNELS};continue
        play=FT.play(data,pointers,script,rest,anim_joint=bool(detail['flags']&8),max_frames=duration)
        if play['frames']!=duration:raise ValueError('Shorter inherited track requires explicit repeat/hold handling')
        out[joint]=play['samples']
    return out


def append_root(data,detail,asset,rows,loop,profile):
    count=len(detail['runtime_order']);slot=detail['runtime_order'].index(4)
    if detail['flags']&8:
        script,links,_=JA.build(dict(frames=len(rows)-1,loop=loop,loop_start=0,samples={k:[r[k] for r in rows] for k in CHANNELS}),
            values(profile['joints'][0]['bind_local']),keep_tracks=CHANNELS)
    else:script,links=encode16(rows,loop)
    out=bytearray(count*4);root=len(out);out.extend(script);out.extend(bytes(-len(out)%4));blob=len(out);out.extend(data);out.extend(bytes(-len(out)%4))
    old_pointers={f:target(data,f) for f in chain(data,asset['table_head'])};destinations={slot*4:root}
    for field,destination in links:destinations[root+field]=root+destination
    for index in range(count):
        if index!=slot and index*4 in old_pointers:destinations[index*4]=blob+old_pointers[index*4]
    for field,destination in old_pointers.items():destinations[blob+field]=blob+destination
    fields=sorted(destinations)
    if len(out)>=0x3fffc:raise ValueError('Contact-corrected resource exceeds native relocation size')
    for i,field in enumerate(fields):struct.pack_into('>HH',out,field,(fields[i+1]//4 if i+1<len(fields) else 65535),destinations[field]//4)
    result=bytes(out)
    if chain(result,fields[0])!=fields:raise ValueError('Contact root relocation chain is incomplete')
    if normalized_blob(result[blob:blob+len(data)],old_pointers)!=normalized_blob(data,old_pointers):raise ValueError('Contact correction modified carried body/control data')
    updated=dict(asset,bytes=len(result),sha256=hashlib.sha256(result).hexdigest(),table_head=fields[0],
        source_blob_offset=blob+asset['source_blob_offset'],contact_base_bank_offset=blob,
        source_v1_bank_sha256=hashlib.sha256(data).hexdigest(),source_v1_bank_normalized_sha256=hashlib.sha256(normalized_blob(data,old_pointers)).hexdigest())
    return result,updated


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('bank','inventory-dir','old-profile','profile','donor','stage','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease')
    if a.output_dir.exists() or not a.output_dir.resolve().is_relative_to((ROOT/'artifacts/drmundo').resolve()):raise ValueError('Fresh ignored corrected bank required')
    old=json.loads(a.old_profile.read_text());new=json.loads(a.profile.read_text());inventory=json.loads((a.inventory_dir/'inventory.json').read_text());report=json.loads((a.bank/'retarget-report.json').read_text())
    if hashlib.sha256(a.profile.read_bytes()).hexdigest()!=report['profile_sha256']:raise ValueError('Corrected contact requires the same accepted rest profile')
    before_cloud=foot_cloud(a.donor,old);after_cloud=foot_cloud(a.stage,new);assets={};proof={}
    a.output_dir.mkdir(parents=True);(a.output_dir/'animations').mkdir()
    for name,asset in report['assets'].items():
        detail=inventory['variants'][asset['source_variant']];source=(a.inventory_dir/'source'/f'{detail["resource"]:04X}.bin').read_bytes();data=(a.bank/'animations'/f'{name}.bin').read_bytes()
        if hashlib.sha256(data).hexdigest()!=asset['sha256']:raise ValueError('Input retarget bank changed')
        events=[t['events'] for t in detail['tracks'] if t['body_index'] is not None and t['events']];duration=max(e['duration'] for e in events);loop=events[0]['loop']
        original=play_tracks(source,detail,old,detail['table_head'],duration);current=play_tracks(data,detail,new,asset['table_head'],duration)
        rows=[];targets=[];deltas=[];singular=[]
        for frame in range(duration+1):
            old_pose={j:{k:v[k][frame] for k in CHANNELS} for j,v in original.items()};new_pose={j:{k:v[k][frame] for k in CHANNELS} for j,v in current.items()}
            prefix=JA.matrix(old_pose[2]) if 2 in old_pose else np.eye(4)
            expected=min(heights(before_cloud,world(old,old_pose,prefix),1));actual=min(heights(after_cloud,world(new,new_pose,prefix),1));delta=expected-actual
            row=dict(new_pose[4])
            if abs(float(np.linalg.det(prefix[:3,:3])))<1e-8:
                if max(float(np.linalg.norm(prefix[:3,:3],axis=0).max()),abs(delta))>1e-6:raise ValueError('Partially flattened hidden prefix cannot preserve contact by simple model translation')
                local=np.zeros(3);singular.append(frame)
            else:local=np.linalg.solve(prefix[:3,:3],np.array([0,delta,0]))
            for axis,amount in zip(('tx','ty','tz'),local):row[axis]+=float(amount)
            rows.append(row);targets.append(expected);deltas.append(delta)
        result,updated=append_root(data,detail,asset,rows,loop,new)
        replay=play_tracks(result,detail,new,updated['table_head'],duration);worst=0;before_range=[];after_range=[]
        for frame in range(duration+1):
            pose={j:{k:v[k][frame] for k in CHANNELS} for j,v in replay.items()};prefix=JA.matrix(pose[2]) if 2 in pose else np.eye(4)
            actual=min(heights(after_cloud,world(new,pose,prefix),1));worst=max(worst,abs(actual-targets[frame]));after_range.append(actual);before_range.append(targets[frame]-deltas[frame])
            if any(abs(replay[4][k][frame]-current[4][k][frame])>2e-4 for k in ('rx','ry','rz','sx','sy','sz')):raise ValueError('Contact compensation changed model-root angular/scale track')
        if worst>.5:raise ValueError('Actual corrected native foot trajectory exceeds packing tolerance: '+name+' '+str(worst))
        proof[name]=dict(frames=duration+1,source_donor_foot_range_native=[min(targets),max(targets)],
            classic_before_range_native=[min(before_range),max(before_range)],classic_after_range_native=[min(after_range),max(after_range)],
            model_world_y_offset_range_native=[min(deltas),max(deltas)],maximum_actual_native_trajectory_error=worst,
            hidden_zero_scale_frames=singular,all_nonroot_body_and_hidden_tracks_carried_byte_exact=True)
        assets[name]=updated;(a.output_dir/'animations'/f'{name}.bin').write_bytes(result)
    out=copy.deepcopy(report);out.update(schema='drmundo-complete-native-retarget-contact-v2',assets=assets,contact_correction=proof,
        model_root_translation_only=True,source_hidden_transn_physics_byte_exact=True,source_donor_boot_trajectory_preserved=True,
        air_roll_menu_entry_not_floor_clamped=True,source_v1_bank_report_sha256=hashlib.sha256((a.bank/'retarget-report.json').read_bytes()).hexdigest())
    shutil.copyfile(a.bank/'inherited_bank.asm',a.output_dir/'inherited_bank.asm')
    (a.output_dir/'retarget-report.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(dict(assets=len(assets),bytes=sum(a['bytes'] for a in assets.values()),maximum_asset_bytes=max(a['bytes'] for a in assets.values()),
        maximum_trajectory_error_native=max(p['maximum_actual_native_trajectory_error'] for p in proof.values()),installed=False)))


if __name__=='__main__':main()
