"""Source54 pose and paired HOST COUNTERFACTUAL review; no native execution.

The preserved processed model supplies presentation geometry/materials. The
candidate scene's readback matrices supply poses, never a native acceptance.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R
from scripts.bomberman import render_native_capture_pair_v1 as P
from scripts.bomberman import render_native_capture_pair_v3 as ADAPTER
from scripts.bomberman import hurt_audio_contract_v2 as V2

AUTHOR_PATH='scripts/bomberman/study_captured_torso_tuck_v1.py'
AUTHOR_SHA='27068b4b434c831dd0190133138ec49b3c1fd9a8b52321e12897fe7b4e8aa13c'
AUTHOR_RECEIPT_SHA='4f14ffc45d18ec510e18fc289af9d08ac9dd5a6ab21ec171232cf8ecdd8d799e'
SAMPLER_PATH='scripts/bomberman/sample_captured_torso_tuck_v1.py'
SAMPLER_SHA='da38fbf8bca5f5d242a3a6179b33643f0a60c954f74be2fccc5c6264d7535f8f'
NATIVE_SHA='e471793e0792d263a0b4319d0ab6ca06916e0c4c9810e86d0a18a1d50701a921'
BASE_PREVIEW_SHA='f13a5ff0203fabef1f63ee2090987492f2fb2b4a9764a3c4184ce2ef0ad03cbc'
VIEWS={'world-yaw0':0.,'world-yaw90':math.pi/2,'world-yaw45':math.pi/4}
SIZE=320
HELPERS=('scripts/bomberman/render_captured_torso_tuck_v2.py',AUTHOR_PATH,SAMPLER_PATH,
    'scripts/bomberman/render_preview.py','scripts/bomberman/render_native_capture_pair_v1.py',
    'scripts/bomberman/render_native_capture_pair_v3.py','scripts/bomberman/hurt_audio_contract_v2.py',
    'scripts/ssb64_model/model_files.py','scripts/ssb64_model/preview.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(value,message):
    if not value:
        raise ValueError(message)


def path(value,missing=False):
    p=Path(value)
    return V2.chain(p if p.is_absolute() else Path.cwd()/p,missing=missing)


def hashes(folder):
    return {n:sha(b) for n,b in V2.snapshot(folder,4096).items()}


def source_pose(local,f,top=None,top_sx=1.):
    """Transient native-prefix composition only; no source carrier/reparenting."""
    local={n:np.array(m,dtype=float) for n,m in local.items()}
    need(all(m.shape==(4,4) and np.isfinite(m).all() for m in local.values()),'Finite full source matrices required')
    prefix=local['TransN']@local['XRotN']
    top=np.eye(4) if top is None else top
    prefix_sx=float(np.linalg.norm(local['TransN'][:3,0])*np.linalg.norm(local['XRotN'][:3,0]))
    world,scales=[],[]
    for j in f.details['hi']['joints']:
        m=local[f'joint_{j.index:02d}']
        world.append(top@prefix@m if j.parent is None else world[j.parent]@m)
        scales.append(float(np.linalg.norm(m[:3,0]))*(top_sx*prefix_sx if j.parent is None else scales[j.parent]))
    return np.array(world),np.array(scales)


def title(image,text,counterfactual=False,observed_baseline=False):
    plate=Image.new('RGB',(image.width,image.height+38),(20,20,20))
    plate.paste(image,(0,38));draw=ImageDraw.Draw(plate)
    draw.text((5,3),text,fill='white')
    line=('HOST COUNTERFACTUAL / NOT native' if counterfactual else
          'Observed native pose / derived CPU / NOT GPU' if observed_baseline else
          'Saved source pose / native mesh / NOT GPU')
    draw.text((5,20),line,fill=(255,110,70) if counterfactual else (255,215,80))
    return plate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source-package','study','samples','capture','native-control','native-preview','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--author-receipt-sha256',required=True)
    parser.add_argument('--samples-sha256',required=True)
    args=parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    source,study,capture,native_path,media,out=(path(args.source_package),path(args.study),path(args.capture),
        path(args.native_control),path(args.native_preview),path(args.output,True))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own visual output required')
    sample_folder=path(args.samples)
    for protected in (source,study,sample_folder,capture,native_path.parent,media):
        need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),
             'Preview overlaps protected evidence')
    author_path=path(study/'capture-body-study.json')
    author_raw=author_path.read_bytes();native_raw=native_path.read_bytes();preview_raw=path(media/'paired-preview.json').read_bytes()
    need(sha(author_raw)==args.author_receipt_sha256==AUTHOR_RECEIPT_SHA and sha(native_raw)==NATIVE_SHA
         and sha(preview_raw)==BASE_PREVIEW_SHA,'Exact actual author/native/presentation receipts required')
    author,native,preview=map(json.loads,(author_raw,native_raw,preview_raw))
    need(author['schema']=='bomberman-original53-captured-torso90-neck15-source-study-v1'
         and author['passed'] is True and author['source_saved'] is True and author['source_Actions']==54,
         'Actual saved source54 must pass before review')
    need(author['helpers'][AUTHOR_PATH]==AUTHOR_SHA and sha(path(ROOT/AUTHOR_PATH).read_bytes())==AUTHOR_SHA,
         'Exact single-candidate author required')
    need(native['passed'] is True and preview['passed'] is True and preview['final_protection']['all_exact'],
         'Completed actual native/presentation prerequisites required')
    need(not author['final_protection']['errors'] and all(author['final_protection']['checks'].values()),
         'Source author protection incomplete')
    sample_path=path(sample_folder/'source-samples.json');sample_raw=sample_path.read_bytes()
    need(sha(sample_raw)==args.samples_sha256,'Exact actual complete quarter/held receipt required')
    samples=json.loads(sample_raw)
    need(samples['schema']=='bomberman-captured-torso-tuck-source54-quarter-and-held-samples-v1'
         and samples['passed'] is True and samples['author_sha256']==AUTHOR_RECEIPT_SHA
         and samples['scene_sha256']==author['candidate_sha256']
         and samples['all13_quarters_finite'] is True and samples['all4_integer_readbacks_exact'] is True
         and samples['held_suffix_exact'] is True and samples['final_protection']['all_exact'],
         'Actual13 quarters and unchanged held suffix must pass before review')
    need(samples['helpers'][str(path(ROOT/SAMPLER_PATH))]==SAMPLER_SHA
         and sha(path(ROOT/SAMPLER_PATH).read_bytes())==SAMPLER_SHA,'Exact read-only sampler required')
    need([r['clock']for r in samples['samples']]==[i/4 for i in range(13)]
         and [r['clock']for r in samples['held_suffix']]==[4,5,8], 'Complete sampled source domain required')
    candidate=path(author['candidate'])
    need(candidate.is_relative_to(study) and sha(candidate.read_bytes())==author['candidate_sha256'],
         'Exact actual saved Action54 scene required')
    before=V2.snapshot(source,275)
    need({n:sha(b)for n,b in before.items()}==author['source275_RAW'],'Original275 source changed')
    native_graphs={};tree,_=ADAPTER.adapted_tree(ADAPTER.BASE.read_bytes(),ADAPTER.PRIMARY.read_bytes())
    context=dict(np=np,struct=struct,R=R)
    names={'need','vector','graph_pose','marker'}
    exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef)
        and x.name in names],type_ignores=[]),str(ADAPTER.BASE),'exec'),context)
    package=path(capture/'package');decoded=path(media/'compiled-model-decode')
    m,c=preview['Main_file'],preview['model_file']
    need(sha((package/'main.bin').read_bytes())==m['sha256']
         and sha((package/'character.bin').read_bytes())==c['sha256'],'Actual processed Main/model differs')
    f=R.MF.load(package/'main.bin',package/'character.bin',m['internal_head'],m['external_head'],c['internal_head'])
    model,sprites=R.AnimatedModel(package,decoded,f,0),R.AttachedSprites(package,f)
    source_rows=author['saved_source_samples'];baseline_rows=author['baseline_roundtrip']
    native_reference=samples['native_four_clock_reference']
    need([r['clock']for r in native_reference]==[0,1,2,3], 'Complete strict native reference required')
    need([r['clock']for r in source_rows]==[0,1,2,3]and [r['clock']for r in baseline_rows]==[0,1,2,3],
         'Complete four-clock source and reference mapping required')
    helpers={n:sha(path(ROOT/n).read_bytes())for n in HELPERS}
    protected={str(package):hashes(package),str(decoded):hashes(decoded)}
    watched={author_path:author_raw,native_path:native_raw,path(media/'paired-preview.json'):preview_raw,
        candidate:candidate.read_bytes(),sample_path:sample_raw}
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema='bomberman-captured-torso-tuck-source54-quarter-and-paired-fixed-union-review-v2',passed=False,
        visual_review_accepted=False,installed=False,native_or_GPU_or_gameplay_accepted=False,
        author_receipt_sha256=sha(author_raw),native_receipt_sha256=NATIVE_SHA,
        actual_native_preview_sha256=BASE_PREVIEW_SHA,helpers=helpers,source_views={},paired_views={},
        source_pose_count=17,source_integer_and_fractional_candidate_count=13,paired_pose_count=7,source_tick_mapping=[],
        actual_baseline_rerendered_pose_count=7,paired_camera='One fixed WORLD-view union across7actualbaseline+7counterfactual poses; no per-posezoom',
        source_sample_receipt_sha256=sha(sample_raw),held_source_suffix_exact_clocks=[4,5,8],
        camera_labels='WORLD yaw0/90/45, not each actor anatomical front',
        source_domain='Actual13-quarter saved54 readback plus4 baseline source inverses on preserved presentation mesh',
        paired_domain='HOST COUNTERFACTUAL: source candidate replaces only victim body/prefix pose on observed native carrier',
        native_TopN_facing_or_LR_or_position_or_callbacks_modified=False,
        inherited_flip18_retained_and_contact_blocked=True,native_alignment_proposal_not_applied=True,
        limits=['No Blender source-material film, native display submission, RSP/RDP or gameplay acceptance.',
            'Source prefixes are composed transiently; no permanent carrier/reparent/object was authored.',
            'Source/native inverse readback follows the named Float32 ULP/geometry policy; old whole-matrix strict2e-5 is not claimed.',
            'Native clock matching separately uses exact authenticated four-clock native packet reference with strict2e-5.',
            'Attached glove/knob billboards use resource geometry and diagnostic camera orientation.',
            'The inherited native t18 facing reset is retained in counterfactual carrier transforms.',
            'A modest numeric overlap improvement is not visual separation acceptance.'])
    try:
        source_poses=[('reference',r['clock'],source_pose(r['source_local'],f))for r in baseline_rows]
        source_poses += [('candidate',r['clock'],source_pose(r['source_local'],f))for r in samples['samples']]
        for view,yaw in VIEWS.items():
            geometries=[model.geometry(pose,0,{})+sprites.geometry(pose,yaw)for _,_,pose in source_poses]
            bs=[R.PV.bounds_of(g,yaw,0.)for g in geometries]
            bounds=R.square_bounds(np.min([b[0]for b in bs],axis=0),np.max([b[1]for b in bs],axis=0))
            frames=[]
            for (role,clock,_pose),geo in zip(source_poses,geometries):
                filename=f'source-{role}-clk{clock}-{view}.png'
                image=title(R.PV.render(geo,yaw,SIZE,bounds),f'{role} t{clock:g} {view}')
                image.save(out/filename);frames.append(image)
            board=f'source-all4-reference-all13-candidate-{view}.png'
            R.board(frames,columns=4,width=320).save(out/board)
            report['source_views'][view]=dict(board=board,frames=[f'source-{role}-clk{clock}-{view}.png'
                for role,clock,_pose in source_poses],bounds=[b.tolist()for b in bounds])
        pairs=[]
        for row in native['paired_pose_snapshots']:
            actors=row['actors'];observed={role:context['graph_pose'](a,f)for role,a in actors.items()}
            pose=observed['target'][0];matched=None
            if actors['target']['status'] in (171,172):
                target=actors['target'];errors=[]
                for baseline in native_reference:
                    err=0.
                    for game,name in [(2,'XRotN'),*[(i+4,f'joint_{i:02d}')for i in range(24)]]:
                        n=target['dobjs'][str(target['joint_slots32'][game])]
                        local=np.eye(4);rr=P.vector(n['rotate']);ss=P.vector(n['scale'])
                        local[:3,:3]=R.MF.rot_zyx(*rr)*ss;local[:3,3]=P.vector(n['translate'])
                        err=max(err,float(np.max(np.abs(local-np.array(baseline['native_local'][name])))))
                    errors.append((err,baseline['clock']))
                error,matched=min(errors)
                need(error<=2e-5,'Native consumed capture pose has no authenticated exact native four-clock match')
                top=observed['target'][1][target['TopN']]
                top_sx=float(np.linalg.norm(top[:3,0]))
                pose=source_pose(source_rows[matched]['source_local'],f,top,top_sx)
                report['source_tick_mapping'].append(dict(tick=row['tick'],source_clock=matched,
                    native_to_exact_native_reference_matrix_error=error,host_counterfactual=True))
            pairs.append((row,observed['owner'][0],observed['target'][0],pose,matched))
        origin=np.array(preview['fixed_origin_world'])
        old_keys={'world-yaw0':'front','world-yaw90':'side','world-yaw45':'three-quarter'}
        for view,yaw in VIEWS.items():
            old_bounds=tuple(np.array(x)for x in preview['fixed_camera_bounds'][old_keys[view]])
            prepared=[]
            for row,owner,baseline,target,clock in pairs:
                owner_geo=model.geometry(owner,0,{})+sprites.geometry(owner,yaw)
                for role,victim in (('baseline',baseline),('counterfactual',target)):
                    geo=owner_geo+model.geometry(victim,0,{})+sprites.geometry(victim,yaw)
                    prepared.append((role,row,clock,P.shifted(geo,origin)))
            all_bounds=[R.PV.bounds_of(geo,yaw,0.)for _role,_row,_clock,geo in prepared]
            union_lo=np.min([b[0]for b in all_bounds],axis=0)
            union_hi=np.max([b[1]for b in all_bounds],axis=0)
            bounds=R.square_bounds(union_lo,union_hi)
            images={'baseline':[],'counterfactual':[]};filenames={'baseline':[],'counterfactual':[]}
            for role,row,clock,geo in prepared:
                lo,hi=R.PV.bounds_of(geo,yaw,0.)
                need(np.all(lo[:2]>=bounds[0][:2])and np.all(hi[:2]<=bounds[1][:2]),
                     'Fixed14-pose union framing does not contain the fullgeometry')
                filename=f'{role}-t{row["tick"]:02d}-{view}.png'
                label='CF'if role=='counterfactual'else'BASE'
                text=f'{label} t{row["tick"]} cap{clock if clock is not None else "none"} {view}'
                image=title(R.PV.render(geo,yaw,SIZE,bounds),text,role=='counterfactual',role=='baseline')
                image.save(out/filename);images[role].append(image);filenames[role].append(filename)
            boards={role:f'paired-{role}-all7-{view}.png'for role in images}
            for role,frames in images.items():R.board(frames,columns=4,width=320).save(out/boards[role])
            report['paired_views'][view]=dict(board=boards['counterfactual'],baseline_board=boards['baseline'],
                frames=filenames['counterfactual'],baseline_frames=filenames['baseline'],
                fixed_union_camera_for_all14_poses=True,no_per_pose_zoom=True,
                exact_actual_baseline_camera=False,old_actual_baseline_bounds=[b.tolist()for b in old_bounds],
                raw_14_geometry_union_bounds=[union_lo.tolist(),union_hi.tolist()],bounds=[b.tolist()for b in bounds])
        report['passed']=True
    except BaseException:
        report['exception']=traceback.format_exc()
        raise
    finally:
        checks={'original275_RAW_exact':V2.snapshot(source,275)==before,
            **{name:hashes(Path(name))==value for name,value in protected.items()},
            **{str(p):p.read_bytes()==b for p,b in watched.items()},
            'declared_helpers_exact':helpers=={n:sha(path(ROOT/n).read_bytes())for n in HELPERS}}
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()))
        report['passed']=report['passed']and all(checks.values())
        with(out/'capture-body-preview.json').open('x',encoding='utf-8')as stream:
            json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
        need(all(checks.values()),'Source/preview input protection failed')
    print(json.dumps(dict(passed=report['passed'],source_plates=51,paired_counterfactual_plates=21,paired_baseline_plates=21,boards=9)))


if __name__=='__main__':
    main()
