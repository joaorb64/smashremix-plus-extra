"""Real .25-speed flags8/raw-Float32 ordinary player of transported packets vs actual source578.

Nine-prefix smoke is explicitly incomplete. Full578 retains actual source,
native packed and native float-local surfaces and feet/floor/loop evidence.
"""
import argparse
import math
import os
from pathlib import Path
import struct
import sys
import time
import traceback
from collections import Counter

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import motion_float32_native_contract_v3 as K
from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_float32_native_fixture_v2 as N
from scripts.dragonite import native_float32_motion_reader_v1 as R
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import diagnose_native_bind_v2 as W
from scripts.dragonite import prepare_native_bind_x2_v2 as E
from scripts.dragonite import probe_prepost_constructor_v4 as P
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.godzilla import constructor_loader_fixture as L
from scripts.blitz_humanoid.animation import CHANNELS
from scripts.rodman.kit_native_fixture import fault_context
from scripts.dragonite.audit_prepost_model_v5 import contexts_for

def vertex_record(corner):
    owner,p,n,uv,rgba=corner
    return owner,struct.pack('>3hH2h3bB',*p,0,*np.rint(np.asarray(uv)*32).astype(int),*n,rgba[3]).hex()


def verify_packed_model(fighter,records):
    """Read actual d17 bytes, not just a prospective owner/local ledger."""
    old=D.read(W.MODEL/'native-model.json')
    original=MF.load(W.MODEL/'main.bin',W.MODEL/'character.bin',*old['main_heads'],old['character_head'])
    pairs={int(k):v for k,v in old['pair_tables'].items()}
    for detail in('hi','lo'):
        route=contexts_for(original,original.details[detail]['joints'],pairs,old['appended_source_base'])
        own=contexts_for(fighter,fighter.details[detail]['joints'],pairs,old['appended_source_base'])
        D.need(route==own,'Actual high/low source cache route changed')
        draws=[(r['owner'],r['DL'])for r in route if r['DL']is not None]
        before,_=MF.decode_model(original,original.details[detail]['joints'],{},draws,carry_state=True)
        after,_=MF.decode_model(fighter,fighter.details[detail]['joints'],{},draws,carry_state=True)
        expected,actual=Counter(),Counter()
        for tri in before.tris:
            for corner in tri.corners:
                owner,key=vertex_record(corner);expected[owner,records[owner,key].hex()]+=1
        for tri in after.tris:
            for corner in tri.corners:actual[vertex_record(corner)]+=1
        D.need(len(fighter.char)==259920 and len(after.tris)==len(before.tris)==2343 and
            before.materials==after.materials and expected==actual and sum(actual.values())==7029,
            'Actual d17 decoder does not contain all transported VTX records/source passes/materials')
    return dict(complete_character_bytes=259920,actual_passes=2343,actual_corners=7029,
        high_and_low_independently_decoded=True,exact_packed_owner_position_normal_ST_RGBA_multiset=True,cache32_MIN9_programs_unchanged=True)


def scalar_error(cpu,pointers,fit,tracks,order,tick):
    maximum=0.
    for slot,game in enumerate(order):
        row=fit['joints'][game-4];expected={k:float(np.float32(v))for k,v in row['bind_local_values'].items()}
        if slot in tracks:
            for name,value in zip(CHANNELS,tracks[slot].sample(tick)):
                if value is not None:expected[name]=value
        actual=[cpu.float_at(pointers[game]+off)for off in L.TRS]
        values=[expected[k]for k in ('rx','ry','rz','tx','ty','tz','sx','sy','sz')]
        maximum=max(maximum,float(np.abs(np.asarray(actual)-values).max()))
    D.need(maximum<=1e-4,'Actual native ordinary player differs from independent existing packet reader1e-4')
    return maximum


