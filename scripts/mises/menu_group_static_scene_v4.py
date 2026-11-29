"""Own menu study packet: exact static joints + unchanged per-tick CUBIC fit.

Old17 reproduction remains the frozen SourceScene.cubic_packet method.
No shared writer changes; loop programs use the existing typed displacement.
"""
import struct
import json
import bpy
from mathutils import Matrix,Euler
import hashlib
from pathlib import Path
import numpy as np
from scripts.mises.taunt_scene_v1 import SourceScene, actions, assets, curves
from scripts.mises.menu_group_data_v1 import need, ALLOWED
from scripts.mises.cubic_interval import BITS, fit_rates, encode_interval
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import (
    decode_tracks, unpack_pose, encode_track, serialize_tracks, _command)
from scripts.godzilla.motion_samples import sample16


FAILURE=Path(__file__).resolve().parents[2]/'artifacts/mises/menu-source-20261129/group-hold-v2/authoring.json'
FAILURE_SHA='3b6108cdcc0ec28ebb079a2047812000d4add65a008b80b19e594e563949862d'


def static_api_causal_guard():
    import json
    need(hashlib.sha256(FAILURE.read_bytes()).hexdigest()==FAILURE_SHA,'Actual prior static-float API failure bytes changed')
    r=json.loads(FAILURE.read_bytes())
    need(r['schema']=='mises-source-only-four-menu-author-v1'and not r['pass_all']and not r['clips']and
         'Packed channels must be signed 16-bit integers'in r['exception']and
         'menu_group_scene_v1.py'in r['exception'],'Preserve actual failed Wait static-track call; no prior source29')
    return r


NUMERIC_WITNESS=Path(__file__).resolve().parents[2]/'artifacts/mises/menu-static-fractional-diagnosis-v1/static-fractional-diagnosis.json'
NUMERIC_WITNESS_SHA='48be2140f08d006d0fff84fc8c5f7f2e7544642660ab5bc74be752abd6c33787'
NUMERIC_ROOT=NUMERIC_WITNESS.parent/'root-static-fractional-witness-review-v1.json'
NUMERIC_ROOT_SHA='cc9ef086bb85ca17dfc8b9896291288fd46eb5d6bcef744ecdf8bea5fdc88445'
NUMERIC_JOINTS={12:'hand.R',13:'item_light'}


def numerical_causal_guard():
    need(hashlib.sha256(NUMERIC_WITNESS.read_bytes()).hexdigest()==NUMERIC_WITNESS_SHA and
         hashlib.sha256(NUMERIC_ROOT.read_bytes()).hexdigest()==NUMERIC_ROOT_SHA,
         'Actual two-static Float32 cancellation witness/root bytes changed')
    witness=json.loads(NUMERIC_WITNESS.read_bytes());review=json.loads(NUMERIC_ROOT.read_bytes())
    need(review['actual_diagnostic_sha256']==NUMERIC_WITNESS_SHA and
         review['accepted_for_distinct_two_static_joint_guarded_numerical_method_preparation_only']and
         review['no_global_sampler_replacement_authorized']and
         witness['measurements_completed']and witness['exact_original_guard_reproduced']==
         'Source-invariant joint has unexpected fractional local variation'and
         witness['old25_actions_exact_in_memory']and witness['original_assets_exact_in_memory']and
         witness['stopped_before_candidate_or_packet_save'],
         'Measured first Wait is preparation authority only, never source29 acceptance')
    rows={row['joint']:row for row in witness['measurement']['rows']if row['fails_original_1e_4']}
    need(set(rows)==set(NUMERIC_JOINTS)and all(rows[j]['name']==n for j,n in NUMERIC_JOINTS.items()),
         'Exactly measured hand.R12/item_light13 domain; root0 excluded')
    return rows


