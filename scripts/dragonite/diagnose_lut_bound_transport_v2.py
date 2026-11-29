"""Bounded saved Idle0 native-aware transport diagnosis; no native/packet export.

All original785 vertices are compared to their actual authored source positions.
The hypothetical scalar rows are distinct from both preserved motion bindings.
"""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.dragonite import motion_float32_native_contract_v4 as K
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import diagnose_native_bind_v2 as W
from scripts.dragonite import probe_source_bind_motion_float32_native_v4 as V
from scripts.dragonite import prepare_native_bind_x2_v2 as E
from scripts.dragonite import native_float32_motion_reader_v1 as R

WITNESS_SHA='c1b6f6517dab4cf378137382678e27ed723698c74b085f04f6c68e080b3ae07d'
SAVED_ANALYSIS_SHA='40ba7235cb430e803e40a93c438df321468e15b41826de8b08c75877d84d519d'
OLD_NATIVE9_SHA='322c983bcf85a2eb2efaa019952c8d10b2cef73bb250e80338dd0849f14e4609'
KEYS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')

def values_from_graph(graph):
    return {int(g):dict(zip(KEYS,map(float,W.words(row['local_TRS_words']))))for g,row in graph.items()}

def local_matrices(values,lookup):
    return {g:W.local_matrix([v[k]for k in KEYS],lookup)for g,v in values.items()}

def clouds(graph,values,lookup,owners,packed,floating):
    local=local_matrices(values,lookup)
    p=np.asarray([W.sequential_point(graph,local,int(o)+4,v)for o,v in zip(owners,packed)])
    f=np.asarray([W.sequential_point(graph,local,int(o)+4,v)for o,v in zip(owners,floating)])
    return p,f,local

def metrics(p,f,truth,sole):
    total=np.linalg.norm(p-truth,axis=1)*1.25;motion=np.linalg.norm(f-truth,axis=1)*1.25
    floor=float(p[:,1].min())*1.25
    foot={side:abs(float(p[ids,1].min()))*1.25 for side,ids in sole.items()}
    return dict(TOTAL=float(total.max()),motion=float(motion.max()),
        worst_TOTAL_vertex=int(total.argmax()),worst_motion_vertex=int(motion.argmax()),
        absolute_native_soles=foot,body_floor_world=floor,
        pass_first_row_world2=bool(max(total.max(),motion.max(),*foot.values())<=2. and floor>=-2.))

def measured_lut_bind_references(profile,graph,owners):
    """Only measured references of actually allocated DObjs; no missing-node fill."""
    present={int(game)-4 for game in graph if int(game)>=4};bind={};absent=[]
    D.need(len(profile['joints'])==32 and len(present)==30,'Actual profile32/allocated30 inventory changed')
    for row in profile['joints']:
        i=row['index'];raw=row['actual_native_LUT_bind_reference']
        if raw is None:
            D.need(i in(8,31)and i not in present and row['original_carrier_index']in(5,27)and
                not np.any(owners==i)and not any(j['parent']==i for j in profile['joints']),
                'Only actual absent, unweighted leaf helpers may lack a measured native bind')
            absent.append(dict(owner=i,game=i+4,original_carrier_index=row['original_carrier_index'],
                actual_DObj_allocated=False,weighted_vertices=0,descendants=0,
                measured_bind_is_None=True,no_fabricated_matrix=True))
            continue
        matrix=np.asarray(raw,np.float64)
        D.need(i in present and matrix.shape==(4,4)and np.isfinite(matrix).all(),
            'Every measured native bind must match an actual allocated finite4x4 DObj reference')
        bind[i]=matrix
    D.need(set(bind)==present and sorted(r['owner']for r in absent)==[8,31]and
        set(map(int,owners))<=set(bind)and all(profile['joints'][i]['parent']is None or
            profile['joints'][i]['parent']in bind for i in bind),
        'All weighted owners and actual ancestors need measured bind references')
    return bind,dict(profile_frames=32,actual_allocated_body_reference_count=30,
        measured_reference_indices=sorted(bind),actual_absent_leaf_helpers=absent,
        present_trueNULL_with_measured_reference=[i for i in(7,15)if i in bind],
        source32_profile_and_hidden_helper_records_preserved=True)

