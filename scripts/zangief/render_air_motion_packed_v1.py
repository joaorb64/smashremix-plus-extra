"""Actual4093-face/four-texture native nine-air-motion preview; actor-local only.

Character-owned deterministic nearest RGBA16/depth raster. No source anatomy,
constants, actions, props or tuning are imported from another character.
"""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.zangief import air_motion_data_v1 as D
from scripts.zangief.pose_coverage import worlds
PACKAGE=ROOT/'extra_characters/Zangief'
ATTEMPT_OUTPUT=None
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def digest(q):return hashlib.sha256(q.astype('>f8').tobytes()).hexdigest()

def raster(rows,path,axes,low,high,label,early_z=True):
    size=384;horizontal,vertical,depth=axes;center=(low+high)/2;scale=min((size-64)/max(high[horizontal]-low[horizontal],1),(size-94)/max(high[vertical]-low[vertical],1));pixels=np.full((size,size,3),(29,36,47),np.uint8);zbuffer=np.full((size,size),-np.inf);projected=[]
    for points,colors,uv,texture in rows:
        xy=np.column_stack((size/2+(points[:,horizontal]-center[horizontal])*scale,size/2+7-(points[:,vertical]-center[vertical])*scale));projected.extend(xy);x0=max(0,int(np.floor(xy[:,0].min())));x1=min(size-1,int(np.ceil(xy[:,0].max())));y0=max(0,int(np.floor(xy[:,1].min())));y1=min(size-1,int(np.ceil(xy[:,1].max())))
        if x1<x0 or y1<y0:continue
        a,b,c=xy;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10:continue
        region=zbuffer[y0:y1+1,x0:x1+1];depths=points[:,depth];epsilon=float(np.ptp(depths))*3e-8+1e-6
        if early_z and float(depths.max())+epsilon<float(region.min()):continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5;u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den;v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w=1-u-v;z=u*depths[0]+v*depths[1]+w*depths[2];mask=(u>=-1e-8)&(v>=-1e-8)&(w>=-1e-8)&(z>=region);rgba=u[...,None]*colors[0]+v[...,None]*colors[1]+w[...,None]*colors[2]
        if texture is not None:
            st=u[...,None]*uv[0]+v[...,None]*uv[1]+w[...,None]*uv[2];x=np.clip(np.floor(st[...,0]).astype(int),0,texture.shape[1]-1);y=np.clip(np.floor(st[...,1]).astype(int),0,texture.shape[0]-1);rgba=rgba*texture[y,x]/255
        mask&=rgba[...,3]>=128;region[mask]=z[mask];pixels[y0:y1+1,x0:x1+1][mask]=np.clip(np.rint(rgba[...,:3]),0,255).astype(np.uint8)[mask]
    projected=np.asarray(projected);margin=float(min(projected[:,0].min(),projected[:,1].min(),size-projected[:,0].max(),size-projected[:,1].max()))
    if margin<32-1e-6:raise ValueError('Actual native mesh violates fixed32px margin')
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image);draw.text((8,8),label,fill=(240,245,255));draw.text((8,size-29),'Actual packed Zangief / own original ordinary air motion',fill=(200,210,225));draw.text((8,size-15),'Actor-local study; terrain/physics/VI/GPU omitted',fill=(180,195,210));image.save(path);return margin