def guarded_static_variation(subject,action,joint,linear,desired,duration):
    witness=numerical_causal_guard();j=joint['index'];name=joint['name'];parent=joint['parent']
    need(NUMERIC_JOINTS.get(j)==name and parent is not None and name not in ALLOWED,
         'Only the two explicitly measured unauthored nonroot joints are eligible')
    bone=subject.rig.data.bones[name];pose=subject.rig.pose.bones[name]
    need(bone.inherit_scale=='FULL'and bone.use_inherit_rotation and bone.use_local_location and
         not pose.constraints and not subject.rig.constraints,
         'Exact FULL/inherit-rotation/local-location/no-constraint policy required at runtime')
    keyed=[]
    for curve in curves(action):
        if curve.data_path.startswith('pose.bones['+json.dumps(name)+'].'):
            points=list(curve.keyframe_points)
            need(points and not curve.modifiers and all(k.co.y==points[0].co.y for k in points)and
                 all(k.interpolation=='LINEAR'for k in points),
                 'Every source key must be exactly constant and LINEAR; no new motion or curve flattening')
            keyed.append(dict(path=curve.data_path,index=curve.array_index,keys=len(points),
                              constant_value=float(points[0].co.y),maximum_variation=0.))
    need(len(keyed)==6 and{(v['path'].rsplit('.',1)[-1],v['index'])for v in keyed}==
         {(prop,i)for prop in('rotation_euler','scale')for i in range(3)},
         'Actual two-joint original six Euler/scale channels only; no undeclared translation authoring')
    a=np.asarray(subject.a,dtype=float);ai=np.asarray(subject.ai,dtype=float)
    bp=np.asarray(subject.bind[parent],dtype=float);bi=np.asarray(subject.bind[j],dtype=float)
    rp=np.asarray(subject.rig.data.bones[subject.profile['joints'][parent]['name']].matrix_local,dtype=float)
    ri=np.asarray(bone.matrix_local,dtype=float)
    rpi=np.asarray(subject.rest[parent],dtype=float);rii=np.asarray(subject.rest[j],dtype=float)
    subject.select(action.name);basis0=None;locals64=[];basis_variation=0.;reconstruction=0.
    for q in range(duration*4+1):
        tick=q/4;subject.scene.frame_set(q//4,subframe=(q%4)/4)
        evaluated=subject.rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pb=np.asarray(evaluated.pose.bones[name].matrix_basis,dtype=float)
        if basis0 is None:basis0=pb.copy()
        need(np.array_equal(pb,basis0),'Every actual evaluated quarter basis must remain bit-exact constant')
        child=np.asarray(evaluated.pose.bones[name].matrix,dtype=float)
        pp=np.asarray(evaluated.pose.bones[subject.profile['joints'][parent]['name']].matrix,dtype=float)
        chain=pp@np.linalg.inv(rp)@ri@pb
        reconstruction=max(reconstruction,float(np.abs(chain-child).max()))
        need(reconstruction<=2e-7,'Actual per-joint pose-chain reconstruction exceeds measured2e-7 eligibility')
        parent_world=a@pp@rpi@ai@bp;child_world=a@child@rii@ai@bi
        local=np.linalg.solve(parent_world,child_world)
        # Exact measured numerical method: Float64 parent-world inverse,
        # followed by existing mathutils XYZ/scale extraction. No source write.
        m=Matrix(local.tolist());ref=unpack_pose(linear[j].sample(tick))
        angle=m.to_euler('XYZ',Euler(ref[:3],'XYZ'))
        locals64.append([*angle,*m.translation,*m.to_scale()])
    locals64=np.asarray(locals64)
    actual_variation=float(np.abs(locals64-locals64[0]).max())
    need(actual_variation<=1e-4,'Same unchanged1e-4 local-variation guard using measured eligible Float64 method')
    float32_variation=float(np.abs(desired[:,j]-desired[0,j]).max())
    if action.name=='MISES_MENU_WAIT_STUDY':
        need(float32_variation==witness[j]['actual_source_local_variation']and float32_variation>1e-4,
             'Actual frozen first Wait Float32 guard failure must reproduce for each measured joint')
    return actual_variation,dict(joint=j,name=name,source_action=action.name,duration=duration,
        quarters=duration*4+1,actual_diagnostic_sha256=NUMERIC_WITNESS_SHA,actual_root_sha256=NUMERIC_ROOT_SHA,
        original_Float32_local_variation=float32_variation,Float64_derived_local_variation=actual_variation,
        unchanged_limit=1e-4,all_quarter_evaluated_basis_exact=True,keyed_constant_channels=keyed,
        inherit_scale='FULL',inherit_rotation=True,local_location=True,constraints=[],
        maximum_actual_pose_chain_reconstruction_error=reconstruction,reconstruction_limit=2e-7,
        original_desired_array_for_four_authored_joints_and_other20_static_untouched=True,
        global_SourceScene_sampler_or_source_pose_changed=False)


class MenuScene(SourceScene):
    def study_packet(self, name, loop=False):
        import figatree as FT
        static_api_causal_guard()
        action = self.select(name)
        linear_bytes, report = export_action(self.profile, self.rig, action, loop=loop)
        linear = decode_tracks(linear_bytes, 26)
        duration = report['duration_ticks']
        self.select(name)
        desired = np.array([self.sample(q / 4, linear)[0] for q in range(duration * 4 + 1)])
        fixed = np.array([[linear[j].sample(t) for j in range(26)] for t in range(duration + 1)])
        scripts, static_rows, static_types = {}, [], []
        numerical_policies=[];pre_guard_static_streams={}
        for joint in self.profile['joints']:
            j = joint['index']
            if joint['name'] not in ALLOWED:
                need(np.array_equal(fixed[:, j], np.broadcast_to(fixed[0, j], fixed[:, j].shape)),
                     'Unauthored joint must retain exact constant packed integer channels')
                if j in NUMERIC_JOINTS:
                    variation,policy=guarded_static_variation(self,action,joint,linear,desired,duration)
                    numerical_policies.append(policy)
                else:
                    variation = float(np.abs(desired[:, j] - desired[0, j]).max())
                    need(variation <= 1e-4, 'Source-invariant joint has unexpected fractional local variation')
                packed = fixed[:, j]
                need(np.isfinite(packed).all()and np.array_equal(packed,np.trunc(packed))and
                     (packed>=-32768).all()and (packed<=32767).all(),
                     'Static native sampled endpoints must already be finite exact signed16 integers; no rounding')
                raw = packed.tolist()
                need(packed.dtype.kind=='f'and all(type(v)is float for row in raw for v in row),
                     'Actual prior float-list sampler API counterexample changed')
                try:
                    encode_track(raw,loop=loop)
                except ValueError as error:
                    need(str(error)=='Packed channels must be signed 16-bit integers',
                         'Original strict writer rejected a different static-track requirement')
                    original_rejection=str(error)
                else:raise ValueError('Original static float-list call unexpectedly accepted; do not reinterpret prior failure')
                typed=[[int(v)for v in row]for row in raw]
                need(np.array_equal(np.asarray(typed),packed)and all(type(v)is int for row in typed for v in row),
                     'Own static API transport changed a sampled integer value')
                pre_guard_static_streams[j]=encode_track(typed,loop=loop)
                scripts[j] = encode_track(typed, loop=loop)
                need(scripts[j]==pre_guard_static_streams[j], 'Original preguard signed16 static writer bytes must remain exact')
                word_bytes=struct.pack('>'+str(len(typed)*9)+'h',*(v for row in typed for v in row))
                static_types.append(dict(joint=j,name=joint['name'],source_action=name,duration=duration,loop=loop,
                    actual_sample_dtype=str(packed.dtype),actual_raw_Python_type=type(raw[0][0]).__name__,
                    actual_first_raw_sample=raw[0],actual_first_typed_sample=typed[0],frames=len(typed),
                    original_strict_writer_rejection=original_rejection,all_finite_integral_int16_before_conversion=True,
                    every_sampled_value_exact_after_conversion=True,no_rounding_clamping_or_value_change=True,
                    sampled_signed16_word_sha256=hashlib.sha256(word_bytes).hexdigest()))
                static_rows.append(dict(joint=j, name=joint['name'], source_local_variation=variation,
                                        exact_packed_integer_channels=True))
            else:
                segments = []
                for t in range(duration):
                    interval = encode_interval(fixed[t:t + 2, j], fit_rates(desired[t * 4:t * 4 + 5, j], fixed[t:t + 2, j]))
                    if not segments:
                        segments.append(interval[:20])
                    segments.append(interval[20:80])
                payload = b''.join(segments)
                if loop:
                    need(np.array_equal(fixed[0, j], fixed[-1, j]), 'Loop packed first/final must be exact')
                    displacement = -(len(payload) + 2)
                    need(-32768 <= displacement < 0, 'Existing signed16 loop range unchanged')
                    payload += _command(13) + struct.pack('>h', displacement)
                else:
                    payload += _command(0)
                scripts[j] = payload + bytes(-len(payload) % 4)
        binary = serialize_tracks(scripts, 26)
        need(len(binary) <= 262140, 'Actual complete File cap unchanged; no channel/owner drops')
        samples = duration * 8 + 1 if loop else duration * 4 + 1
        values = np.empty((samples, 26, 9))
        maximum_two_cycle = 0.
        for j in range(26):
            pointer = (int.from_bytes(binary[j * 4:j * 4 + 4], 'big') & 65535) * 4
            info = {}
            parsed, end = sample16(binary, pointer, samples, info=info, step=.25)
            integer, integer_end = FT.simulate16(binary, pointer, duration + 1)
            need(end == duration * 4 and integer_end == duration and bool(info.get('looped')) == loop,
                 'Independent first END/LOOP clocks and typed loop semantics required')
            values[:, j] = [[row[b] for b in BITS] for row in parsed]
            need(np.array_equal(np.array([[row[b] for b in BITS] for row in integer]),
                                np.array([unpack_pose(v[j]) for v in fixed])), 'Every packed integer endpoint exact')
            if loop:
                error = float(np.abs(values[duration * 4:duration * 8 + 1, j] - values[:duration * 4 + 1, j]).max())
                maximum_two_cycle = max(maximum_two_cycle, error)
                need(error <= 1e-4, 'Independent two-cycle quarter parity; no control-flow/clock waiver')
        need({p['joint']for p in numerical_policies}==set(NUMERIC_JOINTS),'Both runtime eligibility records required for every actual take')
        for policy in numerical_policies:
            j=policy['joint'];target=np.asarray(unpack_pose(fixed[0,j]))
            need(np.array_equal(values[:,j],np.repeat(target[None,:],samples,axis=0)),
                 'Every actual output static quarter scalar must stay bit-exact original sampled integer words')
            policy.update(output_signed16_integer_words_unchanged=True,all_output_quarter_scalars_exact_original_packed_initial=True,
                preguard_static_writer_program_sha256=hashlib.sha256(pre_guard_static_streams[j]).hexdigest(),
                actual_static_writer_program_sha256=hashlib.sha256(scripts[j]).hexdigest())
        detail = dict(report, loop=loop, actual_bytes=len(binary), static_joints=static_rows,
                      two_static_guarded_Float64=numerical_policies,
                      full_CUBIC_joints=sorted(j['index'] for j in self.profile['joints'] if j['name'] in ALLOWED),
                      static_packed_integer_API=static_types,actual_prior_static_API_failure_sha256=FAILURE_SHA,
                      maximum_two_cycle_reader_error=maximum_two_cycle,
                      native_player_or_heap_or_performance_verified=False)
        return binary, detail, values[:duration * 4 + 1], linear
