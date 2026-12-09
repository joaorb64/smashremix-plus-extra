"""Private58 source-pose CPU views and frozen-DK host counterfactual only.

Actual evaluated source triangles prove whole-body correspondence before the
preserved compiled presentation mesh is used. This is not a Blender pixel film,
new packet/native capture, native display publication, or gameplay acceptance.
"""
import argparse
import hashlib
import itertools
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
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import render_owned_grab46_DK_pair_v2 as VIEW
from scripts.bomberman import analyze_capture_helmet_surfaces_v1 as SURFACE

AUTHOR=ROOT/'scripts/bomberman/author_owned_grab_step58_v2.py'
AUTHOR_SHA='3faeb3248c95338b57bf6f84d057679d04bde31b0bc464ba037e22dbe815335b'
PAIR_SHA='7dd4072d85159ab6e01dd41805bb482ffff0017cf0fc0255aefaaa717ea6a6c7'
CONTROL_SHA='0237fbfd05173b1f5cebd00897023a7405a3ef7888e731331b241237efc0e8c8'
VIEW_SHA='4e63050c6a41f1c65153b6dbe9331a04ab424aa61066c7fb5adf188d62446e5c'
SURFACE_SHA='dcd94211969e944fceccb830e5819163125bfa8f066e1ce68bc06e31aa5688b5'
SLOTS={'GRAB_STEP_RESEARCH_V1':28,'GRAB_PULL_STEP_RESEARCH_V1':12}
VIEWS={'front':0.,'side':math.pi/2,'three-quarter':math.pi/4}
WORLD_VIEWS={'WORLD0':0.,'WORLD90':math.pi/2,'WORLD45':math.pi/4}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def inventory(folder):return {k:sha(v)for k,v in OWN.SAFE.snapshot(folder,2048).items()}


def pose(row,profile,top=None):
    top=np.eye(4)if top is None else top
    matrices=np.array(row['world']);sx=[];scale=float(np.linalg.norm(top[:3,0]))
    for joint in profile['joints']:
        local=np.array(row['local'][f"joint_{joint['index']:02d}"])
        own=float(np.linalg.norm(local[:3,0]));parent=joint['parent']
        sx.append(own*(scale if parent is None else sx[parent]))
    return np.einsum('ij,njk->nik',top,matrices),np.array(sx)


def source_triangles(row,sprites=False):
    triangles=[];owners=[]
    for mesh in row['meshes'].values():
        if bool(mesh.get('source_sprite'))!=sprites:continue
        OWN.need('vertices'in mesh and 'triangles'in mesh,'Complete actual source geometry required at integer clock')
        points=np.array(mesh['vertices']);rigid=mesh['rigid_source_owner_indices']
        for face in mesh['triangles']:
            group={rigid[i]for i in face};OWN.need(len(group)==1,'Source triangle must preserve one rigid owner')
            triangles.append(points[face]);owners.append(next(iter(group)))
    return np.array(triangles),np.array(owners)


def native_triangles(model,world):
    triangles=[];owners=[]
    for pr in model.primitives:
        if pr.variant is not None:continue
        p=np.einsum('nij,nj->ni',world[pr.owners],np.c_[pr.points,np.ones(len(pr.points))])[:,:3]
        for tri in pr.triangles:
            group={int(i)for i in pr.owners[tri]};OWN.need(len(group)==1,'Native triangle lost rigid ownership')
            triangles.append(p[tri]);owners.append(next(iter(group)))
    return np.array(triangles),np.array(owners)


