"""Derive eleven native hurtboxes from actual source body and full packed bank.

Preserves original box order/joint/placement/grabbability. Child hands and boots
are measured in the assigned forearm/shin space at every integer native tick.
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
import figatree as FT
import jointanim as JA
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.retarget_inherited_bank import values,CHANNELS

GROUPS={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('native-cloud','inventory-dir','bank','profile','stage','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease')
    if a.output_dir.exists() or not a.output_dir.resolve().is_relative_to((ROOT/'artifacts/drmundo').resolve()):raise ValueError('Fresh ignored coverage stage required')
    cloud=json.loads(a.native_cloud.read_text());p=json.loads(a.profile.read_text());manifest=json.loads((a.stage/'source-manifest.json').read_text())
    bank=json.loads((a.bank/'retarget-report.json').read_text());inventory=json.loads((a.inventory_dir/'inventory.json').read_text())
    sha=hashlib.sha256(a.profile.read_bytes()).hexdigest()
    if any(h!=sha for h in (cloud['profile_sha256'],manifest['profile_sha256'],bank['profile_sha256'])):raise ValueError('Coverage/profile/bank mismatch')
    if cloud['native_model_sha256']!=manifest['character_sha256']:raise ValueError('Coverage geometry differs from export')
    bodies={int(k):np.asarray(v,dtype=float) for k,v in cloud['clouds'].items()}
    if set(bodies)!=set(j for group in GROUPS.values() for j in group):raise ValueError('Actual native body joint is omitted or unexpectedly added')
    joints={j['engine_id']:j for j in p['joints']};parent={j['engine_id']:None if j['parent'] is None else p['joints'][j['parent']]['engine_id'] for j in p['joints']}
    paths={};needed=set();low={};high={}
    for hurt,members in GROUPS.items():
        points=bodies[hurt];low[hurt]=points.min(axis=0);high[hurt]=points.max(axis=0)
        for child in members:
            if child==hurt:continue
            path=[];cur=child
            while cur!=hurt:
                if cur is None:raise ValueError('Body child not descended from its native hurtbox joint')
                path.insert(0,cur);needed.add(cur);cur=parent[cur]
            paths[child]=(hurt,path)
    samples=0;clips=[];worst_attachment_error=0
    def measure(playback,duration,label):
        nonlocal samples,worst_attachment_error
        for frame in range(duration+1):
            samples+=1
            for child,(hurt,path) in paths.items():
                mat=np.eye(4)
                for joint in path:
                    seq=playback[joint];mat=mat@JA.matrix({k:seq[k][frame] for k in CHANNELS})
                points=bodies[child]@mat[:3,:3].T+mat[:3,3]
                low[hurt]=np.minimum(low[hurt],points.min(axis=0));high[hurt]=np.maximum(high[hurt],points.max(axis=0))
        clips.append(dict(name=label,ticks=duration+1))
    for stem,asset in bank['assets'].items():
        detail=inventory['variants'][asset['source_variant']];data=(a.bank/'animations'/f'{stem}.bin').read_bytes()
        if hashlib.sha256(data).hexdigest()!=asset['sha256']:raise ValueError('Retarget bank changed')
        pointers={f:target(data,f) for f in chain(data,asset['table_head'])};tracks={t['engine_joint']:t for t in detail['tracks']}
        duration=max(t['events']['duration'] for t in detail['tracks'] if t['body_index'] is not None and t['events']);playback={}
        for joint in needed:
            rest=values(joints[joint]['bind_local']);track=tracks.get(joint);script=pointers.get(track['slot']*4) if track else None
            playback[joint]=FT.play(data,pointers,script,rest,anim_joint=bool(detail['flags']&8),max_frames=duration)['samples'] if script is not None else {k:[rest[k]]*(duration+1) for k in CHANNELS}
        measure(playback,duration,stem)
    for name in ('IDLE','BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR'):
        tracks=decode_tracks((a.stage/'animations'/f'{name}.bin').read_bytes(),26);duration=tracks[0].duration;playback={}
        for joint in needed:
            rows=[unpack_pose(tracks[joint-4].sample(f)) for f in range(duration+1)]
            playback[joint]={k:[r[i] for r in rows] for i,k in enumerate(CHANNELS)}
        measure(playback,duration,'OWNED_'+name)
    original=(a.stage/'main.bin').read_bytes();patched=bytearray(original);attrs=p['engine']['attribute_offset'];boxes=[];padding=2.0
    for index in range(11):
        field=attrs+0x104+index*36;bone,placement,grabbable,*before=struct.unpack_from('>3i6f',original,field)
        if bone not in GROUPS:raise ValueError('Unexpected original native hurtbox contract')
        minimum=low[bone]-padding;maximum=high[bone]+padding;center=(minimum+maximum)/2;size=maximum-minimum
        struct.pack_into('>6f',patched,field+12,*center,*size)
        boxes.append(dict(index=index,engine_joint=bone,placement=placement,grabbable=grabbable,
            source_body_joints=GROUPS[bone],offset=center.tolist(),full_width=size.tolist(),
            native_runtime_halves_size=True,previous_offset=before[:3],previous_full_width=before[3:],
            minimum=minimum.tolist(),maximum=maximum.tolist()))
    allowed=set(i for n in range(11) for i in range(attrs+0x104+n*36+12,attrs+0x104+(n+1)*36))
    changed={i for i,(x,y) in enumerate(zip(original,patched)) if x!=y}
    if not changed<=allowed:raise ValueError('Coverage patch changed other native data')
    a.output_dir.mkdir(parents=True);(a.output_dir/'main.bin').write_bytes(patched)
    report=dict(schema='drmundo-actual-native-body-coverage-v1',profile_sha256=sha,source_model_sha256=cloud['native_model_sha256'],
        original_main_sha256=hashlib.sha256(original).hexdigest(),main_sha256=hashlib.sha256(patched).hexdigest(),
        boxes=boxes,clips=clips,bank_assets=len(bank['assets']),integer_pose_samples=samples,quantization_padding_native=padding,
        coverage_contract='All actual native source body vertices; child hands/boots across159 inherited and5 owned clips at every integer tick; cleaver explicitly excluded',
        original_hurtbox_order_ids_placement_and_grabbable_preserved=True,body_mesh_and_actions_untouched=True,
        native_attachment_ids=p['attachments'],attachment_contract='Original native IDs and hierarchy retained; item_light17 remains right-hand descendant and item_heavy29 root attachment',
        inherited_generic_melee_hitboxes_and_ecb_remain_donor=True,installed=False,live_gameplay_verified=False)
    (a.output_dir/'body-coverage.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(boxes=len(boxes),clips=len(clips),poses=samples,maximum_full_width=max(max(b['full_width']) for b in boxes),output=str(a.output_dir))))


if __name__=='__main__':main()
