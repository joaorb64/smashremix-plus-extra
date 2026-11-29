"""Real .25-speed native ordinary player against independent source578.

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

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.dragonite import motion_x2_support as X
from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_x2_native_fixture_v1 as N
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import diagnose_native_bind_v1 as W
from scripts.dragonite import prepare_native_bind_x2_v1 as E
from scripts.dragonite import probe_prepost_constructor_v4 as P
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.godzilla import constructor_loader_fixture as L
from scripts.blitz_humanoid.animation import CHANNELS
from scripts.rodman.kit_native_fixture import fault_context

ACTUAL_NATIVE9_SHA256 = None
ACTUAL_NATIVE578_SHA256 = None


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
    for key in ('candidate','study','source-samples','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--quarters',type=int,choices=(9,578),required=True);p.add_argument('--detail',type=int,choices=(1,2),default=1)
    p.add_argument('--smoke-proof',type=Path)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();cpu=None
    result=dict(schema='dragonite-x2-real-ordinary-quarter-motion-v1',pass_requested_scope=False,full578_passed=False,
        requested_quarters=a.quarters,detail=a.detail,rows=[],loops=[],cases=[],violations=[],functional_or_GPU_positive=None)
    def save():D.write(a.output/'native-motion.json',result)
    try:
        X.require_frozen(a.readiness);author,fit=X.require_author(a.study)
        D.need(X.ACTUAL_X2_SOURCE578_SHA256 is not None and D.sha(a.source_samples)==X.ACTUAL_X2_SOURCE578_SHA256,
               'Literal actual independently evaluated source578 proof required')
        sampled=D.read(a.source_samples)
        D.need(sampled['pass_all'] and sampled['actual_quarters']==578 and sampled['actual_author_sha256']==D.sha(a.study/'authoring.json') and
            sampled['actual_source_sha256']==author['candidate_sha256'],'Actual same-source578 feet/floor/rigid/loop gate required')
        cloud_path=a.source_samples.parent/'actual-source578-clouds.npz'
        D.need(D.sha(cloud_path)==sampled['source_clouds_sha256'],'Actual lossless evaluated source clouds changed')
        if a.quarters==578:
            D.need(ACTUAL_NATIVE9_SHA256 is not None and a.smoke_proof is not None and
                D.sha(a.smoke_proof)==ACTUAL_NATIVE9_SHA256,'Actual native9 smoke/root review required before full578')
            smoke=D.read(a.smoke_proof)
            D.need(smoke['pass_requested_scope'] and smoke['requested_quarters']==9 and
                smoke['actual_source578_sha256']==X.ACTUAL_X2_SOURCE578_SHA256 and
                smoke['actual_candidate_sha256']==X.ACTUAL_X2_CANDIDATE_SHA256,'Actual same-source/candidate native9 prerequisite required')
        proof_path=a.candidate/'neutral-bind-candidate.json';proof=D.read(proof_path)
        D.need(X.ACTUAL_X2_CANDIDATE_SHA256 is not None and D.sha(proof_path)==X.ACTUAL_X2_CANDIDATE_SHA256 and
            D.sha(a.candidate/'main.bin')==author['matched_Main_sha256']==proof['main_sha256'] and
            D.sha(a.candidate/'character.bin')==author['matched_character_sha256']==proof['character_sha256'] and
            D.sha(a.candidate/'native-profile.json')==author['matched_profile_sha256']==proof['profile_sha256'],
            'Source/animation/model/Main/profile must be the exact same x2 set')
        fighter=MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*proof['main_heads'],proof['character_head'])
        requests=(a.candidate/'main_reqlist.txt').read_text().splitlines();D.need(requests.pop()=='END OF REQ LIST','Actual requests required')
        _,corners,neutral_local,_=E.prospective_records()
        by_vertex={}
        for row in corners:
            v=row['vertex'];entry=row['owner'],tuple(row['candidate_local'])
            D.need(v not in by_vertex or by_vertex[v]==entry,'Actual source vertex maps to incompatible native positions/owners')
            by_vertex[v]=entry
        D.need(set(by_vertex)==set(range(785)),'All785 source vertices require actual candidate local positions')
        source=np.load(cloud_path);owners=source['owners'];rest=source['source_native_rest']
        D.need(source['source_native'].shape==(578,785,3) and source['source_native'].dtype==np.float64,
               'No source Float32 truncation or synthesized cloud replacement')
        native_world=W.compose(D.read(W.FAILURE)['actual_native_graph_at_fault']['nodes'],neutral_local)
        floating=np.asarray([(np.linalg.inv(native_world[int(owners[v])+4])@np.r_[rest[v],1])[:3]for v in range(785)])
        packed=np.asarray([by_vertex[v][1]for v in range(785)],float)
        D.need(all(by_vertex[v][0]==owners[v]for v in range(785)),'Source/runtime owner assignment changed')
        sole={'L':source['sole_L'],'R':source['sole_R']};native_clouds=[];float_clouds=[];allclocks=[];worlds=[];presence=[]
        completed=0
        for slot_id,(slot,clip)in enumerate(X.CLIPS.items()):
            if completed>=a.quarters:break
            binary_path=a.study/'animations'/(slot+'.bin');binary=binary_path.read_bytes()
            D.need(D.sha(binary_path)==author['new_clips'][slot]['sha256'],'Actual source ordinary30 packet changed')
            tracks=S.decode_clip(binary,30)
            cpu,pools,anims,info=N.install(N.MotionRom(W.ROM),fighter,requests,a.detail,binary)
            pointers=L.pointers(cpu,pools);order=info['actual_parser_order']
            D.need(order==[i+4 for i in S.traversal(fit)] and 12 not in pointers and 35 not in pointers,
                   'Actual own flags0 traversal/hidden helper availability differs from ordinary30 source array')
            D.need(all(pc not in cpu.traps for pc in (0x800E766C,0x800E07D4,0x800ECDE4,0x800EDF24,0x800C7840,0x800C78B8)),
                   'Native loader/player/lookup/matrix/point results must not be supplied')
            start=None;anchors={};case_rows=[]
            for q in range(min(clip['duration']*4+1,a.quarters-completed)):
                if q:cpu.run(0x800E07D4,a0=C.O,limit=700000)
                tick=q/4;index=next(i for i,(s,t)in enumerate(zip(source['slot_id'],source['tick']))if s==slot_id and t==tick)
                truth=source['source_native'][index]
                assert_NULL(cpu,pointers,info)
                independent=scalar_error(cpu,pointers,fit,tracks,order,tick)
                actual=np.asarray([P.native_point(cpu,pointers[int(owners[v])+4],packed[v])for v in range(785)])
                native_float=np.asarray([P.native_point(cpu,pointers[int(owners[v])+4],floating[v])for v in range(785)])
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
                    basis,origin=P.native_world(cpu,pointers[owner+4]);native_frames[owner]=np.eye(4,dtype=np.float32)
                    native_frames[owner,:3,:3]=basis;native_frames[owner,:3,3]=origin;present[owner]=1
                row=dict(slot=slot,tick=tick,metrics=metrics,contacts=contacts,body_floor_world=floor,
                    independent_packet_reader_maximum=independent,actual_GObj_clock_word=clocks['GObj_frame_word'],
                    actual_node_clock_words={g:r['frame_word']for g,r in clocks['graph']['nodes'].items()},failed=failed)
                result['rows'].append(row);case_rows.append(row)
                if failed:result['violations'].append(row)
                native_clouds.append(actual);float_clouds.append(native_float);allclocks.append(clocks['GObj_frame_word'])
                worlds.append(native_frames);presence.append(present)
                if start is None:start=actual.copy()
                completed+=1
                if q==clip['duration']*4:
                    loop=float(np.linalg.norm(actual-start,axis=1).max())*X.DEFAULT_SIZE
                    for _ in range(clip['duration']*4):cpu.run(0x800E07D4,a0=C.O,limit=700000);assert_NULL(cpu,pointers,info)
                    second=np.asarray([P.native_point(cpu,pointers[int(owners[v])+4],packed[v])for v in range(785)])
                    second_error=float(np.linalg.norm(second-start,axis=1).max())*X.DEFAULT_SIZE
                    result['loops'].append(dict(slot=slot,first_loop_error_world=loop,second_loop_error_world=second_error))
                    if max(loop,second_error)>2.:result['violations'].append(dict(slot=slot,failed=['native_loop'],error_world=max(loop,second_error)))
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
            actual_source578_sha256=X.ACTUAL_X2_SOURCE578_SHA256,actual_source_sha256=author['candidate_sha256'],
            actual_candidate_sha256=X.ACTUAL_X2_CANDIDATE_SHA256,actual_author_sha256=D.sha(a.study/'authoring.json'),
            actual_native_clouds_sha256=D.sha(cloud),native_point_all785=True,Size_once=1.25,world_bound=2.,
            actual_native_player_speed=.25,helper_sha256=D.sha(__file__),elapsed_seconds=time.monotonic()-started,
            low_detail_passed=a.detail==2 and a.quarters==578 and not result['violations'],
            source_rigid_and_floor_feet_loop_gate_separate_same_source=True,display38_GPU_physics_items_heap_or_functional_accepted=False,
            actual_native_point_input_owner_local_map_saved=True,source_row_identity_map_saved=True)
        save();D.need(result['pass_requested_scope'],'Actual native quarter geometry/feet/floor/loop failure; preserve complete requested data')
    except BaseException:
        result['exception']=traceback.format_exc()
        if cpu is not None:result['actual_fault_context']=fault_context(cpu,'Actual own-x2 ordinary loader/player/points before any fixture reset')
        save();raise


if __name__=='__main__':main()