def assert_NULL(cpu,pointers,info):
    for game in info['actual_NULL_program_games']:
        node=pointers[game];loaded=info['loaded_before_first_player']['graph']['nodes'][game]
        D.need(cpu.read(node+0x6C)==0 and cpu.read(node+0x70)==0 and cpu.read(node+0x74)==L.NULL_ANIMATION and
            cpu.read(cpu.read(node+0x84)+0xE,1)==0 and cpu.read(node+0x7C)==loaded['frame_word'] and
            [cpu.read(node+off)for off in L.TRS]==loaded['local_TRS_words'],
            'Actual trueNULL script changed inactive/rest/clock semantics; no forced clears')


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('candidate','study','source-samples','matched-export','source-movies','source-visual-root-review','neutral-audit','native-witness','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    for key in('source-root-review','typed16-witness','typed16-root-review','matched-export-root-review'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--quarters',type=int,choices=(9,578),required=True);p.add_argument('--detail',type=int,choices=(1,2),default=1)
    p.add_argument('--smoke-hi',type=Path);p.add_argument('--smoke-lo',type=Path)
    p.add_argument('--smoke-root-review',type=Path);p.add_argument('--full-budget',type=Path)
    p.add_argument('--declared-lease-timeout',type=int)
    a=p.parse_args()
    author,fit,sampled,source,transport,packet_paths,protected=K.require_inputs(a)
    if a.quarters==578:
        timeout,budget_inputs=K.require_full_budget(a);protected.update(budget_inputs)
        D.need(a.declared_lease_timeout==timeout,'Explicit full-run lease timeout must match actual9-derived root budget')
    a.output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();cpu=None
    result=dict(schema='dragonite-transported-bind-real-native32-quarter-motion-v2',pass_requested_scope=False,full578_passed=False,
        requested_quarters=a.quarters,detail=a.detail,rows=[],loops=[],cases=[],violations=[],functional_or_GPU_positive=None,
        direct_packed_point_calls=0,direct_float_local_point_calls=0,native_world_basis_queries=0,
        timing=dict(rows=[],installs=[],second_loops=[]))
    def save():D.write(a.output/'native-motion.json',result)
    try:
        X.require_frozen(a.readiness)
        cloud_path=a.source_samples.parent/'actual-source578-clouds.npz'
        D.need(D.sha(a.neutral_audit)==X.ACTUAL_X2_NATIVE785_SHA256 and D.read(a.neutral_audit)['pass_all'] and
            D.read(a.neutral_audit)['actual_candidate_proof_sha256']==X.ACTUAL_X2_CANDIDATE_SHA256 and
            E.ACTUAL_NATIVE_WITNESS_SHA256 is not None and D.sha(a.native_witness)==E.ACTUAL_NATIVE_WITNESS_SHA256 and
            D.read(a.native_witness)['native_runtime_witness_positive'],
            'Actual d17/de2 neutral and EwriterV2 native witness are required')
        protected[str(a.neutral_audit.resolve())]=D.sha(a.neutral_audit)
        protected[str(a.native_witness.resolve())]=D.sha(a.native_witness)
        proof_path=a.candidate/'neutral-bind-candidate.json';proof=D.read(proof_path)
        D.need(X.ACTUAL_X2_CANDIDATE_SHA256 is not None and D.sha(proof_path)==X.ACTUAL_X2_CANDIDATE_SHA256 and
            D.sha(a.candidate/'main.bin')==author['matched_Main_sha256']==proof['main_sha256'] and
            D.sha(a.candidate/'character.bin')==author['matched_character_sha256']==proof['character_sha256'] and
            D.sha(a.candidate/'native-profile.json')==author['matched_profile_sha256']==proof['profile_sha256'],
            'Source/animation/model/Main/profile must be the exact same x2 set')
        fighter=MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*proof['main_heads'],proof['character_head'])
        requests=(a.candidate/'main_reqlist.txt').read_text().splitlines();D.need(requests.pop()=='END OF REQ LIST','Actual requests required')
        records,corners,neutral_local,_=E.prospective_records()
        result['actual_d17_packed_decoder']=verify_packed_model(fighter,records)
        by_vertex={}
        for row in corners:
            v=row['vertex'];entry=row['owner'],tuple(row['candidate_local'])
            D.need(v not in by_vertex or by_vertex[v]==entry,'Actual source vertex maps to incompatible native positions/owners')
            by_vertex[v]=entry
        D.need(set(by_vertex)==set(range(785)),'All785 source vertices require actual candidate local positions')
        owners=source['owners'];rest=source['source_native_rest']
        D.need(source['source_native'].shape==(578,785,3) and source['source_native'].dtype==np.float64,
               'No source Float32 truncation or synthesized cloud replacement')
        native_world=W.compose(D.read(W.FAILURE)['actual_native_graph_at_fault']['nodes'],neutral_local)
        D.need(all(np.array_equal(native_world[int(owner)+4],np.asarray(fit['joints'][int(owner)]['actual_native_LUT_bind_reference']))
            for owner in set(owners)),'Actual W2/EwriterV2 scaled native bind differs from the d17 profile')
        floating=np.asarray([(np.linalg.inv(native_world[int(owners[v])+4])@np.r_[rest[v],1])[:3]for v in range(785)])
        packed=np.asarray([by_vertex[v][1]for v in range(785)],float)
        D.need(all(by_vertex[v][0]==owners[v]for v in range(785)),'Source/runtime owner assignment changed')
        sole={'L':source['sole_L'],'R':source['sole_R']};native_clouds=[];float_clouds=[];allclocks=[];worlds=[];presence=[]
        completed=0
        for slot_id,(slot,clip)in enumerate(X.CLIPS.items()):
            if completed>=a.quarters:break
            binary_path=packet_paths[slot];binary=binary_path.read_bytes()
            D.need(D.sha(binary_path)==transport['clips'][slot]['sha256'],'Actual transported ordinary30 packet changed')
            tracks=R.decode_clip(binary,clip['duration'])
            install_started=time.monotonic()
            cpu,pools,anims,info=N.install(N.MotionRom(W.ROM),fighter,requests,a.detail,binary,clip['duration'])
            result['timing']['installs'].append(dict(slot=slot,elapsed_seconds=time.monotonic()-install_started))
            pointers=L.pointers(cpu,pools);order=info['actual_parser_order']
            D.need(order==[i+4 for i in S.traversal(fit)] and 12 not in pointers and 35 not in pointers,
                   'Actual own flags8 traversal/hidden helper availability differs from ordinary30 source array')
            D.need(all(pc not in cpu.traps for pc in (0x800E766C,0x800E07D4,0x800ECDE4,0x800EDF24,0x800C7840,0x800C78B8,0x8000BFE8,0x8000BB04,0x8000BAA0)),
                   'Native loader/player/lookup/matrix/point results must not be supplied')
            start=None;anchors={};case_rows=[]
            for q in range(min(clip['duration']*4+1,a.quarters-completed)):
                row_started=time.monotonic()
                if q:cpu.run(0x800E07D4,a0=C.O,limit=700000)
                tick=q/4;index=next(i for i,(s,t)in enumerate(zip(source['slot_id'],source['tick']))if s==slot_id and t==tick)
                truth=source['source_native'][index]
                assert_NULL(cpu,pointers,info)
                R.assert_player_clocks(cpu,pointers,info,tick,clip['duration'])
                independent=scalar_error(cpu,pointers,fit,tracks,order,tick)
                target=source['native_target_frames'][index]
                packet_world=np.asarray(R.decoded_worlds(fit,tracks,tick))
                target_packet_matrix=float(np.abs(packet_world-target).max())
                result['active_point_row']=dict(slot=slot,tick=tick,source_index=index)
                point_started=time.monotonic();actual=[]
                for v in range(785):
                    result['active_point_phase']='packed';result['active_point_vertex']=v
                    actual.append(P.native_point(cpu,pointers[int(owners[v])+4],packed[v]));result['direct_packed_point_calls']+=1
                actual=np.asarray(actual);packed_seconds=time.monotonic()-point_started
                point_started=time.monotonic();native_float=[]
                for v in range(785):
                    result['active_point_phase']='float-local';result['active_point_vertex']=v
                    native_float.append(P.native_point(cpu,pointers[int(owners[v])+4],floating[v]));result['direct_float_local_point_calls']+=1
                native_float=np.asarray(native_float);float_seconds=time.monotonic()-point_started
                metrics=dict(TOTAL=float(np.linalg.norm(actual-truth,axis=1).max())*X.DEFAULT_SIZE,
                    motion=float(np.linalg.norm(native_float-truth,axis=1).max())*X.DEFAULT_SIZE)
                contacts=[];travel=0. if slot=='IDLE'else tick*2*X.STRIDE/clip['duration']
                for side,ids in sole.items():
                    if not X.foot_path(slot,tick,side)['stance']:continue
                    absolute=abs(float(actual[ids,1].min()))*X.DEFAULT_SIZE
                    transformed=actual[ids].copy();transformed[:,2]+=travel
                    cycle=0 if slot=='IDLE'else math.floor(tick/clip['duration']+(0 if side=='L'else .5));key=side,cycle
                    if key not in anchors:anchors[key]=transformed.copy()
                    plant=float(np.linalg.norm(transformed-anchors[key],axis=1).max())*X.DEFAULT_SIZE
                    metrics['native_absolute_sole']=max(metrics.get('native_absolute_sole',0),absolute)
                    metrics['native_plant']=max(metrics.get('native_plant',0),plant)
                    contacts.append(dict(side=side,absolute_sole=absolute,plant=plant))
                floor=float(actual[:,1].min())*X.DEFAULT_SIZE
                failed=[k for k,v in metrics.items()if v>2.]
                if floor< -2.:failed.append('body_floor')
                clocks=N.state(cpu,pools,anims)
                native_frames=np.zeros((32,4,4),dtype=np.float32);present=np.zeros(32,dtype=np.uint8)
                for owner in set(map(int,owners)):
                    basis,origin=P.native_world(cpu,pointers[owner+4]);result['native_world_basis_queries']+=1
                    native_frames[owner]=np.eye(4,dtype=np.float32)
                    native_frames[owner,:3,:3]=basis;native_frames[owner,:3,3]=origin;present[owner]=1
                row=dict(slot=slot,tick=tick,metrics=metrics,contacts=contacts,body_floor_world=floor,
                    independent_packet_reader_maximum=independent,actual_GObj_clock_word=clocks['GObj_frame_word'],
                    expected_retarget_vs_continuous_packet_matrix_difference_diagnostic=target_packet_matrix,
                    actual_node_clock_words={g:r['frame_word']for g,r in clocks['graph']['nodes'].items()},failed=failed)
                result['rows'].append(row);case_rows.append(row)
                if failed:result['violations'].append(row)
                native_clouds.append(actual);float_clouds.append(native_float);allclocks.append(clocks['GObj_frame_word'])
                worlds.append(native_frames);presence.append(present)
                if start is None:start=actual.copy()
                completed+=1
                result['timing']['rows'].append(dict(slot=slot,tick=tick,packed785_seconds=packed_seconds,
                    float785_seconds=float_seconds,elapsed_seconds=time.monotonic()-row_started))
                save();print(dict(detail=a.detail,slot=slot,tick=tick,completed=completed,packed_queries=result['direct_packed_point_calls'],float_queries=result['direct_float_local_point_calls']),flush=True)
                if q==clip['duration']*4:
                    loop=float(np.linalg.norm(actual-start,axis=1).max())*X.DEFAULT_SIZE
                    second_started=time.monotonic()
                    for _ in range(clip['duration']*4):cpu.run(0x800E07D4,a0=C.O,limit=700000);assert_NULL(cpu,pointers,info)
                    R.assert_player_clocks(cpu,pointers,info,2*clip['duration'],clip['duration'])
                    scalar_error(cpu,pointers,fit,tracks,order,2*clip['duration'])
                    second=np.asarray([P.native_point(cpu,pointers[int(owners[v])+4],packed[v])for v in range(785)])
                    second_error=float(np.linalg.norm(second-start,axis=1).max())*X.DEFAULT_SIZE
                    second_float=np.asarray([P.native_point(cpu,pointers[int(owners[v])+4],floating[v])for v in range(785)])
                    second_float_error=float(np.linalg.norm(second_float-float_clouds[-(clip['duration']*4+1)],axis=1).max())*X.DEFAULT_SIZE
                    result['timing']['second_loops'].append(dict(slot=slot,elapsed_seconds=time.monotonic()-second_started))
                    result['loops'].append(dict(slot=slot,first_loop_error_world=loop,second_loop_error_world=second_error,
                        second_loop_float_motion_error_world=second_float_error,second_loop_packed_point_calls=785,second_loop_float_point_calls=785))
                    if max(loop,second_error,second_float_error)>2.:result['violations'].append(dict(slot=slot,failed=['native_loop'],error_world=max(loop,second_error,second_float_error)))
            result['cases'].append(dict(slot=slot,loaded_before_first_player=info['loaded_before_first_player'],after_first_player=info['after_first_player'],
                actual_parser_order=order,actual_NULL_program_games=info['actual_NULL_program_games'],actual_entry_speed=.25,
                actual_own_Main_constructor=True,actual_native_entry_counts={hex(k):v for k,v in cpu.actual_motion_entry_counts.items()},
                bounded_AObj_allocations=anims.allocations,bounded_AObj_frees=anims.frees,
                actual_selected_scope_rows=len(case_rows),GObj_clock_not_synthesized_from_requested_tick=True))
            save()
        D.need(completed==a.quarters and (a.quarters==9 or len(result['loops'])==2),'All requested rows/two full loops required')
        cloud=a.output/'actual-native-motion-clouds.npz'
        np.savez_compressed(cloud,native_packed=np.asarray(native_clouds,dtype=np.float32),native_float_local=np.asarray(float_clouds,dtype=np.float32),
            GObj_clock=np.asarray(allclocks,dtype=np.uint32),actual_native_point_basis_worlds=np.asarray(worlds,dtype=np.float32),
            actual_native_weighted_frame_presence=np.asarray(presence,dtype=np.uint8),
            source_runtime_owners=np.asarray(owners,dtype=np.uint8),source_vertex_native_local=np.asarray(packed,dtype=np.int16),
            sample_source_slot_id=source['slot_id'][:completed],sample_source_tick=source['tick'][:completed])
        X.require_frozen(a.readiness)
        result.update(pass_requested_scope=not result['violations'],full578_passed=a.quarters==578 and not result['violations'],
            actual_source578_sha256=K.ACTUAL_SOURCE578_SHA256,actual_source_sha256=author['candidate_sha256'],
            actual_candidate_sha256=X.ACTUAL_X2_CANDIDATE_SHA256,actual_author_sha256=D.sha(a.study/'authoring.json'),
            actual_native_clouds_sha256=D.sha(cloud),native_point_all785=True,Size_once=1.25,world_bound=2.,
            actual_native_player_speed=.25,actual_motion_flags=8,codec='raw-Float32 LINEAR',helper_sha256=D.sha(__file__),elapsed_seconds=time.monotonic()-started,
            low_detail_passed=a.detail==2 and a.quarters==578 and not result['violations'],
            actual_matched_export_sha256=K.ACTUAL_MATCHED_EXPORT_SHA256,
            actual_source_movies_sha256=K.ACTUAL_SOURCE_MOVIES_SHA256,actual_source_visual_review_sha256=K.ACTUAL_SOURCE_VISUAL_ROOT_REVIEW_SHA256,
            actual_input_RAW_sha256=protected,actual_packet_paths={slot:str(p)for slot,p in packet_paths.items()},
            actual_source_frames_not_used_as_native_bind_frames=True,source_target_frames_used_only_as_expected_channel_contract=True,
            source_rigid_and_floor_feet_loop_gate_separate_same_source=True,display38_GPU_physics_items_heap_or_functional_accepted=False,
            actual_native_point_input_owner_local_map_saved=True,source_row_identity_map_saved=True)
        D.need(result['direct_packed_point_calls']==result['direct_float_local_point_calls']==a.quarters*785 and
            result['native_world_basis_queries']==a.quarters*24,'No row/packed/float/basis query may be trimmed')
        D.need(all(D.sha(p)==h for p,h in protected.items()),'Transport/source/movie inputs changed')
        save();D.need(result['pass_requested_scope'],'Actual native quarter geometry/feet/floor/loop failure; preserve complete requested data')
    except BaseException as error:
        result['exception']=traceback.format_exc()
        if result.get('active_point_phase')=='packed' and 'actual'in locals():
            result['active_actual_packed_point_prefix']=np.asarray(actual).tolist()
        elif result.get('active_point_phase')=='float-local' and 'native_float'in locals():
            result['active_actual_packed_points']=np.asarray(actual).tolist()
            result['active_actual_float_point_prefix']=np.asarray(native_float).tolist()
        if 'native_clouds'in locals() and native_clouds:
            partial=a.output/'PARTIAL-actual-native-motion-clouds.npz'
            np.savez_compressed(partial,native_packed=np.asarray(native_clouds,dtype=np.float32),
                native_float_local=np.asarray(float_clouds,dtype=np.float32),GObj_clock=np.asarray(allclocks,dtype=np.uint32),
                actual_native_point_basis_worlds=np.asarray(worlds,dtype=np.float32),
                actual_native_weighted_frame_presence=np.asarray(presence,dtype=np.uint8),
                source_runtime_owners=np.asarray(owners,dtype=np.uint8),source_vertex_native_local=np.asarray(packed,dtype=np.int16),
                sample_source_slot_id=source['slot_id'][:len(native_clouds)],sample_source_tick=source['tick'][:len(native_clouds)])
            result['partial_clouds_sha256']=D.sha(partial);result['partial_rows_not_full_acceptance']=len(native_clouds)
        actual_cpu=getattr(error,'actual_constructor_cpu',None)
        if actual_cpu is None:actual_cpu=cpu
        if actual_cpu is not None:
            preserved=getattr(actual_cpu,'actual_fault_context',None)
            result['actual_fault_context']=preserved or fault_context(actual_cpu,
                'Outer native32 observer; a non-run guard may already have restored caller registers')
            result['fault_snapshot_preserved_before_caller_finally']=bool(preserved)
        save();raise


if __name__=='__main__':main()
