"""Scorpion-only measured hidden-root copy and strict owned body reconstruction."""
import hashlib
import struct
from scripts.blitz_humanoid.animation import decode_tracks,serialize_tracks
from scripts.scorpion.air_data import ROOT_PROGRAM_SHA


def body_scripts(body):
    decode_tracks(body,26)
    pointers=[(struct.unpack_from('>I',body,i*4)[0]&65535)*4 for i in range(26)]
    if pointers[0]!=104 or pointers!=sorted(set(pointers)):raise ValueError('Strict26 source body pointer order differs')
    return {i:body[pointers[i]:pointers[i+1]if i<25 else len(body)]for i in range(26)}


def native_clip(slot,body,span,program):
    if slot not in ROOT_PROGRAM_SHA:return body
    if hashlib.sha256(program).hexdigest()!=ROOT_PROGRAM_SHA[slot]or span[:len(program)]!=program or len(span)%4 or span[len(program):]!=b'\0'*(len(span)-len(program)):raise ValueError('Measured original root program/padding differs: '+slot)
    chunks=body_scripts(body);native=serialize_tracks({0:span,**{i+1:chunks[i]for i in range(25)}},26)
    pointers=[(struct.unpack_from('>I',native,i*4)[0]&65535)*4 for i in range(26)]
    if native[pointers[0]:pointers[1]]!=span:raise ValueError('Original hidden program changed in native mixed tree')
    return native


def split_body(native,original_body,span):
    chunks=body_scripts(original_body);pointers=[(struct.unpack_from('>I',native,i*4)[0]&65535)*4 for i in range(26)]
    if pointers[0]!=104 or pointers!=sorted(set(pointers))or native[pointers[0]:pointers[1]]!=span:raise ValueError('Mixed native tree/root copy differs')
    actual={i:native[pointers[i+1]:pointers[i+2]if i<24 else len(native)]for i in range(25)};actual[25]=chunks[25];rebuilt=serialize_tracks(actual,26)
    if rebuilt!=original_body:raise ValueError('Mixed native descriptors4..28 shift/change strict owned source body')
    return decode_tracks(rebuilt,26)
