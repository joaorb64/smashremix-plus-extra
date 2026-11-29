"""Eight complete source/decoded-model front/side texture comparison views.

Orthographic, unlit CPU proxy: actual emitted three-point filter, native clamp
and alpha>8 full-coverage proxy, original source REPEAT. No RDP subpixel/sample
coverage, GPU, native matrix/LUT/player, lit-shading or live visual acceptance.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados import native_model_study_v1 as S
from scripts.gyarados.inspect_native_tile_seams import three_point


def repeated_filter(image,st):
    base=np.floor(st).astype(int);fraction=st-base;x,y=fraction[:,0:1],fraction[:,1:2];h,w=image.shape[:2]
    def fetch(dx,dy):return image[(base[:,1]+dy)%h,(base[:,0]+dx)%w].astype(float)
    a,b,c,d=fetch(0,0),fetch(1,0),fetch(0,1),fetch(1,1)
    return np.where(x+y<=1,a*(1-x-y)+b*x+c*y,d*(x+y-1)+b*(1-y)+c*(1-x))


def raster(triangles,yaw,bounds,size=640):
    # One common source-derived orthographic camera per view. No adjustment to
    # hide candidate deformation, cropping or scale mismatches.
    width=size;image=np.full((size,width,3),238,np.uint8);depth=np.full((size,width),-np.inf)
    c,s=np.cos(yaw),np.sin(yaw);rotation=np.asarray([[c,0,s],[0,1,0],[-s,0,c]])
    xmin,xmax,ymin,ymax=bounds;pixels=(size-64)/max(xmax-xmin,ymax-ymin)
    center=np.asarray([(xmin+xmax)/2,(ymin+ymax)/2]);accepted=0
    for points,st,texture,repeat in triangles:
        q=np.asarray(points)@rotation.T;screen=(q[:,:2]-center)*pixels+[width/2,size/2];screen[:,1]=size-screen[:,1]
        lo=np.maximum(np.floor(screen.min(0)).astype(int),0);hi=np.minimum(np.ceil(screen.max(0)).astype(int),[width-1,size-1])
        if np.any(lo>hi):continue
        matrix=np.column_stack((screen[0]-screen[2],screen[1]-screen[2]));det=np.linalg.det(matrix)
        if abs(det)<1e-9:continue
        xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));sample=np.c_[xx.ravel()+.5,yy.ravel()+.5]
        first=(sample-screen[2])@np.linalg.inv(matrix).T;bary=np.c_[first,1-first.sum(1)]
        inside=np.all(bary>=-1e-8,axis=1)
        if not inside.any():continue
        x=xx.ravel()[inside];y=yy.ravel()[inside];weights=bary[inside];z=weights@q[:,2]
        visible=z>=depth[y,x]-1e-6
        if not visible.any():continue
        x,y,z,weights=x[visible],y[visible],z[visible],weights[visible]
        rgba=(repeated_filter if repeat else three_point)(texture,weights@np.asarray(st))
        keep=rgba[:,3]>8
        x,y,z,rgba=x[keep],y[keep],z[keep],rgba[keep]
        image[y,x]=np.clip(np.rint(rgba[:,:3]),0,255).astype(np.uint8);depth[y,x]=z;accepted+=len(x)
    return Image.fromarray(image),dict(covered_pixels=int(np.isfinite(depth).sum()),accepted_triangle_samples=accepted,
        camera_rotation=rotation.tolist(),source_derived_bounds=list(map(float,bounds)),pixels_per_world_unit=float(pixels),
        backface_culling=False,alpha_full_coverage_threshold=8,depth_compare='greater-or-equal at1e-6 CPU coplanar epsilon')


def main():
    S.lease();p=argparse.ArgumentParser(description=__doc__)
    for key in('model','audit','fit','fit-review','textures','periodic','material-review','source-binding','output'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='gyarados-full5598-source-GBI-eight-unlit-CPU-views-v1',pass_CPU_render=False,
        accepted_visual_fit=False,native_LUT_or_GPU_or_live_verified=False)
    try:
        audit=S.pinned(a.audit/'byte-cache-audit.json',S.BYTE_AUDIT_POSITIVE,'actual independent emitted byte/cache audit')
        model=S.pinned(a.model/'native-model.json',S.EMISSION_POSITIVE,'actual complete model emission')
        S.need(audit['pass_byte_cache_audit'] and audit['actual_emission_sha256']==S.EMISSION_POSITIVE and model['pass_emission'],
            'Actual complete audited model required')
        _,geometry,inputs=S.fit_inputs(a.fit,a.fit_review)
        _,program,packet,st,more=S.texture_inputs(a.textures,a.periodic,a.material_review);inputs.update(more)
        bridge=S.pinned(a.source_binding,S.SOURCE_BRIDGE_POSITIVE,'actual source face bridge')
        inputs.update(audit['actual_input_RAW_sha256']);inputs[str(a.audit/'byte-cache-audit.json')]=S.BYTE_AUDIT_POSITIVE
        S.need(all(S.sha(q)==h for q,h in inputs.items()),'Actual completed cloud/source/model inputs changed')
        dae=program['original5598_triangles'];by_dae={r['DAE_face']:r for r in bridge['faces']}
        source_points=[]
        for face in dae:
            b=by_dae[face['face']];ids=geometry['tris'][b['Blender_face']][1]
            source_points.append(np.asarray([geometry['pos'][ids[b['DAE_to_Blender_corners'][k]]]for k in range(3)])*2.5)
        reference=np.concatenate(source_points);images=[]
        source_images=S.original_source_images()
        for costume in('normal','shiny'):
            entry=audit['pairs'][costume];cloud=Path(entry['clouds']);S.need(S.sha(cloud)==entry['clouds_sha256'],'Actual decoded cloud archive changed')
            with np.load(cloud,allow_pickle=False)as z:
                S.need(set(z.files)=={'world','source','normal','st','material','face','pass_id'} and z['world'].shape==(6943,3,3),
                    'Actual lossless complete decoded clouds required')
                world=z['world'].copy();coords=z['st'].copy();materials=z['material'].copy()
            originals={};tiles={}
            for region in('BodyA1','BodyB1','Eye1','Iris1'):
                path,expected=source_images[costume,region]
                originals[region]=np.asarray(Image.open(path).convert('RGBA'));inputs[str(path.resolve())]=expected
            for row in program['packets']:
                if row['costume']==costume:tiles[(row['material'],str(row['tile']))]=S.decode_packet(packet,row)[0]
            original_tris=[]
            for face,points in zip(dae,source_points):
                image=originals[face['material']];uv=np.asarray(face['original_UV']);uv[:,1]=1-uv[:,1];uv*=np.asarray(image.shape[1::-1])
                original_tris.append((points,uv,image,True))
            actual_tris=[(points,uv,tiles[tuple(material)],False)for points,uv,material in zip(world,coords,materials)]
            for view,yaw in(('front',0.),('side',np.pi/2)):
                c,s=np.cos(yaw),np.sin(yaw);rot=np.asarray([[c,0,s],[0,1,0],[-s,0,c]]);q=reference@rot.T
                bounds=[q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()]
                for kind,triangles in(('source-original-PNG',original_tris),('actual-decoded-GBI',actual_tris)):
                    image,camera=raster(triangles,yaw,bounds);draw=ImageDraw.Draw(image)
                    draw.text((12,12),f'Gyarados male {costume} {kind} {view}',fill=(20,20,20))
                    draw.text((12,29),'Size2.5 once / unlit three-point CPU proxy / native LUT+GPU pending',fill=(20,20,20))
                    path=out/(costume+'-'+kind+'-'+view+'.png');image.save(path)
                    images.append(dict(costume=costume,kind=kind,view=view,path=str(path.resolve()),sha256=S.sha(path),camera=camera))
        S.need(len(images)==8 and all(S.sha(q)==h for q,h in inputs.items()),'All8 complete views/input preservation required')
        result.update(pass_CPU_render=True,helper_sha256=S.sha(__file__),actual_byte_audit_sha256=S.BYTE_AUDIT_POSITIVE,
            actual_emission_sha256=S.EMISSION_POSITIVE,images=images,actual_input_RAW_sha256=inputs,
            source5598_faces_per_costume=True,native6943_actual_draw_passes_per_costume=True,
            source_png_pixels_unchanged=True,world_dimensions_and_Size_once_preserved=True,
            exact_native_packet_filter_clamp_alpha_words_audited_separately=True,
            limitations=['Orthographic unlit CPU texture comparison, no native/player matrices',
                'Float64 triangular three-point and alpha>8 full-coverage proxy; RDP fixed-point coverage/depth/lighting unverified',
                'Actual runtime HIDDEN/NULL/NOTEXTURE/electric preload policy, motion and costume dispatch remain pending'])
        S.write(out/'CPU-eight-views.json',result)
    except BaseException:
        result['exception']=traceback.format_exc();S.write(out/'CPU-eight-views.json',result);raise


if __name__=='__main__':main()
