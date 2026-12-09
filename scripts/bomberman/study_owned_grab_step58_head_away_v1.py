"""One captor-neck host counterfactual on the actual native DK carriers.

No actor/source/native state is changed. Root runs geometry/raster work under
the existing sole lease. A clearance metric never implies natural posture.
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
from scripts.bomberman import render_owned_grab_step58_native_DK_v2 as ROUTE
BASE=ROUTE.BASE
OWN=BASE.OWN
VIEW=BASE.VIEW
SURFACE=BASE.SURFACE
PLAN=Path(__file__).with_name('grab_step58_head_away_plan_v1.json')
PLAN_SHA='64c1524d77b36b8b04e5861d36d48b1838987822908cb4572817ecd2f07361c2'
TICKS=(6,7,17,18,20)
VIEWS=BASE.VIEWS


def sha(raw):return hashlib.sha256(raw).hexdigest()


def inventory(path):
    return {n:sha(b)for n,b in OWN.SAFE.snapshot(path,2048).items()}


def meshes(native_preview,subject,role,metadata):
    package=native_preview/(role+'-native-pair');decode=native_preview/(role+'-model-decode')
    main=subject.table[metadata['Main_id']];model=subject.table[metadata['model_id']]
    expanded,external=VIEW.EX.rom_external_data(subject.table,model)
    OWN.need((package/'main.bin').read_bytes()==bytes(main.extract('data'))
             and(package/'character.bin').read_bytes()==expanded,'Existing decode has a different actual compiled pair')
    head=lambda value:0x3FFFC if value is None else value
    fighter=VIEW.R.MF.load(package/'main.bin',package/'character.bin',head(main.tbl),head(main.res),head(model.tbl),external)
    body=VIEW.R.AnimatedModel(package,decode,fighter,0)if role=='owner'else VIEW.NativeRigidModel(package,decode,fighter)
    sprites=None
    if role=='owner':
        sid=subject.report['actual_File_aliases']['BOMBERMAN_FILE_SPRITES']
        OWN.need((package/'sprites.bin').read_bytes()==bytes(subject.table[sid].extract('data')),'Actual owned sprite resource mismatch')
        sprites=VIEW.R.AttachedSprites(package,fighter)
    return body,sprites,fighter,metadata


def head_only(pose,fighter):
    joints=fighter.details['hi']['joints']
    descendants={7}
    for joint in joints:
        if joint.parent in descendants:descendants.add(joint.index)
    OWN.need(descendants=={7,8}and joints[8].parent==7,'Exact neck/head-only source hierarchy required')
    rotation=np.eye(4);rotation[:3,:3]=VIEW.R.MF.rot_zyx(-math.pi/4,0.,0.)
    world,scales=pose;candidate=(world.copy(),scales.copy())
    delta=world[7]@rotation@np.linalg.inv(world[7])
    candidate[0][7]=world[7]@rotation
    candidate[0][8]=delta@world[8]
    unchanged=[i for i in range(len(world))if i not in(7,8)]
    OWN.need(np.array_equal(candidate[0][unchanged],world[unchanged])and np.array_equal(candidate[1],scales),
             'Non-head pose/scale changed')
    fixed_length_error=abs(np.linalg.norm(world[8,:3,3]-world[7,:3,3])-np.linalg.norm(candidate[0][8,:3,3]-candidate[0][7,:3,3]))
    OWN.need(fixed_length_error<=2e-5,'Rigid head link length changed')
    singular=np.linalg.svd(delta[:3,:3],compute_uv=False)
    OWN.need(np.max(abs(singular-1))<=2e-6,'Head-only world operation is not a rigid rotation')
    return candidate,delta,dict(native_source_neck=7,native_source_head=8,local_X_degrees=-45.,
        fixed_head_link_error=float(fixed_length_error),delta_linear_singular_values=singular.tolist(),
        all_other23_world_matrices_and_all_scales_exact=True)


def source_reference(row,prefix,rotation):
    world=np.array(row['world']);delta=world[7]@rotation@np.linalg.inv(world[7])
    helmet_names=('hi_j08_piece001','hi_j08_piece002')
    knob=next(n for n,m in row['meshes'].items()if m.get('source_sprite')and set(m['rigid_source_owner_indices'])=={8})
    baseline=np.concatenate([BASE.source_mesh(row,n,prefix)for n in helmet_names])
    candidate=np.concatenate([BASE.source_mesh(row,n,prefix@delta)for n in helmet_names])
    return baseline,candidate,BASE.source_mesh(row,knob,prefix@delta)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('capture','native-preview','source-study','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing lease required')
    cap,preview,study,out=(OWN.chain(v,missing=i==3)for i,v in enumerate((a.capture,a.native_preview,a.source_study,a.output)))
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own artifact output required')
    for path in(cap,preview,study,ROOT/'extra_characters/Bomberman'):
        OWN.need(not(out==path or out.is_relative_to(path)or path.is_relative_to(out)),'Output overlaps protected input')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact one-candidate/readset plan required');plan=json.loads(plan_raw)
    OWN.need(inventory(preview)==plan['preview_readset'],'Actual completed native preview/decode inventory changed')
    OWN.need(all(sha((ROOT/n).read_bytes())==h for n,h in plan['helpers'].items()),'Frozen source/math helpers changed')
    native_path=preview/'native-DK-paired-surfaces.json';native=json.loads(native_path.read_bytes())
    OWN.need(native['passed']is True and native['final_protection']['all_exact']is True,'Completed actual native baseline preview required')
    control_path=ROOT/'artifacts/bomberman/owned-grab-step58-native-DK-20261208-v1/lower-grab-control.json'
    control_raw=control_path.read_bytes();OWN.need(sha(control_raw)==BASE.CONTROL_SHA,'Exact actual native carrier required')
    control=json.loads(control_raw)
    source_path=study/'source-step58-study.json';source_raw=source_path.read_bytes();OWN.need(sha(source_raw)==OWN.AUTHOR_SHA,'Exact saved source58 evaluation required')
    source=json.loads(source_raw);source_rows={(x['slot'],x['tick']):x for x in source['quarter_rows']}
    subject=BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['native_ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    OWN.need(OWN.encode(dict(subject.report))==OWN.encode(control['subject']),'Actual matched native subject differs')
    watched={Path(__file__):sha(Path(__file__).read_bytes()),PLAN:PLAN_SHA,control_path:BASE.CONTROL_SHA,source_path:OWN.AUTHOR_SHA,
        subject.rom_path:plan['native_ROM_sha256'],subject.symbols_path:plan['symbols_sha256'],**{ROOT/n:h for n,h in plan['helpers'].items()}}
    protected={cap/n:{k:sha(b)for k,b in OWN.SAFE.snapshot(cap/n,12000 if n=='generated-src'else 2048).items()}
               for n in('inputs','parent-inputs','package','generated-src')}
    out.mkdir();report=dict(schema='bomberman-owned58-one-captor-neck-away-host-feasibility-v1',passed=False,
        candidate_is_host_counterfactual_not_native_or_authored_source=True,source_saved=False,
        native_actor_or_result_or_carrier_or_poses_modified=False,angle_count=1,amplitude_sweep=False,rows=[])
    try:
        first=control['paired_pose_snapshots'][0]['actors'];metadata=native['model_metadata']
        models={role:meshes(preview,subject,role,metadata[role])for role in('owner','target')}
        graph,info=ROUTE.observed_graph();counts,_=VIEW.model_domains(models,control['paired_pose_snapshots']);graph._owned_descriptor_counts=counts
        report['graph']=info;owner_model,sprites,fighter,_=models['owner'];target_model=models['target'][0]
        OWN.need({int(i)for pr in owner_model.primitives for i in pr.owners}.isdisjoint({7}),'Neck owns geometry outside the declared head domain')
        prepared=[];rotation=np.eye(4);rotation[:3,:3]=VIEW.R.MF.rot_zyx(-math.pi/4,0.,0.)
        for row in control['paired_pose_snapshots']:
            if row['tick']not in TICKS:continue
            owner_actor,target_actor=row['actors']['owner'],row['actors']['target']
            pose,worlds,details=ROUTE.observed_pose(graph,owner_actor,fighter)
            target_pose,_tw,target_details=ROUTE.observed_pose(graph,target_actor,models['target'][2])
            candidate,delta,constraints=head_only(pose,fighter)
            actual_body=owner_model.geometry(pose,0,details['selected_model_parts']);candidate_body=owner_model.geometry(candidate,0,details['selected_model_parts'])
            target=target_model.geometry(target_pose,0,target_details['selected_model_parts']);target_tri=np.array([t[0]for t in target])
            helmet=BASE.triangle_owner(owner_model,pose,8);candidate_helmet=BASE.triangle_owner(owner_model,candidate,8)
            OWN.need(helmet.shape==candidate_helmet.shape==(88,3,3),'Full88 actual solid helmet required')
            slot,clock=BASE.source_role(owner_actor);sr=source_rows[slot,clock];prefix=pose[0][0]@np.linalg.inv(np.array(sr['world'])[0])
            source_helmet,source_candidate,source_knob=source_reference(sr,prefix,rotation)
            back=-(worlds[owner_actor['TopN']][:3,:3]@np.array([0.,0.,1.]));back/=np.linalg.norm(back)
            shift=candidate_helmet.mean((0,1))-helmet.mean((0,1));back_component=float(shift@back)
            OWN.need(back_component>0,'Predeclared negativeRx does not move this helmet anatomically backward; no auto-flip allowed')
            nonhead=[]
            for pr in owner_model.primitives:
                if pr.variant is not None:continue
                OWN.need(not any(set(map(int,pr.owners[face]))=={7}for face in pr.triangles),'Unexpected neck geometry')
                points=np.einsum('nij,nj->ni',pose[0][pr.owners],np.c_[pr.points,np.ones(len(pr.points))])[:,:3]
                for face in pr.triangles:
                    if set(map(int,pr.owners[face]))!={8}:nonhead.append(points[face])
            own_tri=np.array(nonhead)
            hand=graph.marker(worlds,owner_actor,16,np.array([3.,2.,1.]));anchor=graph.marker(worlds,owner_actor,28,np.zeros(3))
            measures=dict(tick=row['tick'],phase=row['phase'],constraints=constraints,rotation_direction=dict(anatomically_backward_component=back_component,
                helmet_centroid_delta=shift.tolist(),toward_or_away_victim_root_is_not_solid_clearance=True),
                current_native_helmet_DK=SURFACE.surfaces(helmet,target_tri),host_head_away_helmet_DK=SURFACE.surfaces(candidate_helmet,target_tri),
                current_helmet_own_nonhead=SURFACE.surfaces(helmet,own_tri),host_head_away_helmet_own_nonhead=SURFACE.surfaces(candidate_helmet,own_tri),
                source_reference_current_helmet_DK=SURFACE.surfaces(source_helmet,target_tri),source_reference_head_away_helmet_DK=SURFACE.surfaces(source_candidate,target_tri),
                source_reference_head_away_knob_quad_DK=SURFACE.surfaces(source_knob,target_tri),camera_facing_quad_context={})
            for view,yaw in VIEWS.items():
                candidate_glyphs=sprites.geometry(candidate,yaw);at=0;quad={}
                for joint,_center,pieces in sprites.parts:
                    chosen=candidate_glyphs[at:at+len(pieces)];at+=len(pieces)
                    if joint in(8,12):quad['knob'if joint==8 else'glove']=SURFACE.surfaces(np.array([v[0]for v in chosen]),target_tri)
                measures['camera_facing_quad_context'][view]=quad
            report['rows'].append(measures);prepared.append((row,pose,candidate,actual_body,candidate_body,target,hand,anchor))
        OWN.need(len(prepared)==5,'All five actual captured/held carriers required')
        bounds={};images_written=0
        for domain in('OWNER_ONLY','PAIRED_DK'):
            for view,yaw in VIEWS.items():
                geometry=[]
                for row,pose,candidate,body,changed,target,hand,anchor in prepared:
                    for current_pose,current_body in((pose,body),(candidate,changed)):
                        geometry.append(current_body+sprites.geometry(current_pose,yaw)+(target if domain=='PAIRED_DK'else[]))
                boxes=[VIEW.R.PV.bounds_of(g,yaw,0.)for g in geometry]
                bound=VIEW.R.square_bounds(np.min([b[0]for b in boxes],0),np.max([b[1]for b in boxes],0));bounds[domain+'_'+view]=[x.tolist()for x in bound]
                images=[]
                for index,g in enumerate(geometry):
                    row=prepared[index//2][0];label='ACTUAL_BASE'if index%2==0 else'HOST_NECK_MINUS45'
                    image=VIEW.R.PV.render(g,yaw,640,bound)
                    image=graph.annotate(image,[],yaw,bound,640,f't{row["tick"]} {label} {domain} {view}')
                    name=f't{row["tick"]:02d}-{label}-{domain}-{view}.png';image.save(out/name);images.append(image);images_written+=1
                VIEW.R.board(images,columns=2,width=448).save(out/f'all-five-comparison-{domain}-{view}.png')
        report.update(passed=True,plates=images_written,boards=6,fixed_shared_view_bounds=bounds,
            no_DK_surface_crossings_all5=all(r['host_head_away_helmet_DK']['touching_or_intersecting_surface_pairs_at1e6']==0 for r in report['rows']),
            natural_posture_or_contact_or_source_or_native_or_adoption_accepted=False,
            limits=['One fixed local neck7 Rx−45 host operation, not a source action, native TRS edit or native draw/GPU proof.',
                'All actual DK poses/selected head parts, owner hand16, heavy28, root, torso and legs stay fixed. No Y/yaw/radius/result override.',
                'Source-reference geometry is sealed source58 evaluated data under an observed root association, not a fresh Blender source-pixel film.',
                'Triangle-surface crossings and distances do not establish closed-volume noncontainment or native collision acceptance.',
                'Knob/glove surface tests use sprite quads without per-texel-alpha masking. Their images retain texture alpha; quad crossing alone is not visible penetration.',
                'Owner-only views are mandatory for natural-posture critique. Clearance alone cannot approve an unnatural head contortion.'])
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks={str(f):sha(f.read_bytes())==h for f,h in watched.items()};checks['entire_actual_native_preview_decode_inventory']=inventory(preview)==plan['preview_readset']
        checks.update({str(p):{k:sha(b)for k,b in OWN.SAFE.snapshot(p,12000 if p.name=='generated-src'else 2048).items()}==before
                       for p,before in protected.items()})
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()));report['passed']=report['passed']and all(checks.values())
        (out/'head-away-study.json').write_bytes(OWN.encode(report));OWN.need(all(checks.values()),'Readset changed during host study')
    print(json.dumps(dict(passed=report['passed'],plates=report.get('plates'),boards=report.get('boards'),actual_native_or_visual_accepted=False)))


if __name__=='__main__':main()
