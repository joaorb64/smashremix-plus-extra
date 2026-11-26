"""Plot actual decoded installed/staged native geometry, without Blender/source proxies."""
import argparse
import hashlib
import json
import math
import os
import struct
from pathlib import Path
import sys
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import target,chain
from scripts.cu_chulainn.native_audit import display_triangles,worlds,transform


def projection(triangles,path,axes,label):
    horizontal,vertical,depth=axes;cloud=[p for tri in triangles for p,c in tri]
    low=[min(p[i] for p in cloud) for i in range(3)];high=[max(p[i] for p in cloud) for i in range(3)]
    width,height=900,600;margin=40;spanx=high[horizontal]-low[horizontal];spany=high[vertical]-low[vertical]
    scale=min((width-2*margin)/max(spanx,1),(height-100)/max(spany,1));cx=(low[horizontal]+high[horizontal])/2;cy=(low[vertical]+high[vertical])/2
    image=Image.new('RGB',(width,height),(29,36,47));draw=ImageDraw.Draw(image)
    for tri in sorted(triangles,key=lambda t:sum(p[depth] for p,c in t)):
        points=[(width/2+(p[horizontal]-cx)*scale,55+(height-80)/2-(p[vertical]-cy)*scale) for p,c in tri]
        color=tuple(round(sum(c[i] for p,c in tri)/3) for i in range(3));draw.polygon(points,fill=color)
    draw.text((18,12),label,fill=(235,240,250));draw.text((18,height-22),'Actual native triangles / raw vertex RGB; no emulator, VI gamma, lighting or stage simulation',fill=(190,200,215))
    image.save(path);return dict(image=str(path.resolve()),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        triangle_count=len(triangles),axes=axes,bounds=dict(min=low,max=high))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    package=args.package;manifest=json.loads((package/'source-manifest.json').read_text());props=manifest['props']
    model=(package/'character.bin').read_bytes();spear=(package/'spear.bin').read_bytes()
    if hashlib.sha256(model).hexdigest()!=manifest['model_sha256'] or hashlib.sha256(spear).hexdigest()!=props['spear']['sha256']:
        raise ValueError('Actual native resources differ from matched manifest')
    profile=json.loads((ROOT/'extra_characters/CuChulainn/profile.json').read_text());head=profile['donor']['character']['table_head']
    relocated=set(chain(model,head))
    args.output_dir.mkdir(parents=True,exist_ok=True);views={}
    for phase,frame in enumerate((0,4,8)):
        matrices=worlds(profile,(package/'animations/MOUNT_RUN.bin').read_bytes(),frame);triangles=[]
        for joint in profile['joints']:
            owner=joint['index']
            if joint['engine_id']==4:offset=props['variants']['vehicle_'+str(phase)]['display']
            elif joint['name']=='hand.R':offset=props['variants']['hand_lance']['display']
            else:
                field=profile['descriptor']['high_offset']+owner*profile['descriptor']['stride_bytes']+4
                if field not in relocated:
                    if struct.unpack_from('>I',model,field)[0]!=0:raise ValueError('Unrelocated non-NULL native descriptor display')
                    continue
                offset=target(model,field)
            if model[offset]==0xdf:continue
            local=display_triangles(model,offset,head=head)
            triangles.extend([[(tuple(v*props['default_actor_scale'] for v in transform(matrices[owner],p)),c) for p,c in tri] for tri in local])
        for name,axes in (('front',(0,1,2)),('side',(2,1,0))):
            key='mounted-'+str(frame)+'-'+name
            views[key]=projection(triangles,args.output_dir/(key+'.png'),axes,
                f'Cu actual packed native MOUNT_RUN {frame}; source-derived horse phase{phase}; {name}')
    projectile=display_triangles(spear,target(spear,0))
    for facing in (-1,1):
        # Actual runtime visual Y half-turn flipsX/Z, retaining blade roll.
        triangles=[[(tuple(value*(facing if axis!=1 else 1) for axis,value in enumerate(p)),c) for p,c in tri] for tri in projectile]
        for name,axes in (('XY',(0,1,2)),('ZY',(2,1,0))):
            key='spear-'+str(facing)+'-'+name
            views[key]=projection(triangles,args.output_dir/(key+'.png'),axes,
                f'Cu actual spear.bin / facing{facing:+} / {name}; native WP origin at hand grip')
    report=dict(model_sha256=hashlib.sha256(model).hexdigest(),spear_sha256=hashlib.sha256(spear).hexdigest(),
        source_blend_sha256=manifest['blend_sha256'],geometry_from='independently decoded real relocation/cache/display commands',
        display='raw native unlit vertex RGB, no VI gamma emulation',native_world_or_gameplay_shown=False,views=views)
    (args.output_dir/'native-preview.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(views=len(views),output=str(args.output_dir))))


if __name__=='__main__':main()
