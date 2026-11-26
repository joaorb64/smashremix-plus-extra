"""Retarget the separate native guard lookup/eight sectors, preserving orb tracks."""
import argparse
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
import shieldpose as SP
import jointanim as JA
from scripts.drmundo.retarget_inherited_bank import transport,CHANNELS,normalized_blob
from scripts.blitz_humanoid.profile import chain,target

TRACKS=(0,1,2,4,5,6,7,8,9)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('old-profile','profile','donor','output-dir'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=p.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease')
    folder=args.output_dir.resolve()
    if not folder.is_relative_to((ROOT/'artifacts/drmundo').resolve()) or folder.exists():raise ValueError('Choose a fresh ignored guard stage')
    old=json.loads(args.old_profile.read_text());new=json.loads(args.profile.read_text());main=(args.donor/'main.bin').read_bytes()
    fields=chain(main,old['donor']['main']['resource_head']);deps=dict(zip(fields,old['donor']['main']['dependencies']))
    guard_fields=[old['engine']['attribute_offset']+0x2d8+i*4 for i in range(9)]
    resources={deps[f] for f in guard_fields}
    if len(resources)!=1:raise ValueError('Native guard lookup/sectors disagree about source file')
    resource=resources.pop();table=SSBtbl.fromROM(N64(args.rom.read_bytes()));entry=table[resource];source=bytes(entry.extract('data'))
    fighter=MF.load(args.donor/'main.bin',args.donor/'character.bin',main_int_head=old['donor']['main']['table_head'],
        main_ext_head=old['donor']['main']['resource_head'],char_int_head=old['donor']['character']['table_head'])
    guard=SP.load(fighter,source,entry.tbl);order=guard['order'];out=bytearray();new_lookup=[]
    for joint,base in zip(order,guard['lookup']):
        pose=dict(zip(CHANNELS,(*base['r'],*base['t'],*base['s'])))
        if 4<=joint<30:pose=transport(old['joints'][joint-4],new['joints'][joint-4],pose)
        new_lookup.append(pose)
        out.extend(struct.pack('>2I9f',base['depth'],0,*(pose[k] for k in ('tx','ty','tz','rx','ry','rz','sx','sy','sz'))))
    out.extend(struct.pack('>I',0x12)+bytes(40));arrays=[]
    for _ in range(8):arrays.append(len(out));out.extend(bytes(len(order)*4))
    destinations={};carried=[];expected=[]
    for sector in range(8):
        for index,joint in enumerate(order):
            source_pointer=guard['sectors'][sector]['scripts'][index]
            if source_pointer is None:continue
            field=arrays[sector]+index*4
            if joint in (2,3):carried.append((field,source_pointer));continue
            if not 4<=joint<30:raise ValueError('Unknown source guard joint')
            rows=[];previous=None
            for frame in guard['poses'][sector][index]:
                pose={name:frame[t] for name,t in zip(CHANNELS,TRACKS)}
                row=transport(old['joints'][joint-4],new['joints'][joint-4],pose,previous);rows.append(row);previous=row
            anim=dict(frames=45,loop=False,samples={k:[r[k] for r in rows] for k in CHANNELS})
            script,links,_=JA.build(anim,new_lookup[index],keep_tracks=CHANNELS)
            if script is None or links:raise ValueError('Guard sector unexpectedly requires looping or external control')
            destinations[field]=len(out);expected.append((sector,index,len(out),rows));out.extend(script);out.extend(bytes(-len(out)%4))
    blob_start=len(out);out.extend(source);out.extend(bytes(-len(out)%4));source_pointers=MF.chain(source,entry.tbl)
    for field,destination in source_pointers.items():destinations[blob_start+field]=blob_start+destination
    for field,destination in carried:destinations[field]=blob_start+destination
    fields=sorted(destinations)
    if not fields or len(out)>=0x3fffc:raise ValueError('Guard pose exceeds native relocation resource size')
    for index,field in enumerate(fields):
        following=fields[index+1] if index+1<len(fields) else 0x3fffc
        struct.pack_into('>HH',out,field,following//4,destinations[field]//4)
    data=bytes(out)
    if chain(data,fields[0])!=fields:raise ValueError('Guard relocation chain failed')
    if normalized_blob(data[blob_start:blob_start+len(source)],source_pointers)!=normalized_blob(source,source_pointers):raise ValueError('Original orb/control blob modified')
    pointers={f:target(data,f) for f in fields};worst=0;worst_record=None;rotation_error=translation_error=scale_error=0
    for sector,index,start,rows in expected:
        playback,_=MF.simulate_anim(data,pointers,start,46)
        current=dict(zip(TRACKS,(new_lookup[index][k] for k in CHANNELS)))
        for frame,values_now in enumerate(playback):
            current.update(values_now)
            actual=JA.matrix({k:current[t] for k,t in zip(CHANNELS,TRACKS)})
            desired=JA.matrix(rows[frame]);error=float(abs(actual-desired).max())
            actual_pose={k:current[t] for k,t in zip(CHANNELS,TRACKS)}
            rotation_error=max(rotation_error,float(abs(MF.rot_zyx(*(actual_pose[k] for k in CHANNELS[:3]))-
                MF.rot_zyx(*(rows[frame][k] for k in CHANNELS[:3]))).max()))
            translation_error=max(translation_error,max(abs(actual_pose[k]-rows[frame][k]) for k in ('tx','ty','tz')))
            scale_error=max(scale_error,max(abs(actual_pose[k]-rows[frame][k]) for k in ('sx','sy','sz')))
            if error>worst:
                worst=error;worst_record=dict(sector=sector,lookup_index=index,engine_joint=order[index],frame=frame,
                    matrix_error=error,expected=rows[frame],actual={k:current[t] for k,t in zip(CHANNELS,TRACKS)},
                    expected_matrix=desired.tolist(),actual_matrix=actual.tolist())
    # JA.build deliberately approximates translations within its documented
    # 0.05 + 2e-6*abs(value) native-unit bound. Rotation remains independently
    # guarded; a translation error must never widen the angular tolerance.
    translation_limit=max(JA.tol(k,row[k]) for _,_,_,rows in expected for row in rows for k in ('tx','ty','tz'))
    if rotation_error>.003 or translation_error>translation_limit or scale_error>.0003:
        folder.mkdir(parents=True)
        (folder/'playback-failure.json').write_text(json.dumps(dict(worst=worst_record,
            source_format='native32 AObjEvent shield-sector scripts; original orb/control source blob carried',
            source_resource=resource,source_sha256=hashlib.sha256(source).hexdigest()),indent=2)+'\n')
        raise ValueError('Actual shield-sector playback differs from candidate transport: '+json.dumps(worst_record))
    folder.mkdir(parents=True);(folder/'shield_pose.bin').write_bytes(data)
    report=dict(source_resource=resource,source_sha256=hashlib.sha256(source).hexdigest(),profile_sha256=hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),table_head=fields[0],resource_head=0x3fffc,
        new_main_guard_pointer_targets=[0,*arrays],joint_order=order,body_sector_tracks_retargeted=len(expected),
        original_hidden_orb_sector_tracks_carried=len(carried),original_hidden_lookup_preserved=True,
        source_blob_offset=blob_start,maximum_playback_matrix_error=worst,
        maximum_rotation_matrix_error=rotation_error,maximum_translation_error_native=translation_error,maximum_scale_error=scale_error,
        translation_tolerance_native=translation_limit,rotation_tolerance=.003,
        playback_contract='Native32 float scripts, JA adaptive translation tolerance0.05+2e-6*abs(value), separately guarded rotation and scale',
        native_guard_health_drain_callbacks_untouched=True,
        installed=False,live_gameplay_verified=False)
    (folder/'shield-retarget.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
