"""Actual packed Rodman body/held variant, fixed camera, nearest RGBA16 texels.

Character-owned raster adapted from the repository's deterministic depth-buffer
preview algorithm. Actor-local original kit study only; no new compiled File,
MIPS/player/world travel/opponent/collision/VI/GPU acceptance is implied.
"""
import argparse,hashlib,json,math,os,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.rodman.kit_data import KIT
PACKAGE=ROOT/'extra_characters/Rodman'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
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
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image);draw.text((8,8),label,fill=(240,245,255));draw.text((8,size-29),'Actual packed actor / phase-bounded held basketball',fill=(200,210,225));draw.text((8,size-15),'Native world movement, contact, VI/GPU omitted',fill=(180,195,210));image.save(path);return margin


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--view',choices=('front','side'),required=True);p.add_argument('--sequence',choices=('contacts','all'),required=True);a=p.parse_args();folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every packed preview')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));baseline=author['canonical54_RAW']
    if not audit['pass_all'] or audit['quarter_rows']!=637 or audit['source_sha256']!=author['candidate_sha256'] or audit['authoring_sha256']!=sha(folder/'authoring.json') or sha(author['candidate'])!=author['candidate_sha256'] or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Exact saved source/full strict637 proof/current54 required')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];geometries={}
    for visible in (False,True):
        geometries[visible],_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,manifest['basketball']['held_display'] if visible and j.index==12 else j.dl) for j in hi['joints']])
        if len(geometries[visible].tris)!=(1968 if visible else 1744):raise ValueError('Actual native body/held224 variant topology differs')
    tiles={};geometry_rows={}
    for visible,g in geometries.items():
        materials={}
        for key,desc in g.materials.items():
            if not desc['tex_on']:materials[key]=None;continue
            width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,bits=desc['tile'];offset=desc['img']
            if (fmt,bits)!=(0,2) or offset is None or not 1<=width*height<=2048:raise ValueError('Actual selected Rodman RGBA16 tile differs')
            materials[key]=MF.decode_texture(fighter.char,offset,fmt,bits,width,height,desc['pal']);tiles[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(fighter.char[offset:offset+width*height*2]).hexdigest())
        geometry_rows[visible]=dict(points=np.asarray([c[1] for t in g.tris for c in t.corners],float),owners=np.asarray([c[0] for t in g.tris for c in t.corners],int),colors=[np.asarray([c[4] for c in t.corners],float) for t in g.tris],uv=[np.asarray([(c[3][0]-t.tile_ul[0],c[3][1]-t.tile_ul[1]) for c in t.corners],float) for t in g.tris],textures=[materials[t.material] for t in g.tris])
    native={};independent_rows=0
    for slot,row in KIT.items():
        binary=folder/'animations'/(slot+'.bin')
        if sha(binary)!=audit['native_binary_sha256'][slot]:raise ValueError('Audited actual packed payload changed: '+slot)
        data=binary.read_bytes();native[slot]=decode_tracks(data,26);independent=FT.load(fighter,data,0,1)
        if independent['frames']!=row['duration']+1 or independent['loop']:raise ValueError('Actual independent finite timeline differs')
        for tick in range(row['duration']+1):
            for i in range(25):
                actual=tuple(independent['values'][f'joint_{i:02d}'][k][tick] for k in ('rx','ry','rz','tx','ty','tz','sx','sy','sz'))
                if max(abs(x-y) for x,y in zip(actual,unpack_pose(native[slot][i].sample(tick))))>1e-5:raise ValueError('Independent native25-node integer decode differs')
                independent_rows+=1
    def cloud(slot,tick):
        mark=KIT[slot]['markers'];visible=mark.get('BALL_SHOW',math.inf)<=tick<mark.get('BALL_HIDE',-math.inf);g=geometry_rows[visible];m=[]
        for j in profile['joints']:
            v=unpack_pose(native[slot][j['index']].sample(tick));local=np.eye(4);local[:3,:3]=MF.rot_zyx(*v[:3])@np.diag(v[6:]);local[:3,3]=v[3:6];m.append(local if j['parent'] is None else m[j['parent']]@local)
        points=np.empty_like(g['points'])
        for owner in set(g['owners'].tolist()):
            ids=np.where(g['owners']==owner)[0];points[ids]=(g['points'][ids]@m[owner][:3,:3].T+m[owner][:3,3])*audit['default_size_applied_once']
        return points,visible
    low=np.full(3,np.inf);high=np.full(3,-np.inf);fingerprints={}
    for slot,row in KIT.items():
        markers=row['markers'];contacts={0,row['duration'],markers['HIT_ON'],(markers['HIT_ON']+markers['HIT_OFF'])/2,markers['HIT_OFF']}
        for tick in sorted(set(range(row['duration']+1))|contacts):
            points,visible=cloud(slot,tick);low=np.minimum(low,points.min(axis=0));high=np.maximum(high,points.max(axis=0));fingerprints[slot,tick]=(digest(points),visible)
    for slot,tick in [*reversed(list(fingerprints)),*fingerprints]:
        points,visible=cloud(slot,tick)
        if (digest(points),visible)!=fingerprints[slot,tick]:raise ValueError('Repeated actual native pose/held phase differs')
    out.mkdir(parents=True);result=dict(pass_all=False,mode='packed',source_sha256=author['candidate_sha256'],authoring_sha256=sha(folder/'authoring.json'),audit_sha256=sha(a.audit),native_binary_sha256=audit['native_binary_sha256'],model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),helper_sha256=sha(__file__),source_fps=60,view=a.view,sequence=a.sequence,records=[],actual_body_faces=1744,actual_held_variant_faces=1968,actual_ball_faces=224,original_RGBA16_tiles=list(tiles.values()),independent_integer_decoder_rows=independent_rows,view_convention='Native frontXY / sideZY; no cross-camera pixel equality claim',default_size_applied_once=audit['default_size_applied_once'],camera_bounds=dict(low=low.tolist(),high=high.tolist()),integer_plus_contact_cloud_count=len(fingerprints),source_saved=False,world_physics_collision_compiled_newFile_VI_GPU_not_proven=True)
    def save():(out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    def render(slot,tick,path,early_z=True):
        points,visible=cloud(slot,tick)
        if (digest(points),visible)!=fingerprints[slot,tick]:raise ValueError('Render-time native cloud differs')
        g=geometry_rows[visible];points=points.reshape((-1,3,3));rows=[(q,g['colors'][i],g['uv'][i],g['textures'][i]) for i,q in enumerate(points)];margin=raster(rows,path,(0,1,2) if a.view=='front' else (2,1,0),low,high,f'Rodman {slot} / {tick:g} / actual packed',early_z);return margin,visible
    for slot,row in KIT.items():
        markers=row['markers'];ticks=sorted({0,row['duration'],markers['HIT_ON'],(markers['HIT_ON']+markers['HIT_OFF'])/2,markers['HIT_OFF']}) if a.sequence=='contacts' else list(range(row['duration']+1))
        for tick in ticks:
            path=out/(slot.lower()+'-'+str(len(result['records'])).zfill(4)+'.png');margin,visible=render(slot,tick,path);result['records'].append(dict(slot=slot,tick=tick,duration_ticks=row['duration'],image=path.name,image_sha256=sha(path),held_ball_visible=visible,actual_face_count=1968 if visible else 1744,margin_pixels=margin));save()
    first=result['records'][0];repeat=out/'repeat-first.png';render(first['slot'],first['tick'],repeat,False)
    if sha(repeat)!=first['image_sha256']:raise ValueError('First raster differs when early-depth optimization is disabled')
    if sha(author['candidate'])!=author['candidate_sha256'] or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only packed preview changed protected input')
    result.update(pass_all=True,frame_count=len(result['records']),all163_integer_clouds_repeat_exact=True,first_raster_without_earlyZ_exact=True,repeat_first_sha256=sha(repeat));save();print(json.dumps(dict(pass_all=True,frames=len(result['records']),view=a.view,sequence=a.sequence)))


if __name__=='__main__':main()
