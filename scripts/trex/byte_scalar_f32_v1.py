"""T-private byte-driven Float32 reference; shared readers stay immutable.

Copied actual command control from the existing quarter32 reader, with each
consumed native scalar/state operation explicitly rounded to Float32. No
native AObj output is an input. Unknown resources/commands fail closed.
"""
import math,struct
import numpy as np
from scripts.godzilla.motion_samples import validate_step
from scripts.trex.native_scalar_value_f32_v1 import f32 as F32,word,evaluate
from model_files import u32,f32
ANIM_TRACKS=10
NULL_WORD=0xFF7FFFFF
KINDS={None:0,'step':1,'linear':2,'cubic':3}
CHANNELS=(0,1,2,4,5,6,7,8,9)


def need(ok,message):
    if not ok:raise ValueError(message)


def anim_value_f32(a):
    if a['kind']is None:return None
    return evaluate(KINDS[a['kind']],[word(a[k])for k in('li','len','vb','vt','rb','rt')])['value']


def sample32_f32(d, ptrs, script, frames, keys=None, step=0.25):
    """A DObj animation script (anim_joints[joint]: AObjEvent32 commands, objanim.c
    gcParseDObjAnimJoint + gcPlayDObjAnimJoint) played for `frames` frames ->
    [{track: value}] per frame (only the animated tracks: 0..2 rotation x/y/z, 4..6
    translation, 7..9 scale), and the frame its script first loops back (or ends), if any.
    keys: a dict that gets, per track, the frames where the script sets its value (its
    keyframes): {track: set of frames}."""
    END = 'end'
    validate_step(step)
    tracks, out, states = {}, [], []
    flags_written=None
    wait, frame, ptr, seen, loop_at = 'changed', 0.0, script, {script}, None

    def track(i):
        return tracks.setdefault(i, dict(kind=None, vb=0.0, vt=0.0, rb=0.0, rt=0.0, len=0.0, li=1.0))

    def f32_at(o):
        need(o%4==0 and 0<=o<=len(d)-4,'Actual raw Float32 operand bounds required')
        number=f32(d,o)
        need(math.isfinite(number), "Finite raw Float32 channel required")
        return number
    for n in range(frames):
        command_count=0
        # ---- parse
        if wait != END:
            if wait == 'changed':
                wait = F32(-frame)
            else:
                wait = F32(wait-step)
                frame = F32(frame+step)
            while wait != END and wait <= 0.0:
                command_count+=1
                need(command_count<=65536 and ptr is not None and ptr%4==0 and 0<=ptr<=len(d)-4,
                     'Unbounded or absent actual byte-program resource; no implicit End fallback')
                w = u32(d, ptr)
                op, payload = w >> 25, w & 0x7FFF
                if op in (3, 4, 5, 6, 8, 9, 10, 11):     # set value (+ rate): block / not
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    need(not(flags&8),'Interpolation-path track is outside this actual TRS reference')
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
                                a['li'] = F32(1.0 / F32(payload))
                        elif op in (8, 9):                        # value, rate 0 (cubic)
                            a['rb'], a['rt'] = a['rt'], 0.0
                            a['kind'] = 'cubic'
                            if payload:
                                a['li'] = F32(1.0 / F32(payload))
                        elif op in (3, 4):                        # linear
                            a['kind'] = 'linear'
                            if payload:
                                a['rb'] = F32(F32(a['vt'] - a['vb']) / F32(payload))
                            a['rt'] = 0.0
                        else:                                     # 10, 11: value after (step)
                            a['kind'] = 'step'
                            a['li'] = F32(payload)
                            a['rt'] = 0.0
                        a['len'] = F32(F32(-wait)-step)
                    if op in (3, 5, 8, 10):                       # the *Block variants wait
                        wait = F32(wait+F32(payload))
                elif op == 7:                                     # target rate
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    need(not(flags&8),'Interpolation-path track is outside this actual TRS reference')
                    ptr += 4
                    for i in range(ANIM_TRACKS):
                        if not flags >> i:
                            break
                        if (flags >> i) & 1:
                            track(i)['rt'] = f32_at(ptr)
                            ptr += 4
                elif op == 2:                                     # wait
                    wait = F32(wait+F32(payload))
                    ptr += 4
                elif op in (1, 14):                               # jump / set anim
                    target = ptrs.get(ptr + 4)
                    if target in seen and loop_at is None:
                        loop_at = n
                    seen.add(target)
                    ptr = target
                    if op == 14:
                        frame = F32(-wait)
                elif op == 12:
                    flags = (u32(d, ptr) >> 15) & 0x3FF
                    need(not(flags&8),'Interpolation-path track is outside this actual TRS reference')
                    ptr += 4
                    for i in range(ANIM_TRACKS):
                        if not flags >> i:
                            break
                        if (flags >> i) & 1:
                            track(i)['len'] = F32(track(i)['len']+F32(payload))
                elif op == 13:
                    raise ValueError('Actual interpolation-path resource is unsupported, never skipped')
                elif op == 0:                                     # end
                    for a in tracks.values():
                        if a['kind']:
                            a['len'] = F32(a['len']+F32(step+wait))
                    frame = wait
                    wait = END
                    loop_at = loop_at if loop_at is not None else n
                elif op == 15:
                    flags_written=(w>>15)&0x3FF
                    wait=F32(wait+F32(payload));ptr+=4
                else:
                    raise ValueError('Unconsumed/unsupported actual command '+str(op))
        # ---- play
        vals = {}
        for i, a in tracks.items():
            if a['kind']:
                if wait != END:
                    a['len'] = F32(a['len']+step)
                if i != 3:
                    vals[i] = anim_value_f32(a)
        out.append(vals)
        states.append(dict(frame_word=word(frame),wait_word=NULL_WORD if wait==END else word(wait),
            cursor=ptr,ended=wait==END,flags_written=flags_written,
            tracks={i+1:dict(kind=KINDS[a['kind']],words=[word(a[k])for k in('li','len','vb','vt','rb','rt')])
                    for i,a in tracks.items()}))
    return out, loop_at, states


