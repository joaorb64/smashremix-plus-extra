"""Retarget the fully inventoried native bank into an ignored matched stage.

Only native body TRS tracks change. Original hidden/control blobs, flags,
durations, loops, parameter commands and all action callbacks stay native.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import model_files as MF
import figatree as FT
import jointanim as JA
from scripts.blitz_humanoid.animation import encode_track,pack_pose
from scripts.blitz_humanoid.profile import chain,target

CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def values(bind):return dict(zip(CHANNELS,(*bind['rotation_radians'],*bind['translation'],*bind['scale'])))


def transport(old,new,pose,previous=None):
    before=values(old['bind_local']);after=values(new['bind_local'])
    rotation=MF.rot_zyx(after['rx'],after['ry'],after['rz'])@MF.rot_zyx(before['rx'],before['ry'],before['rz']).T@MF.rot_zyx(pose['rx'],pose['ry'],pose['rz'])
    length=math.sqrt(sum(before[k]**2 for k in ('tx','ty','tz')))
    factor=math.sqrt(sum(after[k]**2 for k in ('tx','ty','tz')))/length if length>1e-6 else 1
    matrix=np.eye(4);matrix[:3,:3]=rotation*np.asarray([pose[k] for k in ('sx','sy','sz')])
    matrix[:3,3]=[after[k]+(pose[k]-before[k])*factor for k in ('tx','ty','tz')]
    return JA.decompose(matrix,previous)


def encode16(rows,loop):
    # Keep continuous Euler branches through the final interval; resetting to
    # the first pose happens at Loop, not by a spurious360-degree reverse line.
    data=encode_track([pack_pose([row[k] for k in CHANNELS]) for row in rows],loop=False)
    if not loop:return data,[]
    cursor=0
    while True:
        start=cursor;word=struct.unpack_from('>H',data,cursor)[0];cursor+=2
        op,flags,toggle=word>>11,word>>1&1023,word&1
        if op==0:break
        if toggle:cursor+=2
        if op in (2,3,6,7,8,9,10):cursor+=flags.bit_count()*2
        elif op in (4,5):cursor+=flags.bit_count()*4
    displacement=-(start+2)
    if displacement< -32768:raise ValueError('Retargeted native16 track exceeds original relative-loop range')
    result=data[:start]+struct.pack('>Hh',13<<11,displacement)
    return result+bytes(-len(result)%4),[]


def normalized_blob(data,pointers):
    result=bytearray(data)
    for field in pointers:result[field:field+4]=bytes(4)
    return bytes(result)


def build_variant(data,detail,old,new):
    pointers={int(k):v for k,v in detail['internal_pointer_fields'].items()};count=len(detail['runtime_order'])
    out=bytearray(count*4);destinations={};payloads={};expected={};maximum=0
    def pointer(field,destination):
        if field in destinations:raise ValueError('Duplicate retarget pointer field')
        destinations[field]=destination
    def append_script(script,links):
        key=(script,tuple(links))
        if key in payloads:return payloads[key]
        offset=len(out);out.extend(script);out.extend(bytes(-len(out)%4));payloads[key]=offset
        for field,destination in links:pointer(offset+field,offset+destination)
        return offset
    inherited=[]
    for track in detail['tracks']:
        slot=track['slot'];body=track['body_index'];source=track['source_pointer'];event=track['events']
        if source is None:continue
        if body is None:
            inherited.append((slot,source));continue
        if event['flags_events'] or event['paths']:raise ValueError('Body controls/paths require preservation before retarget')
        if event['loop'] and event['loop_start']!=0:raise ValueError('Nonzero native body loop intro requires explicit retarget')
        old_rest=values(old['joints'][body]['bind_local']);frames=event['duration'];loop=event['loop']
        playback=FT.play(data,pointers,source,old_rest,anim_joint=bool(detail['flags']&8),max_frames=frames)
        if playback['frames']!=frames or playback['loop']!=loop:raise ValueError('Source event duration/loop differs from independent playback')
        rows=[];previous=None
        for frame in range(frames+1):
            original={k:playback['samples'][k][frame] for k in CHANNELS}
            row=transport(old['joints'][body],new['joints'][body],original,previous);rows.append(row);previous=row
        if detail['flags']&8:
            anim=dict(frames=frames,loop=loop,loop_start=0,samples={k:[r[k] for r in rows] for k in CHANNELS})
            script,links,_=JA.build(anim,values(new['joints'][body]['bind_local']),keep_tracks=CHANNELS)
        else:script,links=encode16(rows,loop)
        if script is None:raise ValueError('A source-animated body track disappeared')
        offset=append_script(script,links);pointer(slot*4,offset);expected[slot]=(rows,frames,loop)
    blob_start=len(out);out.extend(data);out.extend(bytes(-len(out)%4))
    for field,destination in pointers.items():pointer(blob_start+field,blob_start+destination)
    for slot,source in inherited:pointer(slot*4,blob_start+source)
    fields=sorted(destinations)
    if not fields or len(out)>=0x3fffc:raise ValueError('Retargeted animation exceeds native resource size')
    for i,field in enumerate(fields):
        following=fields[i+1] if i+1<len(fields) else 0x3fffc
        if field%4 or destinations[field]%4:raise ValueError('Unaligned native retarget relocation')
        struct.pack_into('>HH',out,field,following//4,destinations[field]//4)
    result=bytes(out)
    if chain(result,fields[0])!=fields:raise ValueError('Retargeted relocation chain does not cover every pointer')
    for field,destination in pointers.items():
        if target(result,blob_start+field)!=blob_start+destination:raise ValueError('Carried source blob pointer changed meaning')
    if normalized_blob(result[blob_start:blob_start+len(data)],pointers)!=normalized_blob(data,pointers):
        raise ValueError('Original hidden/control blob bytes changed outside relocation fields')
    links={field:target(result,field) for field in fields};errors=dict(rotation_matrix=0,translation=0,scale=0)
    for slot,(rows,frames,loop) in expected.items():
        body=detail['tracks'][slot]['body_index'];rest=values(new['joints'][body]['bind_local'])
        playback=FT.play(result,links,target(result,slot*4),rest,anim_joint=bool(detail['flags']&8),max_frames=frames)
        if playback['frames']!=frames or playback['loop']!=loop:raise ValueError('Retargeted duration/loop changed')
        for frame,row in enumerate(rows):
            actual={k:playback['samples'][k][frame] for k in CHANNELS}
            rot=float(np.abs(MF.rot_zyx(actual['rx'],actual['ry'],actual['rz'])-MF.rot_zyx(row['rx'],row['ry'],row['rz'])).max())
            errors['rotation_matrix']=max(errors['rotation_matrix'],rot)
            errors['translation']=max(errors['translation'],max(abs(actual[k]-row[k]) for k in ('tx','ty','tz')))
            errors['scale']=max(errors['scale'],max(abs(actual[k]-row[k]) for k in ('sx','sy','sz')))
    if errors['rotation_matrix']>.006 or errors['translation']>.13 or errors['scale']>.0003:
        raise ValueError('Actual native retarget playback exceeds integer/float packing bounds: '+str(errors))
    return result,dict(bytes=len(result),sha256=hashlib.sha256(result).hexdigest(),table_head=fields[0],resource_head=0x3fffc,
        source_blob_offset=blob_start,source_blob_bytes=len(data),hidden_tracks_carried=len(inherited),
        carried_source_blob_normalized_sha256=hashlib.sha256(normalized_blob(data,pointers)).hexdigest(),
        body_tracks_retargeted=len(expected),body_null_tracks_preserved=sum(t['body_index'] is not None and t['source_pointer'] is None for t in detail['tracks']),
        original_format_bits=detail['format_bits'],original_flags=detail['flags'],playback_errors=errors)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('inventory-dir','old-profile','profile','output-dir'):p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease for full-bank retarget')
    folder=args.output_dir.resolve()
    if not folder.is_relative_to((ROOT/'artifacts/drmundo').resolve()) or folder.exists():raise ValueError('Choose fresh ignored bank output')
    folder.mkdir(parents=True);(folder/'animations').mkdir();inventory=json.loads((args.inventory_dir/'inventory.json').read_text())
    old=json.loads(args.old_profile.read_text());new=json.loads(args.profile.read_text());check=copy.deepcopy(new)
    for a,b in zip(check['joints'],old['joints']):a['bind_local']=copy.deepcopy(b['bind_local'])
    if check!=old:raise ValueError('Native IDs/hierarchy/setup/attachments/helper ABI changed')
    assets={};resource_names={}
    for name,detail in inventory['variants'].items():
        resource=detail['resource'];source=args.inventory_dir/'source'/f'{resource:04X}.bin';data=source.read_bytes()
        if hashlib.sha256(data).hexdigest()!=detail['source_sha256']:raise ValueError('Staged native source differs from inventory')
        payload,report=build_variant(data,detail,old,new);stem=f'NATIVE_{resource:04X}'
        if resource in resource_names:raise ValueError('One source resource has multiple format/order variants; use distinct explicit stems')
        resource_names[resource]=stem;(folder/'animations'/f'{stem}.bin').write_bytes(payload);assets[stem]=dict(source_variant=name,**report)
    lines=['// Generated native motion/menu retarget: only animation IDs are replaced.','// Original commands, flags and callbacks remain byte-exact.','scope DrMundoInherited {']
    for route in inventory['routes']:
        if not route['valid_animation']:continue
        label='param_array_origin' if route['kind']=='motion' else 'menu_array_origin'
        lines.extend(('    pushvar origin, base',f'    origin {{Character.DRMUNDO_{label}}} + 0x{route["index"]*12:X}',
                      f'    dw File.DRMUNDO_ANIM_{resource_names[route["resource"]]}','    pullvar base, origin'))
    lines.append('}');(folder/'inherited_bank.asm').write_text('\n'.join(lines)+'\n')
    report=dict(schema='drmundo-complete-native-retarget-v1',inventory_sha256=hashlib.sha256((args.inventory_dir/'inventory.json').read_bytes()).hexdigest(),
        original_profile_sha256=hashlib.sha256(args.old_profile.read_bytes()).hexdigest(),profile_sha256=hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        assets=assets,routes=inventory['routes'],source_engine_abi_preserved=True,source_control_blobs_carried=True,
        source_callback_and_parameter_commands_untouched=True,menu_ram_base=0x80288a20,motion_ram_base=0x80084800,
        installed=False,live_gameplay_verified=False)
    (folder/'retarget-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(assets=len(assets),bytes=sum(a['bytes'] for a in assets.values()),
        native32_assets=sum(a['original_format_bits']==32 for a in assets.values()),output=str(folder))))


if __name__=='__main__':main()
