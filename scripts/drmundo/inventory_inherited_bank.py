"""Stage the complete actual Falcon motion/menu bank before classic retarget.

No package installation. Resource routes, source formats, visibility events,
hidden tracks and interpolation paths are inventoried rather than flattened.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.profile import load_profile


def scan16(data,start):
    cursor=start;time=0;commands={};events=[];paths=[];counts=Counter()
    for _ in range(10000):
        commands[cursor]=time;word=struct.unpack_from('>H',data,cursor)[0];cursor+=2
        op,flags,toggle=word>>11,word>>1&1023,word&1;counts[op]+=1
        if op==0:return dict(duration=time,loop=False,loop_start=None,flags_events=events,paths=paths,opcodes=dict(counts))
        if op==13:
            displacement=struct.unpack_from('>h',data,cursor)[0];destination=cursor+displacement
            if destination not in commands:raise ValueError('Native16 loop target is not a visited command')
            return dict(duration=time,loop=True,loop_start=commands[destination],flags_events=events,paths=paths,opcodes=dict(counts))
        if op==12:
            displacement=struct.unpack_from('>h',data,cursor)[0];paths.append(dict(frame=time,offset=cursor+displacement));cursor+=2;continue
        if op not in range(1,15):raise ValueError('Unknown native16 body event')
        duration=struct.unpack_from('>H',data,cursor)[0] if toggle else 0;cursor+=2 if toggle else 0
        if op==14:events.append(dict(frame=time,flags=flags))
        if op in (2,3,6,7,8,9,10):cursor+=flags.bit_count()*2
        elif op in (4,5):cursor+=flags.bit_count()*4
        if op in (1,2,4,7,9,14):time+=duration
    raise ValueError('Native16 script exceeded bounded command count')


def scan32(data,start,pointers):
    cursor=start;time=0;commands={};events=[];paths=[];counts=Counter()
    for _ in range(10000):
        if cursor in commands:return dict(duration=time,loop=True,loop_start=commands[cursor],flags_events=events,paths=paths,opcodes=dict(counts))
        commands[cursor]=time;word=struct.unpack_from('>I',data,cursor)[0];op,flags,payload=word>>25,word>>15&1023,word&32767;counts[op]+=1
        if op==0:return dict(duration=time,loop=False,loop_start=None,flags_events=events,paths=paths,opcodes=dict(counts))
        if op in (1,14):
            cursor=pointers[cursor+4];continue
        if op==13:paths.append(dict(frame=time,offset=pointers.get(cursor+4)));cursor+=8;continue
        if op in (15,16,17):events.append(dict(frame=time,opcode=op,flags=flags,payload=payload))
        words=flags.bit_count()*(2 if op in (5,6) else 1) if op in (3,4,5,6,7,8,9,10,11,17) else 0
        cursor+=4+words*4
        if op in (2,3,5,8,10,15,16,17):time+=payload
        if op not in range(18):raise ValueError('Unknown native32 body event')
    raise ValueError('Native32 script exceeded bounded command count')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease for full-bank work')
    folder=args.output_dir.resolve()
    if not folder.is_relative_to((ROOT/'artifacts/drmundo').resolve()) or folder.exists():raise ValueError('Choose a fresh ignored bank-stage directory')
    folder.mkdir(parents=True);(folder/'source').mkdir();rom=args.rom.read_bytes();table=SSBtbl.fromROM(N64(rom))
    def offset(address):
        if 0x80400000<=address<0x80800000:return 0x2c00000+address-0x80400000
        if 0x80084800<=address<0x80400000:return address-0x80084800
        raise ValueError('Unexpected native code/data address')
    word=lambda address:struct.unpack_from('>I',rom,offset(address))[0]
    captain=struct.unpack_from('>I',rom,0x92610+7*4)[0];params=word(captain+0x64);count=word(captain+0x6c)
    menu=word(captain+0x68)-0x80288a20
    routes=[]
    for kind,number in (('motion',count),('menu',15)):
        for index in range(number):
            source=offset(params+index*12) if kind=='motion' else menu+index*12
            resource,command,flags=struct.unpack_from('>III',rom,source)
            routes.append(dict(kind=kind,index=index,resource=resource,command=command,flags=flags,valid_animation=0<resource<len(table)))
    profile=load_profile(ROOT/'extra_characters/DrMundo/profile.json')
    fighter=MF.load(args.donor/'main.bin',args.donor/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    variants={};resource_hashes={}
    for route in routes:
        if not route['valid_animation']:continue
        resource=route['resource'];flags=route['flags'];name=f'{resource:04X}_{flags:08X}'
        if name in variants:continue
        entry=table[resource];data=bytes(entry.extract('data'));resource_hashes[resource]=hashlib.sha256(data).hexdigest()
        path=folder/'source'/f'{resource:04X}.bin'
        if not path.exists():path.write_bytes(data)
        array,pointers=FT.pointer_array(data,entry.tbl);order=FT.joint_order(fighter,flags)
        if len(array)<len(order):raise ValueError(f'{name}: native engine order exceeds actual pointer array')
        tracks=[]
        for slot,joint in enumerate(order):
            start=array[slot];scan=None
            if start is not None:scan=scan32(data,start,pointers) if flags&8 else scan16(data,start)
            tracks.append(dict(slot=slot,engine_joint=joint,body_index=joint-4 if 4<=joint<30 else None,source_pointer=start,events=scan))
        variants[name]=dict(resource=resource,flags=flags,format_bits=32 if flags&8 else 16,source_bytes=len(data),
            source_sha256=resource_hashes[resource],table_head=entry.tbl,resource_head=entry.res,
            internal_pointer_fields=pointers,pointer_count=len(array),runtime_order=order,tracks=tracks)
    report=dict(schema='drmundo-inherited-bank-inventory-v1',rom_sha256=hashlib.sha256(rom).hexdigest(),
        native_profile_sha256=hashlib.sha256((ROOT/'extra_characters/DrMundo/profile.json').read_bytes()).hexdigest(),
        motion_parameter_rows=count,valid_motion_routes=sum(r['valid_animation'] for r in routes if r['kind']=='motion'),
        unique_motion_resources=len({r['resource'] for r in routes if r['kind']=='motion' and r['valid_animation']}),
        unique_total_resources=len(resource_hashes),routes=routes,variants=variants,package_installed=False,
        source_reference='https://github.com/VetriTheRetri/ssb-decomp-re/blob/master/src/ft/ftanim.c')
    (folder/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    unusual=[dict(variant=k,joint=t['engine_joint'],events=t['events']) for k,v in variants.items() for t in v['tracks']
             if t['body_index'] is not None and t['events'] and (t['events']['flags_events'] or t['events']['paths'])]
    (folder/'body-control-events.json').write_text(json.dumps(unusual,indent=2)+'\n')
    print(json.dumps(dict(unique_resources=len(resource_hashes),variants=len(variants),body_control_tracks=len(unusual),
        body_paths=sum(bool(v['events']['paths']) for v in unusual),output=str(folder))))


if __name__=='__main__':main()
