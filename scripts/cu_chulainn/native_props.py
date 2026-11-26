"""Owned flat native mesh/display serializer for Cú's weapon/vehicle variants.

Uses the verified RSP vertex/cache and relocation format, with no football or
other character role/default. Variants are resolved from the actual scene.
"""
import hashlib
import math
import struct
from scripts.blitz_humanoid.profile import chain,target,SENTINEL
from scripts.blitz_humanoid.model import packed_vertex_batches,command
from scripts.blitz.projectile import LAYOUT


def mesh_data(data,pointers,triangles):
    if not triangles:raise ValueError('Owned prop mesh is empty')
    packed=[];points=[]
    for triangle in triangles:
        if len(triangle)!=3:raise ValueError('Triangulated source props required')
        row=[]
        for xyz,color in triangle:
            if len(xyz)!=3 or any(not math.isfinite(v) or not -32768<=v<=32767 for v in xyz):raise ValueError('Native prop coordinate overflow')
            position=tuple(round(v) for v in xyz)
            if len(color)!=4 or any(type(c)!=int or not 0<=c<=255 for c in color):raise ValueError('Actual source RGBA byte color required')
            points.append(position);row.append(struct.pack('>hhhHhhBBBB',*position,0,0,0,*color))
        a,b,c=[struct.unpack_from('>3h',v) for v in row]
        u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
        if not any((u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])):raise ValueError('Native prop triangle collapses after packing')
        packed.append(row)
    batches=[]
    for vertices,indices in packed_vertex_batches(packed):
        data.extend(bytes((-len(data))%8));offset=len(data)
        for vertex in vertices:data.extend(vertex)
        batches.append((offset,len(vertices),indices))
    data.extend(bytes((-len(data))%8));display=len(data)
    smooth=any(len({tuple(color) for point,color in tri})>1 for tri in triangles)
    for first,second in ((0xe7000000,0),(0xd7000000,0),(0xd9fdffff,5|(0x00200000 if smooth else 0)),(0xfcffffff,0xfffe793c)):
        data.extend(command(first,second))
    for offset,count,indices in batches:
        pointers[len(data)+4]=offset;data.extend(command(0x01000000|count<<12|count<<1,0))
        for a,b,c in indices:data.extend(bytes((5,2*a,2*b,2*c,0,0,0,0)))
    data.extend(command(0xd9ffffff,0x00020000));data.extend(command(0xdf000000))
    return dict(display=display,triangles=len(triangles),bounds=dict(min=[min(p[i] for p in points) for i in range(3)],max=[max(p[i] for p in points) for i in range(3)]))


def relocate(data,pointers,first):
    fields=list(pointers)
    if len(data)>=SENTINEL or len(fields)!=len(set(fields)):raise ValueError('Owned prop resource/relocations exceed native budget')
    for index,field in enumerate(fields):
        value=pointers[field];following=fields[index+1] if index+1<len(fields) else SENTINEL
        if field%4 or value%4 or not 0<=value<len(data):raise ValueError('Owned prop pointer is not internal/aligned')
        struct.pack_into('>HH',data,field,following//4,value//4)
    if chain(data,first)!=fields:raise ValueError('Owned prop relocation graph differs')


def append_variants(profile,base_model,groups,composites):
    data=bytearray(base_model);first=profile['donor']['character']['table_head']
    pointers={field:target(data,field) for field in chain(data,first)};original=dict(pointers);reports={}
    external_head=profile['donor']['character']['resource_head'];external=chain(data,external_head)
    external_values={field:target(data,field) for field in external}
    for name,triangles in groups.items():reports[name]=mesh_data(data,pointers,triangles)
    for name,parts in composites.items():
        data.extend(bytes((-len(data))%8));offset=len(data)
        for part in parts:pointers[len(data)+4]=reports[part]['display'];data.extend(command(0xde000000,0))
        data.extend(command(0xdf000000));reports[name]=dict(display=offset,parts=parts)
    relocate(data,pointers,first)
    if any(target(data,field)!=value for field,value in original.items()):raise ValueError('Native base model pointer destination changed')
    if chain(data,external_head)!=external or any(target(data,field)!=value for field,value in external_values.items()):
        raise ValueError('Native base model external dependency changed')
    return bytes(data),dict(variants=reports,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def spear_bytes(triangles,attack_center,attack_radius):
    """Physical straight Gáe Bulg; geometry already includes default actor size.

    Actor-local grip remains unscaled when passed to native parts-world lookup.
    Map dimensions cover the actual spear; damage is on its leading blade.
    """
    data=bytearray(64);pointers={};report=mesh_data(data,pointers,triangles)
    low,high=report['bounds']['min'],report['bounds']['max']
    # Native MPObjectColl is a diamond, not an AABB. Its top/bottom samples
    # are atX0, so maxY alone misses the broad blade near the leading tip.
    # One head-radius of forward slack gives a bounded conservative diamond.
    width=max(abs(low[0]),abs(high[0]))+max(4,attack_radius)
    points=[tuple(round(v) for v in p) for tri in triangles for p,color in tri]
    top=math.ceil(max(0,*(p[1]/(1-abs(p[0])/width) for p in points)))+4
    bottom=math.floor(min(0,*(p[1]/(1-abs(p[0])/width) for p in points)))-4
    struct.pack_into('>6h',data,0x10,*attack_center,*attack_center)
    struct.pack_into('>4h',data,0x1c,top,0,bottom,width)
    tuning=dict(size=attack_radius*2,angle=35,knockback_scale=75,damage=12,element=0,knockback_weight=0,
        shield_damage=2,attack_count=1,can_setoff=1,sfx=28,priority=1,can_rehit_item=0,can_rehit_fighter=0,
        can_hop=0,can_reflect=1,can_absorb=0,can_shield=1,unused_0x2F_b6=0,unused_0x2F_b7=0,knockback_base=35)
    words=[]
    for fields in LAYOUT:
        word=bits=0
        for key,width_bits in fields:
            value=tuning[key]
            if not 0<=value<1<<width_bits:raise ValueError('Cú spear native attribute overflow')
            word=(word<<width_bits)|value;bits+=width_bits
        words.append(word<<(32-bits))
    struct.pack_into('>4I',data,0x24,*words)
    pointers={0:report['display'],**pointers};relocate(data,pointers,0)
    report.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),hitbox=tuning,attack_center=attack_center,
        attack_radius=attack_radius,native_map_bounds=list(struct.unpack_from('>4h',data,0x1c)))
    return bytes(data),report
