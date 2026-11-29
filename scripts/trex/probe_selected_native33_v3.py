"""V3 private native speed dependency and pre-restore fault observation.

The emitted files are a descriptor-only matrix seed, not a GBI body/model.
Own attributes, real auxiliary arrays and both detail records live in those
files. No synthetic DObj tree, mode, reset, trig, matrix or point result is set.
"""
import argparse
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import jointmap as JM
import jointattrs as JAT
import model_files as MF
from SSB import N64,SSBtbl
from scripts.trex import native33_selected as S
from scripts.trex.diagnose_selected_scene_v1 import ROM,ROM_SHA
from scripts.trex.periodic_endpoint_v1 import ACTUAL_SCENE_V2_FIT_SHA256,ACTUAL_SCENE_V2_ROOT_REVIEW_SHA256
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.trex import constructor_loader_fixture_v3 as L
from scripts.dragonite.diagnose_native_bind_v1 import PrimaryLookup,local_matrix,local_from_snapshot,sequential_point,words
from scripts.rodman.kit_native_fixture import fault_context

ACTUAL_NATIVE33_NEUTRAL_POSITIVE=None
FAILED_NATIVE_V1_SHA256='ff011df5d65153a8d1fcc8a6144e2040d441cc266be1973bd683aa013b3eb2cf'
POINT=0x817F0000
BASE=ROOT/'artifacts/trex/native33-selected-world100_size025-v2'
DONOR=ROOT/'artifacts/godzilla/native-gbowser-v1'


def zero_lock_native_contract(rom):
    expected={0x800D8448:0x0C03ADBB,0x800EB724:0x8C6202A0,0x800EB728:0x8C530000,
        0x800EB72C:0x8C540004,0x800EB730:0x56600003,0x800EB738:0x12800022,
        0x800EB784:0x0C03B379,0x800EB7C4:0x8FBF003C}
    S.need(all(rom.word(pc)==w for pc,w in expected.items()),'Actual zero-lock early-out/constructor caller/matrix-call words changed')
    return dict(actual_native_words={hex(pc):hex(w)for pc,w in expected.items()},
        zero_masks_skip_EB784_matrix_call_via_EB738_to_EB7C4=True,
        primary='artifacts/achilles/research/native/ftparam.c:2352',
        point_matrix_entry_required_only_after_genuine_point_queries=True)


