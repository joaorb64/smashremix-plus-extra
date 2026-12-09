"""One shared held-endpoint frame fit using the actual saved source59 pose.

Three stable native carriers only. Early Pull is a later source-trajectory
constraint. No angle/pose/offset sweep, source save, CPU execution or actor edit.
Root runs the cached-geometry/optional single-prototype render under its lease.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import audit_owned_grab_step58_centred_hold_v2 as M
from scripts.bomberman import render_owned_grab_step58_preview_v1 as POSE

S,OWN,VIEW,ROUTE,D=M.S,M.OWN,M.VIEW,M.ROUTE,M.D
PLAN=Path(__file__).with_name('grab_raised_hold59_frame_plan_v1.json')
PLAN_SHA='9210998438abfad5a5e96cea9a6928d61fef55a5f055e46b28e770e73b9718fc'
AUTHOR=ROOT/'artifacts/bomberman/owned-grab-raised-hold59-source-study-20261209-v2/raised-hold59-source-study.json'
AUTHOR_SHA='1c014875218d6f795e4e9acd6b37080dee57f4388b4adf70ce4fb25857fa1bdd'
SCENE_SHA='4abbd43c40d7c2787223fa7e8ecddba3769e0f4df7d8d438e627ccb95dc6e08d'
ACTUAL_TICK=20


def sha(raw):return hashlib.sha256(raw).hexdigest()


def moved_source(row,prefix,sprite=None):
    result=[]
    for mesh in row['meshes'].values():
        if sprite is not None and bool(mesh['source_sprite'])!=sprite:continue
        points=np.c_[mesh['vertices'],np.ones(len(mesh['vertices']))]@prefix.T
        result.extend(points[np.array(mesh['triangles']),:3])
    return np.array(result)


def source_owned(row,prefix,owner,sprite=False):
    result=[]
    for mesh in row['meshes'].values():
        if bool(mesh['source_sprite'])!=sprite:continue
        points=np.c_[mesh['vertices'],np.ones(len(mesh['vertices']))]@prefix.T
        for face in mesh['triangles']:
            if {mesh['rigid_source_owner_indices'][i] for i in face}=={owner}:result.append(points[face,:3])
    return np.array(result)


def target_at(item,offset,rotation_raw,template):
    raw=M.raw_frame(template,item['point0']+offset*item['forward'])
    snap=item['snapshot'];target=item['states']['target']
    output=S.alignment_from_actual_matrix(raw,bytes.fromhex(snap['victim_neighbor_RAW']),bytes.fromhex(snap['victim_TopN_RAW']))
    position=np.array(output['transformed_point']);position[1]=item['old_root'][1,3]
    node=target['dobjs'][str(target['TopN'])];scale=D.vec(bytes.fromhex(node['scale']))
    root=D.local(position,D.vec(bytes.fromhex(rotation_raw)),scale)
    pose,transport=M.TRANSPORT.transport_pose(item['poses']['target'],item['old_root'],root)
    model=item['models']['target'][0]
    geometry,triangles,features=S.solid(model,pose,item['details']['target']['selected_model_parts'])
    return raw,position,pose,geometry,triangles,features,transport


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capture','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing lease required')
    cap,out=OWN.chain(a.capture),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own artifact output required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact held-endpoint fit/readset plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen actual sources/evidence/cache/math changed')
    for path in (cap,ROOT/'extra_characters/Bomberman',*(f.parent for f in watched)):
        OWN.need(not(out==path or out.is_relative_to(path) or path.is_relative_to(out)),'Output overlaps protected inputs')
    subject=S.BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    watched.update({subject.rom_path:plan['ROM_sha256'],subject.symbols_path:plan['symbols_sha256']})
    protected={}
    for name in ('inputs','parent-inputs','package','generated-src'):
        bound=12000 if name=='generated-src' else 2048
        protected[name]=dict(path=cap/name,bound=bound,sha256={n:sha(v) for n,v in OWN.SAFE.snapshot(cap/name,bound).items()})
    author=json.loads(AUTHOR.read_bytes());scene=OWN.chain(author['candidate'])
    OWN.need(author['passed'] is True and author['source_saved'] is True and author['candidate_Actions']==59
        and author['source_Actions']==58 and author['final_protection']['all_exact'] is True
        and author['candidate_SHA256']==SCENE_SHA==sha(scene.read_bytes())
        and author['source_RAW']==protected['inputs']['sha256'],'Genuine actual59 and full matched284 source authority required')
    watched[scene]=SCENE_SHA
    raised=[r for r in author['quarter_rows'] if r['tick']==12]
    OWN.need(len(raised)==1,'Unique actual saved held endpoint12 required');raised=raised[0]
    old_source=json.loads(M.SOURCE.read_bytes());old_rows={(r['slot'],r['tick']):r for r in old_source['quarter_rows']}
    profile=json.loads((cap/'inputs/profile.json').read_bytes())
    baseline=json.loads((M.BASE.BASELINE/'grasp-pivot-design.json').read_bytes())
    stock=json.loads((M.STOCK.NATIVE/'lower-grab-control.json').read_bytes())
    snaps=[s for s in stock['capture_alignment_snapshots'] if s['tick'] in (6,7,8)]
    OWN.need(len(snaps)==3,'Actual stock held basis domain differs')
    templates=[bytes.fromhex(s['matrix_after_actual_C9A38_RAW']) for s in snaps]
    OWN.need(all(x[:0x30]==templates[0][:0x30] for x in templates),'Actual stock held linear rows differ');template=templates[0]
    rotation='00000000bfc90fdb00000000'
    stock_rows={r['tick']:r for r in stock['paired_pose_snapshots']}
    OWN.need(all(stock_rows[t]['actors']['target']['dobjs'][str(stock_rows[t]['actors']['target']['TopN'])]['rotate']==rotation for t in (6,7,8)), 'Actual native stock upright output differs')
    out.mkdir();report=dict(schema='bomberman-actual-source59-one-shared-held-frame-host-fit-v1',passed=False,
        actual_source59_scene_SHA256=SCENE_SHA,source_or_actor_saved=False,endpoint_tick=ACTUAL_TICK,
        endpoint_only_not_Pull_trajectory_acceptance=True,one_shared_source_rule_no_per_victim_shift_or_scale=True,
        native_rotation_authority=dict(actual_stock_C9_linear_RAW=template[:0x30].hex(),actual_stock_output_RAW=rotation,
            newly_executed_candidate_native_math=False,position_exact_existing_F32_equation=True),
        scalar_constraint_math_unchanged_from_V2=True,cases={},baseline_full_C9_proofs=[])
    try:
        data={}
        for case in plan['cases']:
            directory=ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1'
            control=json.loads((directory/'lower-grab-control.json').read_bytes());actor=json.loads((directory/'actor.json').read_bytes())
            OWN.need(control['passed'] is True and actor['passed'] is True and OWN.encode(control['subject'])==OWN.encode(dict(subject.report)),'Exact complete actual native baseline required')
            proofs=[D.validate_frame(s) for s in control['capture_alignment_snapshots']]
            OWN.need(all(not p['signed_zero_differences'] for p in proofs),'Actual complete C9 baseline differs')
            report['baseline_full_C9_proofs'].extend(proofs);data[case]=(control,actor)
        OWN.need(len(report['baseline_full_C9_proofs'])==46,'All46 actual frame reconstructions required before prediction')
        common_full=[[0.,math.inf]];common_preferred=[[0.,math.inf]];prepared=[];selection=[]
        for case,kind in plan['cases'].items():
            control,actor=data[case];rows=[r for r in control['paired_pose_snapshots'] if r['tick']==ACTUAL_TICK]
            OWN.need(len(rows)==1,'Unique stable held carrier20 required');row=rows[0];states=row['actors']
            models={role:M.STOCK.CACHE.meshes(M.BASE.BASELINE/case,subject,role,baseline['cases'][case]['model_metadata'][role]) for role in ('owner','target')}
            if kind==77:
                b,_s,f,meta=models['target'];models['target']=(b,VIEW.R.AttachedSprites(M.BASE.BASELINE/case/'target-native-pair',f),f,meta)
            counts,domain=S.domain(models,control['paired_pose_snapshots']);graph,graph_info=ROUTE.observed_graph();graph._owned_descriptor_counts=counts
            poses={};worlds={};details={};actual_geometry={}
            for role,(body,sprites,fighter,_meta) in models.items():
                poses[role],worlds[role],details[role]=ROUTE.observed_pose(graph,states[role],fighter)
                actual_geometry[role]=body.geometry(poses[role],0,details[role]['selected_model_parts'])
            slot,clock=S.BASE.source_role(states['owner']);OWN.need(clock==12,'Stable actual source endpoint clock must be12')
            old=old_rows[slot,clock];prefix=poses['owner'][0][0]@np.linalg.inv(np.array(old['world'])[0])
            OWN.need(np.array_equal(np.array(old['world'])[0],np.array(raised['world'])[0]),'Source root0 changed')
            candidate=POSE.pose(raised,profile,prefix)
            root_error=float(np.max(abs(candidate[0][0]-poses['owner'][0][0])))
            OWN.need(root_error<=1e-9,'Measured native owner root association changed')
            source_head=source_owned(raised,prefix,8);source_torso=source_owned(raised,prefix,2)
            OWN.need(source_head.shape==(88,3,3) and len(source_torso)>0,'Full actual evaluated source helmet/torso required')
            body,sprites,fighter,_meta=models['owner'];centres={j:np.r_[c,1.] for j,c,_ in sprites.parts}
            hands={name:(candidate[0][j]@centres[j])[:3] for j,name in ((12,'right'),(6,'left'))}
            radii={name:float(max(np.linalg.norm(piece[0],axis=1).max() for piece in pieces)*candidate[1][j]) for j,_c,pieces in sprites.parts for name in ([{12:'right',6:'left'}[j]] if j in (6,12) else [])}
            owner_root=worlds['owner'][states['owner']['TopN']][:3,3];forward=worlds['owner'][states['owner']['TopN']][:3,:3]@np.array([0.,0.,1.]);forward/=np.linalg.norm(forward)
            OWN.need(np.allclose(forward,[1.,0.,0.],atol=2e-6),'This reference qualifies actual ownerLR+1 only')
            midpoint=(hands['right']+hands['left'])/2.;point0=owner_root+float((midpoint-owner_root)@forward)*forward;point0[1]=midpoint[1]
            events={e['id']:e for e in actor['events']};snap=M.BASE.SELECT.select_direct(control['capture_alignment_snapshots'],ACTUAL_TICK,events,selection)[0]
            item=dict(case=case,row=row,states=states,models=models,poses=poses,worlds=worlds,details=details,
                old_root=worlds['target'][states['target']['TopN']],snapshot=snap,forward=forward,point0=point0,
                source_head=source_head,source_torso=source_torso,candidate=candidate,hands=hands,radii=radii,
                actual_geometry=actual_geometry,graph=graph,prefix=prefix)
            raw,position,tp,tg,tri,features,transport=target_at(item,0.,rotation,template)
            preferred=np.array([m['draw_joint'] in plan['preferred_anatomy_draw_joints'][case] for m in features])
            OWN.need(preferred.any(),'Preferred anatomical comparison domain is empty')
            contact={};full=[[0.,math.inf]];preferred_contact=[[0.,math.inf]]
            for name,hand in hands.items():
                values={}
                for label,subset in (('full_solid',tri),('preferred_anatomy',tri[preferred])):
                    intervals=[]
                    for triangle in subset:intervals.extend(M.triangle_contact_intervals(hand,forward,triangle,radii[name]))
                    values[label]=M.intersect([[0.,math.inf]],M.merge(intervals))
                full=M.intersect(full,values['full_solid']);preferred_contact=M.intersect(preferred_contact,values['preferred_anatomy'])
                contact[name]=dict(centre=hand.tolist(),visible_quad_outer_radius=radii[name],intervals=values)
            presented_head=S.BASE.triangle_owner(body,candidate,8);presented_torso=S.BASE.triangle_owner(body,candidate,2)
            body_mask=np.array([m['draw_joint'] in plan['distinct_body_draw_joints'][case] for m in features])
            forbidden=M.merge(M.collision_intervals(source_head,tri,forward,2.)+M.collision_intervals(presented_head,tri,forward,2.)+
                M.collision_intervals(source_torso,tri[body_mask],forward,2.)+M.collision_intervals(presented_torso,tri[body_mask],forward,2.))
            available=M.subtract(full,forbidden);preferred_available=M.subtract(preferred_contact,forbidden)
            common_full=M.intersect(common_full,available);common_preferred=M.intersect(common_preferred,preferred_available)
            report['cases'][case]=dict(domain=domain,graph=graph_info,source_clock=clock,source_owner_root_error=root_error,
                actual_owner_TopN_scale_RAW=states['owner']['dobjs'][str(states['owner']['TopN'])]['scale'],
                actual_target_TopN_scale_RAW=states['target']['dobjs'][str(states['target']['TopN'])]['scale'],
                source59_palm_reference_midpoint=midpoint.tolist(),frame_zero_offset_RAW=raw.hex(),contact=contact,
                full_solid_contact_intervals=full,preferred_anatomy_contact_intervals=preferred_contact,
                full_helmet_and_major_body_forbidden_intervals_margin2=forbidden,
                available_full_solid_intervals=available,available_preferred_intervals=preferred_available,
                preferred_mask_is_study_choice_not_user_requirement=True)
            prepared.append(item)
        OWN.need(len(prepared)==3,'Exactly three held endpoints required')
        report.update(common_full_solid_intervals=common_full,common_preferred_anatomy_intervals=common_preferred,
            constraint_outer_envelope_feasible=bool(common_full),prototype_plates=0,prototype_boards=0)
        if common_full:
            chosen_domain='preferred_anatomy' if common_preferred else 'full_solid_requires_deliberate_feature_review'
            intervals=common_preferred or common_full;chosen=intervals[-1]
            OWN.need(all(math.isfinite(v) for v in chosen),'A finite common contact band is required')
            offset=sum(chosen)/2.;report['single_prototype']=dict(domain=chosen_domain,interval=chosen,common_offset=offset,
                rule='midpoint of the forwardmost common interval, preferred anatomy when available; no sweep',cases={})
            for item in prepared:
                case=item['case'];raw,position,tp,tg,tri,features,transport=target_at(item,offset,rotation,template)
                details={}
                for name,point in item['hands'].items():
                    dist=S.SURFACE.point_triangles(point,tri);index=int(np.argmin(dist))
                    details[name]=dict(distance=float(np.sqrt(max(0.,dist[index]))),triangle=index,feature=features[index],
                        closest_point=S.closest_point(point,tri[index]).tolist(),outer_contact_envelope_only=True)
                candidate_geo=item['models']['owner'][0].geometry(item['candidate'],0,item['details']['owner']['selected_model_parts'])
                item.update(selected_target_pose=tp,selected_target_geometry=tg,selected_owner_geometry=candidate_geo,
                    selected_root=position,selected_frame=D.affine(raw))
                report['single_prototype']['cases'][case]=dict(frame_RAW=raw.hex(),native_equation_target_root=position.tolist(),
                    root_delta_not_mesh_gap=(position-item['old_root'][:3,3]).tolist(),rotation_RAW=rotation,
                    root_transport=transport,contact_features=details,
                    source_solid_helmet88_vs_target=S.SURFACE.surfaces(item['source_head'],tri),
                    source_torso_vs_target_major_body=S.SURFACE.surfaces(item['source_torso'],tri[np.array([m['draw_joint'] in plan['distinct_body_draw_joints'][case] for m in features])]))
            bounds={}
            for view,yaw in S.BASE.VIEWS.items():
                frames=[]
                for item in prepared:
                    models=item['models'];own_sprites=models['owner'][1];target_sprites=models['target'][1]
                    for tag,owner_pose,target_pose,geometry in (
                        ('ACTUAL284',item['poses']['owner'],item['poses']['target'],item['actual_geometry']['owner']+item['actual_geometry']['target']),
                        ('SOURCE59_HOST_FRAME',item['candidate'],item['selected_target_pose'],item['selected_owner_geometry']+item['selected_target_geometry'])):
                        geometry=geometry+own_sprites.geometry(owner_pose,yaw)
                        if target_sprites:geometry+=target_sprites.geometry(target_pose,yaw)
                        frames.append((item,tag,geometry))
                boxes=[VIEW.R.PV.bounds_of(g,yaw,0.) for _i,_t,g in frames]
                bound=VIEW.R.square_bounds(np.min([b[0] for b in boxes],0),np.max([b[1] for b in boxes],0));bounds[view]=[x.tolist() for x in bound]
                images=[]
                for item,tag,geometry in frames:
                    image=VIEW.R.PV.render(geometry,yaw,720,bound)
                    marks=[] if tag=='ACTUAL284' else [('frame',item['selected_frame'][:3,3],(255,200,40)),
                        ('gloveR',item['hands']['right'],(80,220,255)),('gloveL',item['hands']['left'],(80,220,255))]
                    image=item['graph'].annotate(image,marks,yaw,bound,720,f'{item["case"]} held20 {tag} {view} / CPU not GPU')
                    image.save(out/f'{item["case"]}-{tag}-{view}.png');images.append(image);report['prototype_plates']+=1
                VIEW.R.board(images,columns=2,width=448).save(out/f'held-comparison-{view}.png')
            report.update(prototype_boards=3,fixed_actual_host_union_camera_bounds=bounds)
        report.update(passed=True,source_or_contact_or_native_or_adoption_accepted=False,
            limits=['Three stable held20/sourceclock12 carriers only. No early Pull contact or frame trajectory is rejected or qualified here.',
                'Actual saved source59 poses are associated with each actual native owner root once. No fresh native body, source authoring, radius, push or physical scale change occurs.',
                'The stock-supported opposed unit basis implies native target rotation; groundY and all target non-TopN local poses/scales stay actual. This is a host prediction, not new CPU execution or manual yaw selection.',
                'Preferred anatomy masks are diagnostic choices. Full-solid feasibility can include head/helmet/clothing and requires a visibly deliberate natural grasp in the single prototype; no contact approval is inferred from widening a mask.',
                'Glove outer quad radii are necessary contact envelopes, not alpha/closed-palm surfaces. Surface separation does not by itself establish closed-volume noncontainment.',
                'Full source and presentation helmet/torso geometry constrain the scalar intervals. One interval centre is rendered only if common contact exists; no angle/offset grid or tuning.',
                'Future matched source needs continuous hidden frame, smooth Pull, captured-A5 compatibility and throw/abort entries while preserving events/damage/release. Current canonical and all58 history remain unchanged.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[0] is not None;checks={};errors={}
        for path,expected in watched.items():
            try:checks[str(path)]=sha(path.read_bytes())==expected
            except BaseException:checks[str(path)]=False;errors[str(path)]=traceback.format_exc()
        for name,group in protected.items():
            try:checks[str(group['path'])]={n:sha(v) for n,v in OWN.SAFE.snapshot(group['path'],group['bound']).items()}==group['sha256']
            except BaseException:checks[str(group['path'])]=False;errors[str(group['path'])]=traceback.format_exc()
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values()) and not errors)
        report['passed']=report['passed'] and report['final_protection']['all_exact']
        (out/'raised59-held-frame-study.json').write_bytes(OWN.encode(M.json_safe(report)))
        if not primary:OWN.need(report['passed'],'Protected held-frame study failed')
    print(json.dumps(dict(passed=report['passed'],constraint_feasible=report.get('constraint_outer_envelope_feasible'),prototype_plates=report.get('prototype_plates'),source_approved=False)))


if __name__=='__main__':main()
