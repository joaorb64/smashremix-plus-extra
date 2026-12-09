"""Immediate actual-source59 acting comparison; no proposed victim/frame.

Full evaluated source geometry is compared with the preserved presentation
mesh before source-pose CPU rendering. This is not a Blender material film,
encoded motion, native attachment, native draw/GPU or gameplay acceptance.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.owned58_source_guard_blender_v1 import load_guard
from scripts.bomberman import render_owned_grab_step58_preview_v1 as R

OWN,_GUARD=load_guard()
VIEW,SURFACE=R.VIEW,R.SURFACE
PLAN=Path(__file__).with_name('grab_raised_hold59_preview_plan_v1.json')
PLAN_SHA='112da76922836fba10b19d3f1aac1eedbc4edc6e44ffc852e8ebdbce8ef9ffb1'
AUTHOR=ROOT/'scripts/bomberman/author_owned_grab_raised_hold59_v2.py'
AUTHOR_SHA='0dbe5816fe53afbe8f702cea17bf335bf2c1d1ef15c8848353d917d29b2c7daf'
BASELINE=ROOT/'artifacts/bomberman/owned-grab-step58-source-study-20261208-v3/source-step58-study.json'
BASELINE_SHA='755ad66275099148ebe8e7790200d48abc1d71e560722bd3bd95a8f722e7dbdb'
OLD_SLOT='GRAB_PULL_STEP_RESEARCH_V1'
SLOT='GRAB_PULL_RAISED_HOLD_RESEARCH_V1'
ACTION='BOMBERMAN_GRAB_PULL_RAISED_HOLD_RESEARCH_V1'
SCHEMA='bomberman-source59-raised-brace-source-pose-CPU-comparison-v1'
VIEWS=R.VIEWS
QUARTERS=(5.5,8.5,10.5)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def owned_triangles(row,owner):
    triangles=[]
    for mesh in row['meshes'].values():
        if 'vertices' not in mesh:continue
        points=np.array(mesh['vertices']);owners=mesh['rigid_source_owner_indices']
        for face in mesh['triangles']:
            if {owners[i] for i in face}=={owner}:triangles.append(points[face])
    return np.array(triangles)


def solid_helmet(row):
    triangles=[]
    for name in ('hi_j08_piece001','hi_j08_piece002'):
        mesh=row['meshes'][name];triangles.extend(np.array(mesh['vertices'])[mesh['triangles']])
    result=np.array(triangles);OWN.need(result.shape==(88,3,3),'Exact evaluated88 solid helmet required')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('source-package','study','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--author-receipt-sha256',required=True);a=p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing lease required')
    source,study,out=OWN.chain(a.source_package),OWN.chain(a.study),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own output required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact source-only comparison/readset plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen source/math/cache authority changed')
    for path in (source,study,ROOT/'extra_characters/Bomberman',*(f.parent for f in watched)):
        OWN.need(not(out==path or out.is_relative_to(path) or path.is_relative_to(out)),'Output overlaps input')
    checked=OWN.guard_matched(source);before=dict(checked['files']);authority=checked['profile']['authority']
    author_path=study/'raised-hold59-source-study.json';author_raw=author_path.read_bytes();author=json.loads(author_raw)
    OWN.need(sha(author_raw)==a.author_receipt_sha256 and sha(AUTHOR.read_bytes())==AUTHOR_SHA
        and author['schema']=='bomberman-owned58-private59-raised-bracing-Pull-source-study-v2'
        and author['passed'] is True and author['source_saved'] is True
        and author['source_Actions']==58 and author['candidate_Actions']==59
        and author['final_protection']['all_exact'] is True
        and author['source_RAW']=={n:sha(v) for n,v in before.items()}
        and author['new_Action']==ACTION,'Complete genuine actual59 source pass required')
    expected=dict(authority['old56_Action_records']);expected.update({v['action']:v['record_sha256'] for v in authority['variants'].values()})
    OWN.need(author['old58_Action_records']==expected and author['assets_SHA256']==authority['assets_sha256'],'Retained58/assets differ')
    candidate=OWN.chain(author['candidate'])
    OWN.need(candidate.is_relative_to(study) and sha(candidate.read_bytes())==author['candidate_SHA256'],'Actual saved59 scene differs')
    watched.update({author_path:a.author_receipt_sha256,candidate:author['candidate_SHA256']})
    old=json.loads(BASELINE.read_bytes())
    OWN.need(old['passed'] is True and old['source_saved'] is True and old['candidate_sha256']==OWN.SCENE_SHA
        and old['final_protection']['all_exact'] is True,'Exact prior source58 baseline required')
    profile=json.loads(before['profile.json']);rows={('old58',r['tick']):r for r in old['quarter_rows'] if r['slot']==OLD_SLOT}
    rows.update({('raised59',r['tick']):r for r in author['quarter_rows']})
    OWN.need(len(rows)==98 and {t for tag,t in rows if tag=='old58'}=={i/4 for i in range(49)}
        and {t for tag,t in rows if tag=='raised59'}=={i/4 for i in range(49)},'Complete two-domain49-quarter source observations required')
    cache=ROOT/plan['cached_owner'];package=cache/'owner-native-pair';decode=cache/'owner-model-decode'
    manifest=json.loads((decode/'manifest.json').read_bytes())['fighter_files']
    kwargs={k:manifest[k] for k in ('main_int_head','main_ext_head','char_int_head')};kwargs['char_ext']={int(k):v for k,v in manifest['char_ext'].items()}
    fighter=VIEW.R.MF.load(package/'main.bin',package/'character.bin',**kwargs)
    model=VIEW.R.AnimatedModel(package,decode,fighter,0);sprites=VIEW.R.AttachedSprites(package,fighter)
    OWN.need(len(fighter.details['hi']['joints'])==25,'Actual preserved25-body descriptor domain required')
    poses={key:R.pose(row,profile) for key,row in rows.items()}
    out.mkdir();report=dict(schema=SCHEMA,passed=False,author_receipt_SHA256=a.author_receipt_sha256,
        source58_scene_SHA256=OWN.SCENE_SHA,source59_scene_SHA256=author['candidate_SHA256'],
        source_material_or_native_or_contact_or_adoption_accepted=False,
        full286_source_model_correspondence=[],own_source_surface_rows=[],plates=0,movies=0,
        source_body_geometry_not_new_native_pose=True,model_scale=1.,native_physical_scale_not_applied=True)
    try:
        for tag in ('old58','raised59'):
            for tick in range(13):
                row=rows[tag,tick];src,owners=R.source_triangles(row)
                tri,rigid=R.native_triangles(model,poses[tag,tick][0])
                report['full286_source_model_correspondence'].append(dict(domain=tag,tick=tick,**R.correspondence(src,owners,tri,rigid)))
        for tick in (i/4 for i in range(49)):
            metrics={}
            for tag in ('old58','raised59'):
                row=rows[tag,tick];helmet=solid_helmet(row);gloves={}
                for owner,label in ((6,'left'),(12,'right')):
                    tri=owned_triangles(row,owner);OWN.need(tri.shape==(2,3,3),'Exact evaluated two-triangle glove required')
                    gloves[label]=SURFACE.surfaces(helmet,tri)
                # Source knob is a rigid evaluated quad. Camera billboards and
                # texture-alpha images are retained separately in rendered views.
                knob=[]
                for mesh in row['meshes'].values():
                    if mesh.get('source_sprite') and set(mesh['rigid_source_owner_indices'])=={8}:
                        knob.extend(np.array(mesh['vertices'])[mesh['triangles']])
                OWN.need(np.array(knob).shape==(2,3,3),'Exact evaluated knob quad required')
                metrics[tag]=dict(actual_evaluated_gloves_vs_helmet=gloves,
                    knob_vs_helmet_quad_context=SURFACE.surfaces(helmet,np.array(knob)),
                    source_solid_floor=row['source_solid_min_y'],rigid_quads_are_not_alpha_masks=True)
                if tick==12:
                    full,owners=R.source_triangles(row)
                    arms=full[np.isin(owners,[4,5,10,11])]
                    OWN.need(len(arms)==60,'Actual four rigid arm segments must retain60 triangles')
                    metrics[tag]['held_actual_helmet_vs_rigid_arms']=SURFACE.surfaces(helmet,arms)
            report['own_source_surface_rows'].append(dict(tick=tick,domains=metrics))
        def geometry(tag,t,yaw):return model.geometry(poses[tag,t],0,{})+sprites.geometry(poses[tag,t],yaw)
        bounds={};span=0.
        for view,yaw in VIEWS.items():
            boxes=[VIEW.R.PV.bounds_of(geometry(tag,t,yaw),yaw,0.) for tag in ('old58','raised59') for t in range(13)]
            lo,hi=np.min([b[0] for b in boxes],0),np.max([b[1] for b in boxes],0)
            bounds[view]=(lo,hi);span=max(span,float(max((hi-lo)[:2]))*1.1)
        for lo,hi in bounds.values():
            center=(lo+hi)/2;lo[:2]=center[:2]-span/2;hi[:2]=center[:2]+span/2
        def draw(tag,t,view):
            yaw=VIEWS[view];image=VIEW.R.PV.render(geometry(tag,t,yaw),yaw,560,bounds[view])
            plate=Image.new('RGB',(560,594),(20,20,20));plate.paste(image,(0,34));text=ImageDraw.Draw(plate)
            text.text((4,3),f'Pull t{t:g} {view} {tag}',fill='white')
            text.text((4,18),'source-pose CPU / model x1 / NOT new native frame or GPU',fill=(255,210,50));return plate
        for view in VIEWS:
            comparison=[];movies={tag:[] for tag in ('old58','raised59')}
            for tick in range(13):
                for tag in ('old58','raised59'):
                    image=draw(tag,tick,view);image.save(out/f'{tag}-t{tick:02d}-{view}.png')
                    comparison.append(image);movies[tag].append(image);report['plates']+=1
            VIEW.R.board(comparison,columns=4,width=320).save(out/f'all13-comparison-{view}.png')
            for tag,images in movies.items():
                gif=out/f'{tag}-{view}.gif';duration=[(round((i+1)*100/30)-round(i*100/30))*10 for i in range(13)]
                images[0].save(gif,save_all=True,append_images=images[1:],duration=duration,loop=0,optimize=False,disposal=2)
                with Image.open(gif) as saved:
                    OWN.need(saved.n_frames==13,'GIF lost a declared integer source clock')
                    timing=[]
                    for frame in range(13):saved.seek(frame);saved.convert('RGB').load();timing.append(saved.info.get('duration'))
                    OWN.need(timing==duration,'Decoded GIF timeline differs')
                report.setdefault('decoded_movie_timelines',{})[gif.name]=dict(frames=13,durations_ms=timing,SHA256=sha(gif.read_bytes()))
                report['movies']+=1
            images=[]
            for tick in QUARTERS:
                for tag in ('old58','raised59'):
                    image=draw(tag,tick,view);image.save(out/f'{tag}-t{tick:g}-{view}.png');images.append(image);report['plates']+=1
            VIEW.R.board(images,columns=2,width=448).save(out/f'quarters-comparison-{view}.png')
        OWN.need(report['plates']==96 and report['movies']==6,'Full13-clock/selected-quarter media domain differs')
        report.update(passed=True,comparison_boards=6,integer_plates=78,quarter_plates=18,
            fixed_shared_model_span=span,fixed_shared_source_bounds={k:[v.tolist() for v in b] for k,b in bounds.items()},
            natural_acting_or_contact_or_frame_selected=False,
            limits=['All13 saved source poses in three fixed shared cameras, baseline and candidate; six GIFs are decoded and timed at30fps half-speed review of60Hz source clocks.',
                'The preserved compiled presentation mesh is used after full286-triangle source correspondence within the existing2-unit geometry contract at all26 integer/domain samples. This is not fresh Blender material pixels.',
                'Own solid helmet88 and actual evaluated rigid glove/knob quads are measured at all49 source quarters. Quad crossings are not per-texel-alpha contact tests or automatic visual approval.',
                'Native-style billboards are shown with retained texture alpha under source poses. Native sprite publication, attachment, victim response, new motion and GPU/gameplay remain unproved.',
                'No target, proposed capture frame, camera recenter per pose, radius/push change or source mutation is performed. Hidden28 remains explicitly unselected/current.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[0] is not None;checks={};errors={}
        for name,fn in (
            ('whole_actual284_source_exact',lambda:dict(OWN.guard_matched(source)['files'])==before),
            ('all_evidence_helpers_caches_exact',lambda:all(sha(p.read_bytes())==h for p,h in watched.items()))):
            try:checks[name]=bool(fn())
            except BaseException:checks[name]=False;errors[name]=traceback.format_exc()
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values()) and not errors)
        report['passed']=report['passed'] and report['final_protection']['all_exact']
        (out/'raised-hold59-preview.json').write_bytes(OWN.encode(report))
        if not primary:OWN.need(report['passed'],'Source-only preview protection failed')
    print(json.dumps(dict(passed=report['passed'],plates=96,boards=6,movies=6,source_or_frame_approval=False)))


if __name__=='__main__':main()
