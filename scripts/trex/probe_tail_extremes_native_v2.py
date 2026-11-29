"""Real native Idle30/90 tail diagnosis using the unchanged original packets.

One ordinary high-detail install, continuous quarter playback, twenty native
point calls. No source, packet, seed, binding, mode or matrix edits.
"""
import argparse,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import jointattrs as JAT
from scripts.trex import native33_selected as S
from scripts.trex import probe_selected_native33_v3 as P
from scripts.trex import constructor_loader_fixture_v3 as L
from scripts.trex import regrid_actual_native33_v2 as G
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.dragonite.diagnose_native_bind_v1 import PrimaryLookup,local_matrix,local_from_snapshot,sequential_point,words
from scripts.rodman.kit_native_fixture import fault_context

NEUTRAL=ROOT/'artifacts/trex/native33-neutral-smoke-v3'
NEUTRAL_SHA='4749546f042fcb8570dfa751b091d01477bd8935b6cdf1e4059ccf5e694c1461'
GRID=ROOT/'artifacts/trex/balanced-native-static-grid-v1/grid-study.json'
GRID_SHA='7d1648fcae6bcf30d73eff1f976fb61460fe611bd733e154376ae77bf68c9352'
FINITE=ROOT/'artifacts/trex/balanced-grid-tail-scoring-witness-v1/tail-scoring-diagnosis.json'
FINITE_SHA='2598207f536e1fc125b1cc71025aff258ba8e8d325539f6c5fb1366548600a6f'
TICKS=(30.,90.);VERTEX=988;BASIS_OWNERS=(31,32)
KEYS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')

def native_basis(cpu,node):
    origin=P.native_point(cpu,node,(0,0,0))
    return np.column_stack([P.native_point(cpu,node,p)-origin for p in np.eye(3)]),origin

def frozen(ready):
    S.need(all(S.sha(ROOT/p)==h for p,h in ready['helper_sha256'].items())and
        all(S.sha(p)==h for p,h in ready['actual_input_RAW_sha256'].items()),'Exact tail-witness source/helper inputs changed')

