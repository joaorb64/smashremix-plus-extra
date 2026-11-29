"""Own menu study packet: exact static joints + unchanged per-tick CUBIC fit.

Old17 reproduction remains the frozen SourceScene.cubic_packet method.
No shared writer changes; loop programs use the existing typed displacement.
"""
import struct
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
        for joint in self.profile['joints']:
            j = joint['index']
            if joint['name'] not in ALLOWED:
                need(np.array_equal(fixed[:, j], np.broadcast_to(fixed[0, j], fixed[:, j].shape)),
                     'Unauthored joint must retain exact constant packed integer channels')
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
                scripts[j] = encode_track(typed, loop=loop)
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
        detail = dict(report, loop=loop, actual_bytes=len(binary), static_joints=static_rows,
                      full_CUBIC_joints=sorted(j['index'] for j in self.profile['joints'] if j['name'] in ALLOWED),
                      static_packed_integer_API=static_types,actual_prior_static_API_failure_sha256=FAILURE_SHA,
                      maximum_two_cycle_reader_error=maximum_two_cycle,
                      native_player_or_heap_or_performance_verified=False)
        return binary, detail, values[:duration * 4 + 1], linear
