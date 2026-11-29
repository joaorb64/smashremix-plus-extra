"""Two bounded common-neutral XYZ trials with exact union-NULL constraints."""
import argparse,hashlib,os,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model'),str(ROOT/'artifacts/trex/full866-translation-feasibility-preparation-v1/proposed')]
from scripts.trex import probe_original_clock_native_prefix_f32_v2 as N
from scripts.trex import actual_byte_reference_contract_v1 as REF
import forecast_original_clock_translation866_v1 as X
S,F,P,D,G=N.S,N.F,N.P,N.D,N.G

def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=S.read(a.readiness);F.frozen(r);out=a.output.resolve()
    S.need(out.is_relative_to(ROOT/'artifacts/trex')and not out.exists(),'Fresh diagnostic output only');out.mkdir(parents=True)
    result=dict(schema='trex-common-neutral-union-NULL-two-trial-diagnosis-v1',measurements_completed=False,
        source_Main_profile_original_packets_or_domains_changed=False,scene_packet_native_or_candidate_written=False,
        trials=[],actual_native_source_export_or_installation_positive=None)
    def save():S.write(out/'common-neutral-diagnosis.json',result)
    try:
        s=F.subject(r);profile=s['profile'];proof=s['proof'];byte=REF.closed_reference()
        rest=np.asarray([[j['bind_local_values'][k]for k in F.KEYS]for j in profile['joints']],np.float32)
        old_native=ROOT/'artifacts/trex/native-finite-end-angle-diagnostic-v1/native-end-angles.json'
        native=S.read(old_native);S.need(S.sha(old_native)==r['actual_native_endpoint_sha256']and native['diagnostic_completed'],'Actual own Main constructor/player snapshots required')
        active={};actual={}
        for slot in('IDLE','FIVE_GUN'):
            info=proof['clips'][slot];packet=P.BASE/'animations'/(slot+'.bin');S.need(S.sha(packet)==info['sha256'],'Actual original domain packet unchanged')
            array,_=S.FT.pointer_array(packet.read_bytes(),info['internal_head']);active[slot]={i+4 for i,v in enumerate(array)if v is not None}
            row=next(x for x in native['rows']if x['role']=='candidate'and x['slot']==slot and x['requested_tick']==0)
            actual[slot]=row['after_bases']['graph']['nodes']
            for game in set(range(4,37))-active[slot]-{26,31}:
                S.need(actual[slot][str(game)]['local_TRS_words']==rest[game-4].view(np.uint32).tolist(),
                    'Profile Float32 NULL/rest must equal actual real constructor/loader/player fields, not profile-only authority')
        shared=active['IDLE']&active['FIVE_GUN'];union_null=set(range(4,37))-(shared|{26,31})
        S.need(shared=={6,7,8,9,10,11,12,13,15,16,19,21},'Actual twelve shared source programs; no new deformation/program slot')
        initial=byte['candidate_FIVE_GUN_first'][0].copy();literal=initial.copy();conflicts=[]
        for game in sorted(union_null):
            differing=np.flatnonzero(initial[game-4].view(np.uint32)!=rest[game-4].view(np.uint32))
            if len(differing):conflicts.append(dict(game=game,name=profile['joints'][game-4]['name'],
                fields=[dict(channel=F.KEYS[k],old_FIVE0_word=int(initial[game-4,k].view(np.uint32)),
                    required_native_NULL_word=int(rest[game-4,k].view(np.uint32)),old_FIVE0_value=float(initial[game-4,k]),
                    required_native_NULL_value=float(rest[game-4,k]))for k in differing]))
            S.need(np.array_equal(initial[game-4,list(N.ANGULAR_SCALE)].view(np.uint32),rest[game-4,list(N.ANGULAR_SCALE)].view(np.uint32)),
                'This source common boundary diagnosis permits XYZ only; no angular/scale reinterpretation')
            literal[game-4]=rest[game-4]
        result['first_V2_NULL_conflict']=conflicts[0]if conflicts else None;result['all_V2_NULL_conflicts']=conflicts
        result['original_program_domains']={k:sorted(v)for k,v in active.items()};result['shared_free_XYZ_games']=sorted(shared)
        result['union_NULL_fixed_games']=sorted(union_null);result['existing_two_fixed_leaf_programs_unchanged']=[26,31]
        lookup=F.PrimaryLookup(P.ROM.read_bytes());graph=s['graph'];top=D.values_from_graph(graph)[0]
        values={0:dict(top),**{g:dict(zip(F.KEYS,map(float,literal[g-4])))for g in range(4,37)}}
        with np.load(P.BASE/'source-native33-quarters.npz',allow_pickle=False)as z:source=z['source_world'].copy()
        S.need(np.array_equal(source[0],source[481]),'Whole1388 source Idle0/FIVE0 kinematics equal')
        truth=(np.c_[source[0],np.ones(1388)]@np.asarray(profile['reference_authoring_to_model']).T)[:,:3]
        proposed,changes=D.propose(graph,D.actual_order(graph),values,lookup,shared,s['owners'],s['packed'],s['floating'],truth)
        actual_prefix=N.ENC.parent/'original-clock-native-prefix-f32-v2/native-prefix.json';prefix=S.read(actual_prefix)
        cloud_path=actual_prefix.with_name('prefix-clouds.npz')
        S.need(S.sha(actual_prefix)=='ab19b03e0784425c6b5309c274ca4043476246a0fc4890a4a2eb58e3fb83a85a',
            'Actual unchanged native full1388 Idle0 anchor receipt')
        S.need(S.sha(cloud_path)==prefix['actual_cloud_sha256'],'Actual accepted point archive')
        with np.load(cloud_path,allow_pickle=False)as z:anchor={side:z['row0_packed'][ids].copy()for side,ids in s['support'].items()}
        arrays={}
        for name,candidate in(('union_NULL_literal_rest',values),('closed_form_shared12_XYZ',proposed)):
            channels=np.asarray([[candidate[g][k]for k in F.KEYS]for g in range(4,37)],np.float32)
            for game in union_null:S.need(np.array_equal(channels[game-4].view(np.uint32),rest[game-4].view(np.uint32)),'All union-NULL words exact')
            for game in(26,31):S.need(np.array_equal(channels[game-4].view(np.uint32),initial[game-4].view(np.uint32)),'Existing fixed leaf constants stay exact')
            S.need(np.array_equal(channels[:,list(N.ANGULAR_SCALE)].view(np.uint32),initial[:,list(N.ANGULAR_SCALE)].view(np.uint32)),
                'All initial angular/scale words unchanged')
            metrics,packed,local=X.measure(graph,candidate,s,truth,lookup,anchor)
            floating=G.cloud(graph,local,s['owners'],s['floating']);worst=metrics['worst_TOTAL_vertex']
            result['trials'].append(dict(method=name,all33x9_channel_words=channels.view(np.uint32).tolist(),
                all33x9_channels=channels.tolist(),all_union_NULL_words_exact=True,all_existing_leaf_constants_exact=True,
                metrics=metrics,pass_original_neutral_predicates_only=not metrics['violations'],
                worst_vertex=worst,worst_owner=int(s['owners'][worst]),worst_owner_name=profile['joints'][int(s['owners'][worst])]['name'],
                source_target_model=truth[worst].tolist(),predicted_packed_model=packed[worst].tolist(),
                changed_source_cloud_centroids=changes if name=='closed_form_shared12_XYZ'else[],
                no_native_or_full866_or_common_curve_acceptance=True))
            arrays[name+'_channels']=channels;arrays[name+'_packed']=packed;arrays[name+'_float_local']=floating
        np.savez_compressed(out/'common-neutral-arrays.npz',**arrays);F.frozen(r)
        result.update(measurements_completed=True,all_source_vertices_per_trial=1388,trial_count=2,
            actual_native_NULL_matches_profile_Float32=True,source_based_same_old_XYZ_proposer_math=True,
            archive_sha256=S.sha(out/'common-neutral-arrays.npz'),helper_sha256=S.sha(__file__),
            actual_native_implementation_or_full866_budget=None)
        save()
    except BaseException as primary:
        result['exception']=traceback.format_exc()
        try:save()
        except BaseException:primary.add_note('Secondary diagnostic save error: '+traceback.format_exc())
        raise

if __name__=='__main__':main()
