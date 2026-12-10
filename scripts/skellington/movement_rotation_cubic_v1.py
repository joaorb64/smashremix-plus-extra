"""Opt-in finite native16 rotation grammar for Jack's six measured scripts.

Existing engine AObjEvent16: initial STEP9(10), RATE3(6), blocking CUB3(4,
duration1), END(0). Values/rates are signed16 /512 radians(/tick). References:
ftAnimParseDObjFigatree, gcPlayDObjAnimJoint, and the existing generic figatree
reader. No source authoring, F32 mode, rest defaults, saturation, or shared
decoder change. All non-selected scripts and all integer codes remain exact.
"""
from dataclasses import dataclass
import math
import struct

import numpy as np
from scripts.skellington_humanoid.animation import decode_tracks as decode_linear, decode_track, serialize_tracks

DURATIONS = {'USP_GROUND':38, 'JUMP':35, 'JUMP_BACK':40, 'JUMP_AERIAL':50, 'JUMP_AERIAL_BACK':35}
ROTATIONS = {'USP_GROUND':(12,), 'JUMP':(5,11), 'JUMP_BACK':(5,11),
             'JUMP_AERIAL':(), 'JUMP_AERIAL_BACK':(6,)}
ALL_FLAGS, ROT_FLAGS = 0x3F7, 7


def need(value, message):
    if not value:
        raise ValueError(message)


def finite(value, shape):
    raw = np.asarray(value)
    need(raw.shape == shape and raw.dtype.kind in 'ifu', 'Exact finite numeric operand shape required')
    result = np.asarray(value, float)
    need(np.isfinite(result).all(), 'Nonfinite native curve operand')
    return result


def signed(value, shape):
    a = finite(value, shape)
    need(np.equal(a, np.rint(a)).all() and (a >= -32768).all() and (a <= 32767).all(),
         'Signed16 integer operands required, no saturation')
    return a.astype(int)


def slices(raw):
    need(type(raw) is bytes and len(raw) >= 104 and len(raw)%4 == 0, 'Complete aligned26-pointer packet required')
    offsets = []
    for i in range(26):
        word = struct.unpack_from('>I', raw, i*4)[0]
        nxt, target = word>>16, (word&65535)*4
        need(nxt == (i+1 if i<25 else 65535) and 104 <= target <= len(raw)-4,
             'Exact26 populated acyclic native pointer chain required')
        offsets.append(target)
    need(offsets[0] == 104 and offsets == sorted(set(offsets)), 'Distinct increasing script spans required')
    return [raw[a:b] for a,b in zip(offsets, offsets[1:]+[len(raw)])]


def fit_rates(desired, endpoints):
    desired = finite(desired, (5,3))
    endpoints = signed(endpoints, (2,3))/512
    t = np.asarray([.25,.5,.75])
    design = np.column_stack((t**3-2*t*t+t, t**3-t*t))
    fixed = (2*t**3-3*t*t+1)[:,None]*endpoints[0]+(-2*t**3+3*t*t)[:,None]*endpoints[1]
    rates = np.linalg.lstsq(design, desired[1:4]-fixed, rcond=None)[0]
    return signed(np.rint(rates*512), (2,3))


@dataclass(frozen=True)
class RotationTrack:
    initial: tuple
    endpoints: tuple
    rates: tuple
    duration: int
    loop: bool = False

    @property
    def final(self):
        return (*self.endpoints[-1], *self.initial[3:])

    def sample(self, frame):
        need(math.isfinite(frame) and frame >= 0, 'Finite nonnegative native time required')
        if frame >= self.duration:
            return self.final
        i = math.floor(frame)
        t = frame-i
        a,b = self.endpoints[i:i+2]
        m,n = self.rates[i]
        rotation = tuple((2*t**3-3*t*t+1)*x+(-2*t**3+3*t*t)*y+
            (t**3-2*t*t+t)*u+(t**3-t*t)*v for x,y,u,v in zip(a,b,m,n))
        return (*rotation, *self.initial[3:])


def read_rotation(raw, duration):
    need(type(duration) is int and duration in (35,38,40), 'Only four measured finite role clocks supported')
    need(type(raw) is bytes and len(raw) == 24*(duration+1), 'Exact bounded finite rotation script size required')
    cursor = 0
    def take(fmt):
        nonlocal cursor
        size = struct.calcsize(fmt)
        need(cursor+size <= len(raw), 'Truncated typed native command')
        result = struct.unpack_from(fmt, raw, cursor)
        cursor += size
        return result
    def expect(word):
        need(take('>H')[0] == word, 'Unexpected typed opcode/flags/duration')
    expect(10<<11|ALL_FLAGS<<1)
    initial = take('>9h')
    endpoints, rates = [initial[:3]], []
    for _ in range(duration):
        expect(6<<11|ROT_FLAGS<<1)
        start = take('>3h')
        expect(4<<11|ROT_FLAGS<<1|1)
        expect(1)
        pairs = take('>6h')
        endpoints.append(pairs[::2])
        rates.append((start,pairs[1::2]))
    expect(0)
    need(cursor == len(raw)-2 and raw[cursor:] == bytes(2), 'Finite END/padding/trailing stream differs')
    return RotationTrack(initial,tuple(endpoints),tuple(rates),duration)


