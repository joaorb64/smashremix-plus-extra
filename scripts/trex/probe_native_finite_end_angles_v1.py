"""Actual sequential finite END/angle/cache diagnostic, never a packet repair."""
import argparse,hashlib,os,sys,time,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import probe_original_clock_native_prefix_f32_v2 as N
from scripts.trex import byte_scalar_f32_v1 as B
from scripts.trex import actual_byte_reference_contract_v1 as REF
from scripts.trex.source_return_observer_v1 import SourceReturnObserver
S,P,F,L,C,D=N.S,N.P,N.F,N.L,N.C,N.D
BASE_CPU=C.ConstructorMips
PREFIX=ROOT/'artifacts/trex/original-clock-native-prefix-f32-v2/native-prefix.json'
PREFIX_SHA='ab19b03e0784425c6b5309c274ca4043476246a0fc4890a4a2eb58e3fb83a85a'
TRIG=(0x800C7840,0x800C793C)
SELECTED=(0,383,384,385)
OBSERVATIONS=10
QUERIES=1360
TRIG_WORDS={0x800C784C:0x46046182,0x800C7850:0x4600320D,0x800C7854:0x44024000,
    0x800C785C:0x30420FFF,0x800C7864:0x304F0400,0x800C786C:0x304B0800,
    0x800C78C8:0x46046180,0x800C78D0:0x46083282,0x800C78D4:0x4600540D,
    0x800C78D8:0x44028000,0x800C78E0:0x30420FFF,0x800C78F0:0x304B0800}


class EndpointMips(BASE_CPU):
    """Read-only trace of actual native arithmetic; all results stay inherited."""
    def __init__(self,*a,**k):
        self.end_label={};self.end_trace=[];self.end_inside_ordinary=0
        super().__init__(*a,**k)
    def read(self,address,size=4,*,instruction=False):
        result=super().read(address,size,instruction=instruction)
        if instruction and not self.end_inside_ordinary and self.end_label.get('trace')and TRIG[0]<=address<TRIG[1]:
            op=result>>26
            control=op in(2,3,4,5,6,7,20,21,22,23)or(op==0 and result&63 in(8,9))or(op==17 and result>>21&31==8)
            if control:self.end_trace.append(dict(label=dict(self.end_label),pc=hex(address),word=hex(result),kind='actual_control_fetch',
                R_words=list(self.r),FPR_words=list(self.f),condition=self.condition))
        return result
    def ordinary(self,pc):
        trace=self.end_label.get('trace')and TRIG[0]<=pc<TRIG[1]
        before=(self.r.copy(),self.f.copy(),self.condition)if trace else None
        self.end_inside_ordinary+=1
        try:answer=super().ordinary(pc)
        finally:self.end_inside_ordinary-=1
        if trace:
            self.end_trace.append(dict(label=dict(self.end_label),pc=hex(pc),word=hex(self.rom.word(pc)),kind='actual_ordinary_instruction',
                R_words_before=before[0],FPR_words_before=before[1],condition_before=before[2],
                R_words_after=list(self.r),FPR_words_after=list(self.f),condition_after=self.condition))
            S.need(len(self.end_trace)<=50000,'Bounded native trig observation, no hidden unbounded trace')
        return answer
    def run(self,*a,**k):
        try:return super().run(*a,**k)
        except BaseException:
            if not hasattr(self,'actual_fault_context'):self.actual_fault_context=N.fault_context(self,'Finite endpoint diagnostic BEFORE any caller restore')
            raise


def state_check(cpu,pools,anims,entry,domain,values,programs,q):
    """Exact independent byte state, including its real END clock instead of q."""
    state=L.state(cpu,pools,anims);nodes=state['graph']['nodes']
    S.need(set(nodes)=={0}|set(range(4,37))and state['graph']['motion_flags']==8,'Actual own33+TopN/flags8 graph only')
    actual=np.asarray([D.words(nodes[g]['local_TRS_words'])for g in range(4,37)],np.float32)
    different=np.argwhere(actual.view(np.uint32)!=values[q].view(np.uint32));mismatches=[]
    ps=L.pointers(cpu,pools)
    for game,node in nodes.items():
        wanted=domain.get(game,[])
        S.need([a['track']for a in node['AObjs']]==wanted,'Actual AObj domain/ownership may not change during a finite resource')
        if wanted:
            expected=programs[game][q]
            aobj={a['track']:dict(kind=a['kind'],words=a['words'])for a in node['AObjs']}
            predicted={t:dict(kind=a['kind'],words=a['words'])for t,a in expected['tracks'].items()}
            fields={'AObjs':(aobj,predicted),'wait_word':(node['wait_word'],expected['wait_word']),
                'frame_word':(node['frame_word'],expected['frame_word']),'script_cursor':(node['script_cursor'],expected['cursor'])}
            for field,(observed,prediction)in fields.items():
                if observed!=prediction:mismatches.append(dict(game=game,field=field,actual=observed,expected=prediction))
            if not expected['ended']:S.need(node['is_have_anim']==1,'Preserve ordinary pre-END active FTParts guard')
            S.need(cpu.read(ps[game]+0x78)==0x3E800000,'Actual quarter speed must remain .25')
        else:
            loaded=entry['loaded_before_first_player']['graph']['nodes'][game]
            S.need(node['local_TRS_words']==loaded['local_TRS_words']and node['frame_word']==loaded['frame_word']and
                node['script_cursor']==0 and node['wait_word']==L.Original.NULL_ANIMATION and node['AObjs']==[]and
                node['is_have_anim']==loaded['is_have_anim']==0,'True NULL descriptor rest/inactive/native clock preserved, no forced clear')
    S.need(len(anims.active)==sum(map(len,domain.values())),'Actual native AObj pool ownership/list counts')
    return state,dict(maximum_scalar_difference=float(np.abs(actual.astype(float)-values[q].astype(float)).max()),
        original1e_minus4_comparison=bool(float(np.abs(actual.astype(float)-values[q].astype(float)).max())<=1e-4),
        different_scalar_words=len(different),first_different_scalar=None if not len(different)else different[0].tolist(),
        byte_state_mismatches=mismatches,all_scalar_AObj_cursor_clock_words_exact=not len(different)and not mismatches,
        expected_ended_programs=sum(p[q]['ended']for p in programs.values()),actual_GObj_frame_word=state['GObj_frame_word'])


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


