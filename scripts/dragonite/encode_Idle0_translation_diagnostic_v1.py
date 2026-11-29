"""Fresh constant-pose Idle0 diagnostic; never a full-motion export.

The96-tick carrier period exists only for the unchanged native fixture/reader.
It does not reproduce authored motion after0. Old packets remain untouched.
"""
import argparse,os,struct,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import matanim as MA
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import motion_float32_native_contract_v4 as K
from scripts.dragonite import native_float32_motion_reader_v1 as R
from scripts.dragonite import motion_support as S

DIAGNOSIS='dbcac3e02b3b821cd125ad2889adf7cb4e12f69c0442e73afd7500c04eb64184'
REVIEW='59f9664069c098a613949d362f0550dbe1a5c7514b8ec3f2bc378828eadbafe1'
PROPOSAL='4b0c70dde152d92c7913518fd7d434db6657fb985982ff84783beb075900b57b'
WITNESS='c1b6f6517dab4cf378137382678e27ed723698c74b085f04f6c68e080b3ae07d'
KEYS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')

def parser():
    p=argparse.ArgumentParser(description=__doc__)
    for key in('candidate','study','source-samples','source-root-review','matched-export','matched-export-root-review',
        'typed16-witness','typed16-root-review','source-movies','source-visual-root-review','neutral-audit',
        'native-witness','readiness','diagnosis','diagnosis-review','proposal','output'):
        p.add_argument('--'+key,type=Path,required=True)
    return p

def word(v):return struct.unpack('>I',struct.pack('>f',float(v)))[0]

def require_inputs(a):
    X.require_frozen(a.readiness)
    data=K.require_inputs(a);author,fit,sampled,source,transport,packets,protected=data
    D.need(D.sha(a.candidate/'neutral-bind-candidate.json')==X.ACTUAL_X2_CANDIDATE_SHA256 and
        D.sha(a.candidate/'main.bin')==author['matched_Main_sha256']and
        D.sha(a.candidate/'character.bin')==author['matched_character_sha256']and
        D.sha(a.candidate/'native-profile.json')==author['matched_profile_sha256'],
        'Original matched model/Main1188/profile bytes required')
    D.need(D.sha(a.diagnosis)==DIAGNOSIS and D.sha(a.diagnosis_review)==REVIEW and D.sha(a.proposal)==PROPOSAL,
        'Actual completed diagnosis/root review/scalar proposal required')
    diagnosis,review,proposal=map(D.read,(a.diagnosis,a.diagnosis_review,a.proposal))
    D.need(diagnosis['measurement_completed'] and not diagnosis['native_executed'] and not diagnosis['packet_emitted']and
        diagnosis['translation_only_encoding_hypothesis']['native_prediction']['pass_first_row_world2']and
        review['actual_diagnosis_sha256']==DIAGNOSIS and review['actual_scalar_proposal_sha256']==PROPOSAL and
        review['accepted_for_separate_encoding_and_actual_first_row_native_diagnosis']and
        not review['actual_native_or_full_motion_or_model_or_gameplay_accepted'],
        'Actual first-row hypothesis review is not native/full-motion authority')
    witness_path=ROOT/'artifacts/dragonite/motion-animlock-descriptor-witness-v1/animlock-descriptor-witness.json'
    D.need(D.sha(witness_path)==WITNESS,'Actual descriptor8/9 transition witness changed')
    witness=D.read(witness_path);nodes=witness['cases'][1]['after_first_player']['graph']['nodes']
    order=[i+4 for i in S.traversal(fit)];array,_=FT.pointer_array(packets['IDLE'].read_bytes(),0)
    active={g for g,start in zip(order,array)if start is not None and g!=4}
    values={int(g):{k:struct.unpack('>f',struct.pack('>I',v))[0]for k,v in zip(KEYS,row['local_TRS_words'])}for g,row in nodes.items()}
    proposed={int(g):v for g,v in proposal['values_by_game'].items()}
    D.need(proposal['schema']=='dragonite-unadopted-Idle0-translation-compensated-scalar-proposal-v1'and
        proposal['source_tick']==0 and proposal['proposed_descriptor_flags']==9 and not proposal['packet_emitted']and
        proposal['actual_source578_sha256']==K.ACTUAL_SOURCE578_SHA256 and proposal['actual_descriptor_witness_sha256']==WITNESS and
        proposal['old_native32_packet_sha256']==D.sha(packets['IDLE'])and set(proposed)==active,
        'Exact actual proposal/old packet/active DObj correspondence required')
    for game,v in proposed.items():
        D.need(set(v)==set(KEYS)and all(np.isfinite(x)for x in v.values())and
            all(word(v[k])==word(values[game][k])for k in('rx','ry','rz','sx','sy','sz')),
            'Proposal changed original angular/scale words')
        values[game]=dict(v)
    for path in(a.diagnosis,a.diagnosis_review,a.proposal,witness_path):protected[str(path.resolve())]=D.sha(path)
    return data,values,order,array,protected

