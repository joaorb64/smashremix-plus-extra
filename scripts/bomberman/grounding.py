"""Keep a source boot on the flat ground using the actual fitted rigid mesh."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
GROUND={'IDLE','WALK','RUN','DASH','BRAKE','TURN','RUN_TURN','JUMP_SQUAT','LAND','LAND_SPECIAL',
 'CROUCH_DOWN','CROUCH','CROUCH_UP','DSP_GROUND','KICK_GROUND','JAB1','JAB2','JAB3','DASH_ATTACK',
 'FTILT','UTILT','DTILT','FSMASH','USMASH','DSMASH','GRAB','THROW_F','THROW_B','TAUNT','VICTORY','LOSE','ENTRY'}


@lru_cache(maxsize=1)
def data():
    p=json.loads((ROOT/'artifacts/bomberman/native_fit/Bomberman/profile.json').read_text())
    vertices=[];owners={};current=None
    for line in (ROOT/'extra_characters/Bomberman/source/Bomberman (Hero 64)/Bomberman (T-Pose).obj').read_text().splitlines():
        fields=line.split()
        if not fields:continue
        if fields[0]=='v':vertices.append(tuple(map(float,fields[1:])))
        elif fields[0]=='o':current=fields[1];owners[current]=set()
        elif fields[0]=='f':owners[current].update(int(v.split('/')[0])-1 for v in fields[1:])
    local={}
    for name,joint in [('Shape_IndexedFaceSet.003',18),('Shape_IndexedFaceSet.015',23)]:
        v=np.array([(*vertices[i],1.)for i in sorted(owners[name])]);v[:,:3]*=p['scale']
        local[joint]=(np.linalg.inv(np.array(p['joints'][joint]['world']))@v.T).T
    return p,local


def plant(rotations,root):
    p,feet=data();world=[]
    for row in p['joints']:
        i=row['index'];local=np.array(row['local'])
        if i in rotations:
            x,y,z=rotations[i];cx,sx=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y);cz,sz=np.cos(z),np.sin(z)
            R=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1.]])@np.array([[cy,0,sy],[0,1.,0],[-sy,0,cy]])@np.array([[1.,0,0],[0,cx,-sx],[0,sx,cx]])
            B=np.array(row['world'])[:3,:3];delta=np.eye(4);delta[:3,:3]=np.linalg.inv(B)@R@B
            local=local@delta
        parent=row['parent'];world.append(local if parent is None else world[parent]@local)
    lowest=min(float(np.min((world[j]@v.T)[1]))for j,v in feet.items())
    return [root[0],-lowest,root[2]]
