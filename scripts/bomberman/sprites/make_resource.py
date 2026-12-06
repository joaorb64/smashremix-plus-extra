"""Preserve the three supplied sprite quads in a separate relocatable resource.

No character package mutation. The coordinator installs the resulting matched
resource/header/runtime only after native qualification.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct
import sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts/ssb64_model'))
import gbi_writer as GW
import materials as MAT

MAGIC = 0x424D5350
PARTS = [('Shape_IndexedFaceSet.009', 6, 1),
         ('Shape_IndexedFaceSet.006', 12, -1),
         ('Shape_IndexedFaceSet.016', 8, 0)]


def obj(path):
    positions, uv, groups = [], [], {}
    group = None
    for line in path.read_text().splitlines():
        p = line.split()
        if not p:
            continue
        if p[0] == 'v': positions.append(np.array(list(map(float,p[1:4]))))
        elif p[0] == 'vt': uv.append(tuple(map(float,p[1:3])))
        elif p[0] == 'o': group = groups.setdefault(' '.join(p[1:]),[])
        elif p[0] == 'f':
            if len(p) != 4: raise ValueError('Expected original triangles')
            group.append([(int(v.split('/')[0])-1,int(v.split('/')[1])-1) for v in p[1:]])
    return positions,uv,groups


def fit(p, side, profile):
    p = np.array(p,dtype=float)
    if side:
        a = -side*math.radians(profile['arm_angle_degrees'])
        r = np.array(((math.cos(a),-math.sin(a),0),(math.sin(a),math.cos(a),0),(0,0,1)))
        pivot = np.array((.28*side,1.53,0))
        p = pivot+r@(p-pivot)
    return p*profile['scale']


def make(profile_path, source, out):
    profile = json.loads(profile_path.read_text())
    if profile['schema'] != 'bomberman-mario-25-v1': raise ValueError('Unreviewed skeleton contract')
    pos,uv,groups = obj(source/'Bomberman (T-Pose).obj')
    image = np.array(Image.open(source/'Balls.png').convert('RGBA'))
    h,w,_ = image.shape
    if (w,h) != (34,34) or set(np.unique(image[:,:,3])) != {0,255}:
        raise ValueError('Original 34x34 binary alpha source changed')
    # The native load stride is 64-bit aligned. Padding extends only the hidden
    # row tail; all source texels, UVs and dimensions remain unchanged.
    stride = ((w*2+7)//8)*8
    raw = MAT.encode_direct(image,0,2)
    tex = b''.join(raw[y*w*2:(y+1)*w*2]+bytes(stride-w*2) for y in range(h))
    blob = GW.Blob(0)
    header = blob.add(bytes(0x70),16)
    assert header == 0
    texture = blob.add(tex,8)
    records = []
    for name,index,side in PARTS:
        faces = groups[name]
        if len(faces) != 2: raise ValueError('Source sprite triangle count changed')
        points = np.array([pos[v] for f in faces for v,t in f])
        unique = np.unique(points,axis=0)
        if len(unique) != 4 or np.ptp(unique[:,2]) > 1e-6:
            raise ValueError('Source sprite is not the reviewed planar quad')
        center = (unique.min(axis=0)+unique.max(axis=0))/2
        native_center = (np.linalg.inv(np.array(profile['joints'][index]['world'])) @ np.r_[fit(center,side,profile),1])[:3]
        # The source plane's own orthonormal XY basis is now camera XY. This
        # removes its camera-dependent rip orientation without changing edges.
        verts=[]
        for face in faces:
            for v,t in face:
                delta=(pos[v]-center)*profile['scale']
                verts.append(GW.vertex((delta[0],delta[1],0),(0,0,1),
                                       (uv[t][0]*w,(1-uv[t][1])*h),rgba=(1,1,1,1)))
        dw=GW.DLWriter(blob,b'')
        state=[(0xE7000000,0),(0xE3000A01,0x00100000), # two cycles
               (0xD9FDF9FF,0),(MAT.FILTER_CMD,0),
               (0xFC127E05,0xFF17F3FF), (0xFB000000,0xFFFFFFFF),
               MAT.OPAQUE_MODE]+MAT.ALPHA_COMPARE_ON
        dw.raw(b''.join(GW.g(*s) for s in state))
        words=stride//8; dxt=(2048+words-1)//words
        tile=(2<<18)|(6<<14)|(2<<8)|(6<<4)
        cmds=[(0xE3001001,0),(0xE8000000,0),(0xF5100000,0x07000000|tile),
              (0xF5100000|((stride//8)<<9),tile),(0xE6000000,0),
              (0xD7000002,0xFFFFFFFF),(0xF2000000,((w-1)*4<<12)|((h-1)*4)),
              (0xFD100000,0),(0xE6000000,0),
              (0xF3000000,0x07000000|((stride*h//2-1)<<12)|dxt),(0xE7000000,0)]
        dw.raw(b''.join(GW.g(*c) for c in cmds),[(7*8,texture)])
        dw.vtx(verts,0)
        dw.tris([(0,1,2),(3,4,5)])
        dw.raw(GW.g(0xE7000000)+b''.join(GW.g(*c)for c in MAT.ALPHA_COMPARE_OFF))
        dl=dw.finish()
        row=0x10+len(records)*0x20
        struct.pack_into('>I',blob.b,row,index+4)
        blob.ptr(row+4,dl)
        struct.pack_into('>3fIII',blob.b,row+8,*native_center,index,w,h)
        records.append(dict(source_object=name,descriptor_joint=index,game_joint=index+4,
                            center_source=center.tolist(),center_attachment=native_center.tolist(),
                            dl=dl,source_triangles=2,source_corner_uvs=[uv[t]for f in faces for v,t in f],
                            vertex_sha256=hashlib.sha256(b''.join(verts)).hexdigest()))
    struct.pack_into('>4I',blob.b,0,MAGIC,3,len(blob.b),0x10)
    for n,(field,target) in enumerate(sorted(blob.ptrs)):
        nxt=sorted(blob.ptrs)[n+1][0]//4 if n+1<len(blob.ptrs) else 0xFFFF
        struct.pack_into('>HH',blob.b,field,nxt,target//4)
    out.mkdir(parents=True,exist_ok=True)
    (out/'sprites.bin').write_bytes(blob.b)
    (out/'sprites_reqlist.txt').write_text('END OF FILE\n')
    report=dict(schema='bomberman-attached-sprites-v1',magic=MAGIC,internal_head=0x14,
                external_head=0x3FFFC,bytes=len(blob.b),texture_offset=texture,
                texture_dimensions=[w,h],texture_stride=stride,source_alpha_zero=int((image[:,:,3]==0).sum()),
                source_alpha_opaque=int((image[:,:,3]==255).sum()),records=records,
                archive_source_texture_sha256=hashlib.sha256((source/'Balls.png').read_bytes()).hexdigest(),
                source_obj_sha256=hashlib.sha256((source/'Bomberman (T-Pose).obj').read_bytes()).hexdigest(),
                profile_sha256=hashlib.sha256(profile_path.read_bytes()).hexdigest(),
                resource_sha256=hashlib.sha256(blob.b).hexdigest(),
                internal_fields=[dict(field=f,target=t)for f,t in sorted(blob.ptrs)])
    (out/'sprites-layout.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ('bytes','resource_sha256','internal_head','external_head')}))
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profile',type=Path,required=True)
    ap.add_argument('--source',type=Path,default=ROOT/'extra_characters/Bomberman/source/Bomberman (Hero 64)')
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args(); make(a.profile,a.source,a.out)
