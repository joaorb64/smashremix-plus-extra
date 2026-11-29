"""Two entry-only verified six-tick Idle holds; shared source17 unchanged."""
import hashlib
import numpy as np
from scripts.mises.taunt_scene_v1 import SourceScene as OriginalScene
from scripts.mises import entry_study_data_v1 as D
from scripts.mises.selected_hold_scene_v2 import causal_guard,WITNESS_SHA
from scripts.mises.cubic_interval import BITS,fit_rates,encode_interval
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,serialize_tracks
from scripts.godzilla.motion_samples import sample16


class EntryScene(OriginalScene):
    def cubic_packet(self,name):
        selected=next(((slot,spec)for slot,spec in D.STUDY.items()if spec['action']==name),None)
        if selected is None:return super().cubic_packet(name)
        slot,spec=selected;duration=spec['duration'];begin=duration-6;witness=causal_guard()
        D.need(not spec['loop']and duration in(90,30),'Only own finite90/30 entry source roles')
        negative,report,old_values,linear=super().cubic_packet(name)
        D.need(report['duration_ticks']==duration and not report['loop'],'Exact source entry duration/finite policy')
        idle_tracks=decode_tracks((D.TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
        idle_words=np.array([idle_tracks[j].sample(0)for j in range(26)])
        idle_values=np.array([unpack_pose(v)for v in idle_words])
        self.select('MISES_IDLE');self.sample(0,idle_tracks)
        idle_basis={b.name:np.asarray(b.matrix_basis).copy()for b in self.rig.pose.bones}
        self.select(name);desired=[]
        for q in range(duration*4+1):
            source,unused,unused2=self.sample(q/4,linear);desired.append(source)
            if q>=begin*4:
                D.need(all(np.array_equal(np.asarray(b.matrix_basis),idle_basis[b.name])for b in self.rig.pose.bones),
                       'Do not flatten motion: every actual final-six source bone basis must equal Idle0')
        desired=np.asarray(desired);fixed=np.array([[linear[j].sample(t)for j in range(26)]for t in range(duration+1)])
        D.need(np.array_equal(desired[begin*4:],np.repeat(desired[begin*4:begin*4+1],25,axis=0))and
               np.array_equal(fixed[begin:],np.repeat(idle_words[None,:,:],7,axis=0)),
               'Every source held local channel and packed endpoint must already be constant/exact Idle0')
        # Same actual source25/root counterexample, independently reconstructed
        # inside this entry author; a different cause does not enable this rule.
        D.need(np.array_equal(desired[begin*4,0],witness['hold_quarters'][0]['source_first_joint_local'])and
               old_values[begin*4+1,0,4]==witness['first_difference']['actual_native_format']and
               idle_values[0,4]==witness['first_difference']['expected_native_Idle0'],
               'Actual entry root hold must reconstruct the measured selected Hermite mismatch first')
        scripts={};changed_rates=0
        for j in range(26):
            pieces=[]
            for t in range(duration):
                rates=fit_rates(desired[t*4:t*4+5,j],fixed[t:t+2,j])
                if t>=begin:
                    changed_rates+=int(np.count_nonzero(rates));rates=np.zeros((2,9),int)
                interval=encode_interval(fixed[t:t+2,j],rates)
                if not pieces:pieces.append(interval[:20])
                pieces.append(interval[20:80])
            payload=b''.join(pieces)+b'\0\0';scripts[j]=payload+bytes(-len(payload)%4)
        binary=serialize_tracks(scripts,26)
        D.need(len(binary)==len(negative)<=262140 and binary[:104]==negative[:104],
               'Complete original26 header/order/length/File cap changed')
        import figatree as FT
        values=np.empty((duration*4+1,26,9))
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4
            stop=(int.from_bytes(binary[(j+1)*4:(j+2)*4],'big')&65535)*4 if j<25 else len(binary)
            D.need(binary[pointer:pointer+20+begin*60]==negative[pointer:pointer+20+begin*60]and
                   binary[stop-4:stop]==negative[stop-4:stop],'Pre-hold bytes/finite END/padding changed')
            parsed,end=sample16(binary,pointer,duration*4+1,step=.25);integer,integer_end=FT.simulate16(binary,pointer,duration+1)
            D.need((end,integer_end,len(parsed),len(integer))==(duration*4,duration,duration*4+1,duration+1),
                   'Both existing readers must execute ordinary finite END at the exact source clock')
            values[:,j]=[[row[b]for b in BITS]for row in parsed]
            D.need(np.array_equal(np.array([[row[b]for b in BITS]for row in integer]),np.array([unpack_pose(v[j])for v in fixed])),
                   'Any original packed integer channel changed')
        D.need(np.array_equal(values[:begin*4+1],old_values[:begin*4+1])and
               np.array_equal(values[begin*4:],np.repeat(idle_values[None,:,:],25,axis=0)),
               'All pre-hold quarters must stay exact; all25 held26x9 quarters must equal Idle0')
        if not hasattr(self,'entry_hold_exports'):self.entry_hold_exports={}
        self.entry_hold_exports[slot]=dict(policy='Entry-only verified final-six Idle0 source intervals use zero endpoint rates',
            actual_selected_causal_witness_sha256=WITNESS_SHA,slot=slot,duration=duration,hold_begin=begin,
            actual_entry_negative_reconstruction_sha256=hashlib.sha256(negative).hexdigest(),
            actual_entry_negative_root_ty_at_first_hold_quarter=float(old_values[begin*4+1,0,4]),
            new_packet_sha256=hashlib.sha256(binary).hexdigest(),zero_rate_intervals=list(range(begin,duration)),
            actual_all_bone_source_Idle_bases_exact=True,all26_source_locals_constant=True,
            all_original_integer_26x9_words_exact=True,all_prehold_program_bytes_and_quarters_exact=True,
            all25_held_quarters26x9_Idle0_exact=True,changed_nonzero_rate_scalars=changed_rates,
            shared_source17_writer_and_source_Actions_unchanged=True,entry_native_transport_not_accepted=True)
        return binary,report,values,linear
