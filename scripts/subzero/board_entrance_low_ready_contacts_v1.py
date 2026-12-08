"""Four complete20-pose source62 contact boards; no acting approval or GIF."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero.entrance_low_ready_visual_v1 import ENTRY,CONTACTS,verify,unchanged,output_guard
from scripts.subzero.taunt_source.subzero_encode_taunt import sheet


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Root existing sole resource lease only')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('package','study-dir','render-root','output-dir'):p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args();study=args.study_dir.resolve();root=args.render_root.resolve()
    context=verify(args.package,study,study/'audit-v1/source-native-entrance-audit.json')
    folders={f'{mode}-{view}':root/f'{mode}-contacts-{view}-v1'for mode in('source','packed')for view in('front','side')}
    out=output_guard(args.output_dir,context,list(folders.values()))
    expected=[(slot,t)for slot in ENTRY for t in CONTACTS[slot]]
    if len(expected)!=20 or len(set(expected))!=20:raise ValueError('Exactly20 unique planned contact poses required')
    packets={s:sha(study/'animations'/f'{s}.bin')for s in ENTRY}
    inputs={};rows=[];out.mkdir(parents=True)
    for mode in('source','packed'):
        for view in('front','side'):
            folder=folders[f'{mode}-{view}'];mp=folder/'preview-manifest.json';raw=json.loads(mp.read_bytes());inputs[str(mp)]=sha(mp)
            if (raw['pass_all'] is not True or raw['mode']!=mode or raw['view']!=view or raw['sequence']!='contacts'
                or raw['source_sha256']!=context['summary']['visual_source62_sha256']
                or raw['visual_context']!=context['summary'] or raw['current97_RAW']!=context['view']['RAW']
                or raw['current97_source62_and_prior_negative_inputs_unchanged'] is not True
                or raw['native_entrance_screen_staging_claimed'] is not False
                or raw['minimum_margin_pixels']<40 or raw['full_family_camera_pose_count']!=122
                or raw['source_fps']!=60 or [(r['slot'],r['source_frame'])for r in raw['records']]!=expected):
                raise ValueError('Actual complete fresh20 fixed-camera contacts required: '+mode+'/'+view)
            if raw['audit_sha256'if mode=='source'else 'source_audit_sha256']!=context['summary']['fresh_strict482_sha256']:
                raise ValueError('Fresh source62 audit identity differs')
            if mode=='source':
                if (raw['actual_source_faces']!=741 or raw['repeat_order_max_vertex_delta_source_m']>1e-6
                    or raw['native_clip_hashes']!=packets):raise ValueError('Actual source geometry/repeat/payload guard incomplete')
            elif (raw['actual_native_faces']!=741 or raw['repeated_pose_clouds_exact'] is not True
                or raw['conservative_early_z_matches_full_first_frame'] is not True or raw['native_payload_sha256']!=packets):
                raise ValueError('Actual packed geometry/repeat/payload guard incomplete')
            images=[];labels=[]
            for record in raw['records']:
                image=Path(record['image']).resolve()
                if image.parent!=folder.resolve() or sha(image)!=record['sha256']:
                    raise ValueError('Exact contact image identity/path differs')
                if mode=='source'and record['actual_evaluated_prefix_once_error_native']>.003:
                    raise ValueError('Source actor prefix applied more than once')
                inputs[str(image)]=record['sha256']
                with Image.open(image)as im:images.append(im.convert('RGB'))
                labels.append(f"{record['slot']} t{record['source_frame']}")
            board=out/f'{mode}-{view}-all20.png';sheet(images,labels,board)
            rows.append(dict(mode=mode,view=view,images=20,board=str(board),sha256=sha(board),
                actual_pose_order=[list(x)for x in expected],source_manifest_sha256=inputs[str(mp)]))
    unchanged(context)
    if any(sha(Path(p))!=h for p,h in inputs.items()):raise ValueError('Board creation changed a contact input')
    report=dict(schema='subzero-current97-low-ready-source62-complete-contact-boards-v1',pass_all=True,
        visual_context=context['summary'],current97_RAW=context['view']['RAW'],readset_RAW=inputs,
        actual_RAW_contact_images=80,boards=rows,helper_sha256=sha(__file__),
        acting_approved=False,full122_frame_visual_review_or_native_entry_adoption_claimed=False,
        meaning='Complete planned contacts only; root/worker must personally judge gesture before full488 images')
    (out/'contact-boards.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(pass_all=True,contact_images=80,boards=4)),flush=True)


if __name__=='__main__':main()