def pointers33(data,head):
    need(type(data)is bytes and len(data)%4==0 and 132<len(data)<=0x3FFFC and type(head)is int and head%4==0,
         'Actual complete word-aligned33 pointer container required')
    links={};field=head
    while field!=0x3FFFC:
        need(field%4==0 and 0<=field<=len(data)-4 and field not in links,'Bounded distinct internal relocation chain required')
        raw=u32(data,field);successor=raw>>16;target=(raw&65535)*4
        need(132<=target<len(data),'Actual internal target must remain inside program data')
        links[field]=target;field=0x3FFFC if successor==65535 else successor*4
    array=[]
    for i in range(33):
        raw=u32(data,i*4)
        need(raw==0 or i*4 in links,'Every nonNULL array pointer needs actual internal relocation')
        array.append(links.get(i*4))
    need(min(links.values())==132,'Exact source33 header boundary required')
    return array,links


def clip(data,head,rest,quarters):
    need(type(quarters)is int and quarters>0,'Positive bounded reference sample count required')
    array,links=pointers33(data,head);rest=np.asarray(rest,np.float32)
    need(rest.shape==(33,9)and np.isfinite(rest).all(),'Source/own Main-derived Float32 rest33x9 required')
    values=np.repeat(rest[None,:,:],quarters,axis=0);programs={};events={}
    for index,pointer in enumerate(array):
        if pointer is None:continue
        samples,end,state=sample32_f32(data,links,pointer,quarters,step=.25)
        current={bit:float(v)for bit,v in zip(CHANNELS,rest[index])}
        for q,row in enumerate(samples):
            need(3 not in row,'No interpolation-path scalar substitution')
            current.update(row);values[q,index]=[current[b]for b in CHANNELS]
        programs[index+4]=state;events[index+4]=end
    return values,programs,events
