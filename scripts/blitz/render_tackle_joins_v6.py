"""Front/side source and decoded motion review for a passed private Blitz study.

Uses the saved Blender-evaluated source matrices and existing strict26 decoder
observations with the same authenticated rigid source mesh/packed vertex rule.
CPU texture review, no native actor/root travel, RSP/GPU or gameplay claim.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.ssb64_model import preview as PV
from scripts.blitz_humanoid.textures import pack_uv

VIEWS={'front':0.,'side':math.pi/2}
HELPERS=('scripts/blitz/render_tackle_joins_v6.py',
         'scripts/ssb64_model/preview.py','scripts/blitz_humanoid/textures.py')
SLOTS=('DSP_GROUND','DSP_AIR')
PLOT_SLOTS=SLOTS


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def inventory(root):
    result={}
    for p in root.rglob('*'):
        s=p.lstat()
        need(not p.is_symlink() and not getattr(s,'st_file_attributes',0)&0x400,'Reparse input refused')
        if p.is_file():result[p.relative_to(root).as_posix()]=sha(p.read_bytes())
    need(len(result)<1024,'Study input domain exceeds expected bound')
    return result


def board(images,columns=6):
    w,h=images[0].size;out=Image.new('RGB',(w*columns,h*math.ceil(len(images)/columns)),(20,22,24))
    for i,im in enumerate(images):out.paste(im,((i%columns)*w,(i//columns)*h))
    return out


def rgba16(record):
    raw=bytes.fromhex(record['rgba16']);need(sha(raw)==record['digest'],'Texture digest differs')
    v=np.frombuffer(raw,dtype='>u2').reshape(record['height'],record['width'])
    rgba=np.stack([((v>>11)&31)*255/31,((v>>6)&31)*255/31,
                   ((v>>1)&31)*255/31,(v&1)*255],axis=-1).astype(float)
    return rgba


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--study-root',type=Path,required=True)
    p.add_argument('--study-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--height',type=int,default=192)
    a=p.parse_args();root=a.study_root.absolute();out=a.output.absolute()
    need(os.environ.get('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator heavy lease required')
    need(not out.exists() and root not in out.parents and out not in root.parents and root!=out,
         'Fresh disjoint output required')
    need(160<=a.height<=320,'Bounded height160..320 required')
    before=inventory(root);helpers={n:sha((ROOT/n).read_bytes()) for n in HELPERS}
    outer_raw=(root/'tackle-study.json').read_bytes()
    need(sha(outer_raw)==a.study_sha256,'Actual passed outer receipt SHA required')
    outer=json.loads(outer_raw);need(outer['schema']=='blitz-private-current92-supported-tackle-join-study-and-matched-export-v6'
        and outer['passed'] is True and outer['installed'] is False and all(outer['protections'].values()),
        'Passed complete private study required')
    study_raw=(root/'study/tackle-study.json').read_bytes();need(sha(study_raw)==outer['study_sha256'],'Study receipt differs')
    study=json.loads(study_raw);need(study['passed'] is True and study['old_Action_count']==92 and study['source_Action_count']==94
        and study['current6_and65other_packets_and_Main_model_uniforms_exact'] is True,'Full matched source/export pass required')
    samples_raw=(root/'study/pose-samples.json').read_bytes()
    need(sha(samples_raw)==study['pose_samples_sha256'],'Actual source/decoded samples differ')
    data=json.loads(samples_raw)
    need(sha((root/'Blitz/blitz.blend').read_bytes())==data['source_scene_sha256']==study['source_scene_sha256'],
         'Saved92 source differs')
    need(inventory(root/'Blitz')==outer['candidate_inventory'],'Complete private package differs')
    need(set(data['baseline'])==set(data['candidate'])==set(SLOTS),'Exact2-tackle-clip domain required')
    out.mkdir(parents=True)
    report=dict(schema='blitz-private-source-decoded-supported-tackle-join-review-v6',passed=False,
        visual_review_accepted=False,installed=False,native_GPU_or_gameplay_accepted=False,
        study_sha256=a.study_sha256,source_sha256=data['source_scene_sha256'],
        samples_sha256=sha(samples_raw),helpers=helpers,views=VIEWS,frame_rate_native=60,
        source_and_decoded_boot_envelope_checks=study['source_and_decoded_boot_envelope_checks'],
        GIF_review_fps=30,model_space_scale=1,source_domain='Saved Blender-evaluated source matrices and original rigid mesh',
        decoded_domain='Existing strict26 decoded matrices and matching rounded native vertex positions',
        appearance='Bears source textures quantized by existing RGBA16 serializer; unlit CPU nearest texel preview',
        limits=['No native TopN/root extraction/physics/hurtboxes/stage floor or GPU draw.',
            'Floor line is model Y0 only; movement/in-place feet must be judged with actor motion later.',
            'Texture filter is CPU nearest; native Linear RDP appearance remains independent.',
            'Full source/decoded movies do not prove actual native transition entry/exit clocks.'],
        movies={},boards=[],integer_pose_tiles=0,quarter_pose_tiles=0)
    try:
        textures={k:rgba16(dict(v,digest=k)) for k,v in data['textures'].items()}
        setup=[]
        for tr in data['geometry']:
            if tr.get('role'):continue # No BALL_SHOW/RELEASE in these two tackle motions.
            source=np.column_stack([np.asarray(tr['vertices'],float),np.ones(3)])
            packed=np.column_stack([np.asarray(tr['native_vertices'],float),np.ones(3)])
            tx=None;col=np.asarray(tr['color'][:3],float);wrap=None;uv=np.zeros((3,2))
            if 'texture_sha256' in tr:
                key=tr['texture_sha256'];t=data['textures'][key];tx=textures[key];col=None
                # Existing exporter turns Blender's bottom-up UV into game ST.
                uv=np.asarray([pack_uv(v,t) for v in tr['uv']],float)
                uv[:,0]/=32*t['width'];uv[:,1]/=32*t['height']
                mode='repeat' if t['extension']=='REPEAT' else 'clamp';wrap={'s':mode,'t':mode}
            setup.append((tr['joint'],source,packed,uv,tx,col,wrap))
        def geometry(row,domain):
            w=np.asarray(row[domain+'_worlds'],float);triangles=[]
            for j,src,packed,uv,tex,col,wrap in setup:
                points=(src if domain=='source' else packed)@w[j].T
                normals=np.tile([0.,0.,1.],(3,1));colors=np.ones((3,4))
                shading=(PV.GAME_CC,np.ones(4),np.ones(4),False,np.ones(3),np.zeros(3))
                triangles.append((points[:,:3],uv,tex,col,wrap,False,(normals,colors),0x400,shading,0x30,None))
            return triangles
        def extents(rows,yaw):
            lo=np.full(3,np.inf);hi=np.full(3,-np.inf)
            for row in rows:
                for domain in ('source','decoded'):
                    a_,b_=PV.bounds_of(geometry(row,domain),yaw,0.)
                    lo=np.minimum(lo,a_);hi=np.maximum(hi,b_)
            lo[1]=min(lo[1],0.);hi[1]=max(hi[1],0.)
            span=max(hi[0]-lo[0],hi[1]-lo[1])*1.08
            centre=(lo+hi)/2;lo[:2]=centre[:2]-span/2;hi[:2]=centre[:2]+span/2
            return lo,hi
        bounds={}
        for slot in SLOTS:
            allrows=data['baseline'][slot]['rows']+data['candidate'][slot]['rows']
            bounds[slot]={v:extents(allrows,y) for v,y in VIEWS.items()}
        report['fixed_per_clip_bounds']={s:{v:[a.tolist(),b.tolist()] for v,(a,b) in views.items()}
            for s,views in bounds.items()}
        def plate(slot,row,domain,view,label):
            lo,hi=bounds[slot][view];im=PV.render(geometry(row,domain),VIEWS[view],a.height,(lo,hi))
            need(abs(im.width-a.height)<=1,'Square camera required')
            tile=Image.new('RGB',(a.height,a.height+34),(18,20,22));tile.paste(im,(0,34))
            draw=ImageDraw.Draw(tile)
            draw.text((3,2),f'{slot} t{row["tick"]:g} {view}',fill='white')
            draw.text((3,15),f'{label} {domain}; CPU x1',fill=(200,210,215))
            y=34+8+(hi[1]/(hi[1]-lo[1]))*(a.height-16)
            if 34<=y<tile.height:draw.line((0,round(y),tile.width,round(y)),fill=(100,110,110))
            return tile
        def pair(slot,row,view,label):
            ims=[plate(slot,row,d,view,label) for d in ('source','decoded')]
            image=Image.new('RGB',(a.height*2,a.height+34))
            for i,im in enumerate(ims):image.paste(im,(i*a.height,0))
            return image
        for slot in PLOT_SLOTS:
            rows=data['candidate'][slot]['rows'];integer=[r for r in rows if r['tick'].is_integer()]
            for view in VIEWS:
                folder=out/'frames'/slot/view;folder.mkdir(parents=True)
                movie=[]
                for row in integer:
                    for domain in ('source','decoded'):
                        im=plate(slot,row,domain,view,'NEW')
                        im.save(folder/f'{row["tick"]:04.0f}-{domain}.png');report['integer_pose_tiles']+=1
                    image=pair(slot,row,view,'NEW');movie.append(image)
                name=f'{slot}-{view}';gif=out/(name+'.gif')
                durations=[(round((i+1)*100/30)-round(i*100/30))*10 for i in range(len(movie))]
                movie[0].save(gif,save_all=True,append_images=movie[1:],duration=durations,
                    loop=0,optimize=False,disposal=2)
                with Image.open(gif) as im:
                    need(im.n_frames==len(movie),'Review movie coalesced a labelled native tick')
                    need(sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==sum(durations),
                         'Review movie duration differs')
                report['movies'][name]=dict(path=gif.name,frames=len(movie),sha256=sha(gif.read_bytes()),
                    duration_ms=sum(durations),native_duration_ticks=data['candidate'][slot]['duration'])
                bp=out/(name+'-allframes.png');board(movie,4).save(bp);report['boards'].append(bp.name)
                # Actual same-camera old/new endpoints, launch/brake boundaries,
                # and adjacent fractional observations; never hide the old debt.
                duration=data['candidate'][slot]['duration']
                ticks=sorted({0.,.25,.5,.75,1.,float(duration-1),float(duration)}|
                    ({8.,8.75,9.,25.,25.25,26.,26.25} if slot.startswith('DSP_') else
                     {float(min(3,duration)),float(min(6,duration)),float(duration//2)}))
                if slot=='DSP_AIR':ticks=sorted(set(ticks)|{3.,3.25,3.5,3.75,4.})
                comparisons=[]
                for t in ticks:
                    for label,domain in (('OLD','baseline'),('NEW','candidate')):
                        row=next(r for r in data[domain][slot]['rows'] if r['tick']==t)
                        comparisons.append(pair(slot,row,view,label));report['quarter_pose_tiles']+=2
                bp=out/(name+'-old-new-joins.png');board(comparisons,2).save(bp);report['boards'].append(bp.name)
        report['passed']=True
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(study_inputs_unchanged=inventory(root)==before,
                    helper_inputs_unchanged=all(sha((ROOT/n).read_bytes())==h for n,h in helpers.items()))
        report['protections']=checks;report['passed']=report['passed'] and all(checks.values())
        (out/'preview.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        need(all(checks.values()),'Protected preview inputs changed')


if __name__=='__main__':main()
