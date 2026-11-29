"""Actual classic5295 native faces/16 RGBA16 tiles; original quiet unbound arrival study.

Decoded ordinary body at native integer clocks. No voice, VI/GPU, world physics
or compiled new animation execution is implied by this deterministic raster.
"""
import argparse,hashlib,json,os,sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file());sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.native_recovery import local,triangles
from scripts.drmundo.render_motions_packed import render
from scripts.drmundo.entrance_study_data_v1 import MENU, MARKERS
PACKAGE=ROOT/'extra_characters/DrMundo'
CONTACTS=(0,1,6,12,25,34,45,54,60)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing single outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--sequence',choices=('contacts','all'),required=True);p.add_argument('--view',choices=('front','side'),required=True);p.add_argument('--slot',choices=tuple(MENU),required=True);a=p.parse_args();folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every actual packed preview')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));spec=MENU[a.slot];DURATION=spec['duration_ticks'];CONTACTS=sorted(set(MARKERS[a.slot].values())|{1,DURATION-1});binary=folder/'animations'/(a.slot+'.bin');baseline=author['baseline265_RAW']
    if not audit['pass_all']or audit['quarter_count']!=482 or audit['actual_faces']!=5295 or audit['source_sha256']!=author['candidate_sha256']or sha(author['candidate'])!=author['candidate_sha256']or audit['authoring_sha256']!=sha(folder/'authoring.json')or sha(binary)!=author['new_animation_reports'][a.slot]['report']['sha256']or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Exact saved-source/full5295 audit/265 inputs required')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']]);actual=Counter();expected=Counter()
    for j in detail['joints']:
        if j.dl is None or fighter.char[j.dl]==0xDF:continue
        expected.update((j.index,tuple((tuple(q),tuple(c))for q,c in tri))for tri in triangles(fighter.char,j.dl,profile['donor']['character']['table_head']))
    for tri in geometry.tris:actual[tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners)]+=1
    if len(geometry.tris)!=5295 or actual!=expected or sha(PACKAGE/'character.bin')!=audit['model_sha256']:raise ValueError('Actual5295 native walker/face/color identity differs')
    materials={};tiles={}
    for key,desc in geometry.materials.items():
        if not desc['tex_on']:materials[key]=None;continue
        width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,bits=desc['tile'];offset=desc['img']
        if(fmt,bits)!=(0,2)or offset is None or not 1<=width*height<=2048:raise ValueError('Actual native selected RGBA16 tile contract differs')
        materials[key]=MF.decode_texture(fighter.char,offset,fmt,bits,width,height,desc['pal']);tiles[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(fighter.char[offset:offset+width*height*2]).hexdigest())
    if len(tiles)!=16:raise ValueError('All16 original classic source tiles required')
    corners=[c for tri in geometry.tris for c in tri.corners];points=np.asarray([c[1]for c in corners],float);owners=np.asarray([c[0]for c in corners]);groups={i:np.where(owners==i)[0]for i in set(owners.tolist())};colors=[np.asarray([c[4]for c in tri.corners],float)for tri in geometry.tris];uv=[np.asarray([(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],float)for tri in geometry.tris];surfaces=[materials[tri.material]for tri in geometry.tris];tracks=decode_tracks(binary.read_bytes(),26);size=audit['default_size_applied_once']
    def cloud(tick):
        matrices=[]
        for j in profile['joints']:
            m=np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))));matrices.append(m if j['parent']is None else matrices[j['parent']]@m)
        out=np.empty_like(points)
        for i,indices in groups.items():m=matrices[i];out[indices]=(points[indices]@m[:3,:3].T+m[:3,3])*size
        return out
    def digest(q):return hashlib.sha256(q.astype('>f8').tobytes()).hexdigest()
    low=np.full(3,np.inf);high=np.full(3,-np.inf);fingerprints={}
    for tick in range(DURATION+1):q=cloud(tick);low=np.minimum(low,q.min(axis=0));high=np.maximum(high,q.max(axis=0));fingerprints[tick]=digest(q)
    timeline=list(CONTACTS)if a.sequence=='contacts'else list(range(DURATION+1))
    for tick in[*reversed(timeline),*timeline]:
        if digest(cloud(tick))!=fingerprints[tick]:raise ValueError('Repeated packed cloud differs')
    def rows(tick):
        q=cloud(tick)
        if digest(q)!=fingerprints[tick]:raise ValueError('Render-time actual native cloud differs')
        q=q.reshape((-1,3,3));return[(q[i],colors[i],uv[i],surfaces[i])for i in range(5295)]
    axes=(0,1,2)if a.view=='front'else(2,1,0)
    def render_at(tick,path,early_z=True):
        margin=render(rows(tick),path,axes,low,high,f'Classic Mundo entrance study / {a.slot} / actual packed / tick{tick} / {a.view}',early_z=early_z)
        if margin<40-1e-6:raise ValueError('Actual packed cloud violates fixed40px margin')
        with Image.open(path)as raw:picture=raw.convert('RGB')
        draw=ImageDraw.Draw(picture);draw.rectangle((0,picture.height-42,picture.width,picture.height),fill=(29,36,47));draw.text((12,picture.height-32),'Actual5295 / held cleaver104 / original RGBA16 tiles16',fill=(200,210,225));draw.text((12,picture.height-17),'Quiet actor study; native VI/audio/gameplay omitted',fill=(180,195,210));picture.save(path);return margin
    out.mkdir(parents=True);records=[];report=dict(pass_all=False,mode='packed',source=author['candidate'],source_sha256=author['candidate_sha256'],authoring_sha256=sha(folder/'authoring.json'),source_audit_sha256=sha(a.audit),native_animation_sha256=sha(binary),model_sha256=sha(PACKAGE/'character.bin'),profile_sha256=sha(PACKAGE/'profile.json'),source_fps=60,duration_ticks=DURATION,loop=spec['loop'],slot=a.slot,sequence=a.sequence,view=a.view,view_convention='native frontXY / sideZY; side heading may oppose Blender camera',records=records,actual_native_faces=5295,actual_held_cleaver_faces=104,original_rgba16_tiles=list(tiles.values()),camera_fitted_over_all_integer_poses=True,default_actor_size_applied_once=size,source_saved=False,native_callbacks_parser_VI_and_gameplay_not_shown=True,live_gameplay_verified=False)
    def save():(out/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    save()
    for index,tick in enumerate(timeline):
        path=out/f'frame-{index:03}.png';margin=render_at(tick,path);records.append(dict(frame=index,slot=a.slot,source_frame=tick,image=str(path),sha256=sha(path),margin_pixels=margin));save()
    repeat=out/'repeat-first.png';render_at(timeline[0],repeat,early_z=False)
    if sha(repeat)!=records[0]['sha256']:raise ValueError('First actual raster differs without early-Z')
    if sha(author['candidate'])!=author['candidate_sha256']or sha(binary)!=author['new_animation_reports'][a.slot]['report']['sha256']or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only packed render changed source/native/canonical inputs')
    report.update(pass_all=True,minimum_margin_pixels=min(r['margin_pixels']for r in records),repeated_pose_clouds_exact=True,repeat_first_png_sha256=sha(repeat),early_z_first_raster_exact=True,all_inputs_unchanged=True);save();print(json.dumps(dict(images=len(records),actual_faces=5295,margin=report['minimum_margin_pixels'])))


if __name__=='__main__':main()
