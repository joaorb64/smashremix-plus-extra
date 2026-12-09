"""Cross-size visible-grasp/pivot design constraints on frozen native pairs.

No proposed offset is applied to rendered geometry or native/source state.
Line contacts are control-point constraints, not selected grasps or a universal
glove contract. Every hypothetical anchor is replayed through the native F32
position equation; the caller still preserves the actual ground Y.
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
from scripts.bomberman import render_owned_grab_step58_native_DK_v2 as ROUTE
from scripts.bomberman.analyze_capture_alignment_expected_v1 import alignment_from_actual_matrix
BASE=ROUTE.BASE;OWN=BASE.OWN;VIEW=BASE.VIEW;SURFACE=BASE.SURFACE
PLAN=Path(__file__).with_name('grab_step58_grasp_pivot_plan_v1.json')
PLAN_SHA='51c68d156a84739c81166ca1bbb0a228e392e69ea0ae1b55649cea5b30d6aea5'
TICKS=(6,7,17,18,20)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def vector(raw,offset=0):return np.array(struct.unpack_from('>3f',raw,offset))


def solid(model,pose,parts):
    geometry=model.geometry(pose,0,parts);metadata=[]
    for pr in model.primitives:
        chosen=parts.get(pr.draw_joint)
        if(pr.variant is None and chosen is not None)or(pr.variant is not None and chosen!=pr.variant):continue
        for face in pr.triangles:
            metadata.append(dict(object=pr.name,draw_joint=pr.draw_joint,game_joint=pr.draw_joint+4,
                variant=pr.variant,corner_rigid_owners=sorted(set(map(int,pr.owners[face])))))
    OWN.need(len(geometry)==len(metadata),'Actual geometry/ownership ordering mismatch')
    return geometry,np.array([g[0]for g in geometry]),metadata


def closest_point(point,triangle):
    a,b,c=triangle;edges=((a,b),(b,c),(c,a));candidates=[]
    n=np.cross(b-a,c-a);nn=float(n@n)
    if nn>1e-20:
        q=point-n*float((point-a)@n)/nn;e0=b-a;e1=c-a;v=q-a
        aa,bb,cc=float(e0@e0),float(e0@e1),float(e1@e1);den=aa*cc-bb*bb
        if den>1e-20:
            u=(cc*float(v@e0)-bb*float(v@e1))/den;w=(aa*float(v@e1)-bb*float(v@e0))/den
            if u>=-1e-10 and w>=-1e-10 and u+w<=1+1e-10:candidates.append(q)
    for start,end in edges:
        edge=end-start;t=np.clip(float((point-start)@edge)/max(float(edge@edge),1e-30),0.,1.)
        candidates.append(start+t*edge)
    return min(candidates,key=lambda q:float((q-point)@(q-point)))


def section(triangles,metadata,height):
    segments=[];coplanar=[]
    for index,triangle in enumerate(triangles):
        delta=triangle[:,1]-height;points=[]
        if np.all(np.abs(delta)<=1e-8):coplanar.append(index);continue
        for i,j in((0,1),(1,2),(2,0)):
            if abs(delta[i])<=1e-8:points.append(triangle[i])
            if delta[i]*delta[j]<0:
                t=-delta[i]/(delta[j]-delta[i]);points.append(triangle[i]+t*(triangle[j]-triangle[i]))
        unique=[]
        for point in points:
            if not any(np.linalg.norm(point-q)<1e-7 for q in unique):unique.append(point)
        if len(unique)==2:
            segments.append(dict(triangle=index,feature=metadata[index],endpoints=[q.tolist()for q in unique]))
    return dict(height=float(height),segments=segments,coplanar_triangle_indices=coplanar,
                no_section_is_not_permission_for_a_Y_or_hidden_offset_override=True)


def line_hits(point,direction,triangles,metadata):
    hits=[]
    for index,tri in enumerate(triangles):
        a,b,c=tri;e1=b-a;e2=c-a;h=np.cross(direction,e2);det=float(e1@h)
        if abs(det)<=1e-10:continue
        inv=1./det;rel=point-a;u=float(rel@h)*inv;q=np.cross(rel,e1);v=float(direction@q)*inv
        if u < -1e-8 or v < -1e-8 or u+v>1+1e-8:continue
        t=float(e2@q)*inv;contact=point+t*direction
        if not any(np.linalg.norm(contact-h['point'])<1e-6 for h in hits):
            hits.append(dict(parameter=t,point=contact,triangle=index,feature=metadata[index]))
    return sorted(hits,key=lambda h:h['parameter'])


def mathematical_relation(hand,contact,snapshot,current_root,parent_world):
    """Replay hypothetical pivot translation; never apply it to any pose."""
    old=bytes.fromhex(snapshot['matrix_after_actual_C9A38_RAW']);new=bytearray(old)
    delta=hand-contact;delta[1]=0.
    anchor=vector(old,0x30);proposed=anchor+delta
    struct.pack_into('>f',new,0x30,float(proposed[0]));struct.pack_into('>f',new,0x38,float(proposed[2]))
    result=alignment_from_actual_matrix(bytes(new),bytes.fromhex(snapshot['victim_neighbor_RAW']),bytes.fromhex(snapshot['victim_TopN_RAW']))
    root=np.array(result['transformed_point']);root[1]=current_root[1]
    actual_delta=root-current_root;residual=contact+actual_delta-hand
    return dict(mathematical_only_not_applied_to_any_pose=True,control_point_not_cosmetic_glove_surface=True,
        requested_root_XZ_delta=delta.tolist(),proposed_anchor_F32_RAW=bytes(new).hex(),
        exact_F32_helper_output=result['transformed_point'],hypothetical_ground_Y_preserved_root=root.tolist(),
        actual_F32_root_delta=actual_delta.tolist(),control_point_contact_residual=residual.tolist(),
        model_parent_frame_anchor_delta=(np.linalg.inv(parent_world[:3,:3])@delta).tolist())


def domain(models,rows):
    counts={};proof={}
    for role,(model,sprites,fighter,metadata)in models.items():
        joints=fighter.details['hi']['joints'];expected={77:25,2:26,8:27}[metadata['kind']]
        OWN.need(len(joints)==expected and len(joints)+4<=32,'Exact compiled/saved joint domain required')
        used={int(i)for p in model.primitives if p.variant is None for i in p.owners}
        decoded={p.draw_joint for p in model.primitives if p.variant is None and len(p.triangles)}
        if sprites:used.update(j for j,_c,_p in sprites.parts)
        missing=set()
        for row in rows:
            actor=row['actors'][role]
            for joint in joints:
                if not actor['joint_slots32'][joint.index+4]:
                    OWN.need(joint.dl is None and joint.index not in used,'Absent native node has used/default geometry')
                    missing.add(joint.index)
                elif joint.dl is not None:
                    OWN.need(joint.index in decoded,'A live native default-DL joint has no decoded solid coverage')
        counts[metadata['model_id']]=expected;proof[role]=dict(descriptors=expected,absent_unused=sorted(missing))
    return counts,proof


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing lease required')
    cap,out=OWN.chain(a.capture),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own artifact output required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact bounded design/readset plan required');plan=json.loads(plan_raw)
    paths={ROOT/n:h for n,h in plan['input_sha256'].items()};raw={f:f.read_bytes()for f in paths}
    OWN.need(all(sha(raw[f])==h for f,h in paths.items()),'Actual completed cross-size native inputs changed')
    for protected in(cap,ROOT/'extra_characters/Bomberman',*(f.parent for f in paths)):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Output overlaps input')
    helpers={ROOT/n:h for n,h in plan['helper_sha256'].items()};OWN.need(all(sha(f.read_bytes())==h for f,h in helpers.items()),'Frozen math/decode functions changed')
    subject=BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    watched={**paths,**helpers,PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes()),subject.rom_path:plan['ROM_sha256'],subject.symbols_path:plan['symbols_sha256']}
    source_before={n:{k:sha(v)for k,v in OWN.SAFE.snapshot(cap/n,12000 if n=='generated-src'else 2048).items()}for n in('inputs','parent-inputs','package','generated-src')}
    out.mkdir();report=dict(schema='bomberman-owned58-native-cross-size-visible-grasp-pivot-design-v1',passed=False,
        actual_baseline_carriers_and_poses_frozen=True,source_or_native_result_or_geometry_replaced=False,
        mathematical_relations_are_not_rendered_counterfactuals=True,new_source_or_offset_or_adoption_selected=False,cases={})
    try:
        all_prepared=[]
        for case,kind in plan['cases'].items():
            directory=ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1'
            control=json.loads(raw[directory/'lower-grab-control.json']);actor=json.loads(raw[directory/'actor.json'])
            OWN.need(control['passed']is True and actor['passed']is True and OWN.encode(control['subject'])==OWN.encode(dict(subject.report)),
                     'Complete actual matched native pair required')
            pair_rows=control['paired_pose_snapshots'];first=pair_rows[0]['actors'];OWN.need(first['target']['kind']==kind,'Actual target role differs')
            case_out=out/case;case_out.mkdir();models={role:VIEW.decode_actor(subject,first[role],case_out,role)for role in('owner','target')}
            if kind==77:
                # The generic target model remains actual C0. Mirror also owns
                # its compiled attached sprites; no Bom sprites are supplied to DK/Kirby.
                sid=subject.report['actual_File_aliases']['BOMBERMAN_FILE_SPRITES'];pkg=case_out/'target-native-pair'
                (pkg/'sprites.bin').write_bytes(bytes(subject.table[sid].extract('data')))
                body,_s,fighter,meta=models['target'];models['target']=(body,VIEW.R.AttachedSprites(pkg,fighter),fighter,meta)
            counts,domains=domain(models,pair_rows);graph,info=ROUTE.observed_graph();graph._owned_descriptor_counts=counts
            events={e['id']:e for e in actor['events']};win=next(e for e in actor['events']if e['kind']=='geometry'and e['result']==1)
            winning_joint=int.from_bytes(bytes.fromhex(win['hurt_bytes'])[4:8],'big')
            case_report=dict(actual_target_kind=kind,model_metadata={k:v[3]for k,v in models.items()},domain=domains,graph=info,
                winning_hurt_game_joint=winning_joint,rows=[]);report['cases'][case]=case_report
            for row in pair_rows:
                if row['tick']not in TICKS:continue
                states={};solids={};glyphs={};worlds={};poses={};details={}
                for role,(model,sprites,fighter,meta)in models.items():
                    current=row['actors'][role];pose,world,detail=ROUTE.observed_pose(graph,current,fighter)
                    geo,tri,ownership=solid(model,pose,detail['selected_model_parts'])
                    states[role]=current;solids[role]=(geo,tri,ownership);worlds[role]=world;poses[role]=pose;details[role]=detail
                owner=states['owner'];victim=states['target'];hand=graph.marker(worlds['owner'],owner,16,np.array([3.,2.,1.]));anchor=graph.marker(worlds['owner'],owner,28,np.zeros(3))
                root=worlds['target'][victim['TopN']][:3,3];prefix_at=victim['joint_slots32'][2]
                OWN.need(prefix_at and prefix_at==victim['dobjs'][str(victim['TopN'])]['child10'],'Actual capture prefix identity required')
                prefix=worlds['target'][prefix_at][:3,3]
                pivot_node=owner['dobjs'][str(owner['joint_slots32'][28])]
                OWN.need(pivot_node['parent14']==owner['joint_slots32'][4],'Actual authored pivot parent must remain body4')
                forward=worlds['owner'][owner['TopN']][:3,:3]@np.array([0.,0.,1.]);forward[1]=0.;forward/=np.linalg.norm(forward)
                snapshots=[s for s in control['capture_alignment_snapshots']if s['tick']==row['tick']and any(events.get(i,{}).get('kind')=='CapturePhysics'for i in s['pending_event_ids'])]
                OWN.need(len(snapshots)==1,'Unique actual CapturePhysics attachment operand snapshot required');snapshot=snapshots[0]
                replay=alignment_from_actual_matrix(bytes.fromhex(snapshot['matrix_after_actual_C9A38_RAW']),bytes.fromhex(snapshot['victim_neighbor_RAW']),bytes.fromhex(snapshot['victim_TopN_RAW']))
                OWN.need(max(abs(root[[0,2]]-np.array(replay['transformed_point'])[[0,2]]))==0,'Current native root X/Z differs from exact equation')
                tri,ownership=solids['target'][1:];dist=SURFACE.point_triangles(hand,tri);nearest=int(np.argmin(dist));closest=closest_point(hand,tri[nearest])
                OWN.need(abs(float(np.linalg.norm(closest-hand)**2)-float(dist[nearest]))<=1e-6,'Independent closest-feature math differs')
                contacts=[]
                for hit in line_hits(hand,forward,tri,ownership):
                    relation=mathematical_relation(hand,hit['point'],snapshot,root,worlds['owner'][owner['joint_slots32'][4]])
                    contacts.append(dict(line_parameter=hit['parameter'],world_point=hit['point'].tolist(),triangle=hit['triangle'],feature=hit['feature'],
                        same_game_joint_as_winning_hurt=hit['feature']['game_joint']==winning_joint,relation=relation))
                helmet=BASE.triangle_owner(models['owner'][0],poses['owner'],8);OWN.need(helmet.shape==(88,3,3),'Full actual helmet88 required')
                record=dict(tick=row['tick'],phase=row['phase'],hand_control_point=hand.tolist(),actual_capture_pivot=anchor.tolist(),
                    hand_to_pivot_vector=(anchor-hand).tolist(),actual_victim_root=root.tolist(),actual_victim_prefix_origin=prefix.tolist(),
                    prefix_XZ_minus_capture_pivot_XZ=(prefix[[0,2]]-anchor[[0,2]]).tolist(),inherited_facing_transition_separate=row['tick']==18,
                    actual_helper_unused_Y=replay['transformed_point'][1],actual_solid_bounds={role:dict(min=t[1].min((0,1)).tolist(),max=t[1].max((0,1)).tolist(),triangles=len(t[1]))for role,t in solids.items()},
                    current_helmet_vs_target_solid=SURFACE.surfaces(helmet,tri),
                    hand_to_nearest_solid=dict(distance=float(np.sqrt(max(0.,dist[nearest]))),point=closest.tolist(),triangle=nearest,feature=ownership[nearest]),
                    hand_height_cross_section=section(tri,ownership,float(hand[1])),longitudinal_line_contacts=contacts,
                    no_contact_or_section_does_not_authorize_guessed_offset=True)
                case_report['rows'].append(record);all_prepared.append((case,row,models,poses,solids,hand,anchor))
        OWN.need(len(all_prepared)==15,'All three five-sample actual carriers required')
        bounds={};written=0
        for view,yaw in BASE.VIEWS.items():
            geom=[]
            for case,row,models,poses,solids,hand,anchor in all_prepared:
                parts=solids['owner'][0]+solids['target'][0]
                for role in('owner','target'):
                    if models[role][1]:parts+=models[role][1].geometry(poses[role],yaw)
                geom.append(parts)
            boxes=[VIEW.R.PV.bounds_of(g,yaw,0.)for g in geom];bound=VIEW.R.square_bounds(np.min([b[0]for b in boxes],0),np.max([b[1]for b in boxes],0));bounds[view]=[x.tolist()for x in bound]
            by_case={k:[]for k in plan['cases']}
            for item,g in zip(all_prepared,geom):
                case,row,models,poses,solids,hand,anchor=item;image=VIEW.R.PV.render(g,yaw,640,bound)
                image=graph.annotate(image,[('hand',hand,(80,220,255)),('pivot',anchor,(255,200,40))],yaw,bound,640,f'{case} t{row["tick"]} {view} ACTUAL native284/R30')
                image.save(out/f'{case}-t{row["tick"]:02d}-{view}.png');by_case[case].append(image);written+=1
            for case,images in by_case.items():VIEW.R.board(images,columns=3,width=448).save(out/f'all-five-{case}-{view}.png')
        report.update(passed=True,baseline_native_plates=written,boards=9,shared_view_bounds=bounds,
            next_source_design='Select an anatomically visible grasp feature and compare the required grasp-to-common-pivot relation across sizes. A source-only relation must fit all normal samples without a guessed invisible offset; any future source study retains history and proves visible hold under fresh native execution.',
            limits=['All rendered carriers/poses are frozen actual native data. Mathematical line-contact root relations are not applied to geometry and do not earn feasibility/native/contact acceptance.',
                'The hand control point is not a solid sphere or texture-alpha surface. A line contact is not a selected universal glove/pivot contract.',
                'Ground Y is preserved in exact hypothetical equation replay. No radius/push/scale/yaw/pose/result override or source materialization occurs.',
                't18 inherited orientation is reported separately, not compensated by source offsets.',
                'Solid triangle surfaces and nearest features are geometry diagnostics, not complete inside tests, native RSP publication, GPU or gameplay acceptance.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        checks={str(f):sha(f.read_bytes())==h for f,h in watched.items()}
        checks.update({str(cap/n):{k:sha(v)for k,v in OWN.SAFE.snapshot(cap/n,12000 if n=='generated-src'else 2048).items()}==old for n,old in source_before.items()})
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()));report['passed']=report['passed']and all(checks.values())
        (out/'grasp-pivot-design.json').write_bytes(OWN.encode(report));OWN.need(all(checks.values()),'Actual native/source/helper inputs changed')
    print(json.dumps(dict(passed=report['passed'],baseline_plates=report.get('baseline_native_plates'),boards=report.get('boards'),source_or_native_fix_accepted=False)))


if __name__=='__main__':main()
