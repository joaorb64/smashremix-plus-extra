"""Actual descriptor8 versus unadopted9 first-row native/cache witness.

Packet bytes and Main1188 are unchanged. Descriptor input is supplied only in
the same owned motion-row fixture used by the preserved loader. All FP flags,
modes, XObjs, matrices, clocks and point results come from actual native code.
"""
import argparse,hashlib,os
from pathlib import Path
import struct,sys,traceback
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import jointattrs as JAT
from scripts.dragonite.motion_float32_native_fixture_v3 import P,C,L,R,state,observe_run_faults
from scripts.dragonite import probe_source_bind_motion_float32_native_v4 as V
from scripts.dragonite import motion_float32_native_contract_v4 as K
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import diagnose_native_bind_v2 as W
from scripts.rodman.kit_native_fixture import fault_context,remember_fault
from scripts.dragonite.motion_float32_native_fixture_v3 import MotionRom
NEGATIVE=ROOT/'artifacts/dragonite/motion-x2-native32-smoke-hi-v4/native-motion.json'
NEGATIVE_SHA='322c983bcf85a2eb2efaa019952c8d10b2cef73bb250e80338dd0849f14e4609'
SELECTED_OWNERS=(30,25,20,4)

def install_descriptor(rom,fighter,requests,detail,binary,duration,flags,lifecycle):
    P.D.need(flags in(8,9),'Only preserved8/control or explicitly proposed9 descriptor input')
    L.literal_proof(rom)
    closure=rom.block(0x8000BAA0,0xAC)
    P.D.need(hashlib.sha256(closure).hexdigest()=='47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea' and
        rom.word(0x8000BB04)==0x27BDFFD8 and rom.word(0x8000BB24)==0xE6140078 and
        rom.word(0x8000BB28)==0x0C002EA8 and rom.word(0x800E7800)==0x0C002EC1 and
        rom.word(0x800E8330)==0x8EC90198 and rom.word(0x800E8334)==0x00095F00 and
        rom.word(0x800E8340)==0x0C002FFA and rom.word(0x800E8350)==0x0C03B08E,
        'Actual resident tree/speed closure and native flag8 parser dispatch changed')
    R.decode_clip(binary,duration)  # Independent scalar/clock format guard only; no native result supplied.

    cpu,pools,unresolved=P.actual_constructor(rom,fighter,requests,detail)
    observe_run_faults(cpu)
    counts=Counter();ordinary=cpu.ordinary
    def observed_ordinary(pc):
        if pc in(0x800EB7F4,0x800E7888):
            lifecycle.append(dict(PC=hex(pc),RA=hex(cpu.r[31]),a0=hex(cpu.r[4]),
                phase='actual_ClearAnimLocks_entry'if pc==0x800EB7F4 else 'actual_ClearAnimLocks_native_return',
                actual_state=state(cpu,pools,anims)))
        if pc in (0x800E75B8,0x800E766C,0x800E07D4,0x800C86E8,0x80008E78,0x8000BAA0,0x8000BB04,0x8000BFE8,0x800EC238):counts[pc]+=1
        return ordinary(pc)
    cpu.ordinary=observed_ordinary;cpu.actual_motion_entry_counts=counts
    initial=P.graph(cpu,pools)[0]
    anims=L.AnimPool(cpu);array,relocations=FT.pointer_array(binary,0)
    P.D.need(len(array)==30 and len(binary)<=0x3FFFC,'Actual complete ordinary30 motion File required')
    data=bytearray(binary)
    for field,target in relocations.items():struct.pack_into('>I',data,field,L.SCRIPT+target)
    cpu.map(L.SCRIPT,data);cpu.map(C.MOTION,bytes(16))
    cpu.map(0x80130100,rom.block(0x80130100,0x74))
    cpu.write(C.FP+0x9CC,L.SCRIPT);cpu.float_at(C.FP+0xF8,0.);cpu.float_at(C.FP+0xFC,.25)
    saved=cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition
    try:
        cpu.r[29]-=0x100;cpu.r[16],cpu.r[17],cpu.r[14]=0,C.FP,C.MOTION
        cpu.write(C.MOTION+8,flags);cpu.write(cpu.r[29]+0x80,0)
        cpu.run(0x800E75B8,stop_at=0x800E766C,limit=500000)
        before,pointers=P.graph(cpu,pools)
        children={game:[]for game in pointers}
        for game,row in before['nodes'].items():
            child=row['child']
            while child is not None:
                children[int(game)].append(child);child=before['nodes'][child]['next']
        top=children[0];P.D.need(len(top)==1,'Actual native pre-loader TopN child must be unique')
        order=[]
        def walk(game):
            order.append(game)
            for child in children[game]:walk(child)
        walk(top[0])
        P.D.need(len(order)==len(array)==30,'Observed actual Main tree/ordinary array order differs; no synthetic32 padding')
        cpu.write(cpu.r[29]+0x84,C.MAIN+fighter.attr);cpu.write(cpu.r[29]+0x90,C.O)
        cpu.write(cpu.r[29]+0x98,0);cpu.float_at(cpu.r[29]+0x9C,.25);cpu.write(cpu.r[29]+0xA0,0)
        cpu.run(0x800E766C,stop_at=0x800E78A8,limit=700000)
        loaded=state(cpu,pools,anims)
        P.D.need(loaded['graph']['motion_flags']==flags,'Actual native loader did not install flag8')
        active_speeds={game:cpu.read(pointers[game]+0x78)for game,start in zip(order,array)if start is not None}
        P.D.need(bool(active_speeds) and all(word==0x3E800000 for word in active_speeds.values()),
                 'Native loader must actually install quarter-speed on every scripted DObj')
        cpu.run(0x800E07D4,a0=C.O,limit=700000)
        P.D.need(counts[0x8000BFE8]>0 and counts[0x800EC238]==0 and counts[0x8000BB04]==1,
            'Real Float32 parser and speed services must execute; native16 parser must not')
        cpu.map(P.POINT,bytes(16))  # Declared Vec3f query input/output only.
        return cpu,pools,anims,dict(initial_actual_constructor=initial,actual_pre_loader=before,actual_parser_order=order,
            actual_NULL_program_games=[game for game,start in zip(order,array)if start is None],
            loaded_before_first_player=loaded,after_first_player=state(cpu,pools,anims),
            actual_scripted_DObj_speed_words=active_speeds,
            actual_entry_frame=0.,actual_entry_speed=.25,actual_motion_flags=flags,actual_status_flags=0,
            unresolved_guide_resources_not_consumed_or_fabricated=unresolved,ANIM_NULL_literal=L.literal_proof(rom))
    except BaseException as error:
        remember_fault(cpu,'Actual native32 loader/guard exception BEFORE install finally restoration')
        error.actual_constructor_cpu=cpu;raise
    finally:
        cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in('candidate','study','source-samples','matched-export','source-movies','source-visual-root-review',
        'neutral-audit','native-witness','readiness','output','source-root-review','typed16-witness',
        'typed16-root-review','matched-export-root-review'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();X.require_frozen(a.readiness)
    author,fit,sampled,source,transport,packets,protected=K.require_inputs(a)
    D.need(D.sha(NEGATIVE)==NEGATIVE_SHA,'Completed actual descriptor8 native9 negative required')
    negative=D.read(NEGATIVE);cloud_path=NEGATIVE.parent/'actual-native-motion-clouds.npz'
    D.need(len(negative['rows'])==9 and not negative['pass_requested_scope']and len(negative['violations'])==9 and
        negative['direct_packed_point_calls']==negative['direct_float_local_point_calls']==7065 and
        negative['native_world_basis_queries']==216 and D.sha(cloud_path)==negative['actual_native_clouds_sha256'],
        'All actual completed9/7065/7065/216 negative and clouds preserved')
    with np.load(cloud_path,allow_pickle=False)as z:
        oldpacked=z['native_packed'][0].copy();oldfloat=z['native_float_local'][0].copy()
        owners=z['source_runtime_owners'].copy();packed=z['source_vertex_native_local'].copy()
    D.need(np.array_equal(owners,source['owners']),'Actual original owner correspondence changed')
    truth=source['source_native'][0];rest=source['source_native_rest']
    olderror=np.linalg.norm(oldfloat.astype(float)-truth,axis=1)*1.25
    selected=[]
    for owner in SELECTED_OWNERS:
        ids=np.flatnonzero(owners==owner);D.need(len(ids)>0,'Chosen actual owner absent')
        selected.append(int(ids[np.argmax(olderror[ids])]))
    D.need(len(set(selected))==4,'Four unique actual-source vertices required')
    floating={v:(np.linalg.inv(np.asarray(fit['joints'][int(owners[v])]['actual_native_LUT_bind_reference']))@
        np.r_[rest[v],1.])[:3]for v in selected}
    proof=D.read(a.candidate/'neutral-bind-candidate.json')
    fighter=MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*proof['main_heads'],proof['character_head'])
    requests=(a.candidate/'main_reqlist.txt').read_text().splitlines();D.need(requests.pop()=='END OF REQ LIST','Actual request list required')
    D.need(fighter.main==Path(a.candidate/'main.bin').read_bytes(),'Actual own Main only')
    binary=packets['IDLE'].read_bytes();duration=X.CLIPS['IDLE']['duration'];tracks=R.decode_clip(binary,duration)
    a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-actual-descriptor8-vs-proposed9-native-animlock-witness-v1',measurement_completed=False,
        original_descriptor8_negative_sha256=NEGATIVE_SHA,source_or_Main_profile_packet_or_geometry_changed=False,
        proposed_descriptor9_is_unadopted=True,descriptor_flags_are_not_packet_bytes=True,
        selected_vertices=selected,source_owners=[int(owners[v])for v in selected],cases=[],
        selected_points_do_not_count_as785_or9_or_full578=True,complete_native_gate=False,
        matched_binding_export_or_gameplay_adopted=False,actual_full9_or578_positive=None,
        exit0_is_measurement_only=True)
    def save():D.write(a.output/'animlock-descriptor-witness.json',result)
    cpu=None
    try:
        rom=MotionRom(W.ROM)
        words={pc:rom.word(pc)for pc in range(0x800E7848,0x800E78A8,4)}
        D.need(words[0x800E7848]==0x30820001 and words[0x800E7864]==0x0C03ADBB and
            words[0x800E7880]==0x0C03ADFD and words[0x800E78A4]==0xA22B0190,
            'Actual native descriptor bit/Set/Clear/store branch words changed')
        result['actual_native_transition_words']={hex(pc):hex(word)for pc,word in words.items()}
        attrs=JAT.joint_attrs(fighter);D.need(attrs['animlock']==[1188,0],'Exact original own Main1188 lock masks required')
        result['actual_Main_animlock_words']=attrs['animlock']
        result['actual_packet_sha256']=D.sha(packets['IDLE']);result['actual_Main_sha256']=D.sha(a.candidate/'main.bin')
        for flags in(8,9):
            lifecycle=[]
            cpu,pools,anims,info=install_descriptor(rom,fighter,requests,1,binary,duration,flags,lifecycle)
            pointers=L.pointers(cpu,pools);V.assert_NULL(cpu,pointers,info)
            R.assert_player_clocks(cpu,pointers,info,0.,duration)
            scalar=V.scalar_error(cpu,pointers,fit,tracks,info['actual_parser_order'],0.)
            before=state(cpu,pools,anims);rows=[]
            for v in selected:
                owner=int(owners[v]);got=P.native_point(cpu,pointers[owner+4],packed[v])
                floated=P.native_point(cpu,pointers[owner+4],floating[v])
                if flags==8:
                    D.need(np.array_equal(np.asarray(got,np.float32).view(np.uint32),oldpacked[v].view(np.uint32))and
                        np.array_equal(np.asarray(floated,np.float32).view(np.uint32),oldfloat[v].view(np.uint32)),
                        'Actual descriptor8 selected native words differ from the preserved9 control')
                rows.append(dict(vertex=v,owner=owner,packed_local=packed[v].tolist(),float_local=floating[v].tolist(),
                    source_native=truth[v].tolist(),actual_native_packed=got.tolist(),actual_native_float_local=floated.tolist(),
                    TOTAL=float(np.linalg.norm(got-truth[v])*1.25),motion=float(np.linalg.norm(floated-truth[v])*1.25)))
            bases=[]
            for owner in(25,30):
                basis,origin=P.native_world(cpu,pointers[owner+4])
                bases.append(dict(owner=owner,raw_native_origin=origin.tolist(),raw_native_basis=basis.tolist(),
                    actual_four_native_point_queries=True,explicit_Size_applied_here=False))
            after=state(cpu,pools,anims)
            for game,node in before['graph']['nodes'].items():
                D.need(all(node[k]==after['graph']['nodes'][game][k]for k in
                    ('parent','child','next','prev','local_TRS_words','flags','AObjs','script_cursor','wait_word','frame_word','XObjs')),
                    'Diagnostic point queries changed real graph/TRS/program/clock ownership')
            D.need(info['loaded_before_first_player']['graph']['motion_flags']==flags,
                'Actual native stored descriptor flags differ from the proposed row input')
            clear=cpu.native_entries[C.ENTRIES['ClearAnimLocks']]
            D.need(clear==int(flags==9)and len(lifecycle)==2*int(flags==9),
                'Actual native branch/Clear entry-return count differs; no manual cache clearing allowed')
            result['cases'].append(dict(descriptor_input_word=flags,descriptor_input_kind='preserved8 control'if flags==8 else 'unadopted9 binding proposal',
                native_ClearAnimLocks_calls=clear,actual_clear_lifecycle=lifecycle,
                loaded_before_first_player=info['loaded_before_first_player'],after_first_player=info['after_first_player'],
                before_direct_points=before,after_direct_points=after,selected_direct_packed_queries=len(rows),
                selected_direct_float_queries=len(rows),independent_scalar_reader_maximum=scalar,
                actual_two_leg_origin_basis_queries=bases,actual_basis_native_point_query_count=8,
                actual_Main_default_Size=MF.f32(fighter.main,fighter.attr),
                selected_rows=rows,maximum_selected_TOTAL=max(r['TOTAL']for r in rows),
                maximum_selected_motion=max(r['motion']for r in rows),
                source_world_bound=2.,explicit_Size_once=1.25))
            save()
        changed=result['cases'][1]
        result.update(measurement_completed=True,descriptor9_selected_world2_pass=
            max(changed['maximum_selected_TOTAL'],changed['maximum_selected_motion'])<=2.,
            helper_sha256=D.sha(__file__),actual_input_RAW_sha256=protected,
            native_flags_cache_and_matrix_results_never_written_by_observer=True)
        X.require_frozen(a.readiness);D.need(all(D.sha(p)==h for p,h in protected.items()),'Witness changed protected source inputs')
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc();cpu=getattr(error,'actual_constructor_cpu',cpu)
        if cpu is not None:result['actual_fault_context']=getattr(cpu,'actual_fault_context',None)or fault_context(cpu,'descriptor witness outer observer')
        save();raise


if __name__=='__main__':main()