def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    a=parser().parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-separate-constant-Idle0-translation-encoding-v1',completed=False,
        authored_source_rows_represented=1,source_tick=0,full_motion_export=False,binding_adopted=False,
        source_saved=False,actual_native_positive=None,native9_or_full578_positive=None)
    def save():D.write(a.output/'encoded-Idle0.json',result)
    try:
        data,values,order,array,protected=require_inputs(a);_,fit,_,_,_,packets,_=data
        old=R.decode_clip(packets['IDLE'].read_bytes(),96);scripts=[];report=[]
        for slot,(game,start)in enumerate(zip(order,array)):
            if start is None:scripts.append(None);continue
            initial={JA.NAMES[k]:v for k,v in old[slot].rows[0].items()}
            D.need(all(k in KEYS for k in initial),'Only original ordinary TRS channels allowed')
            selected={k:values[game][k]for k in initial}
            if game!=4:
                for k in('tx','ty','tz'):
                    if word(values[game][k])!=word(initial.get(k,fit['joints'][game-4]['bind_local_values'][k])):
                        selected[k]=values[game][k]
            keys={k:[(0,float(v),'CONSTANT',0.,0.)]for k,v in selected.items()}
            raw,fix=MA.encode(keys,96,True,names=JA.NAMES)
            D.need(raw[-8:-4]==struct.pack('>I',1<<25)and fix==[(len(raw)-4,0)],'Existing serializer loop tail changed')
            encoded=raw[:-8]+struct.pack('>I',14<<25)+raw[-4:]
            scripts.append((encoded,fix));report.append(dict(slot=slot,game=game,channels=list(selected),
                original_selected_channels=list(initial),constant_single_pose=True,only_terminal1_to14_clock_rule=True))
        binary=FT.write_file(scripts);binary+=bytes((-len(binary))%4)
        D.need(len(binary)<=0x3FFFC,'Diagnostic exceeds unchanged animation File cap')
        decoded=R.decode_clip(binary,96);newarray,_=FT.pointer_array(binary,0)
        D.need(len(newarray)==30 and [x is None for x in array]==[x is None for x in newarray],
            'Actual30/root/trueNULL inventory changed')
        expected={}
        for slot,game in enumerate(order):
            value={k:float(np.float32(v))for k,v in fit['joints'][game-4]['bind_local_values'].items()}
            if slot in decoded:
                value.update({JA.NAMES[k]:v for k,v in decoded[slot].rows[0].items()})
                D.need(all(r==decoded[slot].rows[0]for r in decoded[slot].rows),'Constant diagnostic changed after0')
            D.need(all(word(value[k])==word(values[game][k])for k in KEYS),'Encoded first row differs from actual scalar proposal')
            expected[game]=[word(value[k])for k in KEYS]
        D.need(decoded[0].rows==old[0].rows,'Original root program values/period semantics changed')
        path=a.output/'IDLE0_TRANSLATION_DIAGNOSTIC.bin';path.write_bytes(binary)
        D.need(all(D.sha(p)==h for p,h in protected.items()),'Original inputs changed');X.require_frozen(a.readiness)
        result.update(completed=True,packet=str(path.resolve()),packet_sha256=D.sha(path),bytes=len(binary),
            native_flags=9,ordinary_pointer_count=30,carrier_period_ticks=96,period_is_fixture_clock_only_not_source_motion=True,
            original_angular_scale_words_exact=True,trueNULL_helper_root_values_and_clock_semantics_exact=True,
            expected_first_row_words=expected,scripts=report,actual_proposal_sha256=PROPOSAL,
            actual_diagnosis_sha256=DIAGNOSIS,actual_diagnosis_root_review_sha256=REVIEW,
            independently_decoded_two_constant_periods=True,original_source_and_both_old_packets_RAW_unchanged=True,
            actual_input_RAW_sha256=protected,helper_sha256=D.sha(__file__),
            boundary='Only Idle0 is an authored-source comparison; this new constant diagnostic is never full Idle motion or adoption')
        save()
    except BaseException:result['exception']=traceback.format_exc();save();raise

if __name__=='__main__':main()
