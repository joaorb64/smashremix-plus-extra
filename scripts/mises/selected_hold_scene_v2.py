"""Selected120-only source -> tracks -> serializer exact Idle hold policy."""
import hashlib
import numpy as np
from scripts.mises.taunt_scene_v1 import SourceScene as OriginalSourceScene
from scripts.mises import menu_study_data_v1 as D
from scripts.mises.cubic_interval import BITS,fit_rates,encode_interval
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,serialize_tracks
from scripts.godzilla.motion_samples import sample16

WITNESS=D.ROOT/'artifacts/mises/selected-hold-diagnosis-v1/witness-v1/hold-witness.json'
WITNESS_SHA='96d66ca3ea72a2931f06eb63974778d93e20efe5bacb2dbccfbde6db5ac54c59'


def causal_guard():
    w=D.read(WITNESS)
    D.need(D.sha(WITNESS)==WITNESS_SHA and w['diagnostic_completed']and w['actual_original_hold_guard_rejected']and
           w['first_difference']==dict(quarter=457,tick=114.25,joint=0,joint_name='root',channel=4,channel_name='ty',
               expected_native_Idle0=444.75,actual_native_format=444.732421875,difference=-.017578125)and
           w['differing_hold_scalars']==1026 and w['all26_endpoint_channels_exact']and
           all(r['source_basis_max_from_Idle0']==0. for r in w['hold_quarters']),
           'Actual selected120 source-constant/quantized-endpoint CUBIC hold witness required')
    return w


class SourceScene(OriginalSourceScene):
    def cubic_packet(self,name):
        if name!=D.ACTION:return super().cubic_packet(name)
        witness=causal_guard()
        negative,report,old_values,linear=super().cubic_packet(name)
        D.need(hashlib.sha256(negative).hexdigest()==witness['actual_generated_packet_sha256']and
               report['duration_ticks']==120 and not report['loop'],'Same original source120 negative must reconstruct exactly')
        idle_tracks=decode_tracks((D.TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
        idle_packed=np.array([idle_tracks[j].sample(0)for j in range(26)])
        idle_values=np.array([unpack_pose(p)for p in idle_packed])
        self.select('MISES_IDLE');self.sample(0,idle_tracks)
        idle_basis={b.name:np.asarray(b.matrix_basis).copy()for b in self.rig.pose.bones}
        self.select(name);desired=[]
        for q in range(481):
            source,unused,unused2=self.sample(q/4,linear);desired.append(source)
            if q>=456:
                D.need(all(np.array_equal(np.asarray(b.matrix_basis),idle_basis[b.name])for b in self.rig.pose.bones),
                       'All actual source bone bases must hold exact Idle0 before zero-rate policy')
        desired=np.asarray(desired)
        D.need(np.array_equal(desired[456:],np.repeat(desired[456:457],25,axis=0)),
               'All26 source-local hold channels must be exactly constant; no moving pose flattened')
        fixed=np.array([[linear[j].sample(t)for j in range(26)]for t in range(121)])
        D.need(np.array_equal(fixed[114:],np.repeat(idle_packed[None,:,:],7,axis=0)),
               'Every held integer endpoint must already be exact native Idle0')
        scripts={};changed_rates=0
        for j in range(26):
            parts=[]
            for t in range(120):
                rates=fit_rates(desired[t*4:t*4+5,j],fixed[t:t+2,j])
                if t>=114:
                    changed_rates+=int(np.count_nonzero(rates));rates=np.zeros((2,9),int)
                interval=encode_interval(fixed[t:t+2,j],rates)
                if not parts:parts.append(interval[:20])
                parts.append(interval[20:80])
            script=b''.join(parts)+b'\0\0';scripts[j]=script+bytes(-len(script)%4)
        binary=serialize_tracks(scripts,26)
        # Compare complete typed serialization, including all unaffected interval
        # bytes; this is a fresh source recipe, not a saved-bin offset splice.
        D.need(len(binary)==len(negative)and binary[:104]==negative[:104],'Complete26 header/order/File length changed')
        import figatree as FT
        values=np.empty((481,26,9))
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4
            endpointer=(int.from_bytes(binary[(j+1)*4:(j+2)*4],'big')&65535)*4 if j<25 else len(binary)
            D.need(binary[pointer:pointer+20+114*60]==negative[pointer:pointer+20+114*60]and
                   binary[endpointer-4:endpointer]==negative[endpointer-4:endpointer],
                   'Selected policy changed pre114 program bytes or finite END/padding')
            parsed,end=sample16(binary,pointer,481,step=.25);integer,integer_end=FT.simulate16(binary,pointer,121)
            D.need((end,integer_end,len(parsed),len(integer))==(480,120,481,121),'Finite120 END/two reader sample counts changed')
            values[:,j]=[[row[b]for b in BITS]for row in parsed]
            D.need(np.array_equal(np.array([[row[b]for b in BITS]for row in integer]),np.array([unpack_pose(v[j])for v in fixed])),
                   'Any original packed integer channel changed')
        D.need(np.array_equal(values[:457],old_values[:457])and
               np.array_equal(values[456:],np.repeat(idle_values[None,:,:],25,axis=0)),
               'Pre114 quarters must remain exact and every held quarter must be exact native Idle0')
        self.last_selected_hold=dict(policy='Selected120 only: verified source Idle0 hold114..120 uses zero endpoint rates',
            actual_causal_witness_sha256=WITNESS_SHA,negative_source_reconstruction_sha256=hashlib.sha256(negative).hexdigest(),
            new_packet_sha256=hashlib.sha256(binary).hexdigest(),zero_rate_intervals=[114,115,116,117,118,119],
            verified_source_bases_exact=True,verified_all26_held_integer_channels_exact=True,
            changed_nonzero_rate_scalars=changed_rates,all_pre114_program_bytes_and_quarters_exact=True,
            all121_integer_poses26x9_exact=True,held_quarters25_all26x9_exact_Idle0=True,
            unchanged_shared_source17_writer=True,no_source_Action_or_timing_change=True)
        return binary,report,values,linear
