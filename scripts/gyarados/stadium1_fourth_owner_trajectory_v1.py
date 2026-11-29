"""Eight finite fourth-owner trajectory candidates; source/ABI remain unchanged."""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'artifacts/giants/stadium-scout-20261129/idle-carrier-parity-ready-v2/proposed/scripts/giants'))
import audit_stadium1_idle_carrier_v2 as P
BASE3={21:22,28:27,24:23}
WORLD_RATIO=9.23270174026148
SIZE=2.5
LIMIT=8
CLIPS=[('idle',86),('anim1',86),('attack_default',130),('attack',120),('attack_2',82),('faint',92),('entrance',87)]


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def need(ok,message):
    if not ok:raise ValueError(message)
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def frozen(r):
    for key in('helper_RAW_sha256','input_RAW_sha256'):
        need(all(sha(ROOT/k)==v for k,v in r[key].items()),'Exact original source/old helper/input closure')
    need(all(sha(ROOT/p)==r['helper_RAW_sha256'][k]for k,p in r['saved_helper_paths'].items()),'Exact archived helpers')


def rank_candidates(report):
    groups=report['exact_coincident_draw_matrix_owner_classes'];literal={o:min(g)for g in groups for o in g}
    need(len(groups)==37 and len(literal)==46,'Actual37 classes/46 geometry owners')
    base={o:BASE3.get(literal[o],literal[o])for o in literal};retained=sorted(set(base.values()))
    need(len(retained)==34 and 1 in retained,'Only the three retained guide merges before a fourth reduction')
    pairs={(p['source_owner'],p['target_owner']):p for p in report['pairs']};rank=[]
    for source in retained:
        if source==1:continue
        for target in retained:
            if source==target:continue
            mapping={o:target if rep==source else rep for o,rep in base.items()}
            if mapping[12]==13:continue # Actual conditional fixed-target exclusion, never rerun.
            scores=[0. if o==t else pairs[o,t].get('maximum_surface_error',float('inf'))for o,t in mapping.items()]
            if not np.isfinite(scores).all():continue
            rank.append(dict(source=source,target=target,affected_original_owners=sorted(o for o,v in base.items()if v==source),
                earliest_anchor_maximum_world=float(max(scores)*WORLD_RATIO),mapping=mapping))
    rank.sort(key=lambda v:(v['earliest_anchor_maximum_world'],v['source'],v['target']))
    need(len(rank)>=LIMIT,'Eight finite evidence-ranked alternatives required')
    return rank,literal,pairs


def invert(matrices):
    result=np.full_like(matrices,np.nan);valid=np.zeros(len(matrices),bool)
    for i,m in enumerate(matrices):
        try:v=np.linalg.inv(m)
        except np.linalg.LinAlgError:continue
        if np.isfinite(v).all():result[i]=v;valid[i]=True
    return result,valid


def fit_position(target,truth):
    inv,valid=invert(target);rows=np.flatnonzero(valid)
    need(len(rows)>0,'Actual target needs a finite inverse; no pseudoinverse or fabricated local point')
    trajectory=np.einsum('fij,fj->fi',inv[valid],np.c_[truth[valid],np.ones(len(rows))])[:,:3]
    delta=trajectory[:,None,:]-trajectory[None,:,:];dist=np.linalg.norm(delta,axis=2)
    sigma=np.linalg.svd(target[valid,:3,:3],compute_uv=False)[:,-1]
    need(np.isfinite(sigma).all()and(sigma>0).all(),'Finite positive actual singular values')
    lower=dist/(1/sigma[:,None]+1/sigma[None,:]);i,j=np.unravel_index(lower.argmax(),lower.shape)
    fi,fj=np.unravel_index(dist.argmax(),dist.shape)
    centers=[('earliest_actual_target_local',trajectory[0]),('all683_valid_mean',trajectory.mean(axis=0)),
        ('farthest_pair_midpoint',(trajectory[fi]+trajectory[fj])/2),('source_axis_box_midpoint',(trajectory.min(axis=0)+trajectory.max(axis=0))/2),
        ('necessary_bound_pair_midpoint',(trajectory[i]+trajectory[j])/2)]
    scored=[]
    for order,(name,local)in enumerate(centers):
        prediction=np.einsum('fij,j->fi',target,np.r_[local,1.])[:,:3]
        errors=np.linalg.norm(prediction-truth,axis=1)*WORLD_RATIO
        scored.append((float(errors.max()),order,name,local,prediction))
    best=min(scored,key=lambda v:(v[0],v[1]))
    return best[3],dict(method=best[2],finite_center_count=len(centers),maximum_finite_candidate_error_world=best[0],
        necessary_fixed_local_error_lower_bound_world=float(lower[i,j]*WORLD_RATIO),
        necessary_bound_original_rows=[int(rows[i]),int(rows[j])],singular_inverse_rows=int((~valid).sum()),
        valid_rows_used_for_center_only=len(rows),all683_rows_used_for_prediction=True,
        this_fixed_target_excluded_under_world2=bool(lower[i,j]*WORLD_RATIO>2.),not_an_optimal_center_claim=True)


