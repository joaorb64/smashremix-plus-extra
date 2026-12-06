"""Derive Bomberman's own short-biped contract from the locked native Mario pair."""
from pathlib import Path
import hashlib
import json
import math
import struct
import sys
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/ssb64_model'))
sys.path.insert(0, str(ROOT))
import model_files as MF

PACKAGE = ROOT/'extra_characters/Bomberman'
BASE = ROOT/'artifacts/bomberman/native_fit/Bomberman'
REFERENCE = ROOT/'artifacts/bomberman/authoring-reference'
SCALE = 85.0
ARM_ANGLE = math.radians(72)
OBJECT_JOINTS = {'': 2, '.001':8, '.002':8, '.003':18, '.004':4,
                 '.005':5, '.006':12, '.007':11, '.008':10, '.009':6,
                 '.010':15, '.011':16, '.013':20, '.014':21, '.015':23, '.016':8}


def arm_fit(p, side):
    p=np.array(p, dtype=float)
    if not side:
        return p
    pivot=np.array((.28*side, 1.53, 0))
    return pivot + MF.rot_zyx(0,0,-side*ARM_ANGLE)@(p-pivot)


def load_folder(folder):
    import export_model as EX
    cfg=EX.read_config(str(folder))
    raw,ext,_=EX.folder_external_data(cfg,str(folder),(folder/'character.bin').read_bytes())
    mi,me=[int(v,16)for v in cfg['offsets']['main']]
    ci=int(cfg['offsets']['character'][0],16)
    with tempfile.TemporaryDirectory()as temp:
        path=Path(temp)/'resolved-character.bin';path.write_bytes(raw)
        return MF.load(str(folder/'main.bin'),str(path),mi,me,ci,ext)


def main():
    import new_character as NC
    if (BASE/'profile.json').exists():
        raise FileExistsError('Preserve the previous baseline; choose a fresh artifact directory')
    NC.main(['MARIO',str(BASE),'--name','Bomberman'])
    f=load_folder(BASE)
    old=f.details['hi']['joints']
    points=[(0,1.12,0),(0,1.12,0),(0,1.30,0),(.28,1.53,0),(.28,1.53,0),
            (.63,1.53,0),(1.02,1.55,.009),(0,1.65,0),(0,2.25,0),
            (-.28,1.53,0),(-.28,1.53,0),(-.63,1.53,0),(-1.05,1.55,.009),
            (-1.05,1.55,.10),(.15,.94,0),(.15,.94,0),(.18,.57,0),(.20,.24,0),(.20,.24,0),
            (-.15,.94,0),(-.15,.94,0),(-.18,.57,0),(-.20,.24,0),(-.20,.24,0),(0,1.3,.4)]
    points=[arm_fit(p,1 if i in (4,5,6) else -1 if i in (10,11,12,13) else 0)*SCALE for i,p in enumerate(points)]
    world=[]
    local=[]
    for i,j in enumerate(old):
        w=j.world.copy()
        w[:3,3]=points[i]
        world.append(w)
        local.append(w if j.parent is None else np.linalg.inv(world[j.parent])@w)
    main_data=bytearray(f.main)
    # Slope IK lengths are source knee-to-ankle distances in model units.
    for off,a,b in [(0x300,16,18),(0x308,21,23)]:
        struct.pack_into('>f',main_data,f.attr+off,float(np.linalg.norm(points[b]-points[a])))
    # Replace donor boxes with a measured source-sized torso/head and compact limbs.
    boxes=[(2,1,(0,1.13,.03),(.68,.61,.61)),(8,2,(0,2.34,0),(1.48,1.40,1.43)),
           (4,1,(.46,1.53,0),(.38,.23,.24)),(5,1,(.76,1.53,0),(.34,.23,.24)),
           (10,1,(-.46,1.53,0),(.38,.23,.24)),(11,1,(-.76,1.53,0),(.34,.23,.24)),
           (15,0,(.15,.77,0),(.25,.44,.24)),(16,0,(.2,.43,0),(.27,.39,.26)),
           (20,0,(-.15,.77,0),(.25,.44,.24)),(21,0,(-.2,.43,0),(.27,.39,.26))]
    for n in range(11):
        at=f.attr+0x104+36*n
        main_data[at:at+36]=struct.pack('>iii6f',-1,0,0,0,0,0,0,0,0)
    for n,(joint,height,center,size) in enumerate(boxes):
        side=1 if joint in (4,5) else -1 if joint in (10,11) else 0
        p=arm_fit(center,side)*SCALE
        inv=np.linalg.inv(world[joint])
        offset=(inv@np.r_[p,1])[:3]
        # A conservative rotated box in the actual native joint basis.
        bounds=np.abs(inv[:3,:3])@(np.array(size)*SCALE)
        struct.pack_into('>iii6f',main_data,f.attr+0x104+36*n,joint+4,height,1,*offset,*bounds)
    model=bytearray((BASE/'character.bin').read_bytes())
    for detail in f.details.values():
        for i,j in enumerate(detail['joints']):
            M=local[i]
            # Rotations are the native ABI's original rotations; only fit origins.
            struct.pack_into('>3f',model,detail['dobjdesc']+44*i+8,*M[:3,3])
    (BASE/'main.bin').write_bytes(main_data)
    (BASE/'character.bin').write_bytes(model)
    profile=dict(schema='bomberman-mario-25-v1',scale=SCALE,arm_angle_degrees=72,
                 donor='MARIO',donor_files=dict(main=0xCB,character=0x128,moveset=0xCA,shield=0x12A),
                 joints=[dict(index=j.index,parent=j.parent,world=world[j.index].tolist(),local=local[j.index].tolist(),
                              old_local=dict(t=j.t.tolist(),r=j.r.tolist(),s=j.s.tolist()))for j in old],
                 object_joint_suffixes=OBJECT_JOINTS,body_source_triangles=292)
    (BASE/'profile.json').write_text(json.dumps(profile,indent=2)+'\n')
    print('Prepared fitted 25-joint Mario ABI:',BASE)


if __name__=='__main__':main()
