"""Held new-stream endpoint/all-point resource prefix with unchanged native observer."""
import argparse,hashlib,os,sys,time,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import probe_original_clock_native_prefix_f32_v2 as N
from scripts.trex import byte_scalar_f32_v1 as B
from scripts.trex import actual_byte_reference_contract_v1 as REF
from scripts.trex import probe_native_finite_end_angles_v1 as E
from scripts.trex.source_return_observer_v1 import SourceReturnObserver
S,P,F,L,C,D=N.S,N.P,N.F,N.L,N.C,N.D
BASE_CPU=C.ConstructorMips
PREFIX=ROOT/'artifacts/trex/original-clock-native-prefix-f32-v2/native-prefix.json'
PREFIX_SHA='ab19b03e0784425c6b5309c274ca4043476246a0fc4890a4a2eb58e3fb83a85a'
TRIG=(0x800C7840,0x800C793C)
SELECTED=(0,383,384,385)
OBSERVATIONS=10
QUERIES=15180
TRIG_WORDS={0x800C784C:0x46046182,0x800C7850:0x4600320D,0x800C7854:0x44024000,
    0x800C785C:0x30420FFF,0x800C7864:0x304F0400,0x800C786C:0x304B0800,
    0x800C78C8:0x46046180,0x800C78D0:0x46083282,0x800C78D4:0x4600540D,
    0x800C78D8:0x44028000,0x800C78E0:0x30420FFF,0x800C78F0:0x304B0800}


EndpointMips=E.EndpointMips


state_check=E.state_check


def point_selection(s,byte,lookup):
    """Select three largest predicted endpoint displacements per actual rotor."""
    native=S.read(PREFIX);graph={str(k):v for k,v in native['rows'][1]['after']['graph']['nodes'].items()}
    v=byte['candidate_FIVE_GUN_first'];clouds=[]
    for channels in(v[0],v[384]):
        matrices={0:F.local_matrix(D.words(graph['0']['local_TRS_words']),lookup),
            **{g:F.local_matrix(channels[g-4],lookup)for g in range(4,37)}}
        clouds.append(F.G.cloud(graph,matrices,s['owners'],s['packed']))
    error=np.linalg.norm(clouds[1]-clouds[0],axis=1);selected=[]
    for owner in(15,17):
        choices=np.flatnonzero(s['owners']==owner)
        S.need(len(choices)>=3,'Three measured source positions per actual rotor owner required')
        selected+=sorted(map(int,choices),key=lambda i:(-float(error[i]),i))[:3]
    S.need(len(set(selected))==6,'Six distinct actual rotor vertices, no replacement geometry')
    return selected,dict(selection='Three greatest PRIMARY-predicted fixed-grid return displacements per original rotor15/17; not native worst-point or wholebody coverage',
        source_vertices=selected,predicted_return_world=[float(error[i])*.25 for i in selected])


