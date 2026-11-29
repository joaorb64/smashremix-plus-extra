"""Prepared actual-Main paired moving player/cache/default-draw bridge.

Smoke2 is a nine-sample prefix of A84/A85, not a full motion qualification.
Full12 retains1256 paired samples and72 complete600-face draw observations.
Only own32 uses genuine Main/dependencies; the own28 control is unchanged.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import traceback

import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.godzilla import probe_actual_main_loader12_v1 as L
from scripts.godzilla import actual_main_loader_fixture_v1 as X
from scripts.godzilla import probe_alias_refresh_draw_v2 as D
from scripts.godzilla.constructor_loader_fixture_v2 import install,state,pointers,projection,TRS,O,FP
from scripts.godzilla.constructor_fixture_v3 import MAIN,CHARACTER
from scripts.godzilla.alias_setup import ALIAS_SOURCE,ORIGINAL_LOCKS,masks
from scripts.godzilla.alias_setup_v2 import graph_policy
from scripts.godzilla.render_alias_refresh_v1 import assembly
from scripts.rodman.kit_native_fixture import fault_context

ACTUAL_MAIN_LOADER12_POSITIVE=None
ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE=None
ACTUAL_MOVING_SMOKE_POSITIVE=None
ACTUAL_MOVING_SMOKE_ROOT_REVIEW_POSITIVE=None
LOADER12_PRODUCER='3b2a58d9f9870de651099497a4070d10d51b9714a6cdd9a4d063718c5ae0d727'
RUNTIME='2d41f0197bd282febf73d9516fe97cb3e55e82f9b84b357df6db6cd5f0e7d2ae'
need,read,sha=L.need,L.read,L.sha


def require_actual12(a):
    """Same explicit actual-Main receipt boundary as the prepared full156 gate."""
    need(isinstance(ACTUAL_MAIN_LOADER12_POSITIVE,str) and isinstance(ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE,str) and
         re.fullmatch('[0-9a-f]{64}',ACTUAL_MAIN_LOADER12_POSITIVE or '') is not None and
         re.fullmatch('[0-9a-f]{64}',ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE or '') is not None and
         sha(a.actual_main_loader12_proof)==ACTUAL_MAIN_LOADER12_POSITIVE and
         sha(a.actual_main_loader12_root_review)==ACTUAL_MAIN_LOADER12_ROOT_REVIEW_POSITIVE and
         sha(ROOT/'scripts/godzilla/probe_actual_main_loader12_v1.py')==LOADER12_PRODUCER,
         'Future actual reviewed real-Main loader12 pins are unset; prior synthetic loader12 is insufficient')
    r=read(a.actual_main_loader12_proof);review=read(a.actual_main_loader12_root_review)
    need(r['schema']=='godzilla-actual-Main-constructor-loader12-high-low-v1' and r['pass_bounded_loader12'] and
         r['actual_12_Files']==12 and r['actual_paired_high_low_cases']==24 and r['actual_paired_integer_samples']==1256 and
         r['actual_Main_emission_sha256']==L.ACTUAL_EMISSION and r['actual_Main_constructor_sha256']==L.ACTUAL_CTOR and
         r['actual_candidate_Main_commonparts_descriptors_auxiliaries_not_overridden'] and r['actual_six_dependencies_mapped'] and
         r['helper_sha256']==LOADER12_PRODUCER and not r['full156_passed'] and not r['installed'] and
         not r['functional_fighter_qualified'] and len(r['resources'])==24 and
         all(row['all_original_native_state_bit_exact'] and row['alias_rest_inactive_no_AObjs'] and row['maximum_independent_reader_error']<=1e-4 for row in r['resources'].values()),
         'Actual complete real-Main12/24/1256 receipt required before moving draw')
    need(review['schema']=='godzilla-actual-Main-loader12-root-review-v1' and review['accepted_for_actual_Main_full156'] and
         review['actual_loader12_sha256']==ACTUAL_MAIN_LOADER12_POSITIVE and review['actual_Main_emission_sha256']==L.ACTUAL_EMISSION and
         review['actual_constructor_sha256']==L.ACTUAL_CTOR and review['all24_trace_hashes_and_original_TRS_bit_exact'] and
         review['all_current_and_archived_helpers_and_inputs_after_exact'] and
         not review['full156_or_display_or_heap_functional_GPU_qualified'],
         'Actual root loader review is required; no proposed success is accepted')
    inputs=dict(r['actual_input_RAW_sha256'])
    for path,digest in inputs.items():need(sha(path)==digest,'Actual Main loader input changed: '+path)
    for key,row in r['resources'].items():
        path=a.actual_main_loader12_proof.parent/'traces'/(key+'.npz')
        need(sha(path)==row['trace_sha256'],'Actual complete native trace changed: '+key);inputs[str(path.resolve())]=row['trace_sha256']
        z=np.load(path,allow_pickle=False)
        need(set(z.files)=={'old_TRS','new_original_TRS','GObj_clock','game_order'} and
             np.array_equal(z['old_TRS'],z['new_original_TRS']) and len(z['old_TRS'])==row['native_samples'],
             'Actual old/new full native trace bytes differ')
    for path in (a.actual_main_loader12_proof,a.actual_main_loader12_root_review):inputs[str(path.resolve())]=sha(path)
    return inputs


def require_smoke(a):
    need(isinstance(ACTUAL_MOVING_SMOKE_POSITIVE,str) and isinstance(ACTUAL_MOVING_SMOKE_ROOT_REVIEW_POSITIVE,str) and
        sha(a.moving_smoke_proof)==ACTUAL_MOVING_SMOKE_POSITIVE and
        sha(a.moving_smoke_root_review)==ACTUAL_MOVING_SMOKE_ROOT_REVIEW_POSITIVE,
        'Full moving12 requires literal actual moving-smoke/root pins; no prefix promoted to full12')
    r=read(a.moving_smoke_proof);v=read(a.moving_smoke_root_review)
    need(r['schema']=='godzilla-actual-Main-moving-default-draw-v1' and r['scope']=='smoke2' and r['pass_scope'] and
        (r['actual_Files'],r['actual_paired_cases'],r['actual_paired_samples'],r['actual_draws'])==(2,4,36,12) and
        r['actual_Main_loader12_sha256']==ACTUAL_MAIN_LOADER12_POSITIVE and r['actual_Main_emission_sha256']==L.ACTUAL_EMISSION and
        r['source28_control_original_state_bit_exact'] and r['all600_complete_geometry_states_equal'] and
        not r['full12_moving_passed'] and not r['installed'] and not r['functional_or_GPU_qualified'],
        'Actual matching short moving smoke is required')
    need(v['schema']=='godzilla-actual-Main-moving-smoke-root-review-v1' and
        v['actual_smoke_sha256']==ACTUAL_MOVING_SMOKE_POSITIVE and v['accepted_for_full12_moving'] and
        v['all_traces_surfaces_and_frozen_inputs_exact'] and not v['functional_or_GPU_qualified'],
        'Actual moving-smoke root review required')
    for path,h in r['actual_input_RAW_sha256'].items():need(sha(path)==h,'Actual smoke input changed: '+path)
    for row in r['draw_rows']:need(sha(row['surface_path'])==row['surface_sha256'],'Actual smoke cloud changed')
    for row in r['pairs'].values():need(sha(row['trace_path'])==row['trace_sha256'],'Actual smoke pair trace changed')
    return {str(q.resolve()):sha(q)for q in(a.moving_smoke_proof,a.moving_smoke_root_review)}


def warm_original_pair(old,lp,new,rp):
    """Execute identical point queries, so paired cache observations stay exact."""
    left,right=pointers(old,lp),pointers(new,rp)
    need(set(left)==set(right)-set(ALIAS_SOURCE),'Actual source28 and alias32 pointer membership differs')
    for game in sorted(left):
        D.native_world(old,left[game]);D.native_world(new,right[game])


def alias_inactive(c,pools,anims,policy,info,expected_values):
    observed=state(c,pools,anims,policy=policy);ps=pointers(c,pools)
    for game in ALIAS_SOURCE:
        row=observed['graph']['nodes'][game]
        need(not row['AObjs'] and row['script_cursor']==0 and row['wait_word']==0xFF7FFFFF and
            row['is_have_anim']==0 and row['frame_word']==info['alias_initial_inactive_clock_words'][game] and
            row['native_transform_mode']in(0,1) and
            [c.read(ps[game]+off)for off in TRS]==expected_values[game],
            'Actual NULL alias changed held copied/rest channels, clock, active state or native mode')
    return observed


def build_runtime(out,fighter):
    need(sha(ROOT/'scripts/godzilla/render_alias_refresh_v1.py')==RUNTIME,'Original refresh runtime changed')
    common=fighter.ptr_main(fighter.attr+MF.A_COMMONPARTS);desc=fighter.details['hi']['dobjdesc']
    need(common and common[0]=='main' and fighter.details['lo']['dobjdesc']==desc,'Actual Main common/detail descriptor required')
    pairs=[CHARACTER+fighter.char_int[desc+44*i+4]for i in range(32)]
    raw=assembly(pairs,MAIN+fighter.attr,MAIN+common[1],CHARACTER+desc)
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',out)).as_posix()
    source=(f'arch n64.cpu\nendian msb\ninclude "{include}"\nscope Character {{ scope id {{ constant GODZILLA(0x35) }} }}\norigin 0\nbase {D.CODE}\n').encode()+raw+b'\ndw GodzillaAliasRefresh.refresh_,GodzillaAliasRefresh.display_\n'
    path=out/'actual-main-refresh.asm';path.write_bytes(source);binary=out/'actual-main-refresh.bin'
    with (out/'bass.stdout.log').open('w')as stdout,(out/'bass.stderr.log').open('w')as stderr:
        done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(path)],cwd=ROOT,
            stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    need(done.returncode==0,'Actual Main refresh assembly failed; preserve exact logs')
    data=binary.read_bytes();refresh,display=struct.unpack('>2I',data[-8:])
    return data,refresh,display,dict(runtime_helper_sha256=RUNTIME,binary_sha256=sha(binary),source_sha256=sha(path),
        expected_attributes=MAIN+fighter.attr,expected_real_COMMON=MAIN+common[1],expected_real_descriptor=CHARACTER+desc,
        no_maps_at_synthetic_COMMON_DESC_material_or_costume=True)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole resource lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir','bank-dir','expanded-dir','emitted-study','setup-proof','file-zero-proof','rom','output-dir','candidate-dir',
        'main-constructor-proof','main-constructor-root-review','reference-loader-proof','reference-loader-root-review',
        'actual-main-loader12-proof','actual-main-loader12-root-review','setup-root-review','readiness'):
        p.add_argument('--'+name,type=Path,required=True)
    for name in ('setup-proof-sha256','setup-root-review-sha256'):p.add_argument('--'+name,required=True)
    p.add_argument('--scope',choices=('smoke2','full12'),required=True)
    p.add_argument('--moving-smoke-proof',type=Path);p.add_argument('--moving-smoke-root-review',type=Path)
    a=p.parse_args();inputs=require_actual12(a)
    if a.scope=='full12':inputs.update(require_smoke(a))
    ready=read(a.readiness)
    need(all(sha(ROOT/k)==h for k,h in ready['helper_sha256'].items()) and
        all(sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),'Exact moving bridge readiness changed')
    inputs.update(ready['actual_input_RAW_sha256']);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='godzilla-actual-Main-moving-default-draw-v1',scope=a.scope,pass_scope=False,
        installed=False,functional_or_GPU_qualified=False,full12_moving_passed=False,full156_passed=False,
        source28_control_original_state_bit_exact=False,all600_complete_geometry_states_equal=False,pairs={},draw_rows=[],sample_rows=[])
    old=new=None
    def save():(out/'native-moving-draw.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        L.require_setup(a.setup_proof,a.setup_proof_sha256,a.setup_root_review,a.setup_root_review_sha256)
        own28,_,d28,d32,character,_=L.prepared_model(a.donor_dir,a.emitted_study)
        own32,requests,resources,context_inputs=L.actual_main_context(a);inputs.update(context_inputs)
        need(masks(own28)['animlock']==masks(own32)['animlock']==ORIGINAL_LOCKS,'Original six locks changed')
        graph28,graph32=graph_policy(own28,d32),graph_policy(own32,d32)
        bank=read(a.bank_dir/'native-axis-bank.json');expanded=read(a.expanded_dir/'render-alias-bank.json')
        emitted=read(a.emitted_study/'emitted-cache-context.json')
        need(sha(a.bank_dir/'native-axis-bank.json')==L.BANK_SHA and bank['pass_all'] and
            sha(a.expanded_dir/'render-alias-bank.json')==L.EXPANDED_SHA and expanded['pass_all'] and sha(a.rom)==L.ROM_SHA,
            'Actual complete native bank/static NULL expansion/native ROM changed')
        rom=D.DrawRom(a.rom);L.literal_proof(rom);result['actual_File0_branch']=L.zero_branch(rom,read(a.file_zero_proof))
        rows=[(k,r)for k,r in bank['resources'].items()if 'binary'in r and r['original_File']in L.SMOKE_FILES]
        need(len(rows)==12 and len({r['flags']for _,r in rows})==11,'Actual12/11 flags selection changed')
        if a.scope=='smoke2':rows=[(k,r)for k,r in rows if r['original_File']in(0xA84,0xA85)]
        wanted=(2,4,36,12)if a.scope=='smoke2'else(12,24,1256,72)
        joints=own32.details['hi']['joints']
        baseline_geometry,_=MF.decode_model(own32,joints,{},[(r['matrix_owner'],r['DL'])for r in emitted['actual_DL_contexts']],carry_state=True)
        need(len(baseline_geometry.tris)==600,'Actual matched Main source600 baseline lost faces')
        baseline=D.geometry_key(baseline_geometry);runtime,refresh,display,runtime_info=build_runtime(out,own32)
        result['runtime']=runtime_info;(out/'traces').mkdir();(out/'surfaces').mkdir();samples=0
        for key,row in rows:
            target=expanded['resources'][key];binary=Path(row['binary']).read_bytes();wide=Path(target['binary']).read_bytes()
            need(sha(row['binary'])==row['binary_sha256'] and sha(target['binary'])==target['binary_sha256'],'Original/expanded packets changed')
            duration=9 if a.scope=='smoke2'else 2*row['decoded_frames']+3
            for detail in (1,2):
                result['active_pair']=dict(resource=key,File=row['original_File'],detail=detail,flags=row['flags'],samples_required=duration);save()
                old,lp,la,li=install(rom,own28,d28,character,detail,binary,row['internal_head'],row['flags'],policy=graph28)
                new,rp,ra,ri=X.install(rom,own32,d32,character,detail,wide,target['internal_head'],row['flags'],policy=graph32,requests=requests,resources=resources)
                need([g for g in ri['pre_load_parser_order']if g not in ALIAS_SOURCE]==li['pre_load_parser_order'] and
                    li['pre_load_parser_order']==FT.joint_order(own28,row['flags']) and ri['pre_load_parser_order']==FT.joint_order(own32,row['flags']),
                    'Actual observed constructor/parser order differs from existing independent reader')
                new.map(D.CODE,runtime);old.map(D.POINT,bytes(16));D.prepare_draw(new,rp,ra,graph32,own32,joints,result['draw_rows'])
                arrays,ptrs=FT.pointer_array(binary,row['internal_head'])
                expected={g:(MF.simulate_anim(binary,ptrs,start,duration)[0]if row['flags']&8 else FT.simulate16(binary,start,duration)[0])
                    for g,start in zip(li['pre_load_parser_order'],arrays)if start is not None}
                current={g:dict(zip(JA.EDITABLE,[struct.unpack('>f',w.to_bytes(4,'big'))[0]for w in r['local_TRS_words']]))
                    for g,r in li['loaded_before_first_player']['graph']['nodes'].items()}
                held=dict(ri['alias_descriptor_rest_TRS']);left_trace=[];right_trace=[];clock_trace=[];maximum=0.;draw_start=len(result['draw_rows'])
                draw_ticks={0,duration//2,duration-1}
                for tick in range(duration):
                    if tick:old.run(0x800E07D4,a0=O,limit=700000);new.run(0x800E07D4,a0=O,limit=700000)
                    alias_inactive(new,rp,ra,graph32,ri,held)
                    if tick in draw_ticks:warm_original_pair(old,lp,new,rp)
                    left=state(old,lp,la,policy=graph28);right=state(new,rp,ra,delta=16,policy=graph32)
                    need(projection(left)==projection(right),'Actual paired original graph/TRS/program/clock/locks/native caches differ')
                    ps=pointers(old,lp)
                    for game,sequence in expected.items():
                        current[game].update({JA.NAMES[k]:v for k,v in sequence[tick].items()if k!=3})
                        error=max(abs(old.float_at(ps[game]+off)-current[game][name])for name,off in zip(JA.EDITABLE,TRS))
                        maximum=max(maximum,error);need(error<=1e-4,'Actual source program differs from existing independent reader1e-4')
                    for game in ri['actual_parser_NULL_games']:
                        if game in ALIAS_SOURCE:continue
                        node=pointers(new,rp)[game]
                        need(new.read(node+0x74)==0xFF7FFFFF and not new.read(new.read(node+0x84)+0xE,1) and
                            [new.read(node+off)for off in TRS]==ri['loaded_before_first_player']['graph']['nodes'][game]['local_TRS_words'],
                            'Actual original NULL program lost inactive neutral-rest semantics')
                    left_trace.append([left['graph']['nodes'][g]['local_TRS_words']for g in left['graph']['present_game_joints']])
                    right_trace.append([right['graph']['nodes'][g]['local_TRS_words']for g in left['graph']['present_game_joints']]);clock_trace.append(left['GObj_frame_word'])
                    result['sample_rows'].append(dict(resource=key,detail=detail,sample=tick,actual_GObj_clock_word=left['GObj_frame_word'],
                        original_bit_exact=True,alias_trueNULL_inactive_and_holds_last_copy=True,maximum_reader_error=maximum))
                    samples+=1
                    if tick in draw_ticks:
                        result['active_draw']=dict(resource=key,detail=detail,sample=tick,
                            actual_pre_draw_state=state(new,rp,ra,policy=graph32));save()
                        observed=D.draw_case(new,rp,ra,graph32,own32,joints,baseline,refresh,display)
                        cloud=observed.pop('_world_cloud');path=out/'surfaces'/(key+'-detail'+str(detail)+'-sample'+str(tick)+'.npz')
                        np.savez_compressed(path,packed600_native_cache_world_corners=cloud)
                        held={g:[new.read(pointers(new,rp)[g]+off)for off in TRS]for g in ALIAS_SOURCE}
                        alias_inactive(new,rp,ra,graph32,ri,held);warm_original_pair(old,lp,new,rp)
                        need(projection(state(old,lp,la,policy=graph28))==projection(state(new,rp,ra,delta=16,policy=graph32)),
                            'Default native draw/refresh changed paired original state after symmetric real cache queries')
                        result['draw_rows'].append(dict(resource=key,File=row['original_File'],detail=detail,sample=tick,
                            surface_path=str(path),surface_sha256=sha(path),cloud_sha256=hashlib.sha256(cloud.tobytes()).hexdigest(),**observed));save()
                path=out/'traces'/(key+'-detail'+str(detail)+'.npz')
                np.savez_compressed(path,old_TRS=np.asarray(left_trace,np.uint32),new_original_TRS=np.asarray(right_trace,np.uint32),GObj_clock=np.asarray(clock_trace,np.uint32),game_order=np.asarray(left['graph']['present_game_joints']))
                result['pairs'][key+'-detail'+str(detail)]=dict(File=row['original_File'],flags=row['flags'],detail=detail,samples=duration,
                    trace_path=str(path),trace_sha256=sha(path),maximum_independent_reader_error=maximum,draws=len(result['draw_rows'])-draw_start,
                    initial_constructor28=li['initial_constructor'],initial_constructor32=ri['initial_constructor'],
                    final28=left,final32=right,original_state_bit_exact=True,alias_inactive_clocks_and_held_copy=True);save()
        actual=(len(rows),len(result['pairs']),samples,len(result['draw_rows']))
        need(actual==wanted and len(result['sample_rows'])==samples,'All declared moving samples/pairs/draws required')
        hashes={}
        for row in result['draw_rows']:hashes.setdefault((row['resource'],row['detail']),set()).add(row['cloud_sha256'])
        need(any(len(v)>1 for v in hashes.values()),'Actual moving surface witness missing')
        need(all(sha(k)==h for k,h in inputs.items()) and all(sha(ROOT/k)==h for k,h in ready['helper_sha256'].items()),'Protected source/helper/candidate/packets changed')
        result.update(pass_scope=True,full12_moving_passed=a.scope=='full12',actual_Files=actual[0],actual_paired_cases=actual[1],actual_paired_samples=samples,actual_draws=actual[3],
            actual_Main_emission_sha256=L.ACTUAL_EMISSION,actual_Main_loader12_sha256=ACTUAL_MAIN_LOADER12_POSITIVE,
            source28_control_original_state_bit_exact=True,all600_complete_geometry_states_equal=True,actual_input_RAW_sha256=inputs,
            helper_sha256=sha(__file__),actual_moving_surface_pairs=sum(len(v)>1 for v in hashes.values()),
            no_synthetic_COMMON_descriptor_auxiliary_tree_or_native_mode=True,
            actual_native_Size_pipeline_executed=False,fixture_Size_multiplier_applied=False,
            surface_coordinates='Native point/cache model units; complete actor Size/global placement pipeline unexecuted',
            boundaries=['Actual Main/90 requests/six captured resources for own32; unchanged own28 control',
                'Native loader/player/point/cache/EB648/default traversal; outer camera/fog/RSP packing output remain declared devices',
                'Native sine/cosine/matrix/point/loader results are never supplied; raw alias TRS copy is the declared new candidate behavior',
                'Packed cloud is actual native point-derived affine cache basis, not per-corner native collision calls or source2 acceptance',
                'No hide/NOTEXTURE/DLNULL manipulation, electric policy, full156 moving, fractional source600 world2, native Size, heap, GPU or functional acceptance'])
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc()
        for name,cpu in(('old28',old),('new32',new),('install',getattr(error,'actual_constructor_cpu',None))):
            if cpu is not None:result[name+'_fault_context']=fault_context(cpu,'actual Main moving loader/refresh/default draw')
        if new is not None:
            result['failed_actual_DL_rows']=getattr(new,'actual_DL',[])
            result['failed_actual_native_point_cache_bases']={str(node):dict(basis=basis.tolist(),origin=origin.tolist())
                for node,(basis,origin)in getattr(new,'native_worlds',{}).items()}
        save();raise


if __name__=='__main__':main()
