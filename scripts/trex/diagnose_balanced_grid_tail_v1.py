"""Bounded read-only full866 scoring of two tail vertices after failed fit.

No source, packet, native point, model or new grid is produced. The same finite
family is inspected, including the six-quarter-only proposal as a countercheck.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import balance_native_static_grid_v1 as B
from scripts.trex import native33_selected as S
from scripts.trex import regrid_actual_native33_v2 as G
from scripts.dragonite.diagnose_native_bind_v1 import local_matrix

FAILED=ROOT/'artifacts/trex/balanced-native-static-grid-v1'
FAILED_SHA='7d1648fcae6bcf30d73eff1f976fb61460fe611bd733e154376ae77bf68c9352'
NPZ_SHA='429daebb6d42817b55151eda1fc967a5e3e35e57ce7f44a19e6241622846f52a'
WITNESS=ROOT/'artifacts/trex/balanced-grid-six-quarter-witness-v2/six-quarter-witness.json'
WITNESS_SHA='c6724a9682de91ac91b2ceb2839f754f1797d860a9808572970f7878b654bb47'
SAMPLE_INDICES=(0,119,120,121,240,360,480,481,501,865)


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole lease required')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='trex-balanced-grid-two-tail866-scoring-diagnosis-v1',completed=False,
        source_or_grid_or_packet_or_model_modified=False,native_executed=False,
        global_optimum_or_impossibility_claim=False,new_fit_positive=None,
        actual_native_or_model_positive=None,vertices=[])
    def save():S.write(a.output/'tail-scoring-diagnosis.json',result)
    try:
        ready=S.read(a.readiness);c=B.load(ready)
        S.need(S.sha(FAILED/'grid-study.json')==FAILED_SHA and
            S.sha(FAILED/'balanced-static-grid-candidate.npz')==NPZ_SHA and
            S.sha(WITNESS)==WITNESS_SHA,'Preserve actual failed full866 fit/NPZ and six-quarter witness')
        failed=S.read(FAILED/'grid-study.json');w=S.read(WITNESS)
        S.need(failed['completed']and not failed['pass_primary866_prediction']and
            failed['pass_existing_floor_and_source_support']and len(failed['rows'])==866 and
            failed['helper_sha256']==S.sha(B.__file__)and failed['candidate_sha256']==NPZ_SHA,
            'Actual completed full866 negative required')
        with np.load(FAILED/'balanced-static-grid-candidate.npz',allow_pickle=False)as z:
            chosen=z['candidate_int16_vertices'].copy()
            ideal=z['diagnostic_inverse_targets_not_per_pose_mesh'].copy()
            S.need(np.array_equal(z['owner_indices'],c['owners'])and np.array_equal(z['original_int16_vertices'],c['original']),
                'Preserve original per-vertex owners and grid')
        games=set()
        for owner in(31,32):
            game=owner+4
            while True:
                S.need(game not in games or str(game)in c['graph'],'Actual graph owner missing')
                games.add(game);parent=c['graph'][str(game)]['parent']
                if parent=='GObj-root':break
                game=int(parent)
        decoded=c['archive']['decoded_local_channels']
        matrices={game:(np.repeat(c['matrices'][0][None,...],866,axis=0)if game==0 else
            np.asarray([local_matrix(v,c['lookup'])for v in decoded[:,game-4]]))for game in games}
        conversion=np.asarray(c['profile']['reference_authoring_to_model'])
        support=set(i for ids in c['support'].values()for i in ids)
        identities=[(s,q/4)for s,n in(('IDLE',480),('FIVE_GUN',384))for q in range(n+1)]
        # Rank only the actual failed-fit choice of each of owner31's17
        # vertices. This finds its real maximum, not an inverse-span proxy.
        tail31=np.flatnonzero(c['owners']==31)
        actual31=B.point_batch(c['graph'],matrices,35,chosen[tail31,None,:])[:,:,0]
        source31=c['archive']['source_world'][:,tail31]
        source31=(np.concatenate([source31,np.ones((*source31.shape[:2],1))],axis=2)@conversion.T)[:,:,:3]
        errors31=np.linalg.norm(actual31.astype(float)-source31,axis=2)*B.SIZE
        q31,v31=np.unravel_index(errors31.argmax(),errors31.shape)
        second=int(tail31[v31]);vertices=[988,second]
        S.need(len(set(vertices))==2 and int(c['owners'][988])==32,'Two distinct actual tail owners required')
        old31=next(row for row in failed['owner_rows']if row['owner']==31)
        S.need(abs(float(errors31[q31,v31])-old31['maximum_world_error'])<=1e-12,
            'Actual owner31 failed-fit maximum was not reproduced')
        result['owner31_actual_choice_rank']=dict(vertices=len(tail31),worst_vertex=second,
            worst_slot=identities[q31][0],worst_tick=identities[q31][1],maximum_world_error=float(errors31[q31,v31]))
        # Saved channels and exact captured-ROM trig bins at BOTH opposite
        # Idle extrema separate Float32 packet error from primary LUT error.
        ancestry=[];game=36
        while game>=4:
            ancestry.append(game);parent=c['graph'][str(game)]['parent']
            if parent=='GObj-root':break
            game=int(parent)
        channels=[]
        for index in(0,120,360):
            src=c['archive']['native_local_channels'][index]
            dec=decoded[index];rows=[]
            for game in ancestry:
                values=dec[game-4];original=src[game-4]
                rows.append(dict(game=game,name=c['profile']['joints'][game-4]['name'],
                    actual_saved_source_local_values=original.tolist(),old_packet_decoded_values=values.tolist(),
                    packet_minus_source=(values-original).tolist(),
                    native_Float32_angle_words=np.asarray(values[:3],np.float32).view(np.uint32).astype(int).tolist(),
                    actual_primary_sin=[c['lookup'].value(x)[1]for x in values[:3]],
                    actual_primary_cos=[c['lookup'].value(x,True)[1]for x in values[:3]],
                    analytic_sin=np.sin(values[:3]).tolist(),analytic_cos=np.cos(values[:3]).tolist(),
                    maximum_primary_vs_analytic_local_matrix=float(np.abs(local_matrix(values,c['lookup'])-local_matrix(values)).max())))
            channels.append(dict(slot='IDLE',tick=index/4,ancestry=rows,
                maximum_all33_source_to_packet_scalar=float(np.abs(src-dec).max())))
        result['opposite_extreme_saved_channel_and_primary_lookup']=channels
        result['actual_codec_description']=c['proof']['codec_format']
        result['native16_animation_quantization_assumed']=False
        for vertex in vertices:
            owner=int(c['owners'][vertex]);target=ideal[:,vertex:vertex+1]
            family=B.seeds(target,c['original'][vertex:vertex+1],c['old_grid'][vertex:vertex+1])[0]
            extra=[chosen[vertex]]
            labels=['actual_failed_fit_choice']
            if vertex==988:
                extra+=[np.asarray(w['vertex988_six_quarter_constant_candidate'],np.int16)]
                labels+=['six_quarter_only_proposal']
            candidates=np.concatenate([family,np.asarray(extra,np.int16)],axis=0)
            values=B.point_batch(c['graph'],matrices,owner+4,candidates[None,...])[:,0]
            source=c['archive']['source_world'][:,vertex]
            source=(np.column_stack((source,np.ones(866)))@conversion.T)[:,:3]
            error=np.linalg.norm(values.astype(float)-source[:,None,:],axis=2)*B.SIZE
            maximum=error.max(axis=0);floor=values[...,1].min(axis=0)*B.SIZE
            valid=floor>=-.02
            drift=np.zeros(len(candidates))
            if vertex in support:
                for start,end in((0,481),(481,866)):
                    drift=np.maximum(drift,np.linalg.norm(values[start:end].astype(float)-values[start],axis=2).max(axis=0)/
                        c['profile']['model_units_per_source_unit'])
                valid&=drift<=2e-5
            ranked=np.where(valid[:110],maximum[:110],np.inf)
            best=int(ranked.argmin())
            best_choices=[int(i)for i in np.flatnonzero(ranked==ranked[best])]
            # Independent unchanged scalar-vector route validates all candidate
            # words at ten retained quarters including the opposite Idle90 peak.
            for index in SAMPLE_INDICES:
                one={g:m[index]for g,m in matrices.items()}
                scalar=G.points(c['graph'],one,owner+4,candidates)
                S.need(np.array_equal(values[index].view(np.uint32),scalar.astype(np.float32).view(np.uint32)),
                    'Bounded candidate scoring changed original Float32 arithmetic words')
            def summary(index):
                worst=int(error[:,index].argmax())
                perclip=[]
                for start,end in((0,481),(481,866)):
                    q=start+int(error[start:end,index].argmax())
                    perclip.append(dict(slot=identities[q][0],worst_tick=identities[q][1],maximum_world_error=float(error[q,index])))
                return dict(candidate_index=index,point=candidates[index].tolist(),maximum_world_error=float(maximum[index]),
                    worst_slot=identities[worst][0],worst_tick=identities[worst][1],perclip=perclip,
                    minimum_world_floor=float(floor[index]),source_support_drift=float(drift[index]),
                    physical_floor_and_support_valid=bool(valid[index]))
            actual=summary(110)
            S.need(abs(actual['maximum_world_error']-min(maximum[i]for i in np.flatnonzero(np.all(candidates==chosen[vertex],axis=1))))<=1e-12,
                'Saved choice and reconstructed fixed-candidate score differ')
            row=dict(vertex=vertex,owner=owner,name=c['profile']['joints'][owner]['name'],
                source_support_vertex=vertex in support,inverse_min=target[:,0].min(axis=0).tolist(),
                inverse_max=target[:,0].max(axis=0).tolist(),
                inverse_min_indices=target[:,0].argmin(axis=0).tolist(),inverse_max_indices=target[:,0].argmax(axis=0).tolist(),
                original=summary(0),old_Idle0_grid=summary(1),actual_choice=actual,
                finite110_best=summary(best),finite_tied_best_indices=best_choices,
                actual_choice_has_equal_best_valid_finite_objective=bool(abs(maximum[110]-ranked[best])<=1e-12),
                all110_candidate_scores=[summary(i)for i in range(110)],
                explicit_extra_scores={label:summary(110+i)for i,label in enumerate(labels)},
                unchanged_scalar_vector_words_exact_at10quarters=True)
            result['vertices'].append(row);save()
        result.update(completed=True,actual_failed_fit_sha256=FAILED_SHA,actual_failed_grid_npz_sha256=NPZ_SHA,
            original_finite_fit_helper_sha256=S.sha(B.__file__),helper_sha256=S.sha(__file__),
            actual_two_vertices866_each_scored=True,original_full866_receipt_still_negative=True,
            no_new_grid_selected_or_emitted=True,source_world_bound=2.,Size_once=.25,
            boundary='Read-only finite-family scoring and partial six-quarter-vs-full comparison. No global feasibility, model or native acceptance.')
        S.need(all(S.sha(ROOT/n)==h for n,h in c['frozen'].items()),'Diagnosis changed protected inputs')
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