def observe(cpu,pools,anims,state,role,slot,q,s,lookup,selected,result,arrays,timing_records):
    before=state;pointers=L.pointers(cpu,pools);row=dict(role=role,slot=slot,requested_tick=q/4,actual_native_point_queries=0,
        before=before,actual_bases31=[],points=[],timing={});result['rows'].append(row)
    def query(game,point,kind):
        row['active_native_query']=dict(game=game,point=list(map(float,point)),kind=kind)
        result['active_phase']=dict(role=role,slot=slot,tick=q/4,phase='actual native '+kind,game=game)
        cpu.end_label=dict(role=role,slot=slot,tick=q/4,game=game,kind=kind,trace=game in(19,21)and kind=='basis-origin')
        started=time.perf_counter();value=P.native_point(cpu,pointers[game],point)
        seconds=time.perf_counter()-started;row['timing'][kind]=row['timing'].get(kind,0.)+seconds
        timing_records.append((len(result['rows'])-1,role,kind,game,seconds))
        row['actual_native_point_queries']+=1;result['actual_point_queries']+=1;return value
    weighted=sorted(set(map(int,s['owners'])))
    for owner in weighted:
        game=owner+4;origin=query(game,(0,0,0),'basis-origin')
        basis=np.column_stack([query(game,p,'basis-unit')-origin for p in np.eye(3)])
        row['actual_bases31'].append(dict(owner=owner,game=game,origin=origin.tolist(),basis=basis.tolist()))
    after_bases=L.state(cpu,pools,anims);nodes=after_bases['graph']['nodes'];graph={str(g):v for g,v in nodes.items()}
    N.G.topology_signature(graph);local={g:F.local_from_snapshot(v)for g,v in nodes.items()}
    mismatches=[]
    for game,node in nodes.items():
        primary=F.local_matrix(D.words(node['local_TRS_words']),lookup)
        word_differences=np.argwhere(np.asarray(local[game],np.float32).view(np.uint32)!=np.asarray(primary,np.float32).view(np.uint32))
        if node['native_transform_mode']!=1 or len(word_differences):
            mismatches.append(dict(game=game,actual_mode=node['native_transform_mode'],TRS_words=node['local_TRS_words'],
                actual_matrix_words=node['native_local_matrix_words'],primary_matrix=primary.tolist(),
                different_affine_matrix_words=word_differences.tolist(),maximum_component=float(np.abs(local[game]-primary).max())))
    basis_gap=0.
    for b in row['actual_bases31']:
        game=b['game'];origin=F.sequential_point(graph,local,game,(0,0,0))
        basis=np.column_stack([F.sequential_point(graph,local,game,p)-origin for p in np.eye(3)])
        basis_gap=max(basis_gap,float(np.abs(origin-b['origin']).max()),float(np.abs(basis-b['basis']).max()))
    source_q=q if slot=='IDLE'else min(q,384)
    sample=(0 if slot=='IDLE'else 481)+source_q;target=s['source_truth'][sample]
    row['source_reference_tick']=source_q/4
    row['post_END_uses_existing_terminal_source_reference_not_new_source_evaluation']=slot=='FIVE_GUN'and q>384
    points={};point_parity=0.
    for vertex in selected:
        owner=int(s['owners'][vertex]);game=owner+4;pair={}
        for kind,points_set in(('packed',s['packed']),('float_local',s['floating'])):
            actual=query(game,points_set[vertex],kind);prediction=F.sequential_point(graph,local,game,points_set[vertex])
            point_parity=max(point_parity,float(np.abs(actual-prediction).max()));pair[kind]=actual
        total=float(np.linalg.norm(pair['packed']-target[vertex]))*.25;motion=float(np.linalg.norm(pair['float_local']-target[vertex]))*.25
        row['points'].append(dict(vertex=vertex,owner=owner,game=game,packed_local=s['packed'][vertex].tolist(),float_local=s['floating'][vertex].tolist(),
            actual_packed=pair['packed'].tolist(),actual_float_local=pair['float_local'].tolist(),source_truth_model=target[vertex].tolist(),
            selected_TOTAL_world=total,selected_motion_world=motion,unchanged_world2_comparison_only=max(total,motion)<=2.))
        points[vertex]=pair
    after=L.state(cpu,pools,anims)
    for game,node in before['graph']['nodes'].items():
        S.need(all(after['graph']['nodes'][game][k]==node[k]for k in N.STATE_KEYS),
            'Actual point calls may not mutate graph/TRS/scalar/AObj/clock; never restore/reset them')
    S.need(row['actual_native_point_queries']==124+2*len(selected),'All31 bases plus every declared packed/float position each actual observation')
    row.update(after_bases=after_bases,after=after,actual_cached_matrix_primary_mismatches=mismatches,
        actual_basis_vs_cached_primary_maximum=basis_gap,actual_selected_point_primary_maximum=point_parity,
        original_primary1e_minus4_comparison=bool(max(point_parity,basis_gap)<=1e-4),whole_motion_geometry_floor_or_fighter_accepted=False)
    key=role+'_'+slot+'_'+str(q);arrays[key+'_packed']=np.asarray([points[v]['packed']for v in selected]);arrays[key+'_float_local']=np.asarray([points[v]['float_local']for v in selected])
    cpu.end_label={};return row


