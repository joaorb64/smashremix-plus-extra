"""Prepare review poses from actual emitted complete-bank bytes, including menus."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import model_files as MF
import figatree as FT
import jointanim as JA
import shieldpose as SP
from scripts.drmundo.retarget_inherited_bank import values,CHANNELS
from scripts.blitz_humanoid.profile import chain,target

STATES={'WALK':('motion',0x0D),'RUN':('motion',0x10),'JUMP_F':('motion',0x16),'FALL':('motion',0x1A),
    'RUN_BRAKE':('motion',0x11),'CROUCH':('motion',0x1C),'CROUCH_IDLE':('motion',0x1D),'CROUCH_END':('motion',0x1E),
    'JUMP_SQUAT':('motion',0x14),'LANDING_LIGHT':('motion',0x1F),'LANDING_HEAVY':('motion',0x20),'DTILT':('motion',0xC9),
    'ROLL_F':('motion',0x9C),'SHIELD_ON':('motion',0x98),'HURT_HIGH':('motion',0x25),'JAB1':('motion',0xBE),
    'FTILT':('motion',0xC3),'FSMASH':('motion',0xCC),'GRAB':('motion',0xA6),'THROW_F':('motion',0xA9),
    'ITEM_THROW_F':('motion',0x6A),'MENU4_SELECTION':('menu',4),'MENU1_VICTORY':('menu',1),'MENU9_ENTRY':('menu',9),
    'HEAVY_ITEM_PICKUP':('motion',0x65),'HEAVY_ITEM_HOLD':('motion',0x66),'HEAVY_ITEM_THROW_F':('motion',0x7A),
    'NATIVE32_P199':('parameter',199)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('inventory-dir','retarget-dir','profile','old-profile','donor','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--sample-stride',type=int,help='Prepare full native sequences at this frame stride instead of four contacts')
    p.add_argument('--only-slots',help='Comma-separated subset of state labels')
    args=p.parse_args()
    if args.sample_stride is not None and args.sample_stride<1:raise ValueError('Positive native sample stride required')
    inventory=json.loads((args.inventory_dir/'inventory.json').read_text());retarget=json.loads((args.retarget_dir/'retarget-report.json').read_text())
    profile=json.loads(args.profile.read_text());old=json.loads(args.old_profile.read_text());rom=args.rom.read_bytes()
    if hashlib.sha256(args.profile.read_bytes()).hexdigest()!=retarget['profile_sha256']:raise ValueError('Packed review profile differs from bank')
    fighter=MF.load(args.donor/'main.bin',args.donor/'character.bin',main_int_head=old['donor']['main']['table_head'],
        main_ext_head=old['donor']['main']['resource_head'],char_int_head=old['donor']['character']['table_head'])
    routes={(r['kind'],r['index']):r for r in inventory['routes']};clips={};skipped={}
    for label,(kind,index) in STATES.items():
        if args.only_slots and label not in args.only_slots.split(','):continue
        if kind=='motion':
            parameter=struct.unpack_from('>H',rom,0xA45D8+index*20)[0]>>6
            route=routes.get(('motion',parameter))
        elif kind=='parameter':route=routes.get(('motion',index))
        else:route=routes.get(('menu',index))
        if route is None or not route['valid_animation']:
            skipped[label]='Native action has no animation parameter';continue
        stem=f'NATIVE_{route["resource"]:04X}';asset=retarget['assets'][stem];data=(args.retarget_dir/'animations'/f'{stem}.bin').read_bytes()
        detail=inventory['variants'][asset['source_variant']];pointers={f:target(data,f) for f in chain(data,asset['table_head'])}
        duration=max(t['events']['duration'] for t in detail['tracks'] if t['body_index'] is not None and t['events'])
        frames=sorted(set(range(0,duration+1,args.sample_stride))|{duration}) if args.sample_stride else sorted({round(duration*f/3) for f in range(4)})
        playback={}
        for track in detail['tracks']:
            joint=track['engine_joint'];script=pointers.get(track['slot']*4)
            if script is None:continue
            if joint==1:continue # Source TransN drives game physics, carried byte-exact rather than applied twice.
            rest=values(profile['joints'][joint-4]['bind_local']) if 4<=joint<30 else dict(zip(CHANNELS,(0,0,0,0,0,0,1,1,1)))
            playback[joint]=FT.play(data,pointers,script,rest,anim_joint=bool(detail['flags']&8),max_frames=duration)['samples']
        parents={child:parent for parent,children in SP.guard_tree(fighter,detail['flags']).items() for child in children}
        prefix=[];parent=parents.get(4)
        while parent not in (None,0):prefix.insert(0,parent);parent=parents.get(parent)
        samples=[]
        for frame in frames:
            local=[]
            for joint in profile['joints']:
                rest=values(joint['bind_local']);play=playback.get(joint['engine_id'])
                pose={k:play[k][min(frame,len(play[k])-1)] if play else rest[k] for k in CHANNELS}
                if joint['index']==0 and prefix:
                    matrix=np.eye(4)
                    for hidden in prefix:
                        play_hidden=playback.get(hidden)
                        if play_hidden:
                            matrix=matrix@JA.matrix({k:play_hidden[k][min(frame,len(play_hidden[k])-1)] for k in CHANNELS})
                    pose=JA.decompose(matrix@JA.matrix(pose))
                local.append([pose[k] for k in CHANNELS])
            samples.append(dict(frame=frame,local_trs=local))
        clips[label]=dict(route=route,source_variant=asset['source_variant'],packed_asset=stem,
            packed_sha256=hashlib.sha256(data).hexdigest(),native_frames=duration+1,flags=detail['flags'],samples=samples)
    result=dict(profile_sha256=retarget['profile_sha256'],retargeted=True,source='Actual emitted159-bank native bytes, including native32 and menu paths',
        bank_report_sha256=hashlib.sha256((args.retarget_dir/'retarget-report.json').read_bytes()).hexdigest(),
        gameplay_root_motion_not_rendered=True,body_hidden_rotation_prefix_applied=True,clips=clips,skipped=skipped)
    args.output=args.output.resolve();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(clips=len(clips),samples=sum(len(c['samples']) for c in clips.values()),output=str(args.output))))


if __name__=='__main__':main()
