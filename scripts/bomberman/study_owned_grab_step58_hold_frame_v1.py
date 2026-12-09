"""One donor-derived hold-frame position-only host prototype.

Full baseline C9 proof precedes prediction. Actual victim rotations, Y and all
local poses stay frozen; only hypothetical X/Z translation is rendered. This
cannot prove the native facing effect of a newly authored heavy frame.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import hold_frame_reference_v1 as REF
from scripts.bomberman import study_owned_grab_step58_head_away_v1 as LOAD
from scripts.bomberman import study_owned_grab_step58_grasp_pivot_v1 as S
from scripts.bomberman import study_owned_grab_step58_grasp_pivot_v2 as SELECT

D=REF.D;OWN=S.OWN;VIEW=S.VIEW;ROUTE=S.ROUTE;SURFACE=S.SURFACE
PLAN=Path(__file__).with_name('grab_step58_hold_frame_plan_v1.json')
PLAN_SHA='08639bbe98f8cde86d04c73988d3bb961bcd42aa79ad098e8f7a74ae98e5eb13'
BASELINE=ROOT/'artifacts/bomberman/owned-grab-step58-grasp-pivot-design-20261208-v2'


def shift_geometry(geometry,delta):
    return [(t[0]+delta,*t[1:])for t in geometry]


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing lease required')
    cap,out=OWN.chain(a.capture),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own artifact output required')
    plan_raw=PLAN.read_bytes();OWN.need(D.sha(plan_raw)==PLAN_SHA,'Exact one-prototype/readset plan required');plan=json.loads(plan_raw)
    paths={ROOT/n:h for n,h in plan['input_sha256'].items()};paths.update({BASELINE/n:h for n,h in plan['required_cached_decode_readset'].items()})
    helpers={ROOT/n:h for n,h in plan['helper_sha256'].items()};watched={**paths,**helpers,PLAN:PLAN_SHA,Path(__file__):D.sha(Path(__file__).read_bytes())}
    OWN.need(all(D.sha(f.read_bytes())==h for f,h in watched.items()),'Frozen actual native/decode/math readset changed')
    for directory in(cap,BASELINE,ROOT/'extra_characters/Bomberman',*(f.parent for f in paths)):
        OWN.need(not(out==directory or out.is_relative_to(directory)or directory.is_relative_to(out)),'Output overlaps protected input')
    data={case:(json.loads((ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1/lower-grab-control.json').read_bytes()),
        json.loads((ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1/actor.json').read_bytes()))for case in plan['cases']}
    # Complete measured orientation/translation proof happens before computing
    # any changed frame. Unconsumed stack words remain raw metadata only.
    frame_proof=[D.validate_frame(s)for c,_actor in data.values()for s in c['capture_alignment_snapshots']]
    OWN.need(len(frame_proof)==46 and all(not x['signed_zero_differences']for x in frame_proof),
        'All46 complete12-consumed-word C9 frames must be bit-exact first')
    subject=S.BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    mario=json.loads(D.MARIO.read_bytes());donor=REF.donor(subject.rom,subject.table,mario)
    baseline=json.loads((BASELINE/'grasp-pivot-design.json').read_bytes())
    OWN.need(baseline['passed']is True and baseline['final_protection']['all_exact']is True,'Actual complete cross-size baseline required')
    watched[subject.rom_path]=plan['ROM_sha256'];watched[subject.symbols_path]=plan['symbols_sha256']
    protected={cap/n:{k:D.sha(v)for k,v in OWN.SAFE.snapshot(cap/n,12000 if n=='generated-src'else 2048).items()}
        for n in('inputs','parent-inputs','package','generated-src')}
    out.mkdir();report=dict(schema='bomberman-one-weighted-donor-hold-frame-XZ-only-host-study-v1',passed=False,
        baseline_full_C9_46_bit_exact=frame_proof,donor=donor['metadata'],source_or_native_or_current_pose_replaced=False,
        victim_all_rotations_facing_and_Y_frozen=True,prototype_count=1,per_victim_tuning_or_sweep=False,cases={})
    try:
        prepared=[];selection=[]
        for case,kind in plan['cases'].items():
            control,actor=data[case]
            OWN.need(control['passed']is True and actor['passed']is True and OWN.encode(control['subject'])==OWN.encode(dict(subject.report)),
                'Exact complete actual native subject required')
            rows=control['paired_pose_snapshots'];metadata=baseline['cases'][case]['model_metadata']
            models={role:LOAD.meshes(BASELINE/case,subject,role,metadata[role])for role in('owner','target')}
            if kind==77:
                body,_sprites,fighter,meta=models['target']
                models['target']=(body,VIEW.R.AttachedSprites(BASELINE/case/'target-native-pair',fighter),fighter,meta)
            counts,domains=S.domain(models,rows);graph,graph_info=ROUTE.observed_graph();graph._owned_descriptor_counts=counts
            owner_body,owner_sprites,owner_fighter,_=models['owner'];centers={j:np.r_[c,1.]for j,c,_pieces in owner_sprites.parts}
            events={e['id']:e for e in actor['events']};case_report=dict(actual_kind=kind,domain=domains,graph=graph_info,rows=[]);report['cases'][case]=case_report
            for row in rows:
                if row['tick']not in S.TICKS:continue
                geometry={};triangles={};poses={};worlds={};states=row['actors']
                for role,(body,sprites,fighter,meta)in models.items():
                    pose,world,details=ROUTE.observed_pose(graph,states[role],fighter)
                    geo,tri,_owner_meta=S.solid(body,pose,details['selected_model_parts'])
                    poses[role]=pose;worlds[role]=world;geometry[role]=geo;triangles[role]=tri
                snapshot=SELECT.select_direct(control['capture_alignment_snapshots'],row['tick'],events,selection)[0]
                actor_root=snapshot['actual_owner_joint_ancestor_chain'][-1]
                actor_frame=D.affine(bytes.fromhex(actor_root['Parts_RAW'])[0x50:0x90]);scale=D.vec(bytes.fromhex(actor_root['DObj_header_RAW']),0x40)
                OWN.need(scale[0]==scale[1]==scale[2]>0,'Measured Hero uniform actor scale required')
                right=(poses['owner'][0][12]@centers[12])[:3];left=(poses['owner'][0][6]@centers[6])[:3]
                slot,clock=S.BASE.source_role(states['owner'])
                anchor,rotation,reference=REF.reference(donor,actor_frame,left,right,states['owner']['status'],clock,float(scale[0]))
                candidate_raw=REF.frame_input(snapshot,anchor,rotation)
                helper=S.alignment_from_actual_matrix(candidate_raw,bytes.fromhex(snapshot['victim_neighbor_RAW']),bytes.fromhex(snapshot['victim_TopN_RAW']))
                victim=states['target'];actual_root=worlds['target'][victim['TopN']][:3,3];candidate_root=np.array(helper['transformed_point']);candidate_root[1]=actual_root[1]
                delta=candidate_root-actual_root;OWN.need(delta[1]==0,'No hypothetical victim Y change allowed')
                changed_target=triangles['target']+delta;helmet=S.BASE.triangle_owner(owner_body,poses['owner'],8)
                OWN.need(helmet.shape==(88,3,3),'Full88 actual helmet required')
                parent=snapshot['actual_owner_joint_ancestor_chain'][1];parent_frame=D.affine(bytes.fromhex(parent['Parts_RAW'])[0x50:0x90])
                current_frame=D.affine(bytes.fromhex(snapshot['matrix_after_actual_C9A38_RAW']))
                record=dict(tick=row['tick'],phase=row['phase'],source_action=slot,source_clock=clock,reference=reference,
                    actual_right_visible_glove_center=right.tolist(),actual_left_visible_glove_center=left.tolist(),
                    source_only_candidate_heavy_local_translation=(np.linalg.inv(parent_frame)@np.r_[anchor,1.])[:3].tolist(),
                    proposed_C9_input_RAW=candidate_raw.hex(),actual_C9_input_RAW=snapshot['matrix_after_actual_C9A38_RAW'],
                    actual_victim_root=actual_root.tolist(),host_victim_root_XZ_only=candidate_root.tolist(),host_root_delta=delta.tolist(),
                    actual_victim_rotation_RAW_unchanged=victim['dobjs'][str(victim['TopN'])]['rotate'],
                    current_full_capture_frame=current_frame.tolist(),candidate_full_capture_frame=D.affine(candidate_raw).tolist(),
                    candidate_rotation_used_in_position_equation_only=True,t18_orientation_and_hook_not_simulated=row['tick']==18,
                    actual_helmet_vs_actual_target=SURFACE.surfaces(helmet,triangles['target']),
                    actual_helmet_vs_XZ_only_target=SURFACE.surfaces(helmet,changed_target),
                    visible_glove_center_distances_to_XZ_only_target={name:float(np.sqrt(max(0.,SURFACE.point_triangles(point,changed_target).min())))for name,point in(('right',right),('left',left))},
                    glyph_quad_context={},source_arm_or_grip_pose_changed=False)
                glyphs={}
                for view,yaw in S.BASE.VIEWS.items():
                    owner_glyphs=owner_sprites.geometry(poses['owner'],yaw);target_glyphs=[]
                    if models['target'][1]:target_glyphs=models['target'][1].geometry(poses['target'],yaw)
                    glyphs[view]=(owner_glyphs,target_glyphs)
                    at=0;quad={}
                    for joint,_center,pieces in owner_sprites.parts:
                        selected=owner_glyphs[at:at+len(pieces)];at+=len(pieces)
                        if joint in(6,12):quad['left'if joint==6 else'right']=SURFACE.surfaces(np.array([g[0]for g in selected]),changed_target)
                    record['glyph_quad_context'][view]=quad
                case_report['rows'].append(record)
                actual_geo=geometry['owner']+geometry['target'];candidate_geo=geometry['owner']+shift_geometry(geometry['target'],delta)
                prepared.append((case,row,actual_geo,candidate_geo,glyphs,delta,right,left))
        OWN.need(len(prepared)==15,'All actual three-size/five-carrier samples required')
        bounds={};written=0
        for view,yaw in S.BASE.VIEWS.items():
            geometries=[]
            for case,row,actual,changed,glyphs,delta,right,left in prepared:
                own_glyph,target_glyph=glyphs[view]
                geometries.extend((actual+own_glyph+target_glyph,changed+own_glyph+shift_geometry(target_glyph,delta)))
            boxes=[VIEW.R.PV.bounds_of(g,yaw,0.)for g in geometries]
            bound=VIEW.R.square_bounds(np.min([b[0]for b in boxes],0),np.max([b[1]for b in boxes],0));bounds[view]=[x.tolist()for x in bound]
            images={case:[]for case in plan['cases']}
            for index,g in enumerate(geometries):
                case,row,_a,_c,_glyph,delta,right,left=prepared[index//2];label='ACTUAL'if index%2==0 else'HOST_FRAME_XZ_ONLY'
                image=VIEW.R.PV.render(g,yaw,640,bound)
                image=graph.annotate(image,[('R grip',right,(80,220,255)),('L support',left,(255,200,40))],yaw,bound,640,f'{case} t{row["tick"]} {label} {view}')
                image.save(out/f'{case}-t{row["tick"]:02d}-{label}-{view}.png');images[case].append(image);written+=1
            for case,plates in images.items():VIEW.R.board(plates,columns=2,width=448).save(out/f'all-five-{case}-{view}.png')
        report.update(passed=True,plates=written,boards=9,shared_view_bounds=bounds,operand_selection=selection,
            source_or_native_facing_or_contact_or_adoption_accepted=False,
            source_design='Existing one-hand reach/step transitions into existing two-hand support. A single actual donor frame is expressed in the same clock-weighted reference on both rigs; no unreachable symmetric-left goal or per-target adjustment.',
            limits=['Donor points are recorded hand-joint origins; Hero points are visible sprite centres. The retarget is one measured semantic hypothesis, not a universal surface-grip contract.',
                'Full donor frame changes only exact hypothetical native position-equation inputs. Victim local rotations/facing, Y, all poses andt18 remain actual/frozen; any facing requirement is separate.',
                'Candidate C9 input matrices are unencoded host inputs, not proof of a newly authored native frame builder or native Euler publication.',
                'Glove texture-alpha shape is retained in images. Quad crossing/point distance alone cannot approve visible grip.',
                'Source58/body/arms/gloves/history remain untouched. No source action or packet was created. Future new A8 endpoint and A9/AA/abort handoffs remain explicitly pending.',
                'Observed-route decode only; optional unselected malformed modelpart notes from the baseline remain limitations. CPU geometry is not native RSP/GPU/gameplay proof.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        checks={str(f):D.sha(f.read_bytes())==h for f,h in watched.items()}
        checks.update({str(p):{k:D.sha(v)for k,v in OWN.SAFE.snapshot(p,12000 if p.name=='generated-src'else 2048).items()}==old for p,old in protected.items()})
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()));report['passed']=report['passed']and all(checks.values())
        (out/'hold-frame-study.json').write_bytes(OWN.encode(report));OWN.need(all(checks.values()),'Frozen readsets changed')
    print(json.dumps(dict(passed=report['passed'],plates=report.get('plates'),boards=report.get('boards'),source_or_native_acceptance=False)))


if __name__=='__main__':main()
