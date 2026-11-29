"""Narrow native-Float32/LUT endpoint representation study, not native proof.

Search uses actual negative packet words and captured primary lookup bytes.
Packet candidate generation is held for literal actual sceneV2 acceptance.
Only semantic Right-spin rx value fields may change; no rate/control/time edits.
"""
import argparse
import os
from pathlib import Path
import sys
import math
import struct
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import native33_selected as S
from scripts.trex.source_return_observer_v1 import SourceReturnObserver
from scripts.trex.diagnose_selected_scene_v1 import ROM,ROM_SHA,FAILED_SHA
from scripts.dragonite.diagnose_native_bind_v1 import PrimaryLookup,local_matrix

ACTUAL_SCENE_V2_FIT_SHA256='0517fc02588d8d85ec8bf9a4f912f1ca41e1fcfb4648f0c1cb3fd71e38e5090b'
ACTUAL_SCENE_V2_ROOT_REVIEW_SHA256='a719c1e4bb94ab68daddea11badaab97f2a81e47143a72675aadf85f746a1157'
ACTUAL_NATIVE33_ENDPOINT_PROOF_SHA256=None
ROLE='TrexRotaryR_Spin'


def word(value):return struct.unpack('>I',struct.pack('>f',float(np.float32(value))))[0]
def value(bits):return struct.unpack('>f',struct.pack('>I',int(bits)))[0]


def signature(lookup,angle):
    sin,si=lookup.value(np.float32(angle));cos,ci=lookup.value(np.float32(angle),True)
    return dict(sin_word=word(sin),cos_word=word(cos),sin=si,cos=ci)


def fields(data,script):
    """Finite actual32 DObj command fields; no byte-pattern scanning."""
    at=script;clock=0;result=[];control=[]
    for _ in range(100000):
        S.need(at%4==0 and 0<=at<=len(data)-4,'Finite native32 script escaped actual File')
        command=S.MF.u32(data,at);op=command>>25;flags=command>>15&0x3FF;payload=command&0x7FFF
        control.append(dict(field=at,word=command,op=op,flags=flags,payload=payload,command_clock=clock))
        at+=4
        if op==0:return result,control
        S.need(op in (2,3,4,5,6,7,8,9,10,11,12),'Expected finite ordinary own32 program; no unknown/jump/loop/path skip')
        if op in (3,4,5,6,7,8,9,10,11):
            for track in range(10):
                if flags>>track&1:
                    S.need(at+4<=len(data),'Truncated actual native32 payload')
                    if op!=7:result.append(dict(field=at,track=track,word=S.MF.u32(data,at),op=op,
                        command_clock=clock,target_clock=clock+payload))
                    at+=4
                    if op in (5,6):at+=4
        if op in (2,3,5,8,10):clock+=payload
    raise ValueError('Actual finite script has no bounded END')