def consistent_transport(source_frames,source_bind,bind):
    return {i:source_frames[i]@np.linalg.inv(source_bind[i])@reference for i,reference in bind.items()}

def projected_TRS(target,fit,original,active):
    values={g:dict(v)for g,v in original.items()};rows=[]
    for row in (r for r in fit['joints']if r['index']in target):
        i,parent=row['index'],row['parent'];game=i+4
        local=target[i]if parent is None else np.linalg.inv(target[parent])@target[i]
        value=JA.decompose(local,original.get(game,row['bind_local_values']))
        err=float(np.abs(JA.matrix(value)-local).max())
        is_active=game in active
        if is_active:values[game]={k:float(np.float32(value[k]))for k in KEYS}
        rows.append(dict(owner=i,game=game,actual_scripted=bool(is_active),
            exact_existing_TRS_reconstruction_bound=2e-5,
            target_local_TRS_reconstruction_maximum=err,
            target_representable_under_existing_guard=bool(err<=2e-5)))
    return values,rows

def translation_hypothesis(graph,original,lookup,target,owners,packed,floating,truth,active):
    """Closed-form centroid translation; no angle/scale fit or iterative search.

    Original angular/scale Float32 values and every trueNULL DObj are immutable.
    For a weighted active DObj use the mean of its two actual local clouds;
    for an unweighted active DObj use its consistent source/LUT-bind origin.
    """
    values={g:dict(v)for g,v in original.items()};world={};rows=[]
    for key,node in graph.items():
        game=int(key);parent=node['parent'];base=W.local_matrix([values[game][k]for k in KEYS],lookup)
        parent_world=np.eye(4)if parent=='GObj-root'else world[parent]
        desired=None;owner=game-4;ids=np.flatnonzero(owners==owner)
        if game in active:
            basis=parent_world[:3,:3]@base[:3,:3]
            if len(ids):
                middle=(packed[ids].mean(axis=0)+floating[ids].mean(axis=0))*.5
                desired=truth[ids].mean(axis=0)-basis@middle
                kind='both_actual_local_cloud_centroid_translation_only'
            else:
                desired=target[owner][:3,3];kind='actual_source_LUT_bind_origin_translation_only'
            local_t=np.linalg.solve(parent_world[:3,:3],desired-parent_world[:3,3])
            before=[values[game][k]for k in('tx','ty','tz')]
            for k,v in zip(('tx','ty','tz'),local_t):values[game][k]=float(np.float32(v))
            base=W.local_matrix([values[game][k]for k in KEYS],lookup)
            rows.append(dict(game=game,owner=owner,weighted_vertices=int(len(ids)),method=kind,
                original_local_translation=before,
                hypothetical_local_translation=[values[game][k]for k in('tx','ty','tz')],
                local_translation_delta=[values[game][k]-v for k,v in zip(('tx','ty','tz'),before)]))
        world[game]=base if parent=='GObj-root'else parent_world@base
    for game,v in values.items():
        D.need(all(struct.pack('>f',v[k])==struct.pack('>f',original[game][k])for k in('rx','ry','rz','sx','sy','sz')),
            'Translation-only hypothesis changed angular or scale words')
        if game not in active:D.need(v==original[game],'TrueNULL/helper/root values changed')
    return values,rows

