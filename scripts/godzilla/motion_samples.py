"""Godzilla-only fractional offline DObj sampling; no native CPU claim.

Copied command semantics from the frozen generic native16/native32 readers.
The five time-advance operations take an explicit step; command payloads and
track rates retain original native units. Integer parity against both original
readers is required on every actual resource before quarter-surface review.
Returned loop/end indices count output samples, rather than whole frames.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import figatree as FT

END, WAIT, LIN_BLOCK, LIN, CUB_BLOCK, CUB, RATE, CUB0_BLOCK, CUB0, STEP_BLOCK, STEP, LENGTH, TRAI, LOOP, SETFLAGS = range(15)
TRACKS = ANIM_TRACKS = 10
VALUE_SCALE, RATE_SCALE = FT.VALUE_SCALE, FT.RATE_SCALE
s16, u16, u32, f32, _kind, _anim_value = FT.s16, FT.u16, MF.u32, MF.f32, FT._kind, MF._anim_value


def validate_step(step):
    if step not in (1., .5, .25):
        raise ValueError('Only finite binary-exact integer/half/quarter sampling is supported')


def sample16(d, script, frames, keys=None, info=None, stop=False, step=0.25):
    """ftAnimParseDObjFigatree + gcPlayDObjAnimJoint for `frames` frames: [{track: value}] per
    frame, and the frame the script first loops back or ends (None: it runs longer). keys gets
    {track: set of frames} where the script sets each track's value; info gets looped=True when
    the script loops (a Loop command). stop: return at that frame (its values included) instead
    of running all `frames` (a looping script would otherwise be played for the full length)."""
    validate_step(step)
    tracks, out = {}, []
    wait, frame, ptr, seen, loop_at = 'changed', 0.0, script, {script}, None
    ended = False

    def track(i):
        return tracks.setdefault(i, dict(kind=None, vb=0.0, vt=0.0, rb=0.0, rt=0.0, len=0.0, li=1.0))

    for n in range(frames):
        if not ended:
            if wait == 'changed':
                wait = -frame
            else:
                wait -= step
                frame += step
            while not ended and wait <= 0.0:
                if ptr is None or ptr + 2 > len(d):
                    op = END
                else:
                    w = u16(d, ptr)
                    op, flags, toggle = w >> 11, (w >> 1) & 0x3FF, w & 1
                    ptr += 2
                if op == END:
                    for a in tracks.values():
                        if a['kind']:
                            a['len'] += step + wait
                    ended = True
                    loop_at = loop_at if loop_at is not None else n
                    break
                payload = 0.0
                if op in (LIN_BLOCK, LIN, CUB_BLOCK, CUB, RATE, CUB0_BLOCK, CUB0, STEP_BLOCK, STEP, LENGTH,
                          WAIT, SETFLAGS):
                    if toggle:
                        payload = float(u16(d, ptr))
                        ptr += 2
                if op in (LIN_BLOCK, LIN, CUB_BLOCK, CUB, CUB0_BLOCK, CUB0, STEP_BLOCK, STEP, RATE, LENGTH):
                    for i in range(TRACKS):
                        if not flags >> i:
                            break
                        if not (flags >> i) & 1:
                            continue
                        a = track(i)
                        k = _kind(i)
                        if op == LENGTH:
                            a['len'] += payload
                            continue
                        if op == RATE:
                            a['rt'] = s16(d, ptr) * RATE_SCALE[k]
                            ptr += 2
                            continue
                        if keys is not None:
                            keys.setdefault(i, set()).add(n)
                        a['vb'], a['vt'] = a['vt'], s16(d, ptr) * VALUE_SCALE[k]
                        ptr += 2
                        if op in (CUB_BLOCK, CUB):
                            a['rb'], a['rt'] = a['rt'], s16(d, ptr) * RATE_SCALE[k]
                            ptr += 2
                            a['kind'] = 'cubic'
                            if payload:
                                a['li'] = 1.0 / payload
                        elif op in (CUB0_BLOCK, CUB0):
                            a['rb'], a['rt'] = a['rt'], 0.0
                            a['kind'] = 'cubic'
                            if payload:
                                a['li'] = 1.0 / payload
                        elif op in (LIN_BLOCK, LIN):
                            a['kind'] = 'linear'
                            if payload:
                                a['rb'] = (a['vt'] - a['vb']) / payload
                            a['rt'] = 0.0
                        else:                                   # step: the value after `payload`
                            a['kind'] = 'step'
                            a['li'] = payload
                            a['rt'] = 0.0
                        a['len'] = -wait - step
                    if op in (LIN_BLOCK, CUB_BLOCK, CUB0_BLOCK, STEP_BLOCK):
                        wait += payload
                elif op in (WAIT, SETFLAGS):
                    wait += payload
                elif op == LOOP:
                    # the offset (bytes, from itself) back to the loop start
                    ptr = ptr + int(s16(d, ptr) / 2) * 2
                    if info is not None:
                        info['looped'] = True
                    if loop_at is None:
                        loop_at = n
                    seen.add(ptr)
                    frame = -wait
                elif op == TRAI:
                    ptr += 4                                    # (the interpolation path: not shown)
                else:                                           # not a joint command: stop
                    ended = True
                    loop_at = loop_at if loop_at is not None else n
        vals = {}
        for i, a in tracks.items():
            if a['kind']:
                if not ended:
                    a['len'] += step
                if i != 3:
                    vals[i] = MF._anim_value(a)
        out.append(vals)
        if stop and loop_at is not None:
            break
    return out, loop_at


def sample32(d, ptrs, script, frames, keys=None, step=0.25):
    """A DObj animation script (anim_joints[joint]: AObjEvent32 commands, objanim.c
    gcParseDObjAnimJoint + gcPlayDObjAnimJoint) played for `frames` frames ->
    [{track: value}] per frame (only the animated tracks: 0..2 rotation x/y/z, 4..6
    translation, 7..9 scale), and the frame its script first loops back (or ends), if any.
    keys: a dict that gets, per track, the frames where the script sets its value (its
    keyframes): {track: set of frames}."""
    END = 'end'
    validate_step(step)
    tracks, out = {}, []
    wait, frame, ptr, seen, loop_at = 'changed', 0.0, script, {script}, None

    def track(i):
        return tracks.setdefault(i, dict(kind=None, vb=0.0, vt=0.0, rb=0.0, rt=0.0, len=0.0, li=1.0))

    def f32_at(o):
        return f32(d, o)
    for n in range(frames):
        # ---- parse
        if wait != END:
            if wait == 'changed':
                wait = -frame
            else:
                wait -= step
                frame += step
            while wait != END and wait <= 0.0:
                if ptr is None or ptr + 4 > len(d):
                    for a in tracks.values():
                        if a['kind']:
                            a['len'] += step + wait
                    wait = END
                    loop_at = loop_at if loop_at is not None else n
                    break
                w = u32(d, ptr)
                op, payload = w >> 25, w & 0x7FFF
                if op in (3, 4, 5, 6, 8, 9, 10, 11):     # set value (+ rate): block / not
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    ptr += 4
                    for i in range(ANIM_TRACKS):
                        if not flags >> i:
                            break
                        if not (flags >> i) & 1:
                            continue
                        a = track(i)
                        if keys is not None:
                            keys.setdefault(i, set()).add(n)
                        a['vb'], a['vt'] = a['vt'], f32_at(ptr)
                        ptr += 4
                        if op in (5, 6):                          # value + rate (cubic)
                            a['rb'], a['rt'] = a['rt'], f32_at(ptr)
                            ptr += 4
                            a['kind'] = 'cubic'
                            if payload:
                                a['li'] = 1.0 / payload
                        elif op in (8, 9):                        # value, rate 0 (cubic)
                            a['rb'], a['rt'] = a['rt'], 0.0
                            a['kind'] = 'cubic'
                            if payload:
                                a['li'] = 1.0 / payload
                        elif op in (3, 4):                        # linear
                            a['kind'] = 'linear'
                            if payload:
                                a['rb'] = (a['vt'] - a['vb']) / payload
                            a['rt'] = 0.0
                        else:                                     # 10, 11: value after (step)
                            a['kind'] = 'step'
                            a['li'] = float(payload)
                            a['rt'] = 0.0
                        a['len'] = -wait - step
                    if op in (3, 5, 8, 10):                       # the *Block variants wait
                        wait += payload
                elif op == 7:                                     # target rate
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    ptr += 4
                    for i in range(ANIM_TRACKS):
                        if not flags >> i:
                            break
                        if (flags >> i) & 1:
                            track(i)['rt'] = f32_at(ptr)
                            ptr += 4
                elif op == 2:                                     # wait
                    wait += payload
                    ptr += 4
                elif op in (1, 14):                               # jump / set anim
                    target = ptrs.get(ptr + 4)
                    if target in seen and loop_at is None:
                        loop_at = n
                    seen.add(target)
                    ptr = target
                    if op == 14:
                        frame = -wait
                elif op == 12:
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    ptr += 4
                    for i in range(ANIM_TRACKS):
                        if not flags >> i:
                            break
                        if (flags >> i) & 1:
                            track(i)['len'] += payload
                elif op == 13:                                    # interp path (TraI): not shown
                    ptr += 8
                elif op == 0:                                     # end
                    for a in tracks.values():
                        if a['kind']:
                            a['len'] += step + wait
                    wait = END
                    loop_at = loop_at if loop_at is not None else n
                elif op in (15, 16):
                    wait += payload
                    ptr += 4
                elif op == 17:
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    wait += payload
                    ptr += 4
                    for i in range(ANIM_TRACKS):
                        if not flags >> i:
                            break
                        if (flags >> i) & 1:
                            ptr += 4
                else:                                             # not a joint command: stop
                    wait = END
                    loop_at = loop_at if loop_at is not None else n
        # ---- play
        vals = {}
        for i, a in tracks.items():
            if a['kind']:
                if wait != END:
                    a['len'] += step
                if i != 3:
                    vals[i] = _anim_value(a)
        out.append(vals)
    return out, loop_at