def observe(cpu,pools,anims,state,role,slot,q,s,lookup,selected,result,arrays):
    before=state;pointers=L.pointers(cpu,pools);row=dict(role=role,slot=slot,requested_tick=q/4,actual_native_point_queries=0,
        before=before,actual_bases31=[],points=[],timing={});result['rows'].append(row)
    def query(game,point,kind):
        row['active_native_query']=dict(game=game,point=list(map(float,point)),kind=kind)
        result['active_phase']=dict(role=role,slot=slot,tick=q/4,phase='actual native '+kind,game=game)
        cpu.end_label=dict(role=role,slot=slot,tick=q/4,game=game,kind=kind,trace=game in(19,21)and kind=='basis-origin')
        started=time.perf_counter();value=P.native_point(cpu,pointers[game],point)
        row['timing'][kind]=row['timing'].get(kind,0.)+time.perf_counter()-started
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
    S.need(row['actual_native_point_queries']==136,'All31 bases plus six packed/float positions each actual observation')
    row.update(after_bases=after_bases,after=after,actual_cached_matrix_primary_mismatches=mismatches,
        actual_basis_vs_cached_primary_maximum=basis_gap,actual_selected_point_primary_maximum=point_parity,
        original_primary1e_minus4_comparison=bool(max(point_parity,basis_gap)<=1e-4),whole_mesh_geometry_or_floor_accepted=False)
    key=role+'_'+slot+'_'+str(q);arrays[key+'_packed']=np.asarray([points[v]['packed']for v in selected]);arrays[key+'_float_local']=np.asarray([points[v]['float_local']for v in selected])
    cpu.end_label={};return row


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
    result=dict(schema='trex-actual-native-sequential-finite-end-angle-diagnostic-v1',diagnostic_completed=False,rows=[],intermediate=[],cold_entries=[],
        actual_point_queries=0,ordinary_updates=0,source_or_packet_or_Main_or_flags_or_clock_changed=False,
        native_END_callback_lifecycle_return_full866_File_or_GPU_accepted=False,source_2e_minus5_return_repaired=None,full866_native_budget=None)
    cpu=None;arrays={};traces=[];started=time.perf_counter()
    def save():S.write(output/'native-end-angles.json',result)
    try:
        byte=REF.closed_reference();s=F.subject(ready);profile=s['profile'];proof=s['proof']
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
        for role in('original','candidate'):
            for slot in('IDLE','FIVE_GUN'):
                original=proof['clips'][slot];duration=120 if slot=='IDLE'else 96
                info=original if role=='original'else encoding['clips'][slot];path=P.BASE/'animations'/(slot+'.bin')if role=='original'else Path(info['path'])
                S.need(S.sha(path)==info['sha256'],'Exact unchanged actual selected packet')
                binary=path.read_bytes();head=info['internal_head'];array,domain=N.program_domain(binary,head,duration,slot=='IDLE')
                count=1 if slot=='IDLE'else 386;reference,programs,ends=B.clip(binary,head,s['rest'],count)
                S.need(np.array_equal(reference.view(np.uint32),byte[role+'_'+slot+'_second_cycle_or_finite_hold'][:count].view(np.uint32)),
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
                    if slot=='IDLE'or q in SELECTED:
                        row=observe(cpu,pools,anims,state,role,slot,q,s,lookup,chosen,result,arrays);row['scalar_AObj_state']=check;save()
                traces.extend(cpu.end_trace);cpu.end_label={};save()
        S.need(len(result['rows'])==OBSERVATIONS and result['actual_point_queries']==QUERIES and result['ordinary_updates']==770,
            'Exact ten observations/1360 actual queries/two natural385-update finite streams')
        source_author=S.read(ROOT/'artifacts/trex/source-motion-v3/authoring.json')
        rig=source_author['preserved_assets']['rigs']['TrexAuthoringRig43']
        typed=SourceReturnObserver(profile['joints'],np.asarray(profile['candidate_authoring_to_model']),np.asarray(rig['world']),
            {n:np.asarray(b['matrix'])for n,b in rig['bones'].items()})
        def source_frame_bases(nodes):
            return np.asarray([h@typed.rest_inverse[i]@F.local_from_snapshot(nodes[i+4])@hi
                for i,(h,hi)in enumerate(typed.transforms)])
        returns=[]
        for role in('original','candidate'):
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
        result['actual_return_diagnostics']=returns
        S.write(output/'native-trig-instructions.json',dict(schema='trex-read-only-actual-native-SinCos-conversion-trace-v1',steps=traces,
            only_when_real_point_query_executes_callee=True,zero_steps_on_cache_hit_is_not_invented_conversion=True))
        np.savez_compressed(output/'selected-endpoint-points.npz',**arrays)
        F.frozen(ready);result.update(diagnostic_completed=True,seconds=time.perf_counter()-started,
            actual_nine_row_prefix_sha256=PREFIX_SHA,actual_nine_row_root_sha256=ready['actual_nine_row_root_review_sha256'],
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