def encode_rotation(initial, endpoints, rates, duration):
    initial = signed(initial, (9,))
    endpoints = signed(endpoints, (duration+1,3))
    rates = signed(rates, (duration,2,3))
    need(np.array_equal(initial[:3],endpoints[0]), 'Initial rotation and first endpoint differ')
    words = lambda v: struct.pack('>'+str(v.size)+'h', *map(int,v.flat))
    out = bytearray(struct.pack('>H',10<<11|ALL_FLAGS<<1)+words(initial))
    for i in range(duration):
        out += struct.pack('>H',6<<11|ROT_FLAGS<<1)+words(rates[i,0])
        out += struct.pack('>HH',4<<11|ROT_FLAGS<<1|1,1)+words(np.column_stack((endpoints[i+1],rates[i,1])))
    out += bytes(4)  # native END word and exact word-alignment padding.
    read_rotation(bytes(out),duration)
    return bytes(out)


def decode_mixed(slot, raw):
    need(slot in DURATIONS, 'Only declared five movement roles supported')
    if not ROTATIONS[slot]:
        slices(raw)
        tracks = decode_linear(raw,26)
    else:
        scripts = slices(raw)
        tracks = {i:(read_rotation(script,DURATIONS[slot]) if i in ROTATIONS[slot] else decode_track(script))
                  for i,script in enumerate(scripts)}
    need(set(tracks) == set(range(26)) and all(t.duration == DURATIONS[slot] and t.loop is False and all(v is not None for v in t.initial)
             for t in tracks.values()), 'Exact finite explicit9-channel initialized role required')
    return tracks


def validate(slot, raw, reference):
    need(slot in DURATIONS, 'Unknown movement role')
    if not ROTATIONS[slot]:
        need(raw == reference, 'Entire earned AirJump packet must remain RAW exact')
        decode_mixed(slot,raw)
        return []
    actual, old = slices(raw), slices(reference)
    base = decode_linear(reference,26)
    need(set(base) == set(range(26)) and all(t.duration == DURATIONS[slot] and t.loop is False for t in base.values()),
         'Exact original finite26-track role required')
    tracks = decode_mixed(slot,raw)
    rows = []
    for i in range(26):
        if i not in ROTATIONS[slot]:
            need(actual[i] == old[i], 'Protected other joint script RAW changed')
            continue
        initial = tuple(base[i].sample(0))
        need(tuple(tracks[i].initial) == initial, 'All9 original initial values must stay exact')
        for t in range(DURATIONS[slot]+1):
            need(tuple(tracks[i].sample(t)) == tuple(base[i].sample(t)),
                 'Every original9-field integer code must stay exact')
        need(all(tuple(base[i].sample(t)[3:]) == initial[3:] for t in range(DURATIONS[slot]+1)),
             'Selected native rotation-only scripts need exact static nonrotation fields')
        rows.append(dict(joint=i,script_bytes=len(actual[i]),duration=DURATIONS[slot],
            original_integer9_fields_exact=True,static_T_S_exact=True))
    return rows


def build(slot, reference, desired_rotations):
    need(slot in DURATIONS and set(desired_rotations) == set(ROTATIONS[slot]), 'Exactly declared six-script role scope required')
    if not ROTATIONS[slot]:
        validate(slot,reference,reference)
        return reference,[]
    duration = DURATIONS[slot]
    base = decode_linear(reference,26)
    scripts = slices(reference)
    records = []
    for i in ROTATIONS[slot]:
        desired = finite(desired_rotations[i], (4*duration+1,3))
        initial = signed(base[i].sample(0), (9,))
        endpoints = signed([base[i].sample(t)[:3] for t in range(duration+1)], (duration+1,3))
        rates = np.asarray([fit_rates(desired[4*t:4*t+5],endpoints[t:t+2]) for t in range(duration)])
        scripts[i] = encode_rotation(initial,endpoints,rates,duration)
        records.append(dict(joint=i,value_code_min=endpoints.min(axis=0).tolist(),value_code_max=endpoints.max(axis=0).tolist(),
            rate_code_min=rates.min(axis=(0,1)).tolist(),rate_code_max=rates.max(axis=(0,1)).tolist(),
            intervals=duration,script_bytes=len(scripts[i]),one_analytic_fit_per_interval=True))
    raw = serialize_tracks(dict(enumerate(scripts)),26)
    validate(slot,raw,reference)
    return raw,records