def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='trex-real-native-original-grid-tail-Idle30-90-diagnosis-v2',measurement_completed=False,
        pass_selected_world2=False,native_full866_positive=None,new_grid_positive=None,
        model_or_File_or_functional_or_GPU_positive=None,source_or_packet_or_seed_or_binding_changed=False,
        descriptor_input=8,descriptor_comparison_performed=False,detail=1,rows=[],actual_native_point_calls=0)
    def save():S.write(a.output/'native-tail-extremes.json',result)
    cpu=None
    try:
        ready=S.read(a.readiness);frozen(ready)
        neutral=S.read(NEUTRAL/'native33-neutral-smoke.json');failed=S.read(GRID)
        S.need(S.sha(NEUTRAL/'native33-neutral-smoke.json')==NEUTRAL_SHA and neutral['completed']and not neutral['pass_world2']and len(neutral['cases'])==4 and
            S.sha(GRID)==GRID_SHA and failed['completed']and not failed['pass_primary866_prediction']and len(failed['rows'])==866,
            'Preserved complete native4case and full866 fit negatives required')
        finite=S.read(FINITE)
        S.need(S.sha(FINITE)==FINITE_SHA and finite['completed']and finite['actual_two_vertices866_each_scored']and
            not finite['native_executed']and finite['original_full866_receipt_still_negative']and
            finite['actual_failed_fit_sha256']==GRID_SHA and [r['vertex']for r in finite['vertices']]==[988,1244],
            'Actual bounded two-vertex866 finite-family diagnosis required; no new fit inferred')
        result['actual_finite_family_diagnosis_sha256']=FINITE_SHA
        proof=S.read(P.BASE/'selected-native33-fit.json');profile=S.read(P.BASE/'profile.json')
        S.need(S.sha(P.BASE/'selected-native33-fit.json')==P.ACTUAL_SCENE_V2_FIT_SHA256 and
            S.sha(P.BASE/'root-fit-review-v1.json')==P.ACTUAL_SCENE_V2_ROOT_REVIEW_SHA256 and
            S.sha(P.BASE/'profile.json')==proof['profile_sha256']and S.sha(P.BASE/'source-native33-quarters.npz')==proof['quarter_archive_sha256']and
            profile['own_Size']==.25 and profile['variant']=='WORLD100_SIZE025' and profile['world_units_per_source_unit']==1091.622990330702 and len(profile['joints'])==33,
            'Actual unchanged WORLD100/Size.25/source33 reference required')
        archive=np.load(P.BASE/'source-native33-quarters.npz',allow_pickle=False)
        owners=archive['owner_indices'];packed=archive['int16_vertices'][VERTEX].copy();floating=archive['local_vertices'][VERTEX].copy()
        S.need(owners.shape==(1388,)and len(set(owners))==31 and int(owners[VERTEX])==32 and packed.tolist()==[1223,577,0]and
            archive['native_local_channels'].shape==archive['decoded_local_channels'].shape==(866,33,9),
            'Original1388/31/33/vertex988/local-grid correspondence required')
        seed=neutral['descriptor_only_seed']
        for name,key in(('main.bin','main_sha256'),('character.bin','character_sha256')):
            S.need(S.sha(NEUTRAL/name)==seed[key],'Actual original matrix-only seed changed')
        fighter=MF.load(NEUTRAL/'main.bin',NEUTRAL/'character.bin',*seed['main_heads'],seed['character_head'])
        requests=(NEUTRAL/'main_reqlist.txt').read_text().splitlines();S.need(requests.pop()=='END OF REQ LIST','Original exact request list required')
        attrs=JAT.joint_attrs(fighter)
        S.need(attrs['joints']==33 and attrs['animlock']==[0,0]and attrs['setup']==profile['proposed_setup']and
            attrs['hidden']==profile['proposed_hidden_controls_only']and MF.f32(fighter.main,fighter.attr)==.25,
            'Actual seed33/zero locks/own hidden controls/Size must remain exact')
        binary_path=P.BASE/'animations/IDLE.bin';binary=binary_path.read_bytes();clip=proof['clips']['IDLE']
        S.need(S.sha(binary_path)==clip['sha256']=='34b264d681583cdcec9205d0a73bc59c6f4f89eeafc340f32bda7fa9229cce1b'and
            S.sha(P.BASE/'animations/FIVE_GUN.bin')==proof['clips']['FIVE_GUN']['sha256']and clip['frame_intervals']==120 and clip['loop']and profile['proposed_animation_flags']==8,
            'Both original RawFloat32 packets and original binding8 remain immutable')
        rest=np.asarray([[r['bind_local_values'][k]for k in KEYS]for r in profile['joints']])
        independent=S.decoded_clip(binary,clip['internal_head'],rest,361)
        rom=L.LoaderRom(P.ROM);lookup=PrimaryLookup(rom.data)
        result['actual_format32_dependency']=L.literal_proof(rom);result['actual_zero_lock_contract']=P.zero_lock_native_contract(rom)
        expected={0x800E7848:0x30820001,0x800E7864:0x0C03ADBB,0x800E7880:0x0C03ADFD,0x800E78A4:0xA22B0190}
        S.need(all(rom.word(pc)==v for pc,v in expected.items()),'Actual loader low-bit Set/Clear/store fragment changed')
        result['actual_native_transition_words']={hex(pc):hex(rom.word(pc))for pc in range(0x800E7848,0x800E78A8,4)}
        cpu,pools,anims,entry=P.install(rom,fighter,requests,1,binary,clip['internal_head'],8)
        cpu.map(P.POINT,bytes(16));pointers=L.pointers(cpu,pools)
        counts=Counter();ordinary=cpu.ordinary
        def observed(pc):
            if pc in(0x800E07D4,0x800EDF24,0x800ECDE4,0x800EB6EC,0x800EB7F4):counts[pc]+=1
            return ordinary(pc)
        cpu.ordinary=observed
        result['actual_native_install_entry']=entry
        result['readonly_entry_observer_attached_after_original_install']=True
        result['actual_Main_attributes']=attrs;result['original_packed_local']=packed.tolist();result['original_unrounded_local']=floating.tolist()
        result['preserved_neutral_negative_sha256']=NEUTRAL_SHA;result['preserved_full866_grid_negative_sha256']=GRID_SHA
        S.need(set(pointers)==set(range(4,37))|{0}and not any(pc in cpu.traps for pc in
            (0x800E07D4,0x800E766C,0x800EDF24,0x800ECDE4,0x800C7840,0x800C78B8)),'Native path or graph was substituted')
        for quarter in range(1,361):
            cpu.run(0x800E07D4,a0=C.O,limit=700000)
            if quarter not in(120,360):continue
            tick=quarter/4;before=L.state(cpu,pools,anims);nodes=before['graph']['nodes']
            S.need(before['graph']['motion_flags']==8,'Actual installed binding changed')
            for game in entry['actual_parser_order']:
                node=pointers[game]
                if game in entry['actual_NULL_program_games']:
                    loaded=entry['loaded_before_first_player']['graph']['nodes'][game]
                    S.need(cpu.read(node+0x7C)==loaded['frame_word']and cpu.read(node+0x6C)==0 and
                        [cpu.read(node+off)for off in L.Original.TRS]==loaded['local_TRS_words'],
                        'Actual trueNULL clock/rest must remain unchanged')
                else:S.need(cpu.float_at(node+0x7C)==tick and cpu.read(node+0x78)==0x3E800000,'Actual active native quarter clock/speed differs')
            actual=np.asarray([words(nodes[g+4]['local_TRS_words'])for g in range(33)])
            scalar=float(np.abs(actual-independent[quarter]).max());S.need(scalar<=1e-4,'Actual native channels differ from independent raw stream')
            source_channel_delta=float(np.abs(independent[quarter]-archive['native_local_channels'][quarter]).max())
            truth=(np.asarray(profile['reference_authoring_to_model'])@np.r_[archive['source_world'][quarter,VERTEX],1])[:3]
            got=P.native_point(cpu,pointers[36],packed);floated=P.native_point(cpu,pointers[36],floating)
            bases=[]
            for owner in BASIS_OWNERS:
                basis,origin=native_basis(cpu,pointers[owner+4]);bases.append(dict(owner=owner,origin=origin.tolist(),basis=basis.tolist(),actual_native_calls=4))
            result['actual_native_point_calls']+=10
            after=L.state(cpu,pools,anims);after_nodes=after['graph']['nodes'];graph={str(g):r for g,r in after_nodes.items()}
            ancestry=[];game=36
            while True:
                row=after_nodes[game];native=local_from_snapshot(row);values=words(row['local_TRS_words']);predicted=local_matrix(values,lookup)
                S.need(np.array_equal(native,predicted),'Actual tail-ancestor matrix differs from exact primary LUT math')
                ancestry.append(dict(game=game,owner=game-4 if game>=4 else None,name=profile['joints'][game-4]['name']if game>=4 else 'actual_TopN',
                    actual_scalar_words=row['local_TRS_words'],actual_cached12_words=row['native_local_matrix_words'],
                    actual_mode_before=nodes[game]['native_transform_mode'],actual_mode_after=row['native_transform_mode'],
                    native_primary_matrix_numeric_exact=True,
                    primary_sin=[lookup.value(v)[1]for v in values[:3]],primary_cos=[lookup.value(v,True)[1]for v in values[:3]]))
                if row['parent']=='GObj-root':break
                game=row['parent']
            local={r['game']:local_from_snapshot(after_nodes[r['game']])for r in ancestry}
            analytic={r['game']:local_matrix(words(after_nodes[r['game']]['local_TRS_words']))for r in ancestry}
            primary_p=sequential_point(graph,local,36,packed);primary_f=sequential_point(graph,local,36,floating)
            parity=max(float(np.abs(primary_p-got).max()),float(np.abs(primary_f-floated).max()))
            S.need(parity<=1e-4,'Real packed/float tail points disagree with independent primary ancestor route')
            continuous_p=sequential_point(graph,analytic,36,packed);continuous_f=sequential_point(graph,analytic,36,floating)
            for game,node in nodes.items():
                S.need(all(node[k]==after_nodes[game][k]for k in('parent','child','next','prev','local_TRS_words','flags','AObjs','script_cursor','wait_word','frame_word','XObjs')),
                    'Native query changed graph, channels or animation ownership')
            row=dict(slot='IDLE',tick=tick,vertex=VERTEX,owner=32,actual_GObj_clock_word=before['GObj_frame_word'],
                actual_active_DObj_clock_words={g:node['frame_word']for g,node in nodes.items()},
                actual_native_packed=got.tolist(),actual_native_float_local=floated.tolist(),actual_source_native=truth.tolist(),
                actual_packed_world_error=float(np.linalg.norm(got-truth)*.25),actual_float_motion_world_error=float(np.linalg.norm(floated-truth)*.25),
                actual_packed_vs_float_world=float(np.linalg.norm(got-floated)*.25),
                continuous_packed_world_error=float(np.linalg.norm(continuous_p-truth)*.25),
                continuous_float_world_error=float(np.linalg.norm(continuous_f-truth)*.25),
                actual_native_LUT_vs_continuous_same_float_local_world=float(np.linalg.norm(floated-continuous_f)*.25),
                independent_stream_scalar_maximum=scalar,independent_stream_vs_saved_source_scalar=source_channel_delta,
                actual_primary_point_component_delta=parity,actual_ancestor_LUT_and_cache=ancestry,
                actual_native_bases=bases,actual_before_query=before,actual_after_query=after,
                actual_native_SetAnimLocks_calls=cpu.native_entries[C.ENTRIES['SetAnimLocks']],
                actual_native_ClearAnimLocks_calls=cpu.native_entries[C.ENTRIES['ClearAnimLocks']])
            result['rows'].append(row);save()
        S.need(len(result['rows'])==2 and counts[0x800E07D4]==360 and counts[0x800EDF24]==20 and
            result['actual_native_point_calls']==20,'Exactly two original opposite extrema and360 real updates/20 native queries required')
        frozen(ready)
        result.update(measurement_completed=True,pass_selected_world2=all(max(r['actual_packed_world_error'],r['actual_float_motion_world_error'])<=2 for r in result['rows']),
            explicit_Size_once=.25,world_bound=2.,scalar_bound=1e-4,primary_component_bound=1e-4,
            actual_observed_native_entries_after_install={hex(pc):n for pc,n in counts.items()},
            actual_source1388_faces2526_weights31_profile33_preserved=True,
            selected2rows_are_not_full866_or_native33_acceptance=True,helper_sha256=S.sha(__file__),
            exit0_is_diagnosis_only=True)
        save()
    except BaseException as error:
        cpu=getattr(error,'actual_constructor_cpu',cpu)
        result['exception']=traceback.format_exc()
        if cpu is not None:result['actual_fault_before_outer_cleanup']=getattr(cpu,'actual_fault_context',None)or fault_context(cpu,'Tail witness actual native fault')
        save();raise

if __name__=='__main__':main()
