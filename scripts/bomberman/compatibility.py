"""Refit inherited compatibility motion to Bomberman's measured native origins."""
from pathlib import Path
import json
import re
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF
import motions as MO
import shieldpose as SP
from SSB import SSBtbl,N64
from scripts.bomberman.prepare import load_folder,BASE


def linear_animation(f,flags,values,loop=False):
    scripts=[]
    joints={f'joint_{j.index:02d}':j for j in f.details['hi']['joints']}
    for game in FT.joint_order(f,flags):
        name=SP.joint_name(game);v=values.get(name)
        rest=JA.rest_values(joints[name]) if name in joints else dict(rx=0.,ry=0.,rz=0.,tx=0.,ty=0.,tz=0.,sx=1.,sy=1.,sz=1.)
        if not v:
            scripts.append(None);continue
        tracks={JA.NAMES.index(k):seq for k,seq in v.items()
                if max(abs(float(x)-rest[k]) for x in seq)>FT.WRITE_TOL[FT._kind(JA.NAMES.index(k))]/4}
        if not tracks:
            scripts.append(None);continue
        tr=sorted(tracks);V=np.array([tracks[t]for t in tr])
        tol=np.array([FT.WRITE_TOL[FT._kind(t)]for t in tr])[:,None]
        keys=FT._linear_keys(V,tol*.6,[])
        scripts.append(FT.encode_linear(tracks,keys,loop=loop))
    # At least one real script is required: appender discovers the head by
    # the first nonzero word. A timed identity root gives static poses an end.
    if all(s is None for s in scripts):
        seq=next(iter(values.values()));n=len(next(iter(seq.values())))
        game=FT.joint_order(f,flags)[0];name=SP.joint_name(game)
        value=JA.rest_values(joints[name])['rx'] if name in joints else 0.
        scripts[0]=FT.encode_linear({0:[value]*n},[0,n-1],loop)
    return FT.write_file(scripts)


def build(stage,original_reference):
    mf=json.loads((original_reference/'manifest.json').read_text())
    ff=mf['fighter_files']
    old=MF.load(str(original_reference/ff['main']),str(original_reference/ff['char']),
                ff['main_int_head'],ff['main_ext_head'],ff['char_int_head'],{int(k):v for k,v in ff['char_ext'].items()})
    fitted=load_folder(BASE)
    table=SSBtbl.fromROM(N64((ROOT/'smashremix/roms/original.z64').read_bytes()))
    bindings=[];reports={}
    (stage/'animations').mkdir(exist_ok=True)
    for number,(label,info) in enumerate(mf['fighter_animations'].items()):
        # Every menu action has an owned restrained replacement. Do not carry
        # Mario's long menu-only files into Bomberman's animation heap budget.
        if all(action.startswith('Menu ')for action in info['actions']):continue
        fid=int(re.search(r'ROM file 0x([0-9A-F]+)',info['source']).group(1),16)
        entry=table[fid];flags=int(info['flags'],16)
        p=FT.load(old,entry.extract('data'),entry.tbl,flags)
        values=p['values']
        for name,v in values.items():
            if not name.startswith('joint_'):continue
            i=int(name[-2:]);o=old.details['hi']['joints'][i];n=fitted.details['hi']['joints'][i]
            for k,axis in zip(('tx','ty','tz'),range(3)):
                v[k]=[float(n.t[axis]+.75*(x-o.t[axis]))for x in v[k]]
        stem=f'COMPAT_{number:03d}';written=(flags&~8)|1
        raw=linear_animation(fitted,written,values,p['loop'])
        (stage/'animations'/f'{stem}.bin').write_bytes(raw)
        reports[stem]=dict(source=label,source_rom_file=fid,flags=written,frames=p['frames'],bytes=len(raw))
        for action in info['actions']:
            if action.startswith('Menu '):kind,ref='menu',action.split()[1]
            else:
                names,_=MO.action_names()
                ref=f'Action.{action}'if f'Action.{action}'in names else f'Action.MARIO.{action}'if f'Action.MARIO.{action}'in names else '0x'+action.removeprefix('Action_')
                kind='action'
            bindings.append((kind,ref,stem,written))
    return bindings,reports


def build_shield(stage,original_reference):
    mf=json.loads((original_reference/'manifest.json').read_text());ff=mf['fighter_files']
    old=MF.load(str(original_reference/ff['main']),str(original_reference/ff['char']),
                ff['main_int_head'],ff['main_ext_head'],ff['char_int_head'],{int(k):v for k,v in ff['char_ext'].items()})
    fitted=load_folder(BASE)
    table=SSBtbl.fromROM(N64((ROOT/'smashremix/roms/original.z64').read_bytes()));entry=table[0x12A]
    raw=entry.extract('data');sp=SP.load(old,raw,entry.tbl)
    def bounds(f):
        joints=f.details['hi']['joints']
        geo,_=MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
        points=np.array([(joints[c[0]].world@np.r_[c[1],1])[:3]for tri in geo.tris for c in tri.corners])
        return points.min(axis=0),points.max(axis=0)
    old_min,old_max=bounds(old);new_min,new_max=bounds(load_folder(stage))
    ratio=(new_max-new_min)/(old_max-old_min)
    old_center=(old_min+old_max)/2;new_center=(new_min+new_max)/2
    def fit_hidden(v):
        M=np.eye(4);M[:3,:3]=MF.rot_zyx(v['rx'],v['ry'],v['rz'])*[v['sx'],v['sy'],v['sz']]
        M[:3,3]=new_center+ratio*(np.array([v['tx'],v['ty'],v['tz']])-old_center)
        return M.tolist()
    bubble=sp['names'].index('YRotN')
    original_center=SP._named(SP.values_of(sp['lookup'][bubble]))
    shield_turn=SP.timeline(sp)[bubble]
    neutral={};turn={}
    for game,name in zip(sp['order'],sp['names']):
        if game>=4:
            j=fitted.details['hi']['joints'][game-4];M=j.world if j.parent is None else np.linalg.inv(fitted.details['hi']['joints'][j.parent].world)@j.world
        else:M=np.eye(4)
        neutral[name]=M.tolist();turn[name]=[M.tolist()]*(SP.N_SECTORS*SP.SECTOR_FRAMES+1)
    # YRotN is the shield effect attachment, not an identity body root. Fit
    # its native center and all directional shifts to the measured body.
    neutral['YRotN']=fit_hidden(original_center)
    turn['YRotN']=[fit_hidden(SP._named(v))for v in shield_turn]
    result=SP.build_file(sp,dict(neutral=neutral,turn=turn),raw)
    if not result:raise ValueError('Measured shield fit unexpectedly unchanged')
    (stage/'shield_pose.bin').write_bytes(result['data'])
    import struct
    result['radius']=float(struct.unpack_from('>f',old.main,old.attr+SP.A_SHIELD_SIZE)[0]*ratio[1])
    result['fit']=dict(body_min=new_min.tolist(),body_max=new_max.tolist(),axis_scale=ratio.tolist(),
        neutral_center=np.array(neutral['YRotN'])[:3,3].tolist(),radius=result['radius'],
        directional_samples=len(shield_turn),note='Native directional shield attachment fitted to static body bounds; stage/GPU acceptance pending')
    return result
