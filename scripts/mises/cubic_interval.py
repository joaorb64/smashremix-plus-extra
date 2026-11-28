"""Mises-only finite one-tick native16 CUBIC study, outside the old codec.

The endpoint values are existing packed integers. Two endpoint rates fit the
three authored interior quarter values. Native rates and values use different
fixed-point scales; neither values nor rates are clamped.

Primary semantics: ftanim.c SetTargetRate / SetValRateBlock, then objanim.c
gcGetInterpValueCubic. This accepts only the exact emitted finite grammar.
It is an offline reader, not a native CPU execution claim.
"""
import math
import struct

import numpy as np

BITS = (0, 1, 2, 4, 5, 6, 7, 8, 9)
FLAGS = 0x3F7
VALUE_FACTORS = np.array([512.] * 3 + [4.] * 3 + [4096.] * 3)
RATE_FACTORS = np.array([512.] * 3 + [32.] * 3 + [8192.] * 3)


def hermite(start, end, rate_start, rate_end, time):
    t = float(time)
    if not 0 <= t <= 1 or not math.isfinite(t):
        raise ValueError('Only the actual finite interval [0, 1] is supported')
    return ((2*t**3 - 3*t**2 + 1)*start + (-2*t**3 + 3*t**2)*end
            + (t**3 - 2*t**2 + t)*rate_start + (t**3 - t**2)*rate_end)


def fit_rates(desired, endpoints):
    desired, endpoints = np.asarray(desired, float), np.asarray(endpoints, float)
    if desired.shape != (5, 9) or endpoints.shape != (2, 9):
        raise ValueError('Five true quarter TRS poses and two fixed packed endpoints required')
    if not np.isfinite(desired).all() or not np.isfinite(endpoints).all():
        raise ValueError('Nonfinite source TRS')
    if not np.equal(endpoints, np.rint(endpoints)).all() or np.abs(endpoints).max() > 32768 or (endpoints > 32767).any():
        raise ValueError('Existing packed endpoint is not signed16')
    values = endpoints / VALUE_FACTORS
    t = np.array([.25, .5, .75])
    basis = np.column_stack((t**3 - 2*t**2 + t, t**3 - t**2))
    fixed = (2*t**3 - 3*t**2 + 1)[:, None]*values[0] + (-2*t**3 + 3*t**2)[:, None]*values[1]
    rates = np.linalg.lstsq(basis, desired[1:4] - fixed, rcond=None)[0]
    packed = np.rint(rates * RATE_FACTORS)
    if not np.isfinite(packed).all() or (packed < -32768).any() or (packed > 32767).any():
        raise ValueError('Actual fitted native rate exceeds signed16; no clamping')
    return packed.astype(int)


def encode_interval(endpoints, packed_rates):
    endpoints, rates = np.asarray(endpoints), np.asarray(packed_rates)
    if endpoints.shape != (2, 9) or rates.shape != (2, 9):
        raise ValueError('Two complete endpoint poses and rates required')
    def words(values):
        values = list(values)
        if any(int(v) != v or not -32768 <= v <= 32767 for v in values):
            raise ValueError('Native channel must be signed16')
        return struct.pack('>' + 'h'*len(values), *map(int, values))
    data = struct.pack('>H', 10 << 11 | FLAGS << 1) + words(endpoints[0])
    data += struct.pack('>H', 6 << 11 | FLAGS << 1) + words(rates[0])
    data += struct.pack('>HH', 4 << 11 | FLAGS << 1 | 1, 1)
    data += words([v for pair in zip(endpoints[1], rates[1]) for v in pair])
    data += b'\0\0'
    return data + bytes(-len(data) % 4)


def read_interval(data):
    """Reject every grammar except STEP-all, RATE-all, CUB_BLOCK-all(1), END."""
    cursor = 0
    def word(signed=False):
        nonlocal cursor
        if cursor + 2 > len(data):
            raise ValueError('Truncated native interval')
        result = struct.unpack_from('>h' if signed else '>H', data, cursor)[0]
        cursor += 2
        return result
    def expect(value):
        if word() != value:
            raise ValueError('Unexpected opcode/flags/time in bounded native interval')
    expect(10 << 11 | FLAGS << 1)
    start = np.array([word(True) for _ in BITS]) / VALUE_FACTORS
    expect(6 << 11 | FLAGS << 1)
    rate_start = np.array([word(True) for _ in BITS]) / RATE_FACTORS
    expect(4 << 11 | FLAGS << 1 | 1)
    expect(1)
    pairs = np.array([[word(True), word(True)] for _ in BITS])
    expect(0)
    if len(data) % 4 or any(data[cursor:]) or len(data) - cursor > 3:
        raise ValueError('Unexpected bytes after actual finite END')
    return start, pairs[:, 0] / VALUE_FACTORS, rate_start, pairs[:, 1] / RATE_FACTORS


def sample_interval(data, time):
    return hermite(*read_interval(data), time)
