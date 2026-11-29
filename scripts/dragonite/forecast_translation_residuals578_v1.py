"""Read-only all578 per-quarter translation oracle; never an encoded motion.

Original Float32 rotation/scale rows, native trueNULL/helper/root contracts and
all authored clouds remain unchanged. No source or packet is written.
"""
import os,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import encode_Idle0_translation_diagnostic_v1 as E
from scripts.dragonite import diagnose_lut_bound_transport_v2 as B
from scripts.dragonite import witness_motion_animlocks_v1 as I

def point_batch(graph,matrices,game,source):
    """Original sequential Float32 operation order, batched over one owner."""
    value=np.asarray(source,np.float32);seen=set()
    while True:
        E.D.need(game not in seen,'Cyclic actual native ancestry');seen.add(game)
        m=np.asarray(matrices[game],np.float32)
        value=np.column_stack([((m[i,0]*value[:,0]+m[i,1]*value[:,1])+m[i,2]*value[:,2])+m[i,3]for i in range(3)]).astype(np.float32)
        parent=graph[str(game)]['parent']
        if parent=='GObj-root':return value.astype(float)
        game=int(parent)

def cloud(graph,values,lookup,owners,local):
    matrices=B.local_matrices(values,lookup);out=np.empty((785,3),float)
    for owner in sorted(set(map(int,owners))):
        ids=np.flatnonzero(owners==owner);out[ids]=point_batch(graph,matrices,owner+4,local[ids])
    return out,matrices

