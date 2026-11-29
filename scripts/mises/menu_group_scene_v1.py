"""Own menu study packet: exact static joints + unchanged per-tick CUBIC fit.

Old17 reproduction remains the frozen SourceScene.cubic_packet method.
No shared writer changes; loop programs use the existing typed displacement.
"""
import struct
import numpy as np
from scripts.mises.taunt_scene_v1 import SourceScene, actions, assets, curves
from scripts.mises.menu_group_data_v1 import need, ALLOWED
from scripts.mises.cubic_interval import BITS, fit_rates, encode_interval
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import (
    decode_tracks, unpack_pose, encode_track, serialize_tracks, _command)
from scripts.godzilla.motion_samples import sample16


class MenuScene(SourceScene):
    def study_packet(self, name, loop=False):
        import figatree as FT
        action = self.select(name)
        linear_bytes, report = export_action(self.profile, self.rig, action, loop=loop)
        linear = decode_tracks(linear_bytes, 26)
        duration = report['duration_ticks']
        self.select(name)
        desired = np.array([self.sample(q / 4, linear)[0] for q in range(duration * 4 + 1)])
        fixed = np.array([[linear[j].sample(t) for j in range(26)] for t in range(duration + 1)])
        scripts, static_rows = {}, []
        for joint in self.profile['joints']:
            j = joint['index']
            if joint['name'] not in ALLOWED:
                need(np.array_equal(fixed[:, j], np.broadcast_to(fixed[0, j], fixed[:, j].shape)),
                     'Unauthored joint must retain exact constant packed integer channels')
                variation = float(np.abs(desired[:, j] - desired[0, j]).max())
                need(variation <= 1e-4, 'Source-invariant joint has unexpected fractional local variation')
                scripts[j] = encode_track(fixed[:, j].tolist(), loop=loop)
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
                      maximum_two_cycle_reader_error=maximum_two_cycle,
                      native_player_or_heap_or_performance_verified=False)
        return binary, detail, values[:duration * 4 + 1], linear
