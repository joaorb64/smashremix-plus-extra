"""Independent native display decoding and decoded FK/prop coverage math."""
import math
import struct
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def display_triangles(data,offset,*,head=0,max_commands=50000):
    """Resolve actual RSP vertex-cache triangles, including composite DL calls."""
    fields=set(chain(data,head));cache={};result=[];active=set();commands=0
    def read(start):
        nonlocal commands
        if start in active:raise ValueError('Recursive native display list')
        active.add(start);pc=start
        while True:
            commands+=1
            if commands>max_commands or pc%8 or not 0<=pc<=len(data)-8:raise ValueError('Unbounded/invalid native display')
            a,b=struct.unpack_from('>II',data,pc);op=a>>24
            if op==0xdf:break
            if op==1:
                count=(a>>12)&255;last=(a>>1)&127;first=last-count
                if pc+4 not in fields or not 1<=count<=30 or not 0<=first<last<=32:
                    raise ValueError('Invalid native vertex-cache load')
                address=target(data,pc+4)
                if address+count*16>len(data):raise ValueError('Native vertices outside resource')
                for i in range(count):
                    value=struct.unpack_from('>hhhHhhBBBB',data,address+i*16)
                    cache[first+i]=(tuple(value[:3]),tuple(value[-4:]))
            elif op==5:
                indices=[((a>>shift)&255)//2 for shift in (16,8,0)]
                if any(((a>>shift)&255)%2 for shift in (16,8,0)) or any(i not in cache for i in indices):
                    raise ValueError('Native triangle uses absent vertex-cache entry')
                result.append([cache[i] for i in indices])
            elif op==0xde:
                if pc+4 not in fields:raise ValueError('Native composite lacks real relocation')
                read(target(data,pc+4))
            elif op not in (0xe7,0xd7,0xd9,0xfc,0xe2):raise ValueError('Unsupported actual flat native display command: '+hex(op))
            pc+=8
        active.remove(start)
    read(offset)
    if not result:raise ValueError('Native display contains no actual triangles')
    return result


def multiply(a,b):return [[sum(a[r][k]*b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
def transform(matrix,point):return tuple(sum(matrix[r][i]*point[i] for i in range(3))+matrix[r][3] for r in range(3))


def local(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=values
    sinx,cosx=math.sin(rx),math.cos(rx);siny,cosy=math.sin(ry),math.cos(ry);sinz,cosz=math.sin(rz),math.cos(rz)
    return [[cosz*cosy*sx,(cosz*siny*sinx-sinz*cosx)*sy,(cosz*siny*cosx+sinz*sinx)*sz,tx],
            [sinz*cosy*sx,(sinz*siny*sinx+cosz*cosx)*sy,(sinz*siny*cosx-cosz*sinx)*sz,ty],
            [-siny*sx,cosy*sinx*sy,cosy*cosx*sz,tz],[0,0,0,1]]


def worlds(profile,animation,tick):
    tracks=decode_tracks(animation,len(profile['joints']));result=[]
    for joint in profile['joints']:
        matrix=local(unpack_pose(tracks[joint['index']].sample(tick)))
        result.append(matrix if joint['parent'] is None else multiply(result[joint['parent']],matrix))
    return result


def coverage(points,boxes):
    if not points or not boxes:raise ValueError('Actual native points and coverage spheres required')
    return max(min(math.dist(p,center)-radius for center,radius in boxes) for p in points)


def constrained_sphere(points,forward_cap):
    """Fit actual source points behind a declared leading sweetspot plane.

    Solve a sphere tangent to the forward cap. This is a bounded Y grid search
    over exact coverage constraints, not a fitted-data tolerance relaxation.
    """
    points=list(set(tuple(p) for p in points))
    if not points or max(p[2] for p in points)>=forward_cap:raise ValueError('Body surface reaches leading sweetspot plane')
    cx=(min(p[0] for p in points)+max(p[0] for p in points))/2
    low=min(p[1] for p in points);high=max(p[1] for p in points);best=None
    for step in range(81):
        cy=low+(high-low)*step/80
        cz=min((forward_cap**2-p[2]**2-(p[0]-cx)**2-(p[1]-cy)**2)/(2*(forward_cap-p[2])) for p in points)
        candidate=(forward_cap-cz,(cx,cy,cz))
        if best is None or candidate<best:best=candidate
    center=tuple(round(v) for v in best[1]);radius=math.ceil(max(math.dist(p,center) for p in points))+1
    if center[2]+radius>forward_cap+3:raise ValueError('Packed sphere crossed its hard forward cap')
    return center,radius
