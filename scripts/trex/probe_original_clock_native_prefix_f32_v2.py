"""Nine actual native original-clock rows; cold and warm sequential scopes."""
import argparse,os,struct,sys,time,traceback
from pathlib import Path
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if(p/'Pipfile').is_file())
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model'),
    str(ROOT/'artifacts/trex/constant-Idle30-leaf-preparation-v1/proposed'),
    str(ROOT/'artifacts/trex/original-clock-encoding-preparation-v1/proposed')]
import constant_Idle30_contract_v1 as F
from scripts.trex import actual_byte_reference_contract_v1 as REF
import trex_original_clock_stream_v1 as B
import model_files as MF
import jointattrs as JAT
from scripts.rodman.kit_native_fixture import fault_context
S,P,D,G,L,C=F.S,F.P,F.D,F.G,F.L,F.C
ENC=ROOT/'artifacts/trex/original-clock-XYZ-encoded866-v1'
ENC_SHA='c9baa5cad59fce4a17ad1779c956a6d2b0315878f635fe547e6ea476a03c0a49'
REVIEW_SHA='299bd031d857a91814a4bc8717f7a5d0a9d970f1d8910d674225ac8776479984'
CONST=ROOT/'artifacts/trex/constant-Idle30-leaf-native-v1'
CONST_SHA='0db5caa14b7f5c11f48ed4842cbcdc17f3a437da268a76eb4b2da9725241f23b'
CONST_CLOUD_SHA='97c5c6c97bcaa2d303f986dec2fb196aa8d0f6833b53bdb54b01749a488c6567'
ANGULAR_SCALE=(0,1,2,6,7,8)
PLAYER=0x800E07D4
SCOPES=(('cold','IDLE',(0,)),('cold','FIVE_GUN',(0,)),
        ('sequential','IDLE',(0,1,4,120)),('sequential','FIVE_GUN',(0,1,4)))
STATE_KEYS=('parent','child','next','prev','local_TRS_words','flags','script_cursor','wait_word','frame_word','AObjs')


def timing(values):
    a=np.asarray(values,float)
    return dict(count=len(a),total_seconds=float(a.sum()),minimum_seconds=float(a.min()),
                maximum_seconds=float(a.max()),median_seconds=float(np.median(a)),p95_seconds=float(np.quantile(a,.95)))


def program_domain(binary,head,duration,loop):
    array,programs=B.programs(binary,head,duration,loop)
    S.need(all({track for event in p['events']for track,unused in event['values']}==
               {track for event in p['events']if event['clock']==0 for track,unused in event['values']}
               for p in programs if p is not None),
           'Actual all-track domains must already be declared at time0, not guessed from future allocation')
    return array,{game:sorted({track+1 for event in program['events']for track,unused in event['values']})
                 if program is not None else [] for game,program in enumerate(programs,4)}