def compose(output,profile,rom):
    """Real relocatable private seed; donor resources/ordered58 remain history."""
    manifest=S.read(DONOR/'manifest.json');files=manifest['fighter_files']
    original=MF.load(DONOR/files['main'],DONOR/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
    table=SSBtbl.fromROM(N64(rom.data));entry=table[0xA80]
    S.need(bytes(entry.extract('data'))==original.main and bytes(table[0xA81].extract('data'))==original.char,
        'Captured actual A80/A81 must match the preserved donor Main/character exactly')
    ids=[v[0]for v in struct.iter_unpack('>H',bytes(entry.idx))]
    requests=['${CHARACTER}'if v==0xA81 else f'0x{v:04X}'for v in ids]
    S.need(len(requests)==len(original.main_ext)==58,'Actual full ordered58 external dependencies required')
    reloc=JM.Relocator(original.main,files['main_int_head'],files['main_ext_head'],requests)
    rows=profile['joints'];char=bytearray(original.char);char.extend(bytes(-len(char)%4));desc=len(char);depth=[]
    for row in rows:
        i,p=row['index'],row['parent'];S.need(i==len(depth) and(p is None or 0<=p<i),'Own33 DFS parents invalid')
        depth.append(0 if p is None else depth[p]+1)
        v=row['bind_local_values']
        # DObjDesc stores T,R,S, while native channel arrays store R,T,S.
        char.extend(struct.pack('>II9f',depth[-1],0,*[v[k]for k in ('tx','ty','tz','rx','ry','rz','sx','sy','sz')]))
    char.extend(struct.pack('>I',MF.DOBJDESC_END));aux={}
    for name in ('mobjsubs','costume_matanim'):
        char.extend(bytes(-len(char)%4));aux[name]=len(char);char.extend(bytes(33*4))
    S.need(len(rows)==33 and len(char)<=S.CAP and char[:len(original.char)]==original.char,
        'Private descriptor-only seed must preserve donor prefix and native File cap')
    common=original.ptr_main(original.attr+MF.A_COMMONPARTS)
    S.need(common and common[0]=='main','Actual donor Main COMMON required')
    old_ext=list(original.main_ext)
    for detail in (0,1):
        at=common[1]+16*detail
        for delta,target in ((0,desc),(4,aux['mobjsubs']),(8,aux['costume_matanim'])):
            field=at+delta;idx=next(i for i,(f,t)in enumerate(reloc.ext)if f==field)
            S.need(requests[idx]=='${CHARACTER}','Own seed cannot retarget a foreign captured dependency')
            reloc.ext[idx]=(field,target)
        reloc.d[at+12]=0  # No DL or paired-render policy is proposed by this matrix seed.
    declared={JAT.A_SETUP:struct.pack('>2I',*profile['proposed_setup']),
        JAT.A_ANIMLOCK:struct.pack('>2I',*profile['proposed_animlock']),
        JAT.A_HIDDEN:b''.join(struct.pack('>4i',*r)for r in profile['proposed_hidden_controls_only'])+bytes(16),
        MF.A_MODELPARTS:bytes(37*4),JAT.A_TEXPARTS:bytes(8)}
    owned={}
    for attribute,data in declared.items():
        field=original.attr+attribute
        S.need(field in reloc.int and field not in original.main_ext,'Actual internal attribute container required')
        at=reloc.alloc(len(data),4);reloc.d[at:at+len(data)]=data;reloc.int[field]=at;owned[hex(attribute)]=at
    struct.pack_into('>f',reloc.d,original.attr,profile['own_Size'])
    main,ih,eh,lines=reloc.finish()
    S.need(lines==requests and list(MF.chain(main,eh))==old_ext and len(main)<=S.CAP,
        'Private seed changed dependency identities/order or native cap')
    (output/'main.bin').write_bytes(main);(output/'character.bin').write_bytes(char)
    (output/'main_reqlist.txt').write_text('\n'.join(lines+['END OF REQ LIST'])+'\n',encoding='utf-8')
    fighter=MF.load(output/'main.bin',output/'character.bin',ih,eh,files['char_int_head'])
    actual=JAT.joint_attrs(fighter)
    S.need(actual['joints']==33 and actual['setup']==profile['proposed_setup'] and actual['animlock']==[0,0] and
        actual['hidden']==profile['proposed_hidden_controls_only'] and actual['texture_parts']==[[0,0,0],[0,0,0]] and
        all(len(fighter.details[d]['joints'])==33 and
            [r.parent for r in fighter.details[d]['joints']]==[r['parent']for r in rows]for d in ('hi','lo')),
        'Independent actual Main reader disagrees with declared own33/controls/profile')
    return fighter,lines,dict(main_sha256=S.sha(output/'main.bin'),character_sha256=S.sha(output/'character.bin'),
        main_heads=[ih,eh],character_head=files['char_int_head'],actual_dependencies=ids,descriptor=desc,
        genuine33_NULL_auxiliary_arrays=aux,owned_Main_containers=owned,default_Size=MF.f32(fighter.main,fighter.attr),
        descriptor_only_no_GBI_source_body=True,donor_character_prefix_retained_unreachable_from_COMMON=True,
        old_skeleton_shield_effect_item_foot_and_other_donor_fields_unqualified=True,
        raw_donor58_dependency_identity_order_preserved=True)


def construct(rom,fighter,requests,detail):
    c=C.ConstructorMips(rom)
    S.need(rom.word(C.COSTUME_SCRATCH)==0x0000FFFF,'Actual captured costume scratch changed')
    c.map(C.COSTUME_SCRATCH,rom.block(C.COSTUME_SCRATCH,4));c.map(C.O,bytes(0x10000))
    main=bytearray(fighter.main)
    for field,target in fighter.main_int.items():struct.pack_into('>I',main,field,C.MAIN+target)
    unresolved=[]
    for (field,target),request in zip(fighter.main_ext.items(),requests):
        if request=='${CHARACTER}':struct.pack_into('>I',main,field,C.CHARACTER+target)
        else:unresolved.append(dict(field=field,request=request,not_consumed_or_substituted=True))
    char=bytearray(fighter.char)
    for field,target in fighter.char_int.items():struct.pack_into('>I',char,field,C.CHARACTER+target)
    c.map(C.MAIN,main);c.map(C.CHARACTER,char);c.map(C.MOTION,bytes(16));pools=C.Pools(c)
    c.write(C.O+0x84,C.FP);c.write(C.FP+4,C.O);c.write(C.FP+8,0x35)
    c.write(C.FP+0xE,detail,1);c.write(C.FP+0x10,0,1);c.write(C.FP+0x9C8,C.MAIN+fighter.attr);c.write(C.FP+0x190,0)
    c.r[29]-=0x100;c.r[3],c.r[4]=C.FP,C.O
    c.r[16],c.r[20],c.r[21],c.r[22]=0,C.MAIN+fighter.attr,C.FP,C.DESC_ARG;c.write(c.r[29]+0x60,C.O)
    try:
        c.run(0x800D8260,stop_at=0x800D8450,limit=1000000)
        # A zero animlock pair exits ftParamSetAnimLocks before its matrix
        # branch. Record the real constructor state before any assertion.
        observation=dict(native_entries={name:c.native_entries[pc]for name,pc in C.ENTRIES.items()},
            actual_pool_counts=dict(pools.counts),actual_native_stop_PC=c.pc,
            actual_constructor_graph=C.snapshot(c,pools))
        c.trex_actual_constructor_observation=observation
        S.need(c.native_entries[C.ENTRIES['setup_parts']]==c.native_entries[C.ENTRIES['SetAnimLocks']]==1 and
            c.native_entries[C.ENTRIES['FTParts_native_initialization']]==34 and
            pools.counts['allocate_DObj']==pools.counts['allocate_XObj']==34,
            'Actual setup/SetAnimLocks/all34 FTParts and object initialization must execute')
        lock=fighter.ptr_main(fighter.attr+JAT.A_ANIMLOCK)
        S.need(lock and lock[0]=='main' and struct.unpack_from('>2I',fighter.main,lock[1])==(0,0) and
            c.native_entries[C.ENTRIES['native_matrix']]==0 and
            set(observation['actual_constructor_graph']['nodes'])==set(range(4,37))|{0} and
            all(row['native_transform_mode']==0 for row in observation['actual_constructor_graph']['nodes'].values()),
            'Actual zero-lock constructor must preserve lazy mode0; no synthetic early matrix warmup')
        return c,pools,unresolved
    except BaseException as e:e.actual_constructor_cpu=c;raise


def install(rom,fighter,requests,detail,binary,head,flags):
    cpu,pools,unresolved=construct(rom,fighter,requests,detail);initial=C.snapshot(cpu,pools)
    anims=L.AnimPool(cpu);array,relocations=S.FT.pointer_array(binary,head);data=bytearray(binary)
    S.need(len(array)==33 and flags==8,'Actual selected33 ordinary program/own flags required')
    for field,target in relocations.items():struct.pack_into('>I',data,field,L.SCRIPT+target)
    cpu.map(L.SCRIPT,data);cpu.map(0x80130100,rom.block(0x80130100,0x74))
    cpu.write(C.FP+0x9CC,L.SCRIPT);cpu.float_at(C.FP+0xF8,0.);cpu.float_at(C.FP+0xFC,.25)
    saved=cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition
    try:
        cpu.r[29]-=0x100;cpu.r[16],cpu.r[17],cpu.r[14]=0,C.FP,C.MOTION
        cpu.write(C.MOTION+8,flags);cpu.write(cpu.r[29]+0x80,0)
        cpu.run(0x800E75B8,stop_at=0x800E766C,limit=500000)
        before=C.snapshot(cpu,pools);nodes=before['nodes'];order=[]
        def walk(game):
            S.need(game in nodes and game not in order,'Actual native parser tree foreign/cyclic')
            order.append(game);child=nodes[game]['child']
            while child is not None:walk(child);child=nodes[child]['next']
        top=nodes[0]['child'];S.need(top is not None and nodes[top]['next']is None,'Actual native TopN must have one pre-loader child')
        walk(top);S.need(order==list(range(4,37)),'Observed own33 parser order differs; do not pad/drop/force control nodes')
        cpu.write(cpu.r[29]+0x84,C.MAIN+fighter.attr);cpu.write(cpu.r[29]+0x90,C.O)
        cpu.write(cpu.r[29]+0x98,0);cpu.float_at(cpu.r[29]+0x9C,.25);cpu.write(cpu.r[29]+0xA0,0)
        cpu.run(0x800E766C,stop_at=0x800E78A8,limit=700000)
        loaded=L.state(cpu,pools,anims);cpu.run(0x800E07D4,a0=C.O,limit=700000)
        return cpu,pools,anims,dict(initial=initial,pre_loader=before,actual_parser_order=order,
            actual_NULL_program_games=[g for g,start in zip(order,array)if start is None],loaded_before_first_player=loaded,
            after_first_player=L.state(cpu,pools,anims),actual_motion_flags=flags,entry_frame=0.,entry_speed=.25,
            unresolved_donor_resources_not_consumed_or_fabricated=unresolved)
    except BaseException as e:
        # Capture the true native call frame before the fixture's finally
        # restores constructor GPR/FPR values. No native state is changed.
        if not hasattr(cpu,'actual_fault_context'):
            cpu.actual_fault_context=fault_context(cpu,'own33 native loader/first player BEFORE fixture register restore')
        e.actual_constructor_cpu=cpu
        e.actual_pre_restore_fault_context=cpu.actual_fault_context
        raise
    finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved


def native_point(cpu,node,point):
    saved=cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition,cpu.pc
    try:
        for i,v in enumerate(point):cpu.float_at(POINT+i*4,float(v))
        cpu.r[5]=POINT;cpu.run(0x800EDF24,a0=node,limit=500000)
        result=np.asarray([cpu.float_at(POINT+i*4)for i in range(3)])
        S.need(np.isfinite(result).all(),'Actual native point returned nonfinite values')
        return result
    except BaseException as e:
        if not hasattr(cpu,'actual_fault_context'):
            cpu.actual_fault_context=fault_context(cpu,'own33 native point BEFORE fixture register/PC restore')
        e.actual_constructor_cpu=cpu
        e.actual_pre_restore_fault_context=cpu.actual_fault_context
        raise
    finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition,cpu.pc=saved


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole resource lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='trex-actual-own33-neutral-matrix-point-smoke-v3',completed=False,pass_world2=False,
        actual_native33_full866_positive=None,full_model_cache_display_or_functional_positive=None,installed=False,cases=[])
    cpu=None
    try:
        ready=S.read(a.readiness)
        S.need(all(S.sha(ROOT/k)==h for k,h in ready['helper_sha256'].items()) and
            all(S.sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),'Exact real33 smoke freeze changed')
        proof=S.read(BASE/'selected-native33-fit.json');profile=S.read(BASE/'profile.json');review=S.read(BASE/'root-fit-review-v1.json')
        S.need(S.sha(BASE/'selected-native33-fit.json')==ACTUAL_SCENE_V2_FIT_SHA256 and
            S.sha(BASE/'root-fit-review-v1.json')==ACTUAL_SCENE_V2_ROOT_REVIEW_SHA256 and
            proof['pass_selected866_combined_world2'] and review['neutral_source_fit_visually_accepted'] and profile['own_Size']==.25 and
            S.sha(BASE/'profile.json')==proof['profile_sha256'] and S.sha(BASE/'source-native33-quarters.npz')==proof['quarter_archive_sha256'],
            'Actual source866 and neutral visual review required; this is not a native-positive pin')
        S.need(S.sha(ROM)==ROM_SHA,'Actual captured native ROM changed');rom=L.LoaderRom(ROM);result['ANIM_NULL']=L.literal_proof(rom)
        result['zero_lock_native_contract']=zero_lock_native_contract(rom)
        old_dir=ROOT/'artifacts/trex/native33-neutral-smoke-v1';old_failure=S.read(old_dir/'native33-neutral-smoke.json')
        S.need(S.sha(old_dir/'native33-neutral-smoke.json')==FAILED_NATIVE_V1_SHA256 and
            not old_failure['completed'] and not old_failure['pass_world2'] and old_failure['cases']==[] and
            old_failure['fault_context']['pc']=='0x800d8450','Preserved actual first constructor-observer failure required')
        fighter,requests,seed=compose(a.output,profile,rom);result['descriptor_only_seed']=seed
        S.need(all(S.sha(a.output/name)==S.sha(old_dir/name)for name in('main.bin','character.bin','main_reqlist.txt')),
            'Staged observer repair changed actual seed files; source/ABI/Size/descriptor/relocation edits are not authorized')
        archive=np.load(BASE/'source-native33-quarters.npz');owners=archive['owner_indices'];q=archive['int16_vertices'];rows=profile['joints']
        S.need(owners.shape==(1388,) and q.shape==(1388,3) and len(set(owners))==31 and np.abs(q).max()<=32767,
            'All actual1388 int16 source vertices/31 retained weighted owners required')
        lookup=PrimaryLookup(rom.data);rest=np.asarray([[r['bind_local_values'][k]for k in S.JA.EDITABLE]for r in rows])
        for detail in (1,2):
            for slot,index in (('IDLE',0),('FIVE_GUN',481)):
                info=proof['clips'][slot];binary=(BASE/'animations'/(slot+'.bin')).read_bytes()
                S.need(S.sha(BASE/'animations'/(slot+'.bin'))==info['sha256'],'Original selected source packet changed')
                result['active_case']=dict(detail=detail,slot=slot,tick=0.)
                cpu,pools,anims,entry=install(rom,fighter,requests,detail,binary,info['internal_head'],profile['proposed_animation_flags'])
                result['active_actual_constructor_observation']=cpu.trex_actual_constructor_observation
                result['active_actual_loader_entry']=entry
                S.write(a.output/'native33-neutral-smoke.json',result)
                pointers=L.pointers(cpu,pools);cpu.map(POINT,bytes(16));before=L.state(cpu,pools,anims)
                for node in pointers.values():native_point(cpu,node,(0,0,0))
                graph=L.state(cpu,pools,anims)['graph'];nodes=graph['nodes']
                result['active_actual_point_graph']=graph
                result['active_actual_native_entries']={name:cpu.native_entries[pc]for name,pc in C.ENTRIES.items()}
                S.write(a.output/'native33-neutral-smoke.json',result)
                S.need(cpu.native_entries[C.ENTRIES['native_matrix']]>0,
                    'Real prescribed point queries must execute native matrix construction; no helper call or result substitute')
                S.need(set(nodes)==set(range(4,37))|{0},'Real constructor/post-load own33 pointers/control presence changed')
                expected=S.decoded_clip(binary,info['internal_head'],rest,1)[0]
                actual=np.asarray([words(nodes[i+4]['local_TRS_words'])for i in range(33)])
                reader_delta=float(np.abs(actual-expected).max());S.need(reader_delta<=1e-4,'Actual native initial channels differ from independent reader1e-4')
                local={game:local_from_snapshot(row)for game,row in nodes.items()};matrix_parity=[]
                for game,row in nodes.items():
                    predicted=local_matrix(words(row['local_TRS_words']),lookup)
                    native=local[game];delta=float(np.abs(native-predicted).max())
                    matrix_parity.append(dict(game=game,mode=row['native_transform_mode'],maximum_component_difference=delta,
                        native_matrix_words=row['native_local_matrix_words'],primary_lookup_predicted=predicted.tolist()))
                string_graph={str(k):v for k,v in nodes.items()};source=archive['source_world'][index]
                source=(np.column_stack((source,np.ones(1388)))@np.asarray(profile['reference_authoring_to_model']).T)[:,:3]
                maximum=0.;worst=None;direct=[];parity=0.
                for vertex,(owner,point,truth)in enumerate(zip(owners,q,source)):
                    game=int(owner)+4;value=native_point(cpu,pointers[game],point)
                    independent=sequential_point(string_graph,local,game,point);difference=float(np.abs(value-independent).max())
                    parity=max(parity,difference);error=float(np.linalg.norm(value-truth)*profile['own_Size'])
                    row=dict(vertex=vertex,owner=int(owner),game=game,packed_local=point.tolist(),source_native=truth.tolist(),
                        actual_native_point=value.tolist(),source_world_error=error,primary_ancestor_component_difference=difference)
                    direct.append(row)
                    if error>maximum:maximum=error;worst=row
                after=L.state(cpu,pools,anims)
                result['active_actual_points']=dict(maximum_source_world_error=maximum,worst=worst,
                    actual_primary_point_delta=parity,actual_direct_point_rows=direct,actual_matrix_diagnosis=matrix_parity,
                    actual_reader_delta=reader_delta)
                S.write(a.output/'native33-neutral-smoke.json',result)
                S.need(before['graph']['nodes'].keys()==after['graph']['nodes'].keys() and
                    all(all(before['graph']['nodes'][g][k]==after['graph']['nodes'][g][k]for k in
                        ('parent','child','next','prev','local_TRS_words','flags','AObjs','script_cursor','wait_word','frame_word','XObjs'))
                        for g in before['graph']['nodes']), 'Point queries changed native graph/channel/program/clock ownership')
                S.need(parity<=1e-4 and not any(pc in cpu.traps for pc in (0x800EDF24,0x800ECDE4,0x800C7840,0x800C78B8,0x800E07D4,0x800E766C)),
                    'Actual native point/lookup/matrix/player may not be replaced, and primary point comparison must hold')
                case=dict(detail=detail,slot=slot,tick=0.,actual_entry=entry,actual_cached_graph=graph,source_vertices=1388,weighted_owners=31,
                    actual_direct_point_rows=direct,maximum_source_world_error=maximum,worst=worst,world_bound=2.,
                    actual_reader_delta=reader_delta,actual_primary_point_delta=parity,actual_matrix_diagnosis=matrix_parity,
                    actual_native_entries=dict(cpu.native_entries),actual_native_traps=[hex(pc)for pc in sorted(cpu.traps)])
                result['cases'].append(case);S.write(a.output/'native33-neutral-smoke.json',result)
        result.update(completed=True,pass_world2=all(c['maximum_source_world_error']<=2. for c in result['cases']),
            actual_native_constructor_loader_first_player_point_executed=True,actual_source_scene_positive=ACTUAL_SCENE_V2_FIT_SHA256,
            actual_native_Size_pipeline_executed=False,explicit_Size_once=.25,
            own33_default_descriptor_MObj_part_fixtures_are_real_seed_file_data=True,
            source_poses_UV_pixels_weights_or_old_packets_changed=False,native_neutral_regrid_or_endpoint_patch_adopted=False,
            next_required='Bind subsequent inverse-bind/grid candidate to these actual native matrices; complete source GBI/pixels/cache/Main/866 remain separate',
            helper_sha256=S.sha(__file__))
        S.need(all(S.sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),'Smoke modified a protected input')
        S.write(a.output/'native33-neutral-smoke.json',result)
        S.need(result['pass_world2'],'Actual selected neutral native world2 failed; preserve original packets and all measured negative points')
    except BaseException as error:
        cpu=getattr(error,'actual_constructor_cpu',cpu)
        if cpu is not None:
            result['fault_context']=getattr(error,'actual_pre_restore_fault_context',None) or getattr(cpu,'actual_fault_context',None) or fault_context(cpu,'own33 constructor/ordinary first player/direct point smoke')
            result['fault_context_captured_before_fixture_register_restore']=hasattr(error,'actual_pre_restore_fault_context')
            result['actual_native_entries_at_failure']={name:cpu.native_entries[pc]for name,pc in C.ENTRIES.items()}
            if hasattr(cpu,'trex_actual_constructor_observation'):
                result['active_actual_constructor_observation']=cpu.trex_actual_constructor_observation
        result['exception']=traceback.format_exc();S.write(a.output/'native33-neutral-smoke.json',result);raise


if __name__=='__main__':main()