def negative(base):
    proof,profile=S.read(base/'selected-native33-fit.json'),S.read(base/'profile.json')
    S.need(S.sha(base/'selected-native33-fit.json')==FAILED_SHA and proof['measurements_completed'] and not proof['pass_selected866_combined_world2'],
           'Preserved actual failed preferred packet source required')
    S.need(S.sha(ROM)==ROM_SHA,'Actual primary ROM lookup changed')
    rows=profile['joints'];rest=np.asarray([[r['bind_local_values'][k]for k in S.JA.EDITABLE]for r in rows])
    data=(base/'animations/FIVE_GUN.bin').read_bytes();info=proof['clips']['FIVE_GUN']
    S.need(S.sha(base/'animations/FIVE_GUN.bin')==info['sha256'],'Actual negative finite packet changed')
    decoded=S.decoded_clip(data,info['internal_head'],rest,773)
    joint=next(r['index']for r in rows if r['name']==ROLE);lookup=PrimaryLookup(ROM.read_bytes())
    start=np.float32(decoded[0,joint,0]);end=np.float32(decoded[384,joint,0]);target=signature(lookup,start)
    candidates=[]
    for center,label in ((start,'start'),(end,'end')):
        for direction in (-1,1):
            current=center
            for steps in range(65):
                if steps:current=np.nextafter(current,np.float32(-np.inf if direction<0 else np.inf))
                sig=signature(lookup,current);match=(sig['sin_word'],sig['cos_word'])==(target['sin_word'],target['cos_word'])
                candidates.append(dict(at=label,signed_ULP_steps=steps*direction,word=word(current),angle=float(current),
                    delta_from_original=float(current-center),matches_initial_sin_cos_words=match,signature=sig))
    found=[r for r in candidates if r['at']=='end'and r['matches_initial_sin_cos_words']]
    S.need(found,'No bounded neighboring endpoint word matches actual initial lookup words')
    chosen=min(found,key=lambda r:(abs(r['signed_ULP_steps']),abs(r['delta_from_original']),r['word']))
    plateau=384;bits=np.asarray(decoded[:,joint,0],np.float32).view(np.uint32)
    while plateau and bits[plateau-1]==word(end):plateau-=1
    S.need(plateau==320 and np.all(bits[plateau:]==word(end)),'Actual finite plateau/time/hold differs; no assumed endpoint')
    array,_=S.FT.pointer_array(data,info['internal_head']);values,control=fields(data,array[joint])
    selected=[r for r in values if r['track']==0 and r['word']==word(end)]
    S.need(selected and all(r['target_clock']>=plateau/4 for r in selected),'Equal old words occur outside actual plateau; require narrower semantic selection')
    return proof,profile,data,rest,decoded,dict(schema='trex-actual-f32-primary-LUT-endpoint-neighbor-search-v1',
        negative_receipt_sha256=FAILED_SHA,negative_packet_sha256=info['sha256'],joint=joint,role=ROLE,
        actual_start_word=word(start),actual_end_word=word(end),initial_signature=target,chosen_endpoint=chosen,
        actual_plateau_start_tick=plateau/4,actual_finite_hold_last_tick=(len(decoded)-1)/4,
        actual_semantic_rx_value_fields=selected,unchanged_command_control_words=control,all_neighbors=candidates,
        native_CPU_executed=False,candidate_packet_emitted=False,source_or_actions_changed=False)


def lut_fk(rows,values,lookup):
    result=[]
    for row,v in zip(rows,values):
        local=np.asarray(local_matrix(np.asarray(v,np.float32),lookup),np.float32)
        result.append(local if row['parent']is None else result[row['parent']]@local)
    return np.asarray(result,np.float32)


