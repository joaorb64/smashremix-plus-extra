"""Finite-Win-only verified Idle hold; original Wait/Lose writer stays exact."""
import hashlib
import numpy as np
from scripts.mises.menu_group_static_scene_v3 import MenuScene as OriginalMenuScene, actions, assets, curves
from scripts.mises import menu_group_data_v1 as D
from scripts.mises.cubic_interval import BITS, fit_rates, encode_interval
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose, serialize_tracks
from scripts.godzilla.motion_samples import sample16

WITNESS=D.ROOT/'artifacts/mises/menu-group-hold-diagnosis-v1/witness-v1/idle-hold-witness.json'
WITNESS_SHA='f066cb4560e3f8f5d057f78f401e16d90ec7888ca3bde65f20761a8a71e42bc9'
ROOT_REVIEW=WITNESS.parent/'root-Idle26-hold-witness-review-v1.json'
ROOT_REVIEW_SHA='7dafc04d7d8bb04bd8f467e05c2172aa7d9d665395d93bdbdf4eea9e21e50e14'


def causal_guard():
    D.need(isinstance(ROOT_REVIEW_SHA,str)and len(ROOT_REVIEW_SHA)==64 and ROOT_REVIEW is not None,
           'Held until named actual full26 Idle-float root review literal is supplied before freeze')
    D.need(D.sha(WITNESS)==WITNESS_SHA and D.sha(ROOT_REVIEW)==ROOT_REVIEW_SHA,
           'Actual source25 full26 Idle-float witness/root bytes changed')
    witness=D.read(WITNESS)
    review=D.read(ROOT_REVIEW)
    D.need(review['schema']=='mises-root-actual-Idle26-finite-Win-hold-witness-review-v1'and
           review['actual_idle_float_witness_sha256']==WITNESS_SHA and
           review['accepted_for_runtime_guarded_finite_Win_serializer_preparation_only']and
           review['group_runtime_actual_source_held_counterexample_required']and
           review['Wait275_Lose36_LOOP_and_shared_source17_writer_unchanged_required']and
           review['all41_helpers116_inputs_and_archives_verified'],
           'Actual Idle26 root review authorizes runtime-guarded finite-Win preparation only')
    D.need(witness['diagnostic_completed']and witness['actual_source25_sha256']==D.SOURCE_SHA and
           witness['actual_one_tick_source_constant_endpoint_exact_counterexample']and
           witness['source_basis_Idle0_exact_and_all26_integer_endpoints_exact']and
           witness['original22_static_programs_including_root_exact']and
           witness['source_old25_Actions_assets_current27_prospective41_exact']and
           not witness['group_strict_visual_native_or_install_accepted'],
           'Actual finite-Win risk must come from measured source Idle, never profile rest')
    rows={r['joint']:r for r in witness['actual_four_CUBIC_joint_rows']}
    D.need(set(rows)=={7,8,10,11}and rows[10]['actual_fitted_rate_words'][0][:3]==[2,-1,2]and
           rows[11]['actual_fitted_rate_words'][0][3]==-7 and rows[11]['actual_fitted_rate_words'][1][3]==7,
           'Measured four-joint source constant/native endpoint rate counterexample changed')
    return witness


