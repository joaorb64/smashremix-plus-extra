"""Decode only actual owned body scripts; inherited cubic TransN stays native."""
import struct
from scripts.scorpion.dash_layout import native_clip
from scripts.blitz_humanoid.animation import serialize_tracks,decode_tracks


def split_body(native,body_reference):
    offsets=[(struct.unpack_from('>I',native,i*4)[0]&65535)*4 for i in range(26)]+[len(native)]
    body_offsets=[(struct.unpack_from('>I',body_reference,i*4)[0]&65535)*4 for i in range(26)]+[len(body_reference)]
    if offsets!=sorted(set(offsets))or offsets[0]!=104:raise ValueError('Mixed native26 pointer order differs')
    root=native[offsets[0]:offsets[1]]
    if native_clip(body_reference,root)!=native:raise ValueError('Mixed native actual body/root correspondence differs')
    scripts={i:native[offsets[i+1]:offsets[i+2]]for i in range(25)}
    scripts[25]=body_reference[body_offsets[25]:body_offsets[26]]
    reconstructed=serialize_tracks(scripts,26)
    if reconstructed!=body_reference:raise ValueError('Actual native body scripts differ from source body reference')
    return decode_tracks(reconstructed,26),root