def main():
    E.D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root sole heavy lease required')
    a=E.parser().parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-readonly578-original-stream-translation-oracle-forecast-v1',measurement_completed=False,
        native_executed=False,source_saved=False,packet_written=False,per_quarter_oracle_not_an_encoded_program=True,
        actual_encoding_or_native9_or_full578_positive=None,rows=[],loops=[],failures=[],integer_chord_diagnostics=[])
    def save():E.D.write(a.output/'translation-forecast578.json',result)
    try:
        data,_,_,_,protected=E.require_inputs(a);author,fit,sampled,source,transport,packets,_=data
        witness=E.D.read(ROOT/'artifacts/dragonite/motion-animlock-descriptor-witness-v1/animlock-descriptor-witness.json')
        graph=witness['cases'][1]['after_direct_points']['graph']['nodes'];original=B.values_from_graph(graph)
        # Every clip is installed from its own actual descriptor bind. Absent
        # channels must never inherit the previous Idle's animated pose.
        for game in original:
            if game>=4:original[game]={k:float(np.float32(v))for k,v in fit['joints'][game-4]['bind_local_values'].items()}
        bind,coverage=B.measured_lut_bind_references(fit,graph,source['owners'])
        old9=ROOT/'artifacts/dragonite/motion-x2-native32-smoke-hi-v4/actual-native-motion-clouds.npz'
        E.D.need(E.D.sha(old9)=='048dee8f436f2ea51bb551424a3f7b59a4335e5ae985c4877db5f129add07563','Actual packed-local archive changed')
        with np.load(old9,allow_pickle=False)as z:
            packed=z['source_vertex_native_local'].copy();E.D.need(np.array_equal(z['source_runtime_owners'],source['owners']),'Owner correspondence changed')
        owners=source['owners'];rest=source['source_native_rest'];lookup=I.W.PrimaryLookup(I.W.ROM.read_bytes())
        floating=np.asarray([(np.linalg.inv(bind[int(o)])@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        games=sorted(original);all_p=[];all_f=[];all_values=[];maxima={};cursor=0
        for slot,clip in E.X.CLIPS.items():
            raw=packets[slot].read_bytes();array,_=E.FT.pointer_array(raw,0);order=[i+4 for i in E.S.traversal(fit)]
            tracks=E.R.decode_clip(raw,clip['duration']);active={g for g,start in zip(order,array)if start is not None and g!=4}
            anchors={};clip_p=[];clip_f=[];clip_values=[]
            for q in range(4*clip['duration']+1):
                tick=q/4;index=cursor+q;values={g:dict(v)for g,v in original.items()}
                for s,g in enumerate(order):
                    if s in tracks:values[g].update({E.JA.NAMES[k]:v for k,v in tracks[s].rows[q].items()})
                target=B.consistent_transport(source['source_frames'][index],source['source_actual_bind'],bind)
                proposed,_=B.translation_hypothesis(graph,values,lookup,target,owners,packed,floating,source['source_native'][index],active)
                E.D.need(all(E.word(proposed[g][k])==E.word(values[g][k])for g in games for k in('rx','ry','rz','sx','sy','sz')),
                    'Forecast changed original encoded angular/scale words')
                p,matrices=cloud(graph,proposed,lookup,owners,packed);f,_=cloud(graph,proposed,lookup,owners,floating)
                if q in(0,4*clip['duration']):
                    for v in(164,400,518,784):
                        exact=I.W.sequential_point(graph,matrices,int(owners[v])+4,packed[v])
                        E.D.need(np.array_equal(exact.astype(np.float32).view(np.uint32),p[v].astype(np.float32).view(np.uint32)),
                            'Batched prediction differs from original scalar Float32 operation words')
                truth=source['source_native'][index]
                m=dict(TOTAL=float(np.linalg.norm(p-truth,axis=1).max())*1.25,
                    motion=float(np.linalg.norm(f-truth,axis=1).max())*1.25)
                contacts=[];travel=0. if slot=='IDLE'else tick*2*E.X.STRIDE/clip['duration']
                for side in('L','R'):
                    if not E.X.foot_path(slot,tick,side)['stance']:continue
                    ids=source['sole_'+side];absolute=abs(float(p[ids,1].min()))*1.25
                    transformed=p[ids].copy();transformed[:,2]+=travel
                    cycle=0 if slot=='IDLE'else int(np.floor(tick/clip['duration']+(0 if side=='L'else .5)));key=side,cycle
                    if key not in anchors:anchors[key]=transformed.copy()
                    plant=float(np.linalg.norm(transformed-anchors[key],axis=1).max())*1.25
                    m['native_absolute_sole']=max(m.get('native_absolute_sole',0.),absolute)
                    m['native_plant']=max(m.get('native_plant',0.),plant)
                    contacts.append(dict(side=side,absolute_sole=absolute,plant=plant))
                floor=float(p[:,1].min())*1.25;failed=[k for k,v in m.items()if v>2.]
                if floor< -2.:failed.append('body_floor')
                row=dict(slot=slot,tick=tick,source_index=index,predicted_metrics=m,predicted_contacts=contacts,body_floor_world=floor,failed=failed)
                result['rows'].append(row)
                if failed:result['failures'].append(row)
                for k,v in m.items():maxima[k]=max(maxima.get(k,0.),v)
                clip_p.append(p);clip_f.append(f);clip_values.append([[proposed[g][k]for k in E.KEYS]for g in games])
            xyz=np.asarray(clip_values,np.float32);maximum=0.;where=None
            # This chord is only an encodability diagnostic. It is not an
            # asserted native AObj parser/interpolator or a packet forecast.
            for q in range(len(xyz)):
                lo=(q//4)*4;hi=min(lo+4,len(xyz)-1);u=(q-lo)/4
                chord=np.asarray((1-u)*xyz[lo,:,3:6].astype(float)+u*xyz[hi,:,3:6].astype(float),np.float32)
                delta=float(np.abs(chord-xyz[q,:,3:6]).max())
                if delta>maximum:maximum=delta;where=dict(tick=q/4,game=games[int(np.unravel_index(np.abs(chord-xyz[q,:,3:6]).argmax(),chord.shape)[0])])
            result['integer_chord_diagnostics'].append(dict(slot=slot,maximum_local_translation_chord_gap=maximum,worst=where,
                native_encoded_interpolation_verified=False,only_integer_anchor_linear_representability_diagnostic=True))
            result['loops'].append(dict(slot=slot,packed_error_world=float(np.linalg.norm(clip_p[-1]-clip_p[0],axis=1).max())*1.25,
                float_error_world=float(np.linalg.norm(clip_f[-1]-clip_f[0],axis=1).max())*1.25,
                proposed_oracle_scalar_endpoint_words_exact=bool(np.array_equal(xyz[-1].view(np.uint32),xyz[0].view(np.uint32)))))
            all_p.extend(clip_p);all_f.extend(clip_f);all_values.extend(clip_values);cursor+=len(clip_p);save()
        E.D.need(cursor==len(result['rows'])==578 and len(result['loops'])==2,'All578 rows/two complete loops required')
        loop_pass=all(max(r['packed_error_world'],r['float_error_world'])<=2. for r in result['loops'])
        np.savez_compressed(a.output/'predicted-oracle578.npz',predicted_packed=np.asarray(all_p),predicted_float_local=np.asarray(all_f),
            proposed_oracle_scalar_rows=np.asarray(all_values,np.float32),games=np.asarray(games),owners=owners,source=source['source_native'])
        result.update(measurement_completed=True,pass_predicted_per_quarter_oracle=not result['failures']and loop_pass,
            original_scalar_rows_from_both_actual_packets=True,original_angles_scales_NULL_helpers_root_preserved=True,
            source_vertices=785,source_rows=578,predicted_packed_observations=578*785,predicted_float_observations=578*785,
            maximum_predicted_metrics=maxima,world_bound=2.,Size_once=1.25,source_clock_or_pose_not_changed=True,
            actual_LUT_reference_coverage=coverage,native_first_row_calibration=None,
            unverified_native_assumptions=['No encoded translation stream exists for this per-quarter oracle.',
                'Integer-key linear interpolation is only a chord diagnostic, not a proved native scalar program.',
                'Descriptor9 cache invalidation is primary-backed; actual new streamed playback/point evaluation and loops remain unexecuted.',
                'Additional translation AObj allocations, heap, performance and complete native9/full578 gates remain untested.'],
            no_source_or_packet_or_model_written=True,helper_sha256=E.D.sha(__file__),
            archive_sha256=E.D.sha(a.output/'predicted-oracle578.npz'))
        E.D.need(all(E.D.sha(p)==h for p,h in protected.items()),'Forecast changed protected source inputs');E.X.require_frozen(a.readiness)
        save()
    except BaseException:result['exception']=traceback.format_exc();save();raise

if __name__=='__main__':main()
