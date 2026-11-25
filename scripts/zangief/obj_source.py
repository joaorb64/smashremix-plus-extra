"""Read the acquired Zangief OBJ without Blender or executing source scripts."""
from __future__ import annotations
import hashlib
from pathlib import Path


def read_obj(path):
    vertices,uvs,faces=[],[],[]
    material,group=None,None
    for line in Path(path).read_text().splitlines():
        values=line.split()
        if not values:continue
        if values[0]=='v':vertices.append(tuple(map(float,values[1:4])))
        elif values[0]=='vt':uvs.append(tuple(map(float,values[1:3])))
        elif values[0]=='usemtl':material=values[1]
        elif values[0]=='g':group=values[1]
        elif values[0]=='f':
            corners=[]
            for value in values[1:]:
                pieces=value.split('/')
                vi=int(pieces[0]);vi=vi-1 if vi>0 else len(vertices)+vi
                ui=int(pieces[1]) if len(pieces)>1 and pieces[1] else None
                ui=ui-1 if ui and ui>0 else len(uvs)+ui if ui else None
                if not 0<=vi<len(vertices) or ui is not None and not 0<=ui<len(uvs):
                    raise ValueError('OBJ corner index is outside supplied data')
                corners.append((vi,ui))
            for i in range(1,len(corners)-1):faces.append(dict(corners=(corners[0],corners[i],corners[i+1]),material=material,group=group))
    if not vertices or not faces:raise ValueError('OBJ has no geometry')
    return dict(vertices=vertices,uvs=uvs,faces=faces,sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())


def owner_for(position):
    """Initial rigid-region classification for the unrigged T-pose source."""
    x,y,z=position
    # The native profile's anatomical L joints lie on positive authoring X.
    side='L' if x>0 else 'R'
    if y>.575 and abs(x)<.235:return 'head'
    if y>.50 and abs(x)<.19:return 'neck'
    if y>.20 and abs(x)>.43:
        if abs(x)>1.06:return 'hand.'+side
        if abs(x)>.76:return 'forearm.'+side
        return 'upper_arm.'+side
    if y<-.06:
        if abs(x)<.12 and y>-.35:return 'pelvis'
        if y<-.96:return 'foot.'+side
        if y<-.61:return 'shin.'+side
        return 'thigh.'+side
    return 'spine' if y>.10 else 'pelvis'
