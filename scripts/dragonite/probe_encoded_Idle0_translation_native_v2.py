"""Actual first-row all785 native test of one separate constant-pose diagnostic."""
import os,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import encode_Idle0_translation_diagnostic_v1 as E
from scripts.dragonite import witness_motion_animlocks_v1 as I
from scripts.dragonite import probe_source_bind_motion_float32_native_v4 as V
from scripts.dragonite import prepare_native_bind_x2_v2 as MODEL
from scripts.dragonite import probe_prepost_constructor_v4 as P
from scripts.dragonite import native_float32_motion_reader_v1 as R
from scripts.rodman.kit_native_fixture import fault_context

ACTUAL_ENCODING_SHA256='5202c7104817c25ed8568a2180a9111129504c412d09eae1282d4e10dba7cb4b'
ACTUAL_ENCODING_ROOT_REVIEW_SHA256='490ccf73b1e39d763a1b38d549b51be3c9d6aa84f23a9e3744fca31adff74a6e'

def main():
    E.D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=E.parser()
    for key in('encoded-proof','encoding-root-review'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-actual-constant-Idle0-translation-native-first-row-v1',measurement_completed=False,
        pass_Idle0_world2=False,native9_positive=None,full578_positive=None,installed=False,
        constant_diagnostic_not_full_source_motion=True,actual_packed_queries=0,actual_float_queries=0,actual_weighted_basis_queries=0)
    def save():E.D.write(a.output/'native-Idle0.json',result)
    cpu=None
    try:
        E.D.need(ACTUAL_ENCODING_SHA256 is not None and ACTUAL_ENCODING_ROOT_REVIEW_SHA256 is not None and
            E.D.sha(a.encoded_proof)==ACTUAL_ENCODING_SHA256 and E.D.sha(a.encoding_root_review)==ACTUAL_ENCODING_ROOT_REVIEW_SHA256,
            'Actual separate encoding/root review literal pins remain unset')
        data,expected,order,array,protected=E.require_inputs(a)
        author,fit,sampled,source,transport,oldpackets,_=data
        proof,review=map(E.D.read,(a.encoded_proof,a.encoding_root_review))
        E.D.need(proof['schema']=='dragonite-separate-constant-Idle0-translation-encoding-v1'and proof['completed']and
            proof['helper_sha256']==E.D.sha(E.__file__)and proof['actual_proposal_sha256']==E.PROPOSAL and
            proof['original_angular_scale_words_exact']and proof['trueNULL_helper_root_values_and_clock_semantics_exact']and
            proof['authored_source_rows_represented']==1 and not proof['full_motion_export']and
            review['actual_encoding_sha256']==ACTUAL_ENCODING_SHA256 and review['accepted_for_actual_first_row_only']and
            not review['actual_native_or_full_motion_qualified'],'Actual separate constant encoding approval required')
        binary_path=Path(proof['packet']);E.D.need(E.D.sha(binary_path)==proof['packet_sha256'],'Actual new diagnostic packet changed')
        for path,h in proof['actual_input_RAW_sha256'].items():E.D.need(E.D.sha(path)==h,'Encoder original inputs changed')
        binary=binary_path.read_bytes();tracks=R.decode_clip(binary,96)
        model=E.D.read(a.candidate/'neutral-bind-candidate.json')
        fighter=I.MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*model['main_heads'],model['character_head'])
        records,corners,_,_=MODEL.prospective_records();result['actual_packed_model_decode']=V.verify_packed_model(fighter,records)
        vertices={}
        for row in corners:
            pair=row['owner'],tuple(row['candidate_local']);v=row['vertex']
            E.D.need(v not in vertices or vertices[v]==pair,'Actual source vertex local ownership differs');vertices[v]=pair
        owners=source['owners'];rest=source['source_native_rest'];truth=source['source_native'][0]
        E.D.need(set(vertices)==set(range(785))and all(vertices[v][0]==owners[v]for v in range(785)),'All785 actual source owners required')
        packed=np.asarray([vertices[v][1]for v in range(785)])
        floating=np.asarray([(np.linalg.inv(np.asarray(fit['joints'][int(o)]['actual_native_LUT_bind_reference']))@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        requests=(a.candidate/'main_reqlist.txt').read_text().splitlines();E.D.need(requests.pop()=='END OF REQ LIST','Actual own request list required')
        lifecycle=[];cpu,pools,anims,info=I.install_descriptor(I.MotionRom(I.W.ROM),fighter,requests,1,binary,96,9,lifecycle)
        pointers=I.L.pointers(cpu,pools);V.assert_NULL(cpu,pointers,info);R.assert_player_clocks(cpu,pointers,info,0.,96)
        scalar=V.scalar_error(cpu,pointers,fit,tracks,info['actual_parser_order'],0.)
        before=I.state(cpu,pools,anims)
        actual_point_entries=[0];ordinary=cpu.ordinary
        def observed(pc):
            if pc==0x800EDF24:actual_point_entries[0]+=1
            return ordinary(pc)
        cpu.ordinary=observed
        for game,row in before['graph']['nodes'].items():
            if int(game)>=4:E.D.need(row['local_TRS_words']==proof['expected_first_row_words'][str(game)],'Actual native first row differs from encoded words')
        actual=[];floats=[]
        for v in range(785):actual.append(P.native_point(cpu,pointers[int(owners[v])+4],packed[v]));result['actual_packed_queries']+=1
        for v in range(785):floats.append(P.native_point(cpu,pointers[int(owners[v])+4],floating[v]));result['actual_float_queries']+=1
        worlds={}
        for owner in sorted(set(map(int,owners))):
            basis,origin=P.native_world(cpu,pointers[owner+4]);worlds[owner]=dict(basis=basis.tolist(),origin=origin.tolist());result['actual_weighted_basis_queries']+=1
        actual,floats=np.asarray(actual),np.asarray(floats)
        after=I.state(cpu,pools,anims)
        for game,row in before['graph']['nodes'].items():
            E.D.need(all(row[k]==after['graph']['nodes'][game][k]for k in('parent','child','next','prev','local_TRS_words','flags','AObjs','script_cursor','wait_word','frame_word','XObjs')),
                'Native point query changed source graph/animation ownership')
        metrics=dict(TOTAL=float(np.linalg.norm(actual-truth,axis=1).max())*1.25,motion=float(np.linalg.norm(floats-truth,axis=1).max())*1.25,
            body_floor_world=float(actual[:,1].min())*1.25,
            absolute_soles={side:abs(float(actual[source['sole_'+side],1].min()))*1.25 for side in('L','R')})
        E.D.need(result['actual_packed_queries']==result['actual_float_queries']==785 and result['actual_weighted_basis_queries']==24 and
            actual_point_entries[0]==1666 and cpu.native_entries[I.C.ENTRIES['ClearAnimLocks']]==1 and len(lifecycle)==2,
            'Actual all785/all24/1666 direct entries/proven Clear branch required')
        np.savez_compressed(a.output/'native-Idle0-clouds.npz',native_packed=actual,native_float_local=floats,
            original_source=truth,owners=owners,packed_local=packed,float_local=floating)
        passed=max(metrics['TOTAL'],metrics['motion'],*metrics['absolute_soles'].values())<=2. and metrics['body_floor_world']>=-2.
        for path in(a.encoded_proof,a.encoding_root_review,binary_path):protected[str(path.resolve())]=E.D.sha(path)
        E.D.need(all(E.D.sha(path)==h for path,h in protected.items()),'Native witness changed protected inputs');E.X.require_frozen(a.readiness)
        result.update(measurement_completed=True,pass_Idle0_world2=bool(passed),metrics=metrics,
            actual_encoded_stream_scalar_maximum=scalar,scalar_bound=1e-4,world_bound=2.,Size_once=1.25,
            actual_Clear_lifecycle=lifecycle,actual_before_points=before,actual_after_points=after,
            actual_weighted_native_bases=worlds,actual_encoding_sha256=ACTUAL_ENCODING_SHA256,
            actual_native_query_calls_from_declared_loops=785+785+24*4,
            actual_observed_native_point_entries=actual_point_entries[0],
            actual_cloud_sha256=E.D.sha(a.output/'native-Idle0-clouds.npz'),
            source_scene_Main1188_profile_geometry_pixels_old_packets_unchanged=True,
            actual_input_RAW_sha256=protected,helper_sha256=E.D.sha(__file__))
        save();E.D.need(passed,'Actual encoded Idle0 still fails unchanged world2; no native9/full advance')
    except BaseException as error:
        cpu=getattr(error,'actual_constructor_cpu',cpu);result['exception']=traceback.format_exc()
        if cpu is not None:result['actual_fault_context']=getattr(cpu,'actual_fault_context',None)or fault_context(cpu,'Actual first-row native witness')
        save();raise

if __name__=='__main__':main()