def check_state(cpu,pools,anims,entry,domain,expected,tick,original=None,observation=None):
    state=L.state(cpu,pools,anims);nodes=state['graph']['nodes'];pointers=L.pointers(cpu,pools)
    if observation is not None:observation.update(actual_state=state,expected_independent_channels=expected.tolist(),
                                                  expected_track_domains=domain,tick=tick)
    S.need(set(nodes)=={0}|set(range(4,37))and state['graph']['motion_flags']==8,
           'Actual native graph33/TopN/Main descriptor8 must remain exact')
    for game,row in nodes.items():
        wanted=domain.get(game,[])
        S.need([r['track']for r in row['AObjs']]==wanted,'Actual new AObj domain differs atgame'+str(game))
        if wanted:
            S.need(row['is_have_anim']==1 and cpu.float_at(pointers[game]+0x7C)==tick and cpu.read(pointers[game]+0x78)==0x3E800000,
                   'Actual active DObj quarter clock/speed differs; no GObj tick invented')
        else:
            loaded=entry['loaded_before_first_player']['graph']['nodes'][game]
            S.need(row['local_TRS_words']==loaded['local_TRS_words']and row['frame_word']==loaded['frame_word']and
                   row['script_cursor']==0 and row['wait_word']==L.Original.NULL_ANIMATION and
                   row['AObjs']==[]and row['is_have_anim']==loaded['is_have_anim']==0,
                   'Actual NULL program/rest/clock/AObj/inactive invariant failed')
    S.need(len(anims.active)==sum(map(len,domain.values())),'Actual native AObj allocation/list ownership differs')
    actual=np.asarray([D.words(nodes[g]['local_TRS_words'])for g in range(4,37)],np.float32)
    error=float(np.abs(actual-expected).max());S.need(error<=1e-4,'Actual new parser/player differs from independent byte reader')
    if original is not None:
        peer=original['graph']['nodes']
        for game,row in nodes.items():
            S.need(all(row['local_TRS_words'][k]==peer[game]['local_TRS_words'][k]for k in ANGULAR_SCALE),
                   'Actual original-program peer angular/scale words differ atgame'+str(game))
            if not domain.get(game,[]):S.need(row['local_TRS_words']==peer[game]['local_TRS_words'],
                                            'Actual untouched original NULL rest words differ')
    return state,error


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole resource lease required')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);a=parser.parse_args();ready=S.read(a.readiness);F.frozen(ready)
    S.need(ready['actual_encoding_sha256']==ENC_SHA and ready['actual_encoding_root_review_sha256']==REVIEW_SHA,
           'Actual original-clock encoding/root literals required')
    protected=[ENC,P.BASE,F.NEUTRAL,CONST]
    S.need(not a.output.exists()and all(a.output.resolve()!=p.resolve()and p.resolve()not in a.output.resolve().parents for p in protected),
           'Fresh isolated prefix output; preserve source/seed/encoding/constant evidence')
    a.output.mkdir(parents=True)
    result=dict(schema='trex-actual-original-clock-nine-row-native-prefix-private-Float32-v2',completed=False,pass_prefix_only=False,
        rows=[],scopes=[],actual_point_queries=0,source_Main_profile_grid_old_packets_unchanged=None,
        native_flags=8,actual_main_descriptor=8,source_clocks={'IDLE':120,'FIVE_GUN':96},
        full866_native_timeout=None,full866_native_pass=None,low_detail_pass=None,finite_END_native_pass=None,
        FIVE_GUN_typed2e_minus5_return_unaccepted=True,source2e_minus5_return_diagnostic_not_reinterpreted=True,
        model_File_functional_GPU_or_binding_adoption=None,installed=False)
    started=time.perf_counter();cpu=None;peer_cpu=None;active_cpu=None;arrays={};anchor=None
    def save():S.write(a.output/'native-prefix.json',result)
    try:
        encoding,review=S.read(ENC/'original-clock-encoded866.json'),S.read(ENC/'root-original-clock-encoded866-review-v1.json')
        S.need(S.sha(ENC/'original-clock-encoded866.json')==ENC_SHA and
               S.sha(ENC/'root-original-clock-encoded866-review-v1.json')==REVIEW_SHA and
               encoding['completed']and encoding['pass_encoded_world2']and encoding['quarter_rows']==866 and
               review['actual_encoding_sha256']==ENC_SHA and review['accepted_for_original_clock_native_prefix_preparation_only']and
               review['FIVE_GUN_typed_source_return_remains_unaccepted']and
               not encoding['endpoint_diagnostics']['FIVE_GUN']['source_2e_minus5_return_comparison'],
               'Actual closed original-clock866 transport prediction only, no inferred return/full-native pass')
        S.need(S.sha(ENC/'decoded-original-clock866.npz')==encoding['decoded_quarter_archive_sha256'],
               'Actual independent866 encoded-byte archive changed')
        with np.load(ENC/'decoded-original-clock866.npz',allow_pickle=False)as z:expected_all=z['decoded_actual_new_packet_quarters'].copy()
        S.need(expected_all.shape==(866,33,9)and expected_all.dtype==np.float32,'Actual original-clock Float32 byte samples required')
        byte_references=REF.closed_reference()
        expected_all=np.concatenate([byte_references['candidate_IDLE_first'],byte_references['candidate_FIVE_GUN_first']])
        result['actual_independent_byte_Float32_reference']=dict(bank_sha256=REF.BANK_SHA,root_sha256=REF.BANK_ROOT_SHA,reader_sha256=REF.READER_SHA,scalar_prefix_sha256=REF.PREFIX_SHA,scalar_root_sha256=REF.PREFIX_ROOT_SHA)
        s=F.subject(ready);profile=s['profile'];proof=s['proof']
        original_archive=np.load(P.BASE/'source-native33-quarters.npz',allow_pickle=False)
        truth=(np.concatenate([original_archive['source_world'],np.ones((866,1388,1))],axis=2)@
               np.asarray(profile['reference_authoring_to_model']).T)[:,:,:3]
        S.need(truth.shape==(866,1388,3)and len(set(s['owners']))==31 and profile['own_Size']==.25 and
               profile['proposed_animation_flags']==8,'Actual full source/31 owners/Size.25/Main8 unchanged')
        neutral=S.read(F.NEUTRAL/'native33-neutral-smoke.json');seed=neutral['descriptor_only_seed']
        S.need(S.sha(F.NEUTRAL/'main.bin')==seed['main_sha256']and
               S.sha(F.NEUTRAL/'character.bin')==seed['character_sha256'],'Exact real descriptor-only Main33 seed changed')
        fighter=MF.load(F.NEUTRAL/'main.bin',F.NEUTRAL/'character.bin',*seed['main_heads'],seed['character_head'])
        attributes=JAT.joint_attrs(fighter)
        S.need(attributes['joints']==33 and attributes['animlock']==[0,0]and MF.f32(fighter.main,fighter.attr)==.25 and
               attributes['setup']==profile['proposed_setup']and attributes['hidden']==profile['proposed_hidden_controls_only'],
               'Actual own33/zero-lock/Size.25 seed required, no runtime control override')
        requests=(F.NEUTRAL/'main_reqlist.txt').read_text().splitlines();S.need(requests.pop()=='END OF REQ LIST','Exact ordered native dependency list')
        rom=L.LoaderRom(P.ROM);result['actual_format32_dependency']=L.literal_proof(rom)
        result['original_zero_lock_contract']=P.zero_lock_native_contract(rom)
        result['attributes']=attributes;result['seed_descriptor_only_no_GBI_or_fighter_qualification']=True
        lookup=F.PrimaryLookup(rom.data);rest=s['rest'];weighted=sorted(set(map(int,s['owners'])))
        S.need(S.sha(CONST/'native-Idle30.json')==CONST_SHA and
               S.sha(CONST/'actual-constant-Idle30-clouds.npz')==CONST_CLOUD_SHA,'Actual constant source30 anchor bytes changed')
        constant=S.read(CONST/'native-Idle30.json')
        S.need(constant['completed']and constant['pass_selected_world2']and constant['actual_point_queries']==2900 and
               constant['logical_source_frame']==30 and constant['encoded_probe_frame']==0,
               'Measured actual constant source30 anchor only, never a full-loop credit')
        timings=[]
        for scope,slot,selected in SCOPES:
            cpu=None;peer_cpu=None;active_cpu=None
            result['active_native_phase']=dict(scope=scope,slot=slot,phase='closed packet/seed preflight before cold constructors')
            info=encoding['clips'][slot];duration=120 if slot=='IDLE'else 96;loop=slot=='IDLE';offset=0 if loop else 481
            path=Path(info['path']);binary=path.read_bytes();old_info=proof['clips'][slot]
            original=(P.BASE/'animations'/(slot+'.bin')).read_bytes()
            S.need(S.sha(path)==info['sha256']and len(binary)==info['bytes']<=S.CAP and info['internal_head']==8 and
                   (info['source_logical_duration'],info['loop'],info['flags_input_not_adopted'])==(duration,loop,8),
                   'Exact new original-clock packet/cap/descriptor, no flag9 or clock4 substitution')
            array,domain=program_domain(binary,8,duration,loop)
            old_array,old_domain=program_domain(original,old_info['internal_head'],duration,loop)
            original_active={g for g,v in old_domain.items()if v};new_active={g for g,v in domain.items()if v}
            S.need(len(original_active)==(17 if loop else 16)and new_active==original_active|{26,31}and
                   [g for g,v in domain.items()if not v]==info['report']['preserved_otherNULL_games'],
                   'Actual original/new AObj program domains and true NULL entries changed')
            result['active_native_phase']=dict(scope=scope,slot=slot,phase='actual original-program peer cold install')
            clock0=time.perf_counter();peer_cpu,peer_pools,peer_anims,peer_entry=P.install(rom,fighter,requests,1,original,old_info['internal_head'],8)
            peer_install=time.perf_counter()-clock0
            active_cpu=peer_cpu;result['active_native_phase']=dict(scope=scope,slot=slot,phase='actual new original-clock cold install')
            clock0=time.perf_counter();cpu,pools,anims,entry=P.install(rom,fighter,requests,1,binary,8,8)
            install_seconds=time.perf_counter()-clock0;cpu.map(P.POINT,bytes(16))
            S.need(not any(pc in cpu.traps for pc in(PLAYER,0x800E766C,0x800EDF24,0x800ECDE4,0x800C7840,0x800C78B8,0x8000BFE8,0x8000BB04)),
                   'Native parser/player/matrix/trig/point/speed path may not be trapped')
            scope_record=dict(scope=scope,slot=slot,detail=1,original_peer_scalar_reference_only=True,
                new_cold_constructor_loader_firstplayer_seconds=install_seconds,original_peer_cold_seconds=peer_install,
                new_actual_entry=entry,original_peer_entry=peer_entry,actual_new_program_count=len(new_active),
                actual_original_program_count=len(original_active),expected_new_AObj_track_domains=domain,
                expected_original_peer_AObj_track_domains=old_domain,expected_new_AObjs=sum(map(len,domain.values())),
                expected_original_peer_AObjs=sum(map(len,old_domain.values())),ordinary_player_steps=0,ordinary_player_seconds=0.)
            result['scopes'].append(scope_record);save()
            expected_old=byte_references['original_'+slot+'_first'][:max(selected)+1]
            for quarter in range(max(selected)+1):
                tick=quarter/4
                if quarter:
                    start=time.perf_counter();active_cpu=peer_cpu
                    result['active_native_phase']=dict(scope=scope,slot=slot,tick=tick,phase='ordinary original-peer player')
                    peer_cpu.run(PLAYER,a0=C.O,limit=700000);active_cpu=cpu
                    result['active_native_phase']=dict(scope=scope,slot=slot,tick=tick,phase='ordinary new candidate player')
                    cpu.run(PLAYER,a0=C.O,limit=700000)
                    scope_record['ordinary_player_seconds']+=time.perf_counter()-start;scope_record['ordinary_player_steps']+=1
                active_cpu=peer_cpu;result['active_parser_original_peer']={}
                peer_state,peer_error=check_state(peer_cpu,peer_pools,peer_anims,peer_entry,old_domain,expected_old[quarter],tick,
                                                  observation=result['active_parser_original_peer'])
                active_cpu=cpu;result['active_parser_new_candidate']={}
                before,scalar_error=check_state(cpu,pools,anims,entry,domain,expected_all[offset+quarter],tick,peer_state,
                                                observation=result['active_parser_new_candidate'])
                result['active_parser_check']=dict(scope=scope,slot=slot,tick=tick,new_scalar_error=scalar_error,
                                                   peer_scalar_error=peer_error,actual_AObjs=len(anims.active))
                if quarter not in selected:continue
                row=dict(scope=scope,slot=slot,tick=tick,detail=1,actual_AObjs=len(anims.active),
                    actual_new_scalar_maximum=scalar_error,actual_original_peer_scalar_maximum=peer_error,
                    original_native_angular_scale_words_exact=True,true_NULL_rest_clock_AObj_state_exact=True,
                    before=before,actual_native_point_queries=0,timing={})
                result['rows'].append(row);save();pointers=L.pointers(cpu,pools)
                query_times={k:[]for k in('basis','packed','float_local')}
                def query(game,point,kind):
                    row['active_native_query']=dict(game=game,kind=kind,point=list(map(float,point)),
                                                    sequence=row['actual_native_point_queries'])
                    start=time.perf_counter();value=P.native_point(cpu,pointers[game],point);seconds=time.perf_counter()-start
                    query_times[kind].append(seconds);timings.append((len(result['rows'])-1,kind,game,seconds))
                    row['actual_native_point_queries']+=1;result['actual_point_queries']+=1
                    return value
                bases=[]
                for owner in weighted:
                    game=owner+4;origin=query(game,(0,0,0),'basis')
                    basis=np.column_stack([query(game,p,'basis')-origin for p in np.eye(3)])
                    bases.append(dict(owner=owner,game=game,origin=origin.tolist(),basis=basis.tolist()))
                after_bases=L.state(cpu,pools,anims);nodes=after_bases['graph']['nodes'];graph={str(g):r for g,r in nodes.items()}
                row['actual_bases31']=bases;row['actual_after_bases']=after_bases;save()
                G.topology_signature(graph);local={}
                for game,node in nodes.items():
                    if node['native_transform_mode']!=1:
                        row['first_cache_primary_mismatch']=dict(game=game,actual_mode=node['native_transform_mode'],actual_node=node)
                        save()
                    S.need(node['native_transform_mode']==1,'Actual queried matrix mode differs; no forced mode repair')
                    local[game]=F.local_from_snapshot(node)
                    primary=F.local_matrix(D.words(node['local_TRS_words']),lookup)
                    if not np.array_equal(local[game],primary):
                        row['first_cache_primary_mismatch']=dict(game=game,TRS_words=node['local_TRS_words'],
                            actual_local_words=F.bits(local[game].ravel()),primary_local_words=F.bits(primary.ravel()))
                        save()
                    S.need(np.array_equal(local[game],primary),
                           'Actual cached matrix/primary Float32-LUT divergence; preserve warm-update failure')
                for b in bases:
                    game=b['game'];origin=F.sequential_point(graph,local,game,(0,0,0))
                    basis=np.column_stack([F.sequential_point(graph,local,game,p)-origin for p in np.eye(3)])
                    S.need(np.array_equal(origin,b['origin'])and np.array_equal(basis,b['basis']),
                           'Actual31 owner bases fail exact primary sequential point semantics')
                clouds={};parity=0.
                for kind,points in(('packed',s['packed']),('float_local',s['floating'])):
                    cloud=[]
                    for vertex,(owner,point)in enumerate(zip(s['owners'],points)):
                        game=int(owner)+4;value=query(game,point,kind);predicted=F.sequential_point(graph,local,game,point)
                        parity=max(parity,float(np.abs(value-predicted).max()));cloud.append(value)
                        if vertex%256==0:row['active_point']=dict(kind=kind,vertex=vertex);save()
                    clouds[kind]=np.asarray(cloud)
                after=L.state(cpu,pools,anims)
                for game,node in before['graph']['nodes'].items():
                    S.need(all(after['graph']['nodes'][game][key]==node[key]for key in STATE_KEYS),
                           'Queries changed actual graph/TRS/program/AObjs/clock; no reset or cold reload allowed')
                S.need(row['actual_native_point_queries']==2900 and parity<=1e-4,
                       'All31bases+1388packed+1388float actual point calls and primary1e-4 required')
                target=truth[offset+quarter];metrics=D.metrics(clouds['packed'],clouds['float_local'],target,s['owners'],s['support'])
                if anchor is None:anchor={side:clouds['packed'][ids].copy()for side,ids in s['support'].items()}
                sole={side:float(np.abs(clouds['packed'][ids,1]-target[ids,1]).max())*.25 for side,ids in s['support'].items()}
                drift={side:float(np.linalg.norm(clouds['packed'][ids]-anchor[side],axis=1).max())*.25/
                       profile['world_units_per_source_unit']for side,ids in s['support'].items()}
                row.update(actual_metrics=metrics,source_sole_absolute_Y_world_delta=sole,
                    actual_ground_support_drift_source_units=drift,actual_point_primary_maximum=parity,
                    actual_bases31=bases,after=after,timing={k:timing(v)for k,v in query_times.items()})
                arrays[f'row{len(result["rows"])-1}_packed']=clouds['packed'];arrays[f'row{len(result["rows"])-1}_float_local']=clouds['float_local']
                arrays[f'row{len(result["rows"])-1}_source_truth']=target
                if scope=='sequential'and slot=='IDLE'and tick==30.:
                    constant_nodes=constant['actual_after_queries']['graph']['nodes']
                    row['measured_source30_constant_anchor']=dict(original_constant_native_sha256=CONST_SHA,
                        original_constant_cloud_sha256=CONST_CLOUD_SHA,logical_source_time=30.,old_encoded_time=0.,new_native_time=tick,
                        scalar_word_difference_games=[g for g in range(4,37)if nodes[g]['local_TRS_words']!=constant_nodes[str(g)]['local_TRS_words']],
                        independent_new_byte_vs_old_constant_scalar_maximum=float(np.abs(expected_all[offset+quarter]-
                            np.array([D.words(constant_nodes[str(g)]['local_TRS_words'])for g in range(4,37)])).max()))
                    with np.load(CONST/'actual-constant-Idle30-clouds.npz',allow_pickle=False)as old:
                        row['measured_source30_constant_anchor']['packed_cloud_maximum_world_difference']=float(np.linalg.norm(clouds['packed']-old['actual_packed'],axis=1).max())*.25
                        row['measured_source30_constant_anchor']['float_cloud_maximum_world_difference']=float(np.linalg.norm(clouds['float_local']-old['actual_float_local'],axis=1).max())*.25
                save()
                S.need(metrics['predicted_row_world2_only']and metrics['body_floor_world']>=-.02 and
                       max(sole.values())<=2. and max(drift.values())<=2e-5,
                       'Actual new native prefix violates unchanged world2/floor/sole/source-support bound')
            scope_record['completed']=True;save()
        S.need(len(result['rows'])==9 and result['actual_point_queries']==26100,
               'Exact nine full native rows/26100 calls required; no cold rows substitute sequential scope')
        np.savez_compressed(a.output/'prefix-clouds.npz',**arrays)
        np.savez_compressed(a.output/'query-timings.npz',row=np.array([v[0]for v in timings],int),
            kind=np.array([v[1]for v in timings]),game=np.array([v[2]for v in timings],int),seconds=np.array([v[3]for v in timings]))
        F.frozen(ready)
        result.update(completed=True,pass_prefix_only=True,seconds=time.perf_counter()-started,
            source_Main_profile_grid_old_packets_unchanged=True,
            actual_encoding_sha256=ENC_SHA,actual_encoding_root_review_sha256=REVIEW_SHA,
            actual_cloud_sha256=S.sha(a.output/'prefix-clouds.npz'),actual_query_timing_sha256=S.sha(a.output/'query-timings.npz'),
            helper_sha256=S.sha(__file__),physical_old_source_and_full866_native_and_END_return_GBI_File_GPU_still_pending=True,
            timing_is_fixture_runtime_not_N64_performance=True)
        save()
    except BaseException as primary:
        actual=getattr(primary,'actual_constructor_cpu',None)or active_cpu or cpu
        if actual is not None:
            result['fault_context']=getattr(primary,'actual_pre_restore_fault_context',None)or getattr(actual,'actual_fault_context',None)or fault_context(actual,'original-clock native prefix before any cleanup')
        result['exception']=traceback.format_exc();result['seconds']=time.perf_counter()-started
        try:save();(a.output/'exception.txt').write_text(result['exception'],encoding='utf-8')
        except BaseException:primary.add_note('Secondary prefix logging failure: '+traceback.format_exc())
        raise


if __name__=='__main__':main()
