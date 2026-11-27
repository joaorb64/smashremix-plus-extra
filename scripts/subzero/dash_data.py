"""Original physical shoulder/forearm dash; inherited native carry stays separate."""
import hashlib
import struct
from scripts.blitz_humanoid.animation import decode_tracks, serialize_tracks

DASH = dict(duration=40, on=9, off=15, damage=10, angle=50, kbg=80, bkb=25)


def content_digest(name, data):
    """Durable tracked-text identity; fresh exports retain separate raw checks."""
    if name.lower().endswith(('.asm', '.json', '.txt', '.yaml', '.yml', '.md')):
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def markers():
    return dict(END=DASH['duration'], HIT_ON=DASH['on'], HIT_OFF=DASH['off'],
                SHOULDER_CONTACT=DASH['on'], INHERITED_ROOT_END=DASH['duration'])


def native_clip(body, root, reference):
    """Keep current captured TransN then owned descriptor4..28, excluding unused29."""
    if hashlib.sha256(root).hexdigest() != reference['root_sha256'] or len(root) != reference['root_bytes']:
        raise ValueError('Actual Sub-Zero captured root script differs')
    if reference['joint_order'] != [1, *range(4, 29)] or reference['pointer_count'] != 26:
        raise ValueError('Actual Sub-Zero C0 tree contract differs')
    decode_tracks(body, 26)
    offsets = [(struct.unpack_from('>I', body, i*4)[0] & 65535)*4 for i in range(26)]
    if offsets != sorted(set(offsets)) or offsets[0] != 104:
        raise ValueError('Owned body requires ordered26-pointer layout')
    data = serialize_tracks({0: root, **{i+1: body[offsets[i]:offsets[i+1]] for i in range(25)}}, 26)
    return data


def split_body(native, body, reference):
    a = [(struct.unpack_from('>I', native, i*4)[0] & 65535)*4 for i in range(26)] + [len(native)]
    b = [(struct.unpack_from('>I', body, i*4)[0] & 65535)*4 for i in range(26)] + [len(body)]
    if a != sorted(set(a)) or a[0] != 104:
        raise ValueError('Mixed native pointer layout differs')
    root = native[a[0]:a[1]]
    if native_clip(body, root, reference) != native:
        raise ValueError('Mixed native body/root correspondence differs')
    rebuilt = serialize_tracks({**{i: native[a[i+1]:a[i+2]] for i in range(25)},
                                25: body[b[25]:b[26]]}, 26)
    if rebuilt != body:
        raise ValueError('Actual native body scripts differ from saved body')
    return decode_tracks(rebuilt, 26), root
