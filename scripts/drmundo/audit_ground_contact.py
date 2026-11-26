"""Compare actual classic/modern boot heights in known grounded native poses."""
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
import figatree as FT
import jointanim as JA
import shieldpose as SP
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.retarget_inherited_bank import values,CHANNELS

STATES={'WALK':0xd,'RUN':0x10,'RUN_BRAKE':0x11,'CROUCH':0x1c,'CROUCH_IDLE':0x1d,'CROUCH_END':0x1e,
    'JAB1':0xbe,'FTILT':0xc3,'DTILT':0xc9,'SHIELD_ON':0x98}


def foot_cloud(package,profile):
    model=(package/'character.bin').read_bytes();out={}
    for joint in (23,28):
        field=profile['descriptor']['high_offset']+(joint-4)*44+4;display=target(model,field);cache=[];points=set()
        for address in range(display,len(model)-7,8):
            first=struct.unpack_from('>I',model,address)[0];op=first>>24
            if op==1:
                count=first>>12&255;start=target(model,address+4);cache=[struct.unpack_from('>hhh',model,start+i*16) for i in range(count)]
            elif op==5:points.update(cache[(first>>s&255)//2] for s in (16,8,0))
            elif op==6:
                second=struct.unpack_from('>I',model,address+4)[0]
                points.update(cache[(word>>s&255)//2] for word in (first,second) for s in (16,8,0))
            elif op==0xdf:break
        if not points:raise ValueError('Native reference foot has no geometry')
        out[joint]=np.asarray(sorted(points),dtype=float)
    return out


def world(profile,poses,prefix=None):
    result={};prefix=np.eye(4) if prefix is None else prefix
    for joint in profile['joints']:
        m=JA.matrix(poses.get(joint['engine_id'],values(joint['bind_local'])))
        result[joint['engine_id']]=(prefix if joint['parent'] is None else result[profile['joints'][joint['parent']]['engine_id']])@m
    return result


def heights(cloud,matrices,scale):
    return [float((points@matrices[j][:3,:3].T+matrices[j][:3,3])[:,1].min()*scale) for j,points in cloud.items()]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','profile','old-package','inventory-dir','bank','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--donor',type=Path,default=ROOT/'artifacts/drmundo/exports/20261126-150134-859941/donor')
    a=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease')
    new=json.loads(a.profile.read_text());old=json.loads((a.old_package/'profile.json').read_text());inventory=json.loads((a.inventory_dir/'inventory.json').read_text());bank=json.loads((a.bank/'retarget-report.json').read_text())
    raw=(ROOT/'smashremix/roms/original.z64').read_bytes();table=SSBtbl.fromROM(N64(raw));routes={r['index']:r for r in inventory['routes'] if r['kind']=='motion'}
    new_cloud=foot_cloud(a.stage,new);old_cloud=foot_cloud(a.old_package,old);donor_cloud=foot_cloud(a.donor,old);size=struct.unpack_from('>f',(a.stage/'main.bin').read_bytes(),new['engine']['attribute_offset'])[0]
    by_resource={v['resource']:(k,v) for k,v in inventory['variants'].items()};records=[];summary={}
    def record(label,frame,old_world,new_world,transn_y=0):
        before=heights(old_cloud,old_world,size);after=heights(new_cloud,new_world,size);donor=heights(donor_cloud,old_world,size)
        records.append(dict(clip=label,frame=frame,modern_feet_y_native=before,classic_feet_y_native=after,
            modern_lowest_y_native=min(before),classic_lowest_y_native=min(after),delta_native=min(after)-min(before),
            original_donor_feet_y_native=donor,original_donor_lowest_y_native=min(donor),classic_minus_donor_native=min(after)-min(donor),
            carried_transn_y_native=transn_y,ground_stage_y_native=0))
    for name,action in STATES.items():
        param=struct.unpack_from('>H',raw,0xa45d8+action*20)[0]>>6;route=routes.get(param)
        if route is None or not route['valid_animation'] or route['flags']&2:continue
        key,detail=by_resource[route['resource']];asset=bank['assets'][f'NATIVE_{route["resource"]:04X}'];source=(a.inventory_dir/'source'/f'{route["resource"]:04X}.bin').read_bytes();data=(a.bank/'animations'/f'NATIVE_{route["resource"]:04X}.bin').read_bytes()
        duration=max(t['events']['duration'] for t in detail['tracks'] if t['body_index'] is not None and t['events']);old_tracks={};new_tracks={}
        for source_data,profile,head,tracks in ((source,old,detail['table_head'],old_tracks),(data,new,asset['table_head'],new_tracks)):
            pointers={f:target(source_data,f) for f in chain(source_data,head)}
            for t in detail['tracks']:
                joint=t['engine_joint'];script=pointers.get(t['slot']*4)
                if script is None:continue
                rest=values(profile['joints'][joint-4]['bind_local']) if 4<=joint<30 else dict(zip(CHANNELS,(0,0,0,0,0,0,1,1,1)))
                tracks[joint]=FT.play(source_data,pointers,script,rest,anim_joint=bool(detail['flags']&8),max_frames=duration)['samples']
        for frame in range(duration+1):
            matrices=[]
            for profile,tracks in ((old,old_tracks),(new,new_tracks)):
                poses={j:{k:v[k][frame] for k in CHANNELS} for j,v in tracks.items()};prefix=JA.matrix(poses[2]) if 2 in poses else np.eye(4)
                matrices.append(world(profile,poses,prefix))
            transn=old_tracks.get(1);record(name,frame,*matrices,transn_y=transn['ty'][frame] if transn else 0)
    for name in ('IDLE','BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR'):
        before=decode_tracks((a.old_package/'animations'/f'{name}.bin').read_bytes(),26)
        after=decode_tracks((a.stage/'animations'/f'{name}.bin').read_bytes(),26)
        if before[0].duration!=after[0].duration:raise ValueError('Owned source timing changed')
        for frame in range(before[0].duration+1):
            matrices=[]
            for profile,tracks in ((old,before),(new,after)):
                poses={j['engine_id']:dict(zip(CHANNELS,unpack_pose(tracks[j['index']].sample(frame)))) for j in profile['joints']}
                matrices.append(world(profile,poses))
            record('OWNED_'+name,frame,*matrices)
    # Actual original and retargeted guard-sector matrices, including hidden
    # XRotN. TransN is absent from this native shield tree.
    old_f=MF.load(a.old_package/'main.bin',a.old_package/'character.bin',main_int_head=old['donor']['main']['table_head'],main_ext_head=old['donor']['main']['resource_head'],char_int_head=old['donor']['character']['table_head'])
    new_f=MF.load(a.stage/'main.bin',a.stage/'character.bin',main_int_head=new['donor']['main']['table_head'],main_ext_head=new['donor']['main']['resource_head'],char_int_head=new['donor']['character']['table_head'])
    old_guard=SP.load(old_f,bytes(table[0x14e].extract('data')),table[0x14e].tbl);shield=json.loads((a.stage/'shield-retarget.json').read_text());new_guard=SP.load(new_f,(a.stage/'shield_pose.bin').read_bytes(),shield['table_head'])
    for sector in range(8):
        for frame in (0,22,44):
            matrices=[]
            for profile,guard in ((old,old_guard),(new,new_guard)):
                poses={j:{k:guard['poses'][sector][i][frame][t] for k,t in zip(CHANNELS,(0,1,2,4,5,6,7,8,9))} for i,j in enumerate(guard['order'])}
                matrices.append(world(profile,poses,JA.matrix(poses[2])))
            record(f'SHIELD_SECTOR_{sector}',frame,*matrices)
    for name in sorted({r['clip'] for r in records}):
        rows=[r for r in records if r['clip']==name];summary[name]=dict(frames=len(rows),
            modern_lowest_range=[min(r['modern_lowest_y_native'] for r in rows),max(r['modern_lowest_y_native'] for r in rows)],
            original_donor_lowest_range=[min(r['original_donor_lowest_y_native'] for r in rows),max(r['original_donor_lowest_y_native'] for r in rows)],
            classic_lowest_range=[min(r['classic_lowest_y_native'] for r in rows),max(r['classic_lowest_y_native'] for r in rows)],
            delta_range=[min(r['delta_native'] for r in rows),max(r['delta_native'] for r in rows)],
            transn_y_range=[min(r['carried_transn_y_native'] for r in rows),max(r['carried_transn_y_native'] for r in rows)])
    result=dict(schema='drmundo-ground-contact-comparison-v1',profile_sha256=hashlib.sha256(a.profile.read_bytes()).hexdigest(),
        old_model_sha256=hashlib.sha256((a.old_package/'character.bin').read_bytes()).hexdigest(),default_topn_scale=size,
        summary=summary,records=records,transn_contract='ftMainSetStatus removes TransN from body ancestry after assigning tracks (ftmain.c4712+); ground physics consumes only TransN x/z deltas (ftPhysicsApplyGroundVelTransN). Its carried Y is reported, not double-applied to grounded boot height.',
        air_roll_entry_not_floor_clamped=True,installed=False,live_gameplay_verified=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(summary))


if __name__=='__main__':main()