def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--view',choices=('front','side'),required=True);p.add_argument('--sequence',choices=('contacts','all'),required=True);a=p.parse_args();folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh packed preview required')
    SOURCE=a.source_sha256;AUTHOR=a.author_sha256
    if len(SOURCE)!=64 or len(AUTHOR)!=64:raise ValueError('Explicit actual saved source/author identities required')
    author=D.require_study(folder,AUTHOR);audit=read(a.audit);baseline=author['canonical43_RAW']
    if sha(folder/'authoring.json')!=AUTHOR or sha(author['candidate'])!=SOURCE or not audit['pass_all']or audit['source_sha256']!=SOURCE or audit['authoring_sha256']!=AUTHOR or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(861,9471,18)or audit['maximum_TOTAL']>2 or audit['maximum_motion']>2 or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Same saved source/full strict861/both2/current43 required')
    profile=read(PACKAGE/'profile.json');manifest=read(PACKAGE/'export-manifest.json');fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];geometry,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
    if len(geometry.tris)!=4093 or not (audit['source_faces_exact']==4093):raise ValueError('Actual selected4093 source/native face proof required')
    materials={};tiles={}
    for key,d in geometry.materials.items():
        if not d['tex_on']:materials[key]=None;continue
        width,height=MF.texture_dimensions(d['size'],d['wrap']);fmt,bits=d['tile'];offset=d['img']
        if(fmt,bits)!=(0,2)or offset is None or width*height>2048:raise ValueError('Actual selected RGBA16 source tile required')
        materials[key]=MF.decode_texture(fighter.char,offset,fmt,bits,width,height,d['pal']);tiles[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(fighter.char[offset:offset+width*height*2]).hexdigest())
    expected={r['offset']:r for r in manifest['model']['textures']}
    if len(tiles)!=4 or set(tiles)!=set(expected)or any(any(v[k]!=expected[o][k]for k in('width','height','sha256'))for o,v in tiles.items()):raise ValueError('Every actual four selected packed skin payload must remain exact')
    points=np.asarray([c[1]for t in geometry.tris for c in t.corners],float);owners=np.asarray([c[0]for t in geometry.tris for c in t.corners],int);colors=[np.asarray([c[4]for c in t.corners],float)for t in geometry.tris];uv=[np.asarray([(c[3][0]-t.tile_ul[0],c[3][1]-t.tile_ul[1])for c in t.corners],float)for t in geometry.tris];textures=[materials[t.material]for t in geometry.tris];native={};independent_rows=0
    for slot,row in D.MOTIONS.items():
        path=folder/'animations'/(slot+'.bin')
        if sha(path)!={k:v['sha256']for k,v in author['new_animation_reports'].items()}[slot]:raise ValueError('Actual audited native payload changed: '+slot)
        data=path.read_bytes();native[slot]=decode_tracks(data,26);other=FT.load(fighter,data,0,1)
        if other['frames']!=row['native_duration']+1 or other['loop']!=row['loop'] or other['entries']!=26 or FT.joint_order(fighter,1)!=list(range(4,29))or other['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual ordinary25/known unused29/own nine-clock source contract differs')
        for tick in range(row['native_duration']+1):
            for i in range(25):
                v=other['values'][SP.joint_name(i+4)];expected_values=unpack_pose(native[slot][i].sample(tick))
                if max(abs(v[k][tick]-x)for k,x in zip(('rx','ry','rz','tx','ty','tz','sx','sy','sz'),expected_values))>1e-9:raise ValueError('Independent actual25-body integer decode differs')
                independent_rows+=1
    def cloud(slot,tick):
        tick=D.animation_tick(D.MOTIONS[slot],tick)
        matrices=worlds(profile,native[slot],tick);out=np.empty_like(points)
        for owner in set(owners.tolist()):
            ids=np.where(owners==owner)[0];m=np.asarray(matrices[owner]);out[ids]=(points[ids]@m[:3,:3].T+m[:3,3])*audit['default_size_applied_once']
        return out
    def contacts(row):return D.contacts(row)
    low=np.full(3,np.inf);high=np.full(3,-np.inf);fingerprints={}
    for slot,row in D.MOTIONS.items():
        for tick in sorted(set(range(row['duration']+1))|set(contacts(row))):
            q=cloud(slot,tick);low=np.minimum(low,q.min(axis=0));high=np.maximum(high,q.max(axis=0));fingerprints[slot,tick]=digest(q)
    for slot,tick in [*reversed(list(fingerprints)),*fingerprints]:
        if digest(cloud(slot,tick))!=fingerprints[slot,tick]:raise ValueError('Scrambled/repeated actual native pose differs')
    out.mkdir(parents=True);ATTEMPT_OUTPUT=out;result=dict(pass_all=False,mode='packed',source_sha256=SOURCE,authoring_sha256=AUTHOR,audit_sha256=sha(a.audit),native_binary_sha256={k:v['sha256']for k,v in author['new_animation_reports'].items()},model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),helper_sha256=sha(__file__),source_fps=60,view=a.view,sequence=a.sequence,records=[],actual_native_faces=4093,original_RGBA16_tiles=list(tiles.values()),independent_integer_decoder_rows=independent_rows,view_convention='Native frontXY / sideZY; source side camera has opposite horizontal heading; no cross-camera pixel equality claim',default_size_applied_once=audit['default_size_applied_once'],camera_bounds=dict(low=low.tolist(),high=high.tolist()),integer_plus_contact_cloud_count=len(fingerprints),source_saved=False,boundaries=['Actual own4093 model faces/four RGBA16 tiles/nine native study clips; deterministic native TRS/depth raster only','Actor-local original ordinary air motion; nominal half-rate heavy presentation; actual native entry/end and world physics unproved; no new File loader/native CPU/physics/terrain/contact/GPU/VI/live claim'])
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    def render(slot,tick,path,early=True):
        q=cloud(slot,tick)
        if digest(q)!=fingerprints[slot,tick]:raise ValueError('Render-time native pose changed')
        return raster([(v,colors[i],uv[i],textures[i])for i,v in enumerate(q.reshape((-1,3,3)))],path,(0,1,2)if a.view=='front'else(2,1,0),low,high,f'{slot} / nominal{tick:g} anim{D.animation_tick(D.MOTIONS[slot],tick):g}',early)
    for slot,row in D.MOTIONS.items():
        ticks=contacts(row)if a.sequence=='contacts'else list(range(row['duration']+1))
        for tick in ticks:
            path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');margin=render(slot,tick,path);result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],animation_tick=D.animation_tick(row,tick),native_animation_duration=row['native_duration'],nominal_presentation_rate=row['rate'],native_updates_not_observed=True,loop=row['loop'],image=path.name,image_sha256=sha(path),actual_face_count=4093,margin_pixels=margin));save()
    first=result['records'][0];repeat=out/'repeat-first.png';render(first['slot'],first['tick'],repeat,False)
    if sha(repeat)!=first['image_sha256']:raise ValueError('First raster differs without early-depth optimization')
    if sha(author['candidate'])!=SOURCE or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only packed preview changed source/current43')
    result.update(pass_all=True,frame_count=len(result['records']),all_integer_and_contact_clouds_repeat_exact=True,first_raster_without_earlyZ_exact=True,repeat_first_sha256=sha(repeat));save();print(json.dumps(dict(pass_all=True,frames=len(result['records']),view=a.view,sequence=a.sequence)))
if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise

