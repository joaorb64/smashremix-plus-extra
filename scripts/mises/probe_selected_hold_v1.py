"""Throwaway selected120 reconstruction; observe exact hold failure, never save."""
import argparse,json,os,struct,sys,traceback
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises import author_menu_study_v1 as A
from scripts.mises import menu_study_data_v1 as D
from scripts.mises.taunt_scene_v1 import SourceScene,actions,assets
from scripts.mises.cubic_interval import BITS,VALUE_FACTORS,RATE_FACTORS,fit_rates,hermite
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

FAILURE=ROOT/'artifacts/mises/menu-source-20261129/selected-v1/authoring.json'
FAILURE_SHA='9b05bfc3f2c2aea37bcbf9244b955fb73b324d7afd3bba403cfca8a7f638acea'
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


class UnexpectedHoldPass(RuntimeError):pass


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease only')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-selected120-exact-hold-readonly-witness-v1',diagnostic_completed=False,
        original_author_or_source_qualified=False,source_saved=False,writer_or_hold_gate_changed=False)
    def save():(out/'hold-witness.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    original_cubic,original_reexport=SourceScene.cubic_packet,SourceScene.reexport17
    try:
        D.need(D.sha(FAILURE)==FAILURE_SHA,'Original failed author receipt changed')
        old=D.read(FAILURE);D.need(not old['pass_all'] and 'All25 final-six-tick quarter poses must hold exact native-format Idle0' in old['exception'],
                                  'Exact preserved selected120 hold failure required')
        raw,current,record=D.baseline();result['original_failure_sha256']=FAILURE_SHA
        def reexport(subject):
            answer=original_reexport(subject)
            result['actual_original17_reexport']=answer
            D.need(len(answer)==17,'All17 protected source exports required in throwaway reconstruction')
            return answer
        def observe(subject,name):
            binary,report,values,linear=original_cubic(subject,name)
            if name!=D.ACTION:return binary,report,values,linear
            idle_tracks=decode_tracks((D.TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
            idle=np.array([unpack_pose(idle_tracks[j].sample(0)) for j in range(26)])
            bad=np.argwhere(values[114*4:120*4+1]!=idle[None,:,:])
            D.need(len(bad)>0,'Original hold failure did not reconstruct; stop before any possible source save')
            q,j,c=map(int,bad[0]);q+=114*4;tick=q/4;integer=q//4
            subject.select('MISES_IDLE');subject.sample(0,idle_tracks)
            idle_basis={b.name:b.matrix_basis.copy() for b in subject.rig.pose.bones}
            subject.select(name)
            first=dict(quarter=q,tick=tick,joint=j,joint_name=subject.profile['joints'][j]['name'],channel=c,channel_name=CHANNELS[c],
                expected_native_Idle0=float(idle[j,c]),actual_native_format=float(values[q,j,c]),difference=float(values[q,j,c]-idle[j,c]))
            desired=np.array([subject.sample(integer+n/4,linear)[0] for n in range(5)])
            endpoints=np.array([[linear[k].sample(integer+n) for k in range(26)] for n in(0,1)])
            rates=fit_rates(desired[:,j],endpoints[:,j]);pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4
            rate_offset=pointer+20+integer*60;block_offset=rate_offset+20
            D.need(struct.unpack_from('>H',binary,rate_offset)[0]==(6<<11|0x3F7<<1) and
                   struct.unpack_from('>HH',binary,block_offset)==(4<<11|0x3F7<<1|1,1),'Actual original per-tick RATE/CUB_BLOCK grammar changed')
            actual_rb=np.array(struct.unpack_from('>9h',binary,rate_offset+2))
            pairs=np.array(struct.unpack_from('>18h',binary,block_offset+4)).reshape(9,2)
            D.need(np.array_equal(actual_rb,rates[0]) and np.array_equal(pairs[:,1],rates[1]),'Recomputed original fitter rates differ from actual writer')
            start=endpoints[0,j]/VALUE_FACTORS;end=endpoints[1,j]/VALUE_FACTORS
            rb=actual_rb/RATE_FACTORS;rt=pairs[:,1]/RATE_FACTORS
            coefficients=np.array([2*start-2*end+rb+rt,-3*start+3*end-2*rb-rt,rb,start])
            hold=[]
            for quarter in range(456,481):
                source,unused,unused2=subject.sample(quarter/4,linear)
                basis=max(abs(subject.rig.pose.bones[n].matrix_basis[r][col]-m[r][col]) for n,m in idle_basis.items() for r in range(4) for col in range(4))
                hold.append(dict(quarter=quarter,tick=quarter/4,source_basis_max_from_Idle0=basis,
                    source_first_joint_local=source[j].tolist(),actual_native_format_joint=values[quarter,j].tolist(),
                    all26_channels_native_Idle0_exact=bool(np.array_equal(values[quarter],idle))))
            result.update(first_difference=first,hold_quarters=hold,differing_hold_scalars=int(len(bad)),
                original_finite_duration=report['duration_ticks'],actual_generated_packet_bytes=len(binary),
                actual_generated_packet_sha256=__import__('hashlib').sha256(binary).hexdigest(),
                exact_original_source_to_CUBIC_writer_used=True,all26_endpoint_channels_exact=bool(np.array_equal(values[0],idle)and np.array_equal(values[-1],idle)),
                interval=dict(begin=integer,end=integer+1,desired_source_local=desired[:,j].tolist(),fixed_packed_integer_endpoints=endpoints[:,j].tolist(),
                    actual_packed_rate_start=actual_rb.tolist(),actual_packed_rate_end=pairs[:,1].tolist(),
                    value_factors=VALUE_FACTORS.tolist(),rate_factors=RATE_FACTORS.tolist(),
                    actual_native_value_start=start.tolist(),actual_native_value_end=end.tolist(),
                    actual_native_rate_start=rb.tolist(),actual_native_rate_end=rt.tolist(),
                    Hermite_coefficients_a_b_c_d=coefficients.tolist(),
                    independent_Hermite_at_first_time=hermite(start,end,rb,rt,tick-integer).tolist(),
                    actual_stream_offsets=dict(script=pointer,RATE=rate_offset,CUB_BLOCK=block_offset)))
            save()
            return binary,report,values,linear
        SourceScene.cubic_packet=observe;SourceScene.reexport17=reexport
        sys.argv=[sys.argv[0],'--','--output-dir',str(out/'throwaway-author')]
        try:A.main()
        except ValueError as exc:
            D.need(str(exc)=='All25 final-six-tick quarter poses must hold exact native-format Idle0' and 'first_difference' in result,
                   'Throwaway author reached a different failure; preserve its direct logs')
            result['actual_original_hold_guard_rejected']=True
        else:raise UnexpectedHoldPass('Original author unexpectedly passed; no source acceptance permitted')
        D.need(not list(out.rglob('*.blend')),'Read-only witness must not save a scene')
        D.need(D.baseline()[0]==raw and D.sha(FAILURE)==FAILURE_SHA,'Current27/prospective41/original negative changed')
        result.update(diagnostic_completed=True,helper_sha256=D.sha(__file__),
            original_author_helper_sha256=D.sha(A.__file__),source_sampler_helper_sha256=D.sha(ROOT/'scripts/mises/taunt_scene_v1.py'),
            actual_protected17_reexport_exact=True,source_and_all_existing_helper_packet_bytes_unchanged=True,
            geometry_visual_native_or_repaired_source_positive=False)
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
    finally:SourceScene.cubic_packet=original_cubic;SourceScene.reexport17=original_reexport


if __name__=='__main__':main()
