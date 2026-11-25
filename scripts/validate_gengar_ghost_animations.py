"""Offline pose/event audit of every installed Gengar animation binding.

The independent engine interpreter checks actual encoded resources. This is
not an emulator acceptance gate: it checks bounded transforms, explicit resets,
event landmarks, retained native attachments/root motion, and matching manifests.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.build_gengar_ghost_animations import (ANIMATIONS,SOURCES,PACKAGE,VISIBLE,HELPERS,
    installed_bindings,source_flags,split_source,sampled_source,moveset_events,moveset_records,pose_for_frame)
from scripts.gengar_action_contract import FT,directory,model_slots,runtime_order,validate_directory
from scripts.gengar_figatree_runtime import decode_tracks,simulate
from scripts.gengar_runtime_layout import CHARACTER,BIND_LOCAL,SUPPORTED_ROTATION_RANGES
from scripts.repair_gengar_special_attachments import BODY_ANCHOR
from scripts.gengar_ghost_motion import CONSTRAINED_FAMILIES
from scripts.gengar_lick import TONGUE_SCALE_MIN,TONGUE_SCALE_MAX


def check(condition,message):
    if not condition: raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def audit(bank=ANIMATIONS):
    book=json.loads((PACKAGE/'ghost-pose-book.json').read_text())
    ledger=json.loads((PACKAGE/'animation-coverage.json').read_text())
    preserved=json.loads((SOURCES/'manifest.json').read_text())
    art=json.loads((PACKAGE/'assets/animation-direction-sources.json').read_text())
    rows=installed_bindings();character=CHARACTER.read_bytes()
    check(ledger['binding_count']==len(rows),'stale coverage binding count')
    for installed,covered in zip(rows,ledger['bindings']):
        check(all(covered.get(key)==value for key,value in installed.items()),f"stale coverage row: {installed['state']}")
    for stem,entry in preserved['files'].items():
        check(sha((SOURCES/f'{stem}.bin').read_bytes())==entry['sha256'],f'preserved source changed: {stem}')
    check({r['animation'] for r in rows if r['animation']}==set(book['clips']),'pose book does not cover installed bindings')
    reports={};event_count=0
    for stem,entry in book['clips'].items():
        data=(bank/f'{stem}.bin').read_bytes();flags=entry['flags'];duration=entry['duration']
        check(sha(data)==entry['sha256'],f'stale binary provenance: {stem}')
        validate_directory(data,flags)
        check(flags&1,f'{stem} lacks animation-lock/reset flag')
        check(all(runtime_order(r['flags'])==runtime_order(flags) and r['flags']&1
                  for r in rows if r['animation']==stem),f'{stem} installed flags no longer match its part tree')
        if entry['family']=='entry':
            check(flags==1 and duration==120,f'{stem} must finish within protected fixed-position entry')
        track_map=decode_tracks(data,flags,character)
        check(set(track_map)==set(range(32)),f'{stem} missing model reset tracks')
        check(all(len(track_map[j])==duration+1 for j in VISIBLE),f'{stem} visible track duration mismatch')
        keys=[(p['frame'],p['pose']) for p in entry['key_poses']]
        errors=[]
        for joint in VISIBLE:
            for frame,row in enumerate(track_map[joint]):
                for axis,name in enumerate(('x','y','z')):
                    delta=math.degrees(row[axis]/512-BIND_LOCAL[joint][axis+3])
                    low,high=SUPPORTED_ROTATION_RANGES[joint][name]
                    check(low-.12<=delta<=high+.12,f'{stem}/{joint} frame{frame} exceeds qualified rotation range')
                check(all(math.isfinite(v) for v in row),f'{stem} nonfinite transform')
                if joint==15:
                    check(len(row)==9,f'{stem} lacks explicit tongue scale reset')
                    check(all(abs(row[3+a]/4-BIND_LOCAL[15][a])<=.126 for a in range(3)),f'{stem} tongue pivot moved')
                    target_range=(TONGUE_SCALE_MIN,TONGUE_SCALE_MAX) if entry['family']=='lick' else (1,1)
                    check(row[6:8]==(4096,4096),f'{stem} tongue width/thickness changed')
                    check(target_range[0]-.0002<=row[8]/4096<=target_range[1]+.0002,f'{stem} tongue stretch outside move contract')
                elif joint!=1:check(len(row)==3,f'{stem}/{joint} unexpected translation/scale on rigid limb')
        check(all(all(abs(row[a]/512-BIND_LOCAL[2][a+3])<.001 for a in range(3)) for row in track_map[2]),f'{stem} chest reset lost')
        if stem not in ('ATTACK_AIR_F','DSPG','DSPA'):
            check(all(all(abs(row[a]/512-BIND_LOCAL[15][a+3])<.001 for a in range(3)) for row in track_map[15]),f'{stem} inherited tongue orientation')
        source_stem='HOVER_JUMP' if stem.startswith('FLIGHT_LIFT_') else stem
        source=(SOURCES/f'{source_stem}.bin').read_bytes();source_flag=source_flags(stem,source)
        original=split_source(source,source_flag);current=split_source(data,flags)
        for engine_joint in runtime_order(flags):
            if engine_joint<4 and engine_joint in original:
                check(current[engine_joint]==original[engine_joint],f'{stem} native structural motion changed')
        for joint in entry['preserved_helper_joints']:
            check(current[joint+4]==original[joint+4],f'{stem} helper{joint} stream changed')
        if entry['family'] in CONSTRAINED_FAMILIES and 4 in original:
            check(current[4]==original[4],f'{stem} constrained root translation changed')
        if entry['loop']:
            for joint in VISIBLE:
                check(max(abs(a-b) for a,b in zip(track_map[joint][0],track_map[joint][-1]))<=1,f'{stem}/{joint} loop seam')
        # Compare actual packed strike/gesture poses to authored landmarks. A
        # bytewise copied helper does not prove the new visual pose is correct.
        if entry['family'] not in CONSTRAINED_FAMILIES:
            landmark_frames={0,duration,*entry['attack_events'],*(round(t) for t,_ in keys)}
            for frame in sorted(t for t in landmark_frames if 0<=t<=duration):
                p=pose_for_frame(stem,entry['family'],keys,frame,duration,art)
                targets={1:p['body'],15:p['tongue']}
                for ids,channel in (((3,4,5),'right'),((11,12,13),'left')):
                    targets.update({j:(0,0,v) for j,v in zip(ids,p[channel])})
                targets.update({j:(v,0,0) for j,v in zip((19,20,21,25,26,27),p['legs'])})
                for joint,delta in targets.items():
                    row=track_map[joint][frame]
                    error=max(abs(row[a]/512-BIND_LOCAL[joint][a+3]-math.radians(delta[a])) for a in range(3))
                    check(error<=.0011,f'{stem} pose landmark mismatch at{frame} joint{joint}: {error}')
                    errors.append(error)
                check(max(abs(track_map[15][frame][6+a]/4096-p['tongue_scale'][a]) for a in range(3))<=.00013,
                      f'{stem} tongue scale landmark mismatch at{frame}')
        # Audit donor streams and the explicit package-owned Lick stream. Each
        # hitbox creation/reuse time against the exported pose duration and pose
        # matrices, retaining geometry-free native helper tracks byte-for-byte.
        events=sorted(set(t for r in rows if r['animation']==stem for t in moveset_events(r['moveset'])))
        check(events==entry['attack_events'],f'{stem} stale moveset timing evidence')
        check(all(t<=duration for t in events),f'{stem} ends before hitbox events')
        records=[event|dict(moveset=r['moveset']) for r in rows if r['animation']==stem for event in moveset_records(r['moveset'])]
        actual={json.dumps(event,sort_keys=True) for event in records}
        check(actual=={json.dumps(event,sort_keys=True) for event in entry['gameplay_event_records']},f'{stem} stale event-bone evidence')
        for source_path,source_sha in entry['moveset_source_sha256'].items():
            check(sha((ROOT/source_path).read_bytes())==source_sha,f'{stem} moveset bytes changed')
        for event in records:
            if 'engine_joint' in event:
                joint=event['engine_joint']
                check(0<=joint<=36,f'{stem} hitbox addresses missing engine joint{joint}')
                check(joint<36 or 36 in runtime_order(flags),f'{stem} event requires missing auxiliary joint')
        event_poses=[]
        for frame in events:
            world=simulate(data,character,frame,flags)['world']
            check(all(math.isfinite(value) for matrix in world for row in matrix for value in row),f'{stem} invalid event world pose')
            event_bones=sorted({event['engine_joint'] for event in records if event['frame']==frame and 'engine_joint' in event})
            event_poses.append(dict(frame=frame,engine_event_bones=event_bones,
                                    model_event_bone_positions={str(joint):[world[joint-4][a][3] for a in range(3)] for joint in event_bones if 4<=joint<36},
                                    body_world=[world[1][a][3] for a in range(3)],
                                    right_hand_tip=[world[6][a][3] for a in range(3)],left_hand_tip=[world[14][a][3] for a in range(3)]))
        if stem.startswith('NSP'):
            pointers,links=directory(data);slot=runtime_order(flags).index(36)
            auxiliary=FT.play(data,links,pointers[slot],dict(rx=0,ry=0,rz=0,tx=0,ty=0,tz=0,sx=1,sy=1,sz=1),max_frames=duration)['samples']
            for frame in range(duration+1):
                body=simulate(data,character,frame,flags)['local'][1]
                for a,name in enumerate(('tx','ty','tz')):
                    expected=body[a][3]+sum(body[a][b]*BODY_ANCHOR[b] for b in range(3))
                    check(abs(expected-auxiliary[name][frame])<=.126,f'{stem} charge/projectile attachment behind body')
        reports[stem]=dict(status='passed',sha256=sha(data),duration=duration,
                          explicit_model_tracks=32,retained_helper_tracks=len(entry['preserved_helper_joints']),
                          authored_landmark_max_radian_error=max(errors,default=0),event_poses=event_poses,
                          gameplay_acceptance='pending; emulator not used')
        event_count+=len(events)
    lift_hashes={reports[f'FLIGHT_LIFT_{i}']['sha256'] for i in range(1,6)}
    check(len(lift_hashes)==5,'flight lift poses are not distinct')
    for i in range(1,6):check(runtime_order(book['clips'][f'FLIGHT_LIFT_{i}']['flags'])==tuple(range(4,36)),'flight lift contains TransN')
    return dict(schema='gengar-offline-animation-validation-v1',status='passed',clip_count=len(reports),
                binding_count=len(rows),event_landmarks_checked=event_count,clips=reports,
                gameplay_acceptance='pending; emulator deliberately not used',
                limitations=['Finite event poses and preserved helper streams do not prove in-game hitbox/silhouette alignment.',
                             'Representative renders are separate evidence; gameplay feel and all state transitions need later acceptance.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bank',type=Path,default=ANIMATIONS)
    parser.add_argument('--output',type=Path,default=PACKAGE/'animation-validation.json')
    args=parser.parse_args();result=audit(args.bank)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    path=PACKAGE/'animation-coverage.json';ledger=json.loads(path.read_text())
    for row in ledger['bindings']:
        if row['animation']:row['offline']='passed'
    ledger['offline_validation']='animation-validation.json';ledger['all_offline_validated']=True
    path.write_text(json.dumps(ledger,indent=2)+'\n')
    print(f"Offline animation validation passed: {result['clip_count']} clips, {result['binding_count']} bindings, {result['event_landmarks_checked']} event poses. Gameplay pending.")


if __name__=='__main__':main()