class MenuScene(OriginalMenuScene):
    def study_packet(self,name,loop=False):
        # The looping Wait275/Lose36 path is the exact existing implementation.
        if loop:return super().study_packet(name,loop)
        witness=causal_guard()
        D.need(name in{D.STUDY[s]['action']for s in('MENU_WIN1_STUDY','MENU_WIN2_STUDY')},
               'Only the two original finite120 Win study Actions are eligible')
        negative,report,old_values,linear=super().study_packet(name,False)
        D.need(report['duration_ticks']==120 and not report['loop'],'Same original finite120 Win source required')
        idle_tracks=decode_tracks((D.TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
        idle_packed=np.array([idle_tracks[j].sample(0)for j in range(26)])
        idle_values=np.array([unpack_pose(v)for v in idle_packed])
        self.select('MISES_IDLE');source_idle,unused,unused2=self.sample(0,idle_tracks)
        idle_basis={b.name:np.asarray(b.matrix_basis).copy()for b in self.rig.pose.bones}
        D.need(np.array_equal(source_idle,np.asarray(witness['actual_all26_source_Idle0'])),
               'Actual scene Idle26 locals differ from measured full26 float authority')
        self.select(name);desired=[]
        for q in range(481):
            source,unused,unused2=self.sample(q/4,linear);desired.append(source)
            if q>=456:
                D.need(all(np.array_equal(np.asarray(b.matrix_basis),idle_basis[b.name])for b in self.rig.pose.bones),
                       'Every held source bone basis must already be exact Idle0; do not flatten motion')
        desired=np.asarray(desired)
        D.need(np.array_equal(desired[456:],np.repeat(source_idle[None,:,:],25,axis=0)),
               'Every held all26 source local channel must be exact constant measured Idle0')
        fixed=np.array([[linear[j].sample(t)for j in range(26)]for t in range(121)])
        D.need(np.array_equal(fixed[114:],np.repeat(idle_packed[None,:,:],7,axis=0)),
               'Every existing held integer endpoint must already be exact native Idle0')
        bad=np.argwhere(old_values[456:]!=idle_values[None,:,:])
        D.need(len(bad)>0 and all(self.profile['joints'][int(j)]['name']in D.ALLOWED for q,j,c in bad),
               'Actual original group runtime hold counterexample must reproduce only within authored four joints')
        pointers=[(int.from_bytes(negative[j*4:j*4+4],'big')&65535)*4 for j in range(26)]+[len(negative)]
        scripts={};changed_rates=0;active=[]
        for joint in self.profile['joints']:
            j=joint['index']
            if joint['name']not in D.ALLOWED:scripts[j]=negative[pointers[j]:pointers[j+1]];continue
            active.append(j);parts=[]
            for t in range(120):
                rates=fit_rates(desired[t*4:t*4+5,j],fixed[t:t+2,j])
                if t>=114:changed_rates+=int(np.count_nonzero(rates));rates=np.zeros((2,9),int)
                interval=encode_interval(fixed[t:t+2,j],rates)
                if not parts:parts.append(interval[:20])
                parts.append(interval[20:80])
            payload=b''.join(parts)+b'\0\0';scripts[j]=payload+bytes(-len(payload)%4)
        binary=serialize_tracks(scripts,26)
        D.need(len(binary)==len(negative)and binary[:104]==negative[:104],
               'Complete original26 header/order/relocation/File length must remain exact')
        values=np.empty((481,26,9));import figatree as FT
        for j in range(26):
            pointer,endpointer=pointers[j:j+2]
            if j in active:
                D.need(binary[pointer:pointer+20+114*60]==negative[pointer:pointer+20+114*60]and
                       binary[endpointer-4:endpointer]==negative[endpointer-4:endpointer],
                       'Finite policy changed any pre114 program bytes or ordinary END/padding')
            else:D.need(binary[pointer:endpointer]==negative[pointer:endpointer],
                        'Any unauthored/root STEP/WAIT program byte changed')
            parsed,end=sample16(binary,pointer,481,step=.25);integer,integer_end=FT.simulate16(binary,pointer,121)
            D.need((end,integer_end,len(parsed),len(integer))==(480,120,481,121),
                   'Original finite120 ordinary END/reader clocks changed')
            values[:,j]=[[r[b]for b in BITS]for r in parsed]
            D.need(np.array_equal(np.array([[r[b]for b in BITS]for r in integer]),
                                  np.array([unpack_pose(v[j])for v in fixed])),
                   'Any original finite Win packed integer endpoint changed')
        D.need(np.array_equal(values[:457],old_values[:457])and
               np.array_equal(values[456:],np.repeat(idle_values[None,:,:],25,axis=0)),
               'All pre114 quarters exact; all25 held quarters must be exact native Idle0')
        report=dict(report,finite_Win_exact_hold_policy=dict(
            actual_float_witness_sha256=WITNESS_SHA,actual_float_root_review_sha256=ROOT_REVIEW_SHA,
            original_negative_packet_sha256=hashlib.sha256(negative).hexdigest(),
            new_packet_sha256=hashlib.sha256(binary).hexdigest(),runtime_original_group_counterexample_scalars=int(len(bad)),
            source_bases_and_all26_held_locals_exact_Idle0=True,all121_integer_poses_exact=True,
            all22_static_programs_and_pre114_program_bytes_quarters_exact=True,
            zero_rate_intervals=[114,115,116,117,118,119],changed_nonzero_rate_scalars=changed_rates,
            Wait_Lose_LOOP_and_root_STEP_WAIT_and_original17_shared_writer_unchanged=True))
        return binary,report,values,linear
