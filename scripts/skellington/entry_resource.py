"""Immutable per-pose hill resource for a scoped native entry implementation.

Copies the actual saved/validated prop's exported coordinates/colors/triangles.
No procedural body or terrain is regenerated here. Ready-to-draw immutable pose
DLs avoid 4-KiB per-actor mutable Vtx buffers and asynchronous RSP reuse races.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington_humanoid.animation import decode_tracks,unpack_pose

MAGIC=0x48494C32
SENTINEL=0x3FFFC


def sha(data):return hashlib.sha256(data).hexdigest()


def matrix_translation(xyz):
    values=[1,0,0,0,0,1,0,0,0,0,1,0,*xyz,1]
    fixed=[round(v*65536) for v in values]
    return struct.pack('>16H',*[v>>16&65535 for v in fixed])+struct.pack('>16H',*[v&65535 for v in fixed])


def build(prop,body,info):
    if len(prop)!=info['bytes'] or sha(prop)!=info['sha256']:raise ValueError('Input prop differs from actual saved-source export')
    if struct.unpack_from('>II',prop)!=(0x48494C4C,1):raise ValueError('Requires actual HILL1 saved-source coordinate resource')
    duration,frames,vertices,stride,hide,old_size=struct.unpack_from('>6I',prop,16)
    if (duration,frames,vertices,stride,hide,old_size)!=(60,61,184,1104,54,len(prop)):raise ValueError('Explicitly review a different hill format/budget')
    dl=(struct.unpack_from('>I',prop,8)[0]&65535)*4;motion=(struct.unpack_from('>I',prop,12)[0]&65535)*4
    vertex_bytes=info['vertex_buffer_bytes'];display_bytes=info['display_bytes']
    if dl!=64+vertex_bytes or motion!=dl+display_bytes:raise ValueError('Unexpected source prop ranges')
    tracks=decode_tracks(body,26);poses=[unpack_pose(tracks[0].sample(t)) for t in range(61)]
    root=poses[0]
    if any(v!=root for v in poses) or root[:3]!=(0.,0.,0.) or root[6:]!=(1.,1.,1.):raise ValueError('Entry root must be immutable translation-only; preserve native profile')
    out=bytearray(64+frames*4);out.extend(bytes(-len(out)%16));inverse=len(out)
    out.extend(matrix_translation([-v for v in root[3:6]]));fields={8:64,12:inverse};pose_records=[]
    for tick in range(frames):
        out.extend(bytes(-len(out)%16));vtx=len(out);pool=bytearray(prop[64:64+vertex_bytes])
        for i in range(vertices):pool[i*16:i*16+6]=prop[motion+(tick*vertices+i)*6:motion+(tick*vertices+i)*6+6]
        out.extend(pool);new_dl=len(out);commands=bytearray(prop[dl:dl+display_bytes])
        for offset in range(0,display_bytes,8):
            first,second=struct.unpack_from('>II',commands,offset)
            if first>>24==1:
                target=(second&65535)*4
                if not 64<=target<64+vertex_bytes:raise ValueError('Source Vtx pointer leaves real source pool')
                fields[new_dl+offset+4]=vtx+target-64
            elif first>>24 not in (0xE7,0xD7,0xD9,0xFC,5,0xDF):raise ValueError('Unexpected source hill command')
        out.extend(commands);fields[64+tick*4]=new_dl;pose_records.append(dict(frame=tick,vertices=vtx,display=new_dl))
        out.extend(bytes(-len(out)%16))
    if len(out)>=SENTINEL:raise ValueError(f'Immutable hill exceeds strict0x3FFFC resource budget: {len(out)}')
    struct.pack_into('>2I',out,0,MAGIC,2)
    struct.pack_into('>8I',out,16,duration,frames,vertices,vertex_bytes,display_bytes,hide,len(out),pose_records[1]['vertices']-pose_records[0]['vertices'])
    struct.pack_into('>3fI',out,48,*root[3:6],1)
    ordered=sorted(fields)
    for i,field in enumerate(ordered):
        successor=ordered[i+1] if i+1<len(ordered) else SENTINEL
        struct.pack_into('>I',out,field,(successor//4)<<16|fields[field]//4)
    # Validate every actual immutable position/attribute/triangle command and
    # every linked field, rather than comparing a masked generated resource.
    checked=0
    for row in pose_records:
        for i in range(vertices):
            pos=out[row['vertices']+i*16:row['vertices']+i*16+6]
            if pos!=prop[motion+(row['frame']*vertices+i)*6:motion+(row['frame']*vertices+i)*6+6]:raise ValueError('Snapshot position mismatch')
            if out[row['vertices']+i*16+6:row['vertices']+i*16+16]!=prop[64+i*16+6:64+i*16+16]:raise ValueError('Snapshot UV/color mismatch')
            checked+=1
    seen=[];field=8
    while field!=SENTINEL:
        if field in seen or field not in fields:raise ValueError('Invalid immutable hill relocation chain')
        seen.append(field);word=struct.unpack_from('>I',out,field)[0]
        if (word&65535)*4!=fields[field]:raise ValueError('Immutable hill relocation target changed')
        field=(word>>16)*4
    if set(seen)!=set(fields):raise ValueError('Incomplete immutable hill pointer chain')
    report=dict(schema='skellington-immutable-entry-hill-v1',bytes=len(out),sha256=sha(out),source_prop_sha256=sha(prop),body_sha256=sha(body),
        duration=60,frames=frames,cache_vertices=vertices,triangles=info['triangle_count'],table_head=8,resource_head=SENTINEL,
        relocations=fields,pose_records=pose_records,inverse_root_matrix_offset=inverse,actual_immutable_root_pose=root,
        positions_verified=checked,attributes_byte_exact=True,source_topology_and_commands_retained=True,
        per_actor_mutable_vertex_bytes=0,per_visible_draw_wrapper_bytes=64,persistent_state_per_port_bytes=32,
        strict_resource_headroom=SENTINEL-len(out),body_resource_changed=False,installed=False)
    return bytes(out),report


def double_winding(data,report):
    """Derived renderer option: retain cull state and submit both orientations.

    Each actual source TRI1 becomes one TRI2 with its exact reverse. No new
    positions, attributes, terrain or body geometry is authored by this step.
    """
    out=bytearray(data);pairs=0;lighting_changes=0
    for row in report['pose_records']:
        for offset in range(row['display'],row['display']+1160,8):
            first,second=struct.unpack_from('>II',out,offset)
            if first>>24==5:
                a,b,c=(first>>16&255,first>>8&255,first&255)
                if second:raise ValueError('Source TRI1 has unexpected second payload')
                struct.pack_into('>II',out,offset,0x06000000|a<<16|b<<8|c,a<<16|c<<8|b);pairs+=1
            elif first==0xD9FDF9FF:
                if second!=5:raise ValueError('Unexpected source hill geometry flags')
                struct.pack_into('>I',out,offset,0xD9FDFFFF);lighting_changes+=1
    if pairs!=132*61 or lighting_changes!=61:raise ValueError('Incomplete source double-winding conversion')
    struct.pack_into('>I',out,60,3)
    changed={i for i,(a,b)in enumerate(zip(data,out))if a!=b};allowed=set(range(60,64))
    for row in report['pose_records']:
        for offset in range(row['display'],row['display']+1160,8):
            first=struct.unpack_from('>I',data,offset)[0]
            if first>>24==5:allowed.update(range(offset,offset+8))
            elif first==0xD9FDF9FF:allowed.update(range(offset,offset+4))
    if not changed<=allowed or len(out)!=len(data):raise ValueError('Double winding mutated positions, attributes or resource layout')
    # Independently read every submitted orientation, not only changed bytes.
    for row in report['pose_records']:
        for offset in range(row['display'],row['display']+1160,8):
            first,second=struct.unpack_from('>II',data,offset)
            if first>>24==5:
                x,y=struct.unpack_from('>II',out,offset);ids=tuple(first>>s&255 for s in (16,8,0))
                if x>>24!=6 or tuple(x>>s&255 for s in (16,8,0))!=ids or tuple(y>>s&255 for s in (16,8,0))!=(ids[0],ids[2],ids[1]):raise ValueError('Submitted forward/reverse pair differs')
    report=dict(report,schema='skellington-immutable-entry-hill-double-winding-v1',sha256=sha(out),original_immutable_resource_sha256=sha(data),
        unique_source_triangles=132,submitted_oriented_triangles=264,triangles=264,source_triangle_pairs_verified=pairs,
        all_positions_uv_colors_layout_exact=True,all_original_cull_bits_preserved=True,clears_only_native_lighting=True,
        source_topology_and_commands_retained=False,source_topology_retained_with_explicit_reverse_submission=True,
        derived_double_winding=True,byte_count_unchanged=True)
    return bytes(out),report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--double-winding',action='store_true');a=p.parse_args()
    folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Use fresh preparation folder and preserve existing evidence')
    info=json.loads((a.study_dir/'hill-native-feasibility.json').read_text())
    data,report=build((a.study_dir/'hill-native-feasibility.bin').read_bytes(),(a.study_dir/'ENTRY_STUDY.bin').read_bytes(),info)
    if a.double_winding:data,report=double_winding(data,report)
    folder.mkdir(parents=True);(folder/'entry_hill.bin').write_bytes(data);(folder/'entry-hill-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('pose_records','relocations')}))


if __name__=='__main__':main()
