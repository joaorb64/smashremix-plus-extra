"""Same-bone lower-surface regrasp at actual source59 control height.

Each real horizontal surface segment supplies an analytic placement family;
existing triangle SAT removes conflicts. No angle/offset grid, new bone, Y or
Euler change, native execution, runtime storage, source save or render occurs.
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

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import audit_grab_contact_feature_persistence_v1 as BASE

FIT,OWN,S,D,M,ROUTE=BASE.FIT,BASE.OWN,BASE.S,BASE.D,BASE.M,BASE.ROUTE
PLAN=Path(__file__).with_name('grab_same_bone_regrasp_plan_v1.json')
PLAN_SHA='f5cea4bedf4009cb06e3149ae153dcfb38ff94630a3f4b2e67be3292d0754557'
TICKS=(6,7,17,18,20)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def sections(triangles,height):
    """Use the existing section tolerances; retain tangent/coplanar cases."""
    result=[];coplanar=[]
    for index,triangle in enumerate(triangles):
        delta=triangle[:,1]-height;points=[]
        if np.all(abs(delta)<=1e-8):
            coplanar.append(index);continue
        for i,j in ((0,1),(1,2),(2,0)):
            if abs(delta[i])<=1e-8:points.append(triangle[i])
            if delta[i]*delta[j]<0:
                t=-delta[i]/(delta[j]-delta[i]);points.append(triangle[i]+t*(triangle[j]-triangle[i]))
        unique=[]
        for point in points:
            if not any(np.linalg.norm(point-other)<1e-7 for other in unique):unique.append(point)
        OWN.need(len(unique)<=2,'Unsupported horizontal triangle section topology')
        if unique:
            result.append(dict(triangle=index,start=unique[0],end=unique[-1],tangent=len(unique)==1))
    return result,coplanar


def place_sections(segments,palm,target,major,source_head,presented_head,source_torso,presented_torso):
    records=[];choices=[]
    for index,segment in enumerate(segments):
        start,end=segment['start'],segment['end'];edge=end-start
        delta0=palm-start;delta0[1]=0.
        direction=-edge.copy();direction[1]=0.
        shifted=target+delta0
        forbidden=M.merge(M.collision_intervals(source_head,shifted,direction,2.)+
            M.collision_intervals(presented_head,shifted,direction,2.)+
            M.collision_intervals(source_torso,shifted[major],direction,2.)+
            M.collision_intervals(presented_torso,shifted[major],direction,2.))
        allowed=M.subtract([[0.,1.]],forbidden)
        candidates=[]
        for interval in allowed:
            t=sum(interval)/2.;point=start+t*edge;delta=delta0+t*direction
            candidate=dict(segment=index,triangle=segment['triangle'],interval=interval,parameter=t,
                point=point,delta=delta,cost=float(delta@delta),vertical_residual=float(point[1]-palm[1]))
            choices.append(candidate)
            candidates.append(dict(parameter=t,squared_XZ_shift=candidate['cost'],root_delta=delta.tolist(),
                                   vertical_residual=candidate['vertical_residual']))
        records.append(dict(triangle=segment['triangle'],start=start.tolist(),end=end.tolist(),
            tangent=segment['tangent'],forbidden_parameter_intervals=forbidden,allowed_parameter_intervals=allowed,
            interval_centre_candidates=candidates))
    # One explicitly declared choice; no pose or offset sampling. It is a
    # surface-derived regrasp proposal, never an actual native attachment.
    selected=min(choices,key=lambda c:(c['cost'],c['triangle'],c['segment'],c['parameter'])) if choices else None
    return records,selected


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capture','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing lease required')
    cap,out=OWN.chain(a.capture),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own output required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact same-bone surface regrasp plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen actual surfaces/records/math changed')
    for folder in (cap,ROOT/'extra_characters/Bomberman',*(f.parent for f in watched)):
        OWN.need(not(out==folder or out.is_relative_to(folder) or folder.is_relative_to(out)),'Output overlaps protected input')
    evidence=json.loads((ROOT/plan['rigid_feature_receipt']).read_bytes())
    OWN.need(evidence['passed'] is True and evidence['final_protection']['all_exact'] is True
             and all(evidence['rigid_subset_adapter']['checks'].values()),'Complete actual rigid-feature evidence required')
    subject=S.BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    watched.update({subject.rom_path:plan['ROM_sha256'],subject.symbols_path:plan['symbols_sha256']})
    protected={}
    for name in ('inputs','parent-inputs','package','generated-src'):
        bound=12000 if name=='generated-src' else 2048
        protected[name]=dict(path=cap/name,bound=bound,hashes={n:sha(v) for n,v in OWN.SAFE.snapshot(cap/name,bound).items()})
    author=json.loads(FIT.AUTHOR.read_bytes())
    OWN.need(author['passed'] is True and author['source_saved'] is True and author['candidate_Actions']==59
             and author['source_Actions']==58 and author['candidate_SHA256']==FIT.SCENE_SHA
             and author['source_RAW']==protected['inputs']['hashes'] and author['final_protection']['all_exact'] is True,
             'Actual saved source59 and matched source58 authority required')
    raised={float(r['tick']):r for r in author['quarter_rows']}
    old=json.loads(M.SOURCE.read_bytes());old_rows={(r['slot'],float(r['tick'])):r for r in old['quarter_rows']}
    profile=json.loads((cap/'inputs/profile.json').read_bytes())
    baseline=json.loads((M.BASE.BASELINE/'grasp-pivot-design.json').read_bytes())
    out.mkdir();report=dict(schema='bomberman-source59-same-caught-bone-surface-regrasp-feasibility-v1',passed=False,
        proposed_rule='At the actual dominant visible-control height, use real same-bone surface cross-sections. Remove full source/presentation helmet and torso conflicts, then select one minimum-XZ-shift interval-centre candidate.',
        native_or_source_or_runtime_changed=False,rendered_plates=0,cases={})
    try:
        supported=0;unresolved=0;selection=[]
        for case,kind in plan['cases'].items():
            folder=ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1'
            control,actor=(json.loads((folder/n).read_bytes()) for n in ('lower-grab-control.json','actor.json'))
            OWN.need(control['passed'] is True and actor['passed'] is True
                     and OWN.encode(control['subject'])==OWN.encode(dict(subject.report)),'Exact complete native carrier required')
            prior=evidence['cases'][case];pointer=prior['native_collision']['hurt_DObj'];draw=prior['caught_draw_index']
            provenance=prior['canonical_caught_rigid_coordinates']['corner_provenance']
            canonical=np.array([p['canonical_owner_local_corners'] for p in provenance])
            OWN.need(sha(canonical.astype('>f8').tobytes())==prior['canonical_caught_rigid_coordinates']['canonical_F64_BE_SHA256']
                     and all(p['corner_owner_indices']==[draw,draw,draw] for p in provenance),
                     'Exact retained canonical same-bone surface required')
            models={role:M.STOCK.CACHE.meshes(M.BASE.BASELINE/case,subject,role,baseline['cases'][case]['model_metadata'][role])
                    for role in ('owner','target')}
            counts,domain=S.domain(models,control['paired_pose_snapshots']);graph,info=ROUTE.observed_graph();graph._owned_descriptor_counts=counts
            result=dict(kind=kind,caught_DObj=pointer,caught_draw=draw,canonical_rigid_triangles=len(canonical),
                        no_new_bone_or_per_kind_shift=True,domain=domain,graph=info,rows=[]);report['cases'][case]=result
            prior_rows={r['tick']:r for r in prior['rows']};last_point=None
            rows=[r for r in control['paired_pose_snapshots'] if r['tick'] in TICKS]
            OWN.need([r['tick'] for r in rows]==list(TICKS),'Exact five actual Pull/held observations required')
            for row in rows:
                states=row['actors'];poses,worlds,details={},{},{}
                for role,(_body,_sprites,fighter,_meta) in models.items():
                    poses[role],worlds[role],details[role]=ROUTE.observed_pose(graph,states[role],fighter)
                OWN.need(states['target']['joint_slots32'][draw+4]==pointer,'Caught-bone identity changed')
                joint=worlds['target'][pointer]
                error=float(np.max(abs(joint-np.array(prior_rows[row['tick']]['caught_joint_world']))))
                OWN.need(error<=1e-9,'Actual cached joint reconstruction differs beyond existing F64 budget')
                surface=(np.c_[canonical.reshape(-1,3),np.ones(canonical.size//3)]@joint.T)[:,:3].reshape(-1,3,3)
                slot,clock=S.BASE.source_role(states['owner']);source=raised[float(clock)];old_row=old_rows[slot,float(clock)]
                OWN.need(np.array_equal(np.array(source['world'])[0],np.array(old_row['world'])[0]),'Source59 root context changed')
                prefix=poses['owner'][0][0]@np.linalg.inv(np.array(old_row['world'])[0]);candidate=FIT.POSE.pose(source,profile,prefix)
                arm=prior_rows[row['tick']]['source59_arm_workspace']['derived_visible_solid_feature_track']['right_dominant']
                palm=np.array(arm['visible_sprite_control'])
                centres={j:c for j,c,_parts in models['owner'][1].parts}
                OWN.need(np.max(abs(BASE.transform(candidate[0][12],centres[12])-palm))<=1e-9,'Actual source59 dominant control differs')
                segments,coplanar=sections(surface,float(palm[1]));unresolved+=int(bool(coplanar))
                geometry,tri,features=S.solid(models['target'][0],poses['target'],details['target']['selected_model_parts'])
                major=np.array([f['draw_joint'] in plan['distinct_body_draw_joints'][case] for f in features])
                source_head=FIT.source_owned(source,prefix,8);source_torso=FIT.source_owned(source,prefix,2)
                body=models['owner'][0];presented_head=S.BASE.triangle_owner(body,candidate,8);presented_torso=S.BASE.triangle_owner(body,candidate,2)
                OWN.need(source_head.shape==presented_head.shape==(88,3,3),'Both full source/presentation helmets required')
                intervals,chosen=place_sections(segments,palm,tri,major,source_head,presented_head,source_torso,presented_torso)
                ymin,ymax=float(surface[:,:,1].min()),float(surface[:,:,1].max())
                low,high=arm['necessary_vertical_interval'];overlap=[max(low,ymin),min(high,ymax)]
                record=dict(tick=row['tick'],source_clock=clock,target_status=states['target']['status'],
                    actual_target_rotation_RAW=states['target']['dobjs'][str(states['target']['TopN'])]['rotate'],
                    inherited_t18_order_kept_actual=row['tick']==18,actual_joint_reassociation_error=error,
                    dominant_control=palm.tolist(),same_bone_surface_Y_range=[ymin,ymax],
                    frozen_shoulder_necessary_vertical_range=[low,high],
                    necessary_vertical_surface_overlap=overlap if overlap[0]<=overlap[1] else [],
                    hand_height_cross_section_segments=len(segments),coplanar_interior_triangles_unresolved=coplanar,
                    continuous_surface_segment_constraints=intervals,selected_candidate=None,
                    same_source59_acting_and_target_Y_Euler_and_scale=True)
                result['rows'].append(record)
                if chosen is not None and not coplanar:
                    supported+=1;point,delta=chosen['point'],chosen['delta']
                    local=BASE.transform(np.linalg.inv(joint),point)
                    shifted=tri+delta;left=BASE.transform(candidate[0][6],centres[6])
                    snap=M.BASE.SELECT.select_direct(control['capture_alignment_snapshots'],row['tick'],
                        {e['id']:e for e in actor['events']},selection)[0]
                    proof=D.validate_frame(snap);frame=bytes.fromhex(snap['matrix_after_actual_C9A38_RAW'])
                    changed=M.raw_frame(frame,D.affine(frame)[:3,3]+delta)
                    output=S.alignment_from_actual_matrix(changed,bytes.fromhex(snap['victim_neighbor_RAW']),bytes.fromhex(snap['victim_TopN_RAW']))
                    record['selected_candidate']=dict(surface_triangle_in_canonical_subset=chosen['triangle'],
                        surface_triangle_provenance=provenance[chosen['triangle']],
                        segment_parameter_interval=chosen['interval'],parameter=chosen['parameter'],
                        actual_surface_point=point.tolist(),derived_same_bone_local_point=local.tolist(),
                        root_XZ_delta=delta.tolist(),vertical_residual=chosen['vertical_residual'],
                        previous_observed_selected_local_distance=None if last_point is None else float(np.linalg.norm(local-last_point)),
                        only_five_observations_not_continuous_slide_proof=True,
                        full_source_helmet_vs_target=S.SURFACE.surfaces(source_head,shifted),
                        full_presentation_helmet_vs_target=S.SURFACE.surfaces(presented_head,shifted),
                        source_torso_vs_major_target=S.SURFACE.surfaces(source_torso,shifted[major]),
                        presentation_torso_vs_major_target=S.SURFACE.surfaces(presented_torso,shifted[major]),
                        free_support_control_to_target_surface_distance=float(np.sqrt(max(0.,S.SURFACE.point_triangles(left,shifted).min()))),
                        actual_baseline_C9_proof=proof,proposed_C9_RAW=changed.hex(),
                        exact_existing_F32_position_equation=output,
                        regrasp_is_derived_host_candidate_not_native_or_authored=True)
                    last_point=local
                print(json.dumps(dict(case=case,tick=row['tick'],segments=len(segments),cleared_candidate=record['selected_candidate'] is not None)),flush=True)
        report.update(passed=True,observations=15,cleared_candidate_observations=supported,
            unresolved_coplanar_observations=unresolved,all15_fixed_hand_height_constraints_supported=supported==15 and unresolved==0,
            source_or_runtime_or_native_attachment_or_adoption_accepted=False,
            limits=['One existing source59 pose sequence, same caught bone, actual Y/Euler/local target poses and physical scales. No new authoring/runtime storage/CPU/raster occurs.',
                'The nearest rigid feature is intentionally allowed to change: this is a possible slide/regrasp, not persistence of the original contact point or a native contact output.',
                'Each triangle-height section is solved as a continuous segment family with the existing margin2 SAT. No angle, height, pose or offset grid is sampled.',
                'One interval-centre choice per row uses minimum squared XZ shift and stable triangle/segment ties. This is one measured geometric rule, not selected runtime behavior or a source frame common to every victim.',
                'Coplanar triangle interiors are explicitly unresolved; no completeness or feasibility is credited for those observations.',
                'Whole source/presentation helmets and torso/major-body surfaces remain in every conflict test. Local hand/arm contact may be intentional; closed-volume containment, texture alpha and natural grip still require critical visual review.',
                'Support-arm contact is measured, not forced. Five observations cannot prove smooth regrasp, full Pull motion, facing-reset ordering or A8-to-throw joins.',
                'A negative fixed-height result does not reject source hand-height/articulation alternatives within the reported actual link workspace. No per-kind hidden translation or target-Y change is authorized.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[0] is not None;checks,errors={},{}
        for f,h in watched.items():
            try:checks[str(f)]=sha(f.read_bytes())==h
            except BaseException:checks[str(f)]=False;errors[str(f)]=traceback.format_exc()
        for name,g in protected.items():
            try:checks[str(g['path'])]={n:sha(v) for n,v in OWN.SAFE.snapshot(g['path'],g['bound']).items()}==g['hashes']
            except BaseException:checks[str(g['path'])]=False;errors[str(g['path'])]=traceback.format_exc()
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values()) and not errors)
        report['passed']=report['passed'] and report['final_protection']['all_exact']
        (out/'same-bone-regrasp.json').write_bytes(OWN.encode(M.json_safe(report)))
        if not primary:OWN.need(report['passed'],'Protected same-bone regrasp audit failed')
    print(json.dumps(dict(passed=report['passed'],supported=supported,observations=15,source_or_runtime_accepted=False)))


if __name__=='__main__':main()