def normal_errors(source,target):
    lengths=np.linalg.norm(source,axis=-1)*np.linalg.norm(target,axis=-1);valid=lengths>0
    cosine=np.zeros_like(lengths);np.divide(np.sum(source*target,axis=-1),lengths,out=cosine,where=valid)
    angles=np.full_like(lengths,np.nan);angles[valid]=np.degrees(np.arccos(np.clip(cosine[valid],-1.,1.)))
    return angles,valid


def fit_normal(pivot,source):
    inv,valid=invert(pivot);rows=np.flatnonzero(valid);need(len(rows)>0,'Actual pureRT target normal inverse required')
    trajectory=np.einsum('fij,fj->fi',inv[valid,:3,:3],source[valid]);length=np.linalg.norm(trajectory,axis=1)
    good=length>0
    need(good.any(),'Undefined all-zero source direction must not become a fabricated candidate normal')
    q=trajectory[good]/length[good,None];cos=np.clip(q@q.T,-1.,1.);i,j=np.unravel_index(cos.argmin(),cos.shape)
    options=[('earliest_direction',q[0]),('normalized_trajectory_mean',q.mean(axis=0)),('farthest_direction_bisector',q[i]+q[j])]
    ranked=[]
    for order,(name,n)in enumerate(options):
        norm=np.linalg.norm(n)
        if not np.isfinite(norm)or norm==0:continue # Antipodal/zero mean remains undefined; never guessed.
        n=n/norm;expected=np.einsum('fij,j->fi',pivot[:,:3,:3],n);angles,defined=normal_errors(source,expected)
        need(defined.any(),'Candidate direction must have an actual defined source comparison')
        ranked.append((float(angles[defined].max()),order,name,n))
    need(ranked,'A real finite normal direction candidate is required')
    best=min(ranked,key=lambda v:(v[0],v[1]))
    return best[3],dict(method=best[2],maximum_angle_degrees=best[0],undefined_target_inverse_rows=int((~valid).sum()),
        finite_normal_choices=len(ranked),no_normal_error_bound_invented=True,orientation_acceptance=None)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();r=read(a.readiness);frozen(r)
    out=a.output_dir.resolve();need(out.is_relative_to(ROOT/'artifacts/giants')and not out.exists(),'Fresh isolated diagnostic output only');out.mkdir(parents=True)
    result=dict(schema='stadium1-gyarados-eight-fourth-owner-trajectory-measurements-v1',measurements_completed=False,candidates=[],
        source_mesh_UV_normals_pixels_animation_or_scene_changed=False,native_or_capacity_acceptance=None,full_native_budget=None)
    def save():write(out/'fourth-owner-trajectories.json',result)
    try:
        report=read(ROOT/r['owner_report']);source=read(ROOT/r['all7_report']);old=read(ROOT/r['actual_feasibility_path'])
        owner_root=read(ROOT/r['owner_root_review']);source_root=read(ROOT/r['all7_root_review'])
        bound=read(ROOT/r['actual_bound_path']);bound_root=read(ROOT/r['actual_bound_root_path'])
        need(sha(ROOT/r['owner_report'])==r['actual_owner_report_sha256']and report['measurements_completed']and report['directed_pairs']==2070 and
             sha(ROOT/r['owner_root_review'])==r['actual_owner_root_review_sha256']and owner_root['accepted_for_source_mapping_feasibility_preparation_only']and
             owner_root['actual_owner_measurement_sha256']==sha(ROOT/r['owner_report'])and
             sha(ROOT/r['all7_report'])==r['actual_all7_report_sha256']and source['source_samples']==683 and source['source_clips']==7 and
             source['position_records']==723 and source['source_triangles']==701 and source['reference_bones']==50 and
             sha(ROOT/r['all7_root_review'])==r['actual_all7_root_review_sha256']and source_root['actual_all7_source_measurement_sha256']==sha(ROOT/r['all7_report'])and
             sha(ROOT/r['actual_feasibility_path'])==r['actual_feasibility_sha256']and old['measurements_completed']and
             sha(ROOT/r['actual_bound_path'])==r['actual_bound_sha256']and sha(ROOT/r['actual_bound_root_path'])==r['actual_bound_root_sha256']and
             bound['measurements_completed']and bound_root['actual_bound_sha256']==sha(ROOT/r['actual_bound_path'])and
             bound_root['all6_exclude_fixed_target13_under_world2_at_current_provisional_guide']and bound_root['conditional_target13_exclusion_only_not_global33_impossibility'],
             'Actual all7/2070/first-negative and conditional target13 bound authorities')
        need(old['provisional_giant_dimensions']['world_units_per_original_source']==WORLD_RATIO and
             old['provisional_giant_dimensions']['default_Size_separate']==SIZE and sha(ROOT/r['all7_archive'])==source['archive_sha256'],
             'Unchanged actual provisional guide and Size applied once')
        with np.load(ROOT/r['all7_archive'],allow_pickle=False)as z:
            draw,pivot,truth,positions,owners,parents,slots,frames=[z[k].copy()for k in('DSM_draw','DSM_pivot','DSM_surface','source_positions','owners','parents','slot_id','frame')]
        need(draw.shape==pivot.shape==(683,50,4,4)and truth.shape==(683,723,3)and len(set(owners))==46,'Full actual source corpus')
        need(all(np.isfinite(v).all()for v in(draw,pivot,truth,positions))and
             np.array_equal(parents,[b['parent']for b in source['source_bones']]),'All original finite matrices/points/ancestry')
        d=P.read_dsm(ROOT/r['original_DSM_path']);normals=np.concatenate([v['nrm']for v in d['prims']])
        need(d['bones']==source['source_bones']and d['images']==source['source_images']and d['aux']==source['all_original_auxiliary_streams']and
             d['header']==source['source_header']and len(d['prims'])==len(source['primitive_ledger'])and
             np.array_equal(np.concatenate([v['pos']for v in d['prims']]),positions)and np.array_equal(np.concatenate([v['owner']for v in d['prims']]),owners),
             'Unmodified exact original positions/owners/all50 references/eyes/pixels')
        for prim,record in zip(d['prims'],source['primitive_ledger']):
            need(P.digest(prim['pos'])==record['positions_sha256']and P.digest(prim['uv'])==record['UV_sha256']and P.digest(prim['nrm'])==record['normals_sha256']and
                 prim['indices'].tolist()==record['indices']and prim['owner'].tolist()==record['owners'],'Source position/UV/normal/index/owner bytes unchanged')
        need(sum(len(v['indices'])for v in d['prims'])==2103,'All701 source triangles retained')
        rebuilt=np.asarray([np.concatenate([np.einsum('nij,nj->ni',row[v['owner']],np.c_[v['pos'],np.ones(len(v['pos']))])[:,:3]for v in d['prims']])for row in draw])
        need(np.array_equal(rebuilt,truth),'All1,481,427 original source components exact')
        ranks,literal,pairs=rank_candidates(report)
        for original,target in literal.items():need(np.array_equal(draw[:,original],draw[:,target]),'All nine literal draw collapses still exact')
        result['ranked_choices']=len(ranks);result['original_references']=50;result['source_samples']=683
        result['normal_acceptance_bound']=None;result['world_ratio']=WORLD_RATIO;result['default_Size']=SIZE
        result['actual_authorities']={key:r[key]for key in('actual_owner_report_sha256','actual_owner_root_review_sha256',
            'actual_all7_report_sha256','actual_all7_root_review_sha256','actual_feasibility_sha256','actual_bound_sha256','actual_bound_root_sha256')}
        source_normals=np.einsum('fnij,nj->fni',pivot[:,owners,:3,:3],normals)
        saved={};errors_archive=[];normal_archive=[]
        for index,candidate in enumerate(ranks[:LIMIT]):
            mapping=candidate['mapping'];affected=np.flatnonzero(np.isin(owners,candidate['affected_original_owners']))
            target_owner=np.asarray([mapping[int(o)]for o in owners]);local=[];local_normals=[]
            for o,pos,n in zip(owners,positions,normals):
                target=mapping[int(o)];transform=np.eye(4)if int(o)==target else np.asarray(pairs[int(o),target]['fixed_target_local_from_source_local'])
                local.append((transform@np.r_[pos,1.])[:3]);local_normals.append(np.linalg.solve(pivot[0,target,:3,:3],pivot[0,int(o),:3,:3]@n))
            local=np.asarray(local);local_normals=np.asarray(local_normals);details=[]
            for vertex in affected:
                target=int(target_owner[vertex]);local[vertex],position_detail=fit_position(draw[:,target],truth[:,vertex])
                local_normals[vertex],normal_detail=fit_normal(pivot[:,target],source_normals[:,vertex])
                details.append(dict(original_position=int(vertex),original_owner=int(owners[vertex]),target_owner=target,position=position_detail,normal=normal_detail))
            predicted=np.einsum('fnij,nj->fni',draw[:,target_owner],np.c_[local,np.ones(723)])[:,:,:3]
            error=np.linalg.norm(predicted-truth,axis=2)*WORLD_RATIO
            pn=np.einsum('fnij,nj->fni',pivot[:,target_owner,:3,:3],local_normals);angles,defined=normal_errors(source_normals,pn)
            worst=np.unravel_index(error.argmax(),error.shape);per_clip=[]
            for slot,(name,count)in enumerate(CLIPS):
                ids=np.flatnonzero(slots==slot);need(len(ids)==count,'All original seven clip ranges')
                clip_defined=defined[ids]
                per_clip.append(dict(clip=name,samples=count,maximum_world_error=float(error[ids].max()),
                    maximum_normal_angle_degrees=float(angles[ids][clip_defined].max())if clip_defined.any()else None,
                    undefined_normal_samples=int((~clip_defined).sum())))
            row=dict(index=index,fourth_source=candidate['source'],fourth_target=candidate['target'],affected_original_owners=candidate['affected_original_owners'],
                retained_geometry_frames=len(set(mapping.values())),all46_to_target=mapping,earliest_anchor_rank_world=candidate['earliest_anchor_maximum_world'],
                maximum_world_error=float(error.max()),world2_comparison_only=bool(error.max()<=2.),worst=dict(clip=CLIPS[int(slots[worst[0]])][0],
                frame=int(frames[worst[0]]),original_position=int(worst[1])),maximum_normal_angle_degrees=float(angles[defined].max())if defined.any()else None,
                undefined_zero_normal_samples=int((~defined).sum()),per_clip=per_clip,position_normal_controls=details,
                excluded_fixed_target_for_at_least_one_position=any(v['position']['this_fixed_target_excluded_under_world2']for v in details),
                raw_source_normals_untouched_fixed_local_orientation_numbers_diagnostic_only=True,native_TRS_codec_cache_ABI_or_normal_visual_acceptance=None)
            need(row['retained_geometry_frames']==33 and mapping[12]!=13 and 1 in mapping.values(),'Exactly33 geometric frames with actual conditional exclusion/root retained')
            result['candidates'].append(row);errors_archive.append(error);normal_archive.append(angles)
            saved['candidate%d_local_positions'%index]=local;saved['candidate%d_local_normals'%index]=local_normals;save()
        saved.update(world_error_all683_all723=np.asarray(errors_archive),normal_angle_all683_all723=np.asarray(normal_archive),original_owners=owners,slot_id=slots,frame=frames)
        path=out/'eight-candidate-trajectories.npz';np.savez_compressed(path,**saved)
        frozen(r);result.update(measurements_completed=True,finite_candidates=8,full_original_positions_per_candidate=723,frames_per_candidate=683,
            archive_sha256=sha(path),helper_sha256=sha(__file__),unchanged_three_small_merges_still_guide_only=BASE3,
            nine_literal_collapses_not_source_reference_deletion=True,geometry33_and_render_refs50_not_native_capacity_proof=True,
            actual_native_common_descriptor_limit=33,actual37_total_engine_slots_not37_deformation_slots=True,
            original_target13_negative_preserved_and_not_duplicated=True,measurement_only_no_global33_impossibility_claim=True)
        save()
    except BaseException as primary:
        result['exception']=traceback.format_exc()
        try:save()
        except BaseException:primary.add_note('Secondary logging error: '+traceback.format_exc())
        raise


if __name__=='__main__':main()
