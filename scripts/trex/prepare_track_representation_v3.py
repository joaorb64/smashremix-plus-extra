"""Measured union-NULL common target plus original-producer source stage."""
import argparse,hashlib,os,sys,time,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model'),str(ROOT/'artifacts/trex/full866-translation-feasibility-preparation-v1/proposed')]
from scripts.trex import track_representation_v1 as T
from scripts.trex import byte_scalar_f32_v1 as BYTE
from scripts.trex import actual_byte_reference_contract_v1 as REF
import forecast_original_clock_translation866_v1 as X
N,S,F,P,D,G=T.N,T.S,T.N.F,T.N.P,T.N.D,T.N.G

def retained_original_source_exports(slot,channels,rest,info,r):
    """Actual original backend source stage; no new tangent calculation in venv."""
    S.need(r['actual_serializer_backend_root_review_sha256']is not None,'Held for actual paired original-producer root review')
    root_path=ROOT/r['actual_serializer_backend_root_review_path']
    S.need(S.sha(root_path)==r['actual_serializer_backend_root_review_sha256'],'Actual paired original-producer root review bytes')
    root=S.read(root_path)
    S.need(all(root[k]==v for k,v in r['required_serializer_backend_root_fields'].items()),'Actual source/backend/RAW comparison authority only')
    witness_path=ROOT/r['actual_Blender_serializer_witness_path'];w=S.read(witness_path)
    S.need(S.sha(witness_path)==r['actual_Blender_serializer_witness_sha256']and
        w['schema']=='trex-source-Float64-serializer-backend-witness-v1'and w['diagnosis_completed']and
        w['backend_tag']=='blender-original'and w['all_original_source_packets_RAW_reproduced']and
        w['environment']['numpy']=='2.3.4'and w['helper_sha256']==S.sha(ROOT/'scripts/trex/diagnose_source_serializer_v1.py')and
        w['serializer_helper_sha256']==S.sha(ROOT/'scripts/trex/native33_selected.py'),
        'Actual unchanged original Blender source encoder, not an alternate approximate export')
    source=w['source_array'];recorded=w['rest']
    S.need(list(channels.shape)==source['shape']==[866,33,9]and str(channels.dtype)==source['dtype']=='float64'and
        list(channels.strides)==source['strides']and bool(channels.flags.c_contiguous)==source['C_contiguous']and
        bool(channels.flags.f_contiguous)==source['F_contiguous']and
        hashlib.sha256(channels.tobytes()).hexdigest()==source['raw_array_sha256']and
        list(rest.shape)==recorded['shape']==[33,9]and str(rest.dtype)==recorded['dtype']=='float64'and
        list(rest.strides)==recorded['strides']and
        hashlib.sha256(rest.tobytes()).hexdigest()==recorded['raw_array_sha256']and rest.tolist()==recorded['all33x9_values'],
        'Whole original source kinematics/rest bytes must match the actual source producer receipt')
    clip=w['clips'][slot];first=witness_path.parent/(slot+'-regenerated-first.bin');second=witness_path.parent/(slot+'-regenerated-second.bin')
    S.need(clip['generated_RAW_equals_original']and clip['two_reexports_deterministic']and
        clip['original_sha256']==info['sha256']and S.sha(first)==clip['generated_sha256']==info['sha256']and
        S.sha(second)==clip['second_generated_sha256']==info['sha256']and
        clip['original_head']==clip['generated_head']==info['internal_head'],
        'Both retained original-backend source exports and complete original packet bytes/heads must match')
    return first.read_bytes(),clip['generated_head'],second.read_bytes(),clip['generated_head']


