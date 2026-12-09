"""Actual saved41 full-mesh integer playback of the failed LIN trial.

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
from scripts.zangief import drive41_lin_diagnostic_context_v1 as D
from scripts.zangief.pose_coverage import worlds
PACKAGE=ROOT/'extra_characters/Zangief'
ATTEMPT_OUTPUT=None
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def digest(q):return hashlib.sha256(q.astype('>f8').tobytes()).hexdigest()

def raster(rows,path,axes,low,high,label,early_z=True,projection_scale=None):
    size=384;horizontal,vertical,depth=axes;center=np.zeros(3);scale=projection_scale;pixels=np.full((size,size,3),(29,36,47),np.uint8);zbuffer=np.full((size,size),-np.inf);projected=[]
    for points,colors,uv,texture in rows:
        xy=np.column_stack((size/2+(points[:,horizontal]-center[horizontal])*scale,size/2-(points[:,vertical]-center[vertical])*scale));projected.extend(xy);x0=max(0,int(np.floor(xy[:,0].min())));x1=min(size-1,int(np.ceil(xy[:,0].max())));y0=max(0,int(np.floor(xy[:,1].min())));y1=min(size-1,int(np.ceil(xy[:,1].max())))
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
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image);draw.text((8,8),label,fill=(240,245,255));draw.text((8,size-29),'Actual packed Zangief / own original ground locomotion',fill=(200,210,225));draw.text((8,size-15),'Actor-local study; terrain/physics/VI/GPU omitted',fill=(180,195,210));image.save(path);return margin

def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--view',choices=('front','side'),required=True);p.add_argument('--sequence',choices=('contacts','all'),required=True);p.add_argument('--source-preview',type=Path,required=True);a=p.parse_args();folder=a.study_dir.resolve();out=a.output_dir.resolve()
    expected=ROOT/'artifacts/zangief/drive41-failed-LIN-movies-20261209-v1'/('decoded-'+a.view)
    if out.exists()or out!=expected or a.sequence!='all':raise FileExistsError('Exact fresh82-frame decoded diagnostic view required')
    SOURCE=a.source_sha256;AUTHOR=a.author_sha256
    if len(SOURCE)!=64 or len(AUTHOR)!=64:raise ValueError('Explicit actual saved source/author identities required')
    author,audit=D.require_diagnostic(folder,AUTHOR,a.audit);baseline=D.inventory(PACKAGE)
    if sha(author['candidate'])!=SOURCE or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Same saved41/failed LIN/current43 required')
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
        if sha(path)!={k:author['matched30']['active_ground7'][k]['sha256']for k in D.MOTIONS}[slot]:raise ValueError('Actual audited native payload changed: '+slot)
        data=path.read_bytes();native[slot]=decode_tracks(data,26);other=FT.load(fighter,data,0,1)
        if other['frames']!=row['duration']+1 or other['loop']!=row['loop'] or other['entries']!=26 or FT.joint_order(fighter,1)!=list(range(4,29))or other['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual ordinary25/known unused29/own three-clock/ground-loop contract differs')
        for tick in range(row['duration']+1):
            for i in range(25):
                v=other['values'][SP.joint_name(i+4)];expected_values=unpack_pose(native[slot][i].sample(tick))
                if max(abs(v[k][tick]-x)for k,x in zip(('rx','ry','rz','tx','ty','tz','sx','sy','sz'),expected_values))>1e-9:raise ValueError('Independent actual25-body integer decode differs')
                independent_rows+=1
    def cloud(slot,tick):
        matrices=worlds(profile,native[slot],tick);out=np.empty_like(points)
        for owner in set(owners.tolist()):
            ids=np.where(owners==owner)[0];m=np.asarray(matrices[owner]);out[ids]=(points[ids]@m[:3,:3].T+m[:3,3])*audit['default_size_applied_once']
        return out
    source_proof=read(a.source_preview/'preview.json')
    source_preview_sha=sha(a.source_preview/'preview.json')
    if not(source_proof['pass_all']and source_proof['mode']=='source'and source_proof['view']==a.view and
        source_proof['frame_count']==82 and source_proof['source_sha256']==SOURCE and
        source_proof['authoring_sha256']==AUTHOR and source_proof['audit_sha256']==D.AUDIT_SHA and
        source_proof['helper_sha256']=='7628775d91fd0102fe346d12f7f6edcb38717c1ea14cce66ccdfca0f22dee101'):
        raise ValueError('Actual matching source82 view/camera required')
    if any(sha(a.source_preview/r['image'])!=r['image_sha256']for r in source_proof['records']):raise ValueError('Source camera subject RAW images changed')
    camera=source_proof['camera'];conversion=np.asarray(profile['authoring_to_runtime'],float)
    unit=float(np.linalg.norm(conversion[:,0]));basis=np.column_stack([conversion@np.asarray(camera[k])/unit for k in('right','up','direction')])
    if np.max(np.abs(basis.T@basis-np.eye(3)))>1e-6 or np.linalg.det(basis)<0:raise ValueError('Actual source camera basis is not finite proper orthonormal')
    camera_center=conversion@np.asarray(camera['center'])*audit['default_size_applied_once']
    projection_scale=384/(camera['orthographic_scale']*unit*audit['default_size_applied_once'])
    def contacts(row):return D.PARENT.contacts(row)
    low=np.full(3,np.inf);high=np.full(3,-np.inf);fingerprints={}
    for slot,row in D.MOTIONS.items():
        for tick in sorted(set(range(row['duration']+1))|set(contacts(row))):
            q=cloud(slot,tick);low=np.minimum(low,q.min(axis=0));high=np.maximum(high,q.max(axis=0));fingerprints[slot,tick]=digest(q)
    for slot,tick in [*reversed(list(fingerprints)),*fingerprints]:
        if digest(cloud(slot,tick))!=fingerprints[slot,tick]:raise ValueError('Scrambled/repeated actual native pose differs')
    out.mkdir(parents=True);ATTEMPT_OUTPUT=out;result=dict(pass_all=False,mode='packed',source_sha256=SOURCE,authoring_sha256=AUTHOR,audit_sha256=sha(a.audit),native_binary_sha256={k:author['matched30']['active_ground7'][k]['sha256']for k in D.MOTIONS},model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),helper_sha256=sha(__file__),source_fps=60,view=a.view,sequence=a.sequence,records=[],actual_native_faces=4093,original_RGBA16_tiles=list(tiles.values()),independent_integer_decoder_rows=independent_rows,view_convention='Actual source orthographic camera basis/framing mapped to native units; different rasterizers, no pixel-equality claim',default_size_applied_once=audit['default_size_applied_once'],camera_bounds=dict(low=low.tolist(),high=high.tolist()),integer_plus_contact_cloud_count=len(fingerprints),source_saved=False,schema='zangief-source41-failed-LIN-decoded-preview-v1',diagnostic_failed_LIN=True,adoption_or_native_acceptance=False,boundaries=['Complete LIN decoded319 audit FAILED; these integer movies are diagnostics and do not qualify fractional clocks','Actual own4093 model faces/four RGBA16 tiles/three native study clips; deterministic native TRS/depth raster only','Actor-local original ground motion; phase support shown; world foot synchronization unproved; no new File loader/native CPU/physics/terrain/contact/GPU/VI/live claim'])
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    def render(slot,tick,path,early=True):
        q=cloud(slot,tick)
        if digest(q)!=fingerprints[slot,tick]:raise ValueError('Render-time native pose changed')
        projected=(q-camera_center)@basis
        return raster([(v,colors[i],uv[i],textures[i])for i,v in enumerate(projected.reshape((-1,3,3)))],path,(0,1,2),low,high,f'FAILED LIN / {slot} / {tick:g}',early,projection_scale)
    for slot,row in D.MOTIONS.items():
        ticks=contacts(row)if a.sequence=='contacts'else list(range(row['duration']+1))
        for tick in ticks:
            path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');margin=render(slot,tick,path);result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],loop=row['loop'],image=path.name,image_sha256=sha(path),actual_face_count=4093,margin_pixels=margin));save()
    result['actual_source_camera']=source_proof['camera'];result['actual_source_preview_sha256']=sha(a.source_preview/'preview.json')
    first=result['records'][0];repeat=out/'repeat-first.png';render(first['slot'],first['tick'],repeat,False)
    if sha(repeat)!=first['image_sha256']:raise ValueError('First raster differs without early-depth optimization')
    if sha(author['candidate'])!=SOURCE or any(sha(PACKAGE/n)!=h for n,h in baseline.items())or sha(a.source_preview/'preview.json')!=source_preview_sha:raise ValueError('Read-only decoded preview changed source/current43/camera proof')
    result.update(pass_all=True,frame_count=len(result['records']),all_integer_and_contact_clouds_repeat_exact=True,first_raster_without_earlyZ_exact=True,repeat_first_sha256=sha(repeat));save();print(json.dumps(dict(pass_all=True,frames=len(result['records']),view=a.view,sequence=a.sequence)))
if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise

