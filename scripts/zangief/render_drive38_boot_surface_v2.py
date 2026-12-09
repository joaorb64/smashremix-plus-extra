"""Captured negative-pose lower-leg surfaces/materials/ownership, not a new pose.

Uses the existing packed raster and original selected model/packets. Sole
classification is left for mesh review. No shader/GPU or new acting approval.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.zangief import render_ground_drive38_packed_prefix_v2 as P

POSES=[('IDLE',0.),('GROUND_RUN',5.),('GROUND_RUN',15.)]
GROUP_NAMES=('shin.L','ankle.L','foot.L','shin.R','ankle.R','foot.R')
OWNER_RGB={'shin.L':(50,115,225),'ankle.L':(235,155,35),'foot.L':(35,175,105),
           'shin.R':(220,65,65),'ankle.R':(190,90,205),'foot.R':(35,175,105)}
AUTHOR_SHA='c1986d6f877acb9603fb8ae1368db11864f10d8b091d2a5cff3a53b27f7d6053'
SOURCE_SHA='1f7206f788443d1aef10eadaafe41895320ce37776b1c37b02ab6979180f6a9f'
PREFIX=ROOT/'artifacts/zangief/ground-drive-source38-prefix18-v2/source-native-ground-audit.json'
PREFIX_SHA='3cc9c7a51d47763a030ca2ec256f05e3e72a4212b50270829488c6e3ad559f49'
CLOUD_BASE=ROOT/'artifacts/zangief/drive38-shin-clearance-preparation-v1/study-v1'
INPUT_PINS={PREFIX:PREFIX_SHA,
    CLOUD_BASE/'point-identity.json':'4cfe871fbad2d3ce145c2d01d9e5b1c83f35421d944d1e27b5def7fa13b72fd7',
    CLOUD_BASE/'source-and-baseline-clouds.npz':'2f61a2981c901ed0fc7a36dda103c67b05da544a29dffb1edb892d3d5bb53c5a'}


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(path):return{p.relative_to(path).as_posix():sha(p)for p in sorted(path.rglob('*'))if p.is_file()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--preflight-only',action='store_true')
    a=parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    ready=P.read(a.readiness)
    for path,digest in ready['consumed_RAW'].items():need(sha(ROOT/path)==digest,'Consumed surface witness input changed: '+path)
    for path,digest in INPUT_PINS.items():need(sha(path)==digest,'Captured negative input changed: '+str(path))
    out=a.output.absolute()
    need(not os.path.lexists(out) and out.is_relative_to(ROOT/'artifacts/zangief') and
         not any(out.is_relative_to(p.parent)for p in INPUT_PINS),'Fresh disjoint artifact surface output required')
    for p in(*reversed(out.parents),out):
        if os.path.lexists(p):
            st=p.lstat();need(not p.is_symlink()and not getattr(st,'st_file_attributes',0)&0x400,'Reparse output rejected')
    author_path=P.D.STUDY/'authoring.json';author=P.read(author_path);prefix=P.read(PREFIX)
    need(sha(author_path)==AUTHOR_SHA and author['candidate_sha256']==SOURCE_SHA and sha(author['candidate'])==SOURCE_SHA,
         'Actual saved38 source/author required')
    need(prefix['pass_all']is False and prefix['source_sha256']==SOURCE_SHA and len(prefix['violations'])==8,
         'Exact existing floor-negative18 prefix required; no passing-source substitution')
    package=P.PACKAGE;before=inventory(package)
    need(len(before)==43 and before==author['canonical43_RAW'],'Exact unchanged canonical43 body/assets required')
    profile=P.read(package/'profile.json');manifest=P.read(package/'export-manifest.json')
    need(struct.unpack_from('>f',(package/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]==prefix['default_size_applied_once'],
         'Actual native default Size must match the captured once-scaled pose')
    fighter=P.MF.load(package/'main.bin',package/'character.bin',
        main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    hi=fighter.details['hi'];geometry,_=P.MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
    need(len(geometry.tris)==4093,'Exact selected4093 model faces required')
    names={j['name']:j['index']for j in profile['joints']};groups={names[n]:n for n in GROUP_NAMES}
    materials={};tiles={}
    for key,d in geometry.materials.items():
        if not d['tex_on']:materials[key]=None;continue
        width,height=P.MF.texture_dimensions(d['size'],d['wrap']);fmt,bits=d['tile'];offset=d['img']
        need((fmt,bits)==(0,2)and offset is not None and width*height<=2048,'Original RGBA16 tile format required')
        materials[key]=P.MF.decode_texture(fighter.char,offset,fmt,bits,width,height,d['pal'])
        tiles[offset]=dict(offset=offset,width=width,height=height,
            sha256=hashlib.sha256(fighter.char[offset:offset+width*height*2]).hexdigest())
    expected={r['offset']:r for r in manifest['model']['textures']}
    need(len(tiles)==4 and set(tiles)==set(expected)and all(all(v[k]==expected[o][k]for k in('width','height','sha256'))for o,v in tiles.items()),
         'All four selected skin payloads required')
    tris=list(geometry.tris);points=np.asarray([c[1]for t in tris for c in t.corners],float)
    owners=np.asarray([c[0]for t in tris for c in t.corners],int)
    selected=[i for i,t in enumerate(tris)if t.corners[0][0]in groups]
    need(selected and all(len({c[0]for c in t.corners})==1 for t in tris),'Actual same-owner faces required')
    colors=[np.asarray([c[4]for c in t.corners],float)for t in tris]
    uv=[np.asarray([(c[3][0]-t.tile_ul[0],c[3][1]-t.tile_ul[1])for c in t.corners],float)for t in tris]
    texture=[materials[t.material]for t in tris]
    tracks={}
    for slot in ('IDLE',*P.D.MOTIONS):
        path=package/'animations/IDLE.bin'if slot=='IDLE'else P.D.STUDY/'animations'/(slot+'.bin')
        expected_sha=before['animations/IDLE.bin']if slot=='IDLE'else author['new_animation_reports'][slot]['sha256']
        need(sha(path)==expected_sha,'Exact original pose packet changed: '+slot)
        tracks[slot]=P.decode_tracks(path.read_bytes(),26)
    def cloud(slot,tick):
        matrices=P.worlds(profile,tracks[slot],tick);values=np.empty_like(points)
        for owner in set(owners.tolist()):
            ids=np.where(owners==owner)[0];m=np.asarray(matrices[owner]);values[ids]=(points[ids]@m[:3,:3].T+m[:3,3])*prefix['default_size_applied_once']
        return values
    # Verify actual original8 packed floors before rendering only three poses.
    for r in prefix['violations']:
        q=cloud(r['slot'],r['tick'])
        need(abs(float(q[:,1].min())-r['absolute_floor'])<=2e-5,'Actual negative packed floor reconstruction differs')
    identity=P.read(CLOUD_BASE/'point-identity.json')
    with np.load(CLOUD_BASE/'source-and-baseline-clouds.npz',allow_pickle=False)as archive:
        qcanon=np.array(archive['canonical_int16'],copy=True);pointowners=np.array(archive['owner_ids'],copy=True)
    need(qcanon.shape==(12279,3)and len(identity)==12279 and
         np.array_equal(pointowners,np.array([r['owner']for r in identity])),'Captured source/native point identities differ')
    adjacent=[]
    for vertex in (11848,10222,10228):
        matches=[i for i,r in enumerate(identity)if r['vertex']==vertex and r['object']=='ZangiefFittedAcquiredMesh']
        need(len(matches)==1,'Unique original acquired source vertex required')
        index=matches[0];owner=int(pointowners[index]);key=tuple(int(v)for v in qcanon[index]);faces=[]
        for i,t in enumerate(tris):
            if not any(c[0]==owner and tuple(c[1])==key for c in t.corners):continue
            faces.append(dict(native_triangle=i,material=repr(t.material),canonical_vertices=[list(c[1])for c in t.corners],
                tile_ul=list(t.tile_ul),UV=[list(c[3])for c in t.corners]))
        need(faces,'Known extreme source vertex has no actual model face')
        adjacent.append(dict(source_identity=identity[index],canonical_int16=list(key),adjacent_actual_faces=faces))
    poseclouds={key:cloud(*key)for key in POSES}
    selection=np.asarray([c for i in selected for c in(3*i,3*i+1,3*i+2)])
    allselected=np.concatenate([q[selection]for q in poseclouds.values()])
    low=allselected.min(axis=0);high=allselected.max(axis=0)
    low[1]=min(float(low[1])-5.,-10.);high[1]+=5.
    if a.preflight_only:
        print(json.dumps(dict(passed=True,preflight_only=True,model_faces=4093,
            selected_faces=len(selected),original8_floors_reproduced=True,
            known_extreme_face_adjacency=adjacent,output_created=False)),flush=True)
        return
    out.mkdir(parents=True);records=[];boards=[]
    for pose_index,(slot,tick)in enumerate(POSES):
        q=poseclouds[slot,tick];pose_images=[]
        for view in ('front','side','underside'):
            axes=(0,1,2)if view=='front'else(2,1,0)if view=='side'else(0,2,1)
            viewq=q.copy();vl=low.copy();vh=high.copy()
            if view=='underside':
                viewq[:,1]=-viewq[:,1];vl[1],vh[1]=-high[1],-low[1]
            for mode in ('material','owner'):
                rows=[]
                for i in selected:
                    if mode=='material':co,tex=colors[i],texture[i]
                    else:
                        rgb=OWNER_RGB[groups[tris[i].corners[0][0]]];co=np.tile(np.array((*rgb,255),float),(3,1));tex=None
                    rows.append((viewq.reshape((-1,3,3))[i],co,uv[i],tex))
                path=out/f'{pose_index}-{slot}-{tick:g}-{view}-{mode}.png'
                P.raster(rows,path,axes,vl,vh,f'{slot} {tick:g} / {view} / {mode}')
                image=Image.open(path).convert('RGB');draw=ImageDraw.Draw(image)
                if view!='underside':
                    center=(vl+vh)/2;scale=min(320/max(vh[axes[0]]-vl[axes[0]],1),290/max(vh[1]-vl[1],1))
                    for y,color in ((0.,(250,225,150)),(-2.,(250,90,90))):
                        py=384/2+7-(y-center[1])*scale;draw.line((32,py,352,py),fill=color,width=1)
                draw.rectangle((0,350,384,384),fill=(29,36,47))
                draw.text((6,352),'Actual lower-leg surface subset / offline projection',fill=(230,235,240))
                draw.text((6,367),'No sole classification, new pose, physics or GPU claim',fill=(185,200,215))
                image.save(path);pose_images.append(image)
                records.append(dict(slot=slot,tick=tick,view=view,mode=mode,image=path.name,sha256=sha(path),
                    original_world_cloud_sha256=P.digest(q),world_minimum_y=float(q[:,1].min())))
        board=Image.new('RGB',(1152,768),(255,255,255))
        # Columns front/side/underside, rows material/ownership.
        for i,image in enumerate(pose_images):board.paste(image,((i//2)*384,(i%2)*384))
        path=out/f'board-{pose_index}-{slot}-{tick:g}.png';board.save(path);boards.append(dict(path=path.name,sha256=sha(path)))
    need(inventory(package)==before and sha(author['candidate'])==SOURCE_SHA,'Current source43/source38 changed')
    need(all(sha(ROOT/p)==h for p,h in ready['consumed_RAW'].items()),'Consumed source/model/pose/texture/identity evidence changed')
    result=dict(schema='zangief-source38-actual-boot-surface-ownership-witness-v2',passed=True,
        source_sha256=SOURCE_SHA,source_author_sha256=AUTHOR_SHA,consumed_RAW=ready['consumed_RAW'],
        original_prefix_sha256=PREFIX_SHA,helper_sha256=sha(__file__),actual_model_faces=4093,
        rendered_selected_faces=len(selected),rendered_owner_groups={str(i):n for i,n in groups.items()},
        original4_RGBA16_tiles=list(tiles.values()),known_extreme_face_adjacency=adjacent,
        poses=POSES,rows=records,boards=boards,RAW_PNGs=21,old8_packed_floors_reproduced=True,
        source_or_pose_or_gait_changed=False,sole_anatomy_or_new_support_rule_accepted=False,
        native_CPU_GPU_or_manual_accepted=False,scope='Actual selected packed surface/material/ownership; lower-leg subset and explicit front/side/underside projection only.')
    report=out/'surface-witness.json';report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,poses=3,RAW_PNGs=21,report=str(report),report_sha256=sha(report))),flush=True)


if __name__=='__main__':main()