def study(base,scene_proof,scene_sha,output):
    S.need(ACTUAL_SCENE_V2_FIT_SHA256 is not None and scene_sha==ACTUAL_SCENE_V2_FIT_SHA256 and S.sha(scene_proof)==scene_sha,
           'Literal actual full sceneV2 pass required; no future-positive pin')
    scene=S.read(scene_proof)
    review_path=scene_proof.parent/'root-fit-review-v1.json';review=S.read(review_path)
    S.need(S.sha(review_path)==ACTUAL_SCENE_V2_ROOT_REVIEW_SHA256 and
        review['actual_fit_sha256']==scene_sha and review['all866_source_world_codec_saved_scene_guards_pass'] and
        review['source97x43_and3_Actions_preserved'] and review['both_packets_RAW_equal_failed_preferred'] and
        review['front_side_personally_reviewed'] and review['neutral_source_fit_visually_accepted'],
        'Actual root neutral-only sourceV2 fit review required')
    S.need(scene['measurements_completed'] and scene['pass_selected866_combined_world2'] and scene['variant']=='WORLD100_SIZE025' and
        scene['actual2_packets_RAW_equal_failed_preferred'] and S.sha(scene['candidate'])==scene['candidate_sha256'],
        'Actual unchanged preferred source866/bind/readback/program proof required before endpoint candidate')
    proof,profile,data,rest,old,search=negative(base);rows=profile['joints'];joint=search['joint'];newword=search['chosen_endpoint']['word']
    archive=np.load(base/'source-native33-quarters.npz');fresh=np.load(scene_proof.parent/'source-native33-quarters.npz')
    S.need(set(archive.files)==set(fresh.files) and all(np.array_equal(archive[k],fresh[k])for k in archive.files),
        'Scene-only repair changed source/native math arrays or keys; no silent old-source rebase')
    patched=bytearray(data);allowed=set()
    for entry in search['actual_semantic_rx_value_fields']:
        struct.pack_into('>I',patched,entry['field'],newword);allowed.update(range(entry['field'],entry['field']+4))
    changed={i for i,(a,b)in enumerate(zip(data,patched))if a!=b}
    S.need(changed and changed<=allowed and len(data)==len(patched),'Packet changes escaped actual semantic Right-rx plateau values')
    old_array,old_ptr=S.FT.pointer_array(data,proof['clips']['FIVE_GUN']['internal_head'])
    new_array,new_ptr=S.FT.pointer_array(patched,proof['clips']['FIVE_GUN']['internal_head'])
    _,newcontrols=fields(patched,new_array[joint])
    S.need(old_array==new_array and old_ptr==new_ptr and newcontrols==search['unchanged_command_control_words'],
           'Actual File relocation/header/control words/time changed')
    author=S.read(ROOT/'artifacts/trex/source-motion-v3/authoring.json');rig=author['preserved_assets']['rigs']['TrexAuthoringRig43']
    observer=SourceReturnObserver(rows,np.asarray(profile['candidate_authoring_to_model']),np.asarray(rig['world']),
        {n:np.asarray(r['matrix'])for n,r in rig['bones'].items()})
    lookup=PrimaryLookup(ROM.read_bytes());reference=archive['source_world'];owners=archive['owner_indices'];q=archive['int16_vertices']
    reference_conversion=np.asarray(profile['reference_authoring_to_model']);size=profile['own_Size'];scale=profile['model_units_per_source_unit']
    actual_axes=S.read(ROOT/'artifacts/trex/source-motion-audit-v3/source-motion-audit.json')['actual_source_spin_axes']
    maxima=dict(candidate_vs_old_scalar=0.,typed_source_scalar=0.,source_native_scalar_raw_diagnostic=0.,local_source_translation=0.,
        local_source_rotation_scale=0.,continuous_world=0.,primary_LUT_world=0.,old_primary_LUT_world=0.,
        candidate_vs_old_primary_LUT_world=0.)
    records=[];cursor=0;windings={};period=[];lut_return=dict(translation_source_units=0.,rotation_scale_dimensionless=0.)
    def source_lookup_bases(values):
        return np.asarray([h@observer.rest_inverse[i]@local_matrix(np.asarray(v,np.float32),lookup)@hi
            for i,(v,(h,hi))in enumerate(zip(values,observer.transforms))])
    for slot,spec in S.SPECS.items():
        original=(base/'animations'/(slot+'.bin')).read_bytes();candidate=bytes(patched)if slot=='FIVE_GUN'else original
        info=proof['clips'][slot];count=spec['duration']*4+1;quarters=spec['duration']*8+5
        before=S.decoded_clip(original,info['internal_head'],rest,quarters);after=S.decoded_clip(candidate,info['internal_head'],rest,quarters)
        delta=np.abs(after-before);maxima['candidate_vs_old_scalar']=max(maxima['candidate_vs_old_scalar'],float(delta.max()))
        mask=np.ones(delta.shape,dtype=bool)
        if slot=='FIVE_GUN':mask[:,joint,0]=False
        S.need(np.all(delta[mask]==0),'Endpoint representation changed another native channel')
        for t in range(count):
            actual_source=archive['native_local_channels'][cursor+t];dif=np.abs(after[t]-actual_source)
            typed_scalar=max(float(dif[:,:3].max()),float(dif[:,3:6].max())/scale,float(dif[:,6:].max()))
            basis=observer.compare(actual_source,after[t])
            true=(np.column_stack((reference[cursor+t],np.ones(1388)))@reference_conversion.T)[:,:3]*size
            continuous=S.cloud(S.fk(rows,after[t]),owners,q,size)
            lut=S.cloud(lut_fk(rows,after[t],lookup),owners,q,size);old_lut=S.cloud(lut_fk(rows,before[t],lookup),owners,q,size)
            values=dict(candidate_vs_old_scalar=float(delta[t].max()),typed_source_scalar=typed_scalar,source_native_scalar_raw_diagnostic=float(dif.max()),
                local_source_translation=basis['translation_source_units'],local_source_rotation_scale=basis['rotation_scale_dimensionless'],
                continuous_world=float(np.linalg.norm(continuous-true,axis=1).max()),primary_LUT_world=float(np.linalg.norm(lut-true,axis=1).max()),
                old_primary_LUT_world=float(np.linalg.norm(old_lut-true,axis=1).max()),
                candidate_vs_old_primary_LUT_world=float(np.linalg.norm(lut-old_lut,axis=1).max()))
            for k,v in values.items():maxima[k]=max(maxima[k],v)
            records.append(dict(slot=slot,tick=t/4,errors=values))
        if slot=='FIVE_GUN':
            for name,turns in [('TrexRotaryL_Spin',6),('TrexRotaryR_Spin',-4)]:
                index=next(r['index']for r in rows if r['name']==name)
                angle=S.spin_integral(after[:count],index,actual_axes[name])
                phase=np.unwrap(np.asarray([signature(lookup,np.float32(v))['sin']['index4096']for v in after[:count,index,0]])*2*np.pi/4096)
                windings[name]=dict(matrix_reader_integral=angle,expected=2*np.pi*turns,error=abs(angle-2*np.pi*turns),
                    primary_sin_bin_phase_integral=float(phase[-1]-phase[0]),primary_sin_bin_turn_error=float(abs((phase[-1]-phase[0])/(2*np.pi)-turns)))
            initial=signature(lookup,np.float32(after[0,joint,0]));want=(initial['sin_word'],initial['cos_word'])
            first_bases=source_lookup_bases(after[0])
            for t in range(320,len(after)):
                sig=signature(lookup,np.float32(after[t,joint,0]));period.append((sig['sin_word'],sig['cos_word'])==want)
                basis_delta=np.abs(source_lookup_bases(after[t])-first_bases)
                lut_return['translation_source_units']=max(lut_return['translation_source_units'],float(basis_delta[:,:3,3].max()))
                lut_return['rotation_scale_dimensionless']=max(lut_return['rotation_scale_dimensionless'],float(basis_delta[:,:3,:3].max()))
        path=output/(slot+'.bin');path.write_bytes(candidate);cursor+=count
    S.need(len(records)==866 and cursor==866,'All actual source866 rows required')
    endpoint_pass=(maxima['candidate_vs_old_scalar']<=1e-4 and maxima['typed_source_scalar']<=1e-4 and
        max(maxima['local_source_translation'],maxima['local_source_rotation_scale'])<=2e-5 and
        all(period) and max(lut_return.values())<=2e-5 and
        all(w['error']<=.002 for w in windings.values()))
    continuous_pass=maxima['continuous_world']<=2.
    primary_world_pass=maxima['primary_LUT_world']<=2.
    offline_pass=endpoint_pass and continuous_pass and primary_world_pass
    result=dict(schema='trex-separate-f32-LUT-endpoint-candidate-study-v1',completed=True,pass_all_offline_requirements=offline_pass,
        pass_endpoint_representation_scope=endpoint_pass,pass_continuous_world2=continuous_pass,
        pass_offline_primary_LUT_world2=primary_world_pass,
        actual_sceneV2_proof_sha256=scene_sha,search=search,maximum=maxima,rows=records,rotary_windings=windings,
        primary_LUT_quiet_return_source_basis=lut_return,
        all_quiet_primary_sin_cos_words_match_initial=all(period),actual866_source_rows=866,
        all_control_rates_other_channels_relocations_and_Idle_RAW_unchanged=True,changed_byte_offsets=sorted(changed),
        original_negative_preserved=True,source_or_Action_edits=False,timing_or_default_scale_or_merge_retuned=False,
        scalar_bounds=dict(packet_perturbation=1e-4,typed_source_scalar=1e-4,local_source_basis=2e-5,world=2.),
        raw_model_scalar_differences_not_mislabeled_as_source_unit_differences=True,
        quarter_and_integer_existing_readers_parity=True,native_scalar_reader1e_4_positive=None,
        native_CPU_executed=False,actual_native33_qualified=False,
        primary_LUT_world_is_offline_Float32_matrix_model_not_native_collision_player=True,
        packet_SHA256={slot:S.sha(output/(slot+'.bin'))for slot in S.SPECS},helper_sha256=S.sha(__file__))
    S.write(output/'endpoint-candidate.json',result)
    S.need(offline_pass,'Endpoint study violated source866/scalar/local-source/world2/winding/period requirement; retain all candidate negative evidence')


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--mode',choices=('search','candidate'),required=True)
    p.add_argument('--scene-proof',type=Path);p.add_argument('--scene-proof-sha256');p.add_argument('--readiness',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    ready=S.read(a.readiness)
    S.need(all(S.sha(ROOT/k)==h for k,h in ready['helper_sha256'].items()) and all(S.sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),'Exact endpoint-study freeze required')
    try:
        if a.mode=='search':S.write(a.output/'endpoint-search.json',negative(a.base)[-1])
        else:
            S.need(a.scene_proof is not None and a.scene_proof_sha256 is not None,'Actual sceneV2 proof arguments required')
            study(a.base,a.scene_proof,a.scene_proof_sha256,a.output)
        S.need(all(S.sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),'Read-only study changed protected source/negative inputs')
    except BaseException:
        (a.output/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':main()
