"""Read the user's exact MK4 N64 Scorpion OBJ/MTL without executing source."""
from pathlib import Path
import hashlib

OBJ_SHA='857e62dc8da80bee0c6f3b1ba2d15d0739bed835a46e53f77256c88d15866afb'
MTL_SHA='f8f4217730d4dbda77a7a2eaf2cf44dc5891c89bd040e23fa10a3ddbc8f722da'


def read_source(folder):
    folder=Path(folder);obj=folder/'Scorpion.obj';mtl=folder/'Scorpion.mtl'
    if hashlib.sha256(obj.read_bytes()).hexdigest()!=OBJ_SHA or hashlib.sha256(mtl.read_bytes()).hexdigest()!=MTL_SHA:
        raise ValueError('Expected the user-selected original Scorpion OBJ/MTL')
    vertices=[];uvs=[];faces=[];part=None;material=None
    for line in obj.read_text().splitlines():
        words=line.split()
        if not words:continue
        if words[0]=='o':part=' '.join(words[1:])
        elif words[0]=='v':vertices.append(tuple(map(float,words[1:4])))
        elif words[0]=='vt':uvs.append(tuple(map(float,words[1:3])))
        elif words[0]=='usemtl':material=' '.join(words[1:])
        elif words[0]=='f':
            corners=[]
            for word in words[1:]:
                fields=word.split('/');vi=int(fields[0]);ui=int(fields[1])
                vi=vi-1 if vi>0 else len(vertices)+vi;ui=ui-1 if ui>0 else len(uvs)+ui
                if not(0<=vi<len(vertices) and 0<=ui<len(uvs)):raise ValueError('OBJ corner outside source')
                corners.append((vi,ui))
            for i in range(1,len(corners)-1):faces.append(dict(part=part,material=material,corners=(corners[0],corners[i],corners[i+1])))
    maps={};name=None
    for line in mtl.read_text().splitlines():
        if line.startswith('newmtl '):name=line[7:]
        elif line.startswith('map_Kd '):
            path=(folder/line[7:]).resolve()
            if not path.is_relative_to(folder.resolve()) or not path.is_file():raise ValueError('Invalid source diffuse path')
            maps[name]=path
    if any(face['material'] not in maps for face in faces):raise ValueError('Source material lacks diffuse')
    if len(vertices)!=417 or len(faces)!=621:raise ValueError('Selected OBJ geometry changed')
    return dict(vertices=vertices,uvs=uvs,faces=faces,maps=maps)