def actual_normalized_candidate(ready):
    S.need(ready['actual_normalized_candidate_sha256']is not None and ready['actual_normalized_root_review_sha256']is not None,
        'Held for actual new V2 candidate/full866 and its scoped root review')
    path=ROOT/ready['actual_normalized_candidate_path'];root_path=ROOT/ready['actual_normalized_root_review_path']
    proof,review=S.read(path),S.read(root_path)
    S.need(S.sha(path)==ready['actual_normalized_candidate_sha256']and S.sha(root_path)==ready['actual_normalized_root_review_sha256']and
        all(review[k]==v for k,v in ready['required_normalized_root_fields'].items()),'Actual normalized candidate scope, never future proof')
    S.need(proof['schema']=='trex-source-to-track-boundary-phase-representation-study-v3'and proof['completed']and
        proof['pass_offline866_and_boundaries']and len(proof['rows'])==866 and not proof['failed_rows']and
        proof['all33x9_initial_words_exact']and proof['all33_quiet_end_primary_matrices_BITEXACT']and
        proof['two_original_source_reexports_and_two_new_exports_deterministic']and proof['unchanged_X_measure_math_and_predicates']and
        proof['maximum_TOTAL']<=2. and proof['maximum_motion']<=2. and proof['minimum_floor']>=-.02 and
        proof['actual_original_Blender_source_producer_sha256']=='949052d23c939e75587529ca0f00fd953ada4c7aa6ac39f889e68b930c415d21',
        'Complete current source/RAW/all-local-boundary/full866 proof required')
    archive=path.with_name('candidate-byte-reference.npz')
    S.need(S.sha(archive)==proof['reference_archive_sha256'],'Actual generated-byte reference archive')
    with np.load(archive,allow_pickle=False)as z:references={k:z[k].copy()for k in z.files}
    for slot,count in(('IDLE',961),('FIVE_GUN',401)):
        clip=proof['clips'][slot];packet=Path(clip['path'])
        S.need(S.sha(packet)==clip['sha256']and len(packet.read_bytes())==clip['bytes']<=S.CAP and
            clip['logical_duration']==(120 if slot=='IDLE'else 96)and clip['loop']==(slot=='IDLE')and clip['flags_not_adopted']==8 and
            references[slot].shape==(count,33,9)and references[slot].dtype==np.float32,
            'Actual complete new packet/period/flags/reference, no earlier packet reuse')
    return proof,references


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    ready=S.read(a.readiness);F.frozen(ready)
    S.need(all(S.sha(v['path'])==v['sha256']for v in ready['historical_parent_helper_archives'].values()),
        'Preserve every historical72 helper archive; never rebase the accepted old prefix')
    S.need(ready['stable_current_MIPS_context_confirmed_by_root']is True,'Held for coordinator-confirmed stable current MIPS context')
    S.need(ready['actual_nine_row_root_review_sha256']is not None,'Held for actual nine-row root review literal')
    root_path=ROOT/ready['actual_nine_row_root_review_path'];review=S.read(root_path)
    S.need(S.sha(PREFIX)==PREFIX_SHA and S.sha(root_path)==ready['actual_nine_row_root_review_sha256']and
        review['actual_native_prefix_sha256']==PREFIX_SHA and review['all9_rows_26100_genuine_queries']and review['scalar_and_primary_maximum']==0 and
        review['accepted_for_bounded_native_endpoint_diagnosis_only']and not review['full866_native_and_END_return_File_GPU_accepted'],
        'Actual bounded nine-row scope only; no borrowed endpoint/full-cycle pass')
    output=a.output.resolve();S.need(output.is_relative_to(ROOT/'artifacts/trex')and not output.exists(),'Fresh isolated diagnostic output only');output.mkdir(parents=True)
    result=dict(schema='trex-normalized-native-endpoint-whole-geometry-prefix-v2',diagnostic_completed=False,rows=[],intermediate=[],cold_entries=[],
        actual_point_queries=0,ordinary_updates=0,source_or_packet_or_Main_or_flags_or_clock_changed=False,
        native_END_callback_lifecycle_return_full866_File_or_GPU_accepted=False,source_2e_minus5_return_repaired=None,full866_native_budget=None)
    cpu=None;arrays={};traces=[];timing_records=[];started=time.perf_counter()
    def save():S.write(output/'native-end-angles.json',result)
    try:
        byte=REF.closed_reference();normalized,new_reference=actual_normalized_candidate(ready)
        s=F.subject(ready);profile=s['profile'];proof=s['proof']
        prefix=S.read(PREFIX);S.need(prefix['completed']and prefix['pass_prefix_only']and len(prefix['rows'])==9 and prefix['actual_point_queries']==26100,'Actual fresh nine-row subject')
        neutral=S.read(F.NEUTRAL/'native33-neutral-smoke.json');seed=neutral['descriptor_only_seed']
        fighter=N.MF.load(F.NEUTRAL/'main.bin',F.NEUTRAL/'character.bin',*seed['main_heads'],seed['character_head'])
        attributes=N.JAT.joint_attrs(fighter)
        S.need(S.sha(F.NEUTRAL/'main.bin')==seed['main_sha256']and S.sha(F.NEUTRAL/'character.bin')==seed['character_sha256']and
            attributes['joints']==33 and attributes['animlock']==[0,0]and N.MF.f32(fighter.main,fighter.attr)==.25 and
            attributes['setup']==profile['proposed_setup']and attributes['hidden']==profile['proposed_hidden_controls_only'],
            'Exact own33 actual Main8 zero-lock seed, no mode/flag overrides')
        requests=(F.NEUTRAL/'main_reqlist.txt').read_text(encoding='utf-8').splitlines();S.need(requests.pop()=='END OF REQ LIST','Exact ordered58 seed requests')
        rom=L.LoaderRom(P.ROM);result['format32_dependency']=L.literal_proof(rom);result['zero_lock_native_contract']=P.zero_lock_native_contract(rom)
        S.need(all(rom.word(pc)==v for pc,v in TRIG_WORDS.items()),'Exact native Sin/Cos Float32 MUL/ADD/TRUNC/MFC1/mask words')
        result['actual_trig_conversion_words']={hex(pc):hex(v)for pc,v in TRIG_WORDS.items()}
        lookup=F.PrimaryLookup(rom.data)
        with np.load(P.BASE/'source-native33-quarters.npz',allow_pickle=False)as z:source=z['source_world'].copy()
        s['source_truth']=(np.concatenate([source,np.ones((866,1388,1))],axis=2)@np.asarray(profile['reference_authoring_to_model']).T)[:,:,:3]
        chosen,selection=point_selection(s,byte,lookup);result['point_selection']=selection
        encoding=S.read(N.ENC/'original-clock-encoded866.json');result['source_Main_attributes']=attributes
        for role in('baseline','normalized'):
            for slot in('IDLE','FIVE_GUN'):
                original=proof['clips'][slot];duration=120 if slot=='IDLE'else 96
                info=encoding['clips'][slot]if role=='baseline'else normalized['clips'][slot];path=Path(info['path'])
                S.need(S.sha(path)==info['sha256'],'Exact unchanged actual selected packet')
                binary=path.read_bytes();head=info['internal_head'];array,domain=N.program_domain(binary,head,duration,slot=='IDLE')
                baseline_packet=Path(encoding['clips'][slot]['path']).read_bytes()
                baseline_array,baseline_domain=N.program_domain(baseline_packet,encoding['clips'][slot]['internal_head'],duration,slot=='IDLE')
                S.need(domain==baseline_domain and [p is None for p in array]==[p is None for p in baseline_array],
                    'Exact original current AObj track domains/NULLs, no new actor program')
                count=1 if slot=='IDLE'else 386;reference,programs,ends=B.clip(binary,head,s['rest'],count)
                expected=byte['candidate_'+slot+'_second_cycle_or_finite_hold']if role=='baseline'else new_reference[slot]
                S.need(np.array_equal(reference.view(np.uint32),expected[:count].view(np.uint32)),
                    'Complete byte-driven reference words exact, no native output oracle')
                if slot=='FIVE_GUN':S.need(set(ends.values())=={384},'Actual original96 END quarter; no invented event callback')
                result['active_phase']=dict(role=role,slot=slot,phase='cold native constructor/loader/first player');save();clock=time.perf_counter()
                factory=P.C.ConstructorMips
                try:P.C.ConstructorMips=EndpointMips;cpu,pools,anims,entry=P.install(rom,fighter,requests,1,binary,head,8)
                finally:P.C.ConstructorMips=factory
                cold=time.perf_counter()-clock;cpu.map(P.POINT,bytes(16))
                S.need(type(cpu)is EndpointMips and not any(pc in cpu.traps for pc in(N.PLAYER,0x800E766C,0x8000BFE8,0x8000CCBC,0x800EDF24,0x800C7840,0x800C78B8,0x8000BB04)),
                    'Actual native parser/player/point/matrix/trig cannot be trapped')
                result['cold_entries'].append(dict(role=role,slot=slot,cold_seconds=cold,entry=entry,actual_programs=len(programs),actual_AObjs=len(anims.active)))
                for q in range(count):
                    result['active_phase']=dict(role=role,slot=slot,tick=q/4,phase='ordinary native player'if q else'loaded first state')
                    if q:
                        clock=time.perf_counter();cpu.run(N.PLAYER,a0=C.O,limit=700000);result['ordinary_updates']+=1
                        result.setdefault('ordinary_update_seconds',[]).append(time.perf_counter()-clock)
                    state,check=state_check(cpu,pools,anims,entry,domain,reference,programs,q)
                    result['intermediate'].append(dict(role=role,slot=slot,requested_tick=q/4,**check))
                    result['active_state_check']=dict(role=role,slot=slot,tick=q/4,actual=state,independent_byte_check=check)
                    S.need(check['all_scalar_AObj_cursor_clock_words_exact']and check['original1e_minus4_comparison'],
                        'Every ordinary quarter must match complete independent scalar/AObj/cursor/clock words')
                    if slot=='IDLE'or q in SELECTED:
                        indices=chosen if role=='baseline'else list(range(1388))
                        row=observe(cpu,pools,anims,state,role,slot,q,s,lookup,indices,result,arrays,timing_records);row['scalar_AObj_state']=check
                        S.need(check['all_scalar_AObj_cursor_clock_words_exact']and not row['actual_cached_matrix_primary_mismatches']and
                            row['original_primary1e_minus4_comparison'],'New native exact byte state/cache/primary path must remain strict')
                        if role=='normalized':
                            cloud={kind:np.asarray([p['actual_'+kind]for p in row['points']])for kind in('packed','float_local')}
                            source_q=0 if slot=='IDLE'else min(q,384);target=s['source_truth'][(0 if slot=='IDLE'else 481)+source_q]
                            metrics=D.metrics(cloud['packed'],cloud['float_local'],target,s['owners'],s['support'])
                            if slot=='IDLE':normalized_anchor={side:cloud['packed'][ids].copy()for side,ids in s['support'].items()}
                            sole={side:float(np.abs(cloud['packed'][ids,1]-target[ids,1]).max())*.25 for side,ids in s['support'].items()}
                            drift={side:float(np.linalg.norm(cloud['packed'][ids]-normalized_anchor[side],axis=1).max())*.25/profile['world_units_per_source_unit']for side,ids in s['support'].items()}
                            row.update(actual_full1388_metrics=metrics,source_sole_absolute_Y_world_delta=sole,source_support_drift_source_units=drift,
                                full1388_packed_and_float_actual_points=True)
                            S.need(metrics['predicted_row_world2_only']and metrics['body_floor_world']>=-.02 and
                                max(sole.values())<=2. and max(drift.values())<=2e-5,'Actual full1388 prefix violates unchanged geometry/floor/sole/support')
                        save()
                traces.extend(cpu.end_trace);cpu.end_label={};save()
        S.need(len(result['rows'])==OBSERVATIONS and result['actual_point_queries']==QUERIES and result['ordinary_updates']==770,
            'Exact ten observations/15180 genuine queries, including five whole1388 new rows and two natural385-update streams')
        source_author=S.read(ROOT/'artifacts/trex/source-motion-v3/authoring.json')
        rig=source_author['preserved_assets']['rigs']['TrexAuthoringRig43']
        typed=SourceReturnObserver(profile['joints'],np.asarray(profile['candidate_authoring_to_model']),np.asarray(rig['world']),
            {n:np.asarray(b['matrix'])for n,b in rig['bones'].items()})
        def source_frame_bases(nodes):
            return np.asarray([h@typed.rest_inverse[i]@F.local_from_snapshot(nodes[i+4])@hi
                for i,(h,hi)in enumerate(typed.transforms)])
        returns=[]
        for role in('baseline','normalized'):
            initial=next(x for x in result['rows']if x['role']==role and x['slot']=='FIVE_GUN'and x['requested_tick']==0)
            idle=next(x for x in result['rows']if x['role']==role and x['slot']=='IDLE')
            for tick in(95.75,96.,96.25):
                row=next(x for x in result['rows']if x['role']==role and x['slot']=='FIVE_GUN'and x['requested_tick']==tick)
                for anchor,label in((initial,'FIVE0'),(idle,'Idle0')):
                    before=anchor['after_bases']['graph']['nodes'];after=row['after_bases']['graph']['nodes']
                    diffs={g:max(abs(a-b)for a,b in zip(F.local_from_snapshot(after[g]).ravel(),F.local_from_snapshot(before[g]).ravel()))for g in after}
                    source_gap=max(float(np.linalg.norm(np.asarray(a['actual_packed'])-b['actual_packed']))for a,b in zip(row['points'],anchor['points']))*.25/profile['world_units_per_source_unit']
                    basis_delta=np.abs(source_frame_bases(after)-source_frame_bases(before))
                    rotation=float(basis_delta[:,:3,:3].max());translation=float(basis_delta[:,:3,3].max())
                    returns.append(dict(role=role,tick=tick,anchor=label,all34_actual_local_matrix_maximum=max(diffs.values()),
                        all_changed_matrix_games=[g for g,v in diffs.items()if v],selected_surface_return_source_units=source_gap,
                        own33_local_source_basis_rotation_scale_dimensionless=rotation,own33_local_source_basis_translation_source_units=translation,
                        unchanged2e_minus5_typed_return_comparison_only=max(rotation,translation,source_gap)<=2e-5,
                        raw_native_matrix_maximum_not_compared_to_source_unit_threshold=True,original43_source_return_remains_separate=True,
                        actual_native_scalar_and_point_observations_only_not_natural_END_lifecycle=True))
        normalized_idle=next(x for x in result['rows']if x['role']=='normalized'and x['slot']=='IDLE')
        common=normalized_idle['after_bases']['graph']['nodes'];common_points=np.asarray([p['actual_packed']for p in normalized_idle['points']])
        for row in result['rows']:
            if row['role']!='normalized'or row['slot']!='FIVE_GUN':continue
            nodes=row['after_bases']['graph']['nodes']
            S.need(all(nodes[g]['native_local_matrix_words']==common[g]['native_local_matrix_words']for g in nodes),
                'All34 actual cached matrix words must meet the actual Idle0 boundary, not a six-point comparison')
            S.need(np.array_equal(np.asarray([p['actual_packed']for p in row['points']]),common_points),
                'All1388 actual packed points must return to the same actual Idle0 surface')
            S.need(np.array_equal(np.asarray([p['actual_float_local']for p in row['points']]),
                np.asarray([p['actual_float_local']for p in normalized_idle['points']])),
                'All1388 actual float-local points must meet the actual Idle0 surface')
            if row['requested_tick']==0:
                S.need(all(nodes[g]['local_TRS_words']==common[g]['local_TRS_words']for g in nodes),
                    'All actual34 local TRS word vectors must match at both cold starts')
        S.need(all(x['unchanged2e_minus5_typed_return_comparison_only']for x in returns if x['role']=='normalized'),
            'Every actual normalized source-frame local return keeps original2e-5 units')
        result['all_actual34_matrix_and1388_surface_crossclip_and_quiet_joins_exact']=True
        result['actual_return_diagnostics']=returns
        np.savez_compressed(output/'query-timings.npz',row=np.asarray([p[0]for p in timing_records]),role=np.asarray([p[1]for p in timing_records]),kind=np.asarray([p[2]for p in timing_records]),game=np.asarray([p[3]for p in timing_records]),seconds=np.asarray([p[4]for p in timing_records]))
        S.write(output/'native-trig-instructions.json',dict(schema='trex-read-only-actual-native-SinCos-conversion-trace-v1',steps=traces,
            only_when_real_point_query_executes_callee=True,zero_steps_on_cache_hit_is_not_invented_conversion=True))
        np.savez_compressed(output/'selected-endpoint-points.npz',**arrays)
        F.frozen(ready);result.update(diagnostic_completed=True,pass_new_stream_resource_geometry_prefix_only=True,seconds=time.perf_counter()-started,
            actual_nine_row_prefix_sha256=PREFIX_SHA,actual_nine_row_root_sha256=ready['actual_nine_row_root_review_sha256'],
            actual_normalized_candidate_sha256=ready['actual_normalized_candidate_sha256'],actual_normalized_root_sha256=ready['actual_normalized_root_review_sha256'],
            actual_query_timing_sha256=S.sha(output/'query-timings.npz'),five_new_full1388_rows=5,baseline_observations_not_new_packet_credit=True,
            helper_sha256=S.sha(__file__),actual_trig_trace_sha256=S.sha(output/'native-trig-instructions.json'),
            actual_point_archive_sha256=S.sha(output/'selected-endpoint-points.npz'),
            all_source_packet_Main_flags8_descriptor8_120_96_clocks_unchanged=True,
            no_body_reload_cache_reset_AObj_head_restore_or_pose_injection_between_updates=True)
        save()
    except BaseException as primary:
        actual=getattr(primary,'actual_constructor_cpu',None)or cpu
        if actual is not None:
            result['fault_context']=getattr(primary,'actual_pre_restore_fault_context',None)or getattr(actual,'actual_fault_context',None)or N.fault_context(actual,'Endpoint before cleanup/restore')
            result['partial_native_trig_trace']=getattr(actual,'end_trace',[])
        result['exception']=traceback.format_exc();result['seconds']=time.perf_counter()-started
        try:save()
        except BaseException:primary.add_note('Secondary diagnostic save error: '+traceback.format_exc())
        raise

if __name__=='__main__':main()
