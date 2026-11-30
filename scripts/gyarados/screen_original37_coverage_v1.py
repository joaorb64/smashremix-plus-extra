"""Expanded original-target necessary bounds and conditional retained-frame cover.

All37 literal draw classes are targets; the three former guide merges are not
fixed. A possible cover is unexcluded only, never a fit or native rig proof.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT)]
from scripts.gyarados import stadium1_fourth_owner_trajectory_v1 as P

SCREEN_SHA='aab1fd59caeb8c8888085c046202b616ba5d537602e8f2cacd850074e6609883'
WORLD_BOUND=2.
ROUNDING_MARGIN_WORLD=1e-6
EXACT_COMPONENT_TARGET_CAP=18


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def exact_component(owners,targets,covers):
    """Complete finite subset enumeration only for at most18 original targets."""
    P.need(0<len(targets)<=EXACT_COMPONENT_TARGET_CAP,'Explicit small-component target cap')
    index={owner:i for i,owner in enumerate(owners)};full=(1<<len(owners))-1
    masks=[sum(1<<index[o]for o in covers[t]if o in index)for t in targets]
    states=1<<len(targets);coverage=[0]*states;best=None
    for mask in range(1,states):
        bit=mask&-mask;i=bit.bit_length()-1;coverage[mask]=coverage[mask^bit]|masks[i]
        if coverage[mask]==full:
            choice=tuple(targets[i]for i in range(len(targets))if mask>>i&1)
            if best is None or(len(choice),choice)<(len(best),best):best=choice
    P.need(best is not None,'Every original owner must retain its own literal target option')
    return dict(method='complete_all_target_subsets',exact=True,lower_bound=len(best),upper_bound=len(best),
                chosen_targets=list(best),target_count=len(targets),enumerated_subsets=states,
                all_subsets_including_empty_examined=True)


def bounded_component(owners,targets,covers,possible):
    """Inspectable lower certificates and a cover; no incomplete exact claim."""
    maximum=max(len(set(owners)&covers[t])for t in targets)
    cardinality=math.ceil(len(owners)/maximum)
    order=sorted(owners,key=lambda owner:(len(possible[owner]),owner))
    packing=[];used=set()
    for owner in order:
        choices=set(possible[owner])
        if not(choices&used):packing.append(owner);used|=choices
    P.need(all(not(set(possible[a])&set(possible[b]))for i,a in enumerate(packing)for b in packing[i+1:]),
           'Demand packing lower bound requires pairwise disjoint possible-target sets')
    remaining=set(owners);chosen=[]
    while remaining:
        target=min(targets,key=lambda t:(-len(covers[t]&remaining),t))
        P.need(bool(covers[target]&remaining),'Cover construction made no progress')
        chosen.append(target);remaining-=covers[target]
    for target in sorted(chosen,reverse=True):
        rest=[t for t in chosen if t!=target]
        if set(owners)<=set().union(*(covers[t]for t in rest)):chosen=rest
    lower=max(cardinality,len(packing))
    return dict(method='certified_cardinality_and_disjoint_demand_lower_bounds_with_greedy_cover',
        exact=lower==len(chosen),lower_bound=lower,upper_bound=len(chosen),chosen_targets=sorted(chosen),
        cardinality_certificate=dict(demands=len(owners),maximum_demands_covered_by_one_target=maximum,
                                     ceil_ratio=cardinality),
        disjoint_demand_certificate=[dict(owner=o,possible_targets=sorted(possible[o]))for o in packing],
        exact_subset_search_not_run_because_target_count_exceeds18=True)


def cover_graph(owners,targets,possible):
    P.need(1 in targets,'Original target1 is mandatory')
    covers={t:{o for o in owners if t in possible[o]}for t in targets}
    P.need(all(possible[o]for o in owners),'A source owner has no unexcluded original target')
    forced={1};forced_rows=[]
    while True:
        covered=set().union(*(covers[t]for t in forced));remaining=set(owners)-covered
        additions={next(iter(possible[o]))for o in remaining if len(possible[o])==1}-forced
        if not additions:break
        forced_rows.extend(dict(owner=o,only_possible_target=next(iter(possible[o])))for o in sorted(remaining)
                           if len(possible[o])==1 and next(iter(possible[o]))in additions)
        forced|=additions
    covered=set().union(*(covers[t]for t in forced));remaining=set(owners)-covered;components=[]
    while remaining:
        first=min(remaining);co={first};ct=set();queue=[first]
        while queue:
            owner=queue.pop()
            for target in possible[owner]:
                if target in ct:continue
                P.need(target not in forced,'Forced target cannot leave a covered owner unresolved')
                ct.add(target)
                for other in sorted(covers[target]&remaining):
                    if other not in co:co.add(other);queue.append(other)
        remaining-=co;oo,tt=sorted(co),sorted(ct)
        proof=exact_component(oo,tt,covers)if len(tt)<=EXACT_COMPONENT_TARGET_CAP else bounded_component(oo,tt,covers,possible)
        proof.update(owners=oo,targets=tt);components.append(proof)
    lower=len(forced)+sum(c['lower_bound']for c in components)
    choice=sorted(forced|{t for c in components for t in c['chosen_targets']})
    P.need(set(owners)<=set().union(*(covers[t]for t in choice))and 1 in choice,'Every demand covered and root1 retained')
    P.need(lower<=len(choice),'Certified lower bound cannot exceed a witnessed possible-coverage cover')
    return dict(root1_retained=True,forced_targets=sorted(forced),forced_singleton_certificates=forced_rows,
        independent_remaining_components=components,certified_original_target_count_lower_bound=lower,
        unexcluded_cover_targets=choice,unexcluded_cover_target_count=len(choice),
        exact_minimum_original_target_count_certified=lower==len(choice),
        original37_target_family_excluded_for_at_most33=lower>33,
        possible_cover_at_most33_unexcluded_only=len(choice)<=33,
        original_owner_to_one_unexcluded_target={str(o):min(set(choice)&possible[o])for o in owners},
        graph_relaxation_ignores_extra_ancestral_and_native_helper_costs=True,
        survivor_is_not_fixed_local_fit_normal_or_native_feasibility=True)


def cover_controls():
    controls=[]
    examples=[
        ('overlapping_original_targets',[1,2,3],[1,2,3],{1:{1},2:{2,3},3:{2,3}},2),
        ('independent_forced_targets',[1,2,3],[1,2,3],{1:{1},2:{2},3:{3}},3),
        ('large_component_bound_matches_cover',[1,2,3],list(range(1,21)),
         {1:{1},2:set(range(2,21)),3:set(range(2,21))},2),
        ('root_included_in_over33_lower_certificate',list(range(1,35)),list(range(1,35)),
         {i:{i}for i in range(1,35)},34)]
    for name,owners,targets,possible,wanted in examples:
        result=cover_graph(owners,targets,possible)
        P.need(result['certified_original_target_count_lower_bound']==wanted and
               result['unexcluded_cover_target_count']==wanted and
               result['original37_target_family_excluded_for_at_most33']==(wanted>33),
               'Bounded graph certificate control failed: '+name)
        controls.append(dict(name=name,expected_minimum= wanted,actual_lower_bound=wanted,root1_counted=True))
    return controls


def measure(ready,progress):
    for table in('helper_RAW_sha256','input_RAW_sha256'):
        for name,digest in ready[table].items():P.need(sha(ROOT/name)==digest,'Frozen original-target subject changed: '+name)
    actual=ready['actual_expanded_screen_subjects'];screen_item,root_item=actual['screen'],actual['root']
    P.need(isinstance(root_item,dict)and sha(ROOT/screen_item['path'])==screen_item['sha256']==SCREEN_SHA and
           sha(ROOT/root_item['path'])==root_item['sha256'],'Actual1088/root literals required')
    screen,root=read(ROOT/screen_item['path']),read(ROOT/root_item['path'])
    P.need(screen['completed']and screen['candidate_count']==screen['excluded_count']==1088 and
           root['schema']=='gyarados-root-original1088-expanded-target-review-v1'and
           root['actual_necessary1088_screen_sha256']==SCREEN_SHA and
           root['all1088_choices_excluded_under_original_world2']and
           root['accepted_for_expanded_original37_target_coverage_measurement_only']and
           not root['arbitrary_virtual33_rig_impossibility_or_fit_native_acceptance'],
           'Previous fixed3 family negative authorizes only a distinct expanded original-target necessary screen')
    source=read(ROOT/ready['all7_report']);owner=read(ROOT/ready['owner_report'])
    P.need(sha(ROOT/ready['all7_report'])==ready['actual_all7_report_sha256']and
           sha(ROOT/ready['owner_report'])==ready['actual_owner_report_sha256']and source['source_samples']==683 and
           source['source_clips']==7 and source['position_records']==723 and
           source['reference_bones']==50 and source['source_triangles']==701 and
           owner['measurements_completed']and owner['directed_pairs']==2070,
           'Actual all7 corpus and literal draw classes, not Idle-only equivalence')
    for name,pin,key in(('all7_root_review','actual_all7_root_review_sha256','actual_all7_source_measurement_sha256'),
                         ('owner_root_review','actual_owner_root_review_sha256','actual_owner_measurement_sha256')):
        review=read(ROOT/ready[name]);P.need(sha(ROOT/ready[name])==ready[pin]and
            review[key]==(ready['actual_all7_report_sha256']if name=='all7_root_review'else ready['actual_owner_report_sha256']),
            'Actual original source measurement/root identity')
    P.need(screen['world_ratio']==P.WORLD_RATIO and screen['Size_separate_unchanged']==P.SIZE and
           sha(ROOT/ready['all7_archive'])==source['archive_sha256'],'Original provisional ratio and Size once')
    with np.load(ROOT/ready['all7_archive'],allow_pickle=False)as z:
        draw,truth,positions,owners,parents,slots,frames=[z[k].copy()for k in
            ('DSM_draw','DSM_surface','source_positions','owners','parents','slot_id','frame')]
    P.need(draw.shape==(683,50,4,4)and truth.shape==(683,723,3)and positions.shape==(723,3)and
           len(set(owners))==46 and np.array_equal(parents,[b['parent']for b in source['source_bones']]),
           'Every original owner/position/frame/reference/ancestry preserved')
    P.need(all(np.isfinite(v).all()for v in(draw,truth,positions))and
           owners.shape==(723,)and owners.dtype.kind in 'iu'and int(owners.min())>=0 and int(owners.max())<50,
           'Finite exact source corpus and typed original owner IDs')
    groups=owner['exact_coincident_draw_matrix_owner_classes'];targets=sorted(min(g)for g in groups);demands=sorted(set(map(int,owners)))
    P.need(len(groups)==len(targets)==37 and set(demands)=={o for g in groups for o in g}and 1 in targets,
           'All37 literal positive draw classes and all46 owner demands; no guide merges retained')
    for group in groups:
        for original in group:P.need(np.array_equal(draw[:,original],draw[:,min(group)]),'Literal class no longer exact over683 rows')
    dsm=P.P.read_dsm(ROOT/ready['original_DSM_path'])
    P.need(dsm['bones']==source['source_bones']and dsm['images']==source['source_images']and
           dsm['aux']==source['all_original_auxiliary_streams']and dsm['header']==source['source_header']and
           np.array_equal(np.concatenate([v['pos']for v in dsm['prims']]),positions)and
           np.array_equal(np.concatenate([v['owner']for v in dsm['prims']]),owners),
           'Original mesh/reference/eye/image corpus unchanged')
    for prim,row in zip(dsm['prims'],source['primitive_ledger']):
        P.need(P.P.digest(prim['pos'])==row['positions_sha256']and P.P.digest(prim['uv'])==row['UV_sha256']and
               P.P.digest(prim['nrm'])==row['normals_sha256']and prim['indices'].tolist()==row['indices']and
               prim['owner'].tolist()==row['owners'],'Every original position/UV/normal/face/owner byte preserved')
    P.need(len(dsm['prims'])==len(source['primitive_ledger'])and sum(len(v['indices'])for v in dsm['prims'])==2103,
           'All701 original faces retained')
    possible={o:set()for o in demands};records=[];target_rows=[]
    for target in targets:
        matrices=draw[:,target];inverse,valid=P.invert(matrices);valid_rows=np.flatnonzero(valid)
        sigma=np.linalg.svd(matrices[valid,:3,:3],compute_uv=False)[:,-1]if len(valid_rows)else np.empty(0)
        P.need(np.isfinite(sigma).all()and(sigma>0).all(),'Only actual nonsingular rows supply necessary bounds')
        residual=float(np.abs(inverse[valid]@matrices[valid]-np.eye(4)).max())if len(valid_rows)else None
        P.need(residual is None or residual<1e-8,'Existing inverse-residual guard, no ill-conditioned exclusion')
        target_rows.append(dict(target=target,finite_inverse_rows=len(valid_rows),omitted_singular_rows=int((~valid).sum()),
                                maximum_inverse_residual=residual))
        for original in demands:
            ids=np.flatnonzero(owners==original);best=None
            if len(valid_rows)>1:
                for vertex in ids:
                    trajectory=np.einsum('fij,fj->fi',inverse[valid],np.c_[truth[valid,vertex],np.ones(len(valid_rows))])[:,:3]
                    anchors=np.unique(np.r_[trajectory.argmin(axis=0),trajectory.argmax(axis=0)])
                    delta=trajectory[:,None,:]-trajectory[anchors][None,:,:];distance=np.linalg.norm(delta,axis=2)
                    lower=distance*P.WORLD_RATIO/(1/sigma[:,None]+1/sigma[anchors][None,:])
                    i,a=np.unravel_index(lower.argmax(),lower.shape);j=int(anchors[a])
                    witness=dict(original_position=int(vertex),original_owner=original,target_owner=target,
                        necessary_pair_lower_bound_source=float(lower[i,a]/P.WORLD_RATIO),
                        necessary_pair_lower_bound_world=float(lower[i,a]),source_rows=[int(valid_rows[i]),int(valid_rows[j])],
                        source_slot_ids=[int(slots[valid_rows[i]]),int(slots[valid_rows[j]])],
                        source_frames=[int(frames[valid_rows[i]]),int(frames[valid_rows[j]])],
                        target_local_separation=float(distance[i,a]),minimum_singular_values=[float(sigma[i]),float(sigma[j])],
                        selected_anchors=len(anchors),every_valid_row_in683_corpus_compared_to_selected_anchors=True)
                    if best is None or witness['necessary_pair_lower_bound_world']>best['necessary_pair_lower_bound_world']:best=witness
            excluded=best is not None and best['necessary_pair_lower_bound_world']>WORLD_BOUND+ROUNDING_MARGIN_WORLD
            if not excluded:possible[original].add(target)
            records.append(dict(original_owner=original,target_original_class=target,positions=len(ids),strongest_witness=best,
                excluded_under_world2=excluded,unexcluded_is_not_fixed_local_or_normal_feasibility=True,
                singular_or_unmeasured_rows_cannot_establish_exclusion=best is None or int((~valid).sum())>0))
        progress(dict(completed=False,targets_completed=len(target_rows),target_count=37,pairs_completed=len(records)))
    P.need(len(records)==46*37==1702 and len({(r['original_owner'],r['target_original_class'])for r in records})==1702,
           'Every46-owner/37-target choice appears once')
    controls=cover_controls();graph=cover_graph(demands,targets,possible)
    for table in('helper_RAW_sha256','input_RAW_sha256'):
        for name,digest in ready[table].items():P.need(sha(ROOT/name)==digest,'Screen changed original input: '+name)
    return dict(schema='gyarados-expanded-original37-target-necessary-coverage-screen-v1',completed=True,
        actual_original1088_screen_sha256=SCREEN_SHA,actual_root_review_sha256=sha(ROOT/root_item['path']),
        all7_report_sha256=ready['actual_all7_report_sha256'],owner_report_sha256=ready['actual_owner_report_sha256'],
        source_rows=683,source_positions=723,source_positive_owners=46,source_references_preserved=50,source_faces_preserved=701,
        original_literal_draw_classes=groups,potential_retained_original_targets=targets,fixed3_guide_merges_applied=False,
        pair_count=1702,excluded_pairs=sum(row['excluded_under_world2']for row in records),necessary_pair_rows=records,
        possible_coverage_graph={str(o):sorted(possible[o])for o in demands},target_inverse_rows=target_rows,
        coverage_certificate=graph,graph_certificate_controls=controls,world_bound=2.,numerical_exclusion_margin_world=ROUNDING_MARGIN_WORLD,
        world_ratio_including_Size_once=P.WORLD_RATIO,default_Size_separate_unchanged=P.SIZE,
        source_normals_UV_pixels_eyes_ancestry_clips_and_scenes_untouched=True,
        original_target_family_only_not_arbitrary_virtual33_rig_impossibility=True,
        no_target_fit_repeated8_candidates_or_source_selection=True,
        normals_fitted_front_side_native_capacity_ABI_encoding_GPU_or_installation_accepted=None,
        source_model_rig_frame_bind_or_packet_written=False)


def main():
    P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole heavy lease required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--readiness-sha256',required=True)
    parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
    P.need(sha(args.readiness)==args.readiness_sha256,'Exact expanded-family source freeze')
    out=args.output_dir.resolve();P.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/giants'),'Fresh numerical report only')
    out.mkdir(parents=True);started=time.monotonic();report=dict(completed=False);last={}
    def save(row):
        row.update(seconds=time.monotonic()-started);last.clear();last.update(row)
        P.write(out/'original37-coverage-screen.json',row)
    try:report=measure(read(args.readiness),save);report['helper_sha256']=sha(__file__)
    except BaseException:report={**last,'exception':traceback.format_exc()};raise
    finally:save(report)


if __name__=='__main__':main()
