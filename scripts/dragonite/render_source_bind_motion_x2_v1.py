"""Source-only full Idle/Walk front/side from fresh evaluated578 archives.

No native proof prerequisite and no native/predicted geometry path. Existing
source material/camera/alpha/normal/sole-guide rendering functions stay exact.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import preview as PV
from scripts.dragonite import source_bind_transport_x2_v1 as B
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import movie_motion_x2_v1 as M
from scripts.dragonite import render_motion_clouds_x2_v1 as R
from scripts.dragonite import diagnose_native_bind_v1 as W


def source_data(a):
    X.require_frozen(a.readiness);author,fit,source,cloud=B.require_samples(a.source_samples,a.study)
    protected={str(p.resolve()):D.sha(p)for p in(a.source_samples,a.source_samples.parent/'actual-source578-clouds.npz',
        a.study/'authoring.json',Path(author['candidate']),B.WITNESS)}
    return dict(author=author,source=source,source_cloud=cloud,protected=protected,
        expected_rows=[(slot,q/4)for slot,clip in X.CLIPS.items()for q in range(4*clip['duration']+1)])


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in('study','source-samples','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--view',choices=('front','side'),required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-same-scene-source-only-motion-preview-v1',pass_all=False,frames=[],mode='source',view=a.view,
        native_proof_required_or_claimed=False,source_visual_acceptance=None,GPU_or_functional_positive=None)
    try:
        data=source_data(a);payload=D.read(W.PAYLOAD)
        D.need([f['face']for f in payload['faces']]==list(range(1554)),'Actual source corner/normal face order required')
        fit,plan,_=D.prerequisites(ROOT/'artifacts/dragonite/native32-fit-v1',ROOT/'artifacts/dragonite/runtime-texture256-v1')
        material=M.source_material(data['source']['source_material_capture'],plan)
        texture=np.asarray(Image.open(plan['candidate_image']).convert('RGBA'),np.uint8)
        D.need(np.all(texture[:,:,3]==255),'Actual opaque source alpha changed')
        D.need(D.sha(R.CAMERA_RECEIPT)==R.CAMERA_SHA256,'Original fixed source camera changed')
        camera=D.read(R.CAMERA_RECEIPT);bounds=next(c['fixed_bounds']for c in camera['comparisons']if c['view']==a.view)
        yaw=0. if a.view=='front'else -np.pi/2
        for slot,clip in X.CLIPS.items():
            clip_rows=[]
            for tick in range(clip['duration']+1):
                index=data['expected_rows'].index((slot,float(tick)))
                rows=R.source_triangles(data,payload,texture,index,material)
                rendered=PV.render(rows,yaw,512,tuple(map(np.asarray,bounds)));label=slot+' '+str(tick)+' / source / '+a.view
                image=R.labeled(rendered,label);path=a.output/(slot.lower()+'-%04d.png'%tick);image.save(path)
                points=data['source_cloud']['source_native'][index]*1.25
                c,s=np.cos(yaw),np.sin(yaw);projected=points@np.asarray([[c,0,s],[0,1,0],[-s,0,c]]).T
                low,high=map(np.asarray,bounds);scale=(512-16)/max(high[1]-low[1],high[0]-low[0],1e-6)
                xs=(projected[:,0]-low[0])*scale+8;ys=(high[1]-projected[:,1])*scale+8
                D.need(min(xs.min(),ys.min(),rendered.width-1-xs.max(),rendered.height-1-ys.max())>=16,
                    'Complete source body clips original camera; no automatic reframing')
                audit=data['source']['rows'][index]
                guide=R.guide(rendered,points,{'L':data['source_cloud']['sole_L'],'R':data['source_cloud']['sole_R']},yaw,bounds,audit,label)
                gp=a.output/(slot.lower()+'-%04d-guide.png'%tick);guide.save(gp)
                row=dict(slot=slot,tick=tick,view=a.view,action=clip['action']+'-source',source_row_index=index,
                    image=path.name,sha256=D.sha(path),guide_image=gp.name,guide_sha256=D.sha(gp),full_loop_endpoint=tick==clip['duration'])
                result['frames'].append(row);clip_rows.append(row)
            D.write(a.output/(slot.lower()+'-preview.json'),dict(schema='dragonite-source-only-actual-cloud-clip-preview-v1',
                pass_all=True,source_fps=60,duration_ticks=clip['duration'],loop=clip['loop'],mode='source',view=a.view,frames=clip_rows,
                source_sha256=data['author']['candidate_sha256'],actual_source578_sha256=B.ACTUAL_CORRECTED_SOURCE578_SHA256,
                actual_source_bind_witness_sha256=B.WITNESS_SHA256,actual_native578_hi_sha256=None,actual_native578_lo_sha256=None,
                fixed_bounds=bounds,source_material_capture=data['source']['source_material_capture'],helper_sha256=D.sha(__file__),
                source_positions_normals_are_saved_evaluated_source_outputs=True,native_or_GPU_qualified=False))
        D.need(len(result['frames'])==146 and all(D.sha(p)==h for p,h in data['protected'].items()),
            'All source97+49 integer frames/endpoints and protected inputs required')
        X.require_frozen(a.readiness)
        result.update(pass_all=True,source_sha256=data['author']['candidate_sha256'],actual_source578_sha256=B.ACTUAL_CORRECTED_SOURCE578_SHA256,
            source_fps=60,all146_RAW_and_guides=True,original_camera_bounds=bounds,source_material_UV_pixels_alpha_filter_routes_retained=True,
            protected_input_RAW_sha256=data['protected'],helper_sha256=D.sha(__file__),
            boundary='Complete actual source-only CPU movie frames; source/native animation pairing, native578, GPU and live acceptance remain pending')
        D.write(a.output/'preview.json',result)
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'preview.json',result);raise


if __name__=='__main__':main()