def selected_common_boundary(source_initial,rest,proof,r):
    """Source initial vector plus every actual union-NULL descriptor constraint."""
    S.need(r['actual_common_neutral_root_review_sha256']is not None,'Held for actual whole1388 constrained-neutral review')
    path=ROOT/r['actual_common_neutral_path'];root_path=ROOT/r['actual_common_neutral_root_review_path']
    measured,review=S.read(path),S.read(root_path)
    S.need(S.sha(path)==r['actual_common_neutral_sha256']and S.sha(root_path)==r['actual_common_neutral_root_review_sha256']and
        all(review[k]==v for k,v in r['required_common_neutral_root_fields'].items()),'Actual finite neutral/NULL evidence, no full-motion credit')
    S.need(measured['measurements_completed']and measured['actual_native_NULL_matches_profile_Float32']and
        measured['all_source_vertices_per_trial']==1388,'Whole source-neutral and actual native NULL/profile agreement')
    selected=next(x for x in measured['trials']if x['method']=='union_NULL_literal_rest')
    S.need(selected['pass_original_neutral_predicates_only']and not selected['metrics']['violations'],
        'Only actually passed literal union-NULL vector, no automatic refit alternative')
    archive=path.with_name('common-neutral-arrays.npz');S.need(S.sha(archive)==measured['archive_sha256'],'Actual neutral vector archive')
    with np.load(archive,allow_pickle=False)as z:chosen=z['union_NULL_literal_rest_channels'].copy()
    active=[]
    for slot in('IDLE','FIVE_GUN'):
        info=proof['clips'][slot];data=(P.BASE/'animations'/(slot+'.bin')).read_bytes()
        array,_=S.FT.pointer_array(data,info['internal_head']);active.append({i+4 for i,p in enumerate(array)if p is not None})
    union_NULL=set(range(4,37))-((active[0]&active[1])|{26,31});expected=source_initial.copy()
    for game in union_NULL:
        S.need(np.array_equal(expected[game-4,list(N.ANGULAR_SCALE)].view(np.uint32),rest[game-4,list(N.ANGULAR_SCALE)].view(np.uint32)),
            'Only XYZ representation changes; no source angle/scale normalization')
        expected[game-4]=rest[game-4]
    S.need(chosen.shape==(33,9)and chosen.dtype==np.float32 and np.array_equal(chosen.view(np.uint32),expected.view(np.uint32))and
        chosen.view(np.uint32).tolist()==selected['all33x9_channel_words'],
        'Chosen target must exactly derive from complete source initial plus actual union-NULL constraints')
    return chosen


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=S.read(a.readiness);F.frozen(r);S.need(r['actual_causal_root_review_sha256']is not None,'Held for actual source/native causal root review')
    review_path=ROOT/r['actual_causal_root_review_path'];review=S.read(review_path)
    S.need(S.sha(review_path)==r['actual_causal_root_review_sha256']and all(review[k]==v for k,v in r['required_causal_root_fields'].items()),'Actual causal evidence only, no future candidate positive')
    output=a.output.resolve();S.need(output.is_relative_to(ROOT/'artifacts/trex')and not output.exists(),'Fresh candidate only; preserve all old sources/packets');output.mkdir(parents=True)
    result=dict(schema='trex-source-to-track-boundary-phase-representation-study-v3',completed=False,pass_offline866_and_boundaries=False,rows=[],clips={},
        source_Actions_scene_geometry_profiles_Main_Size_flags_or_clocks_changed=False,native_CPU_executed=False,
        actual_new_native_endpoint_full866_File_GPU_or_adoption=None,full866_native_budget=None)
    def save():S.write(output/'track-representation.json',result)
    started=time.perf_counter()
    try:
        s=F.subject(r);profile=s['profile'];proof=s['proof'];lookup=F.PrimaryLookup(P.ROM.read_bytes());byte=REF.closed_reference()
        with np.load(P.BASE/'source-native33-quarters.npz',allow_pickle=False)as z:source=z['source_world'].copy();original_channels=z['native_local_channels'].copy()
        S.need(source.shape==(866,1388,3)and np.array_equal(source[481:][320:],np.repeat(source[481:482],65,axis=0)),
            'Actual full source finite quiet80-96 geometry is already exactly its first pose')
        S.need(np.array_equal(source[0],source[481])and np.array_equal(original_channels[0],original_channels[481]),
            'Common boundary starts from identical complete source kinematics, never selected rotor points')
        source_audit=S.read(ROOT/'artifacts/trex/source-motion-audit-v3/source-motion-audit.json')
        S.need(source_audit['source_physical_pass']and source_audit['maximum']['return_basis']==0. and
            source_audit['maximum']['foot_source']<=2e-5,'Original43 source2e-5 return/foot rules remain unchanged and passed')
        truth=(np.concatenate([source,np.ones((866,1388,1))],axis=2)@np.asarray(profile['reference_authoring_to_model']).T)[:,:,:3]
        rest64=np.asarray([[j['bind_local_values'][k]for k in S.JA.EDITABLE]for j in profile['joints']]);rest=np.asarray(rest64,np.float32)
        forecast=ROOT/r['actual_forecast_path'];oracle_path=forecast.with_name('original-clock-XYZ-oracle866.npz')
        fp=S.read(forecast);S.need(S.sha(forecast)==r['actual_forecast_sha256']and S.sha(oracle_path)==fp['numerical_archive_sha256'],'Actual source-derived XYZ oracle remains unchanged')
        with np.load(oracle_path,allow_pickle=False)as z:oracle=z['quarter_XYZ_oracle_channels'].copy()
        source_initial=byte['candidate_FIVE_GUN_first'][0].copy()
        S.need(np.array_equal(source_initial[:,3:6].view(np.uint32),np.asarray(oracle[481,:,3:6],np.float32).view(np.uint32)),
            'Unmodified initial XYZ source oracle before actual union-NULL constraints')
        canonical=selected_common_boundary(source_initial,rest,proof,r)
        right,selection=T.choose_right_word(lookup,canonical[17,0],byte['candidate_FIVE_GUN_first'][384,17,0]);result['right_representation_choice']=selection
        result['common_boundary_derivation']=dict(source_row=481,source_tick=0.,all1388_Idle0_FIVE0_source_points_exact=True,
            all33_source_derived_Float64_initial_channels_exact=True,actual_source_XYZ_oracle_sha256=S.sha(oracle_path),
            original43_source_local_return_threshold=2e-5,original43_source_return_maximum=source_audit['maximum']['return_basis'],
            all_geometry_support_floors_still_required_below=True,selected_rotor_points_not_used_for_choice=True)
        result['common_initial_local_TRS_words']=canonical.view(np.uint32).tolist()
        (output/'source-reexports').mkdir();(output/'animations').mkdir();new_refs={};new_states={};ends={};cursor=0
        encoding=S.read(N.ENC/'original-clock-encoded866.json')
        for slot,duration,loop in(('IDLE',120,True),('FIVE_GUN',96,False)):
            count=4*duration+1;info=proof['clips'][slot];old=P.BASE/'animations'/(slot+'.bin');baseline=Path(encoding['clips'][slot]['path'])
            S.need(S.sha(old)==info['sha256']and S.sha(baseline)==encoding['clips'][slot]['sha256'],'Exact old source and actual original-clock XYZ packet bytes')
            first,head,second,head2=retained_original_source_exports(slot,original_channels,rest64,info,r)
            S.need(first==second==old.read_bytes()and head==head2==info['internal_head'],'Twice reproducible original source Float64-to-track export must be RAW exact')
            (output/'source-reexports'/(slot+'.bin')).write_bytes(first)
            array,_=N.B.programs(first,head,duration,loop);active={i+4 for i,v in enumerate(array)if v is not None}
            src=oracle[cursor:cursor+count].copy();prior,priorhead,unused=N.B.merge(first,head,duration,loop,src,active)
            S.need(prior==baseline.read_bytes()and priorhead==encoding['clips'][slot]['internal_head'],'Reproduce actual current XYZ recipe before any representation choice')
            if loop:src[[0,480],:,3:6]=canonical[:,3:6]
            else:src[0,:,3:6]=canonical[:,3:6];src[320:,:,3:6]=canonical[:,3:6]
            # Every absent program must still use its exact real descriptor/rest, never a new body slot.
            for game in set(range(4,37))-active-{26,31}:
                S.need(np.array_equal(canonical[game-4].view(np.uint32),rest[game-4].view(np.uint32)),
                    'Common boundary must respect all clip-specific actual trueNULL local channels')
            data,newhead,ledger=T.serialize(first,head,duration,loop,src,active,None if loop else right)
            again,againhead,ledger2=T.serialize(second,head2,duration,loop,src,active,None if loop else right)
            S.need(data==again and newhead==againhead and ledger==ledger2,'Two independent source-to-track serializations must be deterministic')
            path=output/'animations'/(slot+'.bin');path.write_bytes(data);S.need(path.read_bytes()==data,'Saved candidate exact readback')
            total=961 if loop else 401;values,states,control=BYTE.clip(data,newhead,rest,total)
            oldref=byte['candidate_'+slot+'_second_cycle_or_finite_hold'];allowed=np.zeros(values.shape,bool)
            if loop:
                for q in range(total):
                    if q%480<=3 or q%480>=476:allowed[q,:,3:6]=True
            else:allowed[:4,:,3:6]=True;allowed[316:,:,3:6]=True;allowed[316:,17,0]=True
            changed=values.view(np.uint32)!=oldref.view(np.uint32)
            S.need(not np.any(changed&~allowed),'Every other quarter/channel outside exact affected adjacent intervals remains RAW exact')
            S.need(np.array_equal(values[0].view(np.uint32),canonical.view(np.uint32)),'All33x9 initial local channels must share the exact common boundary')
            if loop:S.need(np.array_equal(values[:481].view(np.uint32),values[480:].view(np.uint32)),'Two entire Idle reference periods exact')
            else:
                S.need(set(control.values())=={384}and all(all(row['ended']for row in rows[384:])for rows in states.values()),'Actual original96 END/hold program semantics unchanged')
                S.need(np.array_equal(values[384:].view(np.uint32),np.repeat(values[384:385],17,axis=0).view(np.uint32)),'Every finite hold scalar remains exact')
            new_refs[slot]=values;new_states[slot]=states;ends[slot]=control
            result['clips'][slot]=dict(path=str(path),sha256=S.sha(path),internal_head=newhead,bytes=len(data),
                source_reexport_sha256=S.sha(output/'source-reexports'/(slot+'.bin')),baseline_current_XYZ_sha256=S.sha(baseline),
                serializer=ledger,different_quarter_scalar_words=int(changed.sum()),all_undeclared_quarter_channels_exact=True,
                source_scene_save=False,logical_duration=duration,loop=loop,flags_not_adopted=8)
            cursor+=count;save()
        common=np.asarray([F.local_matrix(v,lookup)for v in canonical],np.float32)
        for slot,indices in(('IDLE',(0,480,960)),('FIVE_GUN',range(320,401))):
            for q in indices:
                actual=np.asarray([F.local_matrix(v,lookup)for v in new_refs[slot][q]],np.float32)
                S.need(np.array_equal(actual.view(np.uint32),common.view(np.uint32)),
                    'Every one of33 actual-primary local matrices must meet the common quiet/end boundary, not selected points only')
        top=D.values_from_graph(s['graph'])[0];anchor=None;cursor=0
        for slot,duration in(('IDLE',120),('FIVE_GUN',96)):
            for q,row in enumerate(new_refs[slot][:4*duration+1]):
                values={0:dict(top),**{g:dict(zip(F.KEYS,map(float,row[g-4])))for g in range(4,37)}}
                metrics,packed,unused=X.measure(s['graph'],values,s,truth[cursor+q],lookup,anchor)
                if anchor is None:anchor={side:packed[ids].copy()for side,ids in s['support'].items()}
                result['rows'].append(dict(slot=slot,tick=q/4,**metrics))
                if q%80==0:save()
            cursor+=4*duration+1
        S.need(cursor==len(result['rows'])==866,'Fresh all866 source/whole1388 point measurements, no old-row union')
        failed=[x for x in result['rows']if x['violations']]
        np.savez_compressed(output/'candidate-byte-reference.npz',**{slot:new_refs[slot]for slot in new_refs})
        F.frozen(r);result.update(completed=True,pass_offline866_and_boundaries=not failed,failed_rows=failed,
            all33x9_initial_words_exact=True,all33_quiet_end_primary_matrices_BITEXACT=True,
            two_original_source_reexports_and_two_new_exports_deterministic=True,all_source_scene_Actions_and_old_packets_immutable=True,
            unchanged_X_measure_math_and_predicates=True,maximum_TOTAL=max(x['predicted_TOTAL']for x in result['rows']),
            maximum_motion=max(x['predicted_motion']for x in result['rows']),minimum_floor=min(x['body_floor_world']for x in result['rows']),
            actual_causal_root_review_sha256=r['actual_causal_root_review_sha256'],helper_sha256=S.sha(__file__),
            actual_original_Blender_source_producer_sha256=r['actual_Blender_serializer_witness_sha256'],
            actual_serializer_backend_root_review_sha256=r['actual_serializer_backend_root_review_sha256'],
            track_helper_sha256=S.sha(T.__file__),reference_archive_sha256=S.sha(output/'candidate-byte-reference.npz'),seconds=time.perf_counter()-started)
        save();S.need(result['pass_offline866_and_boundaries'],'New representation fails unchanged complete866 predicates; retain candidate/negative, no fallback')
    except BaseException as primary:
        result['exception']=traceback.format_exc()
        try:save()
        except BaseException:primary.add_note('Secondary evidence save error: '+traceback.format_exc())
        raise

if __name__=='__main__':main()