def correspondence(source,source_owner,native,native_owner):
    OWN.need(source.shape==native.shape==(286,3,3),'Full actual286-source/native triangle domains required')
    matches={};worst=0.;witness=None
    for owner in sorted(set(source_owner)):
        si=np.where(source_owner==owner)[0];ni=np.where(native_owner==owner)[0]
        OWN.need(len(si)==len(ni),f'Source/native owner{owner} triangle counts differ: {len(si)}/{len(ni)}')
        distance=np.full((len(si),len(ni)),np.inf)
        for perm in itertools.permutations(range(3)):
            delta=source[si,None,:,:]-native[None,ni,:,:][:,:,perm,:]
            distance=np.minimum(distance,np.linalg.norm(delta,axis=-1).max(axis=-1))
        edges=[list(np.argsort(row)[row[np.argsort(row)]<=2.])for row in distance];assigned={}
        def assign(i,visited):
            for j in edges[i]:
                if int(j)in visited:continue
                visited.add(int(j))
                if int(j)not in assigned or assign(assigned[int(j)],visited):assigned[int(j)]=i;return True
            return False
        if not all(assign(i,set())for i in range(len(si))):
            worst=int(np.argmax(distance.min(axis=1)))
            raise ValueError('No full286 rigid bijection within2; owner='+str(owner)+' source_triangle='+str(int(si[worst]))
                +' nearest_vertex_transport='+str(float(distance[worst].min())))
        for j,i in assigned.items():
            error=float(distance[i,j]);matches[int(si[i])]=int(ni[j])
            if error>worst:worst=error;witness=dict(owner=int(owner),source_triangle=int(si[i]),native_triangle=int(ni[j]))
    OWN.need(len(matches)==286 and len(set(matches.values()))==286,'Full source/native topology domain not bijective')
    return dict(full286_triangle_bijection=True,max_vertex_transport=worst,worst=witness,
        geometry_only_not_fresh_Blender_material_pixels=True)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('source-package','study','paired-preview','native-control','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--author-receipt-sha256',required=True);a=p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator resource lease required')
    source,study,pair,control,out=(OWN.chain(v,missing=i==4)for i,v in enumerate((a.source_package,a.study,a.paired_preview,a.native_control,a.output)))
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh private preview output required')
    for protected in(source,study,pair,control.parent,ROOT/'extra_characters/Bomberman'):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Preview overlaps preserved input')
    checked=OWN.guard(source);before=dict(checked['files']);author_path=study/'source-step58-study.json'
    author_raw=author_path.read_bytes();author=json.loads(author_raw);pair_raw=(pair/'paired-preview.json').read_bytes();control_raw=control.read_bytes()
    OWN.need(sha(AUTHOR.read_bytes())==AUTHOR_SHA and sha(author_raw)==a.author_receipt_sha256
        and author['schema']=='bomberman-owned56-private58-one-leading-foot-step-source-study-v2'
        and author['passed']is True and author['source_saved']is True and author['source_Actions']==58
        and author['final_protection']['all_exact']is True and len(author['old56_Action_records'])==56
        and author['source_RAW']=={n:sha(v)for n,v in before.items()},'Actual protected saved58 source pass required')
    candidate=OWN.chain(author['candidate']);OWN.need(candidate.is_relative_to(study)and sha(candidate.read_bytes())==author['candidate_sha256'],
        'Exact saved58 scene required')
    OWN.need(sha(pair_raw)==PAIR_SHA and sha(control_raw)==CONTROL_SHA
        and sha(Path(VIEW.__file__).read_bytes())==VIEW_SHA and sha(Path(SURFACE.__file__).read_bytes())==SURFACE_SHA,
        'Exact actual negative/native-pair and reviewed surface math required')
    native=json.loads(control_raw);pair_report=json.loads(pair_raw)
    OWN.need(pair_report['passed']is True and pair_report['final_protection']['all_exact']is True
        and native['passed']is False,'Actual negative baseline must remain negative')
    graph,_=VIEW.observed_graph();graph.__dict__['_owned_descriptor_counts']={5456:25,317:26}
    models={};fighters={};metadata=pair_report['model_metadata']
    for role in('owner','target'):
        package=pair/(role+'-native-pair');decode=pair/(role+'-model-decode')
        manifest=json.loads((decode/'manifest.json').read_bytes())['fighter_files']
        kwargs={k:manifest[k]for k in('main_int_head','main_ext_head','char_int_head')};kwargs['char_ext']={int(k):v for k,v in manifest['char_ext'].items()}
        OWN.need(sha((package/'main.bin').read_bytes())==metadata[role]['Main_sha256']
            and sha((package/'character.bin').read_bytes())==metadata[role]['decode_expanded_model_sha256'],'Exact actual compiled model inputs changed')
        fighters[role]=VIEW.R.MF.load(package/'main.bin',package/'character.bin',**kwargs)
        models[role]=(VIEW.R.AnimatedModel(package,decode,fighters[role],0)if role=='owner'else VIEW.NativeRigidModel(package,decode,fighters[role]))
    sprites=VIEW.R.AttachedSprites(pair/'owner-native-pair',fighters['owner']);profile=json.loads(before['profile.json'])
    rows={(r['slot'],r['tick']):r for r in author['quarter_rows']};OWN.need(len(rows)==162,'Complete actual162 source quarter rows required')
    poses={k:pose(row,profile)for k,row in rows.items()};full_source={};correspondence_rows=[]
    helpers={str(path):sha(Path(path).read_bytes())for path in(Path(__file__),AUTHOR,Path(VIEW.__file__),Path(SURFACE.__file__),
        Path(VIEW.R.__file__),Path(VIEW.R.MF.__file__),Path(VIEW.R.PV.__file__),VIEW.GRAPH.BASE,VIEW.GRAPH.PRIMARY)}
    sealed={str(author_path):sha(author_raw),str(candidate):author['candidate_sha256'],str(pair/'paired-preview.json'):PAIR_SHA,str(control):CONTROL_SHA}
    decoded={str(pair/(role+suffix)):inventory(pair/(role+suffix))for role in('owner','target')for suffix in('-native-pair','-model-decode')}
    out.mkdir();report=dict(schema='bomberman-private58-source-pose-CPU-and-DK-host-CF-preview-v1',passed=False,
        source_acting_or_contact_accepted=False,source_counterfactual_not_native_pose=True,packet_or_native_or_GPU_or_install_accepted=False,
        author_sha256=sha(author_raw),source_scene_sha256=author['candidate_sha256'],full_source_model_correspondence=correspondence_rows,
        raw_source_integer_plates=0,source_movies=0,paired_plates=0,source_clips={},paired_rows=[],surface_rows=[])
    try:
        for slot,duration in SLOTS.items():
            for t in range(duration+1):
                row=rows[slot,t];source_tris,source_owner=source_triangles(row)
                native_tris,native_owner=native_triangles(models['owner'],poses[slot,t][0])
                metric=correspondence(source_tris,source_owner,native_tris,native_owner)
                correspondence_rows.append(dict(slot=slot,tick=t,**metric));full_source[slot,t]=source_tris
        def geometry(p,yaw):return models['owner'].geometry(p,0,{})+sprites.geometry(p,yaw)
        bounds={};span=0.
        for view,yaw in VIEWS.items():
            boxes=[VIEW.R.PV.bounds_of(geometry(poses[slot,t],yaw),yaw,0.)for slot,duration in SLOTS.items()for t in range(duration+1)]
            lo,hi=np.min([v[0]for v in boxes],axis=0),np.max([v[1]for v in boxes],axis=0)
            bounds[view]=(lo,hi);span=max(span,float(max((hi-lo)[:2]))*1.1)
        for lo,hi in bounds.values():center=(lo+hi)/2;lo[:2]=center[:2]-span/2;hi[:2]=center[:2]+span/2
        def source_draw(slot,t,view):
            image=VIEW.R.PV.render(geometry(poses[slot,t],VIEWS[view]),VIEWS[view],280,bounds[view]);plate=Image.new('RGB',(280,314),(20,20,20));plate.paste(image,(0,34))
            draw=ImageDraw.Draw(plate);draw.text((4,3),f'{"Grab"if slot==next(iter(SLOTS))else"Pull"} t{t} {view}',fill='white')
            draw.text((4,18),'source-pose CPU / model x1 / NOT GPU',fill=(255,210,50));return plate
        for slot,duration in SLOTS.items():
            report['source_clips'][slot]={}
            for view in VIEWS:
                folder=out/'source-frames'/slot/view;folder.mkdir(parents=True);images=[]
                for t in range(duration+1):
                    image=source_draw(slot,t,view);image.save(folder/f'{t:03d}.png');images.append(image);report['raw_source_integer_plates']+=1
                gif=out/f'{slot}-{view}.gif';durations=[(round((i+1)*100/30)-round(i*100/30))*10 for i in range(len(images))]
                images[0].save(gif,save_all=True,append_images=images[1:],duration=durations,loop=0,optimize=False,disposal=2)
                with Image.open(gif)as saved:OWN.need(saved.n_frames==len(images),'GIF lost a declared clock')
                VIEW.R.board(images,columns=7,width=224).save(out/f'{slot}-{view}-all.png');report['source_movies']+=1
                report['source_clips'][slot][view]=dict(frames=len(images),gif=gif.name,sha256=sha(gif.read_bytes()))
        prepared=[];origin=None
        for sample in native['paired_pose_snapshots']:
            op,ow,_=graph.graph_pose(sample['actors']['owner'],fighters['owner']);tp,tw,_=graph.graph_pose(sample['actors']['target'],fighters['target'])
            clock=struct.unpack('>f',struct.pack('>I',sample['actors']['owner']['clock_word']))[0]
            OWN.need(clock.is_integer()and('GRAB_STEP_RESEARCH_V1',clock)in rows,'Exact observed integer source clock required')
            row=rows['GRAB_STEP_RESEARCH_V1',clock];top=ow[sample['actors']['owner']['TopN']]
            cp=pose(row,profile,top);target=models['target'].geometry(tp,0,{})
            source_head=[]
            for name in('hi_j08_piece001','hi_j08_piece002'):
                mesh=row['meshes'][name];points=np.c_[mesh['vertices'],np.ones(len(mesh['vertices']))]@top.T
                source_head.extend(points[np.array(mesh['triangles']),:3])
            source_glove=row['meshes']['hi_j12_piece006'];points=np.c_[source_glove['vertices'],np.ones(len(source_glove['vertices']))]@top.T
            glove=points[np.array(source_glove['triangles']),:3]
            knob=[]
            for mesh in row['meshes'].values():
                if mesh.get('source_sprite')and set(mesh['rigid_source_owner_indices'])=={8}:
                    points=np.c_[mesh['vertices'],np.ones(len(mesh['vertices']))]@top.T
                    knob.extend(points[np.array(mesh['triangles']),:3])
            OWN.need(len(source_head)==88 and len(glove)==2 and len(knob)==2,'Exact evaluated source88-head/two-glove/two-knob triangle domains required')
            target_tri=np.array([v[0]for v in target]);head_metric=SURFACE.surfaces(np.array(source_head),target_tri)
            glove_metric=SURFACE.surfaces(glove,target_tri)
            source_body=np.einsum('ij,tkj->tki',top,np.concatenate((full_source['GRAB_STEP_RESEARCH_V1',clock],np.ones((286,3,1))),axis=2))[:,:,:3]
            display_surfaces={}
            for view,yaw in WORLD_VIEWS.items():
                glyphs=sprites.geometry(cp,yaw);at=0;values={}
                for joint,_center,pieces in sprites.parts:
                    selected=glyphs[at:at+len(pieces)];at+=len(pieces)
                    if joint in(8,12):
                        values['knob'if joint==8 else'glove']=SURFACE.surfaces(np.array([t[0]for t in selected]),target_tri)
                display_surfaces[view]=values
            report['surface_rows'].append(dict(tick=sample['tick'],source_clock=clock,
                actual_evaluated_source_helmet88_vs_DK=head_metric,actual_evaluated_source_rigid_glove_vs_DK=glove_metric,
                actual_evaluated_source_rigid_knob_vs_DK=SURFACE.surfaces(np.array(knob),target_tri),
                actual_evaluated_source_full286_body_vs_DK=SURFACE.surfaces(source_body,target_tri),
                actual_source_helmet_vs_own_rigid_glove=SURFACE.surfaces(np.array(source_head),glove),
                diagnostic_camera_billboard_surfaces=display_surfaces,
                source_GObj_TopN_is_observed_and_unchanged=True))
            if origin is None:origin=top[:3,3].copy()
            prepared.append((sample,clock,op,cp,target))
        pair_bounds={};view_tris={}
        for view,yaw in WORLD_VIEWS.items():
            frames=[]
            for sample,clock,op,cp,target in prepared:
                for tag,actor_pose in(('actual native miss',op),('source58 HOST CF',cp)):
                    frames.append((sample['tick'],clock,tag,geometry(actor_pose,yaw)+target))
            boxes=[VIEW.R.PV.bounds_of(tri,yaw,0.)for _t,_c,_tag,tri in frames]
            pair_bounds[view]=VIEW.R.square_bounds(np.min([b[0]for b in boxes],axis=0),np.max([b[1]for b in boxes],axis=0))
            images=[]
            for tick,clock,tag,tri in frames:
                image=VIEW.R.PV.render(tri,yaw,560,pair_bounds[view])
                plate=Image.new('RGB',(560,594),(20,20,20));plate.paste(image,(0,34));draw=ImageDraw.Draw(plate)
                draw.text((4,3),f't{tick} c{clock:g} {view} {tag}',fill='white');draw.text((4,18),'Derived CPU / frozen DK / no new native capture',fill=(255,210,50))
                name=f't{tick:02d}-{view}-{"baseline"if tag.startswith("actual")else"CF"}.png';plate.save(out/name);images.append(plate);report['paired_plates']+=1
            VIEW.R.board(images,columns=4,width=336).save(out/f'paired-all-{view}.png')
        OWN.need(report['raw_source_integer_plates']==126 and report['source_movies']==6 and report['paired_plates']==42,'Declared complete media domain changed')
        report.update(passed=True,fixed_source_model_span=span,
            fixed_source_bounds={k:[v.tolist()for v in b]for k,b in bounds.items()},
            fixed_pair_union_bounds={k:[v.tolist()for v in b]for k,b in pair_bounds.items()},
            whole_source_helmet_DK_surface_clear=all(r['actual_evaluated_source_helmet88_vs_DK']['touching_or_intersecting_surface_pairs_at1e6']==0 for r in report['surface_rows']),
            limits=['126 source-pose CPU plates use the preserved compiled presentation mesh only after a full286-triangle rigid pose bijection within2 model units at every integer.',
                'Original assets/materials/UVs are immutable; these are not newly rendered Blender-source material pixels.',
                'Surface tests use actual evaluated source helmet/glove geometry under the observed native TopN once, against frozen native DK body geometry.',
                'Rigid evaluated source glove/knob surfaces and the three diagnostic camera-facing billboards are measured separately; native sprite publication remains unproved.',
                'All paired source58 poses are host counterfactuals. DK status/pose/position is frozen; no capture response is simulated.',
                '30fps GIFs are half-speed review of60Hz source clocks; actual gameplay/GPU/feel remains unproved.'])
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks=dict(owned280_source_exact=dict(OWN.guard(source)['files'])==before,
            receipts_and_saved_scene_exact=all(sha(Path(p).read_bytes())==h for p,h in sealed.items()),
            decoder_caches_exact=all(inventory(Path(p))==h for p,h in decoded.items()),
            helpers_exact=all(sha(Path(p).read_bytes())==h for p,h in helpers.items()))
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()));report['passed']=report['passed']and all(checks.values())
        (out/'source-step58-preview.json').write_bytes(OWN.encode(report))
        OWN.need(all(checks.values()),'Preserved source/native inputs changed')
    print(json.dumps(dict(passed=report['passed'],source_plates=126,paired_plates=42,movies=6)))


if __name__=='__main__':main()
