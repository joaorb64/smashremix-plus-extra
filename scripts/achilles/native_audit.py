"""Independent actual RSP geometry decoding and native FK/weapon coverage."""
import math
import struct
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def display_triangles(data,start,head=4):
    fields=set(chain(data,head));cache={};triangles=[];active=set();count=0
    def read(offset):
        nonlocal count
        if offset in active:raise ValueError('Recursive native Achilles display')
        entry=offset;active.add(entry)
        while True:
            count+=1
            if count>20000 or offset%8 or not 0<=offset<=len(data)-8:raise ValueError('Unbounded/invalid native display')
            a,b=struct.unpack_from('>II',data,offset);op=a>>24
            if op==0xdf:break
            if op==1:
                number=(a>>12)&255;last=(a>>1)&127;first=last-number
                if not 1<=number<=30 or not 0<=first<last<=32 or offset+4 not in fields:raise ValueError('Invalid native vertex cache')
                address=target(data,offset+4)
                if address+number*16>len(data):raise ValueError('Vertices outside native model')
                for i in range(number):
                    record=struct.unpack_from('>hhhHhhBBBB',data,address+16*i);cache[first+i]=(tuple(record[:3]),tuple(record[-4:]))
            elif op==5:
                encoded=[(a>>shift)&255 for shift in (16,8,0)]
                if any(v%2 or v//2 not in cache for v in encoded):raise ValueError('Native triangle cache miss')
                triangles.append([cache[v//2] for v in encoded])
            elif op==0xde:
                if offset+4 not in fields:raise ValueError('Native branch lacks relocation')
                read(target(data,offset+4))
            elif op==0xfd:
                if offset+4 not in fields or target(data,offset+4)%8:raise ValueError('Native texture lacks aligned relocation')
            elif op not in (0xe7,0xe6,0xe3,0xe2,0xd7,0xd9,0xfc,0xf5,0xf3,0xf2,0xf9):
                raise ValueError('Unsupported actual native display opcode: '+hex(op))
            offset+=8
        active.remove(entry)
    read(start)
    if not triangles:raise ValueError('Native display contains no actual geometry')
    return triangles


def local(v):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=v;a,b,c,d,e,f=math.sin(rx),math.cos(rx),math.sin(ry),math.cos(ry),math.sin(rz),math.cos(rz)
    return [[f*d*sx,(f*c*a-e*b)*sy,(f*c*b+e*a)*sz,tx],
        [e*d*sx,(e*c*a+f*b)*sy,(e*c*b-f*a)*sz,ty],[-c*sx,d*a*sy,d*b*sz,tz],[0,0,0,1]]
def multiply(a,b):return [[sum(a[r][k]*b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
def transform(m,p):return tuple(sum(m[r][i]*p[i] for i in range(3))+m[r][3] for r in range(3))
def worlds(profile,data,tick):
    tracks=decode_tracks(data,len(profile['joints']));result=[]
    for joint in profile['joints']:
        matrix=local(unpack_pose(tracks[joint['index']].sample(tick)))
        result.append(matrix if joint['parent'] is None else multiply(result[joint['parent']],matrix))
    return result


def sphere(cloud,padding=3):
    center=tuple(round((min(p[i] for p in cloud)+max(p[i] for p in cloud))/2) for i in range(3))
    return dict(center=center,radius=math.ceil(max(math.dist(p,center) for p in cloud))+padding)


def shaft_spheres(cloud):
    """Enclose the entire actual shaft's convex surface, not just its end vertices."""
    points=list(set(tuple(p) for p in cloud));a,b=max(((a,b) for a in points for b in points),key=lambda pair:math.dist(*pair))
    # Principal axis from the source cylinder's two native packed end rings.
    axis=[b[i]-a[i] for i in range(3)];length=math.sqrt(sum(v*v for v in axis));axis=[v/length for v in axis]
    for unused in range(4):
        projected=[sum(p[i]*axis[i] for i in range(3)) for p in points];middle=(min(projected)+max(projected))/2
        low=[p for p,t in zip(points,projected) if t<middle];high=[p for p,t in zip(points,projected) if t>=middle]
        c0=[sum(p[i] for p in low)/len(low) for i in range(3)];c1=[sum(p[i] for p in high)/len(high) for i in range(3)]
        axis=[c1[i]-c0[i] for i in range(3)];length=math.sqrt(sum(v*v for v in axis));axis=[v/length for v in axis]
    projected=[sum((p[i]-c0[i])*axis[i] for i in range(3)) for p in points];lo,hi=min(projected),max(projected)
    radial=max(math.sqrt(sum((p[i]-c0[i]-t*axis[i])**2 for i in range(3))) for p,t in zip(points,projected))
    radius=math.ceil(math.hypot((hi-lo)/6,radial))+3
    boxes=[dict(center=tuple(round(c0[i]+(lo+(index+.5)*(hi-lo)/3)*axis[i]) for i in range(3)),radius=radius) for index in range(3)]
    return boxes,dict(axis=axis,axis_origin=c0,radial_bound=radial,axial_min=lo,axial_max=hi,
        continuous_surface_proof='Every convex source-shaft point has axial distance<=L/6 from one of3centers and radial distance<=r; radius>=hypot(L/6,r)+packing margin')
