"""Same immutable source channels, exact serializer comparison in two backends."""
import argparse,hashlib,json,os,sys,time,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model'),str(ROOT/'artifacts/trex/original-clock-encoding-preparation-v1/proposed')]
from scripts.trex import native33_selected as S
import trex_original_clock_stream_v1 as B
BASE=ROOT/'artifacts/trex/native33-selected-world100_size025-v2'

def frozen(r):
    S.need(all(S.sha(ROOT/k)==h for table in('helper_sha256','actual_input_RAW_sha256')for k,h in r[table].items()),'Exact diagnostic helper/source closure')
    S.need(all(S.sha(v['path'])==v['sha256']==r['helper_sha256'][k]for k,v in r['helper_archives'].items()),'Exact archived diagnostic helper closure')
def events(records):
    out=[]
    for joint,r in enumerate(records):
        if r is None:continue
        for sequence,e in enumerate(r['events']):
            for track,values in e['values']:
                for payload_index,w in enumerate(values):
                    out.append(dict(joint=joint,game=joint+4,sequence=sequence,clock=e['clock'],opcode=e['opcode'],
                        command_payload=e['payload'],track=track,payload_index=payload_index,word=w,
                        payload_kind='rate'if e['opcode']==7 or(e['opcode']==6 and payload_index==1)else'value'))
    return out

def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--backend-tag',choices=('venv-current','blender-original'),required=True);p.add_argument('--output',type=Path,required=True)
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else sys.argv[1:];a=p.parse_args(args)
    ready=S.read(a.readiness);frozen(ready);out=a.output.resolve()
    S.need(out.is_relative_to(ROOT/'artifacts/trex')and not out.exists(),'Fresh diagnostic output only');out.mkdir(parents=True)
    result=dict(schema='trex-source-Float64-serializer-backend-witness-v1',diagnosis_completed=False,backend_tag=a.backend_tag,
        source_or_old_packets_or_failed_guard_changed=False,candidate_produced_or_adopted=False,clips={},
        actual_correction_or_native_positive=None,environment=dict(python=sys.version,executable=sys.executable,numpy=np.__version__,
            numpy_file=np.__file__,linear_algebra_module=np.linalg.__file__,
            compiled_configuration=json.loads(json.dumps(getattr(np.__config__,'CONFIG',{}),default=str))))
    def save():S.write(out/'serializer-witness.json',result)
    started=time.perf_counter()
    try:
        S.need(np.__version__==ready['backend_expected_NumPy_versions'][a.backend_tag],'Observed exact backend version, no install/upgrade/substitution')
        proof=S.read(BASE/'selected-native33-fit.json');profile=S.read(BASE/'profile.json')
        archive=BASE/'source-native33-quarters.npz';S.need(S.sha(archive)==proof['quarter_archive_sha256']and
            S.sha(BASE/'profile.json')==proof['profile_sha256'],'Exact already-produced channels/profile before comparison')
        with np.load(archive,allow_pickle=False)as z:channels=z['native_local_channels'].copy()
        rest=np.asarray([[j['bind_local_values'][k]for k in S.JA.EDITABLE]for j in profile['joints']])
        before=hashlib.sha256(channels.tobytes()).hexdigest();cursor=0
        result['source_array']=dict(shape=list(channels.shape),dtype=str(channels.dtype),strides=list(channels.strides),
            C_contiguous=bool(channels.flags.c_contiguous),F_contiguous=bool(channels.flags.f_contiguous),raw_array_sha256=before)
        result['rest']=dict(shape=list(rest.shape),dtype=str(rest.dtype),strides=list(rest.strides),raw_array_sha256=hashlib.sha256(rest.tobytes()).hexdigest(),all33x9_values=rest.tolist())
        for slot,duration,loop in(('IDLE',120,True),('FIVE_GUN',96,False)):
            count=duration*4+1;subject=channels[cursor:cursor+count];old_path=BASE/'animations'/(slot+'.bin');info=proof['clips'][slot];old=old_path.read_bytes()
            S.need(S.sha(old_path)==info['sha256'],'Original packet changed, not a diagnostic comparison')
            first,head,report=S.encode_clip(subject,rest,loop);second,head2,report2=S.encode_clip(subject.copy(),rest.copy(),loop)
            S.need(first==second and head==head2 and report==report2,'Each backend must reproduce its own two independent serializations exactly')
            p1=out/(slot+'-regenerated-first.bin');p2=out/(slot+'-regenerated-second.bin');p1.write_bytes(first);p2.write_bytes(second)
            old_array,old_records=B.programs(old,info['internal_head'],duration,loop);new_array,new_records=B.programs(first,head,duration,loop)
            oe,ne=events(old_records),events(new_records);structure=lambda row:{k:v for k,v in row.items()if k!='word'}
            same_structure=len(oe)==len(ne)and all(structure(a)==structure(b)for a,b in zip(oe,ne))
            differences=[dict(source_event=structure(a),old_word=f"{a['word']:08X}",new_word=f"{b['word']:08X}")for a,b in zip(oe,ne)if a['word']!=b['word']]if same_structure else[]
            same_length=len(first)==len(old);byte_differences=[i for i,(x,y)in enumerate(zip(old,first))if x!=y]
            result['clips'][slot]=dict(original_sha256=S.sha(old_path),generated_sha256=S.sha(p1),second_generated_sha256=S.sha(p2),
                original_bytes=len(old),generated_bytes=len(first),original_head=info['internal_head'],generated_head=head,
                generated_RAW_equals_original=first==old and head==info['internal_head'],two_reexports_deterministic=True,
                original_pointer_array=old_array,generated_pointer_array=new_array,original33_header_words=[int.from_bytes(old[i:i+4],'big')for i in range(0,132,4)],
                generated33_header_words=[int.from_bytes(first[i:i+4],'big')for i in range(0,132,4)],
                original_programs=sum(x is not None for x in old_array),generated_programs=sum(x is not None for x in new_array),
                original_event_scalar_payloads=len(oe),generated_event_scalar_payloads=len(ne),all_event_type_track_clock_structure_equal=same_structure,
                semantic_word_differences=differences,first_semantic_word_difference=None if not differences else differences[0],
                semantic_difference_kinds=sorted({x['source_event']['payload_kind']for x in differences}),
                same_packet_length=same_length,byte_difference_count=len(byte_differences)+abs(len(old)-len(first)),
                first_byte_difference=(byte_differences[0]if byte_differences else min(len(old),len(first))if not same_length else None),
                generated_report=report,source_slice_shape=list(subject.shape),source_slice_strides=list(subject.strides))
            if not same_structure:result['clips'][slot].update(original_full_event_structure=[structure(x)for x in oe],generated_full_event_structure=[structure(x)for x in ne])
            cursor+=count;save()
        S.need(cursor==866 and hashlib.sha256(channels.tobytes()).hexdigest()==before,'Read-only complete866 source channels unchanged')
        frozen(ready);result.update(diagnosis_completed=True,all_original_source_packets_RAW_reproduced=all(x['generated_RAW_equals_original']for x in result['clips'].values()),
            helper_sha256=S.sha(__file__),seconds=time.perf_counter()-started,serializer_helper_sha256=S.sha(ROOT/'scripts/trex/native33_selected.py'),
            no_Bpy_scene_open_or_save_or_native_execution=True)
        save()
    except BaseException as primary:
        result['exception']=traceback.format_exc()
        try:save()
        except BaseException:primary.add_note('Secondary diagnostic save error: '+traceback.format_exc())
        raise

if __name__=='__main__':main()
