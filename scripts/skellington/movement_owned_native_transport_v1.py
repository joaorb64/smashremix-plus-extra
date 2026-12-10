"""Existing native compatibility transport with an explicit owned profile.

The body is the original carry_native_tracks algorithm. The only data-flow
change is that active body indices come from the caller's authenticated profile,
instead of load_profile()'s canonical-package default. This opts no new motion
or grammar into the preserved roll and shield streams.
"""
from pathlib import Path
import struct

from scripts.skellington.native_motion import MOTIONS, digest, offsets


def carry_native_tracks(data, report, slot, donor_dir, profile):
    if slot not in MOTIONS:
        return data, report
    from scripts.skellington_humanoid.animation import encode_track, pack_pose
    donor = (Path(donor_dir)/f'{slot}.bin').read_bytes()
    native, body = offsets(donor), offsets(data)
    if len(body) != 26:
        raise ValueError('Skellington body must have 26 complete tracks')
    roll = slot.startswith('ROLL')
    active = [j['index'] for j in profile['joints'] if j['setup']]
    count = len(active)+(1 if roll else 2)
    if len(native) != count:
        raise ValueError('Native compatibility tree differs from active body setup')
    out = bytearray(count*4)
    body_start = len(out)
    out.extend(data[26*4:])
    native_start = len(out)
    out.extend(donor)
    destinations = {i+1: body_start+(body[joint]-26*4) for i,joint in enumerate(active)}
    compatibility = {0: native[0]}
    if not roll:
        compatibility[count-1] = native[-1]
    for index, ptr in compatibility.items():
        if ptr is not None:
            destinations[index] = native_start+ptr
        else:
            destinations[index] = len(out)
            pose = pack_pose((0,0,0,0,0,0,1,1,1))
            out.extend(encode_track([pose]*(report['duration_ticks']+1),loop=False))
    for index, target in destinations.items():
        successor = index+1 if index+1 < count else 0xFFFF
        struct.pack_into('>HH',out,index*4,successor,target//4)
    result = bytes(out)
    report = dict(report, pointer_count=count, bytes=len(result),sha256=digest(result),
                  native_compatibility=dict(flags=MOTIONS[slot][1]|1,
                    source_sha256=digest(donor),source_blob_offset=native_start,
                    source_blob_bytes=len(donor),body_blob_offset=body_start,
                    body_sha256=digest(data),body_pointer_count=26,
                    body_track_offsets=[ptr-26*4 for ptr in body],
                    active_body_indices=active,
                    carried_joint_slots=sorted(compatibility)))
    return result, report
