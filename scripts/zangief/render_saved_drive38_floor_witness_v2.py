"""Eight captured-source/packed vertex-cloud floor witnesses, with no new pose.

Reads the preserved negative arrays only. Orthographic dots show ownership and
coordinates; triangle connectivity, occlusion, GPU visibility and acting are not
evaluated. Size1.05 is already present in the captured world coordinates.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'artifacts/zangief/drive38-shin-clearance-preparation-v1/study-v1'
PINS = {
    BASE/'shin-clearance-study.json': '78d9edd3543c41b8ca36f506a9bb467d13bd76d2892e159bfc97c80e288fae7f',
    BASE/'source-and-baseline-clouds.npz': '2f61a2981c901ed0fc7a36dda103c67b05da544a29dffb1edb892d3d5bb53c5a',
    BASE/'point-identity.json': '4cfe871fbad2d3ce145c2d01d9e5b1c83f35421d944d1e27b5def7fa13b72fd7',
    ROOT/'artifacts/zangief/ground-drive-source38-prefix18-v2/source-native-ground-audit.json': '3cc9c7a51d47763a030ca2ec256f05e3e72a4212b50270829488c6e3ad559f49',
}
EXPECTED = [('GROUND_DASH',7.25),('GROUND_DASH',14.5),('GROUND_DASH',21.75),
            ('GROUND_RUN',5.),('GROUND_RUN',15.),('GROUND_BRAKE',7.5),
            ('GROUND_BRAKE',15.),('GROUND_BRAKE',22.5)]
# Exact prefix/study TOTAL subjects differ only in their existing final bits.
# Preserve both literal negative measurements; no geometric tolerance changes.
TOTAL_PAIRS = [(1.173151633723373, 1.1731516337233745), (1.2027114777855863, 1.2027114777855836), (1.232265894906554, 1.2322658949065535), (1.4139247097259253, 1.4139247097259204), (1.2148756431960306, 1.2148756431960266), (1.2059392265963333, 1.205939226596336), (1.1053504537402978, 1.1053504537402963), (0.982673937358726, 0.9826739373587255)]
COLORS = {'other':(194,198,201),'shin.L':(40,100,195),
          'shin.R':(195,60,55),'foot.L':(20,135,95),'foot.R':(20,135,95)}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe(path):
    path = Path(path).absolute()
    for part in (*reversed(path.parents), path):
        if os.path.lexists(part):
            st = part.lstat()
            need(not part.is_symlink() and not getattr(st,'st_file_attributes',0)&0x400,
                 'Reparse path rejected: '+str(part))
    return path


def panel(draw, box, cloud, identity, marked, axis, bounds, title, font):
    x0,y0,x1,y1 = box; left,right,low,high = bounds
    pad = 28
    scale = min((x1-x0-2*pad)/(right-left), (y1-y0-75)/(high-low))
    ox = (x0+x1)/2; oy = y1-30
    def project(point):
        return (ox+(float(point[axis])-(left+right)/2)*scale,
                oy-(float(point[1])-low)*scale)
    draw.rectangle(box,fill=(248,249,250),outline=(160,166,170),width=1)
    draw.text((x0+10,y0+8),title,fill=(20,25,30),font=font)
    draw.text((x0+10,y0+27),'X/Y front' if axis==0 else 'Z/Y side',fill=(80,85,90),font=font)
    for value in range(math.ceil(low/50)*50,math.floor(high/50)*50+1,50):
        py=project((0,value,0))[1]
        draw.line((x0+2,py,x1-2,py),fill=(224,227,229),width=1)
        draw.text((x0+4,py+2),str(value),fill=(140,145,150),font=font)
    floor=project((0,0,0))[1]; bound=project((0,-2,0))[1]
    draw.rectangle((x0+2,floor,x1-2,min(y1-2,bound)),fill=(246,222,220))
    for selected in ('other','foot.L','foot.R','shin.L','shin.R'):
        for point,record in zip(cloud,identity):
            bone=record['bone'] if record['bone'] in COLORS else 'other'
            if bone!=selected or not low<=point[1]<=high or not left<=point[axis]<=right:
                continue
            x,y=project(point)
            if x0+2<=x<=x1-2 and y0+51<=y<=y1-2:
                draw.ellipse((x-1,y-1,x+1,y+1),fill=COLORS[selected])
    draw.line((x0+2,floor,x1-2,floor),fill=(30,35,40),width=2)
    draw.line((x0+2,bound,x1-2,bound),fill=(185,25,35),width=1)
    x,y=project(cloud[marked]);draw.ellipse((x-5,y-5,x+5,y+5),fill=(255,215,40),outline=(10,10,10),width=2)
    draw.text((x0+10,y1-22),'floor0 black; limit-2 red; yellow=min',fill=(40,45,50),font=font)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    out=safe(args.output)
    need(not os.path.lexists(out) and out.is_relative_to(ROOT/'artifacts/zangief') and
         not any(out.is_relative_to(p.parent) for p in PINS), 'Fresh disjoint Zangief artifact output required')
    for path,digest in PINS.items():
        need(sha(safe(path))==digest,'Captured witness input changed: '+str(path))
    study=json.loads((BASE/'shin-clearance-study.json').read_bytes())
    prefix=json.loads(next(p for p in PINS if p.name=='source-native-ground-audit.json').read_bytes())
    identity=json.loads((BASE/'point-identity.json').read_bytes())
    need(study['diagnostic_completed'] is True and study['source_Action_scene_or_packet_saved'] is False and
         study['source_sha256']==prefix['source_sha256']=='1f7206f788443d1aef10eadaafe41895320ce37776b1c37b02ab6979180f6a9f' and
         study['actual_negative_audit_sha256']==PINS[next(p for p in PINS if p.name=='source-native-ground-audit.json')],
         'Exact preserved negative source38 subject required')
    need([(r['slot'],r['tick'])for r in study['rows']]==EXPECTED and
         [(r['slot'],r['tick'])for r in prefix['violations']]==EXPECTED and len(identity)==12279,
         'Exact8 failed poses/12279 captured vertex identities required')
    need(study['units']['Size_applied_once']==prefix['default_size_applied_once'] and
         study['units']['floor_bound_world']==-2.,'Captured units/floor contract differs')
    captured=[]
    with np.load(BASE/'source-and-baseline-clouds.npz',allow_pickle=False)as archive:
        owner=archive['owner_ids']
        need(owner.shape==(12279,) and np.array_equal(owner,np.array([r['owner']for r in identity])),
             'Archive owner identities differ')
        for i,(row,failed)in enumerate(zip(study['rows'],prefix['violations'])):
            source=np.array(archive[f'row{i}_saved_source'],copy=True)
            packed=np.array(archive[f'row{i}_saved_packed'],copy=True)
            for kind,cloud,key in [('source',source,'saved_source_minimum'),('packed',packed,'original_packed_minimum')]:
                minimum=row[key]; index=minimum['point_index']
                need(cloud.shape==(12279,3) and cloud.dtype==np.float64 and np.isfinite(cloud).all(),
                     'Captured finite float64 cloud shape differs')
                need(max(abs(float(a)-float(b))for a,b in zip(cloud[index],minimum['point']))<1e-9 and
                     abs(float(np.min(cloud[:,1]))-minimum['minimum_world_y'])<1e-9 and
                     identity[index]['owner']==minimum['owner'] and identity[index]['vertex']==minimum['vertex'] and
                     identity[index]['bone']==minimum['bone'], 'Captured minimum identity/position differs')
            need(abs(row['original_packed_minimum']['minimum_world_y']-failed['absolute_floor'])<1e-9 and
                 (failed['TOTAL'],row['original_TOTAL'])==TOTAL_PAIRS[i],
                 'Actual8 prefix floor/paired TOTAL anchors differ')
            captured.append((source,packed))
    if args.preflight_only:
        print(json.dumps(dict(passed=True,preflight_only=True,poses=8,paired_TOTAL_values=TOTAL_PAIRS,
            all_array_minimum_floor_and_owner_checks_passed=True,output_created=False)),flush=True)
        return
    out.mkdir(parents=True,exist_ok=False)
    font=ImageFont.load_default(size=14); title_font=ImageFont.load_default(size=20)
    low_indices=np.array([i for i,r in enumerate(identity)if r['bone'] in ('shin.L','shin.R','foot.L','foot.R')])
    records=[]; thumbnails=[]
    for i,((source,packed),row)in enumerate(zip(captured,study['rows'])):
        image=Image.new('RGB',(1760,1000),(255,255,255));draw=ImageDraw.Draw(image)
        draw.text((18,12),f"{row['slot']} clock {row['tick']:g}: captured lower-leg vertex clouds",fill=(10,15,20),font=title_font)
        draw.text((18,42),'Blue shin.L / red shin.R / green feet. World coordinates already include Size1.05 once.',fill=(45,50,55),font=font)
        draw.text((18,63),'Saved-data geometry diagnostic: dots, no triangle/occlusion/GPU or new-pose evaluation.',fill=(45,50,55),font=font)
        both=np.concatenate((source[low_indices],packed[low_indices]))
        low=min(-12.,float(np.min(both[:,1]))-12);high=float(np.max(both[:,1]))+15
        for n,(kind,cloud,axis,key)in enumerate((('Source',source,0,'saved_source_minimum'),
            ('Packed',packed,0,'original_packed_minimum'),('Source',source,2,'saved_source_minimum'),
            ('Packed',packed,2,'original_packed_minimum'))):
            left,right=float(np.min(both[:,axis]))-15,float(np.max(both[:,axis]))+15
            minimum=row[key]
            panel(draw,(10+n*438,100,438+n*438,940),cloud,identity,minimum['point_index'],axis,
                  (left,right,low,high),f"{kind}: minY={minimum['minimum_world_y']:.5f}",font)
        minimum=row['original_packed_minimum']
        draw.text((18,963),f"Packed minimum owner {minimum['owner']} {minimum['bone']}, vertex {minimum['vertex']}; original TOTAL={row['original_TOTAL']:.6f}.",fill=(30,35,40),font=font)
        path=out/f'{i:02d}-{row["slot"]}-{row["tick"]:g}.png';image.save(path)
        thumb=image.copy();thumb.thumbnail((1320,750));thumbnails.append(thumb)
        records.append(dict(slot=row['slot'],tick=row['tick'],source_minimum=row['saved_source_minimum'],
            packed_minimum=minimum,original_TOTAL=row['original_TOTAL'],
            actual_prefix_TOTAL=TOTAL_PAIRS[i][0],recomputed_study_TOTAL=TOTAL_PAIRS[i][1],
            TOTAL_difference=TOTAL_PAIRS[i][1]-TOTAL_PAIRS[i][0],image=path.name,image_sha256=sha(path)))
    boards=[]
    for page in range(2):
        board=Image.new('RGB',(1320,3000),(255,255,255))
        for row,thumb in enumerate(thumbnails[page*4:page*4+4]):board.paste(thumb,(0,row*750))
        path=out/f'board-{page+1}.png';board.save(path);boards.append(dict(path=path.name,sha256=sha(path)))
    need(all(sha(path)==digest for path,digest in PINS.items()),'Consumed saved-data witness input changed')
    result=dict(schema='zangief-source38-eight-failed-floor-vertex-cloud-witness-v2',passed=True,
        source_sha256=study['source_sha256'],source_author_sha256=study['author_sha256'],
        input_RAW={str(p):h for p,h in PINS.items()},helper_sha256=sha(__file__),poses=8,
        captured_vertices_per_cloud=12279,coordinate_transforms_applied=0,Size_applied_again=False,
        source_or_scene_or_packet_or_physics_changed=False,new_pose_evaluated=False,
        triangle_connectivity_or_visible_surface_GPU_or_acting_accepted=False,
        rows=records,boards=boards,RAW_images=10,plot_scope='Orthographic captured vertex positions/ownership and floor only.')
    report=out/'witness.json';report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,poses=8,RAW_images=10,report=str(report),report_sha256=sha(report))),flush=True)


if __name__=='__main__':
    main()