def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in('candidate','study','source-samples','source-root-review','matched-export','matched-export-root-review',
        'typed16-witness','typed16-root-review','source-movies','source-visual-root-review','neutral-audit',
        'native-witness','readiness','descriptor-witness','saved-analysis','output'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-saved-Idle0-LUT-bind-transport-diagnosis-v2',measurement_completed=False,
        native_executed=False,packet_emitted=False,source_scene_saved=False,binding_adopted=False,
        exact_first_row_only=True,actual_native9_or578_or_model_qualified=False,
        actual_candidate_export_positive=None,actual_native_first_row_positive=None,
        actual_native9_hi_lo_positive=None,actual_full578_positive=None)
    def save():D.write(a.output/'transport-diagnosis.json',result)
    try:
        X.require_frozen(a.readiness)
        author,fit,sampled,source,transport,packets,protected=K.require_inputs(a)
        D.need(D.sha(a.descriptor_witness)==WITNESS_SHA and D.sha(a.saved_analysis)==SAVED_ANALYSIS_SHA,
            'Actual completed descriptor8/9 and saved residual evidence required')
        witness=D.read(a.descriptor_witness);analysis=D.read(a.saved_analysis)
        D.need(witness['measurement_completed'] and not witness['descriptor9_selected_world2_pass'] and
            len(witness['cases'])==2 and witness['original_descriptor8_negative_sha256']==OLD_NATIVE9_SHA and
            witness['cases'][0]['native_ClearAnimLocks_calls']==0 and witness['cases'][1]['native_ClearAnimLocks_calls']==1 and
            analysis['saved_analysis_completed'] and not analysis['native_executed'],
            'Completed negatives are diagnosis authority, never positive adoption')
        proof=D.read(a.candidate/'neutral-bind-candidate.json')
        D.need(D.sha(a.candidate/'main.bin')==author['matched_Main_sha256']==proof['main_sha256'] and
            D.sha(a.candidate/'character.bin')==author['matched_character_sha256']==proof['character_sha256'] and
            D.sha(a.candidate/'native-profile.json')==author['matched_profile_sha256']==proof['profile_sha256'] and
            D.sha(a.neutral_audit)==X.ACTUAL_X2_NATIVE785_SHA256 and D.read(a.neutral_audit)['pass_all'],
            'Exact unchanged actual model/Main1188/profile and neutral proof required')
        fighter=MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*proof['main_heads'],proof['character_head'])
        records,corners,neutral_local,_=E.prospective_records()
        result['actual_packed_model_decode']=V.verify_packed_model(fighter,records)
        by_vertex={}
        for row in corners:
            entry=row['owner'],tuple(row['candidate_local']);v=row['vertex']
            D.need(v not in by_vertex or by_vertex[v]==entry,'A vertex has incompatible actual local records')
            by_vertex[v]=entry
        owners=source['owners'];rest=source['source_native_rest'];truth=source['source_native'][0]
        D.need(set(by_vertex)==set(range(785))and all(by_vertex[v][0]==owners[v]for v in range(785)),
            'All original785 actual owners/corners required')
        packed=np.asarray([by_vertex[v][1]for v in range(785)],np.float64)
        case=witness['cases'][1];graph=case['after_direct_points']['graph']['nodes']
        actual_profile=D.read(a.candidate/'native-profile.json')
        D.need(actual_profile==fit,'Actual native profile differs from immutable authored fit_RAW')
        bind_lut,coverage=measured_lut_bind_references(actual_profile,graph,owners)
        result['actual_LUT_bind_reference_coverage']=coverage
        bind_analytic=np.asarray([r['bind_world_native']for r in fit['joints']])
        floating=np.asarray([(np.linalg.inv(bind_lut[int(o)])@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        old_local=np.asarray([(np.linalg.inv(bind_analytic[int(o)])@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        original=values_from_graph(graph);lookup=W.PrimaryLookup(W.ROM.read_bytes())
        packet=packets['IDLE'].read_bytes();array,_=FT.pointer_array(packet,0)
        # Native constructor includes control0; the exact scripted order is preserved in the original completed9 receipt.
        old9=D.read(ROOT/'artifacts/dragonite/motion-x2-native32-smoke-hi-v4/native-motion.json')
        D.need(D.sha(ROOT/'artifacts/dragonite/motion-x2-native32-smoke-hi-v4/native-motion.json')==OLD_NATIVE9_SHA,'Actual9 negative changed')
        order=old9['cases'][0]['actual_parser_order'];active={g for g,start in zip(order,array)if start is not None and g!=4}
        D.need(len(array)==len(order)==30 and not(active & {r['index']+4 for r in fit['joints']if r['original_carrier_index']in(5,14,27)}),
            'Actual trueNULL helpers/root must stay outside proposed translation channels')
        predicted,fp,local=clouds(graph,original,lookup,owners,packed,floating)
        selected=[]
        for row in case['selected_rows']:
            v=row['vertex'];actual=np.asarray(row['actual_native_float_local'])
            D.need(np.array_equal(W.local_from_snapshot(graph[str(row['owner']+4)])[:3,:],local[row['owner']+4][:3,:]),
                'Actual selected cached matrix no longer matches primary LUT')
            selected.append(dict(vertex=v,owner=row['owner'],actual_native_motion=row['motion'],
                prediction_vs_actual_native_world=float(np.linalg.norm(fp[v]-actual)*1.25)))
        target=consistent_transport(source['source_frames'][0],source['source_actual_bind'],bind_lut)
        continuous=R.decoded_worlds(fit,R.decode_clip(packet,96),0.)
        def continuous_cloud(loc):return(continuous[owners]@np.column_stack((loc,np.ones(785)))[:,:,None])[:,:3,0]
        result['preserved_representation']=dict(native_prediction=metrics(predicted,fp,truth,{'L':source['sole_L'],'R':source['sole_R']}),
            continuous_analytic_bind_reference_motion=float(np.linalg.norm(continuous_cloud(old_local)-truth,axis=1).max())*1.25,
            continuous_actual_model_LUT_bind_reference_motion=float(np.linalg.norm(continuous_cloud(floating)-truth,axis=1).max())*1.25,
            selected_actual_native_control_rows=selected,
            actual_encoded_stream_scalar_parity=case['independent_scalar_reader_maximum'])
        projected,projection_rows=projected_TRS(target,fit,original,active)
        pp,pf,_=clouds(graph,projected,lookup,owners,packed,floating)
        representable=all(r['target_representable_under_existing_guard']for r in projection_rows if r['actual_scripted'])
        result['consistent_LUT_bind_transport_projection']=dict(
            exact_target_formula='actual_source_world @ inverse(actual_source_bind) @ actual_model_LUT_bind',
            rows=projection_rows,all_active_local_TRS_representable_under_existing2e_5=representable,
            maximum_active_local_TRS_projection_error=max(r['target_local_TRS_reconstruction_maximum']for r in projection_rows if r['actual_scripted']),
            native_prediction=metrics(pp,pf,truth,{'L':source['sole_L'],'R':source['sole_R']}),
            invalid_projection_never_becomes_export_authority=not representable)
        proposed,delta=translation_hypothesis(graph,original,lookup,target,owners,packed,floating,truth,active)
        cp,cf,_=clouds(graph,proposed,lookup,owners,packed,floating)
        cm=metrics(cp,cf,truth,{'L':source['sole_L'],'R':source['sole_R']})
        result['translation_only_encoding_hypothesis']=dict(native_prediction=cm,changed_local_translation_rows=delta,
            original_rotation_scale_words_exact=True,trueNULL_helper_root_values_exact=True,
            original_source_poses_and_native_rig_unchanged=True,no_angles_or_scales_optimized=True,
            finite_closed_form_first_row_only=True,actual_native_pass=False,
            candidate_scalar_metadata_eligible_for_separate_encoding=cm['pass_first_row_world2'])
        if cm['pass_first_row_world2']:
            D.write(a.output/'unadopted-Idle0-encoding-scalars.json',dict(
                schema='dragonite-unadopted-Idle0-translation-compensated-scalar-proposal-v1',
                actual_source578_sha256=K.ACTUAL_SOURCE578_SHA256,actual_descriptor_witness_sha256=WITNESS_SHA,
                proposed_descriptor_flags=9,packet_emitted=False,source_tick=0,
                source_fps=60,source_clips_or_duration_or_loop_not_replaced=True,
                old_native32_packet_sha256=D.sha(packets['IDLE']),
                values_by_game={str(g):v for g,v in proposed.items()if g in active},
                preserve_actual_trueNULL_games=[g for g,start in zip(order,array)if start is None],
                native_world2_positive=None,source_or_profile_or_geometry_changed=False))
        for path in(a.descriptor_witness,a.saved_analysis):protected[str(path.resolve())]=D.sha(path)
        D.need(all(D.sha(path)==h for path,h in protected.items()),'Diagnosis changed protected inputs')
        X.require_frozen(a.readiness)
        result.update(measurement_completed=True,predicted_points_per_representation=[785,785],
            actual_source785_owners24_rig32_preserved=True,source_world_bound=2.,scalar_bound=1e-4,Size_once=1.25,
            original_Main1188_profile_geometry_UV_pixels_actions_packets_unchanged=True,
            source578_native9_full578_query_counts_and_native_gates_unchanged=True,
            actual_input_RAW_sha256=protected,helper_sha256=D.sha(__file__),
            exit0_is_diagnosis_only=True)
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();raise

if __name__=='__main__':main()
