"""Measured blue MK4 air tree: native hidden span + owned descriptor4..28.

The original carried span stays RAW exact; only its bounded prefix executes.
The ordinary source has26 tracks including unused29, while these measured
mixed trees have one hidden root plus25 visible body tracks. No flag is ORed
onto an ordinary pointer table and no inherited root motion is reauthored.
"""
import hashlib
import struct
from scripts.blitz_humanoid.animation import decode_tracks,serialize_tracks


def hidden_record(slot,reference):
    row=reference['routes'][slot];roots=row['hidden_roots']
    if not roots:return None
    if len(roots)!=1:raise ValueError('Unreviewed multi-root air tree: '+slot)
    root=roots[0];engine=root['engine_joint'];expected={1:0x40000000,2:0x80000000}
    if engine not in expected or row['flags']&0xC0000000!=expected[engine]or row['native_joint_order']!=[engine,*range(4,29)]or row['pointer_count']!=26 or root.get('null_script'):raise ValueError('Measured Sub-Zero air hidden/body order differs: '+slot)
    span=bytes.fromhex(root['original_span_hex']);code=bytes.fromhex(root['program']['executed_hex'])
    if len(span)!=root['original_span_bytes']or len(span)%4 or hashlib.sha256(span).hexdigest()!=root['original_span_sha256']or not span.startswith(code)or len(code)!=root['program']['executed_bytes']or root['program']['terminal_kind']!='END':raise ValueError('Actual Sub-Zero hidden span/executed prefix differs: '+slot)
    return root


def offsets(data):
    if len(data)<104:raise ValueError('Expected complete26-pointer FigaTree')
    result=[(struct.unpack_from('>I',data,i*4)[0]&65535)*4 for i in range(26)]
    if result!=sorted(set(result))or result[0]!=104 or result[-1]>=len(data):raise ValueError('Expected ordered26-pointer layout')
    return result+[len(data)]


def native_clip(slot,body,reference):
    decode_tracks(body,26);root=hidden_record(slot,reference)
    if root is None:
        row=reference['routes'][slot]
        if row['flags']&0xC0000000 or row['native_joint_order']!=list(range(4,29)):raise ValueError('Unmeasured ordinary body layout: '+slot)
        return body
    boundary=offsets(body);span=bytes.fromhex(root['original_span_hex'])
    return serialize_tracks({0:span,**{i+1:body[boundary[i]:boundary[i+1]]for i in range(25)}},26)


def split_body(slot,mixed,body,reference):
    root=hidden_record(slot,reference)
    if root is None:
        if mixed!=body:raise ValueError('Ordinary source/native body differs')
        return decode_tracks(body,26)
    actual=offsets(mixed);ordinary=offsets(body);span=mixed[actual[0]:actual[1]]
    if span!=bytes.fromhex(root['original_span_hex'])or native_clip(slot,body,reference)!=mixed:raise ValueError('Actual root/body serialization differs: '+slot)
    rebuilt=serialize_tracks({**{i:mixed[actual[i+1]:actual[i+2]]for i in range(25)},25:body[ordinary[25]:ordinary[26]]},26)
    if rebuilt!=body:raise ValueError('Every owned body channel must survive exact reconstruction')
    return decode_tracks(rebuilt,26)
