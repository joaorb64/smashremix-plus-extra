"""Full578 read-only typed16 witness, preserving the actually failed export.

This corrects an observer's units only. It can still fail the unchanged world2
codec bound. No packet/source/model/native execution or rewrite occurs.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.blitz_humanoid.animation import CHANNELS,FACTORS,BITS
from scripts.dragonite import motion_codec_units_v1 as U
from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import native_model_data_v1 as D
from scripts.godzilla import motion_samples as Q


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required for full578 diagnosis')
    p=argparse.ArgumentParser(description=__doc__)
    for key in('study','source-samples','source-root-review','failed-export','readiness','output'):
        p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-typed16-source-bind-codec-witness-v1',measurement_completed=False,
        pass_typed_codec_world2=False,source_or_packet_modified=False,native_or_LUT_or_packed_point_qualified=False,rows=[],loops=[])
    try:
        X.require_frozen(a.readiness);author,fit,source,archive=U.require_source(a.source_samples,a.study,a.source_root_review)
        failed=D.read(a.failed_export)
        D.need(D.sha(a.failed_export)==U.FAILED_EXPORT_SHA and failed['completed'] and not failed['pass_offline_codec'] and
            failed['maximum_ideal_float_local_continuous_codec_world_error']==10039079.347080525 and
            failed['actual_source578_sha256']==U.SOURCE578_SHA,'Exact preserved failed native16 export required')
        protected={str(q.resolve()):D.sha(q)for q in(a.source_samples,a.source_root_review,a.failed_export,
            a.source_samples.parent/'actual-source578-clouds.npz',a.study/'authoring.json',Path(author['candidate']))}
        protected.update(failed['old_untransported_BINs_preserved'])
        owners=archive['owners'];bind=np.asarray([j['bind_world_native']for j in fit['joints']]);rest=archive['source_native_rest']
        local=np.asarray([(np.linalg.inv(bind[int(o)])@np.r_[v,1])[:3]for o,v in zip(owners,rest)])
        maximum=0.;worst=None;cursor=0;independent=0.;q0=None;packets={}
        for slot,clip in X.CLIPS.items():
            record=failed['clips'][slot];path=Path(record['path']);protected[str(path.resolve())]=record['sha256']
            D.need(D.sha(path)==record['sha256'],'Actual negative packet changed')
            binary=path.read_bytes();tracks=S.decode_clip(binary,30);array,pointers=FT.pointer_array(binary,0)
            packets[slot]=dict(path=str(path.resolve()),sha256=record['sha256'],bytes=len(binary),
                scripted_slots=len(tracks),AObj_channel_count=sum(v is not None for track in tracks.values()for v in track.sample(0)),
                per_slot_AObj_channels={i:sum(v is not None for v in track.sample(0))for i,track in tracks.items()})
            count=clip['duration']*4+1;native_scalars={}
            for i,start in enumerate(array):
                if start is not None:
                    rows,_=Q.sample16(binary,start,2*clip['duration']*4+1,step=.25)
                    period=clip['duration']*4
                    D.need(len(rows)==2*period+1 and all(rows[k]==rows[period+k]for k in range(period+1)),
                        'Actual native16 quarter scalars do not repeat across both complete periods')
                    native_scalars[i]=rows
            first=None
            for q in range(count):
                tick=q/4;world=U.typed16_worlds(fit,tracks,tick)
                for i,track in tracks.items():
                    for channel,(raw,factor,bit)in enumerate(zip(track.sample(tick),FACTORS,BITS)):
                        got=native_scalars[i][q].get(bit)
                        if raw is None:D.need(got is None,'Absent native16 channel no longer retains rest')
                        else:
                            D.need(got is not None,'Actual selective scalar absent from independent native16 reader')
                            independent=max(independent,abs(raw/factor-got))
                point=(world[owners]@np.column_stack((local,np.ones(len(local))))[:,:,None])[:,:3,0]
                errors=np.linalg.norm(point-archive['source_native'][cursor+q],axis=1)*X.DEFAULT_SIZE
                error=float(errors.max());vertex=int(errors.argmax())
                target=archive['native_target_frames'][cursor+q]
                target_point=(target[owners]@np.column_stack((local,np.ones(len(local))))[:,:,None])[:,:3,0]
                source_transport=float(np.linalg.norm(target_point-archive['source_native'][cursor+q],axis=1).max())*X.DEFAULT_SIZE
                row=dict(slot=slot,tick=tick,typed16_source_world_error=error,worst_vertex=vertex,
                    separately_archived_target_vs_actual_source_world=source_transport,
                    typed16_vs_separate_target_world=float(np.linalg.norm(point-target_point,axis=1).max())*X.DEFAULT_SIZE)
                result['rows'].append(row)
                if error>maximum:maximum=error;worst=row
                if first is None:first=point.copy()
                if q==count-1:result['loops'].append(dict(slot=slot,error_world=float(np.linalg.norm(point-first,axis=1).max())*X.DEFAULT_SIZE))
                if slot=='IDLE' and q==0:
                    raw=tracks[0].sample(0);q0=dict(root_packed=list(raw),root_typed=[None if v is None else v/f for v,f in zip(raw,FACTORS)],
                        factors=dict(zip(CHANNELS,FACTORS)),world_error=error)
            cursor+=count
        D.need(cursor==len(result['rows'])==578 and independent<=1e-6 and len(result['loops'])==2,
            'Complete578/two loops and independent native16 scalar parity required')
        X.require_frozen(a.readiness);D.need(all(D.sha(q)==h for q,h in protected.items()),'Read-only witness input changed')
        result.update(measurement_completed=True,pass_typed_codec_world2=maximum<=2. and all(r['error_world']<=2. for r in result['loops']),
            actual_source578_sha256=U.SOURCE578_SHA,actual_negative_export_sha256=U.FAILED_EXPORT_SHA,
            original_wrong_unit_maximum_world_error=10039079.347080525,maximum_typed16_source_world_error=maximum,worst=worst,
            maximum_independent_native16_scalar_error=independent,IDLE_q0=q0,world_bound=2.,default_Size_once=1.25,
            protected_input_RAW_sha256=protected,helper_sha256=D.sha(__file__),
            actual_native16_packets=packets,
            both_complete_native16_quarter_scalar_periods_exact=True,
            boundary='Correct packed R/T/S units only; any remaining world2 violation is a real offline16-bit codec/source error, not native matrix or point evidence')
        D.write(a.output/'typed-observer-witness.json',result)
        D.need(result['pass_typed_codec_world2'],'Typed observer is corrected but actual existing native16 packets still violate unchanged world2; retain negative evidence')
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'typed-observer-witness.json',result);raise


if __name__=='__main__':main()
